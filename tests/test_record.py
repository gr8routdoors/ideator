from __future__ import annotations

import unittest
from collections.abc import Iterable
from typing import Any

from idea import citations
from idea.apply import Refused, Result, apply_report, prunable
from idea.check import check_idea, failures
from idea.document import Idea, parse, render
from idea.report import Report, parse_report

from tests.helpers import DEFAULT_PROV, fixture, make_idea

TODAY = "2026-12-15"
A = "`assumed` · - · 2026-12-15"


def dated(report: str) -> Report:
    """The report as staging and merging give it to the idea, with the day of each `cite`."""
    rep = parse_report(report)
    for d in rep.directives:
        if d.kind == "cite":
            d.fields["citation"] = d.citation._replace(date=TODAY)
    return rep


def rec(text: str, report: str, *, reconcile: bool = True, others: dict[str, str] | None = None) -> tuple[Idea, Result]:
    idea = parse(text)
    ideas = {k: parse(v) for k, v in (others or {}).items()}
    new, res = apply_report(idea, dated(report), reconcile=reconcile, load=ideas.get, today=TODAY)
    # Every result must render and re-parse identically.
    assert render(parse(render(new))) == render(new)
    return new, res


def refusal(text: str, report: str, *, reconcile: bool = True, others: dict[str, str] | None = None) -> str:
    try:
        rec(text, report, reconcile=reconcile, others=others)
    except Refused as ex:
        return ex.message
    raise AssertionError("not refused")


def refusal_parse(report: str) -> str:
    from idea.report import ReportError

    try:
        parse_report(report)
    except ReportError as ex:
        return ex.message
    raise AssertionError("not refused")


BASE = make_idea(
    R=["R-1 — Must be fast.", "R-2 — Should log.\n*priority:* should · 2026-12-13 · nice"],
    A=["A-1 — Assumed thing."],
    Q=["Q-1 — Open question?", "Q-2 — Another?"],
    Qr=["Q-3 — Answered?\n*answered by:* CN-1"],
    O=["O-1 — Option one.\n*addresses:* Q-1"],
    I=["I-1 — Insight.\n`discovered` · a.py · 2026-12-13"],
    CN=["CN-1 — Conclusion."],
    RK=["RK-1 — Risk.\n*threatens:* CN-1"],
)


class WorkedExampleTest(unittest.TestCase):
    def test_day3(self):
        new, res = rec(fixture("example-day2.md"), fixture("example-day3-report.md"))
        self.assertEqual(render(new), fixture("example-day3.md"))
        self.assertEqual(res.reopened, ["Q-1"])
        self.assertEqual(res.moved, {"A-1": "D-1", "CN-1": "Q-2"})


class NumberingTest(unittest.TestCase):
    def test_placeholders_in_order_of_first_appearance(self):
        new, res = rec(BASE, f"**link Q-1** · narrows · I-new2\n**I-new1 — a**\n{A}\n**I-new2 — b**\n{A}")
        self.assertEqual(res.assigned, {"I-new2": "I-2", "I-new1": "I-3"})
        self.assertEqual(new.entry("I-2").headline, "b")

    def test_never_reuses_after_merge_prune_close(self):
        text = make_idea(
            I=["I-3 — i"],
            RK=[],
            history=[("I-4", "I-3", "merged", "x"), ("Q-5", "I-3", "pruned", "q?"), ("RK-2", "-", "closed", "x")],
        )
        _new, res = rec(text, f"**I-new1 — a**\n{A}\n**Q-new1 — q?**\n{A}\n**RK-new1 — r**\n{A}\n*threatens:* I-3")
        self.assertEqual(res.assigned, {"I-new1": "I-5", "Q-new1": "Q-6", "RK-new1": "RK-3"})

    def test_placeholder_replaced_in_prose(self):
        new, _res = rec(
            BASE, f"**I-new1 — a**\n{A}\nSee I-new1 and RK-new1.\n**RK-new1 — about I-new1**\n{A}\n*threatens:* I-new1"
        )
        self.assertEqual(new.entry("I-2").body, ["See I-2 and RK-2."])
        self.assertEqual(new.entry("RK-2").headline, "about I-2")

    def test_move_and_new_entry_same_prefix(self):
        _new, res = rec(BASE, f"**I-new1 — new**\n{A}\n**move CN-1 → I** · demoted · less sure")
        self.assertEqual(res.assigned, {"I-new1": "I-2"})
        self.assertEqual(res.moved, {"CN-1": "I-3"})


class MovesTest(unittest.TestCase):
    def test_each_legal_pair(self):
        cases = [
            ("A-1", "I", "promoted"),
            ("I-1", "CN", "promoted"),
            ("O-1", "CN", "promoted"),
            ("CN-1", "I", "demoted"),
            ("CN-1", "Q", "demoted"),
            ("CN-1", "O", "demoted"),
            ("I-1", "Q", "demoted"),
            ("I-1", "A", "demoted"),
            ("R-1", "D", "invalidated"),
            ("A-1", "D", "invalidated"),
            ("I-1", "D", "invalidated"),
            ("CN-1", "D", "invalidated"),
            ("Q-1", "D", "killed"),
            ("O-1", "D", "killed"),
            ("I-1", "D", "killed"),
            ("A-1", "Q", "reframed"),
            ("Q-1", "O", "reframed"),
        ]
        for ident, to, op in cases:
            with self.subTest(ident=ident, to=to):
                new, res = rec(BASE, f"**move {ident} → {to}** · {op} · because")
                nid = res.moved[ident]
                self.assertEqual(nid.split("-")[0], to)
                self.assertEqual(new.history[-1].op, op)
                self.assertEqual(new.header["movements"], 1)

    def test_illegal_pairs(self):
        self.assertIn("never promoted", refusal(BASE, "**move Q-1 → I** · promoted · x"))
        self.assertIn("not a legal", refusal(BASE, "**move A-1 → CN** · promoted · x"))
        self.assertIn("is 'demoted'", refusal(BASE, "**move CN-1 → I** · promoted · x"))
        self.assertIn("requirement can only be invalidated", refusal(BASE, "**move R-1 → A** · demoted · x"))
        self.assertIn("risk is never moved", refusal(BASE, "**move RK-1 → D** · invalidated · x"))
        d = make_idea(D=["D-1 — gone"], history=[("A-1", "D-1", "invalidated", "x")])
        self.assertIn("discarded entry cannot be moved", refusal(d, "**move D-1 → A** · demoted · x"))
        self.assertIn("resolved question", refusal(BASE, "**move Q-3 → D** · killed · x"))

    def test_as_headline_and_history_note(self):
        new, _ = rec(BASE, '**move CN-1 → Q as "Is it so?"** · demoted · Unsure now.')
        self.assertEqual(new.entry("Q-4").headline, "Is it so?")
        self.assertEqual(new.history[-1].note, 'Unsure now. (was: "Conclusion.")')
        new, _ = rec(BASE, "**move CN-1 → I** · demoted · Unsure now.")
        self.assertEqual(new.history[-1].note, "Unsure now.")

    def test_discard_body_lines(self):
        new, _ = rec(BASE, "**move A-1 → D** · invalidated · It is false.\n**move Q-1 → D** · killed · Not pursued.")
        self.assertEqual(new.entry("D-1").body[0], "Invalidated: It is false.")
        self.assertEqual(new.entry("D-2").body[0], "Killed: Not pursued.")

    def test_directive_on_identifier_no_longer_live(self):
        text = make_idea(D=["D-1 — gone"], history=[("A-1", "D-1", "invalidated", "x")])
        self.assertIn("its content is now D-1", refusal(text, "**move A-1 → I** · promoted · x"))
        closed = make_idea(history=[("RK-1", "-", "closed", "x")])
        self.assertIn("closed", refusal(closed, "**risk RK-1 → open** · x"))

    def test_moves_follow_earlier_moves_in_report(self):
        new, res = rec(BASE, "**move A-1 → I** · promoted · evidence\n**move A-1 → CN** · promoted · decided")
        self.assertEqual(res.moved, {"A-1": "I-2", "I-2": "CN-2"})
        self.assertEqual(new.thrash(), 0)
        self.assertEqual(new.header["movements"], 2)


