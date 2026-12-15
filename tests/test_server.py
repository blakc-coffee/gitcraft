import json
import http.client
import tempfile
import threading
import unittest
from unittest import mock
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from gitcraft.incidents import load_specs
import gitcraft.server as server_module
from gitcraft.server import Limits, make_server

SPECS = load_specs()


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="gitcraft-http-test-")
        cls.server = make_server(cls.temp.name, 0)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"
        with urlopen(cls.url + "/api/state") as response:
            cls.cookie = response.headers["Set-Cookie"].split(";")[0]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()
        cls.temp.cleanup()

    def get(self, path):
        return urlopen(Request(self.url + path, headers={"Cookie": self.cookie}))

    def post(self, path, body, cookie=None, origin=None):
        headers = {"Content-Type": "application/json", "Cookie": cookie or self.cookie}
        if origin:
            headers["Origin"] = origin
        request = Request(self.url + path, data=json.dumps(body).encode(), headers=headers)
        return urlopen(request)

    def test_browser_assets_and_security_headers(self):
        for path in ("/", "/app.js", "/tokens.css", "/style.css", "/landing.css", "/playground.mjs", "/connection.mjs"):
            with urlopen(self.url + path) as response:
                self.assertEqual(response.status, 200)
                self.assertIn("frame-ancestors 'none'", response.headers["Content-Security-Policy"])

    def test_app_modules_are_served_and_unknown_paths_are_not(self):
        with self.get("/api/state") as response:
            before = json.load(response)["state"]
        for name in ("dom", "store", "api", "panels", "editor", "terminal", "workspace", "reference"):
            with self.subTest(module=name), urlopen(f"{self.url}/js/{name}.mjs") as response:
                self.assertEqual(response.headers["Content-Type"], "text/javascript; charset=utf-8")
                self.assertIn(b"export ", response.read())
        for path in ("/js/../server.py", "/js/unknown.mjs", "/landing.mjs", "/assets/manrope.ttf"):
            with self.subTest(path=path), self.assertRaises(HTTPError) as error:
                urlopen(self.url + path)
            self.assertEqual(error.exception.code, 404)
        with self.get("/api/state") as response:
            self.assertEqual(json.load(response)["state"], before)

    def test_launch_pages_icons_and_html_not_found(self):
        for path, mime in (("/privacy", "text/html"), ("/page.css", "text/css"), ("/favicon.svg", "image/svg+xml"),
                           ("/og.png", "image/png"), ("/apple-touch-icon.png", "image/png"), ("/robots.txt", "text/plain")):
            with self.subTest(path=path), urlopen(self.url + path) as response:
                self.assertTrue(response.headers["Content-Type"].startswith(mime))
                self.assertTrue(response.read())
        with urlopen(self.url + "/?utm_source=share") as response:
            page = response.read()
        self.assertIn(b'property="og:image" content="/og.png"', page)
        self.assertNotIn(b"__ORIGIN__", page)
        with self.assertRaises(HTTPError) as error:
            urlopen(self.url + "/no-such-page")
        self.assertEqual(error.exception.code, 404)
        self.assertTrue(error.exception.headers["Content-Type"].startswith("text/html"))
        self.assertIn("isn’t in the repository".encode(), error.exception.read())
        with self.assertRaises(HTTPError) as error:
            urlopen(self.url + "/api/missing")
        self.assertEqual(json.load(error.exception), {"error": "Page not found."})

    def test_events_are_logged_without_session_details(self):
        lines = []
        with mock.patch.object(server_module, "LOG_EVENTS", True), \
             mock.patch("builtins.print", lambda *args, **kwargs: lines.append(" ".join(map(str, args)))):
            with self.post("/api/client-error", {"message": "boom\nsecond line", "where": "app.js:3"}) as response:
                self.assertEqual(json.load(response), {})
            with self.post("/api/incident", {"id": "push-rejected"}):
                pass
            with self.post("/api/switch", {}):
                pass
        self.assertIn("event=client_error message=boom second line where=app.js:3", lines)
        self.assertIn("event=job_open id=push-rejected", lines)
        self.assertFalse(any("gitcraft_session" in line or "127.0.0.1" in line for line in lines))

    def test_invalid_post_framing_closes_persistent_connection(self):
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        self.addCleanup(connection.close)
        connection.request("POST", "/api/edit", body="{}", headers={"Content-Type": "text/plain"})
        response = connection.getresponse()
        self.assertEqual(response.status, 400)
        self.assertEqual(response.getheader("Connection"), "close")
        self.assertTrue(response.will_close)
        response.read()
        # The same client object reconnects cleanly instead of parsing leftover
        # bytes as another request on the rejected connection.
        connection.request("GET", "/")
        response = connection.getresponse()
        self.assertEqual(response.status, 200)
        self.assertIn(b"Make Git", response.read())

    def test_api_save_and_command_roundtrip(self):
        with self.post("/api/edit", {"actor":"you", "file":"README.md", "content":"# Little Leaf Books\nOpen at 11:00\n"}) as response:
            self.assertIn("11:00", json.load(response)["state"]["views"]["you"]["files"]["README.md"]["working"])
        with self.post("/api/command", {"actor":"you", "command":"git status"}) as response:
            result = json.load(response)
            self.assertIn("README.md", result["output"])
            self.assertNotIn("stdout", result)
            self.assertNotIn("stdout", result["state"]["events"][-1])

    def test_wrong_session_and_origin_are_rejected(self):
        for cookie, origin in [("gitcraft_session=wrong",None),("other=1",None),(self.cookie,"https://example.com")]:
            with self.subTest(cookie=cookie, origin=origin):
                with self.assertRaises(HTTPError) as error:
                    self.post("/api/restore", {}, cookie, origin)
                self.assertEqual(error.exception.code, 403 if origin else 401)

    def test_host_and_static_path_escape_are_rejected(self):
        request = Request(self.url + "/api/state", headers={"Host":"example.com"})
        with self.assertRaises(HTTPError) as error:
            urlopen(request)
        self.assertEqual(error.exception.code, 403)
        with self.assertRaises(HTTPError) as error:
            urlopen(self.url + "/../gitcraft/engine.py")
        self.assertEqual(error.exception.code, 404)

    def test_unsupported_command_is_honest_error(self):
        with self.assertRaises(HTTPError) as error:
            self.post("/api/command", {"actor":"you", "command":"git reset --hard"})
        self.assertEqual(error.exception.code, 400)
        body = json.load(error.exception)
        self.assertIn("No command ran", body["error"])
        self.assertEqual(body["suggestion"], "git reset --hard HEAD")

    def test_leaving_a_job_returns_to_the_same_practice_project(self):
        with self.post("/api/switch", {}) as response:
            original = json.load(response)["state"]["lessonId"]
        with self.post("/api/edit", {"actor":"you", "file":"README.md", "content":"Saved before the job\n"}) as response:
            response.read()
        with self.post("/api/incident", {"id":"push-rejected"}) as response:
            self.assertNotEqual(json.load(response)["state"]["lessonId"],original)
        with self.post("/api/switch", {}) as response:
            state=json.load(response)["state"]
            self.assertEqual(state["lessonId"],original)
            self.assertEqual(state["views"]["you"]["files"]["README.md"]["working"],"Saved before the job\n")

    def test_playground_snapshot_and_undo_routes(self):
        with self.get("/api/state") as response:
            state=json.load(response)["state"]
        before=state["views"]["you"]["head"]
        with self.post("/api/snapshot", {"actor":"you","commit":before}) as response:
            self.assertIn("README.md",json.load(response)["files"])
        with self.post("/api/command", {"actor":"you","command":"git switch -c apiidea"}) as response:
            self.assertEqual(json.load(response)["state"]["views"]["you"]["branch"],"apiidea")
        with self.post("/api/undo", {}) as response:
            result=json.load(response)
            self.assertEqual(result["state"]["views"]["you"]["branch"],"main")
            self.assertEqual(result["state"]["views"]["you"]["head"],before)

    def test_real_project_preview_is_read_only_and_sandboxed(self):
        with self.post("/api/switch", {}) as response:
            before=json.load(response)["state"]
        for name, mime in [("index.html", "text/html"), ("styles.css", "text/css")]:
            with self.get("/preview/you/" + name + "?v=1") as response:
                self.assertIn(mime, response.headers["Content-Type"])
                self.assertIn("script-src 'none'", response.headers["Content-Security-Policy"])
                self.assertIn("sandbox", response.headers["Content-Security-Policy"])
                self.assertTrue(response.read())
        for path in ["/preview/you/README.md", "/preview/origin/index.html", "/preview/you/../engine.py"]:
            with self.assertRaises(HTTPError) as error:
                self.get(path)
            self.assertEqual(error.exception.code, 404)
        with self.get("/api/state") as response:
            self.assertEqual(json.load(response)["state"]["views"], before["views"])


