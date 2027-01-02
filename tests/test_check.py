from __future__ import annotations

import unittest
from collections.abc import Sequence

from idea.check import Problem, check_idea
from idea.document import parse

from tests.helpers import make_idea, set_now, temp_repo
from tests.test_staging import S1, STAGED, imp, record_check, setup, stage


def problems(text: str, others: dict[str, str] | None = None) -> list[Problem]:
    ideas = {k: parse(v) for k, v in (others or {}).items()}
    return check_idea(parse(text), ideas.get)


def codes(text: str, others: dict[str, str] | None = None, severity: str = "failure") -> list[str]:
    return sorted({p.code for p in problems(text, others) if p.severity == severity})


class InvariantsTest(unittest.TestCase):
    """One fixture per invariant of G§11, each breaking only that invariant."""

    def test_valid_files_pass(self):
        self.assertEqual(codes(make_idea(Q=["Q-1 — q?"], I=["I-1 — i\n*narrows:* Q-1"])), [])

    def test_1_order(self):
        self.assertEqual(codes(make_idea(Q=["Q-2 — b?", "Q-1 — a?"])), ["format"])

    def test_3_duplicate_entry(self):
        self.assertEqual(codes(make_idea(Q=["Q-1 — a?", "Q-1 — b?"])), ["duplicate-entry"])

    def test_4_unallocated_citation(self):
        self.assertEqual(codes(make_idea(I=["I-1 — i\n*rests on:* A-9"])), ["citation"])
        self.assertEqual(codes(make_idea(I=["I-1 — i\n`derived` · from A-9 · 2026-12-13"])), ["citation"])
        self.assertEqual(codes(make_idea(O=["O-1 — o\n*addresses:* IDEA-009"])), ["citation"])

    def test_4_cross_idea_citations(self):
        other = make_idea(id="IDEA-002", R=["R-1 — r"])
        holds = make_idea(O=["O-1 — o\n*meets:* R-1 in IDEA-002"])
        self.assertEqual(codes(holds, {"IDEA-002": other}), [])
        self.assertEqual(codes(make_idea(O=["O-1 — o\n*meets:* R-5 in IDEA-002"]), {"IDEA-002": other}), ["citation"])
        self.assertEqual(codes(holds, {}), ["citation"])

    def test_5_history(self):
        live_old = make_idea(I=["I-1 — i"], CN=["CN-1 — c"], history=[("I-1", "CN-1", "promoted", "x")])
        self.assertEqual(codes(live_old), ["history"])
        self.assertEqual(
            codes(make_idea(history=[("Q-1", "I-9", "pruned", "q?")])), ["citation", "history"]
        )  # New is also a citation
        self.assertEqual(codes(make_idea(I=["I-1 — i"], history=[("Q-1", "I-1", "closed", "x")])), ["history"])

    def test_6_moves_and_movements(self):
        self.assertEqual(codes(make_idea(I=["I-1 — i"], history=[("Q-1", "I-1", "promoted", "x")])), ["illegal-move"])
        self.assertEqual(codes(make_idea(I=["I-1 — i"], history=[("Q-1", "I-1", "merged", "x")])), ["illegal-merge"])
        self.assertEqual(codes(make_idea(movements=2)), ["movements"])

    def test_7_kind_specific_tails(self):
        self.assertEqual(codes(make_idea(I=["I-1 — i\n*confirmed by:* D · 2026-12-13"])), ["illegal-note"])
        self.assertEqual(codes(make_idea(I=["I-1 — i\n*addresses:* IDEA-001"])), ["illegal-link"])
        # Allowed through lineage: a demoted conclusion keeps its note.
        ok = make_idea(Q=["Q-1 — q?\n*confirmed by:* D · 2026-12-13"], history=[("CN-1", "Q-1", "demoted", "x")])
        self.assertEqual(codes(ok), [])

    def test_8_resolved_state(self):
        self.assertEqual(codes(make_idea(Qr=["Q-1 — q?"])), ["resolved-state"])
        self.assertEqual(codes(make_idea(Q=["Q-1 — q?\n*answered by:* I-1"], I=["I-1 — i"])), ["resolved-state"])
        gone = make_idea(
            Qr=["Q-1 — q?\n*answered by:* CN-1"], Q=["Q-2 — c?"], history=[("CN-1", "Q-2", "demoted", "x")]
        )
        self.assertEqual(codes(gone), ["resolved-state"])

    def test_9_fork_links(self):
        self.assertEqual(codes(make_idea(Q=["Q-1 — q?\n*forked to:* IDEA-009"])), ["fork-link"])
        src = make_idea(Q=["Q-1 — q?"])
        child = make_idea(id="IDEA-002", forked_from="Q-1 in IDEA-001")
        self.assertEqual(codes(child, {"IDEA-001": src}), ["fork-link"])

    def test_10_imported_conclusion(self):
        self.assertEqual(
            codes(make_idea(CN=["CN-1 — c\n`imported` · a.md, p1 · 2026-12-13"])), ["imported-unconfirmed"]
        )

    def test_11_set_aside(self):
        self.assertEqual(
            codes(make_idea(I=["I-1 — i\n*set aside:* 2026-12-13 · killed by I-2", "I-2 — j"])), ["set-aside"]
        )


