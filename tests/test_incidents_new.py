"""Incidents 15-17 (stash, cherry-pick, release tag): two valid paths and one wrong path each."""
import unittest
from gitcraft.engine import LabError
from test_incidents import Drill
from test_incidents_more import delivered, not_delivered


class StashPull(unittest.TestCase):
    def test_pull_refuses_then_stash_pull_pop(self):
        drill = Drill(self, "stash-pull")
        self.assertIn("#fffaf0", drill.file("styles.css"))
        refused = drill.run("git pull", ok=False)
        self.assertIn("would be overwritten", refused["output"])
        drill.run("git stash")
        drill.run("git pull")
        drill.run("git stash pop")
        self.assertIn("font-size: 40px", drill.file("styles.css"))
        self.assertIn("#fffaf0", drill.file("styles.css"))
        drill.run("git add styles.css")
        drill.run('git commit -m "Warmer page background"')
        drill.run("git push")
        delivered(self, drill)
        self.assertTrue(all(step["done"] for step in drill.outcome()["path"]))

    def test_commit_first_then_pull_also_works(self):
        drill = Drill(self, "stash-pull")
        drill.run("git add styles.css")
        drill.run('git commit -m "Warmer page background"')
        drill.run("git pull")
        drill.run("git push")
        delivered(self, drill)

    def test_discarding_the_edits_is_not_delivered(self):
        drill = Drill(self, "stash-pull")
        drill.run("git restore styles.css")
        drill.run("git pull")
        not_delivered(self, drill, "Shared main has your new background")


class CherryPickFix(unittest.TestCase):
    def test_cherry_pick_by_relative_name(self):
        drill = Drill(self, "cherry-pick-fix")
        drill.run("git switch main")
        drill.run("git log --oneline events")
        drill.run("git cherry-pick events~1")
        drill.run("git push")
        delivered(self, drill)
        self.assertTrue(all(step["done"] for step in drill.outcome()["path"]))

    def test_cherry_pick_by_commit_id(self):
        drill = Drill(self, "cherry-pick-fix")
        commit = drill.lab._must("you", "rev-parse", "--short", "events~1")
        drill.run("git switch main")
        drill.run(f"git cherry-pick {commit}")
        drill.run("git push")
        delivered(self, drill)

    def test_merging_the_whole_branch_is_not_delivered(self):
        drill = Drill(self, "cherry-pick-fix")
        drill.run("git switch main")
        drill.run("git merge events")
        drill.run("git push")
        not_delivered(self, drill, "The unfinished events page is not on Shared main")


class ReleaseTag(unittest.TestCase):
    def test_pull_tag_push_tag(self):
        drill = Drill(self, "release-tag")
        drill.run("git pull")
        drill.run("git tag v1.0")
        drill.run("git tag")
        drill.run("git push origin v1.0")
        delivered(self, drill)
        self.assertTrue(all(step["done"] for step in drill.outcome()["path"]))

    def test_annotated_tag_on_fetched_main_with_push_tags(self):
        drill = Drill(self, "release-tag")
        drill.run("git fetch origin")
        drill.run("git merge origin/main")
        drill.run('git tag -a v1.0 -m "Launch"')
        drill.run("git push --tags")
        delivered(self, drill)

    def test_tag_before_pulling_is_not_delivered(self):
        drill = Drill(self, "release-tag")
        drill.run("git tag v1.0")
        drill.run("git push origin v1.0")
        not_delivered(self, drill, "Shared has a v1.0 tag on the latest main")

    def test_tags_cannot_be_deleted_or_forced(self):
        drill = Drill(self, "release-tag")
        for command in ("git tag -d v1.0", "git tag -f v1.0", "git push origin :v1.0", "git tag release", "git push --delete origin v1.0"):
            with self.subTest(command=command), self.assertRaises(LabError):
                drill.lab.command("you", command)


if __name__ == "__main__":
    unittest.main()