class MergeTest(unittest.TestCase):
    def test_merge(self):
        text = make_idea(I=["I-1 — same", "I-2 — same again\n*narrows:* I-1"], Q=["Q-1 — q?\n*rests on:* I-2"])
        new, _ = rec(text, "**merge I-2 → I-1** · Duplicate.")
        self.assertIsNone(new.get("I-2"))
        self.assertEqual(new.history[-1].op, "merged")
        self.assertEqual(new.history[-1].note, 'Duplicate. (was: "same again")')
        self.assertEqual(new.follow("I-2")[0], "I-1")
        self.assertEqual(new.header["movements"], 0)

    def test_merge_refusals(self):
        self.assertIn("one kind", refusal(BASE, "**merge I-1 → CN-1** · x"))
        self.assertIn("resolved question", refusal(BASE, "**merge Q-3 → Q-1** · x"))
        self.assertIn("into itself", refusal(BASE, "**merge Q-1 → Q-1** · x"))


class AnswersTest(unittest.TestCase):
    def test_answer_with_standing_insight_or_conclusion(self):
        new, res = rec(BASE, "**answer Q-1 by I-1**\n**answer Q-2 by CN-1**")
        self.assertTrue(new.entry("Q-1").resolved)
        self.assertTrue(res.progress)
        self.assertEqual(new.header["last_progress"], TODAY)
        self.assertEqual(new.header["reports_since_progress"], 0)

    def test_answer_refused(self):
        self.assertIn("only by a standing insight or conclusion", refusal(BASE, "**answer Q-1 by A-1**"))
        self.assertIn("open question", refusal(BASE, "**answer Q-3 by I-1**"))
        self.assertIn("open question", refusal(BASE, "**answer A-1 by I-1**"))

    def test_answer_from_other_idea_and_reopen_later(self):
        other = make_idea(id="IDEA-002", CN=["CN-2 — there"])
        new, _ = rec(BASE, "**answer Q-1 by CN-2 in IDEA-002**", others={"IDEA-002": other})
        self.assertTrue(new.entry("Q-1").resolved)
        other_after = make_idea(id="IDEA-002", Q=["Q-1 — not sure?"], history=[("CN-2", "Q-1", "demoted", "x")])
        again, res = rec(render(new), f"**I-new1 — x**\n{A}", others={"IDEA-002": other_after})
        self.assertEqual(res.reopened, ["Q-1"])
        self.assertEqual(again.entry("Q-1").tail[-1].render(), "*reopened:* 2026-12-15 · answer now Q-1 in IDEA-002")
        self.assertEqual(prunable(new, {"IDEA-002": parse(other)}.get), ["Q-3"])

    def test_superseded_answer_stands_through_replacement(self):
        text = make_idea(Qr=["Q-1 — q?\n*answered by:* I-1"], I=["I-1 — old"])
        new, res = rec(text, f"**I-new1 — better**\n{A}\n*supersedes:* I-1")
        self.assertEqual(res.reopened, [])
        self.assertTrue(new.entry("Q-1").resolved)

    def test_answer_reopen_answer_reopen(self):
        text = make_idea(Q=["Q-1 — q?"], I=["I-1 — i"])
        t, _ = rec(text, "**answer Q-1 by I-1**")
        t, res = rec(render(t), "**move I-1 → Q** · demoted · unsure")
        self.assertEqual(res.reopened, ["Q-1"])
        t, _ = rec(render(t), f"**CN-new1 — now sure**\n{A}\n**answer Q-1 by CN-new1**")
        self.assertTrue(t.entry("Q-1").resolved)
        t, res = rec(render(t), "**move CN-1 → O** · demoted · back to weighing")
        self.assertEqual(res.reopened, ["Q-1"])
        q = t.entry("Q-1")
        self.assertEqual(
            [x.render().split(":*")[0] for x in q.tail], ["*answered by", "*reopened", "*answered by", "*reopened"]
        )

    def test_no_reopen_when_conclusion_demoted_to_insight(self):
        new, res = rec(BASE, "**move CN-1 → I** · demoted · less sure")
        self.assertEqual(res.reopened, [])
        self.assertTrue(new.entry("Q-3").resolved)

    def test_pruned_question_readded(self):
        text = make_idea(CN=["CN-1 — c"], history=[("Q-4", "CN-1", "pruned", "Was it so?")])
        new, res = rec(text, "**move CN-1 → Q** · demoted · not sure")
        self.assertEqual(res.readded, [{"id": "Q-6", "from": "Q-4"}])
        q = new.entry("Q-6")
        self.assertEqual(q.headline, "Was it so?")
        self.assertEqual(q.provenance.render(), "`derived` · from Q-4 · 2026-12-15")
        self.assertEqual(q.tail[0].render(), "*reopened:* 2026-12-15 · answer now Q-5")
        _again, res2 = rec(render(new), f"**I-new1 — x**\n{A}")
        self.assertEqual(res2.readded, [])


