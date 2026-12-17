"""Release 3, Phase 2: applying Flaws, the Flaw condition, reopening and re-adding, prune
(idea-hostile-review.md, "Changes to the grammar" items 6-9, "Fixing a Flaw", "Gates")."""

from __future__ import annotations

import unittest
from collections.abc import Iterable, Sequence

from idea.apply import Refused, Result, apply_report, prunable, prune_entry
from idea.check import check_idea, failures
from idea.document import Idea, Ref, parse, render
from idea.report import ReportError, parse_report

from tests.helpers import make_idea

TODAY = "2026-12-15"
A = "`assumed` · - · 2026-12-15"
REV = "`reviewed` · hostile reviewer · 2026-12-14"


def idea(
    *,
    i: Sequence[str] = ("I-1 — one", "I-2 — two"),
    fl: Sequence[str] = (),
    fixed: Sequence[str] = (),
    history: Sequence[tuple[str, str, str, str]] = (),
    idea_id: str = "IDEA-001",
    status: str = "active",
    r: Sequence[str] = (),
    cn: Sequence[str] = (),
    d: Sequence[str] = (),
) -> str:
    """A migrated idea with the given insights, Flaws and other sections."""
    return make_idea(
        id=idea_id,
        status=status,
        I=list(i),
        FL=list(fl),
        FLf=list(fixed),
        history=history,
        migrated=True,
        R=list(r),
        CN=list(cn),
        D=list(d),
    )


def flaw(ident: str, heading: str, *tail: str) -> str:
    return "\n".join([f"{ident} — {heading}", REV, *tail])


def rec(text: str, report: str, others: Iterable[str] = (), *, known: Iterable[str] = ()) -> tuple[Idea, Result]:
    ideas = {o.id: o for o in (parse(t) for t in others)}
    new, res = apply_report(
        parse(text), parse_report(report), reconcile=True, load=ideas.get, today=TODAY, others=list(known)
    )
    assert render(parse(render(new))) == render(new)
    return new, res


def refusal(text: str, report: str, others: Iterable[str] = (), *, known: Iterable[str] = ()) -> Refused:
    try:
        rec(text, report, others, known=known)
    except Refused as ex:
        return ex
    raise AssertionError("not refused")


GAP = idea(fl=[flaw("FL-1", "gap: No rollback is described")])
CONTRA = idea(fl=[flaw("FL-1", "contradiction: one and two cannot both hold", "*targets:* I-1, I-2")])
ERROR = idea(fl=[flaw("FL-1", "error: one is wrong", "*targets:* I-1")])