class HostedSessionTests(unittest.TestCase):
    """Per-session labs, cookie handling, expiry and limits (M1)."""

    def start(self, **options):
        temp = tempfile.TemporaryDirectory(prefix="gitcraft-hosted-test-")
        server = make_server(temp.name, 0, **options)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        def stop():
            server.shutdown()
            server.server_close()
            thread.join()
            temp.cleanup()
        self.addCleanup(stop)
        return server, f"http://127.0.0.1:{server.server_port}"

    def open_session(self, url, headers=None):
        with urlopen(Request(url + "/api/state", headers=headers or {})) as response:
            return response.headers["Set-Cookie"], json.load(response)["state"]

    def post(self, url, path, body, cookie, headers=None):
        request = Request(url + path, data=json.dumps(body).encode(),
                          headers={"Content-Type": "application/json", "Cookie": cookie, **(headers or {})})
        with urlopen(request) as response:
            return json.load(response)

    def test_cookie_is_httponly_strict_and_not_in_body(self):
        _, url = self.start()
        header, state = self.open_session(url)
        self.assertRegex(header, r"^gitcraft_session=[A-Za-z0-9_-]{40,};")
        for attribute in ("HttpOnly", "SameSite=Strict", "Path=/"):
            self.assertIn(attribute, header)
        self.assertNotIn("Secure", header)  # plain-HTTP loopback cannot use Secure cookies
        with urlopen(url + "/api/state") as response:
            body = json.load(response)
        self.assertNotIn("token", body)
        self.assertNotIn(header.split(";")[0].split("=", 1)[1], json.dumps(body))

    def test_https_origin_adds_secure_and_accepts_hosted_host(self):
        _, url = self.start(origins=["https://gitcraft.example.com"])
        header, _ = self.open_session(url, {"Host": "gitcraft.example.com"})
        self.assertIn("Secure", header)
        with urlopen(Request(url + "/", headers={"Host": "gitcraft.example.com"})) as response:
            self.assertIn("max-age=", response.headers["Strict-Transport-Security"])
        cookie = header.split(";")[0]
        result = self.post(url, "/api/command", {"actor": "you", "command": "git status"}, cookie,
                           {"Host": "gitcraft.example.com", "Origin": "https://gitcraft.example.com"})
        self.assertEqual(result["code"], 0)
        with self.assertRaises(HTTPError) as error:
            self.post(url, "/api/command", {"actor": "you", "command": "git status"}, cookie,
                      {"Host": "gitcraft.example.com", "Origin": "https://evil.example.com"})
        self.assertEqual(error.exception.code, 403)
        with self.assertRaises(HTTPError) as error:
            self.open_session(url, {"Host": "other.example.com"})
        self.assertEqual(error.exception.code, 403)

    def test_sessions_are_isolated(self):
        _, url = self.start()
        first = self.open_session(url)[0].split(";")[0]
        second = self.open_session(url)[0].split(";")[0]
        self.assertNotEqual(first, second)
        self.post(url, "/api/edit", {"actor": "you", "file": "README.md", "content": "First learner\n"}, first)
        with urlopen(Request(url + "/api/state", headers={"Cookie": second})) as response:
            other = json.load(response)["state"]
        self.assertNotIn("First learner", other["views"]["you"]["files"]["README.md"]["working"])
        with urlopen(Request(url + "/api/state", headers={"Cookie": first})) as response:
            mine = json.load(response)["state"]
        self.assertEqual(mine["views"]["you"]["files"]["README.md"]["working"], "First learner\n")
        self.assertNotEqual(mine["lessonId"], other["lessonId"])

    def test_idle_session_expires_and_its_files_are_removed(self):
        server, url = self.start(limits=Limits(idle_seconds=60))
        cookie = self.open_session(url)[0].split(";")[0]
        session = next(iter(server.sessions.items.values()))
        directory = session.directory
        self.assertTrue(directory.exists())
        session.seen -= 61
        with self.assertRaises(HTTPError) as error:
            self.post(url, "/api/command", {"actor": "you", "command": "git status"}, cookie)
        self.assertEqual(error.exception.code, 401)
        self.assertEqual(json.load(error.exception)["code"], "session-ended")
        self.assertEqual(server.sessions.reap(), 1)
        self.assertFalse(directory.exists())

    def test_concurrent_session_cap(self):
        _, url = self.start(limits=Limits(max_sessions=1))
        self.open_session(url)
        with self.assertRaises(HTTPError) as error:
            self.open_session(url)
        self.assertEqual(error.exception.code, 503)

    def test_commit_limit_per_session(self):
        _, url = self.start(limits=Limits(commits_per_lab=1))
        cookie = self.open_session(url)[0].split(";")[0]
        for text in ("one\n", "two\n"):
            self.post(url, "/api/edit", {"actor": "you", "file": "README.md", "content": text}, cookie)
            self.post(url, "/api/command", {"actor": "you", "command": "git add README.md"}, cookie)
        self.assertEqual(self.post(url, "/api/command", {"actor": "you", "command": "git commit -m one"}, cookie)["code"], 0)
        with self.assertRaises(HTTPError) as error:
            self.post(url, "/api/command", {"actor": "you", "command": "git commit -m two"}, cookie)
        self.assertEqual(error.exception.code, 400)
        self.assertIn("commit limit", json.load(error.exception)["error"])

    def test_requests_per_ip_limit(self):
        _, url = self.start(limits=Limits(requests_per_minute=3))
        for _ in range(3):
            urlopen(url + "/").read()
        with self.assertRaises(HTTPError) as error:
            urlopen(url + "/")
        self.assertEqual(error.exception.code, 429)

    def test_one_client_cannot_take_every_session(self):
        _, url = self.start(limits=Limits(max_sessions=10, sessions_per_client=2))
        self.open_session(url)
        self.open_session(url)
        with self.assertRaises(HTTPError) as error:
            self.open_session(url)
        self.assertEqual(error.exception.code, 429)
        self.assertIn("tabs open", json.load(error.exception)["error"])

    def test_restore_lifts_the_commit_limit(self):
        server, url = self.start(limits=Limits(commits_per_lab=1))
        cookie = self.open_session(url)[0].split(";")[0]
        lab = next(iter(server.sessions.items.values())).lab
        lab.commits_made = 1
        self.post(url, "/api/restore", {}, cookie)
        self.assertEqual(lab.commits_made, 0)

    def test_old_job_labs_close_when_a_session_is_over_its_disk_share(self):
        server, url = self.start(limits=Limits(session_bytes=1))
        cookie = self.open_session(url)[0].split(";")[0]
        session = next(iter(server.sessions.items.values()))
        self.post(url, "/api/incident", {"id": "push-rejected"}, cookie)
        first = session.labs["incident:push-rejected"].root
        self.post(url, "/api/incident", {"id": "tagline-conflict"}, cookie)
        self.assertNotIn("incident:push-rejected", session.labs)
        self.assertFalse(first.exists())
        self.assertIn("practice", session.labs)
        self.assertIn("incident:tagline-conflict", session.labs)

    def test_health_check_static_caching_and_headers(self):
        server, url = self.start()
        with urlopen(url + "/healthz") as response:
            self.assertEqual(json.load(response), {"ok": True})
        self.assertEqual(server.sessions.items, {})
        with urlopen(url + "/app.js") as response:
            etag = response.headers["ETag"]
            self.assertEqual(response.headers["Cache-Control"], "no-cache")
            self.assertEqual(response.headers["Referrer-Policy"], "same-origin")
            self.assertIn("camera=()", response.headers["Permissions-Policy"])
            self.assertIsNone(response.headers["Strict-Transport-Security"])
        with self.assertRaises(HTTPError) as error:
            urlopen(Request(url + "/app.js", headers={"If-None-Match": etag}))
        self.assertEqual(error.exception.code, 304)
        with self.assertRaises(HTTPError) as error:
            urlopen(Request(url + "/app.js", headers={"If-None-Match": '"other", W/' + etag}))
        self.assertEqual(error.exception.code, 304)
        with urlopen(url + "/api/state") as response:
            self.assertEqual(response.headers["Cache-Control"], "no-store")
            self.assertIsNone(response.headers["ETag"])

    def test_disk_limit_refuses_new_sessions(self):
        _, url = self.start(limits=Limits(disk_bytes=1))
        self.open_session(url)  # the first session fits (root was empty)
        with self.assertRaises(HTTPError) as error:
            self.open_session(url)
        self.assertEqual(error.exception.code, 503)


