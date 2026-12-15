"""Trusted fixtures and a deliberately small native Git command gateway.

Learners never run arbitrary programs: every command must match an exact,
whitelisted Git shape (see Lab._arguments), with free text only after -m.
The hosted server adds per-session limits on top (see server.Limits).
"""
from pathlib import Path
import os
import copy
import re
import shlex
import shutil
import stat
import subprocess
import sys
import threading
import uuid

PROJECT_FILES = {
    "index.html": '<!doctype html>\n<html lang="en">\n<head>\n  <meta charset="utf-8">\n  <meta name="viewport" content="width=device-width, initial-scale=1">\n  <title>Little Leaf Books</title>\n  <link rel="stylesheet" href="styles.css">\n</head>\n<body>\n  <main>\n    <p class="shop-name">Little Leaf Books</p>\n    <h1>Find your next good read.</h1>\n    <p class="intro">A small bookshop for curious readers.</p>\n    <section>\n      <h2>On our shelf</h2>\n      <ul>\n        <li>Slow Sunday Stories</li>\n        <li>A Pocket Guide to Trees</li>\n        <li>The Last Light</li>\n      </ul>\n    </section>\n    <footer>A fictional shop. A real project to experiment with.</footer>\n  </main>\n</body>\n</html>\n',
    "styles.css": '* { box-sizing: border-box; }\nbody {\n  margin: 0;\n  padding: 48px 24px;\n  background: #f6f1e7;\n  color: #293e32;\n  font-family: Georgia, serif;\n  line-height: 1.7;\n}\nmain { max-width: 620px; margin: auto; }\n.shop-name { font-family: sans-serif; font-size: 14px; }\nh1 { font-size: 42px; line-height: 1.15; font-weight: normal; }\n.intro { font-size: 18px; }\nsection { margin-top: 36px; border-top: 1px solid #b8c6b3; padding-top: 20px; }\nh2 { font-size: 22px; font-weight: normal; }\nli { padding: 5px 0; }\nfooter { margin-top: 48px; font-family: sans-serif; font-size: 12px; }\n',
    "README.md": '# Little Leaf Books\n\nA fictional bookshop website for practising Git with a real, small project.\n\n## Files\n\n- index.html: the page and its reading list.\n- styles.css: the page colours, spacing and type.\n- README.md: notes about the project.\n\n## Explore\n\nEdit the files yourself. Preview your saved work. Prepare the changes you want to keep, then save a snapshot with a message.\n\nTry a different design on a branch, or switch to Dohn Joe\'s workspace and make a separate contribution. There is no required outcome.\n'
}


COMMIT_COMMANDS = ("commit", "merge", "pull", "revert", "cherry-pick", "rebase")
# Commands that never change repositories; everything else saves an undo point.
READ_ONLY = ("status", "diff", "log", "show", "remote", "reflog")
BRANCH = r"[A-Za-z][A-Za-z0-9_-]{0,31}"
TAG = r"v[0-9]{1,3}(?:\.[0-9]{1,3}){0,2}"  # release tags only: v1, v1.0, v1.0.2
# A revision: a branch, origin/branch, a commit id, HEAD~n / HEAD^ or a reflog entry.
# Never begins with "-", so it can never be read as an option.
REVISION = (r"(?:(?:origin/)?" + BRANCH + r"|[0-9a-f]{7,40}|HEAD)"
            r"(?:~[0-9]{1,2}|\^{1,3}|@\{[0-9]{1,3}\})?")


class LabError(ValueError):
    def __init__(self, message, suggestion=None):
        super().__init__(message)
        self.suggestion = suggestion


# Git verbs the gateway accepts in some form, and one sample of each supported form.
# Used only to suggest a command when one is refused; never to decide what runs.
VERBS = ("status", "diff", "log", "show", "add", "restore", "commit", "branch", "switch", "checkout",
         "merge", "fetch", "pull", "push", "remote", "stash", "reflog", "reset", "revert",
         "cherry-pick", "rebase", "tag")
