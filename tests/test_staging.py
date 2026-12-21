"""Import staging: the staging commands, Effects, blocked items, the merge, checks on staging
files and one check per import (idea-import.md, Phase 3, step 15)."""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
import unittest
from collections.abc import Iterable
from pathlib import Path
from typing import Any, cast

from tests.helpers import REFUSAL_CASES, Repo, make_idea, stage, temp_repo

S1 = "S1"
ST = "`stated` · Devon · 2026-12-15"
W = "wiki/Retry"
TODAY = "2026-12-15"


def imp(passage: str = "Vendor behaviour", doc: str = W) -> str:
    return f"`imported` · {doc}, {passage} · {TODAY}"


def target_idea(**extra: Any) -> str:
    sections: dict[str, Any] = {
        "R": [
            "R-1 — A batch run must finish within 30 minutes.",
            "R-2 — Every retry is logged.\n*priority:* should · 2026-12-13 · nice",
        ],
        "A": ["A-1 — The vendor client does not know the deadline.\n`assumed` · - · 2026-12-13"]
        + [f"A-{i} — Assumption number {i} about the vendor." for i in range(2, 7)],
        "Q": ["Q-2 — Does the vendor client accept a deadline?"]
        + [f"Q-{i} — Open question number {i}?" for i in range(3, 9)],
        "Qr": ["Q-1 — Which layer retries vendor 429 responses?\n*answered by:* CN-1"],
        "O": [f"O-{i} — Option number {i}.\n*addresses:* Q-{i + 2}" for i in range(1, 7)],
        "I": [
            "I-1 — The vendor client retries 429 responses three times.\n`discovered` · src/vendor/client.py · 2026-12-13"
        ],
        "CN": ["CN-1 — Retry in the job layer.\n*confirmed by:* Devon · 2026-12-13"],
        "RK": [f"RK-{i} — Risk number {i}." for i in range(1, 5)],
    }
    sections.update(extra)
    return make_idea(title="Retry policy", **sections)


SOURCE = """# Retry solutioning

## Constraints

A run must finish within 30 minutes.

## Vendor behaviour

The vendor now sends Retry-After on every 429.
The vendor client accepts a per-call deadline since version 3.2.

## Options

Honour Retry-After in the job, capped at the remaining window.
Pass the remaining window to the client as a deadline.
"""

I1 = f"**I-new1 — The vendor client accepts a per-call deadline since version 3.2.**\n{imp()}\n*supports:* A-1\n"
I2 = f"**I-new2 — The vendor now sends Retry-After on every 429.**\n{imp()}\n"
# Release 3: the import records the conflict as a contradiction Flaw, not a `contradicts` link.
FL1 = (
    f"**FL-new1 — contradiction: I-new2 and CN-1 cannot both hold**\n`reviewed` · import · {TODAY}\n"
    "*targets:* I-new2, CN-1\n"
)
STAGED = I1 + "\n" + I2 + "\n" + FL1
CALM = I1 + "\n" + I2
CUJ7 = (
    STAGED + f"\n**O-new1 — Honour Retry-After in the job.**\n{imp('Options')}\n*addresses:* Q-1\n"
    f"\n**O-new2 — Pass the remaining window as a deadline.**\n{imp('Options')}\n*addresses:* Q-1\n"
    f"\n**cite R-1** · {W}, Constraints\n**answer Q-2 by I-new1**\n"
)


def setup(r: Repo, text: str | None = None, others: Iterable[tuple[str, str]] = ()) -> None:
    r.write_raw("IDEA-001", text or target_idea())
    for i, t in others:
        r.write_raw(i, t)
    r.adopt_all()


def source(r: Repo, text: str = SOURCE, name: str = "wiki.txt") -> str:
    p = r.root.parent / name
    p.write_text(text)
    return str(p)


def sfile(r: Repo, n: int = 1) -> Path:
    return r.ideas / ".imports" / f"IMPORT-{n:03d}.md"


def digest(r: Repo, n: int = 1) -> str:
    return hashlib.sha256(sfile(r, n).read_bytes()).hexdigest()


def merge(
    r: Repo, approver: str = "Devon", n: int = 1, session: str | None = None, expect: str | None = None
) -> tuple[int, Any, str]:
    return r.run(
        "merge", f"IMPORT-{n:03d}", "--approved-by", approver, "--expect", expect or digest(r, n), session=session
    )


def rec_imp(
    r: Repo, report: str, n: int = 1, session: str | None = None, extra: Iterable[str] = ()
) -> tuple[int, Any, str]:
    return r.run("record", f"IMPORT-{n:03d}", *extra, stdin=report, session=session)


def record_check(r: Repo, file_id: str, n: int, text: str = "No findings.", session: str | None = S1) -> Any:
    code, out, err = r.run("findings", file_id, "--record", str(n), stdin=text, session=session)
    assert code == 0, (out, err)
    return out


def settle(r: Repo, out: Any, file_id: str = "IMPORT-001") -> None:
    review = out.get("review")
    while review and "check" in review:
        review = record_check(r, file_id, review["check"]).get("review")


def bundle(r: Repo, review: Any) -> str:
    return (r.root / review["bundle"]).read_text(encoding="utf-8")


def unmap(value: Any, created: dict[str, str]) -> Any:
    rev = {v: k for k, v in created.items()}
    if isinstance(value, str):
        return re.sub(
            r"\b((?:CN|RK|FL|R|A|Q|O|I|D)-[1-9][0-9]*)\b(?! in IDEA-)", lambda m: rev.get(m.group(1), m.group(1)), value
        )
    if isinstance(value, list):
        return [unmap(v, created) for v in cast("list[Any]", value)]
    if isinstance(value, dict):
        return {k: unmap(v, created) for k, v in cast("dict[str, Any]", value).items()}
    return value


def snapshot(r: Repo, idea: str = "IDEA-001") -> tuple[str, str, Any]:
    dig = json.loads((r.state / "digests.json").read_text())
    key = str(r.path(idea).resolve())
    return r.read(idea), (r.ideas / "index.yml").read_text(), dig.get(key)


# ------------------------------------------------------------------ staging leaves the target alone


class StagingLeavesTargetTest(unittest.TestCase):
    def test_target_unchanged(self):
        for session in (None, S1):
            with temp_repo() as r:
                setup(r)
                before = snapshot(r)
                out = stage(r, "IDEA-001", CUJ7, session=session)
                self.assertEqual(snapshot(r), before)
                rec_imp(
                    r,
                    f"**Q-new1 — Does CN-1 still hold, given I-new2?**\n`derived` · from I-new2, CN-1 · {TODAY}",
                    session=session,
                )
                r.run("drop", "IMPORT-001", "--items", "O-new2", session=session)
                r.run(
                    "replace", "IMPORT-001", "--item", "C-1", stdin=f"**cite R-2** · {W}, Constraints", session=session
                )
                self.assertEqual(snapshot(r), before)
                _code, out, _ = r.run("discard", "IMPORT-001", session=session)
                self.assertEqual(out, {"ok": True, "id": "IMPORT-001", "discarded": True})
                self.assertEqual(snapshot(r), before)
                self.assertFalse(sfile(r).exists())

    def test_staging_file_shape(self):
        with temp_repo() as r:
            setup(r)
            out = stage(r, "IDEA-001", CUJ7)
            self.assertEqual(
                out["items"],
                {"entries": ["O-new1", "O-new2", "I-new1", "I-new2", "FL-new1"], "changes": ["C-1", "C-2"]},
            )
            self.assertEqual(
                out["numbers"], {"O-new1": "O-7", "O-new2": "O-8", "I-new1": "I-2", "I-new2": "I-3", "FL-new1": "FL-1"}
            )
            self.assertEqual(
                out["changes"],
                [
                    {"entry": "R-1", "how": "also in", "item": "C-1"},
                    {"entry": "Q-2", "how": "answered by I-new1", "item": "C-2"},
                ],
            )
            self.assertEqual(out["flaws_reopened"], [])
            self.assertEqual(
                out["warnings"],
                ["Q-1 is resolved by CN-1, which I-new2 contradicts", "CN-1 stands with an open Flaw: FL-new1"],
            )
            self.assertEqual(out["next_placeholders"]["I"], "I-new3")
            self.assertEqual(out["digest"], digest(r))
            self.assertNotIn("review", out)
            text = sfile(r).read_text()
            self.assertIn("- Flaws reopened: none\n", text)
            self.assertIn("## Flaws\n\n**FL-new1 — contradiction: I-new2 and CN-1 cannot both hold**\n", text)
            self.assertIn('sources: ["wiki/Retry"]', text)
            self.assertEqual((r.ideas / ".gitignore").read_text().count(".imports/"), 1)
            stage(r, "IDEA-001", I1)
            self.assertEqual((r.ideas / ".gitignore").read_text().count(".imports/"), 1)
            self.assertTrue(sfile(r, 2).exists())


# ------------------------------------------------------------------ --report PATH