def page(number: int, address: str) -> str:
    return f"S-{number} — Page {number}\n*address:* {address}\n*type:* wiki_page · text/markdown"


class SourceChecksTest(unittest.TestCase):
    """Invariants 15 and 16, and the warning for an address (idea-sources.md, release 5)."""

    PIN = "sha256:0123456789abcdef"
    WIKI = "https://wiki.example.org/pages/4711"

    def cites(self, *tail: str, source: str = "S-1") -> str:
        lines = [f"I-1 — i\n`imported` · {source}, Limits · {self.PIN} · 2026-12-10 · It sets the limit.", *tail]
        return make_idea(I=["\n".join(lines)], S=[page(1, self.WIKI)])

    def test_15_numbers(self):
        self.assertEqual(codes(make_idea(S=[page(1, "`a.md`"), page(2, "`b.md`")])), [])
        for numbers in ((1, 3), (2,), (1, 1)):
            text = make_idea(S=[page(n, f"`{i}.md`") for i, n in enumerate(numbers)])
            self.assertIn("sources", codes(text), numbers)

    def test_15_addresses(self):
        for one, other in (
            (self.WIKI, "HTTPS://WIKI.example.org:443/pages/4711"),
            ("`docs/gr\u00fc.md`", "`docs/gru\u0308.md`"),
            (self.WIKI, f"https://elsewhere.example/\n*also at:* {self.WIKI}"),
        ):
            found = problems(make_idea(S=[page(1, one), page(2, other)]))
            self.assertTrue([p for p in found if "invariant 15: S-2 has an address of S-1" in p.message], found)
        for shared in ("none · not recorded", "none · pasted by Kim", "file:///home/kim/a.md"):
            self.assertEqual(codes(make_idea(S=[page(1, shared), page(2, shared)])), [], shared)

    def test_16(self):
        self.assertEqual(codes(self.cites()), [])
        self.assertEqual(codes(self.cites(source="S-2")), ["citation"])
        new = "*also in:* S-1, Limits · sha256:fedcba9876543210 · 2026-12-12 · in place of S-1, Limits{} · Still so."
        self.assertEqual(codes(self.cites(new.format(f" · {self.PIN}"))), [])
        for wrong in ("", " · sha256:1111111111111111"):
            self.assertEqual(codes(self.cites(new.format(wrong))), ["citation"], wrong)

    def test_an_address_that_the_writer_would_not_store(self):
        blob = "https://github.com/acme/docs/blob"
        for address in (
            f"{blob}/main/a.md?plain=1",
            f"{blob}/main/a.md#L10",
            f"{blob}/main/Gr%C3%B6%C3%9Fe.md",
            "https://github.com/acme/docs.git/blob/main/a.md",
        ):
            text = make_idea(S=[page(1, address)])
            self.assertEqual(codes(text), [], address)
            self.assertIn("address", codes(text, severity="warning"), address)
        for address in (f"{blob}/HEAD/a.md", f"{blob}/release%2F2/Größe%20%231.md", self.WIKI, "`docs/a b.md`"):
            self.assertNotIn("address", codes(make_idea(S=[page(1, address)]), severity="warning"), address)


class G4ItemsTest(unittest.TestCase):
    def test_warnings_and_information(self):
        text = make_idea(
            release=2,
            R=["R-1 — r"],
            CN=["CN-1 — c\n*fails:* R-1\n*contradicts:* I-1"],
            I=["I-1 — i\n*rests on:* A-1", "I-2 — j\n*set aside:* 2026-12-13 · killed by D-2"],
            D=["D-1 — a", "D-2 — k\n*kills:* I-2"],
            RK=["RK-1 — r\n*threatens:* D-1", "RK-2 — s\n*threatens:* Q-4"],
            history=[
                ("A-1", "D-1", "invalidated", "x"),
                ("I-3", "D-2", "killed", "x"),
                ("Q-4", "CN-1", "pruned", "q?"),
            ],
        )
        ps = problems(text)
        self.assertEqual([p.code for p in ps if p.severity == "failure"], [])
        self.assertEqual([p.code for p in ps if p.severity == "warning"], ["fails-must", "not-migrated"])
        info = sorted((p.code, p.entry) for p in ps if p.severity == "info")
        self.assertEqual(
            info,
            [
                ("rests-on-discarded", "I-1"),
                ("risk-targets-gone", "RK-1"),
                ("risk-targets-gone", "RK-2"),
                ("set-aside-by-gone", "I-2"),
            ],
        )

    def test_cross_idea_answer_gone_is_warning(self):
        here = make_idea(Qr=["Q-1 — q?\n*answered by:* CN-2 in IDEA-002"], release=2)
        other = make_idea(id="IDEA-002", Q=["Q-1 — x?"], history=[("CN-2", "Q-1", "demoted", "x")])
        ps = problems(here, {"IDEA-002": other})
        self.assertEqual([(p.severity, p.code) for p in ps], [("warning", "answer-gone")])


