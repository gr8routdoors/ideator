import unittest

from tests.helpers import make_idea, temp_repo

A = "`assumed` · - · 2026-12-15"


def setup_answered(r):
    r.run("open", "--title", "T", "--problem", "P")
    r.run("record", "IDEA-001", stdin=f"**Q-new1 — a?**\n{A}\n**Q-new2 — b?**\n{A}\n**I-new1 — i**\n{A}\n**CN-new1 — c**\n{A}")
    r.run("record", "IDEA-001", "--reconcile", stdin="**answer Q-1 by I-1**")


class PruneTest(unittest.TestCase):
    def test_prune_refusals_and_success(self):
        with temp_repo() as r:
            setup_answered(r)
            self.assertIn("not answered", r.run("prune", "IDEA-001", "--entries", "Q-2")[1]["error"])
            self.assertIn("not a question", r.run("prune", "IDEA-001", "--entries", "I-1")[1]["error"])
            code, out, _ = r.run("prune", "IDEA-001", "--entries", "Q-1")
            self.assertEqual(out["pruned"], ["Q-1"])
            self.assertIn("| Q-1 | I-1 | pruned | 2026-12-15 | a? |", r.read("IDEA-001"))
            self.assertIn("update_count: 2", r.read("IDEA-001"))

    def test_prune_after_answer_promoted_and_refused_when_gone(self):
        with temp_repo() as r:
            setup_answered(r)
            r.run("record", "IDEA-001", "--reconcile", stdin="**move I-1 → CN** · promoted · sure")
            code, out, _ = r.run("prune", "IDEA-001", "--entries", "Q-1")
            self.assertEqual(code, 0, out)
            self.assertIn("| Q-1 | CN-2 | pruned |", r.read("IDEA-001"))
        with temp_repo() as r:
            r.write_raw("IDEA-001", make_idea(Qr=["Q-1 — q?\n*answered by:* CN-2 in IDEA-002"]))
            r.write_raw("IDEA-002", make_idea(id="IDEA-002", CN=["CN-2 — c"]))
            r.adopt_all()
            self.assertIn("from another idea", r.run("prune", "IDEA-001", "--entries", "Q-1")[1]["error"])


class ResolveTest(unittest.TestCase):
    def test_resolve_lists_and_closes(self):
        with temp_repo() as r:
            r.run("open", "--title", "T", "--problem", "P")
            r.run("record", "IDEA-001", stdin=f"**R-new1 — r**\n{A}\n**Q-new1 — open?**\n{A}\n**Q-new2 — forked?**\n{A}\n"
                                              f"**CN-new1 — c**\n{A}\n*fails:* R-new1\n**RK-new1 — risk**\n{A}\n*threatens:* CN-new1\n"
                                              f"**Q-new3 — killed?**\n{A}\n**I-new1 — k**\n{A}")
            r.run("record", "IDEA-001", "--reconcile", stdin="**link I-1** · kills · Q-3")
            r.run("fork", "IDEA-001", "--from", "Q-2", "--title", "Fork")
            code, out, _ = r.run("resolve", "IDEA-001", "--summary", "Good enough")
            self.assertEqual(code, 0)
            self.assertEqual(out["left_open"], ["Q-1", "Q-2"])
            self.assertEqual(out["risks_not_closed"], [{"id": "RK-1", "state": "open"}])
            self.assertEqual(out["fails_must"], [{"entry": "CN-1", "requirement": "R-1"}])
            text = r.read("IDEA-001")
            self.assertIn("## Resolution\n\n"
                          "- 2026-12-15 · resolved · Good enough\n"
                          "- 2026-12-15 · left open · Q-1, Q-2 (forked to IDEA-002)\n"
                          "- 2026-12-15 · risks not closed · RK-1 (open)\n"
                          "- 2026-12-15 · fails a must · CN-1 fails R-1\n", text)
            self.assertTrue((r.ideas / "IDEA-001.md").exists())
            self.assertIn('status: "resolved"', text)
            self.assertEqual(r.run("check")[0], 0)


class ArchiveRestoreTest(unittest.TestCase):
    def test_archive_both_statuses_and_restore(self):
        with temp_repo() as r:
            for t in ("One", "Two", "Three"):
                r.run("open", "--title", t, "--problem", "P")
            code, out, _ = r.run("archive", "IDEA-001", "--status", "abandoned", "--reason", "Lost interest")
            self.assertEqual(out["path"], ".ideas/.archive/IDEA-001.md")
            self.assertFalse((r.ideas / "IDEA-001.md").exists())
            self.assertIn("- 2026-12-15 · abandoned · Lost interest", r.read("IDEA-001"))
            code, out, _ = r.run("archive", "IDEA-002", "--status", "superseded", "--by", "IDEA-001", "--reason", "Merged")
            self.assertEqual(code, 0, out)  # --by may name an idea in any status
            self.assertIn("- 2026-12-15 · superseded by IDEA-001 · Merged", r.read("IDEA-002"))
            self.assertIn("does not exist", r.run("archive", "IDEA-003", "--status", "superseded", "--by", "IDEA-009", "--reason", "x")[1]["error"])
            for i in ("IDEA-001", "IDEA-002"):
                code, out, _ = r.run("restore", i)
                self.assertEqual((out["status"], out["path"]), ("active", f".ideas/{i}.md"))
                self.assertTrue(r.read(i).rstrip().split("## History")[0].rstrip().endswith("· restored"))
            self.assertEqual(r.run("check")[0], 0)

    def test_resolved_can_be_superseded_not_abandoned(self):
        with temp_repo() as r:
            r.run("open", "--title", "One", "--problem", "P")
            r.run("open", "--title", "Two", "--problem", "P")
            r.run("resolve", "IDEA-001", "--summary", "done")
            self.assertIn("needs an active idea", r.run("archive", "IDEA-001", "--status", "abandoned", "--reason", "x")[1]["error"])
            code, out, _ = r.run("archive", "IDEA-001", "--status", "superseded", "--by", "IDEA-002", "--reason", "newer")
            self.assertEqual(code, 0)
            code, out, _ = r.run("restore", "IDEA-001")
            self.assertEqual(code, 0)
            self.assertIn("already active", r.run("restore", "IDEA-001")[1]["error"])

    def test_closed_idea_refuses_writes(self):
        with temp_repo() as r:
            r.run("open", "--title", "One", "--problem", "P")
            r.run("record", "IDEA-001", stdin=f"**Q-new1 — q?**\n{A}")
            r.run("resolve", "IDEA-001", "--summary", "done")
            cmds = [("record", "IDEA-001"), ("fork", "IDEA-001", "--from", "Q-1", "--title", "x"),
                    ("resolves-into", "IDEA-001", "--add", "x"), ("retitle", "IDEA-001", "--title", "x"),
                    ("budget", "IDEA-001", "--lines", "200"), ("prune", "IDEA-001", "--entries", "Q-1"),
                    ("resolve", "IDEA-001", "--summary", "x"),
                    ("archive", "IDEA-001", "--status", "abandoned", "--reason", "x")]
            for c in cmds:
                code, out, _ = r.run(*c, stdin=f"**I-new1 — i**\n{A}")
                self.assertEqual(code, 1, c)
                self.assertIn("resolved", out["error"], c)


if __name__ == "__main__":
    unittest.main()
