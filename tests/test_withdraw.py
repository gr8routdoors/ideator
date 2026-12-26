"""Release 4, Phase 3: `withdraw`, correcting imports and `stage --withdraw-from`
(idea-undo-and-reviewers.md, "Correcting imports", "Generated correcting imports", "Checks,
findings and gates"; CUJ 19 and 21)."""

from __future__ import annotations

import json
import time
import unittest
from collections.abc import Iterable
from typing import Any

from idea import review
from idea.apply import Refused, Result, apply_report
from idea.check import Problem, check_idea, failures
from idea.document import Idea, Ref, parse, render
from idea.report import ReportError, parse_report

from tests import test_gates as gates
from tests.helpers import WIKI, Repo, imported, make_idea, page_with, temp_repo, with_source
from tests.test_merged import (
    ADDS,
    MOVES,
    REVIEWED,
    S1,
    digest,
    files,
    full_check,
    imp,
    in_process,
    merge,
    ok,
    record_dir,
    refused,
    settle,
    setup,
    sfile,
    staged,
    target_idea,
    undo,
)

TODAY = "2026-12-15"
ST = f"`stated` · Devon · {TODAY}"


def rec(text: str, report: str, others: Iterable[str] = (), *, staged_file: bool = True) -> tuple[Idea, Result]:
    """Apply a report as a merge applies a staging file's (in process)."""
    ideas = {o.id: o for o in (parse(t) for t in others)}
    new, res = apply_report(
        parse(text),
        parse_report(report),
        reconcile=True,
        load=ideas.get,
        today=TODAY,
        others=list(ideas),
        staged=staged_file,
    )
    assert render(parse(render(new))) == render(new)
    return new, res


def refusal(text: str, report: str, others: Iterable[str] = (), *, staged_file: bool = True) -> str:
    try:
        rec(text, report, others, staged_file=staged_file)
    except (Refused, ReportError) as ex:
        return str(ex)
    raise AssertionError("not refused")


def row(idea: Idea, ident: str) -> tuple[str, str, str, str]:
    r = next(r for r in idea.history if r.old == ident)
    return (r.old, r.new, r.op, r.note)


def results(idea: Idea, others: Iterable[str] = ()) -> list[Problem]:
    ideas = {o.id: o for o in (parse(t) for t in others)}
    return check_idea(idea, ideas.get)


EVERY = make_idea(
    R=["R-1 — A run finishes in 30 minutes.\n*priority:* must · 2026-12-13 · stated"],
    A=["A-1 — The vendor keeps its limits.\n`assumed` · - · 2026-12-13"],
    Q=["Q-2 — Which queue?"],
    Qr=["Q-1 — Which layer retries?\n*answered by:* CN-1"],
    O=["O-1 — Retry in the job.\n*addresses:* Q-2"],
    I=["I-1 — The client retries three times.", "I-2 — The queue is FIFO."],
    CN=["CN-1 — Retry in the job layer.\n*rests on:* I-1"],
    RK=["RK-1 — Rate limits.\n*threatens:* O-1"],
    D=["D-1 — Retry forever."],
    history=[("O-9", "D-1", "killed", "never ends")],
)
KINDS = {
    "R-1": "A run finishes in 30 minutes.",
    "A-1": "The vendor keeps its limits.",
    "Q-2": "Which queue?",
    "Q-1": "Which layer retries?",
    "O-1": "Retry in the job.",
    "I-2": "The queue is FIFO.",
    "CN-1": "Retry in the job layer.",
    "RK-1": "Rate limits.",
    "D-1": "Retry forever.",
}


# ------------------------------------------------------------------ the directive, in process


