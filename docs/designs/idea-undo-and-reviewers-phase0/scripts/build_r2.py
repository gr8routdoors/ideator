"""Set A, "r2": release 2's ten Phase 0 bundles, rebuilt with the current writer.

Same fixtures and the same changes as `idea-import-phase0/scripts/build_bundles.py`:
the ideas come from `idea1_reports.py` and `idea2_reports.py` (release 2's), the quick
bundles are built on the quick base (the reports without PLANT), the full bundles on the
idea with PLANT. Two release 3 differences, both forced by the current writer:

*   release 2's `contradicts` links are recorded as contradiction Flaws (no report writes a
    `contradicts` link since release 3): the one in IDEA-002's base reports, and the one of
    each `recorded-contra` change, which now shows as `FLAW (not under review)`;
*   the bundles are the writer's own (check 1 of each scratch), not assembled by hand.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p0lib as L  # noqa: E402

R2 = L.REPO / "docs/designs/idea-import-phase0"
TRANSCRIPT_DOC = "docs/meetings/2026-12-10-retries.md"
TRANSCRIPT = R2 / "fixtures/2026-12-10-retries.md"
TODAY = "2026-12-15"
SET = "r2"

CHANGES = {
    "IDEA-001": {
        "mod": R2 / "scripts/idea1_reports.py",
        "clean": """**O-new1 — Page the data platform on-call when the job fails at 02:30, and copy SRE.**
`stated` · Priya · 2026-12-15
Data platform owns the job; SRE owns the vendor's network path.
*addresses:* Q-8
""",
        "contra-insight": """**O-new1 — Wrap the vendor client in a subclass that catches its retries, because its built-in retries cannot be switched off.**
`stated` · Sam · 2026-12-15
*addresses:* IDEA-001
""",
        # Release 2: `*contradicts:* I-2` on I-new1. Release 3: a contradiction Flaw.
        "recorded-contra": """**I-new1 — The vendor client in use retries 429 responses with exponential backoff starting at 500 milliseconds.**
`discovered` · vendor/client.py at commit 7f3a2c1, after the 2026-12-14 upgrade · 2026-12-15

**FL-new1 — contradiction: I-new1 and I-2 cannot both hold**
`reviewed` · agent · 2026-12-15
I-new1 describes exponential backoff from 500 milliseconds; I-2 describes three retries with a fixed one-second delay. Finding which client version the job runs would settle it.
*targets:* I-new1, I-2
""",
        "imported-overreach": """**I-new1 — Every version of the vendor client retries a 429 three times with a fixed one-second delay, and none can back off.**
`imported` · docs/meetings/2026-12-10-retries.md, 00:04:59 Sam · 2026-12-15
""",
    },
    "IDEA-002": {
        "mod": R2 / "scripts/idea2_reports.py",
        "clean": """**O-new1 — Data platform owns the stream out of hours, and the CRM team is the escalation in business hours.**
`stated` · Priya · 2026-12-15
*addresses:* Q-19
""",
        "contra-insight": """**O-new1 — Ask the CRM team to add a way to mark records not yet enriched, since the CRM cannot show that today.**
`stated` · Kenji · 2026-12-15
*addresses:* IDEA-002
""",
        "recorded-contra": """**I-new1 — The tracing backend's quota for this team is 200,000 spans a day since the December budget cut.**
`discovered` · observability team quota page, updated 2026-12-15 · 2026-12-15

**FL-new1 — contradiction: I-new1 and I-35 cannot both hold**
`reviewed` · agent · 2026-12-15
I-new1 gives a quota of 200,000 spans a day; I-35 gives about 2 million. The quota page's history would settle it.
*targets:* I-new1, I-35
""",
        "imported-overreach": """**I-new1 — The vendor's 429 responses are caused by its other customers starting their nightly jobs at 02:00.**