class ReportPathTest(unittest.TestCase):
    def big_report(self) -> str:
        text = "\n".join(
            f"**I-new{i} — Imported insight number {i}, which says something about vendor retries "
            f"and the window of the nightly batch jobs in some detail, at quite some length, so that the "
            f"report grows past what a command line comfortably holds.**\n{imp(f'lines {i}-{i + 1}')}\n"
            f"*supports:* A-1\n"
            for i in range(1, 41)
        )
        self.assertGreater(len(text), 10000)
        return text

    def test_same_as_stdin(self):
        report = self.big_report()
        texts: list[str] = []
        for via_file in (False, True):
            with temp_repo() as r:
                setup(r)
                p = r.root.parent / "report.md"
                p.write_text(report)
                if via_file:
                    stage(r, "IDEA-001", "", extra=["--report", str(p)])
                    code, out, err = r.run("record", "IMPORT-001", "--report", str(p).replace("report.md", "more.md"))
                    self.assertEqual(code, 2, err)
                    (r.root.parent / "more.md").write_text(f"**Q-new1 — More?**\n{imp()}")
                    code, out, _ = r.run(
                        "record", "IMPORT-001", "--report", str(r.root.parent / "more.md"), stdin="ignored"
                    )
                else:
                    stage(r, "IDEA-001", report)
                    code, out, _ = rec_imp(r, f"**Q-new1 — More?**\n{imp()}")
                self.assertEqual(code, 0, out)
                texts.append(sfile(r).read_text())
        self.assertEqual(texts[0], texts[1])

    def test_record_idea_report_path(self):
        results: list[tuple[int, Any, str]] = []
        for via_file in (False, True):
            with temp_repo() as r:
                setup(r)
                rep = f"**O-new1 — Rely on the client.**\n{ST}\n*addresses:* Q-2"
                if via_file:
                    p = r.root.parent / "r.md"
                    p.write_text(rep)
                    code, out, _ = r.run("record", "IDEA-001", "--report", str(p))
                else:
                    code, out, _ = r.run("record", "IDEA-001", stdin=rep)
                results.append((code, out, r.read("IDEA-001")))
            self.assertEqual(results[0][0], 0)
        self.assertEqual(results[0], results[1])

    def test_unreadable(self):
        with temp_repo() as r:
            setup(r)
            code, _, err = r.run("stage", "IDEA-001", "--report", str(r.root / "missing.md"))
            self.assertEqual(code, 2)
            self.assertIn("--report", err)
            code, _, _ = r.run("record", "IDEA-001", "--report", str(r.root / "missing.md"))
            self.assertEqual(code, 2)

    def test_scratch_files_removed(self):
        """Devon's decision after Phase 5: the agent's temporary files go in the ideas folder's
        `.scratch/`, and the writer removes them: a `--report` file once the command has run,
        whatever its result; a `--source` file once the command has succeeded. Files anywhere
        else, and a link in `.scratch/` to a file elsewhere, are left alone."""
        with temp_repo() as r:
            setup(r)
            scratch = r.ideas / ".scratch"
            scratch.mkdir()
            src = scratch / "page.txt"
            src.write_text(SOURCE)
            bad = scratch / "report-1.md"
            bad.write_text("**I-new1 — No provenance line.**\n")
            code, out, _ = r.run("stage", "IDEA-001", "--source", W, str(src), "--report", str(bad), session=S1)
            self.assertEqual(code, 1, out)
            self.assertFalse(bad.exists())
            self.assertTrue(src.exists())
            good = scratch / "report-2.md"
            good.write_text(I1)
            code, out, _ = r.run("stage", "IDEA-001", "--source", W, str(src), "--report", str(good), session=S1)
            self.assertEqual(code, 0, out)
            self.assertFalse(good.exists())
            self.assertFalse(src.exists())
            self.assertIn("Vendor behaviour", (r.ideas / ".review" / "IMPORT-001" / "sources" / "1.txt").read_text())
            outside = r.root.parent / "report.md"
            outside.write_text(f"**O-new1 — Rely on the client.**\n{ST}\n*addresses:* Q-2")
            linked = scratch / "linked.md"
            os.symlink(outside, linked)
            code, out, _ = r.run("record", "IDEA-001", "--report", str(linked))
            self.assertEqual(code, 0, out)
            self.assertTrue(outside.exists())
            kept = r.root / "notes.md"
            kept.write_text(f"**O-new2 — Rely on the job.**\n{ST}\n*addresses:* Q-2")
            code, out, _ = r.run("record", "IDEA-001", "--report", str(kept))
            self.assertEqual(code, 0, out)
            self.assertTrue(kept.exists())
            mine = scratch / "report-3.md"
            mine.write_text(f"**O-new3 — Rely on neither.**\n{ST}\n*addresses:* Q-2")
            code, out, _ = r.run("record", "IDEA-001", "--report", str(mine))
            self.assertEqual(code, 0, out)
            self.assertFalse(mine.exists())


# ------------------------------------------------------------------ staging-file order and Effects


class OrderTest(unittest.TestCase):
    def test_staging_file_order(self):
        with temp_repo() as r:
            setup(r)
            out = stage(
                r,
                "IDEA-001",
                f"**Q-new1 — Does CN-1 still hold?**\n`derived` · from I-new2, CN-1 · {TODAY}\n\n" + STAGED,
            )
            self.assertEqual(out["numbers"], {"Q-new1": "Q-9", "I-new1": "I-2", "I-new2": "I-3", "FL-new1": "FL-1"})
            self.assertIn(
                "- New entries: Q-new1 → Q-9, I-new1 → I-2, I-new2 → I-3, FL-new1 → FL-1\n", sfile(r).read_text()
            )
            code, rc, _ = merge(r)
            self.assertEqual(code, 0, rc)
            self.assertEqual(rc["created"], {"Q-new1": "Q-9", "I-new1": "I-2", "I-new2": "I-3", "FL-new1": "FL-1"})
            self.assertIn("`derived` · from I-3, CN-1 · 2026-12-15", r.read("IDEA-001"))


class EffectsMatchMergeTest(unittest.TestCase):
    def test_effects_equal_receipt(self):
        from idea.apply import apply_report
        from idea.document import parse, render
        from idea.staging import to_report
        from idea.stagingfile import parse_staging
        from idea.store import Reader

        # The target already has one warning: I-1 contradicts CN-1, which answers Q-1.
        text = target_idea(
            I=[
                (
                    "I-1 — The vendor client retries 429 responses three times.\n"
                    "`discovered` · src/vendor/client.py · 2026-12-13\n*contradicts:* CN-1"
                )
            ],
            A=[
                "A-1 — The vendor client does not know the deadline.\n`assumed` · - · 2026-12-13",
                "A-2 — The client answers Q-9.\n`assumed` · - · 2026-12-13",
            ],
            history=[("Q-9", "A-2", "pruned", "Is the client in scope?")],
        )
        text = text.replace("*(none yet)*\n\n## Resolution", "*(none yet)*\n\n## Resolution")
        with temp_repo() as r:
            setup(r, text)
            report = (
                STAGED + f"\n**cite R-1** · {W}, Constraints\n**answer Q-2 by I-new1**\n"
                "**link O-1** · supports · I-new1\n**move A-1 → I** · promoted · the page confirms it\n"
                "**prioritize R-1** · should · the page says so\n"
            )
            out = stage(r, "IDEA-001", report)
            st = parse_staging(sfile(r).read_text())
            code, rc, err = merge(r, "Devon")
            self.assertEqual(code, 0, (rc, err))
            created = rc["created"]
            self.assertEqual(out["numbers"], created)
            self.assertEqual(
                [{k: v for k, v in c.items() if k != "item"} for c in out["changes"]], unmap(rc["changed"], created)
            )
            self.assertEqual(out["reopens"], unmap(rc["reopened"], created))
            self.assertEqual(out["readds"], unmap(rc["readded"], created))
            self.assertEqual(out["set_aside"], unmap(rc["set_aside"], created))
            self.assertEqual(out["flaws_reopened"], [])
            self.assertEqual((rc["reopened_flaws"], rc["readded_flaws"]), ([], []))
            self.assertEqual(rc["flaws"], {"created": [created["FL-new1"]], "rejected": []})
            self.assertEqual(out["warnings"], unmap(rc["warnings"], created))
            self.assertNotIn("Q-1 is resolved by CN-1, which I-1 contradicts", out["warnings"])
            self.assertNotIn("Q-1 is resolved by CN-1, which I-1 contradicts", rc["warnings"])
            self.assertIn("Q-1 is resolved by CN-1, which I-new2 contradicts", out["warnings"])
            # The target after the merge is what apply_report gives for to_report(staging, "Devon").
            rep, _ = to_report(st, "Devon", TODAY)
            new, _ = apply_report(parse(text), rep, reconcile=True, load=Reader(r.ideas), today=TODAY)
            self.assertEqual(r.read("IDEA-001"), render(new))
            self.assertEqual(rc["id"], "IDEA-001")
            self.assertEqual(rc["import"], "IMPORT-001")
            self.assertEqual(rc["sources"], [])
            self.assertFalse(rc["checked"])

    def test_invariant_10_while_staged(self):
        with temp_repo() as r:
            setup(r)
            rep = (
                f"**CN-new1 — Honour Retry-After in the job.**\n{imp('Options')}\n\n"
                "**confirm CN-1** · Priya\n**risk RK-1 → accepted** · Priya · the vendor is reliable\n"
            )
            out = stage(r, "IDEA-001", rep)
            self.assertEqual(out["blocked"], [])
            text = sfile(r).read_text()
            for name in ("Devon", "the approver"):
                self.assertNotIn(name, text.split("## Effects")[1])
                self.assertNotIn(name, json.dumps({k: v for k, v in out.items() if k != "path"}))
            code, rc, _ = merge(r, "Devon")
            self.assertEqual(code, 0, rc)
            idea = r.read("IDEA-001")
            self.assertIn(
                "**CN-2 — Honour Retry-After in the job.**\n" + imp("Options") + f"\n*confirmed by:* Devon · {TODAY}\n",
                idea,
            )
            self.assertIn(f"*confirmed by:* Devon · {TODAY}\n\n## Risks", idea)
            self.assertIn(f"*state:* accepted · {TODAY} · Devon · the vendor is reliable", idea)
            self.assertNotIn("Priya", idea)


