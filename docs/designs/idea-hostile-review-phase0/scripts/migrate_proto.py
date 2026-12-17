"""Prototype 2: the migration rule of idea-hostile-review.md ("Migrating release 2's
contradictions"), run on release 2 idea files built with release 2's test helper.

For each case: build the files, compute release 2's own open conflicts (document.Idea.open_conflicts,
the rule release 2's gates use), migrate by the release 3 rule, and check that
  - every open conflict release 2 counts becomes exactly one Flaw, in the idea the rule names;
  - nothing else becomes a Flaw;
  - the text is the same when the ideas are read in another order (determinism).
Writes p2/results.json and prints a table. Uses only release 2's library; writes no idea file.
"""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "plugins" / "idea" / "lib"))
sys.path.insert(0, str(ROOT / "tests"))
from idea import document  # noqa: E402
from helpers import make_idea  # noqa: E402

P = "`stated` · Devon · 2026-12-13"
FOLLOWED = ("active", "resolved")


def legacy_pairs(ideas):
    """Release 2's open conflicts, over every active idea, as unordered pairs of (idea, entry),
    with the holders of the link: {frozenset: {"holders": [(idea, entry)], ...}}."""
    load = ideas.get
    pairs = {}
    for iid in sorted(ideas):
        idea = ideas[iid]
        if idea.status != "active":
            continue
        for text in idea.open_conflicts(load, others=sorted(ideas)):
            a, b = text.split(" contradicts ")
            def node(t):
                return (t.split(" in ")[1], t.split(" in ")[0]) if " in " in t else (iid, t)
            key = frozenset([node(a), node(b)])
            pairs.setdefault(key, set()).add(node(a))   # the side carrying the link (release 2 writes a first)
    return pairs


def link_order(ideas, iid):
    """(entry, ref text) in file order for each contradicts link in idea iid: the rule's order."""
    out = []
    for e in ideas[iid].entries():
        for link in e.links("contradicts"):
            for r in link.refs:
                out.append((e.id, r))
    return out


def migrate(ideas, order=None):
    pairs = legacy_pairs(ideas)
    placed = {}
    for key, holders in pairs.items():
        sides = sorted(key)
        status = {i: ideas[i].status for i, _ in sides}
        ids = {i for i, _ in sides}
        if len(ids) == 1:
            home = sides[0][0]
        else:
            active = [i for i in ids if status[i] == "active"]
            if len(active) == 1:
                home = active[0]
            else:
                holding = sorted({h[0] for h in holders})
                home = holding[0]          # the idea carrying the link; both carry: lower-numbered
        placed.setdefault(home, []).append((key, holders))
    result = {}
    for iid in sorted(placed):
        idea = ideas[iid]
        pos = {}
        for n, (ent, _) in enumerate(link_order(ideas, iid)):
            pos.setdefault(ent, n)
        def sort_key(item):
            key, holders = item
            local = [h for h in holders if h[0] == iid]
            if local:
                return (0, "", min(pos.get(h[1], 1e9) for h in local))
            return (1, min(h[0] for h in holders), min(pos.get(h[1], 1e9) for h in holders))
        flaws = []
        for k, (key, holders) in enumerate(sorted(placed[iid], key=sort_key), 1):
            first = sorted(holders, key=lambda h: (h[0] != iid, h[0], pos.get(h[1], 1e9)))[0]
            second = [s for s in sorted(key) if s != first][0]
            name = lambda n: n[1] if n[0] == iid else f"{n[1]} in {n[0]}"
            body = (f"Recorded in release 2 by the contradicts links on {name(first)} and {name(second)}."
                    if len(holders) == 2 else f"Recorded in release 2 by the contradicts link on {name(first)}.")
            flaws.append({"flaw": f"FL-{k}", "targets": [name(first), name(second)],
                          "headline": f"{name(first)} and {name(second)} cannot both hold", "body": body})
        result[iid] = flaws
    return result, pairs


def I(iid, status="active", **kw):
    return iid, document.parse(make_idea(id=iid, status=status, **kw))