class FixTest(unittest.TestCase):
    def test_fix_by_a_new_entry(self):
        new, res = rec(
            GAP, f"**R-new1 — Roll back on failure**\n{A}\n**flaw FL-1 → fixed by R-new1** · Priya · covers it"
        )
        fl = new.entry("FL-1")
        self.assertTrue(fl.fixed)
        self.assertIn(fl, new.sections["FLf"])
        self.assertEqual(fl.tail[-1].render(), "*fixed by:* 2026-12-15 · R-1 · Priya · covers it")
        self.assertTrue(res.progress)
        self.assertEqual(failures(check_idea(new, None)), [])

    def test_fix_by_an_existing_entry_is_refused(self):
        ex = refusal(GAP, "**flaw FL-1 → fixed by I-2** · Priya · covered")
        self.assertIn("I-2 was not added or changed by this report", ex.message)
        self.assertIn("reject FL-1 (already covered by I-2)", ex.hint or "")

    def test_a_standing_target_is_never_its_fix(self):
        self.assertIn(
            "is a target of FL-1 and still stands", refusal(ERROR, "**flaw FL-1 → fixed by I-1** · P · x").message
        )

    def test_fix_by_a_demotion_in_the_same_report(self):
        new, _ = rec(ERROR, "**move I-1 → A** · demoted · unsure\n**flaw FL-1 → fixed by I-1** · Priya · demoted")
        self.assertEqual(new.latest_fix(new.entry("FL-1")), Ref("A-1"))

    def test_fix_by_taking_a_target_down_stores_it_followed_forward(self):
        new, _ = rec(CONTRA, "**move I-2 → D** · invalidated · wrong\n**flaw FL-1 → fixed by I-2** · Priya · gone")
        self.assertEqual(new.entry("FL-1").tail[-1].render(), "*fixed by:* 2026-12-15 · D-1 · Priya · gone")
        self.assertEqual(new.fix_kind(new.entry("FL-1"), None), "b")

    def test_a_contradiction_is_fixed_only_by_a_target_taken_down(self):
        ex = refusal(CONTRA, f"**I-new1 — three**\n{A}\n**flaw FL-1 → fixed by I-new1** · P · x")
        self.assertIn("FL-1 is a contradiction, fixed only when one of its targets is taken down", ex.message)

    def test_a_new_entry_superseding_a_target(self):
        new, _ = rec(
            ERROR, f"**I-new1 — one, corrected**\n{A}\n*supersedes:* I-1\n**flaw FL-1 → fixed by I-new1** · P · x"
        )
        self.assertTrue(new.entry("FL-1").fixed)
        self.assertTrue(new.fix_stands(new.entry("FL-1"), None))

    def test_a_target_promoted_to_a_conclusion_does_not_fix(self):
        ex = refusal(ERROR, "**move I-1 → CN** · promoted · sure\n**flaw FL-1 → fixed by I-1** · P · x")
        self.assertIn("does not fix FL-1", ex.message)

    def test_a_flaw_is_never_a_fix(self):
        text = idea(fl=[flaw("FL-1", "gap: g")])
        ex = refusal(text, f"**FL-new1 — gap: h**\n{REV}\n**flaw FL-1 → fixed by FL-new1** · P · x")
        self.assertIn("a Flaw is never a fix", ex.message)

    def test_an_accepted_flaw_is_fixed_after_its_acceptance_is_withdrawn(self):
        accepted = idea(fl=[flaw("FL-1", "gap: g", "*state:* accepted · 2026-12-14 · Priya · later")])
        fix = f"**R-new1 — r**\n{A}\n**flaw FL-1 → fixed by R-new1** · Priya · done"
        self.assertIn("withdraw the acceptance first", refusal(accepted, fix).message)
        new, _ = rec(accepted, "**flaw FL-1 → open** · Priya · fixing now\n" + fix)
        self.assertTrue(new.entry("FL-1").fixed)

    def test_a_fixed_flaw_is_settled(self):
        done = idea(fixed=[flaw("FL-1", "gap: g", "*fixed by:* 2026-12-14 · I-1 · Priya · covered")])
        for change in ("accepted", "rejected", "open"):
            with self.subTest(change=change):
                self.assertIn("FL-1 is fixed", refusal(done, f"**flaw FL-1 → {change}** · Priya · x").message)


class StateAndRejectTest(unittest.TestCase):
    def test_accept_and_withdraw(self):
        new, res = rec(GAP, "**flaw FL-1 → accepted** · Priya · later")
        fl = new.entry("FL-1")
        self.assertEqual(new.flaw_state(fl), "accepted")
        self.assertEqual(fl.tail[-1].render(), "*state:* accepted · 2026-12-15 · Priya · later")
        self.assertFalse(res.progress)
        self.assertIn("already accepted", refusal(render(new), "**flaw FL-1 → accepted** · Priya · x").message)
        again, _ = rec(render(new), "**flaw FL-1 → open** · Priya · now")
        self.assertEqual(again.flaw_state(again.entry("FL-1")), "open")
        self.assertIn("withdraws an acceptance", refusal(GAP, "**flaw FL-1 → open** · Priya · x").message)

    def test_a_contradiction_cannot_be_accepted(self):
        self.assertIn("cannot be accepted", refusal(CONTRA, "**flaw FL-1 → accepted** · Priya · x").message)

    def test_reject_leaves_a_history_row(self):
        new, _ = rec(CONTRA, "**flaw FL-1 → rejected** · Priya · drafts may differ")
        self.assertIsNone(new.get("FL-1"))
        row = new.history[-1]
        self.assertEqual(
            row.render(),
            '| FL-1 | - | rejected | 2026-12-15 | Priya: drafts may differ (was: "contradiction of I-1, I-2: '
            'one and two cannot both hold") |',
        )
        self.assertEqual(new.next_number("FL"), 2)
        gap, _ = rec(GAP, "**flaw FL-1 → rejected** · Priya · same as FL-2")
        self.assertIn('(was: "gap: No rollback is described")', gap.history[-1].note)

    def test_a_new_flaw_rejected_in_the_same_report(self):
        new, res = rec(idea(), f"**FL-new1 — gap: g**\n{REV}\n**flaw FL-new1 → rejected** · Priya · no")
        self.assertEqual(res.assigned, {"FL-new1": "FL-1"})
        self.assertEqual(new.flaws(), [])
        self.assertEqual(new.history[-1].old, "FL-1")


