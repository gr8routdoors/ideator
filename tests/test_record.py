import unittest

from idea.apply import Refused, apply_report, prunable
from idea.document import parse, render
from idea.report import parse_report
from tests.helpers import fixture, make_idea

TODAY = "2026-12-15"
A = "`assumed` · - · 2026-12-15"


def rec(text, report, reconcile=True, others=None):
    idea = parse(text)
    ideas = {k: parse(v) for k, v in (others or {}).items()}
    new, res = apply_report(idea, parse_report(report), reconcile, ideas.get, TODAY)
    # Every result must render and re-parse identically.
    assert render(parse(render(new))) == render(new)
    return new, res


def refusal(text, report, reconcile=True, others=None):
    try:
        rec(text, report, reconcile, others)
    except Refused as ex:
        return ex.message
    raise AssertionError("not refused")


def refusal_parse(report):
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
        self.assertEqual(new.get("I-2").headline, "b")

    def test_never_reuses_after_merge_prune_close(self):
        text = make_idea(I=["I-3 — i"], RK=[], history=[("I-4", "I-3", "merged", "x"), ("Q-5", "I-3", "pruned", "q?"),
                                                        ("RK-2", "-", "closed", "x")])
        new, res = rec(text, f"**I-new1 — a**\n{A}\n**Q-new1 — q?**\n{A}\n**RK-new1 — r**\n{A}\n*threatens:* I-3")
        self.assertEqual(res.assigned, {"I-new1": "I-5", "Q-new1": "Q-6", "RK-new1": "RK-3"})

    def test_placeholder_replaced_in_prose(self):
        new, res = rec(BASE, f"**I-new1 — a**\n{A}\nSee I-new1 and RK-new1.\n**RK-new1 — about I-new1**\n{A}\n*threatens:* I-new1")
        self.assertEqual(new.get("I-2").body, ["See I-2 and RK-2."])
        self.assertEqual(new.get("RK-2").headline, "about I-2")

    def test_move_and_new_entry_same_prefix(self):
        new, res = rec(BASE, f"**I-new1 — new**\n{A}\n**move CN-1 → I** · demoted · less sure")
        self.assertEqual(res.assigned, {"I-new1": "I-2"})
        self.assertEqual(res.moved, {"CN-1": "I-3"})