class WithdrawTest(unittest.TestCase):
    def test_each_kind_and_section(self):
        before = parse(EVERY)
        for ident, headline in KINDS.items():
            with self.subTest(ident):
                new, res = rec(EVERY, f"**withdraw {ident}** · Priya · the notes were a draft\n")
                self.assertIsNone(new.get(ident))
                self.assertEqual(
                    row(new, ident), (ident, "-", "withdrawn", f'Priya: the notes were a draft (was: "{headline}")')
                )
                self.assertEqual(res.changed[0][0], ident)
                self.assertTrue(res.changed[0][1].startswith("withdrawn"))
                self.assertFalse(res.progress)
                self.assertEqual(new.header["movements"], before.header["movements"])
                self.assertEqual(new.header["last_progress"], before.header["last_progress"])
                self.assertEqual(new.withdrawn_as(ident), ident)
                self.assertEqual(failures(results(new)), [])

    def test_refusals(self):
        cases = [
            (target_idea(), "**withdraw FL-1** · Priya · x\n", "FL-1 is a Flaw; a Flaw is rejected instead"),
            (EVERY, "**withdraw I-new1** · Priya · x\n", "a staged entry is never withdrawn"),
            (EVERY, "**withdraw I-9** · Priya · x\n", "I-9"),
            (
                make_idea(Q=["Q-1 — Which?\n*forked to:* IDEA-003"]),
                "**withdraw Q-1** · Priya · x\n",
                "Q-1 was forked to IDEA-003",
            ),
            (
                make_idea(I=["I-1 — x.\n*invalidates:* I-5 in IDEA-002"]),
                "**withdraw I-1** · Priya · x\n",
                "I-1 took down I-5 in IDEA-002 while that idea was resolved",
            ),
            (
                make_idea(I=["I-1 — x.\n*kills:* O-2 in IDEA-002"]),
                "**withdraw I-1** · Priya · x\n",
                "I-1 took down O-2 in IDEA-002 while that idea was resolved",
            ),
            (
                make_idea(D=["D-1 — gone.\n*invalidated by:* 2026-12-13 · I-9 in IDEA-002"]),
                "**withdraw D-1** · Priya · x\n",
                "D-1 was taken down from IDEA-002 while that idea was resolved",
            ),
            (
                make_idea(I=["I-1 — x.\n*set aside:* 2026-12-13 · killed by I-9 in IDEA-002"]),
                "**withdraw I-1** · Priya · x\n",
                "I-1 was taken down from IDEA-002 while that idea was resolved",
            ),
        ]
        for text, report, want in cases:
            with self.subTest(report=report, want=want):
                self.assertIn(want, refusal(text, report))

    def test_only_at_a_merge(self):
        self.assertIn(
            "'withdraw' is accepted only from a staging file, at its merge",
            refusal(EVERY, "**withdraw I-2** · Priya · x\n", staged_file=False),
        )

    def test_link_to_an_entry_the_same_report_withdraws(self):
        new_entry = f"**withdraw I-1** · Priya · x\n**I-new1 — z.**\n{ST}\n*supports:* I-1\n"
        self.assertIn("I-new1 links to I-1, which this import withdraws", refusal(EVERY, new_entry))
        self.assertIn(
            "I-2 links to I-1, which this import withdraws",
            refusal(EVERY, "**withdraw I-1** · Priya · x\n**link I-2** · supports · I-1\n"),
        )
        # A correction supersedes an entry it does not withdraw.
        _, res = rec(EVERY, f"**I-new1 — The client retries twice.**\n{ST}\n*supersedes:* I-1\n")
        self.assertEqual(res.set_aside, ["I-1"])

    def test_set_aside_entry_whose_setter_is_withdrawn(self):
        text = make_idea(I=["I-1 — old.\n*set aside:* 2026-12-13 · superseded by I-2", "I-2 — new.\n*supersedes:* I-1"])
        new, _ = rec(text, "**withdraw I-2** · Priya · wrong\n")
        self.assertEqual(failures(results(new)), [])
        self.assertIn("set aside", "\n".join(t.render() for t in new.entry("I-1").tail))

    def test_risk_whose_threatened_entries_are_withdrawn(self):
        new, _ = rec(EVERY, "**withdraw O-1** · Priya · x\n")
        self.assertIn("RK-1", new.gone_risks(None))
        self.assertIn("risk-targets-gone", [p.code for p in results(new)])

    def test_flaw_fixed_by_a_withdrawn_target(self):
        text = make_idea(I=["I-1 — a.", "I-2 — b."], FL=[f"FL-1 — error: I-2 is wrong\n{REVIEWED}\n*targets:* I-2"])
        new, _ = rec(text, "**withdraw I-2** · Priya · wrong\n**flaw FL-1 → fixed by I-2** · Priya · withdrawn\n")
        self.assertIn("FL-1", [f.id for f in new.sections["FLf"]])
        self.assertEqual(failures(results(new)), [])
        # A fix that is not a target does not stand once withdrawn.
        other = make_idea(I=["I-1 — a.", "I-2 — b."], FL=[f"FL-1 — error: I-1 is wrong\n{REVIEWED}\n*targets:* I-1"])
        self.assertIn(
            "I-2 was not added or changed by this report, and an existing entry is not a fix",
            refusal(other, "**withdraw I-2** · Priya · wrong\n**flaw FL-1 → fixed by I-2** · Priya · withdrawn\n"),
        )

    def test_answer_again_in_the_same_report(self):
        text = make_idea(Qr=["Q-1 — Which?\n*answered by:* I-1"], I=["I-1 — x.", "I-2 — y."])
        new, res = rec(text, "**withdraw I-1** · Priya · r\n**answer Q-1 by I-2**\n")
        q = new.entry("Q-1")
        self.assertTrue(q.resolved)
        self.assertEqual([t.render() for t in q.tail], ["*answered by:* I-1", "*answered by:* I-2"])
        self.assertEqual(res.reopened, [])
        # Without the withdraw first, the question is not open.
        self.assertIn("answer needs an open question", refusal(text, "**answer Q-1 by I-2**\n"))

    def test_reopened_and_readded_questions_and_flaws(self):
        text = target_idea(FLf=[f"FL-6 — gap: No owner\n{REVIEWED}\n*fixed by:* 2026-12-13 · I-1 · Devon · named"])
        new, res = rec(text, "**withdraw I-1** · Priya · the vendor page was wrong\n")
        self.assertEqual(res.reopened, ["Q-1"])
        self.assertEqual(res.readded, [{"id": "Q-10", "from": "Q-9"}])
        self.assertEqual(res.reopened_flaws, ["FL-6"])
        self.assertIn("*reopened:* 2026-12-15 · answer now -", new.entry("Q-1").render())
        self.assertIn("*reopened:* 2026-12-15 · answer now -", new.entry("Q-10").render())
        self.assertIn("*reopened:* 2026-12-15 · fix now -", new.entry("FL-6").render())
        # Reopened and re-added questions no longer cite the answer: nothing is named as linking.
        self.assertEqual(res.changed, [("I-1", "withdrawn", 1)])
        self.assertEqual(failures(results(new)), [])
        again = parse(render(new))
        self.assertEqual(render(again), render(new))
        self.assertIsNone(again.answer_now(Ref("I-1"), None))

    def test_pruned_flaw_readded(self):
        text = make_idea(
            I=["I-1 — x.", "I-2 — y."],
            history=[("FL-1", "I-1", "pruned", "hostile reviewer; gap: No owner")],
        )
        new, res = rec(text, "**withdraw I-1** · Priya · r\n")
        self.assertEqual(res.readded_flaws, [{"id": "FL-2", "from": "FL-1"}])
        self.assertIn("*reopened:* 2026-12-15 · fix now -", new.entry("FL-2").render())
        self.assertEqual(failures(results(new)), [])

    def test_following_forward_stops_at_the_row(self):
        text = make_idea(I=["I-1 — x.", "I-2 — y."], history=[("I-3", "I-2", "merged", "the same")])
        new, _ = rec(text, "**withdraw I-2** · Priya · r\n")
        self.assertEqual(new.withdrawn_as("I-3"), "I-2")
        self.assertTrue(new.withdrawn("I-3"))
        self.assertTrue(new.ref_withdrawn(Ref("I-3"), None))
        traced = new.traced(Ref("I-3"), None)
        assert traced is not None
        self.assertEqual((traced.ident, traced.live), ("I-2", False))
        self.assertIsNone(new.withdrawn_as("I-1"))

    def test_effects_linkers_and_the_conclusion_warning(self):
        text = make_idea(
            I=["I-1 — x.", "I-2 — y.\n`derived` · from I-1 · 2026-12-13", "I-3 — z.\n*supports:* I-1"],
            CN=["CN-1 — Do it.\n*rests on:* I-2\n*confirmed by:* Devon · 2026-12-13"],
        )
        new, res = rec(text, "**withdraw I-1** · Priya · r\n")
        self.assertEqual(res.changed, [("I-1", "withdrawn, linked from I-2, I-3", 1)])
        self.assertEqual(res.warnings, ["CN-1 rests on I-1, which was withdrawn; correct or demote CN-1"])
        self.assertIn(("warning", "rests-on-withdrawn", "CN-1"), [(p.severity, p.code, p.entry) for p in results(new)])