class LinksTest(unittest.TestCase):
    def test_new_flaws_and_their_targets(self):
        new, _ = rec(idea(), f"**FL-new1 — error: one is wrong**\n{REV}\n*targets:* I-1")
        self.assertEqual(new.entry("FL-1").flaw_type, "error")

    def test_targets_must_stand(self):
        text = idea(d=["D-1 — gone\nInvalidated: x"], history=[("I-3", "D-1", "invalidated", "x")])
        ex = refusal(text, f"**FL-new1 — error: x**\n{REV}\n*targets:* I-3")
        self.assertIn("'targets' must point to", ex.message)

    def test_only_a_contradiction_targets_another_idea(self):
        other = idea(idea_id="IDEA-002")
        ex = refusal(idea(), f"**FL-new1 — error: x**\n{REV}\n*targets:* I-1 in IDEA-002", [other])
        self.assertIn("only a contradiction targets another idea", ex.message)
        new, _ = rec(idea(), f"**FL-new1 — contradiction: x**\n{REV}\n*targets:* I-1, I-1 in IDEA-002", [other])
        self.assertEqual(len(new.open_flaws()), 1)
        archived = idea(idea_id="IDEA-002", status="abandoned")
        ex = refusal(idea(), f"**FL-new1 — contradiction: x**\n{REV}\n*targets:* I-1, I-1 in IDEA-002", [archived])
        self.assertIn("which is abandoned", ex.message)

    def test_contradiction_target_counts(self):
        for targets in ("I-1", "I-1, I-1", "I-1, I-2, I-3"):
            with self.subTest(targets=targets):
                text = idea(i=["I-1 — a", "I-2 — b", "I-3 — c"])
                ex = refusal(text, f"**FL-new1 — contradiction: x**\n{REV}\n*targets:* {targets}")
                self.assertIn("invariant 13", ex.message)

    def test_link_targets_later(self):
        new, _ = rec(GAP, "**link FL-1** · targets · I-2")
        self.assertEqual([str(r) for r in new.entry("FL-1").targets()], ["I-2"])
        self.assertIn("its two targets are fixed", refusal(CONTRA, "**link FL-1** · targets · I-1").message)
        accepted = idea(fl=[flaw("FL-1", "gap: g", "*state:* accepted · 2026-12-14 · Priya · later")])
        self.assertIn("accepted: it gains no targets", refusal(accepted, "**link FL-1** · targets · I-1").message)
        self.assertIn("only 'targets' links", refusal(GAP, "**link FL-1** · rests on · I-1").message)

    def test_no_link_to_a_flaw_and_none_but_targets_on_one(self):
        self.assertIn("no link points to a Flaw", refusal(GAP, "**link I-1** · rests on · FL-1").message)
        with self.assertRaises(ReportError) as cm:
            parse_report(f"**FL-new1 — gap: g**\n{REV}\n*rests on:* I-1")
        self.assertIn("only 'targets' links", cm.exception.message)

    def test_move_merge_and_cite_refused_on_a_flaw(self):
        two = idea(fl=[flaw("FL-1", "gap: g"), flaw("FL-2", "gap: h")])
        self.assertIn(
            "FL-1 is a Flaw: fix, accept or reject it", refusal(two, "**move FL-1 → D** · killed · x").message
        )
        self.assertIn("is a Flaw: fix, accept or reject it", refusal(two, "**merge FL-1 → FL-2** · same").message)
        cite = "**cite FL-1** · doc.md, §1"
        self.assertIn("a Flaw is never cited", refusal(two, cite).message)

    def test_contradicts_is_retired(self):
        with self.assertRaises(ReportError) as cm:
            parse_report("**link I-1** · contradicts · I-2")
        self.assertIn("'contradicts' is retired; record a contradiction Flaw instead", cm.exception.message)
        with self.assertRaises(ReportError):
            parse_report(f"**I-new1 — x**\n{A}\n*contradicts:* I-1")

    def test_merging_the_two_sides_of_a_contradiction(self):
        ex = refusal(CONTRA, "**merge I-2 → I-1** · same")
        self.assertEqual(
            ex.message, "report line 1: FL-1 records that I-2 and I-1 contradict; fix or reject FL-1 first"
        )


