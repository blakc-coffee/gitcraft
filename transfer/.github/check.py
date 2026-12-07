"""CI page check for the GitCraft transfer drill. Reads files only; never runs page code.

Same rules as the in-app CI bot (gitcraft/incidents.py page_check), so a learner
meets the same red check on GitHub as on the bench. Exit code 1 = broken page.
The job status line is information only: it never fails the build.
"""
import re
import sys
from pathlib import Path

FILES = ("index.html", "styles.css", "README.md")
MARKER = re.compile(r"^(<<<<<<<|=======|>>>>>>>)", re.M)
OWNER_HOURS = "Open Saturday 10:00 to 16:00."
SAM_WORK = "<li>Saturday story time</li>"


def page_check(files):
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


def job_status(files):
    readme, html = files.get("README.md") or "", files.get("index.html") or ""
    hours = [line for line in readme.splitlines() if line.startswith("Open Saturday")]
    if hours != [OWNER_HOURS]:
        return f"Job open: README should have exactly one hours line, {OWNER_HOURS!r} (found {hours})."
    if SAM_WORK not in html:
        return "Job open: Dohn Joe's story-time item is not here yet. Land Dohn Joe's pull request without losing it."
    return "Job delivered: the owner's hours and Dohn Joe's story time are both on this branch."


def main(root):
    files = {}
    for name in FILES:
        path = Path(root) / name
        files[name] = path.read_text(encoding="utf-8") if path.is_file() else None
    problems = page_check(files)
    for problem in problems:
        print("Page check:", problem)
    print("Page check passed." if not problems else "Page check failed.")
    print(job_status(files))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "."))
