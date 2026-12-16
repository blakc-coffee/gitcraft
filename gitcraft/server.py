"""GitCraft HTTP server. Loopback by default; hosted mode is opt-in.

Local:  python -S -m gitcraft.server
Hosted: python -S -m gitcraft.server --bind 0.0.0.0 --origin https://gitcraft.example.com --trust-proxy
"""
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse
import hashlib
import json
import os
import secrets
import shutil
import stat
import sys
import tempfile
import threading
import time
import traceback
from urllib.parse import urlsplit
from .engine import LabError, create_lab
from .incidents import catalogue, create_incident_lab, load_specs

STATIC = Path(__file__).parent / "web"
APP_MODULES = ("dom", "store", "api", "panels", "editor", "terminal", "workspace", "reference", "job", "board", "report", "progress", "guide", "tour", "layout")
COOKIE = "gitcraft_session"
PAGES = {"/": ("index.html", "text/html"), "/privacy": ("privacy.html", "text/html"),
         "/app.js": ("app.js", "text/javascript"),
         "/tokens.css": ("tokens.css", "text/css"), "/style.css": ("style.css", "text/css"),
         "/landing.css": ("landing.css", "text/css"), "/workshop.css": ("workshop.css", "text/css"),
         "/page.css": ("page.css", "text/css"),
         "/playground.mjs": ("playground.mjs", "text/javascript"),
         "/connection.mjs": ("connection.mjs", "text/javascript"),
         "/favicon.svg": ("favicon.svg", "image/svg+xml"), "/og.png": ("og.png", "image/png"),
         "/apple-touch-icon.png": ("apple-touch-icon.png", "image/png"),
         "/robots.txt": ("robots.txt", "text/plain")}
PAGES.update({f"/js/{name}.mjs": (f"js/{name}.mjs", "text/javascript") for name in APP_MODULES})


SESSION_ENDED = "Your practice session ended (it was idle, or the server restarted). Your saved progress is still in this browser; reload to start a fresh session."
LOG_EVENTS = False  # main() turns this on; tests and imports stay quiet.


def log_event(name, **fields):
    """One anonymous line on stdout (the host's log). Never pass cookies, addresses or file content."""
    if not LOG_EVENTS:
        return
    detail = "".join(f" {key}={' '.join(str(value).split())[:300]}" for key, value in fields.items())
    print(f"event={name}{detail}", flush=True)


class Limits:
    """Hosting limits. Defaults leave one local learner unaffected."""
    def __init__(self, idle_seconds=0, max_sessions=50, commits_per_lab=400,
                 requests_per_minute=240, disk_bytes=512 * 2**20, lab_bytes=32 * 2**20,
                 sessions_per_client=4, session_bytes=128 * 2**20):
        self.idle_seconds = idle_seconds              # 0 = never expire (local default)
        self.max_sessions = max_sessions
        self.commits_per_lab = commits_per_lab        # reset when a job or practice restarts
        self.sessions_per_client = sessions_per_client  # one visitor cannot take every slot
        self.session_bytes = session_bytes            # older job labs are closed above this
        self.requests_per_minute = requests_per_minute
        self.disk_bytes = disk_bytes
        self.lab_bytes = lab_bytes


def tree_size(path):
    total = 0
    for directory, _, names in os.walk(path):
        for name in names:
            try:
                total += os.lstat(os.path.join(directory, name)).st_size
            except OSError:
                pass
    return total


def rmtree_retrying(path, retry):
    """shutil.rmtree with a retry hook; Python 3.12 renamed onerror to onexc."""
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=retry)
    else:
        shutil.rmtree(path, onerror=lambda operation, target, info: retry(operation, target, info[1]))


def remove_tree(path):
    def writable_retry(operation, target, error):
        os.chmod(target, stat.S_IWRITE | stat.S_IREAD)
        operation(target)
    if Path(path).exists():
        rmtree_retrying(path, writable_retry)


PRACTICE = "practice"  # session.labs key of the free practice project; jobs use "incident:<id>"


class Session:
    def __init__(self, directory, client=None):
        self.directory = directory
        self.client = client
        self.labs = {}
        self.lab = None
        self.seen = time.monotonic()
        self.lock = threading.RLock()