CN_RESTS = ["CN-1 — decided\n*rests on:* I-1"]


class ConfirmConditionTest(unittest.TestCase):
    def test_each_way_of_confirming_a_targeted_entry(self):
        text = idea(fl=[flaw("FL-1", "unsupported: one is unproven", "*targets:* I-1")], cn=["CN-1 — c"])
        ex = refusal(text, "**move I-1 → CN** · promoted · sure")
        self.assertEqual(
            ex.message,
            "IDEA-001 cannot confirm CN-2 as a conclusion: it is targeted by an open Flaw: FL-1 (unsupported); "
            "fix, accept or reject it first",
        )
        self.assertEqual(ex.line, 1)
        restated = f"**CN-new1 — one, decided**\n{A}\n*kills:* I-1"
        self.assertIn("cannot confirm CN-2", refusal(text, restated).message)
        rec(text, "**confirm CN-1** · Devon")  # CN-1 does not depend on I-1

    def test_the_dependency_set(self):
        text = idea(fl=[flaw("FL-1", "error: one is wrong", "*targets:* I-1")], cn=CN_RESTS)
        ex = refusal(text, "**confirm CN-1** · Devon")
        self.assertIn("I-1, in what it depends on, is targeted by", ex.message)

    def test_accepting_or_fixing_in_the_same_report(self):
        text = idea(fl=[flaw("FL-1", "error: one is wrong", "*targets:* I-1")], cn=CN_RESTS)
        rec(text, "**flaw FL-1 → accepted** · Priya · fine\n**confirm CN-1** · Devon")
        rec(
            text,
            f"**I-new1 — one, corrected**\n{A}\n*supersedes:* I-1\n**flaw FL-1 → fixed by I-new1** · P · x\n**confirm CN-1** · Devon",
        )

    def test_a_contradiction_blocks_both_sides_and_names_its_closings(self):
        text = idea(
            fl=[
                flaw("FL-1", "contradiction: c", "*targets:* I-1, I-2"),
                flaw("FL-2", "gap: g", "*targets:* I-1"),
            ]
        )
        ex = refusal(text, "**move I-1 → CN** · promoted · sure")
        self.assertEqual(
            ex.message,
            "IDEA-001 cannot confirm CN-1 as a conclusion: it is targeted by open Flaws: FL-1 (contradiction), "
            "FL-2 (gap); fix or reject FL-1, and fix, accept or reject FL-2, first",
        )

    def test_a_contradiction_of_another_idea(self):
        here = idea(cn=["CN-1 — c"])
        other = idea(idea_id="IDEA-002", fl=[flaw("FL-3", "contradiction: c", "*targets:* I-1, CN-1 in IDEA-001")])
        ex = refusal(here, "**confirm CN-1** · Devon", [other], known=["IDEA-002"])
        self.assertIn("FL-3 in IDEA-002 (contradiction); settle it there", ex.message)
        archived = idea(
            idea_id="IDEA-002",
            status="resolved",
            fl=[flaw("FL-3", "contradiction: c", "*targets:* I-1, CN-1 in IDEA-001")],
        )
        rec(here, "**confirm CN-1** · Devon", [archived], known=["IDEA-002"])  # only active ideas' Flaws count

    def test_another_ideas_flaw_on_an_entry_this_report_sets_aside(self):
        here = idea(cn=["CN-1 — c"])
        other = idea(idea_id="IDEA-002", fl=[flaw("FL-3", "contradiction: c", "*targets:* I-1, I-1 in IDEA-001")])
        restated = f"**CN-new1 — one, decided**\n{A}\n*kills:* I-1"
        ex = refusal(here, restated, [other], known=["IDEA-002"])
        self.assertIn("cannot confirm CN-2", ex.message)
        self.assertIn("FL-3 in IDEA-002", ex.message)

    def test_a_target_superseded_earlier_counts_as_its_superseder(self):
        text = idea(
            i=["I-1 — one\n*set aside:* 2026-12-14 · superseded by I-2", "I-2 — one, restated\n*supersedes:* I-1"],
            fl=[flaw("FL-1", "error: one is wrong", "*targets:* I-1")],
        )
        self.assertIn("cannot confirm CN-1", refusal(text, "**move I-2 → CN** · promoted · sure").message)

    def test_a_merge_that_confirms_nothing_is_not_refused(self):
        rec(ERROR, f"**FL-new1 — gap: more**\n{REV}")


