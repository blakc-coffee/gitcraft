"""Fuzz the command parser: random and malformed input is rejected or maps to an allowed shape."""
import random
import re
import unittest
from gitcraft.engine import BRANCH, REVISION, Lab, LabError, PROJECT_FILES

FILES = tuple(PROJECT_FILES)
LAB = Lab.__new__(Lab)  # parser methods only; no repositories are created
LAB.files = FILES
SUBCOMMANDS = {"status", "diff", "log", "show", "branch", "remote", "fetch", "push", "merge", "commit", "switch",
               "add", "restore", "pull", "stash", "reflog", "reset", "revert", "cherry-pick", "rebase", "checkout"}
OPTIONS = {"--staged", "--cached", "--oneline", "--graph", "--all", "-vv", "-v", "-m", "-c", "-u", "--abort",
           "--continue", "--rebase", "--no-rebase", "--soft", "--mixed", "--hard", "--no-edit", "--force",
           "--force-with-lease", "--amend", "--", "-A", "--all", "-a", "-am", "-b", "-s"}
# Options that would make Git run programs, read other config, or go interactive.
FORBIDDEN = re.compile(r"^(?:-i|--interactive|--exec|-x|--exec=.*|-c.+|--config.*|--upload-pack.*|--receive-pack.*|"
                       r"-o|--push-option.*|--git-dir.*|--work-tree.*|-C|--template.*|--strategy.*|-s|-X.*|--hooks.*)$")
VOCAB = sorted(SUBCOMMANDS | OPTIONS) + [
    "git", "git", "git", "origin", "main", "origin/main", "HEAD", "HEAD~1", "HEAD^", "HEAD@{1}", "abc1234",
    "feature", "-i", "--interactive", "--exec", "-x", "config", "alias.st", "core.hooksPath=/tmp", "-c",
    "--upload-pack=touch", "--receive-pack", "-o", "-C", "/tmp", "..", "../secret", ";", "|", "&&", "$(whoami)",
    "`id`", "'quoted msg'", '"msg"', "msg", "README.md", "index.html", "styles.css", "file://x", "ext::sh",
    "--", "-", ".", "-A", "-am", "-b", "checkout", "HEAD:README.md", "origin/main:index.html", "~", "@{-1}", "a" * 40, "x" * 600, "\x00", "\n", "é"]


def allowed(args):
    """Invariant every accepted command must satisfy."""
    if not args or args[0] not in SUBCOMMANDS:
        return False
    message_positions = {i + 1 for i, value in enumerate(args) if value in ("-m", "-am") and args[0] in ("commit", "stash")}
    for index, value in enumerate(args[1:], start=1):
        if index in message_positions:
            continue
        if FORBIDDEN.match(value):
            return False
        if value.startswith("-") and value not in OPTIONS:
            return False
        if value == "-c" and args[0] != "switch":
            return False
        if value == "." and args != ["add", "."]:
            return False
        if not value.startswith("-") and not (value in FILES or value == "." or re.fullmatch(REVISION, value) or
                                              re.fullmatch(r"(?:HEAD|origin/main):[\w.]+", value)):
            return False
    return True


class ParserFuzzTests(unittest.TestCase):
    def check(self, command):
        try:
            args = Lab._arguments(LAB, command)
        except LabError:
            return False
        self.assertTrue(allowed(args), f"{command!r} -> {args!r}")
        return True

    def test_random_token_sequences(self):
        rng = random.Random(20261202)
        accepted = 0
        for _ in range(20000):
            tokens = [rng.choice(VOCAB) for _ in range(rng.randint(0, 6))]
            if rng.random() < 0.7:
                tokens.insert(0, "git")
            accepted += self.check(" ".join(tokens))
        self.assertGreater(accepted, 0)  # the generator does reach valid shapes

    def test_random_bytes_and_malformed_quoting(self):
        rng = random.Random(7)
        alphabet = "git -=@{}~^:/.;|&$`'\"\\ \t\x00\x1b" + "abcdefHEADorigmn0123456789"
        for _ in range(20000):
            self.check("".join(rng.choice(alphabet) for _ in range(rng.randint(0, 60))))
        for command in ("git commit -m 'unclosed", 'git commit -m "', "git \x00status", "git status\nwhoami", "git " + "a" * 600):
            with self.subTest(command=command), self.assertRaises(LabError):
                Lab._arguments(LAB, command)

    def test_dangerous_forms_are_rejected(self):
        for command in ("git rebase -i HEAD~2", "git rebase --interactive main", "git rebase --exec ls main",
                        "git rebase -x ls main", "git cherry-pick -x abc1234", "git -c core.pager=sh status",
                        "git config alias.x !sh", "git x", "git pull --upload-pack=touch origin main",
                        "git push --receive-pack=sh origin main", "git push -o x origin main", "git reset --hard",
                        "git reset --hard -q", "git branch -m -x", "git switch -c new --orphan",
                        "git stash push -p", "git revert -n abc1234", "git rebase --onto main x"):
            with self.subTest(command=command), self.assertRaises(LabError):
                Lab._arguments(LAB, command)

    def test_wider_shapes_are_accepted(self):
        for command in ("git pull", "git pull --rebase", "git stash", "git stash pop", "git stash push -m wip",
                        "git reflog", "git reset --soft HEAD~1", "git reset --hard HEAD@{2}", "git revert abc1234",
                        "git cherry-pick origin/main", "git rebase origin/main", "git rebase --continue",
                        "git rebase --abort", "git push --force-with-lease", "git push --force origin main",
                        "git branch -m events", "git branch -m old new", "git branch rescue HEAD@{1}",
                        "git commit --amend --no-edit", "git commit --amend -m 'Better message'"):
            with self.subTest(command=command):
                self.assertTrue(self.check(command))
        self.assertTrue(re.fullmatch(BRANCH, "events"))


if __name__ == "__main__":
    unittest.main()