class Sessions:
    """Secret session id -> labs. Each session owns one directory under root."""
    def __init__(self, root, limits, initial_lab=None):
        self.root = Path(root)
        self.limits = limits
        self.initial_lab = initial_lab
        self.items = {}
        self.lock = threading.Lock()

    def _expired(self, session, now):
        return bool(self.limits.idle_seconds) and now - session.seen > self.limits.idle_seconds

    def reap(self):
        now = time.monotonic()
        with self.lock:
            dead = [sid for sid, session in self.items.items() if self._expired(session, now)]
            removed = [self.items.pop(sid) for sid in dead]
        for session in removed:
            with session.lock:
                remove_tree(session.directory)
        return len(removed)

    def get(self, sid):
        with self.lock:
            session = self.items.get(sid)
            now = time.monotonic()
            if session is None or self._expired(session, now):
                return None
            session.seen = now
            return session

    def create(self, client=None):
        self.reap()
        # Walking the disk is slow, so it happens before taking the shared lock.
        if self.root.exists() and tree_size(self.root) >= self.limits.disk_bytes:
            raise OverflowError("disk")
        with self.lock:
            if len(self.items) >= self.limits.max_sessions:
                raise OverflowError("sessions")
            if client is not None and sum(s.client == client for s in self.items.values()) >= self.limits.sessions_per_client:
                raise OverflowError("client")
            sid = secrets.token_urlsafe(32)
            # The directory name is random and unrelated to the secret cookie value.
            session = Session(self.root / ("s-" + secrets.token_hex(8)), client)
            self.items[sid] = session
            lab, self.initial_lab = self.initial_lab, None
        try:
            with session.lock:
                session.directory.mkdir(parents=True)
                session.lab = lab or self._new_lab(session)
                session.lab.max_commits = self.limits.commits_per_lab
                session.labs[PRACTICE] = session.lab
            log_event("session_start")
        except Exception:
            with self.lock:
                self.items.pop(sid, None)
            remove_tree(session.directory)
            raise
        return sid, session

    def _new_lab(self, session):
        lab = create_lab(session.directory)
        lab.max_commits = self.limits.commits_per_lab
        return lab

    def open_incident(self, session, spec, fresh=False):
        key = "incident:" + spec["id"]
        if fresh or key not in session.labs:
            self._make_room(session, key)
            lab = create_incident_lab(session.directory, spec)
            lab.max_commits = self.limits.commits_per_lab
            old = session.labs.get(key)
            session.labs[key] = lab
            if old is not None:
                remove_tree(old.root)
        session.lab = session.labs[key]

    def _make_room(self, session, keep):
        """Close the oldest other job labs while this session is over its disk share.
        Progress lives in the browser, so a closed lab only means that job reopens fresh."""
        jobs = [key for key in session.labs if key.startswith("incident:") and key != keep]
        while jobs and tree_size(session.directory) >= self.limits.session_bytes:
            old = session.labs.pop(jobs.pop(0))
            remove_tree(old.root)

    def board(self, session, specs):
        cards = catalogue(specs)
        for card in cards:
            lab = session.labs.get("incident:" + card["id"])
            card["status"] = "new" if lab is None else "resolved" if lab.resolved_at is not None else "open"
        return cards

    def practice(self, session):
        if PRACTICE not in session.labs:
            session.labs[PRACTICE] = self._new_lab(session)
        session.lab = session.labs[PRACTICE]


class RateLimiter:
    """Sliding one-minute window per client address."""
    def __init__(self, per_minute):
        self.per_minute = per_minute
        self.hits = {}
        self.lock = threading.Lock()

    def allow(self, key):
        now = time.monotonic()
        with self.lock:
            if len(self.hits) > 10000:
                self.hits = {k: v for k, v in self.hits.items() if v and now - v[-1] < 60}
            window = self.hits.setdefault(key, deque())
            while window and now - window[0] >= 60:
                window.popleft()
            if len(window) >= self.per_minute:
                return False
            window.append(now)
            return True