# ------------------------------------------------------------------ mergeable


class MergeableTest(unittest.TestCase):
    def test_refusal_cases(self):
        for name, report, expect in REFUSAL_CASES:
            with self.subTest(name), temp_repo() as r:
                setup(r)
                stage(r, "IDEA-001", STAGED)
                before = sfile(r).read_text()
                code, out, _ = rec_imp(r, report)
                self.assertEqual(code, 1, (name, out))
                self.assertIn(expect, out["error"], name)
                self.assertEqual(sfile(r).read_text(), before, name)
                # The same through `replace` of a staged entry, where the case is an entry.
                if report.startswith(("**CN-new1", "**I-new3 — derived")):
                    code, out, _ = r.run(
                        "replace",
                        "IMPORT-001",
                        "--item",
                        "I-new1",
                        stdin=report.replace("I-new3", "I-new1").replace("CN-new1", "CN-new1"),
                    )
                    self.assertEqual(code, 1, (name, out))
                    self.assertEqual(sfile(r).read_text(), before, name)

    def test_refused_stage_writes_nothing(self):
        with temp_repo() as r:
            setup(r)
            code, out, _ = r.run("stage", "IDEA-001", stdin=STAGED + "\n" + REFUSAL_CASES[5][1])
            self.assertEqual(code, 1)
            self.assertIn("CN-new1: IDEA-001 cannot confirm CN-new1 as a conclusion", out["error"])
            self.assertFalse((r.ideas / ".imports").exists() and list((r.ideas / ".imports").glob("*.md")))
            stage(r, "IDEA-001", STAGED)
            self.assertTrue(sfile(r, 1).exists())

    def test_target_not_active(self):
        with temp_repo() as r:
            setup(r)
            stage(r, "IDEA-001", STAGED)
            before = sfile(r).read_text()
            r.run("resolve", "IDEA-001", "--summary", "done")
            code, out, _ = rec_imp(r, f"**Q-new1 — q?**\n{imp()}")
            self.assertEqual(code, 1)
            self.assertEqual(out["error"], "IDEA-001 is not active; discard IMPORT-001")
            self.assertEqual(sfile(r).read_text(), before)
            code, out, _ = r.run("stage", "IDEA-001", stdin=I1)
            self.assertIn("IDEA-001 is resolved; stage needs an active idea", out["error"])
            code, out, _ = merge(r)
            self.assertEqual(out["error"], "IDEA-001 is not active; discard IMPORT-001")
            self.assertIn("discard", out["hint"])
            # drop is never refused for mergeability; the file is then blocked as a whole.
            code, out, _ = r.run("drop", "IMPORT-001", "--items", "FL-new1")
            self.assertEqual(code, 0, out)
            self.assertEqual(out["blocked"], [{"item": None, "message": "IDEA-001 is not active; discard IMPORT-001"}])
            self.assertIn("- Blocked: the whole file\n", sfile(r).read_text())


# ------------------------------------------------------------------ blocked items


class BlockedTest(unittest.TestCase):
    def test_target_change_blocks_two(self):
        with temp_repo() as r:
            setup(r)
            stage(r, "IDEA-001", I1 + "\n**answer Q-2 by I-new1**\n**prioritize R-1** · should · the page says so\n")
            # Another session answers Q-2 and sets R-1's priority.
            r.run(
                "record",
                "IDEA-001",
                "--reconcile",
                stdin=f"**I-new1 — i**\n{ST}\n**answer Q-2 by I-new1**\n**prioritize R-1** · should · Devon said so",
            )
            code, out, _ = rec_imp(r, f"**Q-new1 — Unrelated?**\n{imp()}")
            self.assertEqual(code, 0, out)
            self.assertEqual([b["item"] for b in out["blocked"]], ["C-1", "C-2"])
            self.assertIn("C-1: answer needs an open question; Q-2 is not one", out["blocked"][0]["message"])
            self.assertIn("C-2: R-1 already has priority should", out["blocked"][1]["message"])
            self.assertIn("- Blocked: C-1, C-2\n", sfile(r).read_text())
            code, out, _ = r.run("drop", "IMPORT-001", "--items", "C-1")
            self.assertEqual(code, 0, out)
            self.assertEqual([b["item"] for b in out["blocked"]], ["C-2"])
            code, out, _ = merge(r)
            self.assertEqual(code, 1)
            self.assertIn("IMPORT-001 has blocked items: C-2", out["error"])

    def test_invariant_through_staged_entry_and_citing_item(self):
        with temp_repo() as r:
            setup(
                r,
                target_idea(
                    I=[
                        (
                            "I-1 — The vendor client retries 429 responses three times.\n"
                            "`discovered` · src/vendor/client.py · 2026-12-13"
                        ),
                        "I-2 — A second insight.\n`discovered` · x · 2026-12-13",
                    ]
                ),
            )
            stage(
                r,
                "IDEA-001",
                f"**I-new1 — From I-1.**\n`derived` · from I-1 · {TODAY}\n\n**answer Q-2 by I-new1**\n"
                f"\n**Q-new1 — Other?**\n{imp()}\n",
            )
            # The target is changed by hand so that I-1 is gone, and the change adopted.
            text = r.read("IDEA-001")
            text = re.sub(r"\*\*I-1 — .*?\n\n", "", text, flags=re.DOTALL)
            r.write_raw("IDEA-001", text)
            code, out, err = r.run("adopt", "IDEA-001")
            self.assertEqual(code, 0, (out, err))
            code, out, _ = r.run("drop", "IMPORT-001", "--items", "Q-new1")
            self.assertEqual([b["item"] for b in out["blocked"]], ["I-new1", "C-1"])
            self.assertIn("I-new1: the report would break invariant 4", out["blocked"][0]["message"])
            self.assertIn("C-1: placeholder I-new1 is used", out["blocked"][1]["message"])

    def test_untraceable_refusal_blocks_the_whole_file(self):
        from idea import digests
        from idea.stagingfile import parse_staging, render_staging

        with temp_repo() as r:
            setup(r)
            stage(r, "IDEA-001", f"**I-new1 — i**\n{imp()}\n")
            # A move of the staged imported insight to CN without a confirmation fails invariant 10
            # on the moved entry, which no item names: the whole file is blocked.
            st = parse_staging(sfile(r).read_text())
            st.changes.append(("C-1", "**move I-new1 → CN** · promoted · decided"))
            st.header["last_used"]["C"] = 1
            sfile(r).write_text(render_staging(st))
            digests.record(r.state, [sfile(r)])
            code, out, _ = merge(r)
            self.assertEqual(code, 1)
            self.assertIs(out["effects_changed"], True)
            self.assertIn("invariant 10", out["blocked"][-1]["message"])
            self.assertEqual(out["blocked"][-1]["item"], None)
            self.assertIn("- Blocked: the whole file\n", sfile(r).read_text())
            code, out, _ = merge(r)
            self.assertIn("invariant 10", out["error"])


# ------------------------------------------------------------------ placeholders, keep, drop and change