class ContradictedAnswerTest(unittest.TestCase):
    def warnings(self, text: str, others: dict[str, str] | None = None) -> list[tuple[str, str | None, str]]:
        return [
            (p.code, p.entry, p.message)
            for p in problems(text, others)
            if p.severity == "warning" and p.code == "contradicted-answer"
        ]

    def test_in_this_idea(self):
        text = make_idea(
            release=2, Qr=["Q-1 — q?\n*answered by:* CN-1"], CN=["CN-1 — c"], I=["I-3 — no\n*contradicts:* CN-1"]
        )
        self.assertEqual(
            self.warnings(text), [("contradicted-answer", "Q-1", "Q-1 is resolved by CN-1, which I-3 contradicts")]
        )

    def test_in_the_answers_idea(self):
        here = make_idea(Qr=["Q-1 — q?\n*answered by:* CN-2 in IDEA-002"], release=2)
        other = make_idea(release=2, id="IDEA-002", CN=["CN-2 — c"], I=["I-1 — no\n*contradicts:* CN-2"])
        self.assertEqual(
            self.warnings(here, {"IDEA-002": other}),
            [("contradicted-answer", "Q-1", "Q-1 is resolved by CN-2 in IDEA-002, which I-1 in IDEA-002 contradicts")],
        )

    def test_link_on_the_answer_itself(self):
        text = make_idea(
            release=2, Qr=["Q-1 — q?\n*answered by:* CN-1"], CN=["CN-1 — c\n*contradicts:* I-3"], I=["I-3 — no"]
        )
        self.assertEqual(
            self.warnings(text), [("contradicted-answer", "Q-1", "Q-1 is resolved by CN-1, which I-3 contradicts")]
        )

    def test_followed_forward_and_none_once_reopened(self):
        moved = make_idea(
            release=2,
            Qr=["Q-1 — q?\n*answered by:* I-1"],
            CN=["CN-1 — c"],
            I=["I-3 — no\n*contradicts:* I-1"],
            history=[("I-1", "CN-1", "promoted", "x")],
        )
        self.assertEqual([w[0] for w in self.warnings(moved)], ["contradicted-answer"])
        reopened = make_idea(
            release=2,
            Q=["Q-1 — q?\n*answered by:* CN-1\n*reopened:* 2026-12-14 · answer now CN-1"],
            CN=["CN-1 — c"],
            I=["I-3 — no\n*contradicts:* CN-1"],
        )
        self.assertEqual(self.warnings(reopened), [])

    def test_from_an_open_contradiction_flaw(self):
        flaw = "FL-1 — contradiction: c\n`reviewed` · Priya · 2026-12-14\n*targets:* I-3, CN-1"
        text = make_idea(Qr=["Q-1 — q?\n*answered by:* CN-1"], CN=["CN-1 — c"], I=["I-3 — no"], FL=[flaw])
        self.assertEqual(
            self.warnings(text), [("contradicted-answer", "Q-1", "Q-1 is resolved by CN-1, which I-3 contradicts")]
        )
        linked = make_idea(Qr=["Q-1 — q?\n*answered by:* CN-1"], CN=["CN-1 — c"], I=["I-3 — no\n*contradicts:* CN-1"])
        self.assertEqual(self.warnings(linked), [])  # a migrated idea's `contradicts` link has no effect