def make_server(root, port=8765, initial_lab=None, *, bind="127.0.0.1", origins=(),
                limits=None, trust_proxy=False, secure_cookie=None):
    limits = limits or Limits()
    origins = tuple(origin.rstrip("/") for origin in origins)
    hosted_hosts = tuple(urlsplit(origin).netloc for origin in origins)
    if secure_cookie is None:
        secure_cookie = any(origin.startswith("https://") for origin in origins)
    sessions = Sessions(root, limits, initial_lab)
    specs = load_specs()
    limiter = RateLimiter(limits.requests_per_minute)

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        timeout = 30  # idle or slow connections give their thread back

        def log_message(self, *args):
            pass

        def send(self, status, body, mime="application/json; charset=utf-8", policy=None, cookie=None, etag=None):
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            # Render's edge compresses files and marks the ETag weak (W/"..."), so compare without it.
            sent = [tag.strip().removeprefix("W/") for tag in self.headers.get("If-None-Match", "").split(",")]
            if etag and etag in sent:
                status, data = 304, b""
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(data)))
            if self.close_connection:
                self.send_header("Connection", "close")
            if cookie:
                self.send_header("Set-Cookie", f"{COOKIE}={cookie}; Path=/; HttpOnly; SameSite=Strict"
                                 + ("; Secure" if secure_cookie else ""))
            if etag:
                # Files are checked with the server on each visit, but only re-sent when they changed.
                self.send_header("Cache-Control", "no-cache")
                self.send_header("ETag", etag)
            else:
                self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "same-origin")
            self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=()")
            if secure_cookie:
                self.send_header("Strict-Transport-Security", "max-age=31536000")
            self.send_header("Content-Security-Policy", policy or "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            self.end_headers()
            # Bounded writes keep larger screenshots/fonts reliable on Windows
            # loopback connections as well as ordinary small JSON responses.
            for offset in range(0, len(data), 32768):
                self.wfile.write(data[offset:offset + 32768])
            self.wfile.flush()

        def loopback(self):
            port = self.server.server_port
            return (f"127.0.0.1:{port}", f"localhost:{port}")

        def valid_host(self):
            return self.headers.get("Host") in self.loopback() + hosted_hosts

        def valid_origin(self):
            origin = self.headers.get("Origin")
            return origin is None or origin in tuple("http://" + host for host in self.loopback()) + origins

        def client(self):
            if trust_proxy:
                # The configured reverse proxy appends the real client address last.
                forwarded = self.headers.get("X-Forwarded-For", "").split(",")[-1].strip()
                if forwarded:
                    return forwarded
            return self.client_address[0]

        def session(self):
            for part in self.headers.get("Cookie", "").split(";"):
                name, _, value = part.strip().partition("=")
                if name == COOKIE:
                    return sessions.get(value)
            return None

        def guard(self):
            if not self.valid_host():
                self.send(403, {"error": "Open GitCraft through its configured address."})
                return False
            if not limiter.allow(self.client()):
                log_event("limit", kind="requests")
                self.close_connection = True
                self.send(429, {"error": "Too many requests. Wait a minute, then refresh."})
                return False
            return True

        def do_GET(self):
            if not self.guard():
                return
            path = urlsplit(self.path).path
            if self.path == "/api/state":
                session, cookie = self.session(), None
                if session is None:
                    try:
                        cookie, session = sessions.create(self.client())
                    except OverflowError as full:
                        log_event("limit", kind=full.args[0] if full.args else "sessions")
                        if full.args and full.args[0] == "client":
                            return self.send(429, {"error": "This connection already has several GitCraft tabs open. Close one, or wait 30 minutes, then refresh."})
                        return self.send(503, {"error": "GitCraft is full right now. Try again in a few minutes."})
                with session.lock:
                    return self.send(200, {"state": session.lab.state()}, cookie=cookie)
            if self.path == "/healthz":
                # Health checks and keep-awake pings; never creates a session.
                return self.send(200, {"ok": True})
            if self.path == "/api/incidents":
                session = self.session()
                if session is None:
                    return self.send(401, {"error": SESSION_ENDED, "code": "session-ended"})
                with session.lock:
                    return self.send(200, {"incidents": sessions.board(session, specs)})
            if path.startswith("/preview/"):
                parts = path.strip("/").split("/")
                session = self.session()
                try:
                    if len(parts) != 3 or session is None:
                        raise LabError("Unknown preview file.")
                    with session.lock:
                        content = session.lab.preview_file(parts[1], parts[2])
                    mime = "text/css" if parts[2] == "styles.css" else "text/html"
                    return self.send(200, content.encode("utf-8"), mime + "; charset=utf-8", "default-src 'none'; style-src 'self'; script-src 'none'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'; sandbox")
                except LabError:
                    return self.send(404, {"error": "Preview file not available."})
            # Query strings (for example ?utm_source= on a shared link) do not change the page.
            if path not in PAGES:
                if path.startswith("/api/"):
                    return self.send(404, {"error": "Page not found."})
                return self.send(404, (STATIC / "404.html").read_bytes(), "text/html; charset=utf-8")
            name, mime = PAGES[path]
            data = (STATIC / name).read_bytes()
            if name == "index.html":
                # Link previews need absolute URLs; locally the links stay relative.
                data = data.replace(b"__ORIGIN__", (origins[0] if origins else "").encode())
            etag = '"' + hashlib.sha256(data).hexdigest()[:20] + '"'
            self.send(200, data, mime + "; charset=utf-8" if mime.startswith("text/") else mime, etag=etag)

        def do_POST(self):
            # Drain bounded request bodies before an early rejection. Closing a
            # Windows socket with unread bytes can reset it before the client
            # receives the 403 response.
            try:
                self.connection.settimeout(5)
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 16384 or self.headers.get("Transfer-Encoding"):
                    raise LabError("Expected a small JSON request.")
                raw = self.rfile.read(length)
                if len(raw) != length or self.headers.get_content_type() != "application/json":
                    raise LabError("Expected a small JSON request.")
            except (ValueError, OSError):
                self.close_connection = True
                return self.send(400, {"error": "Expected a small JSON request."})
            if not self.guard():
                return
            # CSRF: SameSite=Strict keeps the cookie off cross-site requests, the
            # JSON content type forces a CORS preflight, and Origin must match.
            if not self.valid_origin():
                return self.send(403, {"error": "Open GitCraft through its configured address."})
            session = self.session()
            if session is None:
                # The session expired or the server restarted; the browser still has the progress.
                return self.send(401, {"error": SESSION_ENDED, "code": "session-ended"})
            try:
                body = json.loads(raw)
                if not isinstance(body, dict):
                    raise LabError("Expected a request object.")
                with session.lock:
                    lab = session.lab
                    unresolved = getattr(lab, "resolved_at", 0) is None
                    if self.path == "/api/client-error":
                        log_event("client_error", message=body.get("message", ""), where=body.get("where", ""))
                        return self.send(200, {})
                    if self.path == "/api/switch":
                        # Leaves a job and returns to the free practice project.
                        sessions.practice(session)
                        result = {"state": session.lab.state()}
                    elif self.path == "/api/incident":
                        spec = specs.get(body.get("id"))
                        if spec is None:
                            raise LabError("Choose a ticket from the job board.")
                        sessions.open_incident(session, spec, body.get("fresh") is True)
                        log_event("job_open", id=spec["id"])
                        result = {"state": session.lab.state()}
                    elif self.path == "/api/command":
                        result = lab.command(body.get("actor"), body.get("command"))
                    elif self.path == "/api/edit":
                        result = {"state": lab.edit(body.get("actor"), body.get("file"), body.get("content"))}
                    elif self.path == "/api/hint":
                        if not hasattr(lab, "hint"):
                            raise LabError("Hints belong to jobs. Take one from the job board.")
                        result = {"state": lab.hint()}
                    elif self.path == "/api/undo":
                        result = lab.undo()
                    elif self.path == "/api/snapshot":
                        result = lab.snapshot(body.get("actor"), body.get("commit"))
                    elif self.path == "/api/restore":
                        result = {"state": lab.restore()}
                    else:
                        return self.send(404, {"error": "Unknown operation."})
                    if self.path in ("/api/command", "/api/edit") and tree_size(lab.root) > limits.lab_bytes:
                        if lab.undo_available:
                            lab.undo()
                        log_event("limit", kind="lab-size")
                        raise LabError("This workspace reached its size limit, so the last action was undone. Restart the job, or start free practice again, to begin fresh.")
                    if unresolved and getattr(lab, "resolved_at", None) is not None:
                        log_event("job_resolved", id=lab.spec["id"])
                    self.send(200, result)
            except (LabError, ValueError, TypeError) as error:
                suggestion = getattr(error, "suggestion", None)
                self.send(400, {"error": str(error), **({"suggestion": suggestion} if suggestion else {})})
            except (BrokenPipeError, ConnectionResetError):
                # The browser stopped waiting (slow free-tier server); the action itself finished.
                log_event("client_gone", path=self.path)
            except Exception:
                log_event("limit", kind="server-error", path=self.path)
                traceback.print_exc()
                self.send(500, {"error": "The lab operation failed. Your last action may have run; refresh to inspect the current state before retrying."})

    server = ThreadingHTTPServer((bind, port), Handler)
    server.sessions = sessions
    if limits.idle_seconds:
        # Idle sessions are also removed when nobody starts a new one.
        def reap_forever():
            while True:
                time.sleep(60)
                sessions.reap()
        threading.Thread(target=reap_forever, daemon=True, name="gitcraft-reaper").start()
    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    # PORT is what hosting platforms such as Render set; GITCRAFT_PORT wins if both exist.
    parser.add_argument("--port", type=int, default=int(os.environ.get("GITCRAFT_PORT") or os.environ.get("PORT") or "8765"))
    parser.add_argument("--bind", default=os.environ.get("GITCRAFT_BIND", "127.0.0.1"),
                        help="address to listen on (0.0.0.0 inside a container)")
    parser.add_argument("--origin", action="append", default=None,
                        help="public origin such as https://gitcraft.example.com; repeatable. Env: GITCRAFT_ORIGINS (comma-separated)")
    parser.add_argument("--trust-proxy", action="store_true", default=os.environ.get("GITCRAFT_TRUST_PROXY") == "1",
                        help="rate-limit by the last X-Forwarded-For address (only behind your own proxy)")
    parser.add_argument("--idle-minutes", type=float, default=None,
                        help="close a session's labs after this idle time (default: never locally, 30 with --origin)")
    parser.add_argument("--max-sessions", type=int, default=int(os.environ.get("GITCRAFT_MAX_SESSIONS", "50")))
    parser.add_argument("--labs-dir", default=os.environ.get("GITCRAFT_LABS_DIR"),
                        help="parent directory for lab repositories (default: system temp)")
    args = parser.parse_args()
    global LOG_EVENTS
    LOG_EVENTS = True
    # On Render the public URL is known without configuration (RENDER_EXTERNAL_URL).
    from_env = os.environ.get("GITCRAFT_ORIGINS") or os.environ.get("RENDER_EXTERNAL_URL", "")
    origins = args.origin or [o.strip() for o in from_env.split(",") if o.strip()]
    for origin in origins:
        parts = urlsplit(origin)
        if parts.scheme not in ("http", "https") or not parts.netloc or parts.path not in ("", "/"):
            parser.error(f"--origin must look like https://host[:port], got {origin!r}")
    idle = args.idle_minutes if args.idle_minutes is not None else (30 if origins else 0)
    limits = Limits(idle_seconds=idle * 60, max_sessions=args.max_sessions)
    with tempfile.TemporaryDirectory(prefix="gitcraft-", dir=args.labs_dir) as root:
        # Locally, the first visitor gets a ready playground (seeded once at startup).
        initial = None if origins else create_lab(root)
        server = make_server(root, args.port, initial_lab=initial, bind=args.bind, origins=origins,
                             limits=limits, trust_proxy=args.trust_proxy)
        where = ", ".join(origins) or f"http://127.0.0.1:{server.server_port}"
        print(f"GitCraft: {where}", flush=True)
        print("Temporary lesson repositories. Ctrl+C stops the server and removes them.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()


if __name__ == "__main__":
    main()
