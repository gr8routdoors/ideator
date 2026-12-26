"""Release 3, Phase 3 exit test: CUJs 14 and 17 (idea-hostile-review.md), through `bin/idea`.

CUJ 14 starts where CUJ 13 ends. The hostile review itself is Phase 4's (`tests/test_hostile.py`);
here the idea is imported for review, and the reviewer's Flaws are staged from a fixture report,
as the agent records a reviewer's output, then kept, dropped and rejected at staging, and merged.
"""

from __future__ import annotations

import json
import unittest
from typing import Any

from tests.helpers import Page, Repo, imported, make_idea, page_with, run_cli, stage, temp_repo

S1 = "S1"
DOC = page_with("docs/designs/scheduler.md", "Scheduler", "Retries", "Windows", "Delivery", "Sequence")
OPS = page_with("docs/designs/scheduler-ops.md", "Scheduler operations", "Retries", "Staffing")
CONTRACT = Page(
    "docs/vendor-contract.md", "Vendor contract", "# Vendor contract\n\n## 4.2 Ordering\n\nOrdering is guaranteed.\n"
)
NEW_IDEA = ("--for-review", "--title", "Scheduler", "--problem", "Schedule batch jobs.")


def ok(result: tuple[int, Any, str]) -> Any:
    code, out, err = result
    assert code == 0, (out, err)
    return out


def refused(result: tuple[int, Any, str]) -> Any:
    code, out, err = result
    assert code == 1, (out, err)
    return out


def imp(name: str, passage: str) -> str:
    return imported(passage, name, date="2026-12-16")


def digest(r: Repo, n: int) -> str:
    import hashlib

    return hashlib.sha256((r.ideas / ".imports" / f"IMPORT-{n:03d}.md").read_bytes()).hexdigest()


def merge(r: Repo, n: int, approver: str = "Priya", session: str | None = None) -> Any:
    return r.run("merge", f"IMPORT-{n:03d}", "--approved-by", approver, "--expect", digest(r, n), session=session)


# CUJ 13 step 1: the documents' decisions arrive as options (OQ8).
DOCS = (
    f"**R-new1 — Retries are capped at three.**\n{imp('S-new1', 'Retries')}\n*priority:* must · 2026-12-16 · stated\n\n"
    f"**R-new2 — A job runs only inside its window.**\n{imp('S-new1', 'Windows')}\n"
    "*priority:* must · 2026-12-16 · stated\n\n"
    f"**Q-new1 — In what order are jobs delivered?**\n{imp('S-new1', 'Delivery')}\n\n"
    f"**O-new1 — Deliver jobs in order.**\n{imp('S-new1', 'Delivery')}\n"
    "The document records this as decided.\n*addresses:* Q-new1\n\n"
    f"**I-new1 — The sequence diagram retries five times.**\n{imp('S-new1', 'Sequence')}\n\n"
    f"**I-new2 — A failed job is retried after 10 seconds.**\n{imp('S-new2', 'Retries')}\n\n"
    f"**I-new3 — The dispatcher hands jobs to workers.**\n{imp('S-new2', 'Staffing')}\n"
)

REV = "`reviewed` · hostile reviewer · 2026-12-16"
# CUJ 13 step 3: the reviewer's lines, as the agent records them.
FLAWS = "\n".join(
    [
        (
            f"**FL-new1 — contradiction: R-1 caps retries at three; I-1 describes five**\n{REV}\n"
            "R-1 and the diagram (I-1) cannot both hold.\n*targets:* R-1, I-1\n"
        ),
        (
            f"**FL-new2 — unsupported: O-1 relies on the vendor guaranteeing ordering; no entry shows it**\n{REV}\n"
            "*targets:* O-1\n"
        ),
        f"**FL-new3 — inconsistency: I-3 says dispatcher; R-2 says scheduler**\n{REV}\n*targets:* I-3\n",
        f"**FL-new4 — gap: The headings are uneven**\n{REV}\n",
        f"**FL-new5 — gap: No requirement says what happens when the window closes mid-retry**\n{REV}\n",
        f"**FL-new6 — error: I-2 gives the wrong retry interval**\n{REV}\n*targets:* I-2\n",
        f"**FL-new7 — gap: Nobody is named on call**\n{REV}\n",
        f"**FL-new8 — gap: The diagrams use two fonts**\n{REV}\n",
        f"**FL-new9 — gap: No rollback is described**\n{REV}\n",
    ]
)


