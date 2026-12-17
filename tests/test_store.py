from __future__ import annotations

import json
import unittest

from tests.helpers import Repo, make_idea, temp_repo

A = "`assumed` · - · 2026-12-15"


def opened(repo: Repo, title: str = "T", problem: str = "P?") -> str:
    code, out, err = repo.run("open", "--title", title, "--problem", problem)
    assert code == 0, (out, err)
    return out["id"]


class OutsideChangeTest(unittest.TestCase):
    def test_refused_then_adopted_then_accepted(self):
        with temp_repo() as r:
            opened(r)
            text = (
                r.read("IDEA-001")
                .replace('title: "T"', 'title: "Renamed"')
                .replace("# IDEA-001 — T", "# IDEA-001 — Renamed")
            )
            r.write_raw("IDEA-001", text)
            code, out, _ = r.run("record", "IDEA-001", stdin=f"**I-new1 — i**\n{A}")
            self.assertEqual(code, 1)
            self.assertIn("changed outside the writer", out["error"])
            self.assertIn("idea adopt IDEA-001", out["hint"])
            code, out, _ = r.run("adopt", "IDEA-001")
            self.assertEqual((code, out["ok"]), (0, True))
            self.assertIn('"title": "Renamed"', (r.ideas / "index.yml").read_text())
            code, out, _ = r.run("record", "IDEA-001", stdin=f"**I-new1 — i**\n{A}")
            self.assertEqual(code, 0)

    def test_adopt_refused_when_invariant_broken(self):
        with temp_repo() as r:
            opened(r)
            r.write_raw("IDEA-001", r.read("IDEA-001").replace("movements: 0", "movements: 3"))
            code, out, _ = r.run("adopt", "IDEA-001")
            self.assertEqual(code, 1)
            self.assertIn("invariant 6", out["error"])
            r.write_raw("IDEA-001", r.read("IDEA-001").replace("## Insights", "## Thoughts"))
            code, out, _ = r.run("adopt", "IDEA-001")
            self.assertIn("invariant 1", out["error"])

    def test_committed_change_is_not_outside(self):
        with temp_repo() as r:
            opened(r)
            r.write_raw("IDEA-001", r.read("IDEA-001").replace("P?", "Changed problem?"))
            r.commit()
            code, out, _ = r.run("record", "IDEA-001", stdin=f"**I-new1 — i**\n{A}")
            self.assertEqual(code, 0, out)


class ForkTest(unittest.TestCase):
    def setUp(self):
        self.cm = temp_repo()
        self.r = self.cm.__enter__()
        opened(self.r)
        _code, _out, _ = self.r.run(
            "record",
            "IDEA-001",
            stdin=f"**Q-new1 — Separate problem?**\n{A}\n**Q-new2 — Answered?**\n{A}\n**I-new1 — i**\n{A}",
        )
        self.r.run("record", "IDEA-001", "--reconcile", stdin="**answer Q-2 by I-1**")

    def tearDown(self):
        self.cm.__exit__(None, None, None)

    def test_fork(self):
        r = self.r
        r.read("IDEA-001")
        code, out, _ = r.run("fork", "IDEA-001", "--from", "Q-1", "--title", "Separate")
        self.assertEqual(out, {"ok": True, "id": "IDEA-002", "selected": True})
        new = r.read("IDEA-002")
        self.assertIn("*forked from:* Q-1 in IDEA-001\n", new)
        self.assertIn("## Problem\n\nSeparate problem?\n", new)
        self.assertIn("update_count: 0", new)
        src = r.read("IDEA-001")
        self.assertIn("*forked to:* IDEA-002", src)
        self.assertIn("update_count: 2", src)  # fork leaves update_count unchanged
        code, out, _ = r.run("check")
        self.assertEqual(code, 0, out)
        code, out, _ = r.run("fork", "IDEA-001", "--from", "Q-1", "--title", "Again")
        self.assertIn("already been forked", out["error"])
        code, out, _ = r.run("fork", "IDEA-001", "--from", "Q-2", "--title", "Resolved")
        self.assertIn("only an open question", out["error"])

    def test_fork_with_problem_and_budget(self):
        _code, _out, _ = self.r.run(
            "fork", "IDEA-001", "--from", "Q-1", "--title", "S", "--problem", "Worded differently.", "--budget", "300"
        )
        new = self.r.read("IDEA-002")
        self.assertIn("Worded differently.", new)
        self.assertIn("budget_lines: 300", new)

    def test_fork_repair(self):
        r = self.r
        r.run("fork", "IDEA-001", "--from", "Q-1", "--title", "S")
        r.write_raw("IDEA-001", r.read("IDEA-001").replace("*forked to:* IDEA-002\n", ""))
        code, out, _ = r.run("fork", "--repair", "IDEA-002")
        self.assertIn("changed outside", out["error"])
        # On its own the source breaks no invariant, so it can be adopted; IDEA-002 then fails invariant 9.
        self.assertEqual(r.run("adopt", "IDEA-001")[0], 0)
        code, out, _ = r.run("check")
        self.assertEqual(code, 1)
        self.assertEqual(
            [(p["idea"], p["code"]) for p in out["problems"] if p["severity"] == "failure"], [("IDEA-002", "fork-link")]
        )
        code, out, _ = r.run("fork", "--repair", "IDEA-002")
        self.assertEqual(code, 0, out)
        self.assertEqual(r.run("check")[0], 0)