class OptionsTest(unittest.TestCase):
    def test_addresses(self):
        new, _ = rec(BASE, f"**O-new1 — opt**\n{A}\n*addresses:* Q-1, IDEA-001")
        self.assertEqual(new.entry("O-2").tail[0].render(), "*addresses:* Q-1, IDEA-001")
        self.assertIn("must point to questions", refusal(BASE, f"**O-new1 — opt**\n{A}\n*addresses:* I-1"))
        self.assertIn("only this idea's own ID", refusal(BASE, f"**O-new1 — opt**\n{A}\n*addresses:* IDEA-009"))

    def test_choose_with_answer_reject_and_put_back(self):
        new, res = rec(BASE, "**move O-1 → CN** · promoted · chosen\n**answer Q-1 by O-1**")
        self.assertEqual(res.moved, {"O-1": "CN-2"})
        self.assertEqual(new.entry("Q-1").tail[-1].render(), "*answered by:* CN-2")
        self.assertTrue(res.progress)
        new, _ = rec(BASE, "**move O-1 → D** · killed · rejected")
        self.assertEqual(new.entry("D-1").body[0], "Killed: rejected")
        new, _ = rec(BASE, "**move CN-1 → O** · demoted · weigh again")
        self.assertEqual(new.entry("O-2").headline, "Conclusion.")


class RequirementsTest(unittest.TestCase):
    def test_prioritize(self):
        new, _ = rec(BASE, "**prioritize R-1** · should · softer")
        self.assertEqual(new.priority("R-1"), "should")
        self.assertIn("already has priority must", refusal(BASE, "**prioritize R-1** · must · x"))
        self.assertIn("standing requirement", refusal(BASE, "**prioritize Q-1** · must · x"))

    def test_meets_and_fails(self):
        new, _ = rec(BASE, "**link O-1** · meets · R-1\n**link CN-1** · fails · R-2")
        self.assertEqual(new.entry("O-1").tail[-1].render(), "*meets:* R-1")
        self.assertIn("not allowed on a insight", refusal(BASE, "**link I-1** · meets · R-1"))
        self.assertIn("must point to requirements", refusal(BASE, "**link O-1** · meets · Q-1"))

    def test_fails_must_warning(self):
        _, res = rec(BASE, "**link CN-1** · fails · R-1")
        self.assertEqual(res.warnings, ["CN-1 fails R-1, a must requirement"])
        _, res = rec(BASE, "**link CN-1** · fails · R-2")
        self.assertEqual(res.warnings, [])


class NotesTest(unittest.TestCase):
    def test_confirm(self):
        new, _ = rec(BASE, "**confirm CN-1** · Devon")
        self.assertEqual(new.entry("CN-1").tail[-1].render(), "*confirmed by:* Devon · 2026-12-15")
        self.assertIn("standing conclusion", refusal(BASE, "**confirm I-1** · Devon"))

    def test_confirmed_by_on_new_conclusion_and_imported(self):
        new, _ = rec(BASE, "**CN-new1 — c**\n`stated` · Devon · 2026-12-15\n*confirmed by:* Devon · 2026-12-15")
        self.assertEqual(len(new.entry("CN-2").notes("confirmed by")), 1)
        text = make_idea(I=["I-1 — from a doc\n`imported` · spec.md, §2 · 2026-12-13"])
        self.assertIn("invariant 10", refusal(text, "**move I-1 → CN** · promoted · agreed"))
        new, _ = rec(text, "**move I-1 → CN** · promoted · agreed\n**confirm I-1** · Devon")
        self.assertEqual(new.entry("CN-1").provenance.kind, "imported")

    def test_notes_kept_on_moved_entry(self):
        text = make_idea(CN=["CN-1 — c\n*confirmed by:* Devon · 2026-12-13\n*rests on:* CN-1"])
        new, _ = rec(text, "**move CN-1 → I** · demoted · x")
        self.assertEqual(
            [t.render() for t in new.entry("I-1").tail], ["*confirmed by:* Devon · 2026-12-13", "*rests on:* CN-1"]
        )


class RisksTest(unittest.TestCase):
    def test_threatens_any_entry(self):
        for target in ("R-1", "A-1", "Q-1", "Q-3", "O-1", "I-1", "CN-1"):
            new, _ = rec(BASE, f"**RK-new1 — r**\n{A}\n*threatens:* {target}")
            self.assertEqual(new.entry("RK-2").tail[0].render(), f"*threatens:* {target}")
        self.assertIn("not allowed on a insight", refusal(BASE, "**link I-1** · threatens · CN-1"))

    def test_state_changes(self):
        new, _ = rec(BASE, "**risk RK-1 → mitigated** · capped")
        self.assertEqual(new.risk_state("RK-1"), "mitigated")
        new, _ = rec(render(new), "**risk RK-1 → accepted** · Devon · fine")
        self.assertEqual(new.entry("RK-1").tail[-1].render(), "*state:* accepted · 2026-12-15 · Devon · fine")
        new, _ = rec(render(new), "**risk RK-1 → open** · back")
        self.assertEqual(new.risk_state("RK-1"), "open")
        self.assertIn("already open", refusal(BASE, "**risk RK-1 → open** · x"))
        self.assertIn("standing risk", refusal(BASE, "**risk I-1 → open** · x"))

    def test_close_and_happened(self):
        text = make_idea(Q=["Q-1 — q?\n*rests on:* RK-1"], RK=["RK-1 — risky"])
        new, _ = rec(text, "**risk RK-1 → closed** · irrelevant")
        self.assertIsNone(new.get("RK-1"))
        row = new.history[-1]
        self.assertEqual((row.old, row.new, row.op, row.note), ("RK-1", "-", "closed", 'irrelevant (was: "risky")'))
        self.assertEqual(new.follow("RK-1")[0], "-")
        new, _ = rec(text, f"**I-new1 — it happened**\n{A}\n**risk RK-1 → happened as I-new1** · it did")
        row = new.history[-1]
        self.assertEqual((row.old, row.new, row.op), ("RK-1", "I-1", "happened"))
        self.assertIn("standing entry", refusal(text, "**risk RK-1 → happened as Q-9** · x"))

    def test_link_to_closed_risk_refused(self):
        text = make_idea(history=[("RK-1", "-", "closed", "x")])
        self.assertIn("was a risk that was closed", refusal(text, f"**I-new1 — i**\n{A}\n*mitigates:* RK-1"))