class FlawItemsTest(unittest.TestCase):
    def test_not_migrated_and_retired_links(self):
        legacy = make_idea(release=2, CN=["CN-1 — c"], I=["I-3 — no\n*contradicts:* CN-1"])
        self.assertEqual(
            [(p.severity, p.code, p.message) for p in problems(legacy)],
            [
                (
                    "warning",
                    "not-migrated",
                    "I-3 contradicts CN-1: not yet migrated; the next write turns it into a contradiction Flaw",
                )
            ],
        )
        migrated = make_idea(CN=["CN-1 — c"], I=["I-3 — no\n*contradicts:* CN-1"])
        self.assertEqual(
            [(p.severity, p.code, p.message) for p in problems(migrated)],
            [("info", "retired-link", "I-3 contradicts CN-1: release 2 link, no longer in effect")],
        )

    def test_flaws_held_and_a_conclusion_with_an_open_flaw(self):
        text = make_idea(
            CN=["CN-1 — c"],
            D=["D-1 — gone"],
            FL=[
                "FL-1 — unsupported: c\n`reviewed` · Priya · 2026-12-14\n*targets:* CN-1",
                "FL-2 — gap: g\n`reviewed` · Priya · 2026-12-14\n*state:* accepted · 2026-12-15 · Priya · later",
                "FL-3 — error: e\n`reviewed` · Priya · 2026-12-14\n*targets:* D-1",
            ],
        )
        self.assertEqual(
            [(p.severity, p.code, p.entry, p.message) for p in problems(text)],
            [
                ("info", "flaw", "FL-1", "FL-1 (unsupported) is open"),
                ("info", "flaw", "FL-2", "FL-2 (gap) is accepted"),
                ("info", "flaw", "FL-3", "FL-3 (error) is open"),
                ("info", "flaw-targets-gone", "FL-3", "FL-3 targets only entries that are gone; does it still matter?"),
                ("warning", "flawed-conclusion", "CN-1", "CN-1 stands with an open Flaw: FL-1"),
            ],
        )

    def test_a_pruned_flaw_whose_fix_no_longer_stands(self):
        text = make_idea(
            D=["D-1 — r"],
            history=[("FL-1", "R-1", "pruned", "Priya; gap: g"), ("R-1", "D-1", "invalidated", "x")],
        )
        self.assertEqual(
            [(p.severity, p.code, p.message) for p in problems(text)],
            [
                (
                    "warning",
                    "pruned-flaw-fix-gone",
                    "FL-1 was pruned, and its fix R-1 no longer stands; the next report to this idea re-adds it",
                )
            ],
        )
        readded = make_idea(
            D=["D-1 — r"],
            FL=["FL-2 — gap: g\n`derived` · from FL-1 · 2026-12-15\n*reopened:* 2026-12-15 · fix now D-1"],
            history=[("FL-1", "R-1", "pruned", "Priya; gap: g"), ("R-1", "D-1", "invalidated", "x")],
        )
        self.assertEqual([p.code for p in problems(readded) if p.severity != "info"], [])


IDEA12 = make_idea(
    release=2,
    id="IDEA-012",
    I=[
        "I-4 — resends\n*contradicts:* A-2 in IDEA-003\n*invalidates:* A-2 in IDEA-003",
        "I-5 — no dedup\n*contradicts:* O-2 in IDEA-003\n*kills:* O-2 in IDEA-003",
    ],
)
IDEA3 = make_idea(
    id="IDEA-003",
    status="resolved",
    resolution=["2026-12-14 · resolved · done"],
    A=["A-2 — once\n*invalidated by:* 2026-12-15 · I-4 in IDEA-012"],
    O=["O-2 — dedup\n*set aside:* 2026-12-15 · killed by I-5 in IDEA-012"],
    CN=["CN-1 — c\n*rests on:* A-2"],
)