# ------------------------------------------------------------------ through bin/idea


def withdraw_from(r: Repo, source: str, *extra: str, stdin: str = "") -> tuple[int, Any, str]:
    return r.run("stage", *extra, "--withdraw-from", source, stdin=stdin, session=S1)


def with_answer_elsewhere(r: Repo) -> None:
    """IDEA-002 answers a question with I-6 in IDEA-001 (the insight ADDS creates)."""
    other = make_idea(
        id="IDEA-002", title="Billing", Qr=["Q-1 — Does the vendor bill retries?\n*answered by:* I-6 in IDEA-001"]
    )
    r.write_raw("IDEA-002", other)
    ok(r.run("--no-auto-check", "adopt", "IDEA-002", session=S1))


def findings_of(r: Repo, idea_id: str = "IDEA-001") -> list[dict[str, Any]]:
    return json.loads((r.ideas / ".review" / idea_id / "findings.json").read_text())["findings"]


class CorrectingImportTest(unittest.TestCase):
    def test_refused_in_record(self):
        with temp_repo() as r:
            setup(r)
            for extra in ((), ("--reconcile",)):
                out = refused(r.run("record", "IDEA-001", *extra, stdin="**withdraw I-3** · Priya · x\n", session=S1))
                self.assertEqual(
                    out["error"], "report line 1: 'withdraw' is accepted only from a staging file, at its merge"
                )
                self.assertIn("--withdraw-from IMPORT-NNN", out["hint"])

    def test_refused_in_a_hostile_review(self):
        with temp_repo() as r:
            setup(r)
            ok(r.run("stage", "IDEA-001", "--hostile", session=S1))
            out = refused(r.run("record", "IMPORT-001", stdin="**withdraw I-3** · Priya · x\n", session=S1))
            self.assertIn("IMPORT-001 is a hostile review, which holds only Flaws", out["error"])

    def test_merged_then_quickly_undone_byte_for_byte(self):
        """Withdraws, a reopened and a re-added question, a reopened Flaw, and a finding on the
        withdrawn entry marked, all put back by the quick undo."""
        text = target_idea(FLf=[f"FL-6 — gap: No owner\n{REVIEWED}\n*fixed by:* 2026-12-13 · I-1 · Devon · named"])
        with temp_repo() as r:
            setup(r, text)
            out = staged(r, "**withdraw I-1** · Priya · the vendor page was wrong\n**withdraw I-3** · Priya · same\n")
            self.assertEqual(out["reopens"], ["Q-1"])
            self.assertEqual(out["readds"], [{"id": "Q-10", "from": "Q-9"}])
            self.assertEqual(out["flaws_reopened"], ["FL-6 (fix now -)"])
            before = files(r)
            rc = ok(merge(r))
            self.assertIs(rc["undo"], True)
            merged = r.read("IDEA-001")
            self.assertIn("| I-1 | - | withdrawn | 2026-12-15 | Priya: the vendor page was wrong (was:", merged)
            self.assertIn("*reopened:* 2026-12-15 · fix now -", merged)
            record = json.loads((record_dir(r) / "record.json").read_text())
            self.assertEqual(record["created"], [])
            ok(undo(r, 1, "--approved-by", "Priya"))
            self.assertEqual(files(r), before)
            self.assertEqual(r.run("check")[0], 0)

    def test_generated_import_merged_then_undone(self):
        with temp_repo() as r:
            setup(r)
            staged(r, ADDS)
            ok(merge(r))
            with_answer_elsewhere(r)
            out = ok(withdraw_from(r, "IMPORT-001", "IDEA-001"))
            settle(r, out, "IMPORT-002")
            before = files(r, ["IDEA-001", "IDEA-002"], ["IMPORT-002"])
            ok(merge(r, 2))
            ok(undo(r, 2, "--approved-by", "Priya"))
            self.assertEqual(files(r, ["IDEA-001", "IDEA-002"], ["IMPORT-002"]), before)

    def test_findings_marked_withdrawn(self):
        with temp_repo() as r:
            setup(r)
            staged(r, ADDS)
            ok(merge(r))
            out = ok(withdraw_from(r, "IMPORT-001", "IDEA-001"))
            settle(r, out, "IMPORT-002")
            # A full check of IDEA-001 started before the merge reports after it.
            check = ok(r.run("review-bundle", "IDEA-001", "--full", session=S1))["review"]["check"]
            ok(merge(r, 2))
            recorded = ok(
                r.run(
                    "findings",
                    "IDEA-001",
                    "--record",
                    str(check),
                    stdin="I-6 | it overreaches | drop it\nR-1 | unclear | say more\n",
                    session=S1,
                )
            )
            self.assertEqual(
                [(f["item"], f["status"], f["how"]) for f in recorded["recorded"]],
                [("I-6", "withdrawn", "withdrawn before the check reported"), ("R-1", "open", None)],
            )
            self.assertEqual(recorded["open"], 1)
            part = "\n".join(review.findings_part(in_process(r), "IDEA-001"))
            self.assertNotIn("I-6", part)
            self.assertIn("R-1 | unclear | open", part)

    def test_open_finding_marked_at_the_merge(self):
        with temp_repo() as r:
            setup(r)
            staged(r, ADDS)
            ok(merge(r))
            check = ok(r.run("review-bundle", "IDEA-001", "--full", session=S1))["review"]["check"]
            ok(
                r.run(
                    "findings", "IDEA-001", "--record", str(check), stdin="I-6 | it overreaches | drop it\n", session=S1
                )
            )
            out = ok(withdraw_from(r, "IMPORT-001", "IDEA-001"))
            settle(r, out, "IMPORT-002")
            ok(merge(r, 2))
            self.assertEqual(
                [(f["item"], f["status"], f["how"]) for f in findings_of(r)],
                [("I-6", "withdrawn", "IMPORT-002 merged")],
            )
            counts = json.loads((r.ideas / ".review" / "IDEA-001" / "counts.json").read_text())
            self.assertEqual(counts["open_findings"], 0)

    def test_answer_in_another_idea_reopened_at_its_next_report(self):
        with temp_repo() as r:
            setup(r)
            staged(r, ADDS)
            ok(merge(r))
            with_answer_elsewhere(r)
            out = ok(withdraw_from(r, "IMPORT-001", "IDEA-001"))
            i6 = next(c for c in out["changes"] if c["entry"] == "I-6")
            self.assertEqual(i6["how"], "withdrawn, linked from O-2, Q-1 in IDEA-002")
            self.assertIn(
                {
                    "entry": "Q-1 in IDEA-002",
                    "why": "answered by I-6, which this import withdraws: it reopens at that idea's next report",
                },
                out["skipped"],
            )
            settle(r, out, "IMPORT-002")
            ok(merge(r, 2))
            warned = [p for p in ok(r.run("check", "IDEA-002"))["problems"] if p["code"] == "answer-gone"]
            self.assertEqual(len(warned), 1)
            later = ok(r.run("record", "IDEA-002", stdin=f"**I-new1 — Retries are billed.**\n{ST}\n", session=S1))
            self.assertEqual(later["reopened"], ["Q-1"])
            self.assertIn("*reopened:* 2026-12-15 · answer now -", r.read("IDEA-002"))