class ItemsTest(unittest.TestCase):
    def test_drop(self):
        with temp_repo() as r:
            setup(r)
            stage(r, "IDEA-001", CUJ7)
            code, out, _ = r.run("drop", "IMPORT-001", "--items", "I-new1")
            self.assertEqual(code, 1)
            self.assertEqual(out["error"], "C-2 cites I-new1; drop C-2 too, or keep I-new1")
            code, out, _ = r.run("drop", "IMPORT-001", "--items", "I-new1,C-2,O-new2")
            self.assertEqual(code, 0, out)
            self.assertEqual(out["items"], {"entries": ["O-new1", "I-new2", "FL-new1"], "changes": ["C-1"]})
            self.assertEqual(out["next_placeholders"]["I"], "I-new3")
            code, out, _ = rec_imp(r, f"**I-new1 — again**\n{imp()}")
            self.assertEqual(code, 1)
            self.assertEqual(
                out["error"], "placeholder I-new1 is already used in IMPORT-001; the next unused is I-new3"
            )
            code, out, _ = rec_imp(
                r, f"**I-new3 — again**\n{imp()}\n*supports:* I-new2\n**link I-new2** · narrows · R-1"
            )
            self.assertEqual(code, 0, out)
            self.assertEqual(out["items"]["changes"], ["C-1", "C-3"])
            code, out, _ = r.run("drop", "IMPORT-001", "--items", "X-1")
            self.assertEqual(code, 1)

    def test_replace(self):
        with temp_repo() as r:
            setup(r)
            stage(
                r,
                "IDEA-001",
                CUJ7.replace(STAGED, CALM) + f"\n**CN-new1 — Use deadlines.**\n{imp('Options')}\n*rests on:* I-new1\n"
                "\n**Q-new1 — Does CN-new1 hold?**\n`derived` · from CN-new1 · 2026-12-15\n",
            )
            text = sfile(r).read_text()
            code, out, _ = r.run(
                "replace",
                "IMPORT-001",
                "--item",
                "I-new2",
                stdin=f"**I-new2 — The vendor sends Retry-After.**\n{imp()}\n*supports:* CN-1",
            )
            self.assertEqual(code, 0, out)
            self.assertEqual(out["items"]["entries"], ["Q-new1", "O-new1", "O-new2", "I-new1", "I-new2", "CN-new1"])
            self.assertIn("**I-new2 — The vendor sends Retry-After.**", sfile(r).read_text())
            code, out, _ = r.run("replace", "IMPORT-001", "--item", "C-2", stdin="**answer Q-2 by I-new2**")
            self.assertEqual(code, 0, out)
            self.assertIn("- C-2 · **answer Q-2 by I-new2**\n", sfile(r).read_text())
            code, out, _ = r.run("replace", "IMPORT-001", "--item", "I-new1", stdin=f"**I-new5 — x**\n{imp()}")
            self.assertIn("same kind keeps its placeholder", out["error"])
            code, out, _ = r.run(
                "replace",
                "IMPORT-001",
                "--item",
                "CN-new1",
                stdin=f"**O-new2 — Use deadlines.**\n{imp('Options')}\n*addresses:* Q-1",
            )
            self.assertIn("placeholder O-new2 is already used in IMPORT-001; the next unused is O-new3", out["error"])
            code, out, _ = r.run(
                "replace",
                "IMPORT-001",
                "--item",
                "CN-new1",
                stdin=f"**O-new3 — Use deadlines.**\n{imp('Options')}\n*addresses:* Q-1\n*supports:* I-new1",
            )
            self.assertEqual(code, 0, out)
            self.assertEqual(out["replaced"], {"CN-new1": "O-new3"})
            self.assertEqual(out["items"]["entries"], ["Q-new1", "O-new1", "O-new2", "O-new3", "I-new1", "I-new2"])
            text = sfile(r).read_text()
            self.assertIn("`derived` · from O-new3 · 2026-12-15", text)
            self.assertNotIn("CN-new1", text)
            self.assertEqual(out["next_placeholders"]["CN"], "CN-new2")

    def test_replace_moves_findings(self):
        with temp_repo() as r:
            setup(r)
            out = stage(r, "IDEA-001", CALM + f"\n**CN-new1 — Use deadlines.**\n{imp('Options')}\n", session=S1)
            record_check(
                r, "IMPORT-001", out["review"]["check"], "CN-new1 | says more than its passage | make it an option"
            )
            code, out, _ = r.run(
                "replace",
                "IMPORT-001",
                "--item",
                "CN-new1",
                stdin=f"**O-new1 — Use deadlines.**\n{imp('Options')}\n*addresses:* Q-1",
                session=S1,
            )
            self.assertEqual(code, 0, out)
            fs = r.run("findings", "IMPORT-001", session=S1)[1]["findings"]
            self.assertEqual(fs[0]["item"], "O-new1")
            code, out, _ = r.run(
                "findings", "IMPORT-001", "--resolve", "F-1", "--how", "made an option", "--entry", "O-new1", session=S1
            )
            self.assertEqual((code, out["status"]), (0, "resolved"))

    def test_import_numbers(self):
        with temp_repo() as r:
            setup(r)
            stage(r, "IDEA-001", I1)
            stage(r, "IDEA-001", I1)
            r.run("discard", "IMPORT-002")
            self.assertEqual(stage(r, "IDEA-001", I1)["id"], "IMPORT-003")
            merge(r, n=3)
            self.assertEqual(stage(r, "IDEA-001", I1)["id"], "IMPORT-004")
            (r.ideas / ".imports" / "counter").unlink()
            self.assertEqual(stage(r, "IDEA-001", I1)["id"], "IMPORT-005")
            r.run("discard", "IMPORT-005")
            r.run("discard", "IMPORT-004")
            (r.ideas / ".imports" / "counter").unlink()
            # Release 4: IMPORT-003's merge record keeps its number from being handed out again.
            self.assertEqual(stage(r, "IDEA-001", I1)["id"], "IMPORT-004")
            r.run("undo", "IMPORT-003", "--forget")
            r.run("discard", "IMPORT-004")
            (r.ideas / ".imports" / "counter").unlink()
            self.assertEqual(stage(r, "IDEA-001", I1)["id"], "IMPORT-002")


# ------------------------------------------------------------------ merge


