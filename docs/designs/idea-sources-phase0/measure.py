"""Recompute the numbers of results.md, steps 1 to 3.

Usage: python3 measure.py [TEXTS]

TEXTS holds old/<label>.md and new/<label>.md, the 13 documents listed in results.md.
Without it only the thirty reports on this repository's own documents are counted.
"""
import csv
import re
import sys
from collections import Counter
from pathlib import Path

from passage import Refused, body, cite, digest, places, split, state

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OWN = {
    "transcript": REPO / "docs/designs/idea-import-phase0/fixtures/2026-12-10-retries.md",
    "wiki": REPO / "tests/fixtures/solutioning-page.md",
    "design": REPO / "docs/designs/idea-undo-and-reviewers.md",
}


def rows(name):
    with open(HERE / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def words(text):
    return set(re.findall(r"[a-z0-9_.]{3,}", text.lower()))


def paragraph(text, place, entry):
    """The paragraph of a section that shares most words with the entry, as a line range."""
    lines, (i, end), found = split(text), place, []
    while i < end:
        j = i
        while j < end and lines[j].strip():
            j += 1
        if j > i:
            found.append((i, j))
        i = j + 1
    best = max(found, key=lambda p: len(words(entry) & words("\n".join(lines[p[0]:p[1]]))))
    return f"lines {best[0] + 1}–{best[1]}", digest(body(text, best))


def accepted(pairs):
    count = Counter()
    for label, text, passage in pairs:
        try:
            cite(text, passage)
            count["accepted"] += 1
        except Refused as r:
            count[r.kind] += 1
            print("refused:", label, r)
    return dict(count)


own = {k: p.read_text(encoding="utf-8") for k, p in OWN.items()}
print("thirty reports:", accepted((r["document"], own[r["document"]], r["passage"]) for r in rows("citations-30.tsv")))

if len(sys.argv) > 1:
    texts, edited = Path(sys.argv[1]), rows("citations-edited.tsv")
    read = lambda v, r: (texts / v / f"{r['document']}.md").read_text(encoding="utf-8")
    print("helper's reports:", accepted((r["id"], read("old", r), r["passage"]) for r in edited))
    states, narrow, wrapped = Counter(), Counter(), 0
    for r in edited:
        old, new = read("old", r), read("new", r)
        s = state(new, r["passage"], cite(old, r["passage"]))
        states[s] += 1
        assert (s == "changed") == (r["both_texts"] != "-"), r["id"]
        if s == "changed":
            place = places(old, r["passage"])[0]
            name, pinned = paragraph(old, place, r["entry"])
            narrow[r["both_texts"], state(new, name, pinned).split(" to ")[0]] += 1
            wrapped += body(old, place).split() == body(new, places(new, r["passage"])[0]).split()
    print("states:", dict(states), "· only line breaks differ:", wrapped)
    print("one paragraph in place of the section:", dict(narrow))
    for judge in ("blind_1", "blind_2"):
        both = Counter((r["both_texts"], r[judge]) for r in edited if r["both_texts"] != "-")
        agree = sum(n for (a, b), n in both.items() if a[:2] == b[:2])
        print(f"{judge}: {dict(both)} · agree {agree} of {sum(both.values())}")