def cuj13(r: Repo) -> Any:
    """CUJ 13, the hostile review recorded from a fixture report: IDEA-001 with FL-1 to FL-7,
    FL-6 rejected at staging."""
    out = stage(r, "new", DOCS, extra=NEW_IDEA, pages=(DOC, OPS))
    assert "CN-new1" not in out["numbers"]
    ok(merge(r, 1))
    ok(r.run("stage", "IDEA-001", stdin=FLAWS))
    ok(r.run("drop", "IMPORT-002", "--items", "FL-new4,FL-new8"))
    reason = "scheduler-ops.md names the on-call rotation under Staffing"
    return ok(r.run("record", "IMPORT-002", stdin=f"**flaw FL-new7 → rejected** · <approver> · {reason}\n"))


class Cuj14WorkingThroughFlawsTest(unittest.TestCase):
    def test_cuj13_numbers_and_receipt(self):
        with temp_repo("2026-12-16") as r:
            staged = cuj13(r)
            self.assertEqual(
                staged["numbers"],
                {
                    "FL-new1": "FL-1",
                    "FL-new2": "FL-2",
                    "FL-new3": "FL-3",
                    "FL-new5": "FL-4",
                    "FL-new6": "FL-5",
                    "FL-new7": "FL-6",
                    "FL-new9": "FL-7",
                },
            )
            self.assertEqual(staged["items"]["changes"], ["C-1"])
            rc = ok(merge(r, 2))
            self.assertEqual(
                rc["flaws"], {"created": ["FL-1", "FL-2", "FL-3", "FL-4", "FL-5", "FL-7"], "rejected": ["FL-6"]}
            )
            self.assertEqual(rc["open_flaws"], 6)
            text = r.read("IDEA-001")
            self.assertIn(
                "| FL-6 | - | rejected | 2026-12-16 | Priya: scheduler-ops.md names the on-call rotation under "
                'Staffing (was: "gap: Nobody is named on call") |',
                text,
            )
            self.assertNotIn("<approver>", text)

    def test_cuj14(self):
        with temp_repo("2026-12-16") as r:
            cuj13(r)
            ok(merge(r, 2))
            self.step1_fix_a_gap(r)
            self.step2_fix_a_contradiction(r)
            self.step3_choose_an_option(r)
            self.step4_a_revised_document(r)
            self.step5_prune(r)
            self.step6_cuj15_readds(r)
            self.step7_resolve(r)

    def step1_fix_a_gap(self, r: Repo) -> None:
        report = (
            "**R-new1 — A retry never starts after the window closes.**\n`stated` · Priya · 2026-12-16\n"
            "*priority:* must · 2026-12-16 · Priya\n"
            "**flaw FL-4 → fixed by R-new1** · Priya · R-3 says what happens when the window closes\n"
        )
        out = ok(r.run("record", "IDEA-001", "--reconcile", stdin=report))
        self.assertEqual(out["assigned"], {"R-new1": "R-3"})
        fixed = r.read("IDEA-001").split("### Fixed")[1].split("## Discarded")[0]
        self.assertIn("**FL-4 — gap: No requirement says what happens when the window closes mid-retry**", fixed)
        self.assertIn("*fixed by:* 2026-12-16 · R-3 · Priya · R-3 says what happens when the window closes", fixed)

    def step2_fix_a_contradiction(self, r: Repo) -> None:
        report = (
            "**move I-1 → D** · invalidated · the cap is three\n"
            "**flaw FL-1 → fixed by I-1** · Priya · the diagram was wrong; the cap is three\n"
        )
        ok(r.run("record", "IDEA-001", "--reconcile", stdin=report))
        self.assertIn("*fixed by:* 2026-12-16 · D-1 · Priya · the diagram was wrong", r.read("IDEA-001"))

    def step3_choose_an_option(self, r: Repo) -> None:
        choose = "**move O-1 → CN** · promoted · chosen\n**confirm O-1** · Priya\n"
        out = refused(r.run("record", "IDEA-001", "--reconcile", stdin=choose))
        self.assertIn(
            "it is targeted by an open Flaw: FL-2 (unsupported); fix, accept or reject it first", out["error"]
        )
        contract = "**I-new1 — The vendor contract guarantees ordering.**\n" + imp("S-new1", "4.2 Ordering")
        fix = "**flaw FL-2 → fixed by I-new1** · <approver> · the contract's clause 4.2 guarantees ordering"
        staged = stage(r, "IDEA-001", f"{contract}\n{fix}\n", pages=(CONTRACT,))
        self.assertIn({"entry": "FL-2", "how": "fixed by I-new1", "item": "C-1"}, staged["changes"])
        rc = ok(merge(r, int(staged["id"].split("-")[1])))
        self.assertEqual(rc["created"], {"I-new1": "I-4"})
        self.assertIn("*fixed by:* 2026-12-16 · I-4 · Priya · the contract's clause 4.2", r.read("IDEA-001"))
        out = ok(r.run("record", "IDEA-001", "--reconcile", stdin=choose))
        self.assertEqual(out["moved"], {"O-1": "CN-1"})

    def step4_a_revised_document(self, r: Repo) -> None:
        OPS.place(r).write_text(OPS.text.replace("retries.", "retries now."), encoding="utf-8")
        corrected = (
            f"**I-new1 — A failed job is retried after 30 seconds.**\n{imp('S-new1', 'Retries')}\n"
            "*supersedes:* I-2\n"
            "**flaw FL-5 → fixed by I-new1** · <approver> · scheduler-ops.md now gives 30 seconds\n"
        )
        staged = stage(r, "IDEA-001", corrected, extra=("--for-review",), pages=(OPS,))
        self.assertEqual(staged["sources"][0]["source"], "S-2")
        rc = ok(merge(r, int(staged["id"].split("-")[1])))
        self.assertEqual(rc["changed"], [{"entry": "FL-5", "how": "fixed by I-5"}])
        self.assertEqual(rc["open_flaws"], 2)  # FL-3 and FL-7

    def step5_prune(self, r: Repo) -> None:
        out = ok(r.run("prune", "IDEA-001", "--entries", "FL-1,FL-2,FL-4"))
        self.assertEqual(out["pruned"], ["FL-1", "FL-2", "FL-4"])
        text = r.read("IDEA-001")
        self.assertIn(
            "| FL-4 | R-3 | pruned | 2026-12-16 | hostile reviewer; gap: No requirement says what happens when "
            "the window closes mid-retry |",
            text,
        )

    def step6_cuj15_readds(self, r: Repo) -> None:
        out = ok(
            r.run(
                "record",
                "IDEA-001",
                "--reconcile",
                stdin="**move R-3 → D** · invalidated · the window may be extended\n",
            )
        )
        self.assertEqual(out["readded_flaws"], [{"id": "FL-8", "from": "FL-4"}])

    def step7_resolve(self, r: Repo) -> None:
        out = refused(r.run("resolve", "IDEA-001", "--summary", "Scheduler reviewed."))
        self.assertEqual(
            out["error"],
            "IDEA-001 has open Flaws: FL-3 (inconsistency), FL-7 (gap), FL-8 (gap); fix, accept or reject each first",
        )
        report = (
            "**R-new1 — A failed deployment is rolled back.**\n`stated` · Priya · 2026-12-18\n"
            "*priority:* must · 2026-12-18 · Priya\n"
            "**R-new2 — A retry stops when the window closes, unless it was extended.**\n`stated` · Priya · 2026-12-18\n"
            "*priority:* must · 2026-12-18 · Priya\n"
            "**flaw FL-7 → fixed by R-new1** · Priya · R-4 describes the rollback\n"
            "**flaw FL-8 → fixed by R-new2** · Priya · R-5 covers the window again\n"
            "**flaw FL-3 → accepted** · Priya · names to tidy later\n"
        )
        ok(r.run("record", "IDEA-001", "--reconcile", stdin=report))
        ok(r.run("resolve", "IDEA-001", "--summary", "Scheduler reviewed."))
        self.assertIn("· flaws accepted · FL-3", r.read("IDEA-001"))