class StandInTest(unittest.TestCase):
    def test_withdrawn_quick_finding_does_not_count(self):
        """A quick check's finding on what the conclusion depends on stops the stand-in unless it
        was dismissed or (release 4) withdrawn."""
        with temp_repo() as r:
            _review, quick = gates.StandInTest().first_round(r)
            gates.record_check(r, quick["check"], "CN-2 | I-2 and CN-2 do not hold together | say which")
            gates.resolve_finding(r, "F-1", "I-2 shows the step", "I-2")
            gates.resolve_finding(r, "F-2", "I-2 holds", "I-2")
            gates.refused(gates.rec(r, gates.CONFIRM, reconcile=True))
            path = r.ideas / ".review" / "IDEA-001" / "findings.json"
            fj = json.loads(path.read_text())
            for f in fj["findings"]:
                if f["id"] == "F-2":
                    f["status"] = "withdrawn"
            path.write_text(json.dumps(fj))
            self.assertIn("stand_in", ok(gates.rec(r, gates.CONFIRM, reconcile=True)))


# ------------------------------------------------------------------ stage --withdraw-from


class WithdrawFromTest(unittest.TestCase):
    def test_from_a_record(self):
        with temp_repo() as r:
            setup(r)
            staged(r, ADDS)
            ok(merge(r))
            out = ok(withdraw_from(r, "IMPORT-001", "IDEA-001"))
            self.assertEqual(out["id"], "IMPORT-002")
            self.assertEqual([c["entry"] for c in out["changes"]], ["R-3", "A-2", "Q-10", "O-3", "I-6", "RK-6"])
            text = sfile(r, 2).read_text()
            self.assertIn("- C-1 · **withdraw R-3** · <approver> · taken back: Retry solutioning (S-1)\n", text)
            self.assertIn(
                {"entry": "FL-6", "why": "FL-6 is a Flaw; a Flaw is rejected instead: **flaw FL-6 → rejected**"},
                out["skipped"],
            )
            self.assertIn({"entry": "O-2", "why": "cites I-6, which this import withdraws"}, out["skipped"])
            self.assertIn(
                {"entry": "Q-2", "why": "answered by I-6, which this import withdraws: it reopens"}, out["skipped"]
            )
            self.assertEqual(
                out["import_changes"],
                [
                    {
                        "change": f"C-1 · cite R-1 · {WIKI.pinned('Constraints').replace(' · 2026-12-15', '')}",
                        "then": "the 'also in' note on R-1 stays; notes are never removed",
                    },
                    {
                        "change": "C-2 · link O-2 · supports · I-6",
                        "then": "the link on O-2 stays; links are never removed: stage an entry that says what is true",
                    },
                    {"change": "C-3 · answer Q-2 by I-6", "then": "Q-2 reopens when I-6 is withdrawn"},
                    {
                        "change": "C-4 · prioritize R-2 · must · Priya said so",
                        "then": "stage a new priority if it was wrong",
                    },
                ],
            )
            self.assertEqual(out["reopens"], ["Q-2"])
            # The approver replaces <approver> at the merge.
            settle(r, out, "IMPORT-002")
            ok(merge(r, 2))
            self.assertIn(
                "| R-3 | - | withdrawn | 2026-12-15 | Priya: taken back: Retry solutioning (S-1) (was:",
                r.read("IDEA-001"),
            )

    def test_following_moves_and_what_it_skips(self):
        with temp_repo() as r:
            setup(r)
            staged(r, ADDS)
            ok(merge(r))
            later = "**move I-6 → A** · demoted · not sure\n**merge O-3 → O-1** · same\n**risk RK-6 → closed** · no longer\n"
            ok(r.run("record", "IDEA-001", "--reconcile", stdin=later, session=S1))
            out = ok(withdraw_from(r, "IMPORT-001", "IDEA-001"))
            self.assertEqual([c["entry"] for c in out["changes"]], ["R-3", "A-2", "Q-10", "A-3"])
            self.assertEqual(
                out["skipped"][:3],
                [
                    {"entry": "O-3", "why": "merged into O-1; withdrawing O-1 would take older content too"},
                    {"entry": "RK-6", "why": "no longer live: closed"},
                    {"entry": "FL-6", "why": "FL-6 is a Flaw; a Flaw is rejected instead: **flaw FL-6 → rejected**"},
                ],
            )
            self.assertIn(
                {"change": "C-3 · answer Q-2 by I-6", "then": "Q-2 reopens when A-3 is withdrawn"},
                out["import_changes"],
            )

    def test_changes_to_entries_already_there(self):
        with temp_repo() as r:
            setup(r)
            staged(r, MOVES)
            ok(merge(r))
            out = ok(withdraw_from(r, "IMPORT-001", "IDEA-001"))
            self.assertEqual([c["entry"] for c in out["changes"]], ["I-6"])
            thens = {c["change"].split(" · ")[0]: c["then"] for c in out["import_changes"]}
            self.assertEqual(thens["C-1"], "I-3 stays demoted to A-2; move it back if it was wrong")
            self.assertEqual(thens["C-2"], "D-1 stays discarded; stage a new entry to say O-2 again")
            self.assertEqual(thens["C-3"], "I-5 stays merged into I-4; stage a new entry to say I-5 again")
            self.assertEqual(thens["C-4"], "RK-1 stays mitigated; stage a new state if it was wrong")
            self.assertEqual(
                thens["C-7"], "RK-4 became I-6, which this import withdraws; stage a new risk to say RK-4 again"
            )

    def test_reason_names_the_sources(self):
        with temp_repo() as r:
            setup(r)
            two = f"**I-new1 — The vendor caps retries.**\n{imp()}\n\n**I-new2 — Billing counts retries.**\n{imported('Fees', 'S-new2')}\n"
            staged(r, two, pages=(WIKI, page_with("docs/billing.md", "Billing", "Fees")))
            ok(merge(r))
            ok(withdraw_from(r, "IMPORT-001", "IDEA-001"))
            self.assertIn(
                "· <approver> · taken back: Retry solutioning (S-1), Billing (S-2)\n", sfile(r, 2).read_text()
            )

    def test_refusals(self):
        with temp_repo() as r:
            setup(r, others=[("IDEA-002", make_idea(id="IDEA-002", title="Billing", I=["I-1 — x."]))])
            out = refused(withdraw_from(r, "IMPORT-009", "IDEA-001"))
            self.assertEqual(out["error"], "IMPORT-009 has no merge record in this checkout")
            self.assertIn("--withdraw-from S-n", out["hint"])
            staged(r, ADDS)
            ok(merge(r))
            out = refused(withdraw_from(r, "IMPORT-001", "IDEA-002"))
            self.assertEqual(out["error"], "IMPORT-001 was merged into IDEA-001, not IDEA-002")
            self.assertEqual(out["hint"], "`idea stage IDEA-001 --withdraw-from IMPORT-001`")
            code, _, err = withdraw_from(r, "IMPORT-001", "IDEA-001", stdin="**withdraw I-1** · Priya · x\n")
            self.assertEqual(code, 2)
            self.assertIn("--withdraw-from writes the report itself; it reads none from standard input", err)
            code, _, err = withdraw_from(r, "IMPORT-001")
            self.assertEqual(code, 2)
            self.assertIn("stage --withdraw-from needs IDEA-NNN", err)
            code, _, err = withdraw_from(r, "IMPORT-001", "IDEA-001", "--hostile")
            self.assertEqual(code, 2)
            self.assertIn("it does not go with --hostile", err)
            out = refused(withdraw_from(r, "docs/nothing.md", "IDEA-001"))
            self.assertEqual(out["error"], "IDEA-001 has no source docs/nothing.md")
            self.assertFalse(sfile(r, 2).exists())

    def test_document_form_across_several_imports(self):
        with temp_repo() as r:
            setup(r)
            staged(r, f"**I-new1 — The vendor caps retries.**\n{imp()}\n")
            ok(merge(r))
            staged(
                r, f"**R-new1 — Retries stay under the cap.**\n{imp('Limits')}\n*priority:* must · {TODAY} · stated\n"
            )
            ok(merge(r, 2))
            out = ok(withdraw_from(r, "S-1", "IDEA-001"))
            self.assertEqual([c["entry"] for c in out["changes"]], ["R-3", "I-6"])
            self.assertNotIn("import_changes", out)
            text = sfile(r, 3).read_text()
            self.assertIn("- C-1 · **withdraw R-3** · <approver> · taken back: Retry solutioning (S-1)\n", text)