def cases():
    yield "within one idea", dict([
        I("IDEA-001", I=[f"I-3 — Cap is five.\n{P}\n*contradicts:* CN-1"], CN=[f"CN-1 — Cap is three.\n{P}"])]), \
        {"IDEA-001": [["I-3", "CN-1"]]}
    yield "both sides linked, one idea", dict([
        I("IDEA-001", I=[f"I-1 — A.\n{P}\n*contradicts:* I-2", f"I-2 — Not A.\n{P}\n*contradicts:* I-1"])]), \
        {"IDEA-001": [["I-1", "I-2"]]}
    yield "across two active, link on one", dict([
        I("IDEA-002", I=[f"I-1 — X.\n{P}"]),
        I("IDEA-003", I=[f"I-4 — Not X.\n{P}\n*contradicts:* I-1 in IDEA-002"])]), \
        {"IDEA-003": [["I-4", "I-1 in IDEA-002"]]}
    yield "across two active, both linked", dict([
        I("IDEA-002", I=[f"I-1 — X.\n{P}\n*contradicts:* I-4 in IDEA-003"]),
        I("IDEA-003", I=[f"I-4 — Not X.\n{P}\n*contradicts:* I-1 in IDEA-002"])]), \
        {"IDEA-002": [["I-1", "I-4 in IDEA-003"]]}
    yield "active and resolved, link on resolved", dict([
        I("IDEA-004", I=[f"I-2 — Y.\n{P}"]),
        I("IDEA-005", "resolved", CN=[f"CN-1 — Not Y.\n{P}\n*contradicts:* I-2 in IDEA-004"])]), \
        {"IDEA-004": [["CN-1 in IDEA-005", "I-2"]]}
    yield "both linked in one idea, file order not ID order", dict([
        I("IDEA-013", I=[f"I-2 — R.\n{P}\n*contradicts:* CN-1"], CN=[f"CN-1 — Not R.\n{P}\n*contradicts:* I-2"])]), \
        {"IDEA-013": [["I-2", "CN-1"]]}
    yield "two resolved ideas", dict([
        I("IDEA-006", "resolved", I=[f"I-1 — Z.\n{P}"]),
        I("IDEA-007", "resolved", I=[f"I-1 — Not Z.\n{P}\n*contradicts:* I-1 in IDEA-006"])]), {}
    yield "active and abandoned", dict([
        I("IDEA-008", I=[f"I-1 — W.\n{P}\n*contradicts:* I-1 in IDEA-009"]),
        I("IDEA-009", "abandoned", I=[f"I-1 — Not W.\n{P}"])]), {}
    yield "a side no longer standing", dict([
        I("IDEA-010", I=[f"I-2 — V.\n{P}\n*contradicts:* I-1"],
          D=[f"D-1 — Not V.\n{P}"], history=[("I-1", "D-1", "invalidated", "Devon: wrong")])]), {}
    yield "a side moved, followed forward", dict([
        I("IDEA-011", O=[], I=[f"I-2 — U.\n{P}\n*contradicts:* O-1", f"I-5 — Not U.\n{P}"],
          history=[("O-1", "I-5", "promoted", "Devon: tested")])]), \
        {"IDEA-011": [["I-2", "I-5"]]}
    yield "two pairs in one idea, file order", dict([
        I("IDEA-012", I=[f"I-1 — P.\n{P}\n*contradicts:* I-4", f"I-2 — Q.\n{P}", f"I-4 — Not P.\n{P}"],
          CN=[f"CN-1 — Not Q.\n{P}\n*contradicts:* I-2"])]), \
        {"IDEA-012": [["I-1", "I-4"], ["CN-1", "I-2"]]}


def main():
    rows, ok_all = [], True
    for name, ideas, expected in cases():
        r1, pairs = migrate(ideas, sorted(ideas))
        order = list(ideas)
        random.Random(1).shuffle(order)
        r2, _ = migrate(dict(reversed(list(ideas.items()))), order)   # read in another order
        got = {k: [f["targets"] for f in v] for k, v in r1.items() if v}
        nflaws = sum(len(v) for v in r1.values())
        ok = got == expected and nflaws == len(pairs) and json.dumps(r1, sort_keys=True) == json.dumps(r2, sort_keys=True)
        ok_all &= ok
        rows.append({"case": name, "release2_open_conflicts": len(pairs), "flaws": nflaws,
                     "placed": got, "expected": expected, "deterministic": r1 == r2, "pass": ok, "text": r1})
        print(f"{'PASS' if ok else 'FAIL'}  {name}: release 2 counts {len(pairs)}, Flaws {nflaws}, {got}")
    out = Path(__file__).resolve().parent.parent / "p2" / "results.json"
    out.write_text(json.dumps(rows, indent=1) + "\n")
    print("all pass" if ok_all else "FAILURES")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
