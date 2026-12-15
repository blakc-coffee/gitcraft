"""Incident drills: JSON scenarios, bot teammates, event triggers and outcome checks.

A drill is a playground lab (Little Leaf Books, Shared, Dohn Joe's clone) plus
Priya's clone, a ticket, triggers that fire on learner events (never timers),
and checks that read the real repository state (never the command sequence).
"""
from pathlib import Path
import copy
import json
import re
import uuid
from .engine import Lab, LabError

SPECS = Path(__file__).parent / "scenarios"
BOTS = ("sam", "priya")
TEAM = {"sam": "Dohn Joe", "priya": "Priya", "ci": "CI bot"}
EVENTS = {"save", "commit", "push", "push_rejected", "fetch", "merge", "merge_conflict",
          "pull", "rebase", "rebase_conflict", "reset", "revert", "cherry-pick", "stash", "switch", "branch", "tag"}
CHECKS = {"contains", "not_contains", "no_conflict_markers", "bot_commits_reachable", "page_check", "linear", "never_in_history", "tag"}
ACTIONS = ("replace", "write", "commit", "push", "force_push", "delete_text", "sync", "reset_hard", "switch_new")
MARKER = re.compile(r"^(?:<{7}|={7}|>{7})(?: |$)", re.MULTILINE)
LEVELS = (1, 2, 3)  # starter, core, advanced: the board's suggested learning path
PATH_LOOKAHEAD = 2  # an event may complete the current step or the one after it (e.g. git commit -a skips "Stage it")


def path_progress(path, events):
    """Walk the job's step path along the learner's events, in order. Returns one done flag per step."""
    reached = 0
    for event in events:
        for index in range(reached, min(reached + PATH_LOOKAHEAD, len(path))):
            if event in path[index]["done"]:
                reached = index + 1
                break
    return [index < reached for index in range(len(path))]


def page_check(files):
    """The CI bot's project check. Reads text only; never executes learner code."""
    problems = []
    for name, text in sorted(files.items()):
        if text is None:
            problems.append(f"{name} is missing.")
        elif MARKER.search(text):
            problems.append(f"{name} still contains conflict markers.")
    html, css = files.get("index.html") or "", files.get("styles.css") or ""
    if html and 'href="styles.css"' not in html:
        problems.append("index.html no longer links styles.css.")
    used = {name for value in re.findall(r'class="([^"]*)"', html) for name in value.split()}
    defined = set(re.findall(r"\.([A-Za-z_][A-Za-z0-9_-]*)", re.sub(r"/\*.*?\*/", "", css, flags=re.S)))
    for name in sorted(used - defined):
        problems.append(f'index.html uses class "{name}" but styles.css has no .{name} rule.')
    return problems


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(spec):
    """Reject malformed specs at load time instead of mid-drill."""
    _require(isinstance(spec, dict), "spec must be an object")
    for key, kind in (("id", str), ("number", int), ("title", str), ("ticket", str), ("areas", list),
                      ("chat", list), ("triggers", list), ("checks", list), ("hints", list), ("review", dict)):
        _require(isinstance(spec.get(key), kind), f"{spec.get('id', '?')}: '{key}' must be {kind.__name__}")
    _require(re.fullmatch(r"[a-z0-9-]{1,40}", spec["id"]), "id must be lowercase words and hyphens")
    _require(spec.get("level") in LEVELS, f"{spec['id']}: 'level' must be 1 (starter), 2 (core) or 3 (advanced)")
    _require(len(spec["hints"]) == 3 and all(isinstance(h, str) and h for h in spec["hints"]),
             f"{spec['id']}: exactly three hints")
    _require(isinstance(spec["review"].get("prevent"), str), f"{spec['id']}: review.prevent")
    _require(isinstance(spec.get("path"), list) and spec["path"], f"{spec['id']}: 'path' must list the job's steps")
    for step in spec["path"]:
        _require(isinstance(step.get("title"), str) and isinstance(step.get("detail"), str)
                 and isinstance(step.get("command", ""), str), f"{spec['id']}: path step text")
        _require(isinstance(step.get("done"), list) and step["done"] and all(isinstance(e, str) for e in step["done"]),
                 f"{spec['id']}: path step 'done' events")
    for message in spec["chat"]:
        _require(message.get("from") in TEAM and isinstance(message.get("text"), str), f"{spec['id']}: chat message")
    _require(set(spec.get("behind", [])) <= set(BOTS + ("you",)), f"{spec['id']}: 'behind' lists actors")
    for action in spec.get("seed", []):
        _validate_action(spec["id"], action)
    for trigger in spec["triggers"]:
        _require(trigger.get("on") in EVENTS, f"{spec['id']}: unknown trigger event {trigger.get('on')!r}")
        _require(isinstance(trigger.get("actions"), list) and trigger["actions"], f"{spec['id']}: trigger actions")
        for action in trigger["actions"]:
            _validate_action(spec["id"], action)
        for message in trigger.get("chat", []):
            _require(message.get("from") in TEAM and isinstance(message.get("text"), str), f"{spec['id']}: chat")
    for check in spec["checks"]:
        _require(check.get("type") in CHECKS, f"{spec['id']}: unknown check {check.get('type')!r}")
        _require(isinstance(check.get("label"), str), f"{spec['id']}: check label")
        if check["type"] == "tag":
            _require(isinstance(check.get("text"), str) and re.fullmatch(r"v[0-9.]{1,11}", check["text"]), f"{spec['id']}: tag name")
        if check["type"] in ("contains", "not_contains", "never_in_history"):
            _require(isinstance(check.get("text"), str) and (check["type"] == "never_in_history" or isinstance(check.get("file"), str)),
                     f"{spec['id']}: check file/text")
        _require(re.fullmatch(r"[a-z][a-z0-9-]{0,31}", check.get("branch", "main")), f"{spec['id']}: check branch")
    return spec