# ------------------------------------------------------------------ CUJ 19 and 21

BILLING = page_with(
    "docs/meetings/2026-12-18-billing.md", "Billing meeting", "Decisions", "Vendor", "Finance", "Numbers"
)


def cuj19_idea() -> str:
    return make_idea(
        id="IDEA-004",
        title="Billing retries",
        R=[f"R-{n} — Requirement {n}.\n*priority:* should · 2026-12-13 · stated" for n in range(1, 6)],
        Q=["Q-1 — Who pays for retries?", "Q-2 — Are retries billed?"],
        O=[f"O-{n} — Option {n}.\n*addresses:* Q-1" for n in range(1, 5)],
        I=[f"I-{n} — Insight {n}." for n in range(1, 7)],
        CN=[
            "CN-1 — Bill monthly.\n*confirmed by:* Devon · 2026-12-13",
            "CN-2 — Bill in euros.\n*confirmed by:* Devon · 2026-12-13",
        ],
        D=["D-1 — Bill weekly."],
        history=[("Q-3", "D-1", "killed", "moot")],
    )


def billing(passage: str) -> str:
    return imported(passage, date=TODAY)


CUJ19_IMPORT = (
    f"**R-new1 — Retries are billed at cost.**\n{billing('Decisions')}\n*priority:* must · {TODAY} · stated\n\n"
    f"**I-new1 — The vendor bills each retry.**\n{billing('Vendor')}\n\n"
    f"**I-new2 — Retries are billed by the vendor.**\n{billing('Vendor')}\n\n"
    f"**I-new3 — Finance wants one line per retry.**\n{billing('Finance')}\n\n"
    f"**I-new4 — Retries are rare.**\n{billing('Numbers')}\n\n"
    f"**CN-new1 — Pass retry costs through.**\n{billing('Decisions')}\n*rests on:* I-new1\n\n"
    "**answer Q-2 by I-new2**\n"
    "**move I-3 → D** · killed · the meeting ruled it out\n"
)