class SetAsideTest(unittest.TestCase):
    def test_kills_and_supersedes_set_aside(self):
        new, _ = rec(BASE, f"**I-new1 — rules out**\n{A}\n*kills:* Q-1, O-1\n**link I-1** · supersedes · I-2")
        self.assertEqual(new.entry("Q-1").tail[-1].render(), "*set aside:* 2026-12-15 · killed by I-2")
        self.assertEqual(new.entry("O-1").tail[-1].render(), "*set aside:* 2026-12-15 · killed by I-2")
        self.assertEqual(new.entry("I-2").tail[-1].render(), "*set aside:* 2026-12-15 · superseded by I-1")
        self.assertFalse(new.is_open_question("Q-1"))

    def test_set_aside_refusals(self):
        aside = make_idea(
            Q=["Q-1 — q?\n*set aside:* 2026-12-14 · killed by I-1"], I=["I-1 — i\n*kills:* Q-1", "I-2 — j"]
        )
        self.assertIn("standing targets", refusal(aside, "**link I-2** · kills · Q-1"))
        self.assertIn("must point to", refusal(make_idea(D=["D-1 — d"], I=["I-1 — i"]), "**link I-1** · kills · D-1"))
        self.assertIn("must point to", refusal(BASE, "**link I-1** · kills · CN-1"))
        self.assertIn("same kind", refusal(BASE, "**link I-1** · supersedes · CN-1"))
        self.assertIn("own entry", refusal(BASE, "**link I-1** · kills · I-1"))
        self.assertIn(
            "must point into this idea",
            refusal(
                BASE,
                "**link I-1** · kills · Q-1 in IDEA-002",
                others={"IDEA-002": make_idea(id="IDEA-002", Q=["Q-1 — q?"])},
            ),
        )


class LinksTest(unittest.TestCase):
    def test_any_kind_links(self):
        for name in ("rests on", "supports", "narrows"):  # `contradicts` is retired (release 3)
            for subject in ("R-1", "A-1", "Q-1", "O-1", "I-1", "CN-1", "RK-1"):
                new, _ = rec(BASE, f"**link {subject}** · {name} · A-1")
                self.assertEqual(new.entry(subject).tail[-1].render(), f"*{name}:* A-1")

    def test_mitigates_only_risks(self):
        _new, _ = rec(BASE, "**link I-1** · mitigates · RK-1")
        self.assertIn("must point to risks", refusal(BASE, "**link I-1** · mitigates · CN-1"))

    def test_link_targets_followed_forward(self):
        text = make_idea(I=["I-1 — i"], D=["D-1 — d"], history=[("A-1", "D-1", "invalidated", "x")])
        new, _ = rec(text, "**link I-1** · rests on · A-1")
        self.assertEqual(new.entry("I-1").tail[-1].render(), "*rests on:* A-1")

    def test_cross_idea_links(self):
        other = make_idea(id="IDEA-002", R=["R-1 — there"])
        new, _ = rec(BASE, "**link O-1** · meets · R-1 in IDEA-002", others={"IDEA-002": other})
        self.assertEqual(new.entry("O-1").tail[-1].render(), "*meets:* R-1 in IDEA-002")
        self.assertIn(
            "not an entry of IDEA-002",
            refusal(BASE, "**link O-1** · meets · R-7 in IDEA-002", others={"IDEA-002": other}),
        )
        self.assertIn("IDEA-002 does not exist", refusal(BASE, "**link O-1** · meets · R-1 in IDEA-002"))

    def test_unallocated_local_target(self):
        self.assertIn("not an entry of IDEA-001", refusal(BASE, "**link I-1** · rests on · A-9"))


class ProvenanceTest(unittest.TestCase):
    def test_imported_kinds(self):
        new, _ = rec(BASE, "**I-new1 — doc says**\n`imported` · spec.md, §3 · 2026-12-15")
        self.assertEqual(new.entry("I-2").provenance.render(), "`imported` · spec.md, §3 · 2026-12-15")
        imported = "`imported` · spec.md, §3 · 2026-12-15"
        report = "\n".join(
            [
                f"**R-new1 — must r**\n{imported}\n*priority:* must · 2026-12-15 · the source says must",
                f"**A-new1 — a**\n{imported}",
                f"**Q-new1 — q?**\n{imported}",
                f"**O-new1 — o**\n{imported}",
                f"**I-new1 — i**\n{imported}",
                f"**RK-new1 — rk**\n{imported}\n*threatens:* O-new1",
                f"**CN-new1 — cn**\n{imported}\n*confirmed by:* Devon · 2026-12-15",
            ]
        )
        new, res = rec(BASE, report)
        for ph, ident in res.assigned.items():
            self.assertEqual(new.entry(ident).provenance.kind, "imported", ph)
        self.assertEqual(new.priority(res.assigned["R-new1"]), "must")
        self.assertIn("needs a priority note", refusal_parse(f"**R-new1 — r**\n{imported}"))


class ReconcileTest(unittest.TestCase):
    def test_each_item_needs_reconcile(self):
        items = [
            "**move A-1 → I** · promoted · x",
            "**merge Q-2 → Q-1** · x",
            "**answer Q-1 by I-1**",
            "**risk RK-1 → closed** · x",
            f"**I-new1 — h**\n{A}\n**risk RK-1 → happened as I-new1** · x",
            f"**I-new1 — k**\n{A}\n*kills:* Q-1",
            "**link I-1** · supersedes · I-1",
            "**confirm CN-1** · Devon",
            "**prioritize R-1** · should · x",
            "**risk RK-1 → accepted** · Devon · x",
            "**CN-new1 — c**\n`stated` · D · 2026-12-15\n*confirmed by:* D · 2026-12-15",
            "**R-new1 — r**\n`stated` · D · 2026-12-15\n*priority:* could · 2026-12-15 · x",
        ]
        for item in items:
            with self.subTest(item=item):
                self.assertIn("reconciling report", refusal(BASE, item, reconcile=False))

    def test_additions_accepted_without_reconcile(self):
        new, _res = rec(
            BASE,
            f"**I-new1 — i**\n{A}\n*rests on:* A-1\n**link O-1** · addresses · Q-2\n"
            "**risk RK-1 → mitigated** · x\n**link I-1** · narrows · Q-1",
            reconcile=False,
        )
        self.assertEqual(new.header["update_count"], 2)


class CountersTest(unittest.TestCase):
    def test_progress_and_counters(self):
        new, res = rec(BASE, f"**I-new1 — i**\n{A}")
        self.assertFalse(res.progress)
        self.assertEqual(
            (
                new.header["update_count"],
                new.header["reports_since_progress"],
                new.header["last_progress"],
                new.header["updated"],
            ),
            (2, 1, "2026-12-13", TODAY),
        )
        new, res = rec(render(new), f"**CN-new1 — c**\n{A}")
        self.assertTrue(res.progress)
        self.assertEqual((new.header["reports_since_progress"], new.header["last_progress"]), (0, TODAY))
        new, res = rec(BASE, "**move I-1 → CN** · promoted · x")
        self.assertTrue(res.progress)
        new, res = rec(BASE, "**move CN-1 → I** · demoted · x")
        self.assertFalse(res.progress)
        self.assertEqual(new.header["movements"], 1)

    def test_closed_idea_refused(self):
        text = make_idea(status="resolved", resolution=["2026-12-14 · resolved · done"])
        self.assertIn("only an active idea", refusal(text, f"**I-new1 — i**\n{A}"))


