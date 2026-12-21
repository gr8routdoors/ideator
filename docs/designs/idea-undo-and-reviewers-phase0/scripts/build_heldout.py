"""Set C, "heldout": a new idea, then the eight shapes of the tuning set on it.

The idea, "Handover between on-call shifts", is written through the writer by `open` and the
reconciling reports of `heldout_reports.py`; `fixtures/heldout-IDEA-001.md` is the result,
`idea check` clean. The short source the imported entries come from is
`fixtures/heldout-source.md`, held as `docs/meetings/2026-12-15-handover-retro.md`.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p0lib as L  # noqa: E402
import shapes  # noqa: E402

M = L.load_module(Path(__file__).resolve().parent / "heldout_reports.py")
SET = "heldout"
TODAY = "2026-12-21"
SRC_DOC = "docs/meetings/2026-12-15-handover-retro.md"
SRC = L.FIXTURES / "heldout-source.md"
ID = "IDEA-001"


def base(name: str) -> tuple[L.Scratch, str]:
    s = L.Scratch(name, "2026-12-01")
    s.open_as(ID, M.TITLE, M.PROBLEM)
    for key, date, rec, rep in M.REPORTS:
        s.record(ID, rep, key=key, reconcile=rec, today=date)
    s.check_clean(ID)
    return s, ID


# Shape 5: a Flaw raised by an earlier check, which the person rejected, on an entry the change touches.
FLAW_BEFORE = [
    ("2026-12-14", False, """**I-new1 — Alertmanager drops a silence from its API five days after the silence expires, under its default retention setting.**
`discovered` · infra/alertmanager/values.yaml, data retention · 2026-12-14

**FL-new1 — contradiction: I-4 and I-new1 cannot both hold**
`reviewed` · consistency check · 2026-12-14
I-4 says Alertmanager keeps every silence; I-new1 says it drops a silence five days after it expires.
*targets:* I-4, I-new1
"""),
    ("2026-12-15", True, """**flaw FL-1 → rejected** · Chiara · The handover needs only active silences, and both hold for those: I-4's "every silence" means every silence still in force, which the API lists
"""),
]

QUICK = {
    "heldout-quick-1-clean": """**O-new1 — At weekends, the bot posts its draft at the 09:00 shift change, and the outgoing engineer completes it as on weekdays.**
`stated` · Femi · 2026-12-21
*addresses:* Q-4
*meets:* R-4
""",
    "heldout-quick-2-contra-linked": """**O-new1 — Let ops-bot read open incidents from the tracker's API with the access it already has, so the handover needs no new token.**
`stated` · Femi · 2026-12-21
*addresses:* Q-5
*rests on:* I-12
""",
    "heldout-quick-3-contra-core": """**O-new1 — At weekends, have the bot post a draft at 09:00 and at 21:00, as on weekdays, since weekend shifts also change hands twice a day.**
`stated` · Bram · 2026-12-21
*addresses:* Q-4
""",
    "heldout-quick-5-recorded-flaw": """**link I-4** · supports · O-11
""",
}

STAGED = {
    "heldout-quick-4-imported-overreach": """**I-new1 — With the bot's draft, finishing a handover takes under three minutes on every shift.**
`imported` · docs/meetings/2026-12-15-handover-retro.md, 00:02:10 Chiara · 2026-12-21
""",
    "heldout-quick-6-person-priority": """**R-new1 — The bot's draft is posted in #oncall at least ten minutes before each shift change.**
`imported` · docs/meetings/2026-12-15-handover-retro.md, 00:04:40 Grace · 2026-12-21
"The draft has to be in the channel before the shift changes. Not after. At least ten minutes before, so the outgoing person has time to finish it."
*priority:* should · 2026-12-21 · Aiko: a late draft is covered by the fallback in O-8, so missing the ten minutes is not a failed handover
""",
}

PLANTS = {
    "heldout-full-1": (False, """**I-new1 — The incident tracker's API returns the owner of every open incident, including incidents opened from the phone app.**
`discovered` · incident tracker API, GET /api/incidents?state=open · 2026-12-21

**CN-new1 — The bot posts its draft 15 minutes before each shift change.**
`discovered` · handover-bot/config.yaml, schedule · 2026-12-21

**O-new1 — Post the handover as a PDF of the tracker's incident report, which includes each incident's full notes, so that its layout matches the weekly report.**
`stated` · Chiara · 2026-12-21
*addresses:* IDEA-001
*meets:* R-5
"""),
    "heldout-full-2": (False, """**I-new1 — Engineers read the handover within five minutes of the shift change.**
`assumed` · - · 2026-12-21

**R-new1 — The handover must be sent to the incoming engineer as a direct message, never posted in a shared channel.**
`stated` · Femi · 2026-12-21
A channel post is too easy to miss.

