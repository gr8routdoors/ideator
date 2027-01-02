"""Release 3, Phase 3 (idea-hostile-review.md, steps 10-12): importing for review, retired
`contradicts` links in staging files, Flaws in consistency check bundles, and open Flaws and
ideas not yet migrated in status, counts and the hooks. Through `bin/idea` and the hooks."""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
import unittest
from typing import Any

from idea import digests, staging
from idea.apply import Refused
from idea.stagingfile import parse_staging

from tests.helpers import fixture, imported, make_idea, stage, temp_repo
from tests.test_hooks import hook
from tests.test_migrate import committed, release2

S1 = "S1"
FOR_REVIEW = ("--for-review", "--title", "T", "--problem", "P.")
FLP = "`reviewed` · Devon · 2026-12-14"
REJECTED_ROW = (
    "FL-2",
    "-",
    "rejected",
    'Devon: the log is kept elsewhere (was: "gap of O-1: The option does not log its retries")',
)


def ok(result: tuple[int, Any, str]) -> Any:
    code, out, err = result
    assert code == 0, (out, err)
    return out


def refused(result: tuple[int, Any, str]) -> Any:
    code, out, err = result
    assert code == 1, (code, out, err)
    return out


def flawed_idea() -> str:
    return make_idea(
        title="Retry policy",
        Q=["Q-1 — Where do retries happen?"],
        O=["O-1 — Retry in the job.\n*addresses:* Q-1", "O-2 — Retry in the client.\n*addresses:* Q-1"],
        I=["I-1 — The client retries 429s."],
        FL=[f"FL-1 — unsupported: O-1 assumes the job sees every 429\n{FLP}\n*targets:* O-1"],
        history=[REJECTED_ROW],
    )


