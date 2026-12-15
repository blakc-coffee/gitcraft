"""Stuck-help: common beginner forms run, and refused commands name a supported alternative."""
from pathlib import Path
import re
import tempfile
import unittest
from gitcraft.engine import FORMS, Lab, LabError, PROJECT_FILES

ROOT = Path(__file__).resolve().parents[1]
PARSER = Lab.__new__(Lab)  # parser methods only; no repositories are created
PARSER.files = tuple(PROJECT_FILES)
CHANGED = PROJECT_FILES["README.md"].replace("A fictional bookshop", "A small, fictional bookshop")


def refusal(command):
    try:
        PARSER._arguments(command)
    except LabError as error:
        return error
    raise AssertionError(f"{command!r} was accepted")


class GatewayFormTests(unittest.TestCase):
    def test_common_beginner_forms_are_accepted(self):
        for command in ("git add .", "git add -A", "git add --all", 'git commit -am "Fix typo"',
                        'git commit -a -m "Fix typo"', "git checkout main", "git checkout -b idea",
                        "git status -s", "git log --graph", "git merge --continue"):
            with self.subTest(command=command):
                PARSER._arguments(command)

    def test_dangerous_and_vague_forms_stay_refused(self):
        for command in ("git reset --hard", "git restore .", "git checkout -- README.md", "git checkout HEAD~1",
                        "git checkout -b", "git commit -am", 'git commit -am ""', "git commit -a",
                        "git add -A README.md", "git add -i", "git add -p", "git checkout -p main",
                        "git checkout -b x HEAD -f", "git add . --force", "git -c x=y add .", "ls", "rm -rf ."):
            with self.subTest(command=command):
                refusal(command)

    def test_every_suggestion_is_itself_accepted(self):
        for command in ("git stauts", "git comit -m 'fix it'", "git reset --hard", "git restore .", "ls", "status",
                        "git", "git rebase -i HEAD~2", "git cherry-pick -x abc1234", "git -c core.pager=sh status",
                        "git config alias.x !sh", "git init", "git clone x", "git checkout -- index.html",
                        "git checkout HEAD~1", "git x", "git log -p", "git push origin feature/x", "git brnch",
                        "git switch feature/x", "git merge --squash idea"):
            with self.subTest(command=command):
                error = refusal(command)
                self.assertTrue(error.suggestion)
                PARSER._arguments(error.suggestion)
                self.assertIn("No command ran", str(error))
                self.assertIn(f"Did you mean `{error.suggestion}`?", str(error))

    def test_suggestions_fix_typos_and_name_the_reason(self):
        cases = {"git stauts": ("git status", "no stauts command"),
                 'git comit -m "fix it"': ('git commit -m "fix it"', "no comit command"),
                 "git reset --hard": ("git reset --hard HEAD", "Name the commit"),
                 "git restore .": ("git restore index.html styles.css README.md", "Name the files"),
                 "ls": ("git status", "shell commands such as ls"),
                 "status": ("git status", "starts with git"),
                 "git rebase -i HEAD~2": ("git rebase HEAD~2", "Interactive"),
                 "git checkout -- index.html": ("git restore index.html", "git restore"),
                 "git checkout HEAD~1": ("git show HEAD~1", "branches only")}
        for command, (suggestion, reason) in cases.items():
            with self.subTest(command=command):
                error = refusal(command)
                self.assertEqual(error.suggestion, suggestion)
                self.assertIn(reason, str(error))

    def test_catalog_examples_run_through_the_gateway(self):
        source = (ROOT / "gitcraft" / "web" / "playground.mjs").read_text(encoding="utf-8")
        catalog = source[source.index("export const commandCatalog"):source.index("].map(command=>")]
        examples = re.findall(r"\['(git [^']+)',", catalog)
        self.assertIn("git add .", examples)
        self.assertIn("git checkout -b book-list", examples)
        for command in examples:
            if command.split()[1] in ("init", "clone"):
                continue  # reference-only: these run on the learner's own computer
            with self.subTest(command=command):
                PARSER._arguments(command)

    def test_every_suggested_form_is_accepted(self):
        for form in FORMS:
            with self.subTest(form=form):
                PARSER._arguments(form)


class GatewayRunTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="gitcraft-stuck-")
        self.addCleanup(self.temp.cleanup)
        self.lab = Lab(Path(self.temp.name) / "lab")

    def test_add_all_then_commit_all_and_checkout(self):
        lab = self.lab
        lab.edit("you", "README.md", CHANGED)
        self.assertEqual(lab.command("you", "git add .")["code"], 0)
        self.assertEqual(lab._must("you", "diff", "--cached", "--name-only"), "README.md")
        self.assertEqual(lab.command("you", 'git commit -m "Describe"')["code"], 0)
        lab.edit("you", "README.md", CHANGED + "More.\n")
        self.assertEqual(lab.command("you", 'git commit -am "More"')["code"], 0)
        self.assertEqual(lab._must("you", "status", "--porcelain"), "")
        self.assertEqual(lab.command("you", "git checkout -b idea")["code"], 0)
        self.assertEqual(lab._must("you", "branch", "--show-current"), "idea")
        self.assertEqual(lab.command("you", "git checkout main")["code"], 0)
        self.assertEqual(lab._must("you", "branch", "--show-current"), "main")
        self.assertTrue(lab.undo_available)

    def test_checkout_b_counts_towards_the_branch_limit(self):
        lab = self.lab
        for number in range(11):
            lab._must("you", "branch", f"b{number}")
        with self.assertRaises(LabError):
            lab.command("you", "git checkout -b one-too-many")

    def test_merge_continue_finishes_a_resolved_conflict(self):
        lab = self.lab
        lab.command("you", "git switch -c idea")
        lab.edit("you", "README.md", CHANGED)
        lab.command("you", 'git commit -am "Idea"')
        lab.command("you", "git switch main")
        lab.edit("you", "README.md", PROJECT_FILES["README.md"].replace("A fictional bookshop", "Another bookshop"))
        lab.command("you", 'git commit -am "Main"')
        self.assertNotEqual(lab.command("you", "git merge idea")["code"], 0)
        lab.edit("you", "README.md", CHANGED)
        lab.command("you", "git add .")
        result = lab.command("you", "git merge --continue")
        self.assertEqual(result["code"], 0, result["output"])
        self.assertEqual(len(lab._must("you", "log", "-1", "--format=%P").split()), 2)

    def test_status_short_and_log_graph_are_read_only(self):
        lab = self.lab
        lab.edit("you", "README.md", CHANGED)
        lab.undo_available = False
        self.assertIn("README.md", lab.command("you", "git status -s")["output"])
        self.assertEqual(lab.command("you", "git log --graph")["code"], 0)
        self.assertFalse(lab.undo_available)



class OperationStateTests(unittest.TestCase):
    """Lab.state() says when "you" is paused in a merge, rebase, cherry-pick or revert."""
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="gitcraft-op-")
        self.addCleanup(self.temp.cleanup)
        self.lab = Lab(Path(self.temp.name) / "lab")

    def diverge(self, commits=1):
        """An idea branch and main that both change the same README line; returns the idea commit ids."""
        lab, ids = self.lab, []
        lab.command("you", "git switch -c idea")
        for number in range(commits):
            lab.edit("you", "README.md", CHANGED + f"Idea {number}.\n" if number else CHANGED)
            lab.command("you", f'git commit -am "Idea {number}"')
            ids.append(lab._must("you", "rev-parse", "HEAD"))
        lab.command("you", "git switch main")
        lab.edit("you", "README.md", PROJECT_FILES["README.md"].replace("A fictional bookshop", "Another bookshop"))
        lab.command("you", 'git commit -am "Main"')
        return ids

    def test_no_operation_by_default(self):
        state = self.lab.state()
        self.assertIsNone(state["operation"])
        self.assertIsNone(state["views"]["you"]["operation"])

    def test_merge_conflict_then_abort(self):
        self.diverge()
        self.lab.command("you", "git merge idea")
        self.assertEqual(self.lab.state()["operation"], {"kind": "merge", "step": None, "total": None})
        self.lab.command("you", "git merge --abort")
        self.assertIsNone(self.lab.state()["operation"])

    def test_rebase_reports_step_x_of_y(self):
        self.diverge(commits=2)
        self.lab.command("you", "git switch idea")
        self.lab.command("you", "git rebase main")
        self.assertEqual(self.lab.state()["operation"], {"kind": "rebase", "step": 1, "total": 2})
        self.lab.command("you", "git rebase --abort")
        self.assertIsNone(self.lab.state()["operation"])

    def test_cherry_pick_and_revert(self):
        ids = self.diverge()
        self.lab.command("you", "git cherry-pick " + ids[0][:7])
        self.assertEqual(self.lab.state()["operation"]["kind"], "cherry-pick")
        self.lab.command("you", "git cherry-pick --abort")
        self.lab.edit("you", "README.md", PROJECT_FILES["README.md"].replace("A fictional bookshop", "Third bookshop"))
        self.lab.command("you", 'git commit -am "Third"')
        self.lab.command("you", "git revert --no-edit HEAD~1")
        self.assertEqual(self.lab.state()["operation"]["kind"], "revert")



