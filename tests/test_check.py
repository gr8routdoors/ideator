import unittest

from idea.check import check_idea
from idea.document import parse
from tests.helpers import make_idea, temp_repo


def problems(text, others=None):
    ideas = {k: parse(v) for k, v in (others or {}).items()}
    return check_idea(parse(text), ideas.get)


def codes(text, others=None, severity="failure"):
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
        self.assertEqual(codes(make_idea(history=[("Q-1", "I-9", "pruned", "q?")])), ["citation", "history"])  # New is also a citation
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
        gone = make_idea(Qr=["Q-1 — q?\n*answered by:* CN-1"], Q=["Q-2 — c?"], history=[("CN-1", "Q-2", "demoted", "x")])
        self.assertEqual(codes(gone), ["resolved-state"])

    def test_9_fork_links(self):
        self.assertEqual(codes(make_idea(Q=["Q-1 — q?\n*forked to:* IDEA-009"])), ["fork-link"])
        src = make_idea(Q=["Q-1 — q?"])
        child = make_idea(id="IDEA-002", forked_from="Q-1 in IDEA-001")
        self.assertEqual(codes(child, {"IDEA-001": src}), ["fork-link"])

    def test_10_imported_conclusion(self):
        self.assertEqual(codes(make_idea(CN=["CN-1 — c\n`imported` · a.md, p1 · 2026-12-13"])), ["imported-unconfirmed"])

    def test_11_set_aside(self):
        self.assertEqual(codes(make_idea(I=["I-1 — i\n*set aside:* 2026-12-13 · killed by I-2", "I-2 — j"])), ["set-aside"])


class G4ItemsTest(unittest.TestCase):
    def test_warnings_and_information(self):
        text = make_idea(
            R=["R-1 — r"], CN=["CN-1 — c\n*fails:* R-1\n*contradicts:* I-1"],
            I=["I-1 — i\n*rests on:* A-1", "I-2 — j\n*set aside:* 2026-12-13 · killed by D-2"],
            D=["D-1 — a", "D-2 — k\n*kills:* I-2"],
            RK=["RK-1 — r\n*threatens:* D-1", "RK-2 — s\n*threatens:* Q-4"],
            history=[("A-1", "D-1", "invalidated", "x"), ("I-3", "D-2", "killed", "x"), ("Q-4", "CN-1", "pruned", "q?")])
        ps = problems(text)
        self.assertEqual([p.code for p in ps if p.severity == "failure"], [])
        self.assertEqual([p.code for p in ps if p.severity == "warning"], ["fails-must"])
        info = sorted((p.code, p.entry) for p in ps if p.severity == "info")
        self.assertEqual(info, [("contradiction", "CN-1"), ("rests-on-discarded", "I-1"),
                                ("risk-targets-gone", "RK-1"), ("risk-targets-gone", "RK-2"),
                                ("set-aside-by-gone", "I-2")])

    def test_cross_idea_answer_gone_is_warning(self):
        here = make_idea(Qr=["Q-1 — q?\n*answered by:* CN-2 in IDEA-002"])
        other = make_idea(id="IDEA-002", Q=["Q-1 — x?"], history=[("CN-2", "Q-1", "demoted", "x")])
        ps = problems(here, {"IDEA-002": other})
        self.assertEqual([(p.severity, p.code) for p in ps], [("warning", "answer-gone")])


class FolderCheckTest(unittest.TestCase):
    def test_location(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", make_idea(), archived=True)
            r.adopt_all() if False else None
            code, out, _ = r.run("check")
            self.assertIn("location", [p["code"] for p in out["problems"]])

    def test_merged_branch_duplicates(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", make_idea(Q=["Q-1 — mine?", "Q-1 — theirs?"]))
            r.write_raw("IDEA-002", make_idea(id="IDEA-002"))
            r.write_raw("IDEA-002", make_idea(id="IDEA-002", status="abandoned", resolution=["2026-12-13 · abandoned · x"]), archived=True)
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
            code, out, _ = r.run("check")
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
            self.assertEqual([(p["severity"], p["code"], p["entry"]) for p in out["problems"]],
                             [("info", "risk-elsewhere", "CN-1")])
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


if __name__ == "__main__":
    unittest.main()
