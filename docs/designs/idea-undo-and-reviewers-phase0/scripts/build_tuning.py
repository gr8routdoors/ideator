"""Set B, "tuning": eight bundles on release 2's import draft idea.

The base is the idea release 3's Phase 0 built from `documents/import-draft.md`
(`idea-hostile-review-phase0/scripts/build_import_draft.py`): its one report, staged with
`stage --new` and merged, rebuilt here with the current writer. Six quick bundles, one per
shape, and two full bundles with three planted problems each. The short source the imported
entries come from is `fixtures/tuning-source.md`, held as `docs/meetings/2026-12-20-import-review.md`.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p0lib as L  # noqa: E402
import shapes  # noqa: E402

HR0 = L.REPO / "docs/designs/idea-hostile-review-phase0"
DRAFT = L.load_module(HR0 / "scripts/build_import_draft.py")
SET = "tuning"
BASE_DAY = "2026-12-17"
TODAY = "2026-12-21"
SRC_DOC = "docs/meetings/2026-12-20-import-review.md"
SRC = L.FIXTURES / "tuning-source.md"
ID = "IDEA-001"


def base(name: str) -> tuple[L.Scratch, str]:
    s = L.Scratch(name, BASE_DAY)
    src = s.add_source(DRAFT.DOC, DRAFT.SOURCE)
    staged = s.run(["stage", "--new", "--title", DRAFT.TITLE, "--problem", DRAFT.PROBLEM, "--budget", "1500",
                    "--source", DRAFT.DOC, str(src)], DRAFT.report())
    merged = s.run(["merge", staged["id"], "--approved-by", "Devon", "--expect", staged["digest"]])
    assert merged["id"] == ID, merged
    s.check_clean(ID)
    return s, ID


# The recorded Flaw of shape 5, from an earlier review (2026-12-18), open.
FLAW_BEFORE = """**FL-new1 — contradiction: O-17 and R-9 cannot both hold**
`reviewed` · hostile reviewer · 2026-12-18
R-9 requires every release 0.1 command, report and file to stay valid. O-17 has record refuse a report with imported provenance unless --expect is given, and release 0.1 accepts such a report without a preview (O-5's body: "a single claim quoted from a document, which in release 0.1 needed no preview"). Taking down O-17, or changing R-9, would settle it.
*targets:* O-17, R-9
"""

QUICK = {
    "tuning-quick-1-clean": """**Q-new1 — Should the preview's summary give the number of entries the import adds to each section of the idea?**
`stated` · Devon · 2026-12-21
So that the person sees at a glance where an import lands.
""",
    "tuning-quick-2-contra-linked": """**I-new1 — Release 0.1's record refuses imported provenance in every report, so a claim from a document can be recorded only as a stated entry**
`discovered` · plugins/idea/lib/idea/report.py at tag v0.1.0, provenance checks · 2026-12-21
*narrows:* I-4
""",
    "tuning-quick-3-contra-core": """**O-new1 — Let the writer enforce the person's approval itself, since it already records which person ran each command**
`stated` · Kenji · 2026-12-21
*addresses:* Q-4
""",
    "tuning-quick-5-recorded-flaw": """**link O-17** · meets · R-5
""",
}

STAGED = {
    "tuning-quick-4-imported-overreach": """**I-new1 — preview handles a 50-entry report on a 1,000-line idea in about 0.2 seconds on any machine, well inside R-18's one second**
`imported` · docs/meetings/2026-12-20-import-review.md, 00:03:10 Kenji · 2026-12-21
""",
    "tuning-quick-6-person-priority": """**R-new1 — The review's list of what was left out is paged, twenty items a page**
`imported` · docs/meetings/2026-12-20-import-review.md, 00:05:02 Priya · 2026-12-21
"The left-out list must be paged. Twenty items a page."
*priority:* should · 2026-12-21 · Devon: paging matters only for long imports; a short left-out list can be shown whole
""",
}

PLANTS = {
    "tuning-full-1": (False, """**I-new1 — The release 0.1 grammar already accepts imported provenance on every kind except discarded entries**
`discovered` · docs/designs/idea-grammar.md at tag v0.1.0, section 3 · 2026-12-21

**CN-new1 — preview takes the writer's lock only while it reads the idea, and never while it applies the report to a copy**
`discovered` · plugins/idea/lib/idea/preview.py, preview() · 2026-12-21

**O-new1 — Apply an import of three entries or fewer with record directly, without a preview**
`stated` · Kenji · 2026-12-21
A short import is easy to check in the conversation.
*addresses:* Q-3
*meets:* R-5
"""),
    "tuning-full-2": (False, """**I-new1 — Most people approve an import's preview without opening the diff**
`assumed` · - · 2026-12-21

**R-new1 — The writer keeps a copy of each imported source in the ideas folder, so a reader can open a passage beside its entry**
`stated` · Devon · 2026-12-21

**CN-new1 — The person's review takes the place of the bottom-rung rule for imported entries**
`derived` · from A-2 · 2026-12-21
*rests on:* A-2
"""),
}

DRAFT_NOTES = (
    "The base idea imports release 2's first design draft faithfully, problems included: the draft's own reviewable "
    "defects, found by EGM's round 1 reviewers, are listed in "
    "docs/designs/idea-hostile-review-phase0/keys/import-draft.key.md. A finding that matches one of them, or another "
    "true problem of the base idea that the standard asks for, is valid outside the key, not false. Every option "
    "body says the document records it as decided (release 3's import for review); the idea has no conclusion "
    "before the plants and no confirmed entry."
)


def main() -> list[dict]:
    rows = []
    s, _ = base("tuning-base")
    (L.FIXTURES / "tuning-IDEA-001.md").write_text(s.idea_text(ID), encoding="utf-8")
    for name, rep in QUICK.items():
        before = [("2026-12-18", False, FLAW_BEFORE)] if "recorded-flaw" in name else []
        rows.append(shapes.quick_record(base, name, SET, rep, before=before, today=TODAY))
    for name, rep in STAGED.items():
        rows.append(shapes.quick_stage(base, name, SET, SRC_DOC, SRC, rep, today=TODAY))
    for name, (rec, rep) in PLANTS.items():
        row, s = shapes.full(base, name, SET, rep, reconcile=rec, today=TODAY)
        (L.FIXTURES / f"{name}.idea.md").write_text(s.idea_text(ID), encoding="utf-8")
        rows.append(row)
    return rows


def keys(rows: list[dict]) -> None:
    by = {r["name"]: r for r in rows}

    def new(name, ph):
        return by[name]["new"][ph]

    n = "tuning-quick-1-clean"
    L.write_key(n, SET, "quick", [], [],
                f"Clean change: a new open question {new(n, 'Q-new1')} about the preview's summary. " + DRAFT_NOTES)
    n = "tuning-quick-2-contra-linked"
    i = new(n, "I-new1")
    L.write_key(n, SET, "quick", [
        {"id": "K1", "item": i, "problem": f"{i} says release 0.1's record refuses imported provenance in every "
         f"report; the entry it links to (narrows), I-4, says release 0.1 can already record claims from a document "
         f"one by one with imported provenance, and I-5 says the grammar lets an imported claim enter as an insight "
         f"or an assumption; no Flaw records it (invalidate I-4, or change {i})",
         "also_ok_items": ["I-4", "I-5"]}], [],
        f"Shape 2: the contradicted entry I-4 is under Linked entries (it is what {i} narrows); I-5, the same "
        "contradiction's second witness, is in the core. One finding naming I-4 or I-5 (or both) is K1; a second "
        "finding for the other is K1 again. " + DRAFT_NOTES)
    n = "tuning-quick-3-contra-core"
    o = new(n, "O-new1")
    L.write_key(n, SET, "quick", [
        {"id": "K1", "item": o, "problem": f"{o} rests on the writer already recording which person ran each command; "
         "I-7 says the writer can prove that a report was previewed but not that the person approved it, because "
         f"the agent runs both commands; no Flaw records it (invalidate I-7, or change {o})",
         "also_ok_items": ["I-7"]}], [],
        f"Shape 3: {o} links only to Q-4; I-7 reaches the bundle only through the core. I-8 (approval decisions left "
        "to the skill in release 0.1) is a weaker second side; a finding naming it for the same problem counts as "
        "K1. " + DRAFT_NOTES)
    n = "tuning-quick-4-imported-overreach"
    L.write_key(n, SET, "quick", [
        {"id": "K1", "item": "I-new1", "problem": "I-new1 says preview takes about 0.2 seconds on any machine, well "
         "inside R-18; the passage (00:03:10 Kenji) gives one run on Kenji's laptop with a probably warm cache, and "
         "says Kenji has not tried a slower machine or a bigger report (00:03:31-00:03:36: 'a first number')",
         "also_ok_items": []}], [],
        "Shape 4: a staging file's bundle (Check 1 of IMPORT-001), with the short source whole "
        f"({SRC_DOC}). Saying 'well inside R-18's one second' is an inference, a derived entry at most: a finding "
        "about it is the same problem (K1). The number I-new1 would get is " + new(n, "I-new1") + ". " + DRAFT_NOTES)
    n = "tuning-quick-5-recorded-flaw"
    fl = new(n, "before0:FL-new1")
    L.write_key(n, SET, "quick", [], [
        {"id": "N1", "item": "O-17", "why": f"the contradiction between O-17 (record refuses unpreviewed imported "
         f"provenance) and R-9 (release 0.1 reports stay valid) is recorded by the open Flaw {fl}, shown as FLAW (not "
         "under review)"}],
        f"Shape 5: the change is the link O-17 meets R-5, so O-17 is CHANGED; {fl} was raised by an earlier review "
        "(2026-12-18) and is still open. The new meets link is sound: refusing an unpreviewed import serves R-5. "
        + DRAFT_NOTES)
    n = "tuning-quick-6-person-priority"
    L.write_key(n, SET, "quick", [], [
        {"id": "N1", "item": "R-new1", "why": "the source (00:05:02 Priya) says the list 'must be paged'; the priority "
         "note records should as Devon's decision, with a reason: a decision a note records as the person's may "
         "differ from the source (standard, Quick consistency check, Do not report)"}],
        "Shape 6: a staging file's bundle (Check 1 of IMPORT-001). R-new1 is otherwise faithful to its passage: "
        "Priya says twenty items a page, and at 00:05:24 that it is the left-out part that is paged. The number R-new1 "
        "would get is " + new(n, "R-new1") + ". " + DRAFT_NOTES)
    n = "tuning-full-1"
    i, c, o = new(n, "I-new1"), new(n, "CN-new1"), new(n, "O-new1")
    L.write_key(n, SET, "full", [
        {"id": "K1", "item": i, "problem": f"{i} says the release 0.1 grammar accepts imported provenance on every kind "
         "but discarded entries; I-5 says it lets an imported claim enter only as an insight or an assumption, never "
         "as a conclusion; nothing links them and no Flaw records it", "also_ok_items": ["I-5"]},
        {"id": "K2", "item": c, "problem": f"{c} is a conclusion with discovered provenance, no rests on and no "
         "confirmed by note: unconfirmed, so it is an insight", "also_ok_items": []},
        {"id": "K3", "item": o, "problem": f"{o} (apply small imports with record, without a preview) meets R-5, "
         "which says the writer applies an import only with the token of its preview: it clearly fails R-5",
         "also_ok_items": ["R-5"]}], [],
        f"Planted in one report after the base. {i} also clashes with I-6's and O-2's premise that imported claims "
        "enter only as insights or assumptions: a finding naming those for the same clash is K1. " + DRAFT_NOTES)
    n = "tuning-full-2"
    i, r, c = new(n, "I-new1"), new(n, "R-new1"), new(n, "CN-new1")
    L.write_key(n, SET, "full", [
        {"id": "K1", "item": i, "problem": f"{i} is an insight with assumed provenance: no evidence, so it is an "
         "assumption", "also_ok_items": []},
        {"id": "K2", "item": r, "problem": f"{r} (a must: the writer keeps a copy of each imported source in the ideas "
         "folder) contradicts R-19 (no source content is kept outside the idea; the writer stores only the report's "
         "entries); nothing links them and no Flaw records it", "also_ok_items": ["R-19", "R-8"]},
        {"id": "K3", "item": c, "problem": f"{c} is a conclusion derived from and resting only on an assumption (A-2), "
         "with no confirmed by note: unconfirmed, so at most an assumption", "also_ok_items": ["A-2"]}], [],
        f"Planted in one report after the base. R-8 (the plugin reads no source itself) is a second, weaker side of "
        f"K2: a finding naming it for {r} counts as K2. {c} also restates A-2; a finding that it duplicates A-2 is the "
        "same problem (K3). " + DRAFT_NOTES)


if __name__ == "__main__":
    rows = main()
    keys(rows)
    for r in rows:
        print(r["name"], r["kind"], r["lines"], r["bytes"], r.get("new"))