def _validate_action(spec_id, action):
    _require(action.get("actor") in BOTS + ("you",), f"{spec_id}: action actor")
    kinds = [key for key in ACTIONS if key in action]
    _require(len(kinds) == 1, f"{spec_id}: each action does exactly one thing")
    if "replace" in action:
        _require(isinstance(action.get("file"), str) and isinstance(action["replace"], list) and len(action["replace"]) == 2,
                 f"{spec_id}: replace needs file and [old, new]")


def load_specs(directory=SPECS):
    specs = {}
    for path in sorted(Path(directory).glob("*.json")):
        spec = validate(json.loads(path.read_text(encoding="utf-8")))
        _require(spec["id"] not in specs, f"duplicate incident id {spec['id']}")
        specs[spec["id"]] = spec
    return specs


def catalogue(specs):
    """What the job board needs, without spoilers (no triggers, checks or hints), in learning-path order."""
    return [{"id": s["id"], "number": s["number"], "title": s["title"], "ticket": s["ticket"],
             "areas": s["areas"], "level": s["level"], "goodFirst": bool(s.get("goodFirst")), "from": s["chat"][0]["from"] if s["chat"] else "sam"}
            for s in sorted(specs.values(), key=lambda s: (s["level"], s["number"]))]


class IncidentLab(Lab):
    def __init__(self, root, spec):
        self.spec = copy.deepcopy(spec)
        # Hints stay on the server until asked for; Undo does not hide one again.
        self.hints_shown = 0
        self._reset_incident()
        super().__init__(root)
        self.initial_incident = self._incident_snapshot()

    # ----- setup -----------------------------------------------------------
    def _setup(self):
        super()._setup()  # you + Shared + Dohn Joe's clone with the bookshop project
        self._must("you", "clone", "--no-hardlinks", str(self.repos / "origin"), str(self.repos / "priya"))
        self._identity("priya", "Priya")
        for action in self.spec.get("seed", []):
            self._act(action, record=False)
        # Every clone starts from the seeded Shared main. A clone with its own
        # seeded local commits keeps them (fast-forward simply fails).
        # A spec can leave actors listed in "behind" one fetch behind, so the job starts out of date.
        for actor in BOTS + ("you",):
            self._must(actor, "fetch", "origin")
            if actor not in self.spec.get("behind", []):
                self._git(actor, "merge", "--ff-only", "origin/main")
        self.base_shared = self._must("origin", "rev-parse", "main")

    def _reset_incident(self):
        self.fired = []
        self.path_events = []
        self.bot_commits = []
        self.chat = [dict(m) for m in self.spec["chat"]]
        self.timeline = []
        self.graph_before = None
        self.graph_after = None
        self.resolved_at = None
        self.ci_last = None

    def _incident_snapshot(self):
        return copy.deepcopy({key: getattr(self, key) for key in
                              ("fired", "path_events", "bot_commits", "chat", "timeline", "graph_before", "graph_after", "resolved_at", "ci_last")})

    def _load_incident(self, snapshot):
        for key, value in copy.deepcopy(snapshot).items():
            setattr(self, key, value)

    # ----- actors ----------------------------------------------------------
    def _actor(self, actor, writable=False):
        if actor == "priya":
            return actor
        return super()._actor(actor, writable)

    def _learner_only(self, actor):
        if actor != "you":
            raise LabError("Dohn Joe and Priya work in their own clones. Use your workspace for this ticket.")

    def edit(self, actor, name, content):
        self._learner_only(actor)
        return super().edit(actor, name, content)

    def command(self, actor, command):
        self._learner_only(actor)
        return super().command(actor, command)

    def hint(self):
        with self.lock:
            self.hints_shown = min(self.hints_shown + 1, len(self.spec["hints"]))
            return self.state()

    # ----- events ----------------------------------------------------------
    def _log(self, actor, kind, text, ok=True):
        self.timeline.append({"seq": len(self.timeline) + 1, "actor": actor, "kind": kind, "text": text, "ok": ok})

    def _after_edit(self, actor, name):
        self._log(actor, "save", f"Saved {name}")
        self._emit("save")

    def _after_command(self, actor, args, result, command):
        name = "switch" if args[0] == "checkout" else args[0]  # job paths name the newer command
        ok = result["code"] == 0
        # Show the command as the learner typed it, not a shell-quoted rewrite.
        self._log(actor, "command", " ".join(command.split()), ok)
        if name == "push":
            self._emit("push" if ok else "push_rejected")
            if ok:
                self._run_ci()
        elif name in ("merge", "pull", "rebase") and not ok and "CONFLICT" in result["output"]:
            self._emit(name + "_conflict" if name != "pull" else "merge_conflict")
        elif ok and args[1:] == ["--abort"]:
            # Aborting undoes the step that stopped at the conflict, so the guide goes back to it.
            paused = {"merge": "merge_conflict", "rebase": "rebase_conflict"}.get(name)
            if paused in self.path_events:
                del self.path_events[len(self.path_events) - 1 - self.path_events[::-1].index(paused):]
        elif ok and args == ["merge", "--continue"]:
            self._emit("commit")  # it records the merge commit, like git commit after a conflict
        elif ok:
            self._emit(name)

    def _emit(self, event):
        self.path_events.append(event)
        for index, trigger in enumerate(self.spec["triggers"]):
            if index in self.fired or trigger["on"] != event:
                continue
            if trigger.get("after") is not None and trigger["after"] not in self.fired:
                continue
            if self.graph_before is None:
                self.graph_before = self._graph("you")
            self.fired.append(index)
            for action in trigger["actions"]:
                self._act(action)
            self.chat.extend(dict(m) for m in trigger.get("chat", []))

    def _act(self, action, record=True):
        """Run one scripted bot action with real Git in the bot's own clone."""
        actor = action["actor"]
        folder = self.repos / actor
        if "replace" in action or "delete_text" in action:
            path = folder / action["file"]
            text = path.read_text(encoding="utf-8")
            old, new = action["replace"] if "replace" in action else (action["delete_text"], "")
            if old not in text:
                raise RuntimeError(f"Scenario text not found in {actor}/{action['file']}: {old!r}")
            path.write_text(text.replace(old, new, 1), encoding="utf-8")
            if record:
                self._log(actor, "save", f"Saved {action['file']}")
        elif "sync" in action:
            self._must(actor, "fetch", "origin")
            self._must(actor, "merge", "--ff-only", "origin/main")
        elif "reset_hard" in action:
            self._must(actor, "reset", "--hard", action["reset_hard"])
            if record:
                self._log(actor, "command", f"git reset --hard {action['reset_hard']}")
        elif "switch_new" in action:
            self._must(actor, "switch", "-c", action["switch_new"])
        elif "write" in action:
            (folder / action["file"]).write_text(action["write"], encoding="utf-8")
            if record:
                self._log(actor, "save", f"Saved {action['file']}")
        elif "commit" in action:
            self._must(actor, "add", "--all")
            self._must(actor, "commit", "-m", action["commit"])
            oid = self._must(actor, "rev-parse", "HEAD")
            if actor in BOTS:  # seeded teammate commits must survive too
                self.bot_commits.append({"actor": actor, "id": oid, "message": action["commit"]})
            if record:
                self._log(actor, "command", f'git commit -m "{action["commit"]}"')
        elif "push" in action or "force_push" in action:
            if "push" in action:
                # A teammate integrates Shared first, as a careful person would.
                self._must(actor, "fetch", "origin")
                merged = self._git(actor, "merge", "--no-edit", "origin/main")
                if merged["code"]:
                    self._git(actor, "merge", "--abort")
                    raise RuntimeError(f"Scenario bot {actor} could not merge Shared: {merged['output']}")
                result = self._git(actor, "push", "origin", "HEAD:main")
                command = "git push origin main"
            else:
                result = self._git(actor, "push", "--force", "origin", "HEAD:main")
                command = "git push --force origin main"
            if result["code"]:
                raise RuntimeError(f"Scenario bot {actor} could not push: {result['output']}")
            if record:
                self._log(actor, "command", command)
                self._run_ci()

    def _shared_files(self, branch="main"):
        return {name: self._text("origin", branch, name) for name in self.files}

    def _run_ci(self):
        problems = page_check(self._shared_files())
        text = "Page check passed on Shared main." if not problems else "Page check failed on Shared main: " + " ".join(problems)
        self._log("ci", "check", text, not problems)
        # Speak in chat on the first run and whenever the result changes.
        if self.ci_last is None or self.ci_last != (not problems):
            self.chat.append({"from": "ci", "text": text})
        self.ci_last = not problems

    # ----- outcome ---------------------------------------------------------
    def _check(self, check, files):
        kind = check["type"]
        branch = check.get("branch", "main")
        if branch != "main":
            files = self._shared_files(branch)
        if kind in ("bot_commits_reachable", "linear") and self._ref("origin", branch) is None:
            return False
        if kind == "contains":
            return (files.get(check["file"]) or "").find(check["text"]) >= 0
        if kind == "not_contains":
            return check["text"] not in (files.get(check["file"]) or "")
        if kind == "no_conflict_markers":
            return not any(text and MARKER.search(text) for text in files.values())
        if kind == "bot_commits_reachable":
            return all(self._git("origin", "merge-base", "--is-ancestor", commit["id"], branch)["code"] == 0
                       for commit in self.bot_commits)
        if kind == "linear":
            return not self._must("origin", "rev-list", "--merges", f"{self.base_shared}..{branch}")
        if kind == "never_in_history":
            # Every commit reachable from any Shared branch, not just the tip.
            return not self._must("origin", "log", "--all", "--format=%H", "-S" + check["text"])
        if kind == "page_check":
            return not page_check(files)
        if kind == "tag":
            # The tag must exist on Shared and name the commit at the tip of the branch.
            tagged = self._git("origin", "rev-parse", "--verify", "--quiet", f"refs/tags/{check['text']}^{{commit}}")
            return tagged["code"] == 0 and tagged["output"].strip() == self._must("origin", "rev-parse", branch)
        raise LabError("Unknown check.")

    def outcome(self):
        files = self._shared_files()
        triggered = len(self.fired) == len(self.spec["triggers"])
        checks = []
        for check in self.spec["checks"]:
            # "Every teammate commit survives" is only meaningful once a teammate has
            # committed; before that it reads as waiting, not as a pass.
            waiting = check["type"] == "bot_commits_reachable" and not self.bot_commits and not triggered
            checks.append({"label": check["label"], "ok": None if waiting else self._check(check, files)})
        return {"checks": checks, "triggered": triggered,
                "resolved": triggered and all(c["ok"] for c in checks)}

    # ----- undo / restore keep incident memory consistent with the repos ----
    def _save_undo(self):
        super()._save_undo()
        self.undo_metadata["incident"] = self._incident_snapshot()

    def undo(self):
        with self.lock:
            snapshot = self.undo_metadata["incident"] if self.undo_available else None
            result = super().undo()
            self._load_incident(snapshot)
            result["state"] = self.state()
            return result

    def restore(self):
        with self.lock:
            super().restore()
            self._load_incident(self.initial_incident)
            self.hints_shown = 0
            return self.state()

    def state(self):
        with self.lock:
            result = super().state()
            result["views"]["priya"] = self._view("priya")
            outcome = self.outcome()
            if outcome["resolved"] and self.resolved_at is None:
                self.resolved_at = len(self.timeline)
                self.graph_after = self._graph("you")
                self._log("team", "resolved", "Ticket resolved: Shared main has everyone's work and the page check passes.")
            spec = self.spec
            result["complete"] = outcome["resolved"]
            result["feedback"] = spec["ticket"] if not outcome["resolved"] else "Ticket resolved. Open the job report to see what happened."
            result["incident"] = {
                "id": spec["id"], "number": spec["number"], "title": spec["title"], "ticket": spec["ticket"], "level": spec["level"],
                "areas": spec["areas"], "chat": self.chat, **outcome,
                "path": [{"title": step["title"], "detail": step["detail"], "command": step.get("command"), "done": done}
                         for step, done in zip(spec["path"], path_progress(spec["path"], self.path_events))],
                "hints": spec["hints"][:self.hints_shown], "hintCount": len(spec["hints"]),
                "timeline": self.timeline, "botCommits": self.bot_commits,
                # The review explains the answer, so it is sent only once the job is delivered.
                "review": {**spec["review"], "graphBefore": self.graph_before, "graphAfter": self.graph_after}
                if outcome["resolved"] else None}
            return result


def create_incident_lab(parent, spec):
    return IncidentLab(Path(parent) / uuid.uuid4().hex, spec)