class TakeDownChecksTest(unittest.TestCase):
    def test_matching_notes_and_links_pass(self):
        both = {"IDEA-012": IDEA12, "IDEA-003": IDEA3}
        self.assertEqual(codes(IDEA3, both), [])
        self.assertEqual(codes(IDEA12, both), [])
        info = sorted((p.code, p.entry) for p in problems(IDEA3, both) if p.severity == "info")
        self.assertEqual(info, [("rests-on-taken-down", "CN-1")])

    def test_12_note_without_link(self):
        bare = make_idea(id="IDEA-012", I=["I-4 — resends", "I-5 — no dedup"])
        ps = [p for p in problems(IDEA3, {"IDEA-012": bare}) if p.severity == "failure"]
        self.assertEqual([p.code for p in ps], ["take-down-link", "take-down-link"])
        self.assertIn("run `idea record --repair IDEA-003`", ps[0].message)
        self.assertIn("invariant 12", ps[0].message)

    def test_12_link_without_note(self):
        bare = make_idea(
            id="IDEA-003",
            status="resolved",
            resolution=["2026-12-14 · resolved · done"],
            A=["A-2 — once"],
            O=["O-2 — dedup"],
        )
        ps = [p for p in problems(IDEA12, {"IDEA-003": bare}) if p.severity == "failure"]
        self.assertEqual([(p.code, p.entry) for p in ps], [("take-down-link", "I-4"), ("take-down-link", "I-5")])
        self.assertIn("'invalidated by' note", ps[0].message)
        self.assertIn("'set aside' note", ps[1].message)

    def test_11_does_not_judge_another_ideas_kill(self):
        self.assertNotIn("set-aside", codes(IDEA3, {"IDEA-012": IDEA12}))

    def test_taking_entry_gone(self):
        gone = make_idea(
            release=2,
            id="IDEA-012",
            D=[
                "D-1 — resends\n*contradicts:* A-2 in IDEA-003\n*invalidates:* A-2 in IDEA-003",
                "D-2 — no dedup\n*contradicts:* O-2 in IDEA-003\n*kills:* O-2 in IDEA-003",
            ],
            history=[("I-4", "D-1", "invalidated", "x"), ("I-5", "D-2", "killed", "x")],
        )
        ps = problems(IDEA3, {"IDEA-012": gone})
        self.assertEqual(codes(IDEA3, {"IDEA-012": gone}), [])
        info = sorted((p.code, p.entry) for p in ps if p.severity == "info")
        self.assertIn(("invalidated-by-gone", "A-2"), info)
        self.assertIn(("set-aside-by-gone", "O-2"), info)
        self.assertFalse(parse(IDEA3).is_standing("A-2"))

    def test_4_names_unallocated(self):
        empty = make_idea(id="IDEA-012")
        self.assertIn("citation", codes(IDEA3, {"IDEA-012": empty}))
        msgs = [p.message for p in problems(IDEA3, {"IDEA-012": empty}) if p.code == "citation"]
        self.assertEqual(len(msgs), 2)
        self.assertIn("invalidated by cites I-4 in IDEA-012", msgs[0])
        self.assertIn("set aside cites I-5 in IDEA-012", msgs[1])

    def test_rests_on_taken_down_in_another_idea(self):
        user = make_idea(id="IDEA-007", CN=["CN-2 — c\n*rests on:* A-2 in IDEA-003"])
        ps = problems(user, {"IDEA-003": IDEA3, "IDEA-012": IDEA12})
        self.assertEqual([(p.severity, p.code, p.entry) for p in ps], [("info", "rests-on-taken-down", "CN-2")])

    def test_taken_down_answer_and_pruned_question(self):
        text = make_idea(
            id="IDEA-003",
            status="resolved",
            resolution=["2026-12-14 · resolved · done"],
            Qr=["Q-1 — q?\n*answered by:* I-1"],
            I=["I-1 — once\n*invalidated by:* 2026-12-15 · I-4 in IDEA-012"],
            history=[("Q-2", "I-1", "pruned", "Pruned?")],
        )
        twelve = make_idea(
            release=2,
            id="IDEA-012",
            I=["I-4 — resends\n*contradicts:* I-1 in IDEA-003\n*invalidates:* I-1 in IDEA-003"],
        )
        ps = problems(text, {"IDEA-012": twelve})
        self.assertEqual(
            sorted((p.severity, p.code, p.entry) for p in ps if p.severity != "info"),
            [("warning", "answer-gone", "Q-1"), ("warning", "pruned-answer-gone", "Q-2")],
        )
        readded = text.replace(
            "## Open questions\n\n*(none yet)*",
            "## Open questions\n\n**Q-3 — Pruned?**\n`derived` · from Q-2 · 2026-12-15\n"
            "*reopened:* 2026-12-15 · answer now I-1",
        )
        self.assertNotIn("pruned-answer-gone", [p.code for p in problems(readded, {"IDEA-012": twelve})])