FORMS = ("git status", "git status -s", "git diff", "git diff --staged", "git log", "git log --oneline",
         "git log --graph", "git log --oneline --graph --all", "git show HEAD", "git add .", "git add -A",
         'git commit -m "Describe your change"', 'git commit -am "Describe your change"',
         "git commit --amend --no-edit", "git restore README.md", "git restore --staged README.md",
         "git branch", "git branch new-idea", "git switch main", "git switch -c new-idea",
         "git checkout main", "git checkout -b new-idea", "git merge origin/main", "git merge --continue",
         "git merge --abort", "git fetch origin", "git pull", "git pull --rebase", "git push",
         "git push -u origin main", "git push --force-with-lease", "git remote -v", "git stash",
         "git stash pop", "git stash list", "git reflog", "git reset --soft HEAD~1", "git reset --hard HEAD",
         "git revert HEAD", "git cherry-pick --continue", "git cherry-pick --abort", "git rebase origin/main",
         "git rebase --continue", "git rebase --abort", "git revert --continue", "git revert --abort",
         "git tag", "git tag v1.0", "git push origin v1.0")
# Refused on purpose, with the reason and a safe alternative.
EXPLAINED = {("reset", "--hard"): ("git reset --hard HEAD", "Name the commit for --hard so you can see what it throws away; HEAD discards uncommitted edits."),
             ("restore", "."): ("git restore index.html styles.css README.md", "Name the files to restore, so you can see whose edits are thrown away."),
             ("init",): ("git status", "The practice repositories already exist. Try git init on your own computer."),
             ("clone",): ("git status", "Your copy is already cloned. Try git clone on your own computer.")}


def _join(words):
    """Join words into a command, quoting only those that need it (messages), with double quotes."""
    return " ".join(word if re.fullmatch(r"[\w@%+=:,./~^{}-]+", word)
                    else '"' + word.replace("\\", "\\\\").replace('"', '\\"') + '"' for word in words)


def _distance(a, b):
    """Edit distance (insert, delete, replace, swap neighbours) between two sequences."""
    rows = [list(range(len(b) + 1))]
    for i in range(1, len(a) + 1):
        row = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            row[j] = min(rows[-1][j] + 1, row[j - 1] + 1, rows[-1][j - 1] + (a[i - 1] != b[j - 1]))
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                row[j] = min(row[j], rows[-2][j - 2] + 1)
        rows.append(row)
    return rows[-1][-1]


