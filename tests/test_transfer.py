"""M6 transfer kit: the GitHub template must match the bench and its drill must really conflict."""
import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path

from gitcraft.engine import PROJECT_FILES
from gitcraft.incidents import page_check

KIT = Path(__file__).resolve().parent.parent / "transfer"


def load(name):
    spec = importlib.util.spec_from_file_location(name, KIT / ".github" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check, sam = load("check"), load("sam")


def git(root, *args):
    result = subprocess.run(["git", "-c", "user.name=T", "-c", "user.email=t@example.invalid",
                             "-c", "init.defaultBranch=main", "-c", "core.autocrlf=false", *args],
                            cwd=root, capture_output=True, text=True)
    return result


class TransferKit(unittest.TestCase):
    def test_template_is_the_bench_project(self):
        for name, text in PROJECT_FILES.items():
            self.assertEqual((KIT / name).read_text(encoding="utf-8"), text, name)

    def test_github_check_matches_the_bench_ci_bot(self):
        broken_css = PROJECT_FILES["styles.css"].replace(".intro", ".lead")
        cases = (dict(PROJECT_FILES),
                 {**PROJECT_FILES, "README.md": "<<<<<<< HEAD\nA\n=======\nB\n>>>>>>> sam\n"},
                 {**PROJECT_FILES, "styles.css": broken_css},
                 {**PROJECT_FILES, "index.html": None})
        for files in cases:
            self.assertEqual(check.page_check(files), page_check(files))

    def test_drill_conflicts_and_has_a_delivered_ending(self):
        temp = tempfile.TemporaryDirectory(prefix="gitcraft-transfer-")
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        for name, text in PROJECT_FILES.items():
            (root / name).write_text(text, encoding="utf-8", newline="\n")
        self.assertEqual(git(root, "init").returncode, 0)
        git(root, "add", "--all")
        git(root, "commit", "-m", "Template")
        # Dohn Joe's pull request branch, made by the same script the workflow runs.
        git(root, "switch", "-c", "sam/saturday-hours")
        sam.main(root)
        git(root, "commit", "-am", "Add Saturday hours and story time")
        # The learner's ticket, merged into main first.
        git(root, "switch", "-c", "hours", "main")
        readme = root / "README.md"
        readme.write_text(readme.read_text(encoding="utf-8").replace(
            "## Files", check.OWNER_HOURS + "\n\n## Files"), encoding="utf-8", newline="\n")
        git(root, "commit", "-am", "Owner's Saturday hours")
        git(root, "switch", "main")
        self.assertEqual(git(root, "merge", "--ff-only", "hours").returncode, 0)
        self.assertIn("Job open", check.job_status({"README.md": readme.read_text(encoding="utf-8"),
                                                    "index.html": (root / "index.html").read_text(encoding="utf-8")}))
        # Dohn Joe's branch now conflicts with main in README.md.
        git(root, "switch", "sam/saturday-hours")
        merged = git(root, "merge", "main")
        self.assertNotEqual(merged.returncode, 0)
        self.assertIn("CONFLICT (content): Merge conflict in README.md", merged.stdout)
        self.assertEqual(check.main(root), 1)  # markers fail the page check
        lines, inside = [], False
        for line in readme.read_text(encoding="utf-8").split("\n"):
            if line.startswith("<<<<<<<"):
                inside = True
                lines.append(check.OWNER_HOURS)
            elif line.startswith(">>>>>>>"):
                inside = False
            elif not inside:
                lines.append(line)
        readme.write_text("\n".join(lines), encoding="utf-8", newline="\n")
        git(root, "commit", "-am", "Merge main into Dohn Joe's branch; keep the owner's hours")
        git(root, "switch", "main")
        self.assertEqual(git(root, "merge", "--no-edit", "sam/saturday-hours").returncode, 0)
        self.assertEqual(check.main(root), 0)
        files = {name: (root / name).read_text(encoding="utf-8") for name in PROJECT_FILES}
        self.assertTrue(check.job_status(files).startswith("Job delivered"), check.job_status(files))


if __name__ == "__main__":
    unittest.main()