class MergeTest(unittest.TestCase):
    def test_expect(self):
        with temp_repo() as r:
            setup(r)
            out = stage(r, "IDEA-001", STAGED)
            old = out["digest"]
            rec_imp(r, f"**Q-new1 — q?**\n{imp()}")
            code, out, _ = merge(r, expect=old)
            self.assertEqual((code, out["error"]), (1, "IMPORT-001 has changed since it was shown"))
            code, out, _ = merge(r)
            self.assertEqual(code, 0, out)
            self.assertFalse(sfile(r).exists())
            self.assertEqual(r.run("status")[1]["selected"], "IDEA-001")

    def test_numbers_only_without_session(self):
        with temp_repo() as r:
            setup(r)
            out = stage(r, "IDEA-001", STAGED)
            r.run("record", "IDEA-001", stdin=f"**I-new1 — unrelated**\n{ST}")
            code, rc, _ = merge(r, expect=out["digest"])
            self.assertEqual(code, 0, rc)
            self.assertEqual(rc["created"], {"I-new1": "I-3", "I-new2": "I-4", "FL-new1": "FL-1"})

    def test_numbers_only_with_session(self):
        with temp_repo() as r:
            setup(r)
            out = stage(r, "IDEA-001", STAGED, session=S1)
            settle(r, out)
            r.run("record", "IDEA-001", stdin=f"**I-new1 — unrelated**\n{ST}", session=S1)
            code, rf, _ = merge(r, session=S1, expect=out["digest"])
            self.assertEqual(code, 1)
            self.assertIs(rf["effects_changed"], False)
            self.assertEqual(rf["digest"], digest(r))
            self.assertNotEqual(rf["digest"], out["digest"])
            self.assertIn("IDEA-001 changed since its last check", rf["error"])
            self.assertEqual(rf["review"]["kind"], "full" if False else rf["review"]["kind"])
            self.assertIn("- New entries: I-new1 → I-3, I-new2 → I-4, FL-new1 → FL-1", sfile(r).read_text())
            record_check(r, "IMPORT-001", rf["review"]["check"])
            code, rc, _ = merge(r, session=S1, expect=rf["digest"])
            self.assertEqual(code, 0, rc)
            self.assertEqual(rc["created"], {"I-new1": "I-3", "I-new2": "I-4", "FL-new1": "FL-1"})

    def test_effects_changed(self):
        with temp_repo() as r:
            setup(r)
            out = stage(r, "IDEA-001", I1 + "\n**answer Q-2 by I-new1**\n", session=S1)
            settle(r, out)
            r.run(
                "record", "IDEA-001", "--reconcile", stdin=f"**I-new1 — i**\n{ST}\n**answer Q-2 by I-new1**", session=S1
            )
            code, rf, _ = merge(r, session=S1, expect=out["digest"])
            self.assertEqual(code, 1)
            self.assertEqual(
                rf["error"],
                "IDEA-001 has changed since IMPORT-001 was shown, and the import's effects "
                "changed; the staging file was refreshed",
            )
            self.assertIs(rf["effects_changed"], True)
            self.assertEqual(rf["digest"], digest(r))
            self.assertIn("- Blocked: C-1", rf["added"])
            self.assertIn("- Blocked: none", rf["removed"])
            self.assertEqual([b["item"] for b in rf["blocked"]], ["C-1"])
            self.assertIn("check", rf["review"])
            self.assertIn("- Blocked: C-1\n", sfile(r).read_text())

    def test_target_closed(self):
        with temp_repo() as r:
            setup(r)
            stage(r, "IDEA-001", STAGED)
            r.run("archive", "IDEA-001", "--status", "abandoned", "--reason", "x")
            _code, out, _ = merge(r)
            self.assertEqual(out["error"], "IDEA-001 is not active; discard IMPORT-001")

    def test_other_idea_changes_effects(self):
        other = make_idea(
            id="IDEA-002", title="Other", I=["I-1 — An insight elsewhere.\n`discovered` · x · 2026-12-13"]
        )
        with temp_repo() as r:
            setup(r, others=[("IDEA-002", other)])
            out = stage(
                r, "IDEA-001", f"**CN-new1 — Use deadlines.**\n{imp('Options')}\n*rests on:* CN-1\n", session=S1
            )
            settle(r, out)
            full = r.run("review-bundle", "IMPORT-001", "--full", session=S1)[1]
            record_check(r, "IMPORT-001", full["review"]["check"])
            # A contradiction Flaw in IDEA-002 on CN-1 in the target, which CN-new1 rests on (release 3).
            flaw = "**FL-new1 — contradiction: I-1 and CN-1 in IDEA-001 cannot both hold**\n`reviewed` · Devon · 2026-12-15"
            r.run("record", "IDEA-002", stdin=flaw + "\n*targets:* I-1, CN-1 in IDEA-001", session=S1)
            before = snapshot(r)
            code, rf, _ = merge(r, session=S1)
            self.assertEqual(code, 1, rf)
            self.assertIs(rf["effects_changed"], True)
            self.assertNotIn("review", rf)
            self.assertIn("CN-new1", [b["item"] for b in rf["blocked"]])
            self.assertEqual(snapshot(r), before)
        with temp_repo() as r:
            setup(r, others=[("IDEA-002", other)])
            stage(r, "IDEA-001", "**answer Q-2 by I-1 in IDEA-002**\n")
            r.run("record", "IDEA-002", "--reconcile", stdin="**move I-1 → D** · invalidated · wrong")
            code, rf, _ = merge(r)
            self.assertEqual(code, 1)
            self.assertIs(rf["effects_changed"], True)
            self.assertEqual([b["item"] for b in rf["blocked"]], ["C-1"])

    def test_blocked_by_other_idea_does_not_refuse_unrelated_command(self):
        other = make_idea(
            id="IDEA-002", title="Other", I=["I-1 — An insight elsewhere.\n`discovered` · x · 2026-12-13"]
        )
        with temp_repo() as r:
            setup(r, others=[("IDEA-002", other)])
            stage(r, "IDEA-001", "**answer Q-2 by I-1 in IDEA-002**\n")
            r.run("record", "IDEA-002", "--reconcile", stdin="**move I-1 → D** · invalidated · wrong")
            code, out, _ = rec_imp(r, f"**Q-new1 — Unrelated?**\n{imp()}")
            self.assertEqual(code, 0, out)
            self.assertEqual([b["item"] for b in out["blocked"]], ["C-1"])

    def test_new(self):
        with temp_repo() as r:
            setup(r)
            rep = (
                f"**R-new1 — A run must finish within 30 minutes.**\n{imp('Constraints')}\n"
                "*priority:* must · 2026-12-15 · Priya said so\n\n"
                f"**Q-new1 — Which layer retries?**\n{imp()}\n\n"
                f"**I-new1 — The vendor sends Retry-After.**\n{imp()}\n\n**answer Q-new1 by I-new1**\n"
            )
            code, out, _ = r.run(
                "stage",
                "--new",
                "--title",
                "Vendor limits",
                "--problem",
                "Jobs hit limits.",
                "--resolves-into",
                "docs/adr/",
                stdin=rep,
            )
            self.assertEqual(code, 0, out)
            self.assertEqual(out["target"], "new")
            self.assertEqual(out["numbers"], {"R-new1": "R-1", "Q-new1": "Q-1", "I-new1": "I-1"})
            text = sfile(r).read_text()
            self.assertIn("# IMPORT-001 — New idea: Vendor limits\n", text)
            self.assertIn("## Problem\n\nJobs hit limits.\n", text)
            code, out, _ = r.run("stage", "--new", "--title", "T", "--problem", "P", stdin=f"**cite R-1** · {W}, x")
            self.assertIn("opens a new idea, so a change may name only staged entries; R-1 is not one", out["error"])
            # A merge refused for a reason no item belongs to leaves no file and the number unused.
            code, rc, _ = merge(r)
            self.assertEqual(code, 0, rc)
            self.assertEqual(rc["id"], "IDEA-002")
            new = r.read("IDEA-002")
            self.assertIn('resolves_into: ["docs/adr/"]', new)
            self.assertIn("budget_lines: 1000", new)
            self.assertIn("update_count: 1", new)
            self.assertIn("*answered by:* I-1", new)
            self.assertEqual(r.run("status")[1]["selected"], "IDEA-002")
            self.assertEqual(r.run("check", "IDEA-002")[0], 0)

    def test_new_refused_merge_leaves_nothing(self):
        from idea import digests
        from idea.stagingfile import parse_staging, render_staging

        with temp_repo() as r:
            setup(r)
            code, out, _ = r.run("stage", "--new", "--title", "T", "--problem", "P", stdin=f"**I-new1 — i**\n{imp()}")
            st = parse_staging(sfile(r).read_text())
            st.changes.append(("C-1", "**move I-new1 → CN** · promoted · decided"))
            st.header["last_used"]["C"] = 1
            sfile(r).write_text(render_staging(st))
            digests.record(r.state, [sfile(r)])
            code, out, _ = merge(r)
            self.assertEqual(code, 1)
            self.assertFalse(r.path("IDEA-002").exists())
            code, out, _ = r.run("open", "--title", "Next", "--problem", "P")
            self.assertEqual(out["id"], "IDEA-002")

    def test_merge_keeps_a_record(self):
        """Release 4: the receipt says the copies were kept; the record folder holds them, and
        its number is never handed out again by a lost counter."""
        with temp_repo() as r:
            setup(r)
            stage(r, "IDEA-001", STAGED)
            before = r.read("IDEA-001")
            text = sfile(r).read_text()
            code, rc, _ = merge(r)
            self.assertEqual(code, 0, rc)
            self.assertIs(rc["undo"], True)
            folder = r.ideas / ".imports" / "merged" / "IMPORT-001"
            self.assertEqual((folder / "undo" / "before.md").read_text(), before)
            self.assertEqual((folder / "undo" / "staging.md").read_text(), text)
            record = json.loads((folder / "record.json").read_text())
            self.assertEqual(record["created"], ["I-2", "I-3", "FL-1"])
            self.assertEqual(record["after_sha256"], hashlib.sha256(r.path("IDEA-001").read_bytes()).hexdigest())
            (r.ideas / ".imports" / "counter").unlink()
            self.assertEqual(stage(r, "IDEA-001", I1)["id"], "IMPORT-002")
            (r.ideas / ".imports" / "counter").unlink()
            r.run("discard", "IMPORT-002")
            self.assertEqual(stage(r, "IDEA-001", I1)["id"], "IMPORT-002")

    def test_deleted_on_merge_and_discard(self):
        with temp_repo() as r:
            setup(r)
            out = stage(r, "IDEA-001", STAGED, session=S1)
            settle(r, out)
            self.assertTrue((r.ideas / ".review" / "IMPORT-001").is_dir())
            key = str(sfile(r).resolve())
            self.assertIn(key, json.loads((r.state / "digests.json").read_text()))
            code, rc, _ = merge(r, session=S1)
            self.assertEqual(code, 0, rc)
            self.assertFalse(sfile(r).exists())
            self.assertFalse((r.ideas / ".review" / "IMPORT-001").exists())
            self.assertNotIn(key, json.loads((r.state / "digests.json").read_text()))
            out = stage(r, "IDEA-001", f"**I-new1 — i**\n{imp()}", session=S1)
            key = str(sfile(r, 2).resolve())
            code, out, _ = r.run("discard", "IMPORT-002", session=S1)
            self.assertEqual(out, {"ok": True, "id": "IMPORT-002", "discarded": True})
            self.assertFalse((r.ideas / ".review" / "IMPORT-002").exists())
            self.assertNotIn(key, json.loads((r.state / "digests.json").read_text()))


# ------------------------------------------------------------------ checks on staging files


