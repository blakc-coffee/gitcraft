"""Incident drills: each is solved by at least two different valid paths.

Checks look at outcomes on Shared (content, reachability, page check), never
at the learner's command sequence.
"""
import json
import tempfile
import unittest
from gitcraft.engine import LabError
from gitcraft.incidents import create_incident_lab, load_specs, page_check, path_progress, validate, catalogue

SPECS = load_specs()


class Drill:
    def __init__(self, test, incident):
        self.temp = tempfile.TemporaryDirectory(prefix="gitcraft-incident-")
        test.addCleanup(self.temp.cleanup)
        self.lab = create_incident_lab(self.temp.name, SPECS[incident])
        self.test = test

    def run(self, command, ok=True):
        result = self.lab.command("you", command)
        if ok is not None:
            self.test.assertEqual(result["code"] == 0, ok, f"{command}\n{result['output']}")
        return result

    def file(self, name):
        return self.lab.state()["views"]["you"]["files"][name]["working"]

    def edit(self, name, old, new):
        text = self.file(name)
        self.test.assertIn(old, text)
        self.lab.edit("you", name, text.replace(old, new))

    def resolve(self, name, resolved_line):
        """Replace every conflict block with one hand-written line."""
        out, inside = [], False
        for line in self.file(name).split("\n"):
            if line.startswith("<<<<<<<"):
                inside = True
                out.append(resolved_line)
            elif line.startswith(">>>>>>>"):
                inside = False
            elif not inside:
                out.append(line)
        self.lab.edit("you", name, "\n".join(out))

    def outcome(self):
        return self.lab.state()["incident"]


class SpecTests(unittest.TestCase):
    def test_specs_load_and_bad_specs_are_rejected(self):
        self.assertTrue({1, 2, 5} <= {spec["number"] for spec in SPECS.values()})
        good = json.loads(json.dumps(SPECS["push-rejected"]))
        for breaking in ({"hints": ["one"]},
                         {"triggers": [{"on": "timer", "actions": [{"actor": "sam", "commit": "x"}]}]},
                         {"checks": [{"type": "run_script", "label": "x"}]}, {"id": "Bad Id"}, {"level": 4},
                         {"behind": ["stranger"]}, {"checks": [{"type": "tag", "text": "release; rm", "label": "x"}]}):
            with self.subTest(breaking=breaking), self.assertRaises(ValueError):
                validate({**good, **breaking})

    def test_catalogue_has_no_spoilers(self):
        for card in catalogue(SPECS):
            self.assertNotIn("hints", card)
            self.assertNotIn("triggers", card)

    def test_catalogue_follows_the_learning_path(self):
        cards = catalogue(SPECS)
        self.assertEqual([(c["level"], c["number"]) for c in cards], sorted((c["level"], c["number"]) for c in cards))
        self.assertEqual(cards[0]["id"], "push-rejected")
        self.assertEqual({c["level"] for c in cards}, {1, 2, 3})

    def test_page_check_reads_files_only(self):
        good = {"index.html": '<link href="styles.css"><p class="a">x</p>', "styles.css": ".a{}"}
        self.assertEqual(page_check(good), [])
        self.assertTrue(page_check({**good, "styles.css": "/* .a */"}))
        self.assertTrue(page_check({**good, "index.html": good["index.html"] + "\n<<<<<<< HEAD\n"}))


class IncidentOne(unittest.TestCase):
    def start(self):
        drill = Drill(self, "push-rejected")
        drill.edit("README.md", "## Files", "Open Saturday 10:00 to 16:00.\n## Files")
        drill.run("git add README.md")
        return drill

    def test_fetch_merge_push(self):
        drill = self.start()
        drill.run('git commit -m "Add Saturday hours"')
        self.assertFalse(drill.outcome()["resolved"])
        self.assertIn("rejected", drill.run("git push", ok=False)["output"])
        drill.run("git fetch origin")
        drill.run("git merge origin/main")
        drill.run("git push")
        outcome = drill.outcome()
        self.assertTrue(outcome["resolved"], outcome["checks"])
        self.assertIn("sam", [entry["actor"] for entry in outcome["timeline"]])
        self.assertIsNotNone(outcome["review"]["graphBefore"])
        self.assertIsNotNone(outcome["review"]["graphAfter"])

    def test_feature_branch_then_merge_on_main(self):
        drill = self.start()
        drill.run("git switch -c hours")
        drill.run('git commit -m "Add Saturday hours"')
        drill.run("git switch main")
        drill.run("git fetch origin")
        drill.run("git merge origin/main")
        drill.run("git merge hours")
        drill.run("git push origin main")
        self.assertTrue(drill.outcome()["resolved"], drill.outcome()["checks"])

    def test_teammates_cannot_be_driven_and_undo_rolls_back_bots(self):
        drill = self.start()
        with self.assertRaises(LabError):
            drill.lab.command("sam", "git status")
        drill.run('git commit -m "Add Saturday hours"')
        self.assertEqual(len(drill.outcome()["botCommits"]), 1)
        drill.lab.undo()
        state = drill.outcome()
        self.assertEqual(state["botCommits"], [])
        self.assertFalse(state["triggered"])
        drill.lab.restore()
        self.assertEqual(len(drill.outcome()["chat"]), len(SPECS["push-rejected"]["chat"]))

    def test_path_follows_the_learner_step_by_step(self):
        drill = Drill(self, "push-rejected")
        done = lambda: [step["done"] for step in drill.outcome()["path"]]
        self.assertEqual(done(), [False] * 7)
        drill.edit("README.md", "## Files", "Open Saturday 10:00 to 16:00.\n## Files")
        drill.run("git add README.md")
        drill.run('git commit -m "Add Saturday hours"')
        self.assertEqual(done(), [True] * 3 + [False] * 4)
        drill.run("git push", ok=False)
        drill.run("git fetch origin")
        drill.run("git merge origin/main")
        self.assertEqual(done(), [True] * 6 + [False])
        drill.lab.undo()
        self.assertEqual(done(), [True] * 5 + [False] * 2)
        drill.run("git merge origin/main")
        drill.run("git push")
        self.assertEqual(done(), [True] * 7)
        self.assertTrue(drill.outcome()["resolved"])

    def test_path_progress_is_ordered_and_skips_at_most_one_step(self):
        path = [{"done": ["save"]}, {"done": ["add"]}, {"done": ["commit"]}, {"done": ["fetch"]}, {"done": ["push"]}]
        self.assertEqual(path_progress(path, ["fetch", "save"]), [True, False, False, False, False])
        self.assertEqual(path_progress(path, ["save", "commit"]), [True, True, True, False, False])
        self.assertEqual(path_progress(path, ["save", "push"]), [True, False, False, False, False])

    def test_hints_and_review_stay_on_the_server_until_earned(self):
        drill = Drill(self, "push-rejected")
        state = drill.outcome()
        self.assertEqual((state["hints"], state["hintCount"], state["review"]), ([], 3, None))
        for shown in (1, 2, 3, 3):
            self.assertEqual(len(drill.lab.hint()["incident"]["hints"]), shown)
        self.assertEqual(drill.outcome()["hints"], SPECS["push-rejected"]["hints"])
        drill.lab.restore()
        self.assertEqual(drill.outcome()["hints"], [])