class TakeDownTest(unittest.TestCase):
    OLD = make_idea(
        id="IDEA-003",
        status="resolved",
        resolution=["2026-11-20 · resolved · done"],
        A=["A-2 — The vendor sends each callback once."],
        migrated=True,
    )

    def test_needs_an_open_contradiction_flaw(self):
        bare = idea(i=["I-4 — resends"])
        ex = refusal(bare, "**invalidate A-2 in IDEA-003 by I-4** · resends", [self.OLD])
        self.assertIn("no open contradiction Flaw of IDEA-001 targets both I-4 and A-2 in IDEA-003", ex.message)
        flawed = idea(i=["I-4 — resends"], fl=[flaw("FL-1", "contradiction: c", "*targets:* I-4, A-2 in IDEA-003")])
        new, res = rec(
            flawed,
            "**invalidate A-2 in IDEA-003 by I-4** · resends\n**flaw FL-1 → fixed by A-2 in IDEA-003** · Devon · gone",
            [self.OLD],
        )
        self.assertEqual(new.entry("FL-1").tail[-1].render(), "*fixed by:* 2026-12-15 · A-2 in IDEA-003 · Devon · gone")
        self.assertEqual(res.others_written[0].id, "IDEA-003")

    def test_written_in_the_same_report(self):
        bare = idea(i=["I-4 — resends"])
        rec(
            bare,
            f"**FL-new1 — contradiction: c**\n{REV}\n*targets:* I-4, A-2 in IDEA-003\n"
            "**invalidate A-2 in IDEA-003 by I-4** · resends",
            [self.OLD],
        )


class FixableTest(unittest.TestCase):
    def test_a_target_left_not_standing(self):
        _new, res = rec(CONTRA, "**move I-2 → D** · invalidated · wrong")
        self.assertEqual(res.fixable, [{"flaw": "FL-1", "type": "contradiction", "target": "I-2", "now": "D-1"}])


FIXED_BY_R = flaw("FL-1", "gap: g", "*fixed by:* 2026-12-14 · R-1 · Priya · covered")


