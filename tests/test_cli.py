import unittest

from tests.helpers import run_cli, temp_repo

A = "`assumed` · - · 2026-12-15"


class CliTest(unittest.TestCase):
    def test_result_shapes(self):
        with temp_repo() as r:
            code, out, _ = r.run("open", "--title", "T", "--problem", "P")
            self.assertEqual((code, set(out)), (0, {"ok", "id", "selected"}))
            code, out, _ = r.run("record", "IDEA-001", stdin=f"**Q-new1 — q?**\n{A}\n**I-new1 — i**\n{A}")
            self.assertEqual(set(out), {"ok", "id", "assigned", "moved", "reopened", "readded", "progress",
                                        "warnings", "budget"})
            r.run("record", "IDEA-001", "--reconcile", stdin="**answer Q-1 by I-1**")
            code, out, _ = r.run("prune", "IDEA-001", "--entries", "Q-1")
            self.assertEqual(out, {"ok": True, "id": "IDEA-001", "pruned": ["Q-1"]})
            code, out, _ = r.run("status")
            self.assertEqual(set(out) >= {"ok", "ideas", "stalled", "outside"}, True)
            self.assertEqual(set(out["ideas"][0]) >= {"id", "title", "path", "last_progress", "open_questions",
                                                      "open_risks", "movements", "thrash"}, True)
            code, out, _ = r.run("check", "IDEA-001")
            self.assertEqual((code, out), (0, {"ok": True, "problems": []}))
            code, out, _ = r.run("resolve", "IDEA-001", "--summary", "Done")
            self.assertEqual(set(out), {"ok", "id", "status", "left_open", "risks_not_closed", "fails_must"})
            code, out, _ = r.run("archive", "IDEA-001", "--status", "superseded", "--by", "IDEA-001", "--reason", "x")
            self.assertEqual(code, 1)
            r.run("open", "--title", "T2", "--problem", "P")
            code, out, _ = r.run("archive", "IDEA-001", "--status", "superseded", "--by", "IDEA-002", "--reason", "newer")
            self.assertEqual(out, {"ok": True, "id": "IDEA-001", "status": "superseded", "path": ".ideas/.archive/IDEA-001.md"})

    def test_exit_codes(self):
        with temp_repo() as r:
            code, out, _ = r.run("record", "IDEA-009", stdin="x")
            self.assertEqual(code, 1)
            self.assertEqual(set(out), {"ok", "error", "hint"})
            code, out, err = r.run("frobnicate")
            self.assertEqual(code, 2)
            self.assertIn("invalid choice", err)
            code, out, err = r.run("open", "--title", "T")
            self.assertEqual(code, 2)

    def test_missing_or_relative_dir(self):
        code, out, err = run_cli(["status"])
        self.assertEqual(code, 2)
        self.assertIn("use the command prefix from the session-start context", err)
        code, out, err = run_cli(["--dir", ".ideas", "--state", "/tmp/x", "status"])
        self.assertEqual(code, 2)
        self.assertIn("absolute", err)
        with temp_repo() as r:
            code, out, err = run_cli(["--dir", str(r.ideas), "--state", str(r.state), "open", "--title", "t", "--problem", "p"])
            self.assertEqual(code, 2)
            self.assertIn("--default-budget", err)

    def test_select(self):
        with temp_repo() as r:
            r.run("open", "--title", "T", "--problem", "P")
            r.run("open", "--title", "T2", "--problem", "P")
            self.assertEqual(r.run("select", "IDEA-001")[1]["selected"], True)
            self.assertEqual(r.run("select", "--none")[1]["selected"], False)
            r.run("resolve", "IDEA-001", "--summary", "done")
            code, out, _ = r.run("select", "IDEA-001")
            self.assertIn("only an active idea", out["error"])
            self.assertEqual(r.run("select")[0], 2)


if __name__ == "__main__":
    unittest.main()