class Cuj17FindingKeptAsFlawTest(unittest.TestCase):
    def test_finding_kept_as_flaw(self):
        with temp_repo() as r:
            r.write_raw(
                "IDEA-001",
                make_idea(
                    title="Retry policy",
                    I=["I-1 — The vendor client retries 429 responses."],
                    O=["O-1 — Retry in the job."],
                    CN=["CN-1 — Log every retry."],
                ),
            )
            r.adopt_all()
            ok(r.run("select", "IDEA-001"))
            out = ok(
                r.run(
                    "record",
                    "IDEA-001",
                    session=S1,
                    stdin="**O-new1 — Retry in the vendor client only.**\n`stated` · Devon · 2026-12-15\n",
                )
            )
            check = out["review"]["check"]
            # Step 1: the quick check finds that O-2 cannot hold with I-1 (F-1 here).
            ok(
                r.run(
                    "findings", "IDEA-001", "--record", str(check), stdin="O-2 | cannot hold with I-1 | x", session=S1
                )
            )
            # Devon: "Real, but I don't want to settle it now." The agent keeps it as a Flaw.
            flaw = (
                "**FL-new1 — contradiction: O-2 and I-1 cannot both hold**\n`reviewed` · consistency check · 2026-12-15\n"
                "O-2 retries in the client only; I-1 says the client already retries.\n*targets:* O-2, I-1\n"
            )
            out = ok(r.run("record", "IDEA-001", session=S1, stdin=flaw))
            self.assertEqual(out["assigned"], {"FL-new1": "FL-1"})
            self.assertNotIn("review", out)  # a Flaw is not a change a quick check reviews
            out = ok(
                r.run(
                    "findings", "IDEA-001", "--resolve", "F-1", "--how", "kept as FL-1", "--entry", "FL-1", session=S1
                )
            )
            self.assertEqual(out["open"], 0)
            # Step 2 (OQ7): F-1 no longer blocks confirming CN-1, which depends on neither side.
            self.full_check(r)
            out = ok(r.run("record", "IDEA-001", "--reconcile", stdin="**confirm CN-1** · Devon", session=S1))
            self.assertNotIn("not_blocking", out)
            self.settle(r, out.get("review"))
            self.full_check(r)
            out = refused(
                r.run("record", "IDEA-001", "--reconcile", stdin="**move O-2 → CN** · promoted · chosen", session=S1)
            )
            self.assertIn("FL-1 (contradiction); fix or reject it first", out["error"])
            out = refused(r.run("resolve", "IDEA-001", "--summary", "x", session=S1))
            self.assertIn("FL-1 (contradiction)", out["error"])
            # The Flaw is committed with the idea, so every checkout sees it; the notice shows it.
            self.assertIn("`reviewed` · consistency check · 2026-12-15", r.read("IDEA-001"))
            status = ok(r.run("status"))["ideas"][0]
            self.assertEqual(status["flaws"], [{"id": "FL-1", "type": "contradiction"}])
            prompt = run_cli(
                ["hook", "prompt"], stdin=json.dumps({"cwd": str(r.root)}), env={"CLAUDE_PLUGIN_DATA": str(r.state)}
            )[1]
            self.assertEqual(
                prompt["systemMessage"], "Selected idea: IDEA-001 — Retry policy · 1 open Flaw (FL-1 contradiction)"
            )

    def settle(self, r: Repo, review: Any) -> None:
        while review and "check" in review:
            out = ok(r.run("findings", "IDEA-001", "--record", str(review["check"]), stdin="No findings.", session=S1))
            review = out.get("review")

    def full_check(self, r: Repo) -> None:
        out = ok(r.run("review-bundle", "IDEA-001", "--full", session=S1))
        check = out["review"]["check"]
        ok(r.run("findings", "IDEA-001", "--record", str(check), stdin="No findings.", session=S1))


if __name__ == "__main__":
    unittest.main()