class MovesTest(unittest.TestCase):
    def test_each_legal_pair(self):
        cases = [("A-1", "I", "promoted"), ("I-1", "CN", "promoted"), ("O-1", "CN", "promoted"),
                 ("CN-1", "I", "demoted"), ("CN-1", "Q", "demoted"), ("CN-1", "O", "demoted"),
                 ("I-1", "Q", "demoted"), ("I-1", "A", "demoted"),
                 ("R-1", "D", "invalidated"), ("A-1", "D", "invalidated"), ("I-1", "D", "invalidated"),
                 ("CN-1", "D", "invalidated"), ("Q-1", "D", "killed"), ("O-1", "D", "killed"),
                 ("I-1", "D", "killed"), ("A-1", "Q", "reframed"), ("Q-1", "O", "reframed")]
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
        self.assertEqual(new.get("Q-4").headline, "Is it so?")
        self.assertEqual(new.history[-1].note, 'Unsure now. (was: "Conclusion.")')
        new, _ = rec(BASE, '**move CN-1 → I** · demoted · Unsure now.')
        self.assertEqual(new.history[-1].note, "Unsure now.")

    def test_discard_body_lines(self):
        new, _ = rec(BASE, "**move A-1 → D** · invalidated · It is false.\n**move Q-1 → D** · killed · Not pursued.")
        self.assertEqual(new.get("D-1").body[0], "Invalidated: It is false.")
        self.assertEqual(new.get("D-2").body[0], "Killed: Not pursued.")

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
        self.assertTrue(new.get("Q-1").resolved)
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
        self.assertTrue(new.get("Q-1").resolved)
        other_after = make_idea(id="IDEA-002", Q=["Q-1 — not sure?"], history=[("CN-2", "Q-1", "demoted", "x")])
        again, res = rec(render(new), f"**I-new1 — x**\n{A}", others={"IDEA-002": other_after})
        self.assertEqual(res.reopened, ["Q-1"])
        self.assertEqual(again.get("Q-1").tail[-1].render(), "*reopened:* 2026-12-15 · answer now Q-1 in IDEA-002")
        self.assertEqual(prunable(new, {"IDEA-002": parse(other)}.get), ["Q-3"])

    def test_superseded_answer_stands_through_replacement(self):
        text = make_idea(Qr=["Q-1 — q?\n*answered by:* I-1"], I=["I-1 — old"])
        new, res = rec(text, f"**I-new1 — better**\n{A}\n*supersedes:* I-1")
        self.assertEqual(res.reopened, [])
        self.assertTrue(new.get("Q-1").resolved)

    def test_answer_reopen_answer_reopen(self):
        text = make_idea(Q=["Q-1 — q?"], I=["I-1 — i"])
        t, _ = rec(text, "**answer Q-1 by I-1**")
        t, res = rec(render(t), "**move I-1 → Q** · demoted · unsure")
        self.assertEqual(res.reopened, ["Q-1"])
        t, _ = rec(render(t), f"**CN-new1 — now sure**\n{A}\n**answer Q-1 by CN-new1**")
        self.assertTrue(t.get("Q-1").resolved)
        t, res = rec(render(t), "**move CN-1 → O** · demoted · back to weighing")
        self.assertEqual(res.reopened, ["Q-1"])
        q = t.get("Q-1")
        self.assertEqual([x.render().split(":*")[0] for x in q.tail],
                         ["*answered by", "*reopened", "*answered by", "*reopened"])

    def test_no_reopen_when_conclusion_demoted_to_insight(self):
        new, res = rec(BASE, "**move CN-1 → I** · demoted · less sure")
        self.assertEqual(res.reopened, [])
        self.assertTrue(new.get("Q-3").resolved)

    def test_pruned_question_readded(self):
        text = make_idea(CN=["CN-1 — c"], history=[("Q-4", "CN-1", "pruned", "Was it so?")])
        new, res = rec(text, "**move CN-1 → Q** · demoted · not sure")
        self.assertEqual(res.readded, [{"id": "Q-6", "from": "Q-4"}])
        q = new.get("Q-6")
        self.assertEqual(q.headline, "Was it so?")
        self.assertEqual(q.provenance.render(), "`derived` · from Q-4 · 2026-12-15")
        self.assertEqual(q.tail[0].render(), "*reopened:* 2026-12-15 · answer now Q-5")
        again, res2 = rec(render(new), f"**I-new1 — x**\n{A}")
        self.assertEqual(res2.readded, [])


class OptionsTest(unittest.TestCase):
    def test_addresses(self):
        new, _ = rec(BASE, f"**O-new1 — opt**\n{A}\n*addresses:* Q-1, IDEA-001")
        self.assertEqual(new.get("O-2").tail[0].render(), "*addresses:* Q-1, IDEA-001")
        self.assertIn("must point to questions", refusal(BASE, f"**O-new1 — opt**\n{A}\n*addresses:* I-1"))
        self.assertIn("only this idea's own ID", refusal(BASE, f"**O-new1 — opt**\n{A}\n*addresses:* IDEA-009"))

    def test_choose_with_answer_reject_and_put_back(self):
        new, res = rec(BASE, "**move O-1 → CN** · promoted · chosen\n**answer Q-1 by O-1**")
        self.assertEqual(res.moved, {"O-1": "CN-2"})
        self.assertEqual(new.get("Q-1").tail[-1].render(), "*answered by:* CN-2")
        self.assertTrue(res.progress)
        new, _ = rec(BASE, "**move O-1 → D** · killed · rejected")
        self.assertEqual(new.get("D-1").body[0], "Killed: rejected")
        new, _ = rec(BASE, "**move CN-1 → O** · demoted · weigh again")
        self.assertEqual(new.get("O-2").headline, "Conclusion.")