class IncidentRouteTests(unittest.TestCase):
    start = HostedSessionTests.start
    open_session = HostedSessionTests.open_session
    post = HostedSessionTests.post

    def test_board_open_and_isolated_incident(self):
        _, url = self.start()
        cookie = self.open_session(url)[0].split(";")[0]
        with urlopen(Request(url + "/api/incidents", headers={"Cookie": cookie})) as response:
            board = json.load(response)["incidents"]
        self.assertEqual(sorted(card["number"] for card in board), list(range(1, len(SPECS) + 1)))
        self.assertEqual([(card["level"], card["number"]) for card in board], sorted((card["level"], card["number"]) for card in board))
        self.assertTrue(all(card["status"] == "new" and "hints" not in card for card in board))
        state = self.post(url, "/api/incident", {"id": "push-rejected"}, cookie)["state"]
        self.assertEqual(state["incident"]["id"], "push-rejected")
        self.assertIn("priya", state["views"])
        self.assertEqual((state["incident"]["hints"], state["incident"]["review"]), ([], None))
        hinted = self.post(url, "/api/hint", {}, cookie)["state"]["incident"]
        self.assertEqual(hinted["hints"], [SPECS["push-rejected"]["hints"][0]])
        with self.assertRaises(HTTPError) as error:
            self.post(url, "/api/incident", {"id": "../etc"}, cookie)
        self.assertEqual(error.exception.code, 400)
        with self.assertRaises(HTTPError) as error:
            self.post(url, "/api/command", {"actor": "sam", "command": "git status"}, cookie)
        self.assertEqual(error.exception.code, 400)
        with urlopen(Request(url + "/api/incidents", headers={"Cookie": cookie})) as response:
            self.assertEqual(json.load(response)["incidents"][0]["status"], "open")
        with self.assertRaises(HTTPError) as error:
            urlopen(url + "/api/incidents")
        self.assertEqual(error.exception.code, 401)