class JobPathAfterAbortAndContinue(unittest.TestCase):
    """The step guide follows git merge --abort back to the merge, and counts git merge --continue as the commit."""
    def setUp(self):
        import tempfile
        from gitcraft.incidents import create_incident_lab, load_specs
        self.temp = tempfile.TemporaryDirectory(prefix="gitcraft-path-")
        self.addCleanup(self.temp.cleanup)
        self.lab = create_incident_lab(self.temp.name, load_specs()["tagline-conflict"])
        page = self.lab.state()["views"]["you"]["files"]["index.html"]["working"]
        self.lab.edit("you", "index.html", page.replace("good read.</h1>", "good read in Leafton.</h1>"))
        for command in ("git add index.html", 'git commit -m "Tagline"', "git fetch origin"):
            self.assertEqual(self.lab.command("you", command)["code"], 0, command)
        self.assertNotEqual(self.lab.command("you", "git merge origin/main")["code"], 0)

    def done(self):
        return [step["done"] for step in self.lab.state()["incident"]["path"]]

    def test_abort_returns_the_guide_to_the_merge_step(self):
        self.assertEqual(self.done()[:5], [True] * 5)
        self.assertEqual(self.lab.command("you", "git merge --abort")["code"], 0)
        self.assertEqual(self.done(), [True] * 4 + [False] * 5)
        self.assertIsNone(self.lab.state()["operation"])

    def test_merge_continue_counts_as_committing_the_merge(self):
        page = self.lab.state()["views"]["you"]["files"]["index.html"]["working"]
        lines = [line for line in page.split("\n") if not line.startswith(("<<<<<<<", "=======", ">>>>>>>"))
                 and "good read" not in line]
        heading = lines.index("    <p class=\"shop-name\">Little Leaf Books</p>") + 1
        lines.insert(heading, '    <h1 class="tagline">Find your next good read in Leafton.</h1>')
        self.lab.edit("you", "index.html", "\n".join(lines))
        self.assertEqual(self.lab.command("you", "git add index.html")["code"], 0)
        result = self.lab.command("you", "git merge --continue")
        self.assertEqual(result["code"], 0, result["output"])
        self.assertEqual(self.done(), [True] * 8 + [False])
        self.assertEqual(self.lab.command("you", "git push")["code"], 0)
        self.assertTrue(self.lab.state()["incident"]["resolved"])



class CheckoutCountsAsSwitchInJobs(unittest.TestCase):
    def test_checkout_main_ticks_the_go_back_to_main_step(self):
        from gitcraft.incidents import create_incident_lab, load_specs
        temp = tempfile.TemporaryDirectory(prefix="gitcraft-checkout-")
        self.addCleanup(temp.cleanup)
        lab = create_incident_lab(temp.name, load_specs()["cherry-pick-fix"])
        self.assertEqual(lab.command("you", "git checkout main")["code"], 0)
        self.assertTrue(lab.state()["incident"]["path"][0]["done"])


if __name__ == "__main__":
    unittest.main()
