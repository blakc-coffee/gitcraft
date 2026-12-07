"""Incidents 3, 4 and 6-14: two valid solution paths each, plus a wrong path that must not pass.

Outcome checks only; the tests use different command sequences to prove it.
"""
import unittest
from test_incidents import Drill


def delivered(test, drill):
    outcome = drill.outcome()
    test.assertTrue(outcome["resolved"], outcome["checks"])


def not_delivered(test, drill, label):
    outcome = drill.outcome()
    test.assertFalse(outcome["resolved"])
    test.assertIn({"label": label, "ok": False}, outcome["checks"])


class BrandColour(unittest.TestCase):
    LINE = ".shop-name { font-family: sans-serif; font-size: 14px; color: #3f6212; letter-spacing: 0.05em; }"

    def start(self):
        drill = Drill(self, "brand-colour")
        drill.edit("styles.css", "font-size: 14px; }", "font-size: 14px; color: #3f6212; }")
        drill.run("git add styles.css")
        drill.run('git commit -m "Brand green shop name"')
        return drill

    def test_merge_and_decide(self):
        drill = self.start()
        drill.run("git fetch origin")
        drill.run("git merge origin/main", ok=False)
        drill.resolve("styles.css", self.LINE)
        drill.run("git add styles.css")
        drill.run('git commit -m "Keep brand green, take Dohn Joe spacing"')
        drill.run("git push")
        delivered(self, drill)

    def test_pull_rebase_and_decide(self):
        drill = self.start()
        self.assertIn("CONFLICT", drill.run("git pull --rebase", ok=False)["output"])
        drill.resolve("styles.css", self.LINE)
        drill.run("git add styles.css")
        drill.run("git rebase --continue")
        drill.run("git push")
        delivered(self, drill)

    def test_taking_the_wrong_colour_is_not_delivered(self):
        drill = self.start()
        drill.run("git fetch origin")
        drill.run("git merge origin/main", ok=False)
        drill.resolve("styles.css", self.LINE.replace("#3f6212", "#1d4ed8"))
        drill.run("git add styles.css")
        drill.run('git commit -m "Merge"')
        drill.run("git push")
        not_delivered(self, drill, "Shared main uses the brand green")


class DeletedSection(unittest.TestCase):
    def start(self):
        drill = Drill(self, "deleted-section")
        drill.edit("index.html", "<li>The Last Light</li>", "<li>The Last Light</li>\n        <li>The Quiet Orchard</li>")
        drill.run("git add index.html")
        drill.run('git commit -m "Add The Quiet Orchard"')
        return drill, drill.file("index.html")

    def test_merge_keeping_the_section(self):
        drill, mine = self.start()
        drill.run("git fetch origin")
        drill.run("git merge origin/main", ok=False)
        drill.lab.edit("you", "index.html", mine)
        drill.run("git add index.html")
        drill.run('git commit -m "Keep the shelf list"')
        drill.run("git push")
        delivered(self, drill)

    def test_rebase_keeping_the_section(self):
        drill, mine = self.start()
        drill.run("git fetch origin")
        drill.run("git rebase origin/main", ok=False)
        drill.lab.edit("you", "index.html", mine)
        drill.run("git add index.html")
        drill.run("git rebase --continue")
        drill.run("git push")
        delivered(self, drill)


class ThreeWayFooter(unittest.TestCase):
    LINE = "    <footer>A fictional shop. A real project to experiment with. · 12 Elm Row · 01234 567890 · Open Saturdays</footer>"

    def start(self):
        drill = Drill(self, "three-way-footer")
        drill.edit("index.html", "experiment with.</footer>", "experiment with. · Open Saturdays</footer>")
        self.assertEqual(len(drill.outcome()["botCommits"]), 1)  # Dohn Joe acted on the save
        drill.run("git add index.html")
        drill.run('git commit -m "Open Saturdays"')
        self.assertEqual(len(drill.outcome()["botCommits"]), 2)  # Priya acted on the commit
        return drill

    def test_merge_all_three(self):
        drill = self.start()
        drill.run("git fetch origin")
        drill.run("git merge origin/main", ok=False)
        drill.resolve("index.html", self.LINE)
        drill.run("git add index.html")
        drill.run('git commit -m "Combine footer"')
        drill.run("git push")
        delivered(self, drill)

    def test_pull_rebase_all_three(self):
        drill = self.start()
        drill.run("git pull --rebase", ok=False)
        drill.resolve("index.html", self.LINE)
        drill.run("git add index.html")
        drill.run("git rebase --continue")
        drill.run("git push")
        delivered(self, drill)


class WrongFile(unittest.TestCase):
    def test_soft_reset_and_recommit(self):
        drill = Drill(self, "wrong-file")
        drill.run("git reset --soft HEAD~1")
        drill.run("git restore --staged styles.css")
        drill.run("git restore styles.css")
        drill.run('git commit -m "Fix typo"')
        drill.run("git push")
        delivered(self, drill)

    def test_mixed_reset_and_stage_by_name(self):
        drill = Drill(self, "wrong-file")
        drill.run("git reset --mixed HEAD~1")
        drill.run("git add README.md")
        drill.run('git commit -m "Fix typo"')
        drill.run("git push")
        delivered(self, drill)

    def test_pushing_the_whole_commit_is_not_delivered(self):
        drill = Drill(self, "wrong-file")
        drill.run("git push")
        not_delivered(self, drill, "The debug outline never reached Shared")