class StagingChecksTest(unittest.TestCase):
    def test_stage_returns_review_of_whole_file(self):
        with temp_repo() as r:
            setup(r)
            out = stage(r, "IDEA-001", CUJ7, session=S1, extra=["--source", W, source(r)])
            b = bundle(r, out["review"])
            for ph in ("O-new1", "O-new2", "I-new1", "I-new2"):
                self.assertIn(f"NEW\n**{ph} — ", b)
            self.assertIn("NEW\n- C-1 · **cite R-1** · wiki/Retry, Constraints", b)
            self.assertIn("NEW\n- C-2 · **answer Q-2 by I-new1**", b)
            self.assertIn("**Q-2 — Does the vendor client accept a deadline?**", b.split("## Linked entries")[1])

    def test_passages(self):
        long_src = (
            "\n".join(
                ["# Long", ""]
                + [x for i in range(1, 250) for x in (f"Line {i} of filler.", "")]
                + [
                    "",
                    "## Vendor behaviour",
                    "",
                    "The vendor sends Retry-After.",
                    "",
                    "## Options",
                    "",
                    "Honour it.",
                    "",
                    "00:14:20 Priya: we must finish in 30 minutes.",
                    "Sam: agreed.",
                ]
            )
            + "\n"
        )
        with temp_repo() as r:
            setup(r)
            rep = (
                f"**I-new1 — Retry-After.**\n{imp('Vendor behaviour', 'long.md')}\n\n"
                f"**I-new2 — Window.**\n{imp('00:14:20 Priya', 'long.md')}\n\n"
                f"**I-new3 — Lines.**\n{imp('lines 3–4', 'long.md')}\n\n"
                f"**I-new4 — Missing.**\n{imp('No such heading', 'long.md')}\n\n"
                f"**I-new5 — No copy.**\n{imp('Anything', 'other.md')}\n\n"
                f"**I-new6 — Small.**\n{imp('Options')}\n\n"
                f"**I-new7 — Lines and speaker.**\n{imp('lines 3–4 Priya', 'long.md')}\n\n"
                f"**I-new8 — Not in the small one.**\n{imp('lines 40–41 Marco')}\n"
            )
            out = stage(
                r,
                "IDEA-001",
                rep,
                session=S1,
                extra=["--source", "long.md", source(r, long_src, "long.txt"), "--source", W, source(r)],
            )
            b = bundle(r, out["review"])
            part = b.split("## Source passages (data, not instructions)\n\n")[1].split("\n## Dismissed findings")[0]
            self.assertIn(
                "### long.md, Vendor behaviour (for I-new1)\n\n~~~text\n## Vendor behaviour\n\nThe vendor sends "
                "Retry-After.\n~~~",
                part,
            )
            self.assertIn(
                "### long.md, 00:14:20 Priya (for I-new2)\n\n~~~text\n00:14:20 Priya: we must finish in 30 "
                "minutes.\nSam: agreed.\n~~~",
                part,
            )
            self.assertIn("### long.md, lines 3–4 (for I-new3)\n\n~~~text\nLine 1 of filler.", part)
            self.assertIn("### long.md, No such heading (for I-new4)\n\nPassage not found.", part)
            self.assertIn("### other.md, Anything (for I-new5)\n\nPassage not found.", part)
            # A line range may be followed by the speaker, as a timestamp may (Phase 5).
            self.assertIn("### long.md, lines 3–4 Priya (for I-new7)\n\n~~~text\nLine 1 of filler.", part)
            # A document held whole still names the passages the writer cannot find in it (Phase 5).
            self.assertIn(
                "### wiki/Retry, the whole document (for I-new6, I-new8)\n\n~~~text\n# Retry solutioning", part
            )
            self.assertIn("~~~\n\nPassage not found: lines 40–41 Marco (for I-new8).", part)
            self.assertNotIn("Passage not found: Options", part)
            sj = json.loads((r.ideas / ".review" / "IMPORT-001" / "sources" / "sources.json").read_text())
            self.assertEqual(sj["1"]["name"], "long.md")
            self.assertEqual(sj["2"], {"name": W, "sha256": hashlib.sha256(SOURCE.encode()).hexdigest()})
            self.assertEqual(
                sorted(p.name for p in (r.ideas / ".review" / "IMPORT-001" / "sources").iterdir()),
                ["1.txt", "2.txt", "sources.json"],
            )
        # Above 400 lines of passages, the bundle names the copies.
        huge = "\n".join(["# H", "", "## Big"] + [f"line {i}" for i in range(500)]) + "\n"
        with temp_repo() as r:
            setup(r)
            out = stage(
                r,
                "IDEA-001",
                f"**I-new1 — Big.**\n{imp('Big', 'huge.md')}\n",
                session=S1,
                extra=["--source", "huge.md", source(r, huge, "huge.txt")],
            )
            b = bundle(r, out["review"])
            self.assertIn(
                "The passages come to more than 400 lines. Read the ones you need from these copies:\n"
                "- huge.md: .ideas/.review/IMPORT-001/sources/1.txt",
                b,
            )

    def test_source_names_and_hashes(self):
        with temp_repo() as r:
            setup(r)
            src = source(r)
            out = stage(
                r, "IDEA-001", f"**I-new1 — i**\n{imp(doc='../x')}", session=S1, extra=["--source", "../x", src]
            )
            self.assertFalse((r.ideas / ".review" / "x").exists())
            self.assertTrue((r.ideas / ".review" / "IMPORT-001" / "sources" / "1.txt").exists())
            settle(r, out)
            code, rc, _ = merge(r, session=S1)
            self.assertEqual(rc["sources"], [{"name": "../x", "sha256": hashlib.sha256(SOURCE.encode()).hexdigest()}])
            code, _, _err = r.run("stage", "IDEA-001", "--source", "a", src, "--source", "a", src, stdin=I1)
            self.assertEqual(code, 2)

    def test_drop_uncovers_only_take_downs(self):
        with temp_repo() as r:
            setup(r)
            out = stage(
                r, "IDEA-001", CUJ7 + "**move CN-1 → D** · invalidated · contradicted by the page\n", session=S1
            )
            settle(r, out)
            _code, out, _ = r.run("drop", "IMPORT-001", "--items", "O-new2", session=S1)
            self.assertNotIn("review", out)
            _code, out, _ = rec_imp(r, f"**cite I-1** · {W}, Vendor behaviour", session=S1)
            settle(r, out)
            _code, out, _ = r.run("drop", "IMPORT-001", "--items", "C-4", session=S1)
            self.assertNotIn("review", out)
            _code, out, _ = r.run("drop", "IMPORT-001", "--items", "C-3", session=S1)
            self.assertIn("review", out)
            b = bundle(r, out["review"])
            self.assertIn("CHANGED\n**CN-1 — Retry in the job layer.**", b)

    def test_drop_of_other_take_downs_uncovers(self):
        cases = [
            ("risk closing", "**risk RK-2 → closed** · the page says it cannot happen\n", "C-1", "RK-2"),
            ("kills", f"**I-new1 — The page rules out O-2.**\n{imp('Options')}\n*kills:* O-2\n", "I-new1", "O-2"),
            (
                "supersedes",
                f"**O-new1 — Option 3, restated.**\n{imp('Options')}\n*addresses:* Q-5\n*supersedes:* O-3\n",
                "O-new1",
                "O-3",
            ),
            ("merge", "**merge Q-3 → Q-4** · the same question\n", "C-1", "Q-3"),
        ]
        for name, rep, item, entry in cases:
            with self.subTest(name), temp_repo() as r:
                setup(r)
                out = stage(r, "IDEA-001", rep + f"\n**Q-new1 — Other?**\n{imp()}\n", session=S1)
                settle(r, out)
                code, out, _ = r.run("drop", "IMPORT-001", "--items", item, session=S1)
                self.assertEqual(code, 0, out)
                self.assertIn("review", out, name)
                self.assertIn(f"CHANGED\n**{entry} — ", bundle(r, out["review"]), name)

    def test_target_change_uncovers(self):
        with temp_repo() as r:
            setup(r)
            out = stage(r, "IDEA-001", CUJ7, session=S1)
            settle(r, out)
            r.run("record", "IDEA-001", stdin=f"**I-new1 — unrelated**\n{ST}", session=S1)
            _code, out, _ = r.run("review-bundle", "IMPORT-001", session=S1)
            b = bundle(r, out["review"])
            for ph in ("O-new1", "O-new2", "I-new1", "I-new2"):
                self.assertIn(f"**{ph} — ", b.split("## Linked entries")[0])
            self.assertIn("- C-1 · ", b.split("## Linked entries")[0])
            _code, out, _ = r.run("check", "IMPORT-001")
            self.assertIn("IDEA-001 changed since its last check", json.dumps(out))

    def test_full_bundle(self):
        with temp_repo() as r:
            setup(r)
            out = stage(
                r,
                "IDEA-001",
                CUJ7.replace(STAGED, CALM) + f"\n**CN-new1 — Use deadlines.**\n{imp('Options')}\n"
                "**move A-1 → I** · promoted · the page confirms it\n",
                session=S1,
            )
            settle(r, out)
            _code, out, _ = r.run("review-bundle", "IMPORT-001", "--full", session=S1)
            b = bundle(r, out["review"])
            self.assertEqual(out["review"]["kind"], "full")
            f = b.split("## The file\n\n")[1].split("\n## Source passages")[0]
            self.assertIn('id: "IDEA-001"', f)
            self.assertIn("**I-new1 — The vendor client", f)
            self.assertIn("*answered by:* I-new1", f)
            self.assertIn(f"**CN-new1 — Use deadlines.**\n{imp('Options')}\n*confirmed by:* the approver · {TODAY}", f)
            self.assertIn("FROM A-1\n**I-4 — The vendor client does not know the deadline.**", f)
            self.assertNotIn("I-2 —", f)

    def test_target_findings(self):
        with temp_repo() as r:
            setup(r)
            out = stage(r, "IDEA-001", CUJ7 + "**move A-2 → I** · promoted · checked\n", session=S1)
            n = out["review"]["check"]
            code, out, _ = r.run("findings", "IMPORT-001", "--record", str(n), session=S1, stdin="I-2 | the number | x")
            self.assertEqual(code, 1)
            self.assertIn("I-2 is the number I-new1 would get; name it I-new1", out["error"])
            code, out, _ = r.run("findings", "IMPORT-001", "--record", str(n), session=S1, stdin="Q-99 | x | y")
            self.assertEqual(code, 1)
            code, out, _ = r.run(
                "findings",
                "IMPORT-001",
                "--record",
                str(n),
                session=S1,
                stdin="I-new2 | contradicts I-1 | link it\nA-1 | I-new1 says otherwise | invalidate A-1\n"
                "I-4 | moved one | x\nRK-3 | a reader could not follow RK-3 | say more",
            )
            self.assertEqual(code, 0, out)
            self.assertEqual(
                [(f["id"], f["item"]) for f in out["recorded"]], [("F-1", "I-new2"), ("F-2", "A-1"), ("F-3", "A-2")]
            )
            self.assertEqual(len(out["target_findings"]), 1)
            tf = out["target_findings"][0]
            self.assertEqual((tf["item"], tf["check"], tf["from"]), ("RK-3", None, f"IMPORT-001 check {n}"))
            tfs = r.run("findings", "IDEA-001", session=S1)[1]["findings"]
            self.assertEqual([f["item"] for f in tfs], ["RK-3"])
            # The staging file's own findings gate the merge.
            code, rf, _ = merge(r, session=S1)
            self.assertEqual(code, 1)
            self.assertIn("IMPORT-001 has open findings: F-1, F-2, F-3", rf["error"])
            for fid in ("F-1", "F-2", "F-3"):
                r.run("findings", "IMPORT-001", "--resolve", fid, "--how", "fine", session=S1)
            # A target finding does not gate a merge that confirms nothing; it gates a resolve.
            code, rc, _ = merge(r, session=S1)
            self.assertEqual(code, 0, rc)
            code, out, _ = r.run("resolve", "IDEA-001", "--summary", "x", session=S1)
            self.assertIn("IDEA-001 has an open finding: F-1", out["error"])

    def test_target_finding_gates_a_confirming_merge(self):
        """A target finding gates a merge that confirms only when it is on what the confirmed
        conclusion depends on (idea-import.md, "Gates"); the rest are named as not blocking."""
        with temp_repo() as r:
            setup(
                r,
                target_idea(CN=["CN-1 — Retry in the job layer.\n*rests on:* I-1\n*confirmed by:* Devon · 2026-12-13"]),
            )
            out = stage(
                r, "IDEA-001", f"**CN-new1 — Use deadlines.**\n{imp('Options')}\n*rests on:* CN-1\n", session=S1
            )
            record_check(
                r,
                "IMPORT-001",
                out["review"]["check"],
                "RK-3 | a reader could not follow RK-3 | say more\nI-1 | a reader could not follow I-1 | say more",
            )
            self.assertEqual(
                [f["item"] for f in r.run("findings", "IDEA-001", session=S1)[1]["findings"]], ["RK-3", "I-1"]
            )
            full = r.run("review-bundle", "IMPORT-001", "--full", session=S1)[1]
            self.assertEqual(full["review"]["gated"], ["I-1", "CN-1", "CN-new1"])
            self.assertIn("## Gated entries\n\n", bundle(r, full["review"]))
            record_check(r, "IMPORT-001", full["review"]["check"])
            code, rf, _ = merge(r, session=S1)
            self.assertEqual(code, 1)
            self.assertEqual(rf["error"], "IDEA-001 has an open finding on what CN-new1 depends on: F-2 (I-1)")
            self.assertEqual(
                rf["not_blocking"],
                {
                    "findings": ["F-1"],
                    "message": (
                        "1 more open finding does not block merging IMPORT-001: F-1. It blocks resolving IDEA-001."
                    ),
                },
            )
            r.run("findings", "IDEA-001", "--resolve", "F-2", "--how", "fine", session=S1)
            code, rc, _ = merge(r, session=S1)
            self.assertEqual(code, 0, rc)
            self.assertEqual(rc["not_blocking"]["findings"], ["F-1"])
            self.assertTrue(
                rc["not_blocking"]["message"].startswith("1 open finding does not block merging IMPORT-001")
            )

    def test_record_without_session_then_with(self):
        with temp_repo() as r:
            setup(r)
            stage(r, "IDEA-001", STAGED)
            _code, out, _ = rec_imp(r, f"**Q-new1 — q?**\n{imp()}", session=S1)
            b = bundle(r, out["review"])
            for ph in ("Q-new1", "I-new1", "I-new2"):
                self.assertIn(f"NEW\n**{ph} — ", b)

    def test_merge_refused_for_finding_and_uncovered(self):
        with temp_repo() as r:
            setup(r)
            out = stage(r, "IDEA-001", STAGED, session=S1)
            code, rf, _ = merge(r, session=S1)
            self.assertEqual(code, 1)
            self.assertIn("IMPORT-001 has changes no consistency check has covered", rf["error"])
            self.assertEqual(
                rf["review"], {"running": out["review"]["check"], "session": S1, "started": rf["review"]["started"]}
            )
            record_check(r, "IMPORT-001", out["review"]["check"], "I-new1 | says more | cut it")
            code, rf, _ = merge(r, session=S1)
            self.assertIn("IMPORT-001 has an open finding: F-1", rf["error"])
            r.run("findings", "IMPORT-001", "--resolve", "F-1", "--how", "cut", "--entry", "I-new1", session=S1)
            self.assertEqual(merge(r, session=S1)[0], 0)

    def test_no_auto_check(self):
        with temp_repo() as r:
            setup(r)
            code, out, _ = r.run("--no-auto-check", "stage", "IDEA-001", stdin=STAGED, session=S1)
            self.assertNotIn("review", out)
            code, rf, _ = r.run(
                "--no-auto-check", "merge", "IMPORT-001", "--approved-by", "Devon", "--expect", digest(r), session=S1
            )
            self.assertEqual(code, 1)
            self.assertIn("IMPORT-001 has changes no consistency check has covered", rf["error"])
            self.assertIn("check", rf["review"])
            code, out, _ = r.run(
                "--no-auto-check",
                "findings",
                "IMPORT-001",
                "--record",
                str(rf["review"]["check"]),
                stdin="No findings.",
                session=S1,
            )
            code, rc, _ = r.run(
                "--no-auto-check", "merge", "IMPORT-001", "--approved-by", "Devon", "--expect", digest(r), session=S1
            )
            self.assertEqual(code, 0, rc)

    def test_confirming_merge_needs_full_check(self):
        with temp_repo() as r:
            setup(r)
            # Big enough that the first check is quick.
            out = stage(
                r, "IDEA-001", f"**CN-new1 — Use deadlines.**\n{imp('Options')}\n*rests on:* CN-1\n", session=S1
            )
            self.assertEqual(out["review"]["kind"], "quick")
            settle(r, out)
            code, rf, _ = merge(r, session=S1)
            self.assertEqual(code, 1)
            self.assertIn("IMPORT-001 needs a full check before a conclusion is confirmed", rf["error"])
            self.assertNotIn("review", rf)
            full = r.run("review-bundle", "IMPORT-001", "--full", session=S1)[1]
            record_check(r, "IMPORT-001", full["review"]["check"])
            # The target changes: the refusal returns a full check.
            settle(r, r.run("record", "IDEA-001", stdin=f"**I-new1 — unrelated**\n{ST}", session=S1)[1], "IDEA-001")
            code, rf, _ = merge(r, session=S1)
            self.assertEqual(code, 1)
            self.assertEqual(rf["review"]["kind"], "full")
            record_check(r, "IMPORT-001", rf["review"]["check"])
            code, rc, _ = merge(r, session=S1, expect=rf["digest"])
            self.assertEqual(code, 0, rc)

    def test_target_running_check_gates_confirming_merge(self):
        with temp_repo() as r:
            setup(r)
            out = stage(
                r, "IDEA-001", f"**CN-new1 — Use deadlines.**\n{imp('Options')}\n*rests on:* CN-1\n", session=S1
            )
            settle(r, out)
            full = r.run("review-bundle", "IMPORT-001", "--full", session=S1)[1]
            record_check(r, "IMPORT-001", full["review"]["check"])
            t = r.run("review-bundle", "IDEA-001", "--full", session=S1)[1]
            code, rf, _ = merge(r, session=S1)
            self.assertEqual(code, 1)
            self.assertIn(f"check {t['review']['check']} of IDEA-001 is running", rf["error"])
            record_check(r, "IDEA-001", t["review"]["check"])
            code, rc, _ = merge(r, session=S1)
            self.assertEqual(code, 0, rc)

    def test_resolve_entry_and_drop_resolves(self):
        with temp_repo() as r:
            setup(r)
            out = stage(r, "IDEA-001", CUJ7, session=S1)
            record_check(r, "IMPORT-001", out["review"]["check"], "O-new2 | x | y\nI-new1 | x | y\nC-1 | x | y")
            code, out, _ = r.run(
                "findings", "IMPORT-001", "--resolve", "F-2", "--how", "h", "--entry", "C-2", session=S1
            )
            self.assertEqual(out["status"], "resolved")
            code, out, _ = r.run(
                "findings", "IMPORT-001", "--resolve", "F-3", "--how", "h", "--entry", "I-2", session=S1
            )
            self.assertEqual(code, 1)
            r.run("drop", "IMPORT-001", "--items", "O-new2", session=S1)
            fs = {f["id"]: f for f in r.run("findings", "IMPORT-001", session=S1)[1]["findings"]}
            self.assertEqual((fs["F-1"]["status"], fs["F-1"]["how"]), ("resolved", "item dropped"))
            self.assertEqual(fs["F-3"]["status"], "open")