class ImportForReviewTest(unittest.TestCase):
    """OQ8: a document's decisions arrive as options; the staging file says so in its header."""

    def test_header_and_summary(self):
        with temp_repo() as r:
            report = "**O-new1 — Deliver in order.**\n`imported` · S-new1, Options · 2026-12-15 · Its order.\n"
            out = stage(r, "new", report, extra=FOR_REVIEW)
            text = (r.root / out["path"]).read_text(encoding="utf-8")
            self.assertIn("for_review: true", text)
            listed = ok(r.run("status"))["imports"][0]
            self.assertTrue(listed["for_review"])

    def test_conclusion_refused(self):
        with temp_repo() as r:
            report = "**CN-new1 — Deliver in order.**\n`imported` · S-new1, Options · 2026-12-15 · Its order.\n"
            out = refused(r.run("stage", "--new", "--for-review", "--title", "T", "--problem", "P.", stdin=report))
            self.assertEqual(
                out["error"], "report line 1: IMPORT-001 is an import for review: stage the decision as an option"
            )
            self.assertFalse((r.ideas / ".imports" / "IMPORT-001.md").exists())

    def test_confirm_and_move_to_conclusion_refused(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", flawed_idea())
            r.adopt_all()
            out = stage(r, "IDEA-001", f"**I-new1 — x**\n{imported('Options')}\n", extra=("--for-review",))
            n = out["id"]
            for report in ("**move O-2 → CN** · promoted · decided\n", "**confirm O-2** · Devon\n"):
                with self.subTest(report=report):
                    out = refused(r.run("record", n, stdin=report))
                    self.assertIn(f"{n} is an import for review", out["error"])

    def test_without_the_flag_a_conclusion_stages(self):
        with temp_repo() as r:
            report = "**CN-new1 — Deliver in order.**\n`imported` · S-new1, Options · 2026-12-15 · Its order.\n"
            stage(r, "new", report, extra=FOR_REVIEW[1:])

    def test_document_contradiction_kept_as_a_staged_flaw(self):
        """Phase 5: the check of an import for review reports the document's own contradiction,
        which blocks the merge; it is kept as a Flaw in the staging file, the finding resolved
        by it, and the merge opens the idea with the Flaw open."""
        report = (
            "**O-new1 — Attempt each delivery at most four times.**\n"
            "`imported` · S-new1, Limits · 2026-12-15 · Its count.\n\n"
            "**O-new2 — Dead-letter a delivery after its sixth failed attempt.**\n"
            "`imported` · S-new1, Options · 2026-12-15 · Its count.\n"
        )
        with temp_repo() as r:
            out = stage(r, "new", report, S1, extra=FOR_REVIEW)
            check = out["review"]["check"]
            line = "O-new2 | no delivery reaches a sixth attempt when O-new1 allows four | make the numbers agree"
            ok(r.run("findings", "IMPORT-001", "--record", str(check), stdin=line, session=S1))
            digest = hashlib.sha256((r.ideas / ".imports" / "IMPORT-001.md").read_bytes()).hexdigest()
            refused(r.run("merge", "IMPORT-001", "--approved-by", "Priya", "--expect", digest, session=S1))
            flaw = (
                "**FL-new1 — contradiction: Dead-lettering after the sixth attempt cannot happen with four**\n"
                "`reviewed` · consistency check · 2026-12-15\n"
                "*targets:* O-new2, O-new1\n"
            )
            out = ok(r.run("record", "IMPORT-001", stdin=flaw, session=S1))
            self.assertNotIn("bundle", out.get("review") or {})
            resolve = ["--resolve", "F-1", "--how", "kept as FL-new1", "--entry", "FL-new1"]
            ok(r.run("findings", "IMPORT-001", *resolve, session=S1))
            receipt = ok(r.run("merge", "IMPORT-001", "--approved-by", "Priya", "--expect", out["digest"], session=S1))
            self.assertEqual(receipt["created"]["FL-new1"], "FL-1")
            self.assertEqual(receipt["open_flaws"], 1)
            text = (r.ideas / "IDEA-001.md").read_text(encoding="utf-8")
            self.assertIn("`reviewed` · consistency check · 2026-12-15\n*targets:* O-2, O-1", text)

    def test_skill_keeps_the_documents_problems_as_flaws(self):
        from idea import review

        skill = (review.PLUGIN_ROOT / "skills" / "idea" / "SKILL.md").read_text(encoding="utf-8")
        section = skill.split("### Importing for review")[1].split("## Consistency checks")[0]
        self.assertIn("offer to keep each as a Flaw in the staging file", section)
        self.assertIn("`--entry FL-newN`", section)


def without_documents(text: str) -> str:
    """A staging file of before release 5 as it would be with nothing in it from a document."""
    text = re.sub(r"`imported` · [^·]* · ", "`stated` · Priya · ", text)
    text = text.replace("- C-1 · **cite R-1** · wiki/Retry-solutioning, Constraints\n", "")
    return text.replace("- Changes: R-1: also in (C-1); ", "- Changes: ")


class RetiredLinkTest(unittest.TestCase):
    """G§4 item 5: a release 2 staging file that stages `contradicts` is refused until restaged."""

    def test_items_named(self):
        st = parse_staging(fixture("staging-release2.md"))
        self.assertEqual(staging.retired_items(st), ["I-new2"])
        with self.assertRaises(Refused) as cm:
            staging.refuse_retired(st)
        self.assertEqual(
            cm.exception.args[0],
            "IMPORT-002 stages a contradicts link (I-new2), retired in release 3: replace it with a contradiction Flaw",
        )

    def test_refused_at_merge_and_record_until_dropped(self):
        with temp_repo() as r:
            r.write_raw(
                "IDEA-001",
                make_idea(
                    title="Retry policy for batch jobs",
                    R=["R-1 — r"],
                    A=["A-1 — a"],
                    Q=["Q-1 — q1", "Q-2 — q2"],
                    O=["O-1 — o\n*addresses:* Q-1", "O-2 — o2\n*addresses:* Q-1"],
                    I=["I-1 — i"],
                    CN=["CN-1 — c"],
                ),
            )
            r.adopt_all()
            imports = r.ideas / ".imports"
            imports.mkdir(parents=True)
            (imports / "IMPORT-002.md").write_text(without_documents(fixture("staging-release2.md")), encoding="utf-8")
            digests.record(r.state, [imports / "IMPORT-002.md"])
            out = refused(r.run("record", "IMPORT-002", stdin="**I-new3 — x**\n`stated` · Devon · 2026-12-15\n"))
            self.assertIn("IMPORT-002 stages a contradicts link (I-new2), retired in release 3", out["error"])
            expect = hashlib.sha256((imports / "IMPORT-002.md").read_bytes()).hexdigest()
            out = refused(r.run("merge", "IMPORT-002", "--approved-by", "Devon", "--expect", expect))
            self.assertIn("retired in release 3", out["error"])
            check = r.run("check", "IMPORT-002")[1]
            self.assertTrue(any("retired in release 3" in p["message"] for p in check["problems"]), check)
            ok(r.run("drop", "IMPORT-002", "--items", "Q-new1,I-new2"))
            self.assertEqual(staging.retired_items(parse_staging((imports / "IMPORT-002.md").read_text())), [])
            # The next staging command wrote its Effects in release 3's form.
            effects = (imports / "IMPORT-002.md").read_text().split("## Effects")[1]
            self.assertIn("- Flaws reopened: none", effects)
            self.assertNotIn("Open conflicts added", effects)


class FlawsInBundlesTest(unittest.TestCase):
    def test_quick_bundle_shows_flaws_not_under_review(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", flawed_idea())
            r.adopt_all()
            out = ok(r.run("record", "IDEA-001", session=S1, stdin="**link O-1** · rests on · I-1\n"))
            text = (r.root / out["review"]["bundle"]).read_text(encoding="utf-8")
            self.assertIn("FLAW (not under review)", text)
            self.assertIn("FL-1 — unsupported: O-1 assumes the job sees every 429", text)
            self.assertIn("REJECTED FLAW", text)
            self.assertIn("- FL-2 (rejected): Devon: the log is kept elsewhere", text)

    def test_a_flaw_is_not_a_change_under_review(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", flawed_idea())
            r.adopt_all()
            flaw = f"**FL-new1 — gap: No retry budget**\n{FLP}\n"
            out = ok(r.run("record", "IDEA-001", session=S1, stdin=flaw))
            self.assertNotIn("review", out)

    def test_full_bundle_lists_rejected_and_pruned(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", flawed_idea())
            r.adopt_all()
            out = ok(r.run("review-bundle", "IDEA-001", "--full", session=S1))
            text = (r.root / out["review"]["bundle"]).read_text(encoding="utf-8")
            part = text.split("## Rejected and pruned Flaws\n\n", 1)[1]
            self.assertTrue(part.startswith("- FL-2 (rejected): Devon: the log is kept elsewhere"), part[:200])


class OpenFlawsAndMigrationTest(unittest.TestCase):
    def test_status_and_counts(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", flawed_idea())
            r.adopt_all()
            ok(r.run("select", "IDEA-001", session=S1))
            ok(r.run("review-bundle", "IDEA-001", "--full", session=S1))
            st = ok(r.run("status"))
            row = st["ideas"][0]
            self.assertEqual(
                (row["open_flaws"], row["flaws"], row["migrated"]), (1, [{"id": "FL-1", "type": "unsupported"}], True)
            )
            self.assertEqual(st["unmigrated"], {"ideas": [], "contradictions": 0, "in": []})
            counts = json.loads((r.ideas / ".review" / "IDEA-001" / "counts.json").read_text())
            self.assertEqual((counts["open_flaws"], counts["migrated"]), (1, True))
            self.assertNotIn("open_conflicts", counts)

    def test_not_yet_migrated(self):
        with temp_repo() as r:
            committed(
                r,
                ("IDEA-001", release2(title="Old", I=["I-1 — no\n*contradicts:* CN-1"], CN=["CN-1 — c"])),
                ("IDEA-002", release2(id="IDEA-002", title="Older")),
            )
            st = ok(r.run("status"))
            self.assertEqual(
                st["unmigrated"], {"ideas": ["IDEA-001", "IDEA-002"], "contradictions": 1, "in": ["IDEA-001"]}
            )
            row = next(i for i in st["ideas"] if i["id"] == "IDEA-001")
            self.assertEqual(row["flaws"], [{"id": "I-1 contradicts CN-1", "type": "contradiction", "legacy": True}])
            self.assertFalse(row["migrated"])
            ctx = hook("session-start", {"cwd": str(r.root)}, {"CLAUDE_PLUGIN_DATA": str(r.state)})
            text = ctx["hookSpecificOutput"]["additionalContext"]
            self.assertIn(
                "2 ideas not yet migrated (1 contradiction from release 2, in IDEA-001); the next change migrates "
                "the folder, or run idea migrate",
                text,
            )
            self.assertIn("I-1 contradicts CN-1 (release 2)", text)

    def test_migration_writes_counts(self):
        with temp_repo() as r:
            committed(r, ("IDEA-001", release2(title="Old", I=["I-1 — no\n*contradicts:* CN-1"], CN=["CN-1 — c"])))
            ok(r.run("review-bundle", "IDEA-001", "--full", session=S1))
            before = json.loads((r.ideas / ".review" / "IDEA-001" / "counts.json").read_text())
            self.assertFalse(before["migrated"])
            ok(r.run("migrate"))
            after = json.loads((r.ideas / ".review" / "IDEA-001" / "counts.json").read_text())
            self.assertEqual(
                (after["migrated"], after["open_flaws"], after["flaws"]),
                (True, 1, [{"id": "FL-1", "type": "contradiction"}]),
            )


@unittest.skipUnless(os.environ.get("IDEA_PERF") == "1", "set IDEA_PERF=1 to run the timing tests")
class FlawTimingTest(unittest.TestCase):
    """NFR "Performance" (idea-hostile-review.md)."""

    def test_record_with_session_on_a_big_idea_with_50_flaws(self):
        from tests import perf

        with temp_repo() as r:
            lines = perf.big_idea(r, flaw_count=50)
            r.commit()
            times: list[float] = []
            for n in range(3):
                report = f"**O-new1 — A new option {n}.**\n`stated` · Devon · 2026-12-15\n*addresses:* Q-3\n"
                t = time.monotonic()
                out = ok(r.run("record", "IDEA-001", stdin=report, session=S1))
                times.append(time.monotonic() - t)
                ok(
                    r.run(
                        "findings",
                        "IDEA-001",
                        "--record",
                        str(out["review"]["check"]),
                        stdin="No findings.",
                        session=S1,
                    )
                )
            print(
                f"\nrecord --session on a {lines}-line idea with 50 Flaws: "
                + ", ".join(f"{s * 1000:.0f} ms" for s in times)
            )
            self.assertLess(max(times), 1.0)

    def test_migrating_100_ideas_with_10_conflicts(self):
        from tests import perf

        with temp_repo() as r:
            perf.release2_folder(r)
            t = time.monotonic()
            out = ok(r.run("migrate"))
            elapsed = time.monotonic() - t
            self.assertEqual(len(out["migrated"]), 100)
            print(f"\nmigrating 100 ideas with 10 conflicts: {elapsed * 1000:.0f} ms")
            self.assertLess(elapsed, 2.0)


if __name__ == "__main__":
    unittest.main()