class RequirementsTest(unittest.TestCase):
    def test_prioritize(self):
        new, _ = rec(BASE, "**prioritize R-1** · should · softer")
        self.assertEqual(new.priority("R-1"), "should")
        self.assertIn("already has priority must", refusal(BASE, "**prioritize R-1** · must · x"))
        self.assertIn("standing requirement", refusal(BASE, "**prioritize Q-1** · must · x"))

    def test_meets_and_fails(self):
        new, _ = rec(BASE, "**link O-1** · meets · R-1\n**link CN-1** · fails · R-2")
        self.assertEqual(new.get("O-1").tail[-1].render(), "*meets:* R-1")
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
        self.assertEqual(new.get("CN-1").tail[-1].render(), "*confirmed by:* Devon · 2026-12-15")
        self.assertIn("standing conclusion", refusal(BASE, "**confirm I-1** · Devon"))

    def test_confirmed_by_on_new_conclusion_and_imported(self):
        new, _ = rec(BASE, "**CN-new1 — c**\n`stated` · Devon · 2026-12-15\n*confirmed by:* Devon · 2026-12-15")
        self.assertEqual(len(new.get("CN-2").notes("confirmed by")), 1)
        text = make_idea(I=["I-1 — from a doc\n`imported` · spec.md, §2 · 2026-12-13"])
        self.assertIn("invariant 10", refusal(text, "**move I-1 → CN** · promoted · agreed"))
        new, _ = rec(text, "**move I-1 → CN** · promoted · agreed\n**confirm I-1** · Devon")
        self.assertEqual(new.get("CN-1").provenance.kind, "imported")

    def test_notes_kept_on_moved_entry(self):
        text = make_idea(CN=["CN-1 — c\n*confirmed by:* Devon · 2026-12-13\n*rests on:* CN-1"])
        new, _ = rec(text, "**move CN-1 → I** · demoted · x")
        self.assertEqual([t.render() for t in new.get("I-1").tail],
                         ["*confirmed by:* Devon · 2026-12-13", "*rests on:* CN-1"])


class RisksTest(unittest.TestCase):
    def test_threatens_any_entry(self):
        for target in ("R-1", "A-1", "Q-1", "Q-3", "O-1", "I-1", "CN-1"):
            new, _ = rec(BASE, f"**RK-new1 — r**\n{A}\n*threatens:* {target}")
            self.assertEqual(new.get("RK-2").tail[0].render(), f"*threatens:* {target}")
        self.assertIn("not allowed on a insight", refusal(BASE, "**link I-1** · threatens · CN-1"))

    def test_state_changes(self):
        new, _ = rec(BASE, "**risk RK-1 → mitigated** · capped")
        self.assertEqual(new.risk_state("RK-1"), "mitigated")
        new, _ = rec(render(new), "**risk RK-1 → accepted** · Devon · fine")
        self.assertEqual(new.get("RK-1").tail[-1].render(), "*state:* accepted · 2026-12-15 · Devon · fine")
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
        self.assertEqual(new.get("Q-1").tail[-1].render(), "*set aside:* 2026-12-15 · killed by I-2")
        self.assertEqual(new.get("O-1").tail[-1].render(), "*set aside:* 2026-12-15 · killed by I-2")
        self.assertEqual(new.get("I-2").tail[-1].render(), "*set aside:* 2026-12-15 · superseded by I-1")
        self.assertFalse(new.is_open_question("Q-1"))

    def test_set_aside_refusals(self):
        aside = make_idea(Q=["Q-1 — q?\n*set aside:* 2026-12-14 · killed by I-1"], I=["I-1 — i\n*kills:* Q-1", "I-2 — j"])
        self.assertIn("standing targets", refusal(aside, "**link I-2** · kills · Q-1"))
        self.assertIn("must point to", refusal(make_idea(D=["D-1 — d"], I=["I-1 — i"]), "**link I-1** · kills · D-1"))
        self.assertIn("must point to", refusal(BASE, "**link I-1** · kills · CN-1"))
        self.assertIn("same kind", refusal(BASE, "**link I-1** · supersedes · CN-1"))
        self.assertIn("own entry", refusal(BASE, "**link I-1** · kills · I-1"))
        self.assertIn("must point into this idea", refusal(BASE, "**link I-1** · kills · Q-1 in IDEA-002",
                                                           others={"IDEA-002": make_idea(id="IDEA-002", Q=["Q-1 — q?"])}))