class Lab:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.files = tuple(PROJECT_FILES)
        self.lock = threading.RLock()
        self.git = shutil.which("git")
        if not self.git:
            raise RuntimeError("Install Git before starting the local prototype.")
        self.home = self.root / "home"
        self.home.mkdir()
        self.hooks = self.root / "empty-hooks"
        self.hooks.mkdir()
        # Do not inherit Git config, credential, transport, or execution settings.
        self.env = {k: v for k, v in os.environ.items()
                    if not k.upper().startswith(("GIT_", "SSH_"))}
        self.env.update({"HOME": str(self.home), "USERPROFILE": str(self.home),
                         "XDG_CONFIG_HOME": str(self.home),
                         "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
                         "GIT_TERMINAL_PROMPT": "0", "GIT_EDITOR": "true",
                         "GIT_MERGE_AUTOEDIT": "no", "GIT_PAGER": "cat",
                         "GIT_ALLOW_PROTOCOL": "file", "LC_ALL": "C",
                         "GIT_OPTIONAL_LOCKS": "0"})
        self.repos = self.root / "repos"
        self.repos.mkdir()
        self.events = []
        self._view_cache = {}
        self._view_parts = {}
        self.undo_available = False
        self.undo_metadata = None
        self.max_commits = None   # set by the hosted server; None = unlimited
        self.commits_made = 0
        self._setup()
        self.checkpoint = self.root / "checkpoint"
        shutil.copytree(self.repos, self.checkpoint)

    def _git(self, actor, *args, input_data=None):
        repo = self.repos / actor
        result = subprocess.run(
            [self.git, "--no-pager", "-c", "core.hooksPath=" + str(self.hooks),
             "-c", "core.autocrlf=false", "-c", "commit.gpgsign=false",
             "-c", "tag.gpgsign=false", "-c", "credential.helper=",
             "-c", "core.fsmonitor=false", "-c", "pull.rebase=false",
             "-c", "rebase.autoStash=false", *args], cwd=repo, env=self.env,
            stdin=subprocess.DEVNULL if input_data is None else None,
            input=input_data, capture_output=True, text=input_data is None,
            encoding="utf-8" if input_data is None else None,
            errors="replace" if input_data is None else None, timeout=10, shell=False)
        # Avoid exposing developer machine paths in instructional output.
        raw = result.stdout if input_data is not None else None
        stdout = result.stdout if raw is None else raw.decode("utf-8", "replace").replace("\r\n", "\n")
        stderr = result.stderr if raw is None else result.stderr.decode("utf-8", "replace")
        output = (stdout + stderr).replace(str(self.root), "<lab>")
        output = output.replace(self.root.as_posix(), "<lab>")
        return {"code": result.returncode, "output": output.strip(), "stdout": stdout, **({"raw":raw} if raw is not None else {})}

    def _must(self, actor, *args):
        result = self._git(actor, *args)
        if result["code"]:
            raise RuntimeError(result["output"])
        return result["output"]

    def _setup(self):
        learner = self.repos / "you"
        learner.mkdir()
        self._must("you", "init", "-b", "main")
        self._identity("you", "Learner")
        for name, content in PROJECT_FILES.items():
            (learner / name).write_text(content, encoding="utf-8")
        self._must("you", "add", "--", *self.files)
        self._must("you", "commit", "-m", "Create bookshop website")
        self.base = self._must("you", "rev-parse", "HEAD")
        (self.repos / "origin").mkdir()
        self._must("origin", "init", "--bare", "-b", "main")
        self._must("you", "remote", "add", "origin", str(self.repos / "origin"))
        self._must("you", "push", "-u", "origin", "main")
        self._must("you", "clone", "--no-hardlinks", str(self.repos / "origin"),
                   str(self.repos / "sam"))
        self._identity("sam", "Dohn Joe")

    def _identity(self, actor, name):
        self._must(actor, "config", "user.name", name)
        self._must(actor, "config", "user.email", name.lower() + "@gitcraft.invalid")

    def _actor(self, actor, writable=False):
        if actor not in ("you", "sam", "origin") or (writable and actor == "origin"):
            raise LabError("Choose an editable collaborator workspace. Origin has no working files.")
        return actor

    def _file(self, actor, name):
        self._actor(actor, writable=True)
        if name not in self.files:
            raise LabError("Choose one of the files in this sample project.")
        path = self.repos / actor / name
        if path.is_symlink() or path.resolve().parent != (self.repos / actor).resolve():
            raise LabError("The file is outside this workspace.")
        return path

    def edit(self, actor, name, content):
        with self.lock:
            if not isinstance(content, str) or len(content.encode("utf-8")) > 8192:
                raise LabError("Keep lesson files under 8 KB.")
            path = self._file(actor, name)
            self._save_undo()
            path.write_text(content, encoding="utf-8")
            self._after_edit(actor, name)
            return self.state()

    def _arguments(self, command, suggest=True):
        if not isinstance(command, str) or len(command) > 512:
            raise LabError("Enter a Git command under 512 characters.")
        if any(ord(char) < 32 for char in command):
            raise LabError("Use a single-line Git command.")
        try:
            args = shlex.split(command)
        except ValueError as error:
            raise LabError("Close the quoted command message and try again.") from error
        if not args or args[0] != "git":
            raise self._refusal(args) if suggest else LabError("Not a Git command.")
        args.pop(0)
        fixed = [("status",), ("diff",), ("diff", "--staged"), ("diff", "--cached"),
                 ("log",), ("log", "--oneline"), ("log", "--oneline", "--graph", "--all"),
                 ("show", "HEAD"), ("branch",), ("branch", "-vv"), ("remote", "-v"),
                 ("fetch", "origin"), ("push",), ("push", "origin", "main"),
                 ("merge", "origin/main"), ("merge", "--abort")]
        if tuple(args) in fixed:
            return args
        if len(args) == 3 and args[:2] == ["commit", "-m"] and args[2].strip():
            return args
        branch = BRANCH
        if self._wider(args):
            return args
        if len(args) == 2 and args[0] in ("branch", "switch") and re.fullmatch(branch, args[1]):
            return args
        if len(args) == 3 and args[:2] == ["switch", "-c"] and re.fullmatch(branch, args[2]):
            return args
        if len(args) == 2 and args[0] == "merge" and re.fullmatch(r"(?:origin/)?" + branch, args[1]):
            return args
        if ((len(args) == 3 and args[:2] == ["push", "origin"] and re.fullmatch(branch, args[2])) or
                (len(args) == 4 and args[:3] == ["push", "-u", "origin"] and re.fullmatch(branch, args[3]))):
            return args
        if args and args[0] in ("add", "restore"):
            tail = args[1:]
            if args[0] == "restore" and tail[:1] == ["--staged"]:
                tail = tail[1:]
            if tail[:1] == ["--"]:
                tail = tail[1:]
            if tail and all(name in self.files for name in tail):
                return [args[0]] + (["--staged"] if "--staged" in args else []) + ["--"] + tail
        file_pattern = "|".join(re.escape(name) for name in self.files)
        if len(args) == 2 and args[0] == "show" and re.fullmatch(r"(HEAD|origin/main):(?:" + file_pattern + ")", args[1]):
            return args
        raise self._refusal(["git"] + args) if suggest else LabError("Unsupported form.")

    def _accepts(self, command):
        try:
            self._arguments(command, suggest=False)
            return True
        except LabError:
            return False

    def _refusal(self, words):
        """A LabError for a refused command, naming the closest supported one and why."""
        if not words:
            return LabError("Type a Git command, such as git status. No command ran.", "git status")
        if words[0] != "git":
            if words[0] in VERBS:
                fixed = "git " + _join(words)
                if self._accepts(fixed):
                    return LabError(f"Did you mean `{fixed}`? Every command here starts with git. No command ran.", fixed)
            return LabError("Did you mean `git status`? This terminal runs Git only, so shell commands such as "
                            f"{words[0]} are not available. No command ran.", "git status")
        args = words[1:]
        if not args:
            return LabError("Did you mean `git status`? Add a Git command after git. No command ran.", "git status")
        verb = args[0]
        if tuple(args) in EXPLAINED or (verb,) in EXPLAINED:
            suggestion, why = EXPLAINED.get(tuple(args)) or EXPLAINED[(verb,)]
        elif verb.startswith("-") or verb in ("config", "alias") or any(
                value in ("-i", "--interactive", "-x") or value.startswith(("--exec", "-c", "--upload-pack", "--receive-pack"))
                for value in args[1:] if value != "-c" or verb != "switch"):
            safer = _join(["git"] + [value for value in args if value not in ("-i", "--interactive", "-x")])
            suggestion = "git status" if verb.startswith("-") or verb in ("config", "alias") else safer if self._accepts(safer) else None
            why = ("Interactive modes, settings and options that run other programs are switched off, "
                   "so Git behaves the same for every learner.")
        elif verb == "checkout" and any(value in self.files for value in args):
            suggestion = _join(["git", "restore"] + [value for value in args if value in self.files])
            why = "To throw away a file's edits, GitCraft uses git restore, the newer command for that job."
        elif verb == "checkout" and len(args) == 2 and re.fullmatch(REVISION, args[1]):
            suggestion = "git show " + args[1]
            why = "GitCraft checks out branches only. To read an older commit, show it instead."
        else:
            suggestion, why = None, f"GitCraft supports the common forms of git {verb}." if verb in VERBS else f"Git has no {verb} command."
            if verb not in VERBS:
                close = min(VERBS, key=lambda known: _distance(verb, known))
                if _distance(verb, close) <= max(1, len(verb) // 3):
                    fixed = _join(["git", close] + args[1:])
                    suggestion = fixed if self._accepts(fixed) else None
                    verb = close
        if suggestion is None:
            forms = [form for form in FORMS if shlex.split(form)[1] == verb] or list(FORMS)
            suggestion = min(forms, key=lambda form: _distance(args, shlex.split(form)[1:]))
        return LabError(f"Did you mean `{suggestion}`? {why} No command ran. Open Command reference for supported forms.", suggestion)

    @staticmethod
    def _wider(args):
        """Exact shapes for recovery and history commands (M5).

        Never interactive or scriptable: no -i, --exec/-x, -c, config or aliases.
        Free text (messages) appears only in the position after -m.
        """
        exact = {("pull",), ("pull", "origin", "main"), ("pull", "--rebase"), ("pull", "--rebase", "origin", "main"),
                 ("pull", "--no-rebase"), ("stash",), ("stash", "push"), ("stash", "list"), ("stash", "pop"),
                 ("stash", "apply"), ("stash", "drop"), ("reflog",), ("rebase", "--continue"), ("rebase", "--abort"),
                 ("revert", "--continue"), ("revert", "--abort"), ("cherry-pick", "--continue"),
                 ("cherry-pick", "--abort"), ("push", "--force"), ("push", "--force-with-lease"),
                 ("commit", "--amend", "--no-edit"), ("log", "--oneline", "--graph"),
                 ("tag",), ("push", "--tags"), ("push", "origin", "--tags"),
                 ("add", "."), ("add", "-A"), ("add", "--all"), ("status", "-s"), ("log", "--graph"),
                 ("merge", "--continue")}
        if tuple(args) in exact:
            return True
        n = len(args)
        rev = lambda value: re.fullmatch(REVISION, value) is not None
        name = lambda value: re.fullmatch(BRANCH, value) is not None
        tag = lambda value: re.fullmatch(TAG, value) is not None
        # Tags can be created and pushed, never deleted, moved or forced (no -d, -f).
        if (n == 2 and args[0] == "tag" and tag(args[1])) or (n == 3 and args[0] == "tag" and tag(args[1]) and rev(args[2])):
            return True
        if n == 5 and args[:2] == ["tag", "-a"] and tag(args[2]) and args[3] == "-m" and args[4].strip():
            return True
        if n == 3 and args[:2] == ["push", "origin"] and tag(args[2]):
            return True
        if n == 4 and args[:3] == ["stash", "push", "-m"] and args[3].strip():
            return True
        if n == 4 and args[:3] == ["commit", "--amend", "-m"] and args[3].strip():
            return True
        if (n == 3 and args[:2] == ["commit", "-am"] and args[2].strip()) or (n == 4 and args[:3] == ["commit", "-a", "-m"] and args[3].strip()):
            return True
        if (n == 2 and args[0] == "checkout" and name(args[1])) or (n == 3 and args[:2] == ["checkout", "-b"] and name(args[2])):
            return True
        if n == 3 and args[0] == "reset" and args[1] in ("--soft", "--mixed", "--hard") and rev(args[2]):
            return True
        if n == 2 and args[0] in ("revert", "cherry-pick", "rebase") and rev(args[1]):
            return True
        if n == 3 and args[:2] == ["revert", "--no-edit"] and rev(args[2]):
            return True
        if n == 4 and args[0] == "push" and args[1] in ("--force", "--force-with-lease") and args[2] == "origin" and name(args[3]):
            return True
        if n == 3 and args[:2] == ["branch", "-m"] and name(args[2]):
            return True
        if n == 4 and args[:2] == ["branch", "-m"] and name(args[2]) and name(args[3]):
            return True
        if n == 3 and args[0] == "branch" and name(args[1]) and rev(args[2]):
            return True
        if n == 4 and args[:2] == ["switch", "-c"] and name(args[2]) and rev(args[3]):
            return True
        if n == 3 and args[:2] == ["log", "--oneline"] and rev(args[2]):
            return True
        if n == 2 and args[0] == "show" and rev(args[1]):
            return True
        return False

    def command(self, actor, command):
        with self.lock:
            self._actor(actor, writable=True)
            args = self._arguments(command)
            creates_branch = (args[0] == "branch" and len(args) in (2, 3) and not args[1].startswith("-")) or args[:2] in (["switch", "-c"], ["checkout", "-b"])
            if creates_branch and len(self._must(actor, "for-each-ref", "--format=%(refname)", "refs/heads").splitlines()) >= 12:
                raise LabError("This small playground supports up to 12 branches per workspace.")
            if args[0] in COMMIT_COMMANDS:
                if self.max_commits is not None and self.commits_made >= self.max_commits:
                    raise LabError("This workspace reached its commit limit. Restart the job (or start free practice again) to begin fresh.")
                self.commits_made += 1
            if args[0] not in READ_ONLY and not (args[0] == "branch" and not creates_branch and args[1:2] != ["-m"])                     and args[:2] != ["stash", "list"] and args != ["tag"]:
                self._save_undo()
            result = self._git(actor, *args)
            public = {key: result[key] for key in ("code", "output")}
            self.events.append({"actor": actor, "command": command, **public})
            self._after_command(actor, args, public, command)
            return {**public, "state": self.state()}

    # Event hooks for subclasses (incident drills). Called under self.lock,
    # after the learner's action and before the state is read.
    def _after_edit(self, actor, name):
        pass

    def _after_command(self, actor, args, result, command):
        pass

    def _remove_owned(self, directory):
        directory = Path(directory).resolve()
        if directory.parent != self.root or directory.name not in ("repos", "undo", "restore-ready"):
            raise LabError("Refusing to remove a path outside this playground.")
        def writable_retry(operation, path, error):
            target = Path(path).resolve()
            if directory not in target.parents or not isinstance(error, PermissionError):
                raise error
            target.chmod(stat.S_IWRITE | stat.S_IREAD)
            operation(path)
        if directory.exists():
            if sys.version_info >= (3, 12):
                shutil.rmtree(directory, onexc=writable_retry)
            else:
                shutil.rmtree(directory, onerror=lambda operation, path, info: writable_retry(operation, path, info[1]))

    def _save_undo(self):
        destination = self.root / "undo"
        self._remove_owned(destination)
        self.undo_available = False
        shutil.copytree(self.repos, destination)
        self.undo_metadata = {"events": [dict(event) for event in self.events]}
        self.undo_available = True

    def _restore_repositories(self, source):
        # Replacement copies can preserve timestamps. Never reuse old views.
        self._view_cache.clear()
        self._view_parts.clear()
        ready = self.root / "restore-ready"
        self._remove_owned(ready)
        shutil.copytree(source, ready)
        self._remove_owned(self.repos)
        ready.rename(self.repos)

    def undo(self):
        with self.lock:
            if not self.undo_available:
                raise LabError("There is no action to undo yet.")
            self._restore_repositories(self.root / "undo")
            self.events = self.undo_metadata["events"]
            self.undo_available = False
            return {"code": 0, "output": "Restored the entire playground to before the last action, including the other workspaces and shared repository.", "state": self.state()}

    def restore(self):
        with self.lock:
            self._save_undo()
            self._restore_repositories(self.checkpoint)
            self.events.clear()
            self.commits_made = 0
            return self.state()

    def _text(self, actor, revision, name):
        result = self._git(actor, "show", revision + ":" + name)
        return result["stdout"] if result["code"] == 0 else None

    def _ref(self, actor, ref):
        result = self._git(actor, "rev-parse", "--verify", ref)
        return result["output"] if result["code"] == 0 else None

    def snapshot(self, actor, commit):
        with self.lock:
            self._actor(actor)
            if not isinstance(commit, str) or not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", commit):
                raise LabError("Choose a snapshot from the graph.")
            if self._git(actor, "cat-file", "-e", commit + "^{commit}")["code"]:
                raise LabError("That snapshot is not available in this workspace.")
            return {"commit": commit, "files": {name: self._text(actor, commit, name) for name in self.files}}

    def preview_file(self, actor, name):
        with self.lock:
            if name not in ("index.html", "styles.css"):
                raise LabError("Preview is available for the bookshop sample.")
            return self._file(actor, name).read_text(encoding="utf-8")

    def _graph(self, actor, refs=None):
        rows = self._must(actor, "log", "--topo-order", "--all", "--format=%H%x1f%P%x1f%s%x1f%an", "-61").splitlines()
        commits = []
        for row in rows[:60]:
            oid, parents, message, author = row.split("\x1f", 3)
            commits.append({"id": oid, "parents": parents.split(), "message": message, "author": author})
        if refs is None:
            refs = []
            for row in self._must(actor, "for-each-ref", "--format=%(refname)%09%(objectname)", "refs/heads", "refs/remotes").splitlines():
                name, oid = row.split("\t", 1)
                refs.append({"name": name, "target": oid})
        return {"commits": commits, "refs": refs, "truncated": len(rows) > 60}

    def _repo_signature(self, actor):
        # These are small, owned fixtures. Observe native repo/worktree changes,
        # including changes made outside the gateway, without spawning Git.
        repo = self.repos / actor
        entries = []
        for path in sorted(repo.rglob("*")):
            info = path.lstat()
            # Git creates/removes index.lock during status. Directory mtimes
            # reflect that temporary bookkeeping, not a changed repository.
            entries.append((path.relative_to(repo).as_posix(), info.st_mode,
                            None if stat.S_ISDIR(info.st_mode) else
                            (info.st_size, info.st_mtime_ns, info.st_ctime_ns)))
        return tuple(entries)

    def _file_versions(self, actor):
        queries = [(version, name, prefix + name) for version, prefix in
                   (("staged", ":"), ("committed", "HEAD:")) for name in self.files]
        response = self._git(actor, "cat-file", "--batch",
                             input_data=("\n".join(query[2] for query in queries) + "\n").encode())
        if response["code"]:
            raise RuntimeError(response["output"])
        data, offset, versions = response["raw"], 0, {}
        for version, name, query in queries:
            end = data.index(b"\n", offset)
            header, offset = data[offset:end], end + 1
            if header.endswith(b" missing"):
                versions[version, name] = None
                continue
            _, kind, size = header.split()
            if kind != b"blob":
                raise RuntimeError("Expected a project file.")
            size = int(size)
            versions[version, name] = data[offset:offset+size].decode("utf-8", "replace").replace("\r\n", "\n")
            offset += size + 1
        return versions

    def _view_dependencies(self, actor, signature):
        """Partition observed files, without assuming which command changed them."""
        metadata, index, objects = [], [], {}
        prefix = "" if actor == "origin" else ".git/"
        for entry in signature:
            name, mode, _ = entry
            if stat.S_ISDIR(mode) or not name.startswith(prefix):
                continue
            name = name[len(prefix):]
            if name == "index":
                index.append(entry)
            elif re.fullmatch(r"objects/(?:[0-9a-f]{2}/(?:[0-9a-f]{38}|[0-9a-f]{62})|pack/pack-[0-9a-f]+\.(?:pack|idx|rev))", name):
                objects[name] = entry
            elif not name.startswith("logs/"):
                # HEAD, loose/packed refs, config, merge/shallow/replacement
                # metadata and unfamiliar Git files all invalidate conservatively.
                metadata.append(entry)
        return tuple(metadata), tuple(index), objects

    def _view_metadata(self, actor):
        """Read native branch/ref/history data only when its inputs change."""
        bare = actor == "origin"
        rows = self._must(actor, "for-each-ref",
                          "--format=%(refname)%09%(objectname)%09%(HEAD)%09%(upstream)%09%(upstream:short)%09%(refname:short)",
                          "refs/heads", "refs/remotes").splitlines()
        records = [row.split("\t") for row in rows]
        refs = [{"name": row[0], "target": row[1]} for row in records]
        targets = {ref["name"]: ref["target"] for ref in refs}
        current = next((row for row in records if row[2] == "*"), None)
        if current:
            branch_name, head = current[5], current[1]
        else:
            # Detached or unusual symbolic HEAD: retain native resolution.
            branch_result = self._git(actor, "symbolic-ref", "--short", "HEAD")
            branch_name = branch_result["output"] if branch_result["code"] == 0 else None
            head = self._ref(actor, "HEAD")
        tracking_name = tracking = None
        if not bare and current and current[3]:
            # A configured upstream may have no target, or be outside the ref
            # namespaces collected above. Native fallback preserves both cases.
            if current[3] in targets:
                tracking_name, tracking = current[4], targets[current[3]]
            else:
                upstream = self._git(actor, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}")
                tracking_name = upstream["output"] if upstream["code"] == 0 else None
                tracking = self._ref(actor, "@{upstream}")
        result = {"bare": bare, "head": head,
                        "branch": branch_name, "graph": self._graph(actor, refs),
                        "trackingName": tracking_name,
                        "tracking": tracking,
                        "history": self._must(actor, "log", "--oneline", "--graph", "--all", "-8"),
                        "files": {}}
        return result

    def _operation(self, actor):
        """The merge, rebase, cherry-pick or revert this workspace is in the middle of, read from .git files."""
        git = self.repos / actor / ".git"
        for folder, step, total in (("rebase-merge", "msgnum", "end"), ("rebase-apply", "next", "last")):
            if (git / folder).is_dir():
                numbers = []
                for name in (step, total):
                    try:
                        numbers.append(int((git / folder / name).read_text(encoding="utf-8").strip()))
                    except (OSError, ValueError):
                        numbers.append(None)
                return {"kind": "rebase", "step": numbers[0], "total": numbers[1]}
        for name, kind in (("MERGE_HEAD", "merge"), ("CHERRY_PICK_HEAD", "cherry-pick"), ("REVERT_HEAD", "revert")):
            if (git / name).is_file():
                return {"kind": kind, "step": None, "total": None}
        return None

    def _view(self, actor):
        signature = self._repo_signature(actor)
        cached = self._view_cache.get(actor)
        if cached and cached[0] == signature:
            # A returned before-state must not alias a future cached view.
            return copy.deepcopy(cached[1])
        metadata_key, index_key, objects = self._view_dependencies(actor, signature)
        parts = self._view_parts.get(actor)
        # Adding unreachable immutable objects (e.g. git add's blobs) cannot
        # change ref-based history. Modification/removal, including repacking,
        # needs a fresh native inspection. Keep observing the whole object store.
        objects_changed = parts is not None and any(
            objects.get(name) != entry for name, entry in parts["objects"].items())
        if not parts or parts["metadata_key"] != metadata_key or objects_changed:
            metadata = self._view_metadata(actor)
        else:
            metadata = parts["metadata"]
        result = copy.deepcopy(metadata)
        versions = None
        versions_key = (index_key, metadata["head"], metadata_key)
        bare = actor == "origin"
        if not bare:
            # Internal inspection must not refresh index stat information and
            # turn an ordinary file edit into an index-cache miss next time.
            result["status"] = self._must(actor, "--no-optional-locks", "status", "--short")
            result["operation"] = self._operation(actor)
            if not parts or parts["versions_key"] != versions_key or objects_changed:
                versions = self._file_versions(actor)
            else:
                versions = parts["versions"]
            for name in self.files:
                result["files"][name] = {
                    "working": self._file(actor, name).read_text(encoding="utf-8"),
                    "staged": versions["staged", name],
                    "committed": versions["committed", name]}
        final_signature = self._repo_signature(actor)
        if signature == final_signature:
            self._view_parts[actor] = {"metadata_key": metadata_key, "objects": objects,
                                       "metadata": metadata, "versions_key": versions_key,
                                       "versions": versions}
            self._view_cache[actor] = (final_signature, copy.deepcopy(result))
        # If a native operation changed files during collection, don't stamp
        # partially collected data with that new signature. Reinspect next time.
        return result

    def state(self):
        with self.lock:
            views = {actor: self._view(actor) for actor in ("you", "sam", "origin")}
            return {"lessonId": self.root.name, "mission": "playground", "canUndo": self.undo_available, "views": views,
                    "operation": views["you"]["operation"],
                    "complete": False, "feedback": "Explore the files and make your own changes.", "events": self.events[-40:]}


def create_lab(parent):
    return Lab(Path(parent) / uuid.uuid4().hex)