class FolderCheckTest(unittest.TestCase):
    def test_location(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", make_idea(), archived=True)
            r.adopt_all() if False else None
            _code, out, _ = r.run("check")
            self.assertIn("location", [p["code"] for p in out["problems"]])

    def test_merged_branch_duplicates(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", make_idea(Q=["Q-1 — mine?", "Q-1 — theirs?"]))
            r.write_raw("IDEA-002", make_idea(id="IDEA-002"))
            r.write_raw(
                "IDEA-002",
                make_idea(id="IDEA-002", status="abandoned", resolution=["2026-12-13 · abandoned · x"]),
                archived=True,
            )
            r.run("reindex")
            r.commit()
            code, out, _ = r.run("check")
            self.assertEqual(code, 1)
            found = {(p["idea"], p["code"]) for p in out["problems"]}
            self.assertIn(("IDEA-001", "duplicate-entry"), found)
            self.assertIn(("IDEA-002", "duplicate-idea"), found)

    def test_shell_edit_reported_and_pulled_change_not(self):
        with temp_repo() as r:
            r.run("open", "--title", "T", "--problem", "P")
            r.commit()
            code, out, _ = r.run("check")
            self.assertEqual(code, 0, out)
            # A teammate's change arriving by pull matches HEAD.
            r.write_raw("IDEA-001", r.read("IDEA-001").replace("\nP\n", "\nTheir wording.\n"))
            r.commit("teammate")
            self.assertEqual(r.run("check")[0], 0)
            # A shell edit matches neither.
            r.write_raw("IDEA-001", r.read("IDEA-001").replace("Their wording.", "sed was here"))
            code, out, _ = r.run("check")
            self.assertEqual(code, 1)
            self.assertEqual([p["code"] for p in out["problems"]], ["changed-outside"])
            code, out, _ = r.run("check", "IDEA-001")
            self.assertEqual([p["code"] for p in out["problems"]], ["changed-outside"])

    def test_indexed_idea_without_file(self):
        with temp_repo() as r:
            r.run("open", "--title", "T", "--problem", "P")
            r.run("open", "--title", "T2", "--problem", "P")
            r.path("IDEA-002").unlink()
            _code, out, _ = r.run("check")
            found = [p["code"] for p in out["problems"]]
            self.assertIn("missing-file", found)
            self.assertIn("index", found)

    def test_risk_elsewhere_listed_by_check_and_resolve(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", make_idea(CN=["CN-1 — c"]))
            r.write_raw("IDEA-002", make_idea(id="IDEA-002", RK=["RK-1 — r\n*threatens:* CN-1 in IDEA-001"]))
            r.adopt_all()
            code, out, _ = r.run("check", "IDEA-001")
            self.assertEqual(code, 0)
            self.assertEqual(
                [(p["severity"], p["code"], p["entry"]) for p in out["problems"]], [("info", "risk-elsewhere", "CN-1")]
            )
            code, out, _ = r.run("resolve", "IDEA-001", "--summary", "Done")
            self.assertEqual(out["risks_not_closed"], [{"id": "RK-1 in IDEA-002", "state": "open"}])
            self.assertIn("- 2026-12-15 · risks not closed · RK-1 in IDEA-002 (open)", r.read("IDEA-001"))

    def test_exit_codes(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", make_idea(R=["R-1 — r"], CN=["CN-1 — c\n*fails:* R-1"]))
            r.adopt_all()
            code, out, _ = r.run("check")
            self.assertEqual((code, [p["severity"] for p in out["problems"]]), (0, ["warning"]))
            code, out, _ = r.run("check", "IDEA-009")
            self.assertEqual(code, 1)


# Release 2, Phase 3: staging files in `idea check` (idea-import.md, step 15).


class StagingCheckTest(unittest.TestCase):
    def test_idea_check(self):
        with temp_repo() as r:
            setup(r)
            out = stage(r, "IDEA-001", STAGED, session=S1)
            record_check(r, "IMPORT-001", out["review"]["check"], "I-new1 | x | y")
            stage(r, "IDEA-001", f"**Q-new1 — q?**\n{imp()}", session=S1)
            _code, out, _ = r.run("check")
            probs = [(p["idea"], p["severity"], p["code"]) for p in out["problems"]]
            self.assertIn(("IMPORT-001", "info", "open-finding"), probs)
            self.assertIn(("IMPORT-002", "info", "uncovered"), probs)
            set_now("2030-01-01T00:00:00Z")
            try:
                out = r.run("check", "IMPORT-002")[1]
                self.assertIn("lost-check", [p["code"] for p in out["problems"]])
            finally:
                set_now(None)
            # A form error, and a closed target.
            (r.ideas / ".imports" / "IMPORT-009.md").write_text('---\nid: "IMPORT-009"\n---\n')
            r.run("resolve", "IDEA-001", "--summary", "x")
            _code, out, _ = r.run("check")
            probs = [(p["idea"], p["severity"], p["code"]) for p in out["problems"]]
            self.assertIn(("IMPORT-009", "failure", "format"), probs)
            self.assertIn(("IMPORT-001", "warning", "staging-target"), probs)


FLP = "`reviewed` · hostile reviewer · 2026-12-16"


def flawed(
    *,
    i: Sequence[str] = ("I-1 — a", "I-2 — b"),
    o: Sequence[str] = (),
    d: Sequence[str] = (),
    fl: Sequence[str] = (),
    fixed: Sequence[str] = (),
    history: Sequence[tuple[str, str, str, str]] = (),
) -> str:
    """A migrated idea with R-1, I-1 and I-2 (unless given), and the given sections and History rows."""
    return make_idea(R=["R-1 — r"], I=list(i), O=list(o), D=list(d), FL=list(fl), FLf=list(fixed), history=history)


class FlawInvariantsTest(unittest.TestCase):
    """Release 3: invariants 1, 5, 7, 13 and 14 for Flaws, one fixture each."""

    def test_valid_flaws_pass(self):
        text = flawed(
            fl=[f"FL-1 — contradiction: a and b\n{FLP}\n*targets:* I-1, I-2", f"FL-2 — gap: none\n{FLP}"],
            fixed=[
                f"FL-3 — error: r is wrong\n{FLP}\n*targets:* R-1\n*fixed by:* 2026-12-16 · I-2 · Priya · I-2 fixes it"
            ],
            history=[("FL-4", "-", "rejected", 'Priya: no (was: "gap: x")')],
        )
        self.assertEqual(codes(text), [])

    def test_1_flaws_need_the_section(self):
        text = make_idea(history=[("FL-1", "-", "rejected", 'Priya: no (was: "gap: x")')], release=2)
        self.assertEqual(codes(text), ["format"])

    def test_5_rejected_and_pruned_rows(self):
        self.assertEqual(codes(flawed(history=[("I-3", "-", "rejected", "x")])), ["history"])
        self.assertEqual(codes(flawed(history=[("FL-1", "I-1", "rejected", "x")])), ["history"])
        self.assertEqual(codes(flawed(history=[("A-1", "I-1", "pruned", "x")])), ["history"])

    def test_7_flaw_notes_only_on_flaws(self):
        self.assertEqual(codes(flawed(o=["O-1 — o\n*fixed by:* 2026-12-16 · I-1 · Priya · x"])), ["illegal-note"])
        self.assertEqual(codes(flawed(o=["O-1 — o\n*targets:* I-1"])), ["illegal-link"])

    def test_13_provenance(self):
        self.assertEqual(codes(flawed(o=[f"O-1 — o\n{FLP}"])), ["flaw"])
        self.assertEqual(codes(flawed(fl=["FL-1 — gap: none"])), ["flaw"])
        derived = "FL-2 — gap: none\n`derived` · from FL-1 · 2026-12-16"
        self.assertEqual(codes(flawed(fl=[derived], history=[("FL-1", "I-1", "pruned", "x")])), [])
        self.assertEqual(codes(flawed(fl=[derived], history=[("FL-1", "-", "rejected", "x")])), ["flaw"])

    def test_13_targets(self):
        cases = [
            f"FL-1 — contradiction: one side\n{FLP}\n*targets:* I-1",
            f"FL-1 — contradiction: twice\n{FLP}\n*targets:* I-1, I-1",
            f"FL-1 — contradiction: two links\n{FLP}\n*targets:* I-1\n*targets:* I-2",
            f"FL-1 — error: nothing\n{FLP}",
            f"FL-1 — gap: elsewhere\n{FLP}\n*targets:* R-1 in IDEA-002",
            f"FL-1 — gap: links\n{FLP}\n*rests on:* I-1",
        ]
        other = make_idea(id="IDEA-002", R=["R-1 — r"])
        for fl in cases:
            with self.subTest(fl=fl):
                self.assertEqual(codes(flawed(fl=[fl]), {"IDEA-002": other}), ["flaw"])
        both_away = f"FL-1 — contradiction: away\n{FLP}\n*targets:* R-1 in IDEA-002, R-2 in IDEA-002"
        other2 = make_idea(id="IDEA-002", R=["R-1 — r", "R-2 — s"])
        self.assertEqual(codes(flawed(fl=[both_away]), {"IDEA-002": other2}), ["flaw"])

    def test_13_no_link_to_a_flaw(self):
        text = flawed(fl=[f"FL-1 — gap: none\n{FLP}"], o=["O-1 — o\n*rests on:* FL-1"])
        self.assertEqual(codes(text), ["flaw"])

    def test_14_fixed_state(self):
        fix = "*fixed by:* 2026-12-16 · I-2 · Priya · x"
        self.assertEqual(codes(flawed(fl=[f"FL-1 — gap: g\n{FLP}\n{fix}"])), ["flaw-state"])
        self.assertEqual(codes(flawed(fixed=[f"FL-1 — gap: g\n{FLP}"])), ["flaw-state"])
        reopened = f"FL-1 — gap: g\n{FLP}\n{fix}\n*reopened:* 2026-12-17 · fix now I-2"
        self.assertEqual(codes(flawed(fl=[reopened])), [])
        self.assertEqual(codes(flawed(fixed=[reopened])), ["flaw-state"])
        accepted = "*state:* accepted · 2026-12-17 · Priya · fine"
        self.assertEqual(codes(flawed(fixed=[f"FL-1 — gap: g\n{FLP}\n{accepted}\n{fix}"])), ["flaw-state"])
        contradiction = f"FL-1 — contradiction: c\n{FLP}\n*targets:* I-1, I-2\n{accepted}"
        self.assertEqual(codes(flawed(fl=[contradiction])), ["flaw-state"])

    def test_14_fix_stands(self):
        gone = flawed(
            fixed=[f"FL-1 — gap: g\n{FLP}\n*fixed by:* 2026-12-16 · D-1 · Priya · x"],
            d=["D-1 — gone"],
            history=[("A-1", "D-1", "invalidated", "x")],
        )
        self.assertEqual(codes(gone), ["flaw-state"])
        taken = flawed(
            i=["I-2 — b"],
            fixed=[f"FL-1 — error: a is wrong\n{FLP}\n*targets:* I-1\n*fixed by:* 2026-12-16 · D-1 · Priya · x"],
            d=["D-1 — a, invalidated"],
            history=[("I-1", "D-1", "invalidated", "x")],
        )
        self.assertEqual(codes(taken), [])


WROW = 'Priya: a draft (was: "x")'


class WithdrawnChecksTest(unittest.TestCase):
    """Release 4: `withdrawn` rows in invariants 5, 11 and 14, and the two new results (G§4, G§11)."""

    def test_5_withdrawn_rows(self):
        self.assertEqual(codes(make_idea(I=["I-1 — i"], history=[("I-2", "-", "withdrawn", WROW)])), [])
        self.assertEqual(codes(flawed(history=[("FL-1", "-", "withdrawn", WROW)])), ["history"])
        self.assertEqual(codes(make_idea(I=["I-1 — i"], history=[("I-2", "I-1", "withdrawn", WROW)])), ["history"])
        self.assertEqual(codes(make_idea(I=["I-1 — i"], history=[("I-1", "-", "withdrawn", WROW)])), ["history"])

    def test_11_setter_withdrawn(self):
        aside = "I-1 — i\n*set aside:* 2026-12-13 · superseded by I-2"
        self.assertEqual(codes(make_idea(I=[aside], history=[("I-2", "-", "withdrawn", WROW)])), [])
        self.assertEqual(codes(make_idea(I=[aside, "I-2 — j"])), ["set-aside"])

    def test_14_fix_of_a_withdrawn_target_stands(self):
        fixed = flawed(
            i=["I-1 — a"],
            fixed=[f"FL-1 — error: b is wrong\n{FLP}\n*targets:* I-2\n*fixed by:* 2026-12-16 · I-2 · Priya · x"],
            history=[("I-2", "-", "withdrawn", WROW)],
        )
        self.assertEqual(codes(fixed), [])
        # Withdrawn but not a target: the fix does not stand.
        other = flawed(
            i=["I-1 — a"],
            fixed=[f"FL-1 — error: a is wrong\n{FLP}\n*targets:* I-1\n*fixed by:* 2026-12-16 · I-2 · Priya · x"],
            history=[("I-2", "-", "withdrawn", WROW)],
        )
        self.assertEqual(codes(other), ["flaw-state"])

    def test_risk_whose_targets_are_withdrawn_is_gone(self):
        text = make_idea(RK=["RK-1 — r\n*threatens:* O-1"], history=[("O-1", "-", "withdrawn", WROW)])
        self.assertEqual(codes(text), [])
        self.assertIn("risk-targets-gone", codes(text, severity="info"))

    def test_conclusion_resting_on_a_withdrawn_entry(self):
        """The warning reaches through a chain (CN-1 rests on I-2, derived from I-1, withdrawn);
        the information covers any other standing entry that cites it."""
        text = make_idea(
            I=["I-2 — j\n`derived` · from I-1 · 2026-12-13", "I-3 — k\n*supports:* I-1"],
            CN=["CN-1 — c\n*rests on:* I-2\n*confirmed by:* Devon · 2026-12-13"],
            history=[("I-1", "-", "withdrawn", WROW)],
        )
        found = [(p.severity, p.code, p.entry, p.message) for p in problems(text) if "withdrawn" in p.code]
        self.assertEqual(
            found,
            [
                (
                    "warning",
                    "rests-on-withdrawn",
                    "CN-1",
                    "CN-1 rests on I-1, which was withdrawn; correct or demote CN-1",
                ),
                ("info", "cites-withdrawn", "I-2", "I-2 cites I-1, which was withdrawn"),
                ("info", "cites-withdrawn", "I-3", "I-3 cites I-1, which was withdrawn"),
            ],
        )
        self.assertEqual(codes(text), [])

    def test_conclusion_resting_on_an_entry_withdrawn_in_another_idea(self):
        other = make_idea(id="IDEA-002", I=["I-1 — i"], history=[("I-2", "-", "withdrawn", WROW)])
        text = make_idea(CN=["CN-1 — c\n*rests on:* I-2 in IDEA-002\n*confirmed by:* Devon · 2026-12-13"])
        warned = [p.message for p in problems(text, {"IDEA-002": other}) if p.code == "rests-on-withdrawn"]
        self.assertEqual(warned, ["CN-1 rests on I-2 in IDEA-002, which was withdrawn; correct or demote CN-1"])


if __name__ == "__main__":
    unittest.main()