class LinksTest(unittest.TestCase):
    def test_any_kind_links(self):
        for name in ("rests on", "supports", "narrows", "contradicts"):
            for subject in ("R-1", "A-1", "Q-1", "O-1", "I-1", "CN-1", "RK-1"):
                new, _ = rec(BASE, f"**link {subject}** · {name} · A-1")
                self.assertEqual(new.get(subject).tail[-1].render(), f"*{name}:* A-1")

    def test_mitigates_only_risks(self):
        new, _ = rec(BASE, "**link I-1** · mitigates · RK-1")
        self.assertIn("must point to risks", refusal(BASE, "**link I-1** · mitigates · CN-1"))

    def test_link_targets_followed_forward(self):
        text = make_idea(I=["I-1 — i"], D=["D-1 — d"], history=[("A-1", "D-1", "invalidated", "x")])
        new, _ = rec(text, "**link I-1** · rests on · A-1")
        self.assertEqual(new.get("I-1").tail[-1].render(), "*rests on:* A-1")

    def test_cross_idea_links(self):
        other = make_idea(id="IDEA-002", R=["R-1 — there"])
        new, _ = rec(BASE, "**link O-1** · meets · R-1 in IDEA-002", others={"IDEA-002": other})
        self.assertEqual(new.get("O-1").tail[-1].render(), "*meets:* R-1 in IDEA-002")
        self.assertIn("not an entry of IDEA-002", refusal(BASE, "**link O-1** · meets · R-7 in IDEA-002",
                                                          others={"IDEA-002": other}))
        self.assertIn("IDEA-002 does not exist", refusal(BASE, "**link O-1** · meets · R-1 in IDEA-002"))

    def test_unallocated_local_target(self):
        self.assertIn("not an entry of IDEA-001", refusal(BASE, "**link I-1** · rests on · A-9"))


class ProvenanceTest(unittest.TestCase):
    def test_imported_kinds(self):
        new, _ = rec(BASE, "**I-new1 — doc says**\n`imported` · spec.md, §3 · 2026-12-15")
        self.assertEqual(new.get("I-2").provenance.render(), "`imported` · spec.md, §3 · 2026-12-15")
        P = "`imported` · spec.md, §3 · 2026-12-15"
        report = "\n".join([
            f"**R-new1 — must r**\n{P}\n*priority:* must · 2026-12-15 · the source says must",
            f"**A-new1 — a**\n{P}", f"**Q-new1 — q?**\n{P}", f"**O-new1 — o**\n{P}", f"**I-new1 — i**\n{P}",
            f"**RK-new1 — rk**\n{P}\n*threatens:* O-new1",
            f"**CN-new1 — cn**\n{P}\n*confirmed by:* Devon · 2026-12-15"])
        new, res = rec(BASE, report)
        for ph, ident in res.assigned.items():
            self.assertEqual(new.get(ident).provenance.kind, "imported", ph)
        self.assertEqual(new.priority(res.assigned["R-new1"]), "must")
        self.assertIn("needs a priority note", refusal_parse(f"**R-new1 — r**\n{P}"))


class ReconcileTest(unittest.TestCase):
    def test_each_item_needs_reconcile(self):
        items = ["**move A-1 → I** · promoted · x", "**merge Q-2 → Q-1** · x", "**answer Q-1 by I-1**",
                 "**risk RK-1 → closed** · x", f"**I-new1 — h**\n{A}\n**risk RK-1 → happened as I-new1** · x",
                 f"**I-new1 — k**\n{A}\n*kills:* Q-1", "**link I-1** · supersedes · I-1",
                 "**confirm CN-1** · Devon", "**prioritize R-1** · should · x",
                 "**risk RK-1 → accepted** · Devon · x",
                 "**CN-new1 — c**\n`stated` · D · 2026-12-15\n*confirmed by:* D · 2026-12-15",
                 "**R-new1 — r**\n`stated` · D · 2026-12-15\n*priority:* could · 2026-12-15 · x"]
        for item in items:
            with self.subTest(item=item):
                self.assertIn("reconciling report", refusal(BASE, item, reconcile=False))

    def test_additions_accepted_without_reconcile(self):
        new, res = rec(BASE, f"**I-new1 — i**\n{A}\n*rests on:* A-1\n**link O-1** · addresses · Q-2\n"
                             "**risk RK-1 → mitigated** · x\n**link I-1** · narrows · Q-1", reconcile=False)
        self.assertEqual(new.header["update_count"], 2)


class CountersTest(unittest.TestCase):
    def test_progress_and_counters(self):
        new, res = rec(BASE, f"**I-new1 — i**\n{A}")
        self.assertFalse(res.progress)
        self.assertEqual((new.header["update_count"], new.header["reports_since_progress"],
                          new.header["last_progress"], new.header["updated"]), (2, 1, "2026-12-13", TODAY))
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


if __name__ == "__main__":
    unittest.main()
