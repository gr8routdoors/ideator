"""CUJs 1, 3, 4 and 5 of idea-plugin.md, end to end through bin/idea."""

from __future__ import annotations

import unittest

from tests.helpers import make_idea, temp_repo

S = "`stated` · Devon · 2026-12-15"


class Cuj1CaptureTest(unittest.TestCase):
    def test_capture(self):
        with temp_repo() as r:
            code, out, _ = r.run(
                "open",
                "--title",
                "Retry policy for batch jobs",
                "--problem",
                "Batch jobs fail on transient vendor errors.",
            )
            self.assertEqual(out, {"ok": True, "id": "IDEA-001", "selected": True})
            report = (
                f"**R-new1 — A batch run must finish within 30 minutes.**\n{S}\n\n"
                f"**Q-new1 — Which layer should retry?**\n{S}\n\n"
                f"**O-new1 — Retry in the job.**\n`derived` · from Q-new1 · 2026-12-15\n*addresses:* Q-new1\n\n"
                f"**O-new2 — Retry in the client.**\n`derived` · from Q-new1 · 2026-12-15\n*addresses:* Q-new1\n"
            )
            code, out, _ = r.run("record", "IDEA-001", stdin=report)
            self.assertEqual(code, 0, out)
            text = r.read("IDEA-001")
            self.assertIn("update_count: 1", text)
            for line in (
                "**R-1 — A batch run must finish within 30 minutes.**",
                "**Q-1 — Which layer should retry?**",
                "**O-1 — Retry in the job.**",
                "**O-2 — Retry in the client.**",
                "*addresses:* Q-1",
            ):
                self.assertIn(line, text)
            self.assertIn(
                'IDEA-001: {"title": "Retry policy for batch jobs", "status": "active"',
                (r.ideas / "index.yml").read_text(),
            )
            self.assertEqual(r.run("status")[1]["selected"], "IDEA-001")
            self.assertEqual(r.run("check")[0], 0)


class Cuj3ChangeMindTest(unittest.TestCase):
    def test_change_mind(self):
        with temp_repo() as r:
            r.write_raw(
                "IDEA-001",
                make_idea(
                    A=["A-2 — The vendor client does not retry."],
                    Q=["Q-8 — Something else?"],
                    Qr=["Q-3 — Which layer retries?\n*answered by:* CN-4"],
                    CN=["CN-4 — The job retries.\n*rests on:* A-2"],
                    D=["D-1 — old", "D-2 — older"],
                ),
            )
            r.adopt_all()
            report = (
                "**move A-2 → D** · invalidated · The client retries already.\n"
                '**move CN-4 → Q as "Should the job retry?"** · demoted · It rested on A-2.\n'
            )
            code, out, _ = r.run("record", "IDEA-001", "--reconcile", stdin=report)
            self.assertEqual(code, 0, out)
            self.assertEqual(out["moved"], {"A-2": "D-3", "CN-4": "Q-9"})
            self.assertEqual(out["reopened"], ["Q-3"])
            text = r.read("IDEA-001")
            self.assertIn(
                "**D-3 — The vendor client does not retry.**\n`stated` · Devon · 2026-12-13\n"
                "Invalidated: The client retries already.",
                text,
            )
            self.assertIn("**Q-9 — Should the job retry?**\n`stated` · Devon · 2026-12-13\n*rests on:* A-2", text)
            self.assertIn("| A-2 | D-3 | invalidated |", text)
            self.assertIn("| CN-4 | Q-9 | demoted |", text)
            self.assertIn("movements: 2", text)
            self.assertIn("*reopened:* 2026-12-15 · answer now Q-9", text)
            open_part = text.split("## Open questions")[1].split("### Resolved")[0]
            self.assertIn("**Q-3 —", open_part)
            code, out, _ = r.run("check", "IDEA-001")
            self.assertEqual(code, 0)
            self.assertEqual(
                [(p["severity"], p["code"], p["entry"]) for p in out["problems"]],
                [("info", "rests-on-discarded", "Q-9")],
            )