class CrashRepairTest(unittest.TestCase):
    def test_repair_after_crash_between_writes(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", make_idea(Q=["Q-1 — q?"]))
            r.write_raw("IDEA-002", make_idea(id="IDEA-002", forked_from="Q-1 in IDEA-001", update_count=0))
            # adopt is refused while the back link is missing, so record digests the way the writer would.
            from idea import digests

            digests.record(str(r.state), [r.path("IDEA-001"), r.path("IDEA-002")])
            code, out, _ = r.run("fork", "--repair", "IDEA-002")
            self.assertEqual(code, 0, out)
            self.assertIn("*forked to:* IDEA-002", r.read("IDEA-001"))
            code, out, _ = r.run("fork", "--repair", "IDEA-002")
            self.assertIn("nothing to repair", out["error"])


class SmallCommandsTest(unittest.TestCase):
    def test_open_and_select(self):
        with temp_repo() as r:
            _code, out, _ = r.run(
                "open", "--title", "Retry", "--problem", "Line one.\n# heading-like", "--resolves-into", "SPEC-1"
            )
            self.assertEqual(out, {"ok": True, "id": "IDEA-001", "selected": True})
            text = r.read("IDEA-001")
            self.assertIn("## Problem\n\nLine one.\n\\# heading-like\n", text)
            self.assertIn('resolves_into: ["SPEC-1"]', text)
            self.assertIn("budget_lines: 1000", text)
            active = json.loads((r.state / "active.json").read_text())
            self.assertEqual(list(active.values()), ["IDEA-001"])
            self.assertEqual((r.ideas / ".gitignore").read_text(), ".lock\n")

    def test_resolves_into(self):
        with temp_repo() as r:
            opened(r)
            self.assertEqual(r.run("resolves-into", "IDEA-001", "--add", "docs/x.md")[0], 0)
            self.assertIn('["docs/x.md"]', r.read("IDEA-001"))
            self.assertEqual(r.run("resolves-into", "IDEA-001", "--drop", "docs/x.md")[0], 0)
            _code, out, _ = r.run("resolves-into", "IDEA-001", "--drop", "docs/x.md")
            self.assertIn("does not resolve into", out["error"])

    def test_retitle(self):
        with temp_repo() as r:
            opened(r)
            r.run("retitle", "IDEA-001", "--title", "New title", "--problem", "New problem.")
            text = r.read("IDEA-001")
            self.assertIn("# IDEA-001 — New title", text)
            self.assertIn('title: "New title"', text)
            self.assertIn("## Problem\n\nNew problem.\n", text)
            self.assertIn("update_count: 0", text)
            _code, out, _ = r.run("retitle", "IDEA-001", "--title", "a · b")
            self.assertIn("' · '", out["error"])

    def test_budget(self):
        with temp_repo() as r:
            opened(r)
            self.assertEqual(r.run("budget", "IDEA-001", "--lines", "200")[0], 0)
            self.assertIn("budget_lines: 200", r.read("IDEA-001"))
            _code, out, _ = r.run("budget", "IDEA-001", "--lines", "99")
            self.assertIn("at least 100", out["error"])

    def test_default_budget_and_budget_flag(self):
        with temp_repo() as r:
            _code, _out, _err = r.run("open", "--title", "t", "--problem", "p", "--budget", "150")
            self.assertIn("budget_lines: 150", r.read("IDEA-001"))

    def test_budget_warning(self):
        with temp_repo() as r:
            opened(r)
            r.run("budget", "IDEA-001", "--lines", "100")
            body = "\n".join(f"line {i}" for i in range(80))
            r.run("record", "IDEA-001", stdin=f"**Q-new1 — q?**\n{A}\n**I-new1 — i**\n{A}\n{body}")
            _code, out, _ = r.run("record", "IDEA-001", "--reconcile", stdin="**answer Q-1 by I-1**")
            self.assertEqual(out["budget"]["prunable"], ["Q-1"])
            self.assertGreater(out["budget"]["lines"], 100)
            r.run("prune", "IDEA-001", "--entries", "Q-1")
            _code, out, _ = r.run("record", "IDEA-001", stdin=f"**A-new1 — a**\n{A}")
            self.assertEqual(out["budget"]["prunable"], [])


if __name__ == "__main__":
    unittest.main()