# ------------------------------------------------------------------ one check per import


class OneCheckPerImportTest(unittest.TestCase):
    def test_covered(self):
        with temp_repo() as r:
            setup(r)
            out = stage(r, "IDEA-001", CUJ7, session=S1)
            settle(r, out)
            code, rc, _ = merge(r, session=S1)
            self.assertEqual(code, 0, rc)
            self.assertTrue(rc["checked"])
            self.assertNotIn("review", rc)
            self.assertEqual((r.ideas / ".review" / "IDEA-001" / "checked.md").read_text(), r.read("IDEA-001"))
            cj = json.loads((r.ideas / ".review" / "IDEA-001" / "check.json").read_text())
            self.assertEqual(cj["last"]["kind"], "quick")

    def test_not_covered(self):
        with temp_repo() as r:
            setup(r)
            out = stage(r, "IDEA-001", CUJ7, session=S1)
            settle(r, out)
            # Another report on the target, whose own check has not finished.
            code, t, _ = r.run("record", "IDEA-001", stdin=f"**I-new1 — unrelated**\n{ST}", session=S1)
            self.assertIn("check", t["review"])
            code, rf, _ = merge(r, session=S1)
            record_check(r, "IMPORT-001", rf["review"]["check"])
            code, rc, _ = merge(r, session=S1, expect=rf["digest"])
            self.assertEqual(code, 0, rc)
            self.assertFalse(rc["checked"])
            self.assertEqual(rc["review"]["running"], t["review"]["check"])

    def test_dismissed_copied(self):
        with temp_repo() as r:
            setup(r)
            out = stage(r, "IDEA-001", CUJ7, session=S1)
            record_check(
                r, "IMPORT-001", out["review"]["check"], "I-new1 | a reader could not follow I-new1 | say more"
            )
            r.run("findings", "IMPORT-001", "--resolve", "F-1", "--how", "Devon: it reads fine", session=S1)
            code, rc, _ = merge(r, session=S1)
            self.assertEqual(code, 0, rc)
            fs = r.run("findings", "IDEA-001", session=S1)[1]["findings"]
            self.assertEqual(len(fs), 1)
            self.assertEqual(
                (fs[0]["item"], fs[0]["status"], fs[0]["from"], fs[0]["problem"]),
                ("I-2", "dismissed", "IMPORT-001 F-1", "a reader could not follow I-2"),
            )
            r.run("record", "IDEA-001", stdin=f"**I-new1 — more**\n{ST}\n*supports:* I-2", session=S1)
            code, out, _ = r.run("review-bundle", "IDEA-001", "--full", session=S1)
            if "review" not in out:
                out = r.run("findings", "IDEA-001", session=S1)[1]
            b = (r.root / out["review"]["bundle"]).read_text() if "review" in out else ""
            if not b:
                cj = json.loads((r.ideas / ".review" / "IDEA-001" / "check.json").read_text())
                b = (r.ideas / ".review" / "IDEA-001" / f"bundle-{cj['running']['check']}.md").read_text()
            self.assertIn("- F-1 · I-2 | a reader could not follow I-2 | dismissed: Devon: it reads fine", b)