class IncidentTwo(unittest.TestCase):
    LINE = '    <h1 class="tagline">Find your next good read in Leafton.</h1>'

    def commit_tagline(self, drill):
        drill.edit("index.html", "good read.</h1>", "good read in Leafton.</h1>")
        drill.run("git add index.html")
        drill.run('git commit -m "Tagline mentions Leafton"')

    def test_merge_and_resolve_markers(self):
        drill = Drill(self, "tagline-conflict")
        self.commit_tagline(drill)
        drill.run("git fetch origin")
        self.assertIn("CONFLICT", drill.run("git merge origin/main", ok=False)["output"])
        self.assertIn("<<<<<<<", drill.file("index.html"))
        drill.resolve("index.html", self.LINE)
        drill.run("git add index.html")
        drill.run('git commit -m "Merge tagline class"')
        drill.run("git push")
        self.assertTrue(drill.outcome()["resolved"], drill.outcome()["checks"])

    def test_unresolved_markers_pushed_are_not_accepted(self):
        drill = Drill(self, "tagline-conflict")
        self.commit_tagline(drill)
        drill.run("git fetch origin")
        drill.run("git merge origin/main", ok=False)
        drill.run("git add index.html")
        drill.run('git commit -m "Merge"')
        drill.run("git push")
        outcome = drill.outcome()
        self.assertFalse(outcome["resolved"])
        self.assertIn({"label": "No conflict markers in any file", "ok": False}, outcome["checks"])
        self.assertTrue(any(m["from"] == "ci" and "failed" in m["text"] for m in outcome["chat"]))

    def test_abort_then_branch_merge_path(self):
        drill = Drill(self, "tagline-conflict")
        drill.run("git switch -c tagline")
        self.commit_tagline(drill)
        drill.run("git switch main")
        drill.run("git fetch origin")
        drill.run("git merge origin/main")
        drill.run("git merge tagline", ok=False)
        drill.run("git merge --abort")
        drill.run("git merge tagline", ok=False)
        drill.resolve("index.html", self.LINE)
        drill.run("git add index.html")
        drill.run('git commit -m "Merge tagline"')
        drill.run("git push origin main")
        self.assertTrue(drill.outcome()["resolved"], drill.outcome()["checks"])


class IncidentFive(unittest.TestCase):
    def rename(self, drill):
        drill.edit("index.html", 'class="intro"', 'class="lead"')
        drill.edit("styles.css", ".intro {", ".lead {")
        drill.run("git add index.html styles.css")
        drill.run('git commit -m "Rename intro to lead"')

    def fix_sam_line(self, drill):
        drill.edit("index.html", '<p class="intro">New arrivals', '<p class="lead">New arrivals')
        drill.run("git add index.html")
        drill.run('git commit -m "Use lead for new arrivals"')

    def test_push_then_fix_after_ci_fails(self):
        drill = Drill(self, "class-rename")
        self.rename(drill)
        drill.run("git fetch origin")
        self.assertNotIn("CONFLICT", drill.run("git merge origin/main")["output"])
        drill.run("git push")
        outcome = drill.outcome()
        self.assertFalse(outcome["resolved"])
        self.assertTrue(any(m["from"] == "ci" and "intro" in m["text"] for m in outcome["chat"]))
        self.fix_sam_line(drill)
        drill.run("git push")
        outcome = drill.outcome()
        self.assertTrue(outcome["resolved"], outcome["checks"])
        self.assertTrue(any(m["from"] == "ci" and "passed" in m["text"] for m in outcome["chat"]))

    def test_check_before_push(self):
        drill = Drill(self, "class-rename")
        self.rename(drill)
        drill.run("git fetch origin")
        drill.run("git merge origin/main")
        self.fix_sam_line(drill)
        drill.run("git push")
        self.assertTrue(drill.outcome()["resolved"], drill.outcome()["checks"])


if __name__ == "__main__":
    unittest.main()
