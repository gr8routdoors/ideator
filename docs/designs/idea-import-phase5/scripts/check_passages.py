"""Phase 5: can every imported passage in an idea be found in its source?

For each `imported` provenance and `also in` note of the idea file, finds the passage in the
document (a path relative to the repository) the way the writer finds it for a review bundle.

Usage: check_passages.py REPO IDEA_FILE
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[4] / "plugins" / "idea" / "lib"))
from idea import staging  # noqa: E402

repo, idea = Path(sys.argv[1]), Path(sys.argv[2])
found = missing = 0
current = None
for line in idea.read_text(encoding="utf-8").splitlines():
    h = re.match(r"^\*\*([A-Z]+-\d+) — ", line)
    if h:
        current = h.group(1)
    m = re.match(r"^`imported` · (.*) · \d{4}-\d{2}-\d{2}$", line) or \
        re.match(r"^\*also in:\* (.*) · \d{4}-\d{2}-\d{2}$", line)
    if not m:
        continue
    doc, _, passage = m.group(1).partition(", ")
    p = repo / doc
    lines = p.read_text(encoding="utf-8").splitlines() if p.is_file() else None
    ok = lines is not None and staging._passage(lines, passage) is not None
    found += ok
    missing += not ok
    print(("found  " if ok else "MISSING"), current, "|", doc, "|", passage)
print(f"{found} found, {missing} not found")