class Cuj4CloseTest(unittest.TestCase):
    def test_close_and_find_later(self):
        with temp_repo() as r:
            r.write_raw(
                "IDEA-001",
                make_idea(
                    title="Retry policy",
                    Q=["Q-7 — How do we make retries idempotent?"],
                    Qr=["Q-1 — Which layer retries?\n*answered by:* CN-1"],
                    I=["I-1 — An insight nobody used."],
                    CN=["CN-1 — The client retries."],
                    RK=["RK-1 — Rate limits.\n*threatens:* CN-1"],
                ),
            )
            r.adopt_all()
            _code, out, _ = r.run("fork", "IDEA-001", "--from", "Q-7", "--title", "Idempotency keys")
            self.assertEqual(out["id"], "IDEA-002")
            _code, out, _ = r.run("check", "IDEA-001")
            _code, out, _ = r.run("resolve", "IDEA-001", "--summary", "The client retries; we add nothing.")
            self.assertEqual((out["left_open"], out["risks_not_closed"]), (["Q-7"], [{"id": "RK-1", "state": "open"}]))
            new = r.read("IDEA-002")
            self.assertIn("# IDEA-002 — Idempotency keys\n\n*forked from:* Q-7 in IDEA-001\n", new)
            text = r.read("IDEA-001")
            self.assertIn(
                "- 2026-12-15 · resolved · The client retries; we add nothing.\n"
                "- 2026-12-15 · left open · Q-7 (forked to IDEA-002)\n"
                "- 2026-12-15 · risks not closed · RK-1 (open)\n",
                text,
            )
            self.assertIn("**I-1 — An insight nobody used.**", text.split("## Insights")[1].split("## Conclusions")[0])
            self.assertTrue((r.ideas / "IDEA-001.md").exists())
            self.assertIn(
                'IDEA-001: {"title": "Retry policy", "status": "resolved"', (r.ideas / "index.yml").read_text()
            )
            self.assertEqual(r.run("check")[0], 0)


class Cuj5WeighOptionsTest(unittest.TestCase):
    def setUp(self):
        self.cm = temp_repo()
        self.r = self.cm.__enter__()
        self.r.write_raw(
            "IDEA-004",
            make_idea(
                id="IDEA-004",
                R=["R-1 — Finish in 30 minutes.", "R-2 — Log retries.\n*priority:* should · 2026-12-13 · Nice."],
                Q=["Q-1 — Which layer retries?"],
                O=["O-1 — Retry in the job.\n*addresses:* Q-1", "O-2 — Retry in the client.\n*addresses:* Q-1"],
            ),
        )
        self.r.adopt_all()
        code, out, _ = self.r.run(
            "record",
            "IDEA-004",
            stdin=(
                "**link O-1** · meets · R-1, R-2\n**link O-2** · fails · R-1\n"
                f"**RK-new1 — Job retries could trip rate limits.**\n{S}\n*threatens:* O-1\n"
            ),
        )
        assert code == 0, out

    def tearDown(self):
        self.cm.__exit__(None, None, None)

    def test_choose_o1(self):
        r = self.r
        code, out, _ = r.run(
            "record",
            "IDEA-004",
            "--reconcile",
            stdin=(
                "**move O-1 → CN** · promoted · Devon chose it.\n**confirm O-1** · Devon\n**answer Q-1 by O-1**\n"
                "**move O-2 → D** · killed · Fails R-1.\n**risk RK-1 → mitigated** · Retries are capped at three."
            ),
        )
        self.assertEqual(code, 0, out)
        self.assertEqual(out["moved"], {"O-1": "CN-1", "O-2": "D-1"})
        self.assertEqual(out["warnings"], [])
        text = r.read("IDEA-004")
        self.assertIn(
            "**CN-1 — Retry in the job.**\n`stated` · Devon · 2026-12-13\n*addresses:* Q-1\n*meets:* R-1, R-2\n"
            "*confirmed by:* Devon · 2026-12-15",
            text,
        )
        self.assertIn(
            "### Resolved\n\n**Q-1 — Which layer retries?**\n`stated` · Devon · 2026-12-13\n*answered by:* CN-1", text
        )
        self.assertIn("**D-1 — Retry in the client.**", text)
        self.assertIn("*threatens:* O-1\n*state:* mitigated · 2026-12-15 · Retries are capped at three.", text)
        code, out, _ = r.run("check", "IDEA-004")
        self.assertEqual(code, 0)
        self.assertEqual([p for p in out["problems"] if p["severity"] == "warning"], [])

    def test_choose_o2_warns(self):
        r = self.r
        _code, out, _ = r.run(
            "record",
            "IDEA-004",
            "--reconcile",
            stdin=(
                "**move O-2 → CN** · promoted · Devon chose it.\n**answer Q-1 by O-2**\n**move O-1 → D** · killed · x"
            ),
        )
        self.assertEqual(out["warnings"], ["CN-1 fails R-1, a must requirement"])
        _code, out, _ = r.run("resolve", "IDEA-004", "--summary", "Client retries.")
        self.assertEqual(out["fails_must"], [{"entry": "CN-1", "requirement": "R-1"}])


if __name__ == "__main__":
    unittest.main()