class CommitOnMain(unittest.TestCase):
    def test_branch_then_move_main_back(self):
        drill = Drill(self, "commit-on-main")
        drill.run("git branch events")
        drill.run("git reset --hard origin/main")
        drill.run("git switch events")
        drill.run("git push -u origin events")
        delivered(self, drill)

    def test_switch_push_then_reset(self):
        drill = Drill(self, "commit-on-main")
        drill.run("git switch -c events")
        drill.run("git push -u origin events")
        drill.run("git switch main")
        drill.run("git reset --hard HEAD~1")
        delivered(self, drill)

    def test_pushing_main_is_not_delivered(self):
        drill = Drill(self, "commit-on-main")
        drill.run("git push")
        not_delivered(self, drill, "Shared main does not have it yet")


class ResetHard(unittest.TestCase):
    def test_reflog_then_reset(self):
        drill = Drill(self, "reset-hard")
        self.assertIn("Add staff picks", drill.run("git reflog")["output"])
        drill.run("git reset --hard HEAD@{1}")
        drill.run("git push")
        delivered(self, drill)

    def test_rescue_branch_then_merge(self):
        drill = Drill(self, "reset-hard")
        drill.run("git branch rescue HEAD@{1}")
        drill.run("git merge rescue")
        drill.run("git push")
        delivered(self, drill)


class RevertBanner(unittest.TestCase):
    def banner_commit(self, drill):
        return next(c["id"] for c in drill.outcome()["botCommits"] if c["message"] == "Add sale banner")[:12]

    def test_revert(self):
        drill = Drill(self, "revert-banner")
        drill.run("git revert " + self.banner_commit(drill))
        drill.run("git push")
        delivered(self, drill)

    def test_manual_undo_commit(self):
        drill = Drill(self, "revert-banner")
        drill.edit("index.html", '\n    <p class="banner">Everything 50% off this week!</p>', "")
        drill.edit("styles.css", ".banner { color: #b3390b; }\n", "")
        drill.run("git add index.html styles.css")
        drill.run('git commit -m "Remove sale banner"')
        drill.run("git push")
        delivered(self, drill)

    def test_reset_and_force_push_is_not_delivered(self):
        drill = Drill(self, "revert-banner")
        drill.run("git reset --hard HEAD~2")
        drill.run("git push --force")
        not_delivered(self, drill, "Every teammate commit is still on Shared main")


class StaleBranch(unittest.TestCase):
    def test_merge_main_into_branch(self):
        drill = Drill(self, "stale-branch")
        drill.run("git fetch origin")
        drill.run("git merge origin/main")
        drill.run("git push -u origin events")
        delivered(self, drill)

    def test_rebase_branch_onto_main(self):
        drill = Drill(self, "stale-branch")
        drill.run("git fetch origin")
        drill.run("git rebase origin/main")
        drill.run("git push -u origin events")
        delivered(self, drill)

    def test_pushing_the_stale_branch_is_not_delivered(self):
        drill = Drill(self, "stale-branch")
        drill.run("git push -u origin events")
        not_delivered(self, drill, "Shared events includes all 6 new main commits")


class LinearHistory(unittest.TestCase):
    LINE = "    <h1>Find your next favourite read in Leafton.</h1>"

    def finish_rebase(self, drill):
        drill.resolve("index.html", self.LINE)
        drill.run("git add index.html")
        drill.run("git rebase --continue")
        drill.run("git push")

    def test_rebase_with_abort_then_continue(self):
        drill = Drill(self, "linear-history")
        drill.run("git fetch origin")
        drill.run("git rebase origin/main", ok=False)
        drill.run("git rebase --abort")
        self.assertNotIn("<<<<<<<", drill.file("index.html"))
        drill.run("git rebase origin/main", ok=False)
        self.finish_rebase(drill)
        delivered(self, drill)

    def test_pull_rebase(self):
        drill = Drill(self, "linear-history")
        drill.run("git pull --rebase", ok=False)
        self.finish_rebase(drill)
        delivered(self, drill)

    def test_merge_commit_is_not_delivered(self):
        drill = Drill(self, "linear-history")
        drill.run("git fetch origin")
        drill.run("git merge origin/main", ok=False)
        drill.resolve("index.html", self.LINE)
        drill.run("git add index.html")
        drill.run('git commit -m "Merge"')
        drill.run("git push")
        not_delivered(self, drill, "No merge commits were added to Shared main")


class ForcePushed(unittest.TestCase):
    def test_merge_and_push(self):
        drill = Drill(self, "force-pushed")
        drill.run("git fetch origin")
        drill.run("git merge origin/main")
        drill.run("git push")
        delivered(self, drill)

    def test_rebase_and_push(self):
        drill = Drill(self, "force-pushed")
        drill.run("git fetch origin")
        drill.run("git rebase origin/main")
        drill.run("git push")
        delivered(self, drill)

    def test_force_pushing_back_is_not_delivered(self):
        drill = Drill(self, "force-pushed")
        drill.run("git push --force")
        not_delivered(self, drill, "Every teammate commit is still on Shared main")


class SecretKey(unittest.TestCase):
    def remove_secret(self, drill):
        drill.edit("README.md", "Secret key: sk-test-FAKE-0000\n", "")
        drill.run("git add README.md")

    def test_amend(self):
        drill = Drill(self, "secret-key")
        self.remove_secret(drill)
        drill.run("git commit --amend --no-edit")
        drill.run("git push")
        delivered(self, drill)

    def test_soft_reset_and_recommit(self):
        drill = Drill(self, "secret-key")
        drill.run("git reset --soft HEAD~1")
        self.remove_secret(drill)
        drill.run('git commit -m "Add public payment key"')
        drill.run("git push")
        delivered(self, drill)

    def test_removing_in_a_new_commit_is_not_delivered(self):
        drill = Drill(self, "secret-key")
        self.remove_secret(drill)
        drill.run('git commit -m "Remove secret"')
        drill.run("git push")
        not_delivered(self, drill, "No commit on Shared contains the secret key")


if __name__ == "__main__":
    unittest.main()
