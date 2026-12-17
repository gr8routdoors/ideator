from __future__ import annotations

import os
import unittest
from unittest import mock

from idea.index import PathLike

from tests.helpers import Repo, make_idea, temp_repo

A = "`assumed` · - · 2026-12-15"


def setup_answered(r: Repo) -> None:
    r.run("open", "--title", "T", "--problem", "P")
    r.run(
        "record",
        "IDEA-001",
        stdin=f"**Q-new1 — a?**\n{A}\n**Q-new2 — b?**\n{A}\n**I-new1 — i**\n{A}\n**CN-new1 — c**\n{A}",
    )
    r.run("record", "IDEA-001", "--reconcile", stdin="**answer Q-1 by I-1**")


class PruneTest(unittest.TestCase):
    def test_prune_refusals_and_success(self):
        with temp_repo() as r:
            setup_answered(r)
            self.assertIn("not answered", r.run("prune", "IDEA-001", "--entries", "Q-2")[1]["error"])
            self.assertIn("not a question", r.run("prune", "IDEA-001", "--entries", "I-1")[1]["error"])
            _code, out, _ = r.run("prune", "IDEA-001", "--entries", "Q-1")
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
            r.run(
                "record",
                "IDEA-001",
                stdin=f"**R-new1 — r**\n{A}\n**Q-new1 — open?**\n{A}\n**Q-new2 — forked?**\n{A}\n"
                f"**CN-new1 — c**\n{A}\n*fails:* R-new1\n**RK-new1 — risk**\n{A}\n*threatens:* CN-new1\n"
                f"**Q-new3 — killed?**\n{A}\n**I-new1 — k**\n{A}",
            )
            r.run("record", "IDEA-001", "--reconcile", stdin="**link I-1** · kills · Q-3")
            r.run("fork", "IDEA-001", "--from", "Q-2", "--title", "Fork")
            code, out, _ = r.run("resolve", "IDEA-001", "--summary", "Good enough")
            self.assertEqual(code, 0)
            self.assertEqual(out["left_open"], ["Q-1", "Q-2"])
            self.assertEqual(out["risks_not_closed"], [{"id": "RK-1", "state": "open"}])
            self.assertEqual(out["fails_must"], [{"entry": "CN-1", "requirement": "R-1"}])
            text = r.read("IDEA-001")
            self.assertIn(
                "## Resolution\n\n"
                "- 2026-12-15 · resolved · Good enough\n"
                "- 2026-12-15 · left open · Q-1, Q-2 (forked to IDEA-002)\n"
                "- 2026-12-15 · risks not closed · RK-1 (open)\n"
                "- 2026-12-15 · fails a must · CN-1 fails R-1\n",
                text,
            )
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
            code, out, _ = r.run(
                "archive", "IDEA-002", "--status", "superseded", "--by", "IDEA-001", "--reason", "Merged"
            )
            self.assertEqual(code, 0, out)  # --by may name an idea in any status
            self.assertIn("- 2026-12-15 · superseded by IDEA-001 · Merged", r.read("IDEA-002"))
            self.assertIn(
                "does not exist",
                r.run("archive", "IDEA-003", "--status", "superseded", "--by", "IDEA-009", "--reason", "x")[1]["error"],
            )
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
            self.assertIn(
                "needs an active idea",
                r.run("archive", "IDEA-001", "--status", "abandoned", "--reason", "x")[1]["error"],
            )
            code, _out, _ = r.run(
                "archive", "IDEA-001", "--status", "superseded", "--by", "IDEA-002", "--reason", "newer"
            )
            self.assertEqual(code, 0)
            code, _out, _ = r.run("restore", "IDEA-001")
            self.assertEqual(code, 0)
            self.assertIn("already active", r.run("restore", "IDEA-001")[1]["error"])

    def test_closed_idea_refuses_writes(self):
        with temp_repo() as r:
            r.run("open", "--title", "One", "--problem", "P")
            r.run("record", "IDEA-001", stdin=f"**Q-new1 — q?**\n{A}")
            r.run("resolve", "IDEA-001", "--summary", "done")
            cmds = [
                ("record", "IDEA-001"),
                ("fork", "IDEA-001", "--from", "Q-1", "--title", "x"),
                ("resolves-into", "IDEA-001", "--add", "x"),
                ("retitle", "IDEA-001", "--title", "x"),
                ("budget", "IDEA-001", "--lines", "200"),
                ("prune", "IDEA-001", "--entries", "Q-1"),
                ("resolve", "IDEA-001", "--summary", "x"),
                ("archive", "IDEA-001", "--status", "abandoned", "--reason", "x"),
            ]
            for c in cmds:
                code, out, _ = r.run(*c, stdin=f"**I-new1 — i**\n{A}")
                self.assertEqual(code, 1, c)
                self.assertIn("resolved", out["error"], c)