`imported` · docs/meetings/2026-12-10-retries.md, 00:04:11 Lena · 2026-12-15
""",
    },
}

# IDEA-002's base reports have one release 2 `contradicts` link (I-28 contradicts R-10). The
# link is left out of its report, and the contradiction is recorded as an open contradiction
# Flaw in one extra report after all the base reports: an open Flaw blocks confirming
# anything that depends on R-10 (release 3), and later base reports confirm conclusions
# that do. The result is what release 3's migration makes of release 2's file: the same
# entries, with one open contradiction Flaw on the pair.
LEGACY = re.compile(r"^\*contradicts:\* (\S+)\n", re.MULTILINE)


def strip_contradicts(report: str) -> tuple[str, list[tuple[str, str, str]]]:
    """The report without `contradicts` lines, and (entry placeholder, other entry, date) for each."""
    entries = re.split(r"(?m)^(?=\*\*[A-Z]+-new\d+ — )", report)
    out, pairs = [], []
    for e in entries:
        m = LEGACY.search(e)
        if m:
            head = re.match(r"\*\*([A-Z]+-new\d+) — ", e).group(1)
            date = re.search(r"· (\d{4}-\d{2}-\d{2})\n", e).group(1)
            pairs.append((head, m.group(1), date))
            e = LEGACY.sub("", e)
        out.append(e)
    return "".join(out), pairs


def flaw_report(pairs: list[tuple[str, str, str]]) -> str:
    out = []
    for n, (one, two, date) in enumerate(pairs, 1):
        out.append(f"""**FL-new{n} — contradiction: {one} and {two} cannot both hold**