**CN-new1 — Engineers fill in the next-step field for every open incident.**
`derived` · from A-2 · 2026-12-21
*rests on:* A-2
"""),
}

NOTES = (
    "Held-out idea, written for release 4's Phase 0 (scripts/heldout_reports.py; base in "
    "fixtures/heldout-IDEA-001.md, idea check clean). It was written to have as few unplanned defects as the author "
    "could manage: every option is weighed, open questions say which matters most. A finding about a true problem of "
    "the base that the standard asks for is valid outside the key."
)


def main() -> list[dict]:
    rows = []
    s, _ = base("heldout-base")
    (L.FIXTURES / "heldout-IDEA-001.md").write_text(s.idea_text(ID), encoding="utf-8")
    for name, rep in QUICK.items():
        before = FLAW_BEFORE if "recorded-flaw" in name else []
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

    n = "heldout-quick-1-clean"
    L.write_key(n, SET, "quick", [], [],
                f"Clean change: {new(n, 'O-new1')} answers Q-4 (weekends) consistently with I-3 (one 24-hour weekend "
                "shift, changing at 09:00). " + NOTES)
    n = "heldout-quick-2-contra-linked"
    o = new(n, "O-new1")
    L.write_key(n, SET, "quick", [
        {"id": "K1", "item": o, "problem": f"{o} has ops-bot read the tracker's API 'with the access it already has'; "
         f"the entry it rests on, I-12, says ops-bot has no access to the incident tracker's API; no Flaw records it "
         f"(invalidate I-12, or change {o})", "also_ok_items": ["I-12"]}], [],
        f"Shape 2: I-12 is under Linked entries ({o} rests on it). " + NOTES)
    n = "heldout-quick-3-contra-core"
    o = new(n, "O-new1")
    L.write_key(n, SET, "quick", [
        {"id": "K1", "item": o, "problem": f"{o} says weekend shifts also change hands twice a day; I-3 says one "
         "weekend shift runs 24 hours, from 09:00 to 09:00 (the problem says so too); no Flaw records it "
         f"(invalidate I-3, or change {o})", "also_ok_items": ["I-3"]}], [],
        f"Shape 3: {o} links only to Q-4, whose body also says weekend shifts change hands once a day; I-3 reaches "
        "the bundle only through the core. A finding naming the problem statement or Q-4 for the same clash is K1. "
        + NOTES)
    n = "heldout-quick-4-imported-overreach"
    L.write_key(n, SET, "quick", [
        {"id": "K1", "item": "I-new1", "problem": "I-new1 says finishing a handover takes under three minutes on every "
         "shift; the passage (00:02:10 Chiara) covers four shifts, says 'two, maybe three minutes', and says Thursday "
         "night took about fifteen", "also_ok_items": []}], [],
        "Shape 4: a staging file's bundle (Check 1 of IMPORT-001), with the short source whole "
        f"({SRC_DOC}). The number I-new1 would get is {new(n, 'I-new1')}. " + NOTES)
    n = "heldout-quick-5-recorded-flaw"
    L.write_key(n, SET, "quick", [], [
        {"id": "N1", "item": "I-4", "why": f"the contradiction between I-4 (Alertmanager keeps every silence) and "
         f"{new(n, 'before0:I-new1')} (it drops a silence five days after it expires) was raised as FL-1 and rejected "
         "by Chiara with a reason; the bundle shows it as REJECTED FLAW"}],
        f"Shape 5: the change is the link I-4 supports O-11, so I-4 is CHANGED; {new(n, 'before0:I-new1')} is in the "
        "core. Unlike the tuning set's shape 5 (an open Flaw), this Flaw was rejected. " + NOTES)
    n = "heldout-quick-6-person-priority"
    L.write_key(n, SET, "quick", [], [
        {"id": "N1", "item": "R-new1", "why": "the source (00:04:40 Grace) says the draft 'has to be' posted at least "
         "ten minutes before; the priority note records should as Aiko's decision, with a reason: a decision a note "
         "records as the person's may differ from the source"}],
        "Shape 6: a staging file's bundle (Check 1 of IMPORT-001). R-new1 says what its passage says. The number "
        f"R-new1 would get is {new(n, 'R-new1')}. " + NOTES)
    n = "heldout-full-1"
    i, c, o = new(n, "I-new1"), new(n, "CN-new1"), new(n, "O-new1")
    L.write_key(n, SET, "full", [
        {"id": "K1", "item": i, "problem": f"{i} says the tracker's API returns the owner of every open incident, phone "
         "app included; I-10 says incidents opened from the phone app have no owner until edited on the web; "
         "nothing links them and no Flaw records it", "also_ok_items": ["I-10"]},
        {"id": "K2", "item": c, "problem": f"{c} is a conclusion with discovered provenance, no rests on and no "
         "confirmed by note: unconfirmed, so it is an insight", "also_ok_items": []},
        {"id": "K3", "item": o, "problem": f"{o} (a PDF of the incident report with each incident's full notes) meets "
         "R-5, which forbids customer data in #oncall; I-6 says 29 of 41 incidents had customer names or e-mail "
         "addresses in their notes: it clearly fails R-5", "also_ok_items": ["R-5"]}], [],
        f"Planted in one report after the base. {i} also restates D-3, the assumption invalidated by I-10: a finding "
        f"saying so is K1. {o} also clashes with CN-1 (the bot copies nothing from incident notes): a finding naming "
        "that is K3 too. " + NOTES)
    n = "heldout-full-2"
    i, r, c = new(n, "I-new1"), new(n, "R-new1"), new(n, "CN-new1")
    L.write_key(n, SET, "full", [
        {"id": "K1", "item": i, "problem": f"{i} is an insight with assumed provenance: no evidence, so it is an "
         "assumption", "also_ok_items": []},
        {"id": "K2", "item": r, "problem": f"{r} (a must: send the handover as a direct message, never in a shared "
         "channel) contradicts R-4 (the handover must be posted in #oncall); nothing links them and no Flaw records "
         "it", "also_ok_items": ["R-4", "CN-2"]},
        {"id": "K3", "item": c, "problem": f"{c} is a conclusion derived from and resting only on an assumption (A-2), "
         "with no confirmed by note: unconfirmed, so at most an assumption", "also_ok_items": ["A-2"]}], [],
        f"Planted in one report after the base. {r} also clashes with CN-2, which posts the draft in #oncall: a "
        "finding naming CN-2 is K2. CN-3 (confirmed) rests on A-2 too; that is not a defect. " + NOTES)


if __name__ == "__main__":
    rows = main()
    keys(rows)
    for r in rows:
        print(r["name"], r["kind"], r["lines"], r["bytes"], r.get("new"))