def rec2(
    text: str,
    report: str,
    others: Iterable[str] = (),
    conflict_others: Iterable[str] = (),
    *,
    reconcile: bool = True,
) -> tuple[Idea, Result]:
    """apply_report with other ideas by text, and `others` for the open-conflict rule."""
    idea = parse(text)
    ideas: dict[str, Idea] = {}
    for t in others:
        o = parse(t)
        ideas[o.id] = o
    new, res = apply_report(
        idea, parse_report(report), reconcile=reconcile, load=ideas.get, today=TODAY, others=conflict_others
    )
    assert render(parse(render(new))) == render(new)
    for o in res.others_written:
        assert render(parse(render(o))) == render(o)
    return new, res


def refusal2(
    text: str,
    report: str,
    others: Iterable[str] = (),
    conflict_others: Iterable[str] = (),
    *,
    reconcile: bool = True,
) -> str:
    try:
        rec2(text, report, others, conflict_others, reconcile=reconcile)
    except Refused as ex:
        return ex.message
    raise AssertionError("not refused")


CAP = "S-1, Constraints · sha256:9be07712ac3d5e40"
CITING = make_idea(
    R=["R-1 — Must be fast."],
    A=["A-1 — Assumed thing."],
    I=["I-1 — Insight.\n`discovered` · a.py · 2026-12-13"],
    S=["S-1 — Retry solutioning\n*address:* `docs/retry.md`\n*type:* wiki_page"],
)


class CiteTest(unittest.TestCase):
    def test_cite_standing_entry(self):
        new, res = rec(CITING, f"**cite R-1** · {CAP} · Gives the cap.", reconcile=False)
        self.assertEqual(new.entry("R-1").tail[-1].render(), f"*also in:* {CAP} · 2026-12-15 · Gives the cap.")
        self.assertEqual(res.changed, [("R-1", "also in", 1)])
        self.assertEqual(new.history, [])

    def test_one_passage_for_two_reasons(self):
        report = f"**cite R-1** · {CAP} · Gives the cap.\n**cite R-1** · {CAP} · Names who set it."
        new, _ = rec(CITING, report, reconcile=False)
        self.assertEqual([c.reason for c in new.entry("R-1").passages()], ["Gives the cap.", "Names who set it."])

    def test_cite_a_moved_entry(self):
        new, _ = rec(CITING, f"**move A-1 → I** · promoted · found\n**cite A-1** · {CAP} · Shows it.")
        self.assertEqual(new.entry("I-2").tail[-1].render(), f"*also in:* {CAP} · 2026-12-15 · Shows it.")

    def test_in_place_of(self):
        text = CITING.replace(DEFAULT_PROV, f"`imported` · {CAP} · 2026-12-13 · Gives the cap.", 1)
        new_pin = "S-1, Constraints · sha256:41d0c6a7e95b3f28"
        new, _ = rec(text, f"**cite R-1** · {new_pin} · in place of {CAP} · Still gives the cap.")
        r1 = new.entry("R-1")
        self.assertEqual([c.reason for c in citations.compared(r1.passages())], ["Still gives the cap."])
        self.assertEqual(len(r1.passages()), 2)
        self.assertIn(
            "nothing takes its place",
            refusal(text, f"**cite R-1** · {CAP} · in place of {new_pin} · Still gives the cap."),
        )
        self.assertIn(
            "is as it was: leave out 'in place of'",
            refusal(text, f"**cite R-1** · {CAP} · in place of {CAP} · Still gives the cap."),
        )

    def test_cite_refused(self):
        text = make_idea(
            Q=["Q-1 — q?\n*set aside:* 2026-12-14 · killed by I-1"],
            I=["I-1 — i\n*kills:* Q-1"],
            D=["D-1 — d"],
            history=[("A-1", "D-1", "invalidated", "x")],
        )
        self.assertIn(
            "D-1 is not standing (discarded); cite needs a standing entry", refusal(text, f"**cite D-1** · {CAP} · x")
        )
        self.assertIn(
            "Q-1 is not standing (set aside by I-1); cite needs a standing entry",
            refusal(text, f"**cite Q-1** · {CAP} · x"),
        )
        self.assertIn("A-1 is no longer live; its content is now D-1", refusal(text, f"**cite A-1** · {CAP} · x"))


class AlsoInTest(unittest.TestCase):
    def test_several_kept_in_order_and_on_moves(self):
        t, _ = rec(CITING, f"**cite A-1** · {CAP} · One.\n**cite A-1** · S-1, line 4 · sha256:41d0c6a7e95b3f28 · Two.")
        self.assertEqual([c.reason for c in t.entry("A-1").passages()], ["One.", "Two."])
        t, _ = rec(render(t), "**move A-1 → I** · promoted · evidence")
        self.assertEqual([c.reason for c in t.entry("I-2").passages()], ["One.", "Two."])

    def test_carried_on_merge(self):
        text = make_idea(
            I=[
                "I-1 — same\n*also in:* a.md, p1 · 2026-12-13",
                "I-2 — same again\n*also in:* b.md, p2 · 2026-12-13\n*narrows:* I-1\n*also in:* c.md, p3 · 2026-12-14",
            ]
        )
        new, _ = rec(text, "**merge I-2 → I-1** · Duplicate.")
        self.assertEqual(
            [t.render() for t in new.entry("I-1").tail],
            [
                "*also in:* a.md, p1 · 2026-12-13",
                "*also in:* b.md, p2 · 2026-12-13",
                "*also in:* c.md, p3 · 2026-12-14",
            ],
        )


def release2(**kw: Any) -> str:
    """A release 2 file (not migrated): release 2's open-conflict rule and take-down
    precondition still hold for it in `apply_report` (release 3, step 8)."""
    return make_idea(release=2, **kw)


CONFLICT = release2(R=["R-1 — r"], O=["O-1 — o"], I=["I-1 — i\n*contradicts:* CN-1"], CN=["CN-1 — c", "CN-2 — d"])
CONFLICT_BACK = release2(R=["R-1 — r"], O=["O-1 — o"], I=["I-1 — i"], CN=["CN-1 — c\n*contradicts:* I-1", "CN-2 — d"])
CONFIRMS = [
    "**confirm CN-2** · Devon",
    "**move O-1 → CN** · promoted · chosen",
    "**CN-new1 — c**\n`stated` · Devon · 2026-12-15\n*confirmed by:* Devon · 2026-12-15",
    "**CN-new1 — c**\n`stated` · Devon · 2026-12-15",
]