def adopt(r: Repo, ideas: Iterable[tuple[str, str]]) -> None:
    for i, t in ideas:
        r.write_raw(i, t)
        ok(r.run("--no-auto-check", "adopt", i, session=S1))


class CujTest(unittest.TestCase):
    def test_cuj_19_too_late_for_a_quick_undo(self):
        other = make_idea(id="IDEA-006", title="Invoices", Q=["Q-1 — Is the retry fee on the invoice?"])
        with temp_repo() as r:
            adopt(r, [("IDEA-004", cuj19_idea()), ("IDEA-006", other)])
            out = staged(r, CUJ19_IMPORT, target="IDEA-004", pages=(BILLING,))
            full_check(r)
            rc = ok(merge(r))
            self.assertEqual(rc["created"]["R-new1"], "R-6")
            self.assertEqual(rc["created"]["CN-new1"], "CN-3")
            del out
            ok(
                r.run(
                    "record", "IDEA-004", stdin=f"**O-new1 — Bill retries at cost.**\n{ST}\n*meets:* R-6\n", session=S1
                )
            )
            ok(r.run("record", "IDEA-006", "--reconcile", stdin="**answer Q-1 by I-8 in IDEA-004**\n", session=S1))
            self.assertIn("IDEA-004 was written after it", refused(undo(r))["error"])
            out = ok(withdraw_from(r, "IMPORT-001", "IDEA-004"))
            self.assertEqual(
                [(c["item"], c["entry"]) for c in out["changes"]],
                [("C-1", "R-6"), ("C-2", "I-7"), ("C-3", "I-8"), ("C-4", "I-9"), ("C-5", "I-10"), ("C-6", "CN-3")],
            )
            text = sfile(r, 2).read_text()
            for n, e in enumerate(["R-6", "I-7", "I-8", "I-9", "I-10", "CN-3"], 1):
                self.assertIn(f"- C-{n} · **withdraw {e}** · <approver> · taken back: Billing meeting (S-1)\n", text)
            self.assertEqual(
                [c["then"] for c in out["import_changes"]],
                ["Q-2 reopens when I-8 is withdrawn", "D-2 stays discarded; stage a new entry to say I-3 again"],
            )
            hows = {c["entry"]: c["how"] for c in out["changes"]}
            self.assertEqual(hows["R-6"], "withdrawn, linked from O-5")
            self.assertEqual(hows["I-8"], "withdrawn, linked from Q-1 in IDEA-006")
            self.assertEqual(out["reopens"], ["Q-2"])
            self.assertIn("- Changes: R-6: withdrawn, linked from O-5 (C-1);", text)
            settle(r, out, "IMPORT-002")
            ok(merge(r, 2))
            idea = r.read("IDEA-004")
            self.assertEqual(idea.count(" | - | withdrawn | 2026-12-15 | Priya: taken back: "), 6)
            self.assertIn("*reopened:* 2026-12-15 · answer now -", idea)
            later = ok(r.run("record", "IDEA-006", stdin=f"**I-new1 — Invoices list fees.**\n{ST}\n", session=S1))
            self.assertEqual(later["reopened"], ["Q-1"])

    def test_cuj_21_a_bad_source_in_a_teammates_checkout(self):
        sla = page_with("docs/vendor-sla.md", "Vendor SLA", "Support", "Uptime", "Credits", "Status")
        final = page_with("docs/vendor-sla-final.md", "Final vendor SLA", "Support")

        def from_sla(passage: str) -> str:
            return f"`imported` · {sla.pinned(passage, date='2026-12-14')}"

        idea = make_idea(
            id="IDEA-003",
            title="Vendor SLA",
            R=[
                "R-1 — Keep it up.\n*priority:* must · 2026-12-13 · x",
                f"R-4 — The vendor answers within an hour.\n{from_sla('Support')}\n*priority:* must · 2026-12-14 · stated",
            ],
            I=[
                f"I-1 — Uptime is 99.9%.\n{from_sla('Uptime')}",
                f"I-2 — Credits are 10%.\n{from_sla('Credits')}",
                "I-3 — Credits pay for retries.\n`derived` · from I-2 · 2026-12-14",
                f"I-4 — The vendor has a status page.\n*also in:* {sla.pinned('Status', date='2026-12-14')}",
            ],
            FL=[f"FL-2 — error: R-4 overstates the SLA\n{REVIEWED}\n*targets:* R-4"],
            S=[sla.spec()],
        )
        with temp_repo() as r:
            adopt(r, [("IDEA-003", idea)])
            final.place(r)
            out = ok(withdraw_from(r, "S-1", "IDEA-003"))
            self.assertEqual([c["entry"] for c in out["changes"]], ["R-4", "I-1", "I-2"])
            self.assertEqual(
                out["skipped"],
                [
                    {
                        "entry": "FL-2",
                        "why": "an open Flaw on R-4; add **flaw FL-2 → fixed by R-4** · <approver> · <reason> "
                        "to close it by the withdraw",
                    },
                    {"entry": "I-3", "why": "cites I-2, which this import withdraws"},
                    {"entry": "I-4", "why": "an 'also in' note names S-1; notes are never removed"},
                ],
            )
            settle(r, out)
            # The teammate keeps every withdraw but R-4's and stages a corrected requirement.
            ok(r.run("drop", "IMPORT-001", "--items", "C-1", session=S1))
            fix = (
                f"**R-new1 — The vendor answers within four hours.**\n{imported('Support')}\n"
                f"*priority:* must · {TODAY} · stated\n*supersedes:* R-4\n"
                "**flaw FL-2 → fixed by R-new1** · <approver> · the final SLA says four hours\n"
            )
            settle(r, ok(r.run("record", "IMPORT-001", stdin=with_source(fix, final), session=S1)))
            code, got, err = r.run("merge", "IMPORT-001", "--approved-by", "Sam", "--expect", digest(r), session=S1)
            self.assertEqual(code, 0, (got, err))
            text = r.read("IDEA-003")
            self.assertIn("| I-1 | - | withdrawn | 2026-12-15 | Sam: taken back: Vendor SLA (S-1) (was:", text)
            self.assertIn("| I-2 | - | withdrawn |", text)
            self.assertNotIn("| R-4 | - | withdrawn", text)
            self.assertIn("*set aside:* 2026-12-15 · superseded by R-5", text)
            self.assertIn("*fixed by:* 2026-12-15 · R-5 · Sam · the final SLA says four hours", text)
            self.assertEqual(r.run("check", "IDEA-003")[0], 0)