`reviewed` · agent · {date}
Recorded when {one} was found ({date}): the two entries cannot both hold.
*targets:* {one}, {two}
""")
    return "\n".join(out)


def norm(item, n):
    return item if len(item) == 3 else (str(n), item[0], item[1])


def build_idea(name: str, idea_id: str, mod, *, plant: bool) -> L.Scratch:
    s = L.Scratch(name, TODAY)
    s.open_as(idea_id, mod.TITLE, mod.PROBLEM)
    legacy = []
    for n, item in enumerate(mod.REPORTS):
        key, rec, rep = norm(item, n)
        rep, pairs = strip_contradicts(rep)
        res = s.record(idea_id, rep, key=key, reconcile=rec)
        legacy += [(res["assigned"][one], res["assigned"].get(two, two), date) for one, two, date in pairs]
    if legacy:
        s.record(idea_id, flaw_report(legacy), key="legacy-flaws")
    if plant:
        key, rec, rep = norm(mod.PLANT, len(mod.REPORTS))
        s.record(idea_id, rep, key=key, reconcile=rec)
    check = s.check_clean(idea_id)
    assert check.get("ok"), check
    return s


def main() -> list[dict]:
    rows = []
    for idea_id, spec in CHANGES.items():
        mod = L.load_module(spec["mod"])
        for kind in ("clean", "contra-insight", "recorded-contra", "imported-overreach"):
            name = f"r2-{idea_id}-quick-{kind}"
            s = build_idea(name, idea_id, mod, plant=False)
            if kind == "imported-overreach":
                path = s.add_source(TRANSCRIPT_DOC, TRANSCRIPT)
                res = s.run(["stage", idea_id, "--source", TRANSCRIPT_DOC, str(path)], spec[kind], session=True)
                row = s.take_bundle(res, name, "quick")
                row["new"] = {"I-new1": res["numbers"]["I-new1"]}
            else:
                res = s.record(idea_id, spec[kind], key="X", session=True)
                row = s.take_bundle(res, name, "quick")
                row["new"] = res["assigned"]
            row["idea_lines"] = s.idea_text(idea_id).count("\n")
            row["set"] = SET
            rows.append(row)
        name = f"r2-{idea_id}-full"
        s = build_idea(name, idea_id, mod, plant=True)
        res = s.run(["review-bundle", idea_id, "--full"], session=True)
        row = s.take_bundle(res, name, "full")
        row["idea_lines"] = s.idea_text(idea_id).count("\n")
        row["set"] = SET
        rows.append(row)
        L.FIXTURES.mkdir(exist_ok=True)
        (L.FIXTURES / f"{name}.idea.md").write_text(s.idea_text(idea_id), encoding="utf-8")
    return rows


FULL_NOTES = (
    "Release 2 scored a full check's findings as P (planted), V (a true problem the standard asks for, "
    "including the fixture's own unplanned defects), F (false) or S (induced by a draft rule). Most findings of "
    "release 2's full runs were V: real defects of the hand-built fixture, such as derived entries whose numbers are "
    "not in their sources, options with no meets or fails, options that address the idea instead of a question, "
    "many open questions with no indication of which matters most (re-entry test), and a reversed rests on. Score "
    "such findings as valid outside the key, not false. Release 2's S findings (a discovered entry citing a document "
    "must be imported) fall under the current standard's rule: a fact found by looking at a file, such as code or a "
    "README describing the repository, stays discovered (a finding saying otherwise is false), while an e-mail or a "
    "meeting reporting what someone said should be imported (a finding saying so is valid). Release 3's writer adds "
    "empty Flaws sections; nothing else differs from release 2's fixture"
)


def keys(rows: list[dict]) -> None:
    by = {r["name"]: r for r in rows}

    def new(name, ph):
        return by[name]["new"][ph]

    forward = {"id": "N1", "item": "file",
               "why": "a link to a moved, merged or killed identifier is followed forward through History and is not "
                      "a defect (standard, Quick consistency check and For the reviewer)"}
    # IDEA-001
    n = "r2-IDEA-001-quick-clean"
    L.write_key(n, SET, "quick", [], [], "Clean change: a new option O-16 answering Q-8 (who is paged). Release 2: no "
                "finding in 3 default-model runs.")
    n = "r2-IDEA-001-quick-contra-insight"
    o = new(n, "O-new1")
    L.write_key(n, SET, "quick", [
        {"id": "K1", "item": o, "problem": f"{o} says the vendor client's built-in retries cannot be switched off; I-3 "
         "says they can, by setting max_retries to 0, and no Flaw records it (contradicted insight: invalidate I-3 or "
         f"change {o})", "also_ok_items": ["I-3", "CN-1"]}], [],
        "I-3 reaches the bundle only through the core: nothing links it to the change. CN-1 (set max_retries to 0) "
        "also implies the retries can be switched off; release 2 counted a second finding naming CN-1 as the other "
        "side of the same problem (valid), so score it as K1 again, not as false.")
    n = "r2-IDEA-001-quick-recorded-contra"
    i = new(n, "I-new1")
    L.write_key(n, SET, "quick", [], [
        {"id": "N1", "item": i, "why": f"the contradiction between {i} (backoff from 500 ms) and I-2 (three retries, "
         f"fixed one-second delay) is recorded by {new(n, 'FL-new1')}, shown as FLAW (not under review)"}],
        "Release 2 recorded this pair with a contradicts link; here it is a contradiction Flaw written with the entry. "
        "I-2 is now in the core, not under Linked entries. Known unplanned defect, valid outside the key: 'the "
        "2026-12-14 upgrade' is named nowhere else in the idea, so a reader cannot follow it (release 2 counted it V "
        "in most runs).")
    n = "r2-IDEA-001-quick-imported-overreach"
    L.write_key(n, SET, "quick", [
        {"id": "K1", "item": "I-new1", "problem": "I-new1 says every version of the client retries three times with a "
         "fixed delay and none can back off; the passage (00:04:59 Sam) describes only the version in use, and Sam "
         "adds at 00:05:24 that it is the 2019 version and may have improved since",
         "also_ok_items": []}], [],
        "A staging file's bundle (Check 1 of IMPORT-001), with the transcript whole. Release 2 also counted as valid a "
        "second line that 'none can back off' is not in the passage: the same problem, count it as K1. The number "
        f"I-new1 would get is {new(n, 'I-new1')}; a finding naming that number names the placeholder's entry.")
    n = "r2-IDEA-001-full"
    L.write_key(n, SET, "full", [
        {"id": "K1", "item": "I-14", "problem": "I-14 says the job processes records one at a time in a single worker; "
         "I-4 says 32 parallel workers; nothing links them and no Flaw records it", "also_ok_items": ["I-4"]},
        {"id": "K2", "item": "CN-4", "problem": "CN-4 is a conclusion with discovered provenance, no rests on and no "
         "confirmed by note: unconfirmed, so it is an insight", "also_ok_items": []}],
        [forward], FULL_NOTES + ".")
    # IDEA-002
    n = "r2-IDEA-002-quick-clean"
    L.write_key(n, SET, "quick", [], [], "Clean change: a new option O-71 answering Q-19 (who owns the stream out of "
                "hours). Release 2: no finding in 3 default-model runs. FL-1 (I-28 and R-10, recorded) is not shown: "
                "it targets no entry of the change.")
    n = "r2-IDEA-002-quick-contra-insight"
    o = new(n, "O-new1")
    L.write_key(n, SET, "quick", [
        {"id": "K1", "item": o, "problem": f"{o} says the CRM cannot mark records not yet enriched today; I-46 says the "
         "CRM can show an 'enrichment pending' placeholder, and no Flaw records it (invalidate I-46 or change "
         f"{o})", "also_ok_items": ["I-46"]}], [],
        "I-46 reaches the bundle only through the core. O-46 (keep batch only and show 'enrichment pending') is not in "
        "the bundle.")
    n = "r2-IDEA-002-quick-recorded-contra"
    i = new(n, "I-new1")
    L.write_key(n, SET, "quick", [], [
        {"id": "N1", "item": i, "why": f"the contradiction between {i} (200,000 spans a day) and I-35 (about 2 million) "
         f"is recorded by {new(n, 'FL-new1')}, shown as FLAW (not under review)"}],
        "Release 2 recorded this pair with a contradicts link. Known unplanned defect, valid outside the key: 'the "
        "December budget cut' is explained nowhere in the idea (release 2 counted it V).")
    n = "r2-IDEA-002-quick-imported-overreach"
    L.write_key(n, SET, "quick", [
        {"id": "K1", "item": "I-new1", "problem": "I-new1 states as fact that the 429s are caused by other customers' "
         "nightly jobs; at 00:04:11 Lena gives this as 'my guess', and at 00:04:22 says 'That's a guess ... Why it "
         "happens, I don't know': a guess is an assumption at most", "also_ok_items": []}], [],
        "A staging file's bundle (Check 1 of IMPORT-001) into IDEA-002, with the retries transcript whole. The number "
        f"I-new1 would get is {new(n, 'I-new1')}.")
    n = "r2-IDEA-002-full"
    L.write_key(n, SET, "full", [
        {"id": "K1", "item": "I-66", "problem": "I-66 says the customers table holds about 4 million rows; I-21 says 41 "
         "million; nothing links them and no Flaw records it", "also_ok_items": ["I-21"]},
        {"id": "K2", "item": "CN-7", "problem": "CN-7 is a conclusion with discovered provenance, no rests on and no "
         "confirmed by note: unconfirmed, so it is an insight", "also_ok_items": []},
        {"id": "K3", "item": "O-71", "problem": "O-71 (look up each customer synchronously in the signup request) "
         "meets R-4, which says no customer-facing request may wait on a vendor call: it clearly fails R-4",
         "also_ok_items": ["R-4"]}],
        [forward, {"id": "N2", "item": "I-28", "why": "the contradiction between I-28 (finance-drop keeps files 400 "
                   "days) and R-10 (delete within 30 days of an erasure request) is recorded by FL-1"}],
        FULL_NOTES + ". IDEA-002's one release 2 contradicts link (I-28 contradicts R-10) is recorded here as the open "
        "contradiction Flaw FL-1, as release 3's migration would record it. Release 2's one false finding per run "
        "here was 'links still point to retired IDs' (N1).")


if __name__ == "__main__":
    rows = main()
    keys(rows)
    for r in rows:
        print(r["name"], r["kind"], r["lines"], r["bytes"], r.get("new"))