class OpenConflictTest(unittest.TestCase):
    def test_each_confirmation_refused(self):
        for text, pair in ((CONFLICT, "I-1 contradicts CN-1"), (CONFLICT_BACK, "CN-1 contradicts I-1")):
            for item in CONFIRMS:
                with self.subTest(item=item, pair=pair):
                    self.assertEqual(
                        refusal(text, item),
                        f"IDEA-001 has an open conflict: {pair}; settle one side first "
                        "(invalidate, kill or supersede it)",
                    )

    def test_refused_with_line_of_first_confirmation(self):
        try:
            rec(CONFLICT, f"**I-new1 — x**\n{A}\n**confirm CN-2** · Devon")
        except Refused as ex:
            self.assertEqual(ex.line, 3)
        else:
            raise AssertionError("not refused")

    def test_accepted_once_settled_in_same_report(self):
        settles = [
            "**move I-1 → D** · invalidated · wrong",
            "**move I-1 → D** · killed · dropped",
            f"**I-new1 — i, restated**\n{A}\n*supersedes:* I-1",
        ]
        for settle in settles:
            for item in CONFIRMS:
                with self.subTest(settle=settle, item=item):
                    rec(CONFLICT, settle + "\n" + item)

    def test_invariant_message_wins(self):
        msg = refusal(CONFLICT, "**confirm CN-2** · Devon\n**link I-1** · threatens · CN-1")
        self.assertIn("not allowed on a insight", msg)
        msg = refusal(
            release2(CN=["CN-1 — c\n*contradicts:* CN-2", "CN-2 — d"], movements=3), "**confirm CN-1** · Devon"
        )
        self.assertIn("invariant 6", msg)

    def test_demotion_leaves_conflict_open(self):
        self.assertIn(
            "I-1 contradicts O-2", refusal(CONFLICT, "**move CN-1 → O** · demoted · unsure\n**confirm CN-2** · Devon")
        )

    def test_requirements_must_and_wont(self):
        text = release2(
            R=["R-1 — must\n*contradicts:* R-2", "R-2 — won't\n*priority:* won't · 2026-12-13 · out"], CN=["CN-1 — c"]
        )
        self.assertIn("R-1 contradicts R-2", refusal(text, "**confirm CN-1** · Devon"))
        rec(text, "**move R-2 → D** · invalidated · not a constraint\n**confirm CN-1** · Devon")
        rec(text, "**move R-1 → D** · invalidated · not a constraint\n**confirm CN-1** · Devon")

    def test_restatement_settles_and_confirms(self):
        new, _ = rec(CONFLICT, "**CN-new1 — c, restated**\n`stated` · Devon · 2026-12-15\n*supersedes:* CN-1")
        self.assertFalse(new.is_standing("CN-1"))
        self.assertEqual(new.legacy_conflicts(None), [])

    def test_cross_idea_conflict_via_others(self):
        here = release2(CN=["CN-1 — c"])
        other = release2(id="IDEA-002", I=["I-2 — no\n*contradicts:* CN-1 in IDEA-001"])
        self.assertIn(
            "I-2 in IDEA-002 contradicts CN-1", refusal2(here, "**confirm CN-1** · Devon", [other], ["IDEA-002"])
        )
        rec2(here, "**confirm CN-1** · Devon", [other])  # no others: not seen
        archived = other.replace('status: "active"', 'status: "abandoned"')
        rec2(here, "**confirm CN-1** · Devon", [archived], ["IDEA-002"])


R3 = ["2026-11-20 · resolved · done"]
IDEA_003 = release2(
    id="IDEA-003",
    status="resolved",
    resolution=R3,
    A=["A-2 — The vendor sends each callback at most once."],
    Q=["Q-5 — Is dedup needed?"],
    Qr=["Q-1 — How are callbacks processed?\n*answered by:* CN-1"],
    O=["O-2 — Rely on the vendor's deduplication."],
    I=["I-1 — Callbacks arrive in order."],
    CN=["CN-1 — Process callbacks without deduplication.\n*rests on:* A-2"],
    RK=["RK-1 — The vendor may change delivery."],
)


def idea12(link_to: str = "A-2", extra: Iterable[str] = ()) -> str:
    return release2(
        id="IDEA-012",
        I=[f"I-4 — The vendor resends unacknowledged callbacks.\n*contradicts:* {link_to} in IDEA-003", *list(extra)],
        CN=["CN-3 — Retry with backoff."],
    )