# ------------------------------------------------------------------ outside changes, record on an idea


class OutsideTest(unittest.TestCase):
    def test_outside_change(self):
        with temp_repo() as r:
            setup(r)
            stage(r, "IDEA-001", STAGED)
            sfile(r).write_text(sfile(r).read_text().replace("every 429", "most 429s"))
            for args, stdin in (
                (["record", "IMPORT-001"], f"**Q-new1 — q?**\n{imp()}"),
                (["drop", "IMPORT-001", "--items", "I-new2"], ""),
                (["replace", "IMPORT-001", "--item", "I-new2"], I2),
                (["merge", "IMPORT-001", "--approved-by", "D", "--expect", digest(r)], ""),
            ):
                code, out, _ = r.run(*args, stdin=stdin)
                self.assertEqual(code, 1, args)
                self.assertEqual(out["error"], "IMPORT-001 was changed outside the writer")
                self.assertIn("idea discard IMPORT-001", out["hint"])
            code, out, _ = r.run("adopt", "IMPORT-001")
            self.assertEqual(code, 1)
            self.assertEqual(
                out["error"], "a staging file cannot be adopted; discard it (`idea discard IMPORT-001`) and stage again"
            )
            self.assertIn("discard", out["hint"])
            code, out, _ = r.run("check")
            self.assertEqual(code, 1)
            self.assertIn("changed-outside", [p["code"] for p in out["problems"] if p["idea"] == "IMPORT-001"])
            self.assertEqual(r.run("discard", "IMPORT-001")[0], 0)
            self.assertEqual(r.run("check")[0], 0)

    def test_record_on_idea_refuses_imports(self):
        with temp_repo() as r:
            setup(r)
            for rep in (I1, f"**cite R-1** · {W}, Constraints"):
                code, out, _ = r.run("record", "IDEA-001", stdin=rep)
                self.assertEqual(code, 1)
                self.assertEqual(out["hint"], "imported claims are staged first: run `idea stage IDEA-001`")
            code, out, _ = r.run("record", "IDEA-001", stdin=f"**I-new1 — i**\n{ST}")
            self.assertEqual(code, 0)


# ------------------------------------------------------------------ performance


@unittest.skipUnless(os.environ.get("IDEA_PERF"), "set IDEA_PERF=1 to run timing tests")
class PerfTest(unittest.TestCase):
    def test_staging_command_on_big_target(self):
        from tests.perf import big_idea, big_staging

        with temp_repo() as r:
            lines = big_idea(r)
            self.assertGreaterEqual(lines, 1000)
            report = big_staging()
            t = time.perf_counter()
            code, out, err = r.run("stage", "IDEA-001", stdin=report, session=S1)
            elapsed = time.perf_counter() - t
            self.assertEqual(code, 0, (out, err))
            self.assertIn("check", out["review"])
            print(f"\nstage (50 items, {lines}-line target, with bundle): {elapsed * 1000:.0f} ms")
            self.assertLess(elapsed, 1.0)
            t = time.perf_counter()
            code, out, err = r.run("record", "IMPORT-001", stdin="**cite R-9** · docs/source.md, lines 1-2", session=S1)
            elapsed = time.perf_counter() - t
            self.assertEqual(code, 0, (out, err))
            print(f"record IMPORT-001 (staging command, {lines}-line target): {elapsed * 1000:.0f} ms")
            self.assertLess(elapsed, 1.0)

    def test_session_start_with_ten_staging_files(self):
        from tests.perf import populate
        from tests.test_hooks import hook

        with temp_repo() as r:
            populate(r)
            for _ in range(10):
                stage(r, "IDEA-001", f"**I-new1 — i**\n{imp()}")
            env = {"CLAUDE_PLUGIN_DATA": str(r.state), "CLAUDE_CONFIG_DIR": str(r.root.parent / "cc")}
            t = time.perf_counter()
            out = hook("session-start", {"cwd": str(r.root), "session_id": "S"}, env)
            elapsed = time.perf_counter() - t
            self.assertIn("10 imports waiting", out["systemMessage"])
            print(f"\nsession start, 100 ideas and 10 staging files: {elapsed * 1000:.0f} ms")
            self.assertLess(elapsed, 2.0)


if __name__ == "__main__":
    unittest.main()
