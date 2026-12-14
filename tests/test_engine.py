from pathlib import Path
import tempfile
import unittest
from gitcraft.engine import Lab, LabError, PROJECT_FILES

README = PROJECT_FILES["README.md"]
CHANGED = README.replace("A fictional bookshop", "A small, fictional bookshop")
LATER = README.replace("A fictional bookshop", "A cosy, fictional bookshop")


def publish_as_teammate(lab, name, text, message):
    """Dohn Joe commits and pushes through the same native gateway the learner uses."""
    lab.edit("sam", name, text)
    lab.command("sam", "git add " + name)
    lab.command("sam", f'git commit -m "{message}"')
    result = lab.command("sam", "git push origin main")
    assert result["code"] == 0, result["output"]
    return lab._must("sam", "rev-parse", "HEAD")


class LabCase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="gitcraft-test-")
        self.addCleanup(self.temp.cleanup)
        self.lab = Lab(Path(self.temp.name) / "lab")

    def working(self, actor, name):
        return (self.lab.repos / actor / name).read_text(encoding="utf-8")


class StagingTests(LabCase):
    def test_stage_then_edit_saves_the_index_not_working_file(self):
        lab = self.lab
        lab.edit("you", "README.md", CHANGED)
        lab.command("you", "git add README.md")
        lab.edit("you", "README.md", LATER)
        result = lab.command("you", 'git commit -m "Describe the shop"')
        self.assertEqual(result["code"], 0)
        # Independent inspection, not the state collector's own interpretation.
        self.assertEqual(lab._must("you", "show", "HEAD:README.md"), CHANGED.strip())
        self.assertEqual(self.working("you", "README.md"), LATER)

    def test_commit_without_staged_changes_fails(self):
        self.lab.command("you", "git add README.md")
        self.lab.edit("you", "README.md", CHANGED)
        result = self.lab.command("you", 'git commit -m "Forgot to stage"')
        self.assertNotEqual(result["code"], 0)
        self.assertEqual(self.lab._must("you", "rev-parse", "HEAD"), self.lab.base)

    def test_unstage_retains_edits_and_alternate_add_syntax_passes(self):
        self.lab.edit("you", "README.md", CHANGED)
        self.lab.command("you", "git add -- README.md")
        self.lab.command("you", "git restore --staged README.md")
        self.assertEqual(self.working("you", "README.md"), CHANGED)
        self.assertEqual(self.lab._must("you", "show", ":README.md"), README.strip())
        self.lab.command("you", "git add README.md")
        self.assertEqual(self.lab.command("you", 'git commit -m "Describe the shop"')["code"], 0)

    def test_restore_checkpoint_includes_uncommitted_and_untracked_files(self):
        self.lab.edit("you", "README.md", CHANGED)
        self.lab.command("you", "git add README.md")
        (self.lab.repos / "you" / "scratch.txt").write_text("scratch")
        self.lab.restore()
        self.assertEqual(self.working("you", "README.md"), README)
        self.assertFalse((self.lab.repos / "you" / "scratch.txt").exists())
        self.assertEqual(self.lab._must("you", "status", "--porcelain"), "")

    def test_gateway_rejects_execution_and_paths_without_changing_repo(self):
        before = self.lab._must("you", "rev-parse", "HEAD")
        for command in ["git -c core.editor=evil commit", "git add ../secret", "git add .git/config",
                        "git fetch https://example.com", "git status; whoami", "git config core.hooksPath /tmp", "git show HEAD:../secret", "git add -f README.md", "git reset --hard"]:
            with self.subTest(command=command), self.assertRaises(LabError):
                self.lab.command("you", command)
        with self.assertRaises(LabError):
            self.lab.edit("you", "../../escape", "bad")
        self.assertEqual(before, self.lab._must("you", "rev-parse", "HEAD"))


class CollaborationTests(LabCase):
    def test_push_does_not_refresh_learner_and_fetch_does_not_integrate(self):
        lab = self.lab
        original = lab._must("you", "rev-parse", "origin/main")
        sam = publish_as_teammate(lab, "README.md", CHANGED, "Describe the shop")
        self.assertEqual(lab._must("you", "rev-parse", "origin/main"), original)
        self.assertEqual(lab._must("origin", "rev-parse", "main"), sam)
        lab.command("you", "git fetch origin")
        self.assertEqual(lab._must("you", "rev-parse", "HEAD"), original)
        self.assertEqual(self.working("you", "README.md"), README)
        self.assertEqual(lab._must("you", "rev-parse", "origin/main"), sam)

    def test_rejected_push_then_merge_retains_both_intentions(self):
        lab = self.lab
        page = PROJECT_FILES["index.html"].replace("The Last Light", "A New Chapter")
        lab.edit("you", "index.html", page)
        lab.command("you", "git add index.html")
        lab.command("you", 'git commit -m "Update the shelf"')
        local = lab._must("you", "rev-parse", "HEAD")
        sam = publish_as_teammate(lab, "README.md", CHANGED, "Describe the shop")
        self.assertNotEqual(lab.command("you", "git push")["code"], 0)
        self.assertEqual(local, lab._must("you", "rev-parse", "HEAD"))
        lab.command("you", "git fetch origin")
        self.assertEqual(lab.command("you", "git merge origin/main")["code"], 0)
        self.assertEqual(lab.command("you", "git push origin main")["code"], 0)
        self.assertEqual(lab._must("origin", "show", "main:README.md"), CHANGED.strip())
        self.assertIn("A New Chapter", lab._must("origin", "show", "main:index.html"))
        self.assertEqual(lab._git("origin", "merge-base", "--is-ancestor", sam, "main")["code"], 0)

    def test_manual_teammate_workspace_commands_are_real(self):
        self.lab.edit("sam", "README.md", CHANGED)
        self.lab.command("sam", "git add README.md")
        self.assertEqual(self.lab.command("sam", 'git commit -m "Dohn Joe describes the shop"')["code"], 0)
        self.assertEqual(self.lab._must("you", "show", "HEAD:README.md"), README.strip())
        with self.assertRaises(LabError):
            self.lab.command("origin", "git status")
        with self.assertRaises(LabError):
            self.lab.edit("origin", "README.md", CHANGED)

    def test_conflict_observation_and_abort_are_native(self):
        lab = self.lab
        lab.edit("you", "README.md", LATER)
        lab.command("you", "git add README.md")
        lab.command("you", 'git commit -m "Call the shop cosy"')
        publish_as_teammate(lab, "README.md", CHANGED, "Call the shop small")
        lab.command("you", "git fetch origin")
        result = lab.command("you", "git merge origin/main")
        self.assertNotEqual(result["code"], 0)
        self.assertIn("<<<<<<<", self.working("you", "README.md"))
        self.assertEqual(lab.command("you", "git merge --abort")["code"], 0)
        self.assertEqual(self.working("you", "README.md"), LATER)

    def test_restore_rewinds_all_three_repositories_and_events(self):
        publish_as_teammate(self.lab, "README.md", CHANGED, "Describe the shop")
        self.lab.command("you", "git fetch origin")
        self.lab.restore()
        for actor in ("you", "sam", "origin"):
            self.assertEqual(self.lab._must(actor, "rev-parse", "main"), self.lab.base)
        self.assertEqual(len(self.lab.events), 0)


if __name__ == "__main__":
    unittest.main()