class ReopenTest(unittest.TestCase):
    def test_a_fix_that_stops_standing_reopens_the_flaw(self):
        text = idea(r=["R-1 — r"], fixed=[FIXED_BY_R])
        new, res = rec(text, "**move R-1 → D** · invalidated · not needed")
        fl = new.entry("FL-1")
        self.assertFalse(fl.fixed)
        self.assertEqual(fl.tail[-1].render(), "*reopened:* 2026-12-15 · fix now D-1")
        self.assertEqual(res.reopened_flaws, ["FL-1"])
        again, _ = rec(render(new), f"**R-new1 — r2**\n{A}\n**flaw FL-1 → fixed by R-new1** · Priya · again")
        self.assertEqual(len(again.entry("FL-1").notes("fixed by")), 2)

    def test_a_re_promoted_target_reopens_and_is_refused(self):
        text = idea(cn=["CN-1 — decided"], fl=[flaw("FL-1", "unsupported: nothing backs it", "*targets:* CN-1")])
        demoted, _ = rec(text, "**move CN-1 → O** · demoted · unsure\n**flaw FL-1 → fixed by CN-1** · P · demoted")
        self.assertEqual(demoted.latest_fix(demoted.entry("FL-1")), Ref("O-1"))
        ex = refusal(render(demoted), "**move O-1 → CN** · promoted · sure after all")
        self.assertIn("cannot confirm CN-2", ex.message)
        self.assertIn("FL-1 (unsupported)", ex.message)

    def test_kind_b_never_reopens(self):
        fixed = flaw("FL-1", "contradiction: c", "*targets:* I-1, I-2", "*fixed by:* 2026-12-14 · D-1 · P · gone")
        text = idea(
            i=["I-1 — one"],
            fixed=[fixed],
            d=["D-1 — two\nInvalidated: x"],
            history=[("I-2", "D-1", "invalidated", "x")],
        )
        _new, res = rec(text, f"**I-new1 — x**\n{A}")
        self.assertEqual(res.reopened_flaws, [])


class PruneAndReaddTest(unittest.TestCase):
    def test_prune_a_fixed_flaw_and_re_add_it(self):
        text = idea(
            r=["R-1 — r"],
            fixed=[
                flaw("FL-1", "error: one is wrong", "*targets:* I-1", "*fixed by:* 2026-12-14 · R-1 · Priya · covered")
            ],
        )
        pruned = parse(text)
        self.assertEqual(prunable(pruned), ["FL-1"])
        prune_entry(pruned, "FL-1", None, TODAY)
        self.assertEqual(
            pruned.history[-1].render(),
            "| FL-1 | R-1 | pruned | 2026-12-15 | hostile reviewer; error of I-1: one is wrong |",
        )
        new, res = rec(render(pruned), "**move R-1 → D** · invalidated · not needed")
        self.assertEqual(res.readded_flaws, [{"id": "FL-2", "from": "FL-1"}])
        self.assertEqual(
            new.entry("FL-2").render(),
            [
                "**FL-2 — error: one is wrong**",
                "`derived` · from FL-1 · 2026-12-15",
                "Raised by hostile reviewer; re-added because its fix R-1 no longer stands.",
                "*targets:* I-1",
                "*reopened:* 2026-12-15 · fix now D-1",
            ],
        )
        self.assertEqual(new.reviewer(new.entry("FL-2")), "hostile reviewer")
        _again, res2 = rec(render(new), f"**I-new1 — x**\n{A}")
        self.assertEqual(res2.readded_flaws, [])  # once

    def test_prune_refusals(self):
        self.assertIn("FL-1 is not fixed", _prune_refusal(GAP, "FL-1"))
        self.assertIn("not a question or a Flaw", _prune_refusal(GAP, "I-1"))

    def test_a_pruned_question_is_re_added_as_a_question_only(self):
        text = idea(r=["R-1 — r"], history=[("FL-1", "R-1", "pruned", "hostile reviewer; gap: g")])
        new, res = rec(text, "**move R-1 → D** · invalidated · x")
        self.assertEqual(res.readded, [])
        self.assertEqual(res.readded_flaws, [{"id": "FL-2", "from": "FL-1"}])
        self.assertEqual(new.entry("FL-2").targets(), [])


def _prune_refusal(text: str, ident: str) -> str:
    try:
        prune_entry(parse(text), ident, None, TODAY)
    except Refused as ex:
        return ex.message
    raise AssertionError("not refused")


if __name__ == "__main__":
    unittest.main()