class TimingTest(unittest.TestCase):
    def test_withdraw_from_on_a_large_idea(self):
        """Under a second on a 1,000-line idea with 30 other ideas (rough: the whole command)."""
        cited = f"`imported` · {WIKI.pinned('Limits')}"
        big = make_idea(
            title="Big",
            budget_lines=2000,
            I=[f"I-{n} — Insight number {n} about the vendor's behaviour.\n{cited}" for n in range(1, 260)],
            S=[WIKI.spec()],
            Q=[f"Q-{n} — Question number {n}?" for n in range(1, 60)],
        )
        others = [
            (f"IDEA-{n:03d}", make_idea(id=f"IDEA-{n:03d}", title=f"Other {n}", I=["I-1 — x."])) for n in range(2, 32)
        ]
        with temp_repo() as r:
            for i, t in [("IDEA-001", big), *others]:
                r.write_raw(i, t)
            r.adopt_all()
            self.assertGreater(len(r.read("IDEA-001").splitlines()), 1000)
            start = time.monotonic()
            out = ok(r.run("stage", "IDEA-001", "--withdraw-from", "S-1"))
            elapsed = time.monotonic() - start
            self.assertEqual(len(out["changes"]), 259)
            self.assertLess(elapsed, 3.0)


if __name__ == "__main__":
    unittest.main()