class OpenConflictLifecycleTest(unittest.TestCase):
    """Release 2 files with `contradicts` links, migrated by the first write into contradiction
    Flaws, which then gate as Flaws do (release 3, step 8)."""

    def test_resolve_refused_in_idea_and_archive_accepted(self):
        for link_on in ("I", "CN"):
            with self.subTest(link_on=link_on), temp_repo() as r:
                if link_on == "I":
                    text = make_idea(I=["I-1 — no\n*contradicts:* CN-1"], CN=["CN-1 — c"], migrated=False)
                else:
                    text = make_idea(I=["I-1 — no"], CN=["CN-1 — c\n*contradicts:* I-1"], migrated=False)
                r.write_raw("IDEA-001", text)
                r.adopt_all()
                code, out, _ = r.run("resolve", "IDEA-001", "--summary", "done")
                self.assertEqual(code, 1)
                self.assertEqual(
                    out["error"], "IDEA-001 has an open Flaw: FL-1 (contradiction); fix or reject it first"
                )
                code, out, _ = r.run("archive", "IDEA-001", "--status", "abandoned", "--reason", "x")
                self.assertEqual(code, 0, out)

    def test_cross_idea_conflict_both_directions(self):
        for direction in ("incoming", "outgoing"):
            with self.subTest(direction=direction), temp_repo() as r:
                if direction == "incoming":
                    one = make_idea(CN=["CN-1 — c", "CN-2 — d"], migrated=False)
                    two = make_idea(id="IDEA-002", I=["I-2 — no\n*contradicts:* CN-1 in IDEA-001"], migrated=False)
                    pair = (
                        "info",
                        "flaw-elsewhere",
                        "FL-1 in IDEA-002 (contradiction) targets CN-1: I-2 and CN-1 in IDEA-001 cannot both hold",
                    )
                    flaw = "FL-1 in IDEA-002 (contradiction); settle it there"
                    resolving = f"IDEA-001 is targeted by an open Flaw: {flaw}"
                else:
                    one = make_idea(CN=["CN-1 — c\n*contradicts:* I-2 in IDEA-002", "CN-2 — d"], migrated=False)
                    two = make_idea(id="IDEA-002", I=["I-2 — no"], migrated=False)
                    pair = ("info", "flaw", "FL-1 (contradiction) is open")
                    flaw = "FL-1 (contradiction); fix or reject it first"
                    resolving = f"IDEA-001 has an open Flaw: {flaw}"
                r.write_raw("IDEA-001", one)
                r.write_raw("IDEA-002", two)
                r.adopt_all()
                code, out, _ = r.run("resolve", "IDEA-001", "--summary", "done")
                self.assertEqual(out["error"], resolving)
                code, out, _ = r.run("record", "IDEA-001", "--reconcile", stdin="**confirm CN-1** · Devon")
                self.assertEqual(
                    out["error"],
                    f"IDEA-001 cannot confirm CN-1 as a conclusion: it is targeted by an open Flaw: {flaw}",
                )
                code, out, _ = r.run("check", "IDEA-001")
                self.assertIn(pair, [(p["severity"], p["code"], p["message"]) for p in out["problems"]])
                r.run("archive", "IDEA-002", "--status", "abandoned", "--reason", "x")
                code, out, _ = r.run("record", "IDEA-001", "--reconcile", stdin="**confirm CN-1** · Devon")
                self.assertEqual(code, 0, out)
                code, out, _ = r.run("resolve", "IDEA-001", "--summary", "done")
                self.assertEqual(code, 0, out)

    def test_cross_idea_conflict_settled_by_invalidating(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", make_idea(CN=["CN-1 — c", "CN-2 — d"], migrated=False))
            r.write_raw(
                "IDEA-002", make_idea(id="IDEA-002", I=["I-2 — no\n*contradicts:* CN-1 in IDEA-001"], migrated=False)
            )
            r.adopt_all()
            settle = "**move I-2 → D** · invalidated · wrong\n**flaw FL-1 → fixed by I-2** · Devon · I-2 was wrong"
            code, out, _ = r.run("record", "IDEA-002", "--reconcile", stdin=settle)
            self.assertEqual(code, 0, out)
            self.assertEqual(r.run("record", "IDEA-001", "--reconcile", stdin="**confirm CN-1** · Devon")[0], 0)
            self.assertEqual(r.run("resolve", "IDEA-001", "--summary", "done")[0], 0)


def cuj12(r: Repo) -> None:
    r.write_raw(
        "IDEA-003",
        make_idea(
            id="IDEA-003",
            status="resolved",
            resolution=["2026-11-20 · resolved · done"],
            A=["A-2 — The vendor sends each callback at most once."],
            Qr=["Q-1 — How are callbacks processed?\n*answered by:* CN-1"],
            CN=["CN-1 — Process callbacks without deduplication.\n*rests on:* A-2"],
        ),
    )
    r.write_raw("IDEA-007", make_idea(id="IDEA-007", CN=["CN-2 — Skip dedup here too.\n*rests on:* A-2 in IDEA-003"]))
    r.write_raw("IDEA-012", make_idea(id="IDEA-012", CN=["CN-3 — Retry with backoff."]))
    r.adopt_all()
    code, out, _ = r.run(
        "record",
        "IDEA-012",
        stdin="**I-new1 — The vendor resends unacknowledged callbacks.**\n"
        "`stated` · Devon · 2026-12-20\n"
        "**FL-new1 — contradiction: I-new1 and A-2 in IDEA-003 cannot both hold**\n"
        "`reviewed` · Devon · 2026-12-20\n*targets:* I-new1, A-2 in IDEA-003",
    )
    assert code == 0, out


TAKE_DOWN = "**invalidate A-2 in IDEA-003 by I-1** · the vendor resends unacknowledged callbacks"


class TakeDownLifecycleTest(unittest.TestCase):
    def test_cuj12(self):
        with temp_repo("2026-12-20") as r:
            cuj12(r)
            self.assertEqual(
                r.run("resolve", "IDEA-012", "--summary", "x")[1]["error"],
                "IDEA-012 has an open Flaw: FL-1 (contradiction); fix or reject it first",
            )
            three = r.read("IDEA-003")
            code, out, _ = r.run("record", "IDEA-012", stdin=TAKE_DOWN)
            self.assertIn("reconciling report", out["error"])
            self.assertEqual(r.read("IDEA-003"), three)
            fix = "\n**flaw FL-1 → fixed by A-2 in IDEA-003** · Devon · taken down"
            code, out, _ = r.run(
                "record", "IDEA-012", "--reconcile", stdin=TAKE_DOWN + fix + "\n**confirm CN-3** · Devon"
            )
            self.assertEqual(code, 0, out)
            self.assertIn("*fixed by:* 2026-12-20 · A-2 in IDEA-003 · Devon · taken down", r.read("IDEA-012"))
            self.assertEqual(
                out["taken_down"],
                [
                    {
                        "entry": "A-2 in IDEA-003",
                        "how": "invalidated",
                        "rested_on_by": ["CN-1"],
                        "answers": [],
                        "elsewhere": ["CN-2 in IDEA-007"],
                    }
                ],
            )
            text = r.read("IDEA-003")
            self.assertIn("*invalidated by:* 2026-12-20 · I-1 in IDEA-012", text)
            self.assertIn(
                "- 2026-12-20 · invalidated · A-2 by I-1 in IDEA-012 · the vendor resends unacknowledged callbacks",
                text,
            )
            self.assertIn('updated: "2026-12-20"', text)
            self.assertIn('status: "resolved"', text)
            self.assertIn("*invalidates:* A-2 in IDEA-003", r.read("IDEA-012"))
            code, out, _ = r.run("check")
            self.assertEqual(code, 0, out)
            found = {(p["idea"], p["code"], p["entry"]) for p in out["problems"]}
            self.assertIn(("IDEA-003", "rests-on-taken-down", "CN-1"), found)
            self.assertIn(("IDEA-007", "rests-on-taken-down", "CN-2"), found)

    def test_refused_when_resolved_idea_changed_outside(self):
        with temp_repo("2026-12-20") as r:
            cuj12(r)
            r.write_raw("IDEA-003", r.read("IDEA-003").replace("at most once", "once at most"))
            twelve = r.read("IDEA-012")
            code, out, _ = r.run("record", "IDEA-012", "--reconcile", stdin=TAKE_DOWN)
            self.assertEqual(code, 1)
            self.assertIn("IDEA-003 was changed outside the writer", out["error"])
            self.assertEqual(r.read("IDEA-012"), twelve)

    def test_write_cut_short_and_repair(self):
        from idea import index, store

        with temp_repo("2026-12-20") as r:
            cuj12(r)
            st = store.Store(r.ideas, r.state)
            twelve = r.read("IDEA-012")
            real = index.atomic_write

            def failing(path: PathLike, text: str) -> None:
                if os.path.basename(str(path)) == "IDEA-012.md":
                    raise OSError("disk full")
                return real(path, text)

            with mock.patch.object(index, "atomic_write", failing), self.assertRaises(store.Refused) as cm:
                store.record(st, "IDEA-012", TAKE_DOWN, reconcile=True)
            assert cm.exception.hint is not None
            self.assertIn("run `idea record --repair IDEA-003`", cm.exception.hint)
            self.assertEqual(r.read("IDEA-012"), twelve)
            self.assertIn("*invalidated by:* 2026-12-20 · I-1 in IDEA-012", r.read("IDEA-003"))
            code, out, _ = r.run("check", "IDEA-003")
            self.assertEqual(code, 1)
            self.assertEqual([p["code"] for p in out["problems"] if p["severity"] == "failure"], ["take-down-link"])
            self.assertIn("run `idea record --repair IDEA-003`", out["problems"][0]["message"])
            r.run("archive", "IDEA-012", "--status", "abandoned", "--reason", "x")
            code, out, _ = r.run("record", "--repair", "IDEA-003")
            self.assertEqual(code, 1)
            self.assertIn("needs an active idea", out["error"])
            r.run("restore", "IDEA-012")
            code, out, _ = r.run("record", "--repair", "IDEA-003")
            self.assertEqual(code, 0, out)
            self.assertEqual(out, {"ok": True, "id": "IDEA-012", "repaired": ["I-1 invalidates A-2 in IDEA-003"]})
            self.assertEqual(r.run("check")[0], 0)
            code, out, _ = r.run("record", "--repair", "IDEA-003")
            self.assertIn("nothing to repair", out["error"])

    def test_repair_usage(self):
        with temp_repo() as r:
            r.run("open", "--title", "T", "--problem", "P")
            self.assertEqual(r.run("record", "--repair", "IDEA-001", "--reconcile")[0], 2)
            self.assertEqual(r.run("record", "IDEA-001", "--repair", "IDEA-001")[0], 2)


if __name__ == "__main__":
    unittest.main()