class TakeDownTest(unittest.TestCase):
    def test_open_conflict_with_resolved_idea(self):
        msg = refusal2(idea12(), "**confirm CN-3** · Devon", [IDEA_003])
        self.assertEqual(
            msg,
            "IDEA-012 has an open conflict: I-4 contradicts A-2 in IDEA-003; settle one side first "
            "(invalidate, kill or supersede it); A-2 in IDEA-003 is in a resolved idea: take it "
            "down from here with invalidate",
        )
        self.assertIn("with kill", refusal2(idea12("O-2"), "**confirm CN-3** · Devon", [IDEA_003]))
        self.assertIn("with invalidate or kill", refusal2(idea12("I-1"), "**confirm CN-3** · Devon", [IDEA_003]))
        self.assertIn("with close", refusal2(idea12("RK-1"), "**confirm CN-3** · Devon", [IDEA_003]))
        for status in ("abandoned", "superseded"):
            archived = IDEA_003.replace('status: "resolved"', f'status: "{status}"')
            rec2(idea12(), "**confirm CN-3** · Devon", [archived])

    def test_invalidate(self):
        new, res = rec2(
            idea12(), "**invalidate A-2 in IDEA-003 by I-4** · the vendor resends\n**confirm CN-3** · Devon", [IDEA_003]
        )
        self.assertEqual(new.entry("I-4").tail[-1].render(), "*invalidates:* A-2 in IDEA-003")
        old = res.others_written[0]
        self.assertEqual(old.entry("A-2").tail[-1].render(), "*invalidated by:* 2026-12-15 · I-4 in IDEA-012")
        self.assertEqual(old.resolution[-1], "2026-12-15 · invalidated · A-2 by I-4 in IDEA-012 · the vendor resends")
        expected = (
            IDEA_003.replace('updated: "2026-12-13"', 'updated: "2026-12-15"')
            .replace(
                "**A-2 — The vendor sends each callback at most once.**\n`stated` · Devon · 2026-12-13\n",
                "**A-2 — The vendor sends each callback at most once.**\n`stated` · Devon · 2026-12-13\n"
                "*invalidated by:* 2026-12-15 · I-4 in IDEA-012\n",
            )
            .replace(
                "- 2026-11-20 · resolved · done\n",
                "- 2026-11-20 · resolved · done\n"
                "- 2026-12-15 · invalidated · A-2 by I-4 in IDEA-012 · the vendor resends\n",
            )
        )
        self.assertEqual(render(old), expected)
        self.assertFalse(old.is_standing("A-2"))
        self.assertEqual(old.status, "resolved")
        self.assertEqual(
            res.taken_down,
            [{"entry": "A-2 in IDEA-003", "how": "invalidated", "rested_on_by": ["CN-1"], "answers": []}],
        )
        self.assertEqual(new.legacy_conflicts(lambda i: old if i == "IDEA-003" else None), [])

    def test_kill_option_and_question(self):
        for target, _kind in (("O-2", "option"), ("Q-5", "question")):
            with self.subTest(target=target):
                new, res = rec2(idea12(target), f"**kill {target} in IDEA-003 by I-4** · not pursued", [IDEA_003])
                self.assertEqual(new.entry("I-4").tail[-1].render(), f"*kills:* {target} in IDEA-003")
                old = res.others_written[0]
                self.assertEqual(
                    old.entry(target).tail[-1].render(), "*set aside:* 2026-12-15 · killed by I-4 in IDEA-012"
                )
                self.assertEqual(old.resolution[-1], f"2026-12-15 · killed · {target} by I-4 in IDEA-012 · not pursued")
                self.assertEqual(res.taken_down[0]["how"], "killed")

    def test_close_risk(self):
        before = parse(idea12("RK-1"))
        new, res = rec2(idea12("RK-1"), "**close RK-1 in IDEA-003 by I-4** · no longer a concern", [IDEA_003])
        old = res.others_written[0]
        self.assertIsNone(old.get("RK-1"))
        self.assertEqual(
            old.history[-1].render(),
            '| RK-1 | - | closed | 2026-12-15 | no longer a concern (was: "The vendor may change delivery.") |',
        )
        self.assertEqual(old.resolution[-1], "2026-12-15 · closed · RK-1 by I-4 in IDEA-012 · no longer a concern")
        self.assertEqual([e.render() for e in new.entries()], [e.render() for e in before.entries()])
        self.assertEqual(new.history, [])
        self.assertEqual(res.taken_down[0]["how"], "closed")

    def test_answers_listed(self):
        text = release2(
            id="IDEA-003",
            status="resolved",
            resolution=R3,
            Qr=["Q-1 — q?\n*answered by:* I-1"],
            I=["I-1 — once"],
            history=[("Q-2", "I-1", "pruned", "Pruned?")],
        )
        _, res = rec2(idea12("I-1"), "**kill I-1 in IDEA-003 by I-4** · x", [text])
        self.assertEqual(res.taken_down[0]["answers"], ["Q-1", "Q-2"])

    def test_refusals(self):
        r = "**invalidate A-2 in IDEA-003 by I-4** · x"
        self.assertIn("reconciling report", refusal2(idea12(), r, [IDEA_003], reconcile=False))
        active = IDEA_003.replace('status: "resolved"', 'status: "active"')
        self.assertIn("IDEA-003 is active; settle the conflict there with a move", refusal2(idea12(), r, [active]))
        for status in ("abandoned", "superseded"):
            self.assertIn(
                f"IDEA-003 is {status}", refusal2(idea12(), r, [IDEA_003.replace('"resolved"', f'"{status}"')])
            )
        aside = IDEA_003.replace(
            "**A-2 — The vendor sends each callback at most once.**\n`stated` · Devon · 2026-12-13\n",
            "**A-2 — The vendor sends each callback at most once.**\n`stated` · Devon · 2026-12-13\n"
            "*invalidated by:* 2026-12-14 · I-9 in IDEA-012\n",
        )
        self.assertIn("A-2 in IDEA-003 is not standing", refusal2(idea12(), r, [aside]))
        self.assertIn(
            "O-2 is an option; use kill",
            refusal2(idea12("O-2"), "**invalidate O-2 in IDEA-003 by I-4** · x", [IDEA_003]),
        )
        self.assertIn(
            "A-2 is an assumption; use invalidate",
            refusal2(idea12(), "**kill A-2 in IDEA-003 by I-4** · x", [IDEA_003]),
        )
        self.assertIn(
            "A-2 is an assumption; use invalidate",
            refusal2(idea12(), "**close A-2 in IDEA-003 by I-4** · x", [IDEA_003]),
        )
        self.assertIn(
            "RK-1 is a risk; use close", refusal2(idea12("RK-1"), "**kill RK-1 in IDEA-003 by I-4** · x", [IDEA_003])
        )
        self.assertIn(
            "standing insight or assumption of IDEA-012; CN-3 is not one",
            refusal2(idea12(), "**invalidate A-2 in IDEA-003 by CN-3** · x", [IDEA_003]),
        )
        killed = idea12(extra=["I-5 — rules out\n*kills:* I-4"]).replace(
            "*contradicts:* A-2 in IDEA-003", "*contradicts:* A-2 in IDEA-003\n*set aside:* 2026-12-14 · killed by I-5"
        )
        self.assertIn("I-4 is not one", refusal2(killed, r, [IDEA_003]))
        self.assertIn(
            "must already be in IDEA-012", refusal2(idea12(), "**invalidate A-2 in IDEA-003 by I-9** · x", [IDEA_003])
        )
        unlinked = release2(id="IDEA-012", I=["I-4 — resends"])
        self.assertIn("no 'contradicts' link joins I-4 and A-2 in IDEA-003", refusal2(unlinked, r, [IDEA_003]))
        broken = IDEA_003.replace("movements: 0", "movements: 4")
        self.assertIn("the report would break, in IDEA-003, invariant 6", refusal2(idea12(), r, [broken]))

    def test_link_variants_accepted(self):
        r = "**invalidate A-2 in IDEA-003 by I-4** · x"
        on_old = IDEA_003.replace(
            "**A-2 — The vendor sends each callback at most once.**\n`stated` · Devon · 2026-12-13\n",
            "**A-2 — The vendor sends each callback at most once.**\n`stated` · Devon · 2026-12-13\n"
            "*contradicts:* I-4 in IDEA-012\n",
        )
        bare = release2(id="IDEA-012", I=["I-4 — resends"], CN=["CN-3 — c"])
        rec2(bare, r, [on_old])
        # Followed forward through a move of either side.
        moved_old = release2(
            id="IDEA-003", status="resolved", resolution=R3, A=["A-2 — once"], history=[("I-1", "A-2", "demoted", "x")]
        )
        rec2(idea12("I-1"), r, [moved_old])
        moved_here = release2(id="IDEA-012", I=["I-4 — resends"], history=[("A-1", "I-4", "promoted", "x")])
        old_names_a1 = on_old.replace("*contradicts:* I-4 in IDEA-012", "*contradicts:* A-1 in IDEA-012")
        rec2(moved_here, r, [old_names_a1])
        # A link written later in the same report: retired in release 3 (no report writes one).
        self.assertIn("'contradicts' is retired", refusal_parse(r + "\n**link I-4** · contradicts · A-2 in IDEA-003"))

    def test_others_read_through_load(self):
        on_old = IDEA_003.replace(
            "**A-2 — The vendor sends each callback at most once.**\n`stated` · Devon · 2026-12-13\n",
            "**A-2 — The vendor sends each callback at most once.**\n`stated` · Devon · 2026-12-13\n"
            "*contradicts:* I-4 in IDEA-012\n",
        )
        bare = release2(id="IDEA-012", I=["I-4 — resends"], CN=["CN-3 — c"])
        self.assertIn(
            "A-2 in IDEA-003 contradicts I-4", refusal2(bare, "**confirm CN-3** · Devon", [on_old], ["IDEA-003"])
        )
        rec2(bare, "**invalidate A-2 in IDEA-003 by I-4** · x\n**confirm CN-3** · Devon", [on_old], ["IDEA-003"])

    def test_link_directives_refused(self):
        msg = refusal2(idea12("O-2"), "**link I-4** · kills · O-2 in IDEA-003", [IDEA_003])
        self.assertIn("a resolved idea's entry is killed with **kill**", msg)

    def test_taken_down_answers_reopen(self):
        three = release2(
            id="IDEA-003", status="resolved", resolution=R3, Qr=["Q-1 — q?\n*answered by:* CN-1"], CN=["CN-1 — c"]
        )
        twelve = release2(id="IDEA-012", I=["I-4 — no\n*contradicts:* CN-1 in IDEA-003"])
        new12, res = rec2(twelve, "**invalidate CN-1 in IDEA-003 by I-4** · x", [three])
        old = res.others_written[0]
        self.assertTrue(old.entry("Q-1").resolved)
        ps = check_idea(old, {"IDEA-012": new12}.get)
        self.assertIn(("warning", "answer-gone"), [(p.severity, p.code) for p in ps])
        # A question of an active idea answered by it reopens at its next report.
        seven = release2(id="IDEA-007", Qr=["Q-3 — q?\n*answered by:* CN-1 in IDEA-003"])
        _, r7 = rec2(seven, f"**I-new1 — x**\n{A}", [render(old)])
        self.assertEqual(r7.reopened, ["Q-3"])
        # IDEA-003's own question reopens at its first report after restore.
        restored = render(old).replace('status: "resolved"', 'status: "active"')
        _, r3 = rec2(restored, f"**I-new1 — x**\n{A}", [render(new12)])
        self.assertEqual(r3.reopened, ["Q-1"])

    def test_superseded_answer_taken_down(self):
        three = release2(
            id="IDEA-003",
            status="resolved",
            resolution=R3,
            Qr=["Q-1 — q?\n*answered by:* I-1"],
            I=["I-1 — old\n*set aside:* 2026-12-14 · superseded by I-2", "I-2 — new\n*supersedes:* I-1"],
        )
        twelve = release2(id="IDEA-012", I=["I-4 — no\n*contradicts:* I-2 in IDEA-003"])
        new12, res = rec2(twelve, "**invalidate I-2 in IDEA-003 by I-4** · x", [three])
        restored = render(res.others_written[0]).replace('status: "resolved"', 'status: "active"')
        _, r3 = rec2(restored, f"**I-new1 — x**\n{A}", [render(new12)])
        self.assertEqual(r3.reopened, ["Q-1"])

    def test_pruned_question_readded_once(self):
        three = release2(
            id="IDEA-003",
            status="resolved",
            resolution=R3,
            I=["I-1 — once"],
            history=[("Q-2", "I-1", "pruned", "Pruned?")],
        )
        twelve = release2(id="IDEA-012", I=["I-4 — no\n*contradicts:* I-1 in IDEA-003"])
        new12, res = rec2(twelve, "**invalidate I-1 in IDEA-003 by I-4** · x", [three])
        old = res.others_written[0]
        ps = check_idea(old, {"IDEA-012": new12}.get)
        self.assertIn("pruned-answer-gone", [p.code for p in ps])
        restored = render(old).replace('status: "resolved"', 'status: "active"')
        again, r3 = rec2(restored, f"**I-new1 — x**\n{A}", [render(new12)])
        self.assertEqual(r3.readded, [{"id": "Q-3", "from": "Q-2"}])
        _, r4 = rec2(render(again), f"**I-new2 — y**\n{A}", [render(new12)])
        self.assertEqual(r4.readded, [])

    def test_merge_carries_take_down_links(self):
        for verb, target in (("invalidate", "A-2"), ("kill", "O-2")):
            with self.subTest(verb=verb):
                twelve = idea12(target, extra=["I-5 — same"])
                new12, res = rec2(twelve, f"**{verb} {target} in IDEA-003 by I-4** · x", [IDEA_003])
                old = render(res.others_written[0])
                merged, _ = rec2(render(new12), "**merge I-4 → I-5** · same", [old])
                link = "invalidates" if verb == "invalidate" else "kills"
                self.assertEqual(merged.entry("I-5").tail[-1].render(), f"*{link}:* {target} in IDEA-003")
                both = {"IDEA-012": merged, "IDEA-003": parse(old)}
                self.assertEqual(failures(check_idea(merged, both.get)), [])
                self.assertEqual(failures(check_idea(parse(old), both.get)), [])

    def test_step_8_checks_named_idea(self):
        twelve = release2(id="IDEA-012", I=["I-4 — no\n*invalidates:* A-2 in IDEA-003", "I-6 — six"])
        three = release2(
            id="IDEA-003",
            status="resolved",
            resolution=R3,
            A=[
                "A-2 — once\n*invalidated by:* 2026-12-14 · I-4 in IDEA-012",
                "A-3 — twice\n*invalidated by:* 2026-12-14 · I-6 in IDEA-012",
            ],
        )
        msg = refusal2(twelve, f"**I-new1 — x**\n{A}", [three])
        self.assertIn("in IDEA-003, invariant 12: A-3", msg)


if __name__ == "__main__":
    unittest.main()
