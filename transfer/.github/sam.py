"""Dohn Joe's scripted change for the transfer drill: wrong Saturday hours plus a story-time item.

The hours line sits exactly where the learner's ticket asks for the owner's hours,
so the two pull requests conflict in README.md once either one is merged.
"""
import sys
from pathlib import Path

EDITS = (
    ("README.md", "## Files", "Open Saturday 9:00 to 17:00.\n\n## Files"),
    ("index.html", "        <li>The Last Light</li>\n",
     "        <li>The Last Light</li>\n        <li>Saturday story time</li>\n"),
)


def main(root):
    for name, old, new in EDITS:
        path = Path(root) / name
        text = path.read_text(encoding="utf-8")
        if old not in text:
            sys.exit(f"Dohn Joe could not find {old!r} in {name}; has the template changed?")
        path.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
