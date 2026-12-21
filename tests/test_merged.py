"""Release 4, Phase 2: the merge record and the quick undo (idea-undo-and-reviewers.md, "The
merge record" and "Quick undo"), through `bin/idea`, with merges and undos cut short in process."""

from __future__ import annotations

import hashlib
import json
import os
import time
import unittest
from collections.abc import Iterable
from pathlib import Path
from typing import Any
from unittest import mock

from tests.helpers import Repo, make_idea, set_now, stage, temp_repo

S1 = "S1"
TODAY = "2026-12-15"
W = "wiki/Retry"
ST = f"`stated` · Devon · {TODAY}"
REV = f"`reviewed` · hostile reviewer · {TODAY}"
REVIEWED = f"`reviewed` · import · {TODAY}"


def imp(passage: str = "Vendor behaviour") -> str:
    return f"`imported` · {W}, {passage} · {TODAY}"


def target_idea(**extra: Any) -> str:
    """IDEA-001: one or more entries for every kind of change a merge makes."""
    sections: dict[str, Any] = {
        "R": [
            "R-1 — A batch run must finish within 30 minutes.",
            "R-2 — Every retry is logged.\n*priority:* should · 2026-12-13 · nice",
        ],
        "A": ["A-1 — The vendor client does not know the deadline.\n`assumed` · - · 2026-12-13"],
        "Q": ["Q-2 — Does the vendor client accept a deadline?", "Q-3 — Which queue holds retries?"],
        "Qr": ["Q-1 — Which layer retries vendor 429 responses?\n*answered by:* I-1"],
        "O": ["O-1 — Retry in the job.\n*addresses:* Q-2", "O-2 — Retry in the client.\n*addresses:* Q-3"],
        "I": [
            "I-1 — The vendor client retries three times.\n`discovered` · src/vendor/client.py · 2026-12-13",
            "I-2 — Retries are logged by the job.",
            "I-3 — The queue is FIFO.",
            "I-4 — The client is version 3.",
            "I-5 — The client is version three.",
        ],
        "RK": [
            "RK-1 — Rate limits.\n*threatens:* O-1",
            "RK-2 — Deadlines slip.\n*threatens:* O-1",
            "RK-3 — The queue fills.\n*threatens:* O-2",
            "RK-4 — The vendor changes the API.\n*threatens:* O-2",
            "RK-5 — Retries storm.\n*threatens:* O-1\n*state:* mitigated · 2026-12-13 · capped",
        ],
        "FL": [
            f"FL-1 — gap: No retry budget\n{REVIEWED}",
            f"FL-2 — error: I-2 names the wrong logger\n{REVIEWED}\n*targets:* I-2",
            f"FL-3 — gap: The headings are uneven\n{REVIEWED}",
            f"FL-4 — gap: Nobody is named on call\n{REVIEWED}\n*state:* accepted · 2026-12-13 · Devon · later",
            f"FL-5 — gap: No rollback is described\n{REVIEWED}",
        ],
    }
    sections.update(extra)
    return make_idea(
        title="Retry policy", history=[("Q-9", "I-1", "pruned", "Was it logged?")], updated="2026-12-13", **sections
    )


OTHER = make_idea(id="IDEA-002", title="Billing", CN=["CN-1 — Bill monthly.\n*confirmed by:* Devon · 2026-12-13"])

# The kinds of change a merge makes, each staged into IDEA-001 (G§10, G§13).
ADDS = (
    f"**R-new1 — A run must report its retries.**\n{imp('Constraints')}\n*priority:* must · {TODAY} · stated\n\n"
    f"**A-new1 — The vendor keeps its limits.**\n{imp()}\n\n"
    f"**Q-new1 — Who reads the retry log?**\n{imp()}\n\n"
    f"**O-new1 — Send the log to the vendor.**\n{imp()}\n*addresses:* Q-new1\n\n"
    f"**I-new1 — The vendor accepts a deadline since version 3.2.**\n{imp()}\n*supports:* A-1\n\n"
    f"**RK-new1 — The log grows too large.**\n{imp()}\n*threatens:* O-new1\n\n"
    f"**FL-new1 — gap: No log retention is given**\n{REVIEWED}\n\n"
    f"**cite R-1** · {W}, Constraints\n"
    "**link O-2** · supports · I-new1\n"
    "**answer Q-2 by I-new1**\n"
    "**prioritize R-2** · must · Priya said so\n"
)
MOVES = (
    f"**I-new1 — The retry happened in production.**\n{imp()}\n\n"
    "**move I-3 → A** · demoted · not checked\n"
    "**move O-2 → D** · killed · the client cannot know the window\n"
    "**merge I-5 → I-4** · the same claim\n"
    "**risk RK-1 → mitigated** · capped at three\n"
    "**risk RK-2 → accepted** · Devon · we live with it\n"
    "**risk RK-3 → closed** · the queue is unbounded\n"
    "**risk RK-4 → happened as I-new1** · it did\n"
    "**risk RK-5 → open** · the cap was removed\n"
)
FLAWS = (
    f"**I-new1 — The budget is three retries a minute.**\n{imp()}\n\n"
    f"**FL-new1 — gap: Nobody owns the vendor contract**\n{REVIEWED}\n\n"
    "**flaw FL-1 → fixed by I-new1** · Devon · the budget is given\n"
    "**flaw FL-3 → rejected** · Devon · the headings are fine\n"
    "**flaw FL-4 → open** · Devon · on call matters now\n"
    "**flaw FL-5 → accepted** · Devon · later\n"
    "**flaw FL-new1 → rejected** · <approver> · the contract names its owner\n"
)
ASIDE = (
    f"**I-new1 — The queue is a priority queue.**\n{imp()}\n*supersedes:* I-3\n\n"
    "**move I-1 → D** · invalidated · the client no longer retries\n"
)
CONFIRM = (
    f"**CN-new1 — Retry in the job layer.**\n{imp('Options')}\n*rests on:* I-1\n\n"
    "**move O-1 → CN** · promoted · chosen\n"
    "**confirm O-1** · Devon\n"
)
NEW = ("--title", "Vendor limits", "--problem", "Jobs hit the vendor's limits.")
ACROSS = (
    f"**FL-new1 — contradiction: I-3 and CN-1 in IDEA-002 cannot both hold**\n{REVIEWED}\n"
    "*targets:* I-3, CN-1 in IDEA-002\n"
)
CASES = {
    "adds": ADDS,
    "moves": MOVES,
    "flaws": FLAWS,
    "set aside, reopen and re-add": ASIDE,
    "confirm": CONFIRM,
    "contradiction with another idea": ACROSS,
}
ACROSS_NAME = "contradiction with another idea"
# What each case's receipt shows it did, so that the round trip covers it.
DID: dict[str, dict[str, Any]] = {
    "adds": {"set_aside": [], "flaws": {"created": ["FL-6"], "rejected": []}},
    "moves": {"moved": {"I-3": "A-2", "O-2": "D-1"}},
    "flaws": {"flaws": {"created": [], "rejected": ["FL-3", "FL-6"]}},
    "set aside, reopen and re-add": {
        "set_aside": ["I-3"],
        "reopened": ["Q-1"],
        "readded": [{"id": "Q-10", "from": "Q-9"}],
    },
    "confirm": {"moved": {"O-1": "CN-2"}},
    "contradiction with another idea": {"flaws": {"created": ["FL-6"], "rejected": []}},
}


def ok(result: tuple[int, Any, str]) -> Any:
    code, out, err = result
    assert code == 0, (out, err)
    return out


def refused(result: tuple[int, Any, str]) -> Any:
    code, out, err = result
    assert code == 1, (out, err)
    return out


def sfile(r: Repo, n: int = 1) -> Path:
    return r.ideas / ".imports" / f"IMPORT-{n:03d}.md"


def digest(r: Repo, n: int = 1) -> str:
    return hashlib.sha256(sfile(r, n).read_bytes()).hexdigest()


def merge(r: Repo, n: int = 1, session: str | None = S1, approver: str = "Priya") -> tuple[int, Any, str]:
    return r.run("merge", f"IMPORT-{n:03d}", "--approved-by", approver, "--expect", digest(r, n), session=session)


def undo(r: Repo, n: int = 1, *args: str) -> tuple[int, Any, str]:
    return r.run("undo", f"IMPORT-{n:03d}", *args)


def record_check(r: Repo, file_id: str, n: int, text: str = "No findings.") -> Any:
    return ok(r.run("findings", file_id, "--record", str(n), stdin=text, session=S1))


def settle(r: Repo, out: Any, file_id: str = "IMPORT-001") -> None:
    review = out.get("review")
    while review and "check" in review:
        review = record_check(r, file_id, review["check"]).get("review")


def full_check(r: Repo, file_id: str = "IMPORT-001") -> None:
    out = ok(r.run("review-bundle", file_id, "--full", session=S1))
    settle(r, out, file_id)


def setup(r: Repo, text: str | None = None, others: Iterable[tuple[str, str]] = ()) -> None:
    """The target and other ideas, adopted with a session so that each has a check record."""
    r.write_raw("IDEA-001", text or target_idea())
    for i, t in others:
        r.write_raw(i, t)
    for p in sorted(r.ideas.glob("IDEA-*.md")):
        ok(r.run("--no-auto-check", "adopt", p.stem, session=S1))


def staged(r: Repo, report: str, target: str = "IDEA-001", extra: Iterable[str] = ()) -> Any:
    out = stage(r, target, report, session=S1, extra=extra)
    settle(r, out, out["id"])
    return out


def tree(d: Path) -> dict[str, bytes]:
    if not d.is_dir():
        return {}
    return {str(p.relative_to(d)): p.read_bytes() for p in sorted(d.rglob("*")) if p.is_file()}


def files(r: Repo, ideas: Iterable[str] = ("IDEA-001",), imports: Iterable[str] = ("IMPORT-001",)) -> dict[str, Any]:
    """What a quick undo puts back: each idea file and its check record, each staging file and
    its check record, and the index."""
    out: dict[str, Any] = {"index.yml": (r.ideas / "index.yml").read_text()}
    for i in ideas:
        p = r.path(i)
        out[i] = p.read_text() if p.exists() else None
        out[f".review/{i}"] = tree(r.ideas / ".review" / i)
    for i in imports:
        p = r.ideas / ".imports" / f"{i}.md"
        out[i] = p.read_text() if p.exists() else None
        out[f".review/{i}"] = tree(r.ideas / ".review" / i)
    return out


def record_dir(r: Repo, n: int = 1) -> Path:
    return r.ideas / ".imports" / "merged" / f"IMPORT-{n:03d}"


def in_process(r: Repo) -> Any:
    from idea.store import Store

    return Store(r.ideas, r.state)


class Cut(Exception):
    """A writing session cut short on purpose."""


def cut(*_args: Any, **_kwargs: Any) -> None:
    raise Cut


# ------------------------------------------------------------------ merge then undo, byte for byte


class RoundTripTest(unittest.TestCase):
    def round_trip(self, report: str, *, confirm: bool = False) -> tuple[Any, Any]:
        with temp_repo() as r:
            setup(r, others=[("IDEA-002", OTHER)])
            staged(r, report)
            if confirm:
                full_check(r)
            before = files(r, ["IDEA-001", "IDEA-002"])
            rc = ok(merge(r))
            self.assertIs(rc["undo"], True)
            self.assertTrue((record_dir(r) / "undo" / "before.md").is_file())
            rc["record"] = json.loads((record_dir(r) / "record.json").read_text())
            preview = ok(undo(r))
            self.assertEqual(preview["digest"], hashlib.sha256(r.path("IDEA-001").read_bytes()).hexdigest())
            self.assertEqual(
                files(r, ["IDEA-001", "IDEA-002"])["IDEA-001"], r.read("IDEA-001"), "the preview writes nothing"
            )
            applied = ok(undo(r, 1, "--approved-by", "Priya"))
            self.assertEqual(files(r, ["IDEA-001", "IDEA-002"]), before)
            self.assertFalse(record_dir(r).exists())
            self.assertEqual(r.run("check")[0], 0)
            return rc, dict(applied, preview=preview)

    def test_every_kind_of_change(self):
        for name, report in CASES.items():
            with self.subTest(name):
                rc, applied = self.round_trip(report, confirm=name == "confirm")
                self.assertEqual({k: rc[k] for k in DID[name]}, DID[name])
                self.assertEqual(rc["record"]["counts_for"], ["IDEA-002"] if name == ACROSS_NAME else [])
                self.assertIs(applied["applied"], True)
                self.assertEqual(applied["approved_by"], "Priya")
                preview = applied["preview"]
                self.assertEqual(
                    {k: v for k, v in applied.items() if k not in ("applied", "approved_by", "preview")}, preview
                )
                # Every entry the merge created goes, but a staged Flaw rejected at staging, which only left a row.
                live = [i for i in rc["created"].values() if i not in rc["flaws"]["rejected"]]
                self.assertEqual([i for i in applied["goes"] if i in rc["created"].values()], live)

    def test_preview(self):
        with temp_repo() as r:
            setup(r)
            staged(r, ADDS)
            rc = ok(merge(r))
            out = ok(undo(r))
            self.assertEqual(
                out,
                {
                    "ok": True,
                    "import": "IMPORT-001",
                    "id": "IDEA-001",
                    "digest": hashlib.sha256(r.path("IDEA-001").read_bytes()).hexdigest(),
                    "goes": ["R-3", "A-2", "Q-10", "O-3", "I-6", "RK-6", "FL-6"],
                    "back": ["R-1", "R-2", "Q-2", "O-2"],
                    "staging": ".ideas/.imports/IMPORT-001.md",
                    "warnings": [],
                },
            )
            self.assertEqual(sorted(rc["created"].values()), sorted(out["goes"]))

    def test_moves_preview(self):
        with temp_repo() as r:
            setup(r)
            staged(r, MOVES)
            ok(merge(r))
            out = ok(undo(r))
            self.assertEqual(out["goes"], ["A-2", "I-6", "D-1"])
            self.assertEqual(out["back"], ["O-2", "I-3", "I-5", "RK-1", "RK-2", "RK-3", "RK-4", "RK-5"])

    def test_without_session(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", target_idea())
            r.adopt_all()
            stage(r, "IDEA-001", ADDS)
            before = files(r)
            rc = ok(merge(r, session=None))
            self.assertIs(rc["undo"], True)
            record = json.loads((record_dir(r) / "record.json").read_text())
            self.assertEqual(record["sources"], [{"name": W}])
            ok(undo(r, 1, "--approved-by", "Priya"))
            self.assertEqual(files(r), before)

    def test_new_idea(self):
        with temp_repo() as r:
            setup(r)
            out = stage(r, "new", f"**I-new1 — The vendor sends Retry-After.**\n{imp()}\n", session=S1, extra=NEW)
            settle(r, out)
            before = files(r, ["IDEA-002"])
            self.assertIsNone(before["IDEA-002"])
            rc = ok(merge(r))
            self.assertEqual(rc["id"], "IDEA-002")
            self.assertEqual(ok(r.run("status"))["selected"], "IDEA-002")
            out = ok(undo(r))
            self.assertEqual((out["goes"], out["back"]), (["IDEA-002"], []))
            ok(undo(r, 1, "--approved-by", "Priya"))
            self.assertEqual(files(r, ["IDEA-002"]), before)
            self.assertNotIn("IDEA-002", (r.ideas / "index.yml").read_text())
            status = ok(r.run("status"))
            self.assertIsNone(status["selected"])
            self.assertEqual([i["id"] for i in status["ideas"]], ["IDEA-001"])
            # The idea number is free again: merging the handed-back staging file opens IDEA-002 again.
            self.assertEqual(ok(merge(r))["id"], "IDEA-002")
            ok(undo(r, 1, "--approved-by", "Priya"))
            self.assertEqual(ok(r.run("open", "--title", "Next", "--problem", "P"))["id"], "IDEA-002")

    def test_hostile_review(self):
        with temp_repo() as r:
            setup(r)
            out = ok(r.run("stage", "IDEA-001", "--hostile", session=S1))
            flaws = f"**FL-new1 — gap: No retry budget per vendor**\n{REV}\n"
            settle(r, ok(r.run("record", "IMPORT-001", stdin=flaws, session=S1)))
            self.assertEqual(out["import"], "IMPORT-001")
            before = files(r)
            self.assertIn('review: "hostile"', before["IMPORT-001"])
            ok(merge(r))
            ok(undo(r, 1, "--approved-by", "Priya"))
            self.assertEqual(files(r), before)
            # The staging file handed back is the idea's one waiting hostile review.
            out = refused(r.run("stage", "IDEA-001", "--hostile", session=S1))
            self.assertIn("IMPORT-001 is a hostile review of IDEA-001 not yet merged", out["error"])


# ------------------------------------------------------------------ refusals and the warning


class RefusalTest(unittest.TestCase):
    WRITES: tuple[tuple[str, tuple[str, ...], str], ...] = (
        ("record", ("record", "IDEA-001"), f"**I-new1 — unrelated**\n{ST}"),
        ("prune", ("prune", "IDEA-001", "--entries", "Q-1"), ""),
        ("fork", ("fork", "IDEA-001", "--from", "Q-3", "--title", "Queues"), ""),
        ("retitle", ("retitle", "IDEA-001", "--title", "Retries"), ""),
        ("budget", ("budget", "IDEA-001", "--lines", "500"), ""),
        ("resolves-into", ("resolves-into", "IDEA-001", "--add", "docs/adr/"), ""),
        ("archive", ("archive", "IDEA-001", "--status", "abandoned", "--reason", "dropped"), ""),
    )

    def merged_repo(self, r: Repo, report: str = ADDS, others: Iterable[tuple[str, str]] = ()) -> Any:
        r.write_raw("IDEA-001", target_idea())
        for i, t in others:
            r.write_raw(i, t)
        r.adopt_all()
        stage(r, "IDEA-001", report)
        return ok(merge(r, session=None))

    def test_after_each_writing_command(self):
        for name, args, stdin in self.WRITES:
            with self.subTest(name), temp_repo() as r:
                self.merged_repo(r)
                self.assertEqual([u["import"] for u in ok(r.run("status"))["undo"]], ["IMPORT-001"])
                ok(r.run(*args, stdin=stdin))
                self.assertFalse((record_dir(r) / "undo").exists())
                self.assertTrue((record_dir(r) / "record.json").is_file())
                self.assertEqual(ok(r.run("status"))["undo"], [])
                out = refused(undo(r))
                self.assertEqual(
                    out["error"], "IMPORT-001 can no longer be quickly undone here: IDEA-001 was written after it"
                )
                self.assertIn("idea stage IDEA-001 --withdraw-from IMPORT-001", out["hint"])

    def test_resolve_restore_adopt_and_another_merge(self):
        with temp_repo() as r:
            self.merged_repo(r)
            ok(r.run("archive", "IDEA-001", "--status", "abandoned", "--reason", "x"))
            ok(r.run("restore", "IDEA-001"))
            self.assertIn("was written after it", refused(undo(r))["error"])
        with temp_repo() as r:
            self.merged_repo(r)
            r.write_raw("IDEA-001", r.read("IDEA-001").replace("The queue is FIFO.", "The queue is LIFO."))
            ok(r.run("adopt", "IDEA-001"))
            self.assertIn("was written after it", refused(undo(r))["error"])
        with temp_repo() as r:
            self.merged_repo(r)
            stage(r, "IDEA-001", f"**I-new1 — More.**\n{imp()}")
            ok(merge(r, 2, session=None))
            self.assertIn("was written after it", refused(undo(r))["error"])
            self.assertEqual([u["import"] for u in ok(r.run("status"))["undo"]], ["IMPORT-002"])
            ok(undo(r, 2, "--approved-by", "Priya"))
            self.assertTrue(sfile(r, 2).is_file())
        with temp_repo() as r:
            r.write_raw("IDEA-001", make_idea(title="Small", I=["I-1 — Small."]))
            r.adopt_all()
            stage(r, "IDEA-001", f"**I-new1 — Done.**\n{imp()}")
            ok(merge(r, session=None))
            ok(r.run("resolve", "IDEA-001", "--summary", "done"))
            self.assertIn("was written after it", refused(undo(r))["error"])

    def test_no_record(self):
        with temp_repo() as r:
            self.merged_repo(r)
            out = refused(undo(r, 7))
            self.assertEqual(
                out["error"],
                "IMPORT-007 can no longer be quickly undone here: there is no record of it in this checkout "
                "(merged in another checkout, before release 4, or forgotten)",
            )
            self.assertIn("--withdraw-from <document>", out["hint"])

    def test_outside_change(self):
        with temp_repo() as r:
            self.merged_repo(r)
            r.write_raw("IDEA-001", r.read("IDEA-001").replace("The queue is FIFO.", "The queue is LIFO."))
            out = refused(undo(r))
            self.assertEqual(out["error"], "IDEA-001 was changed outside the writer since the merge")
            self.assertEqual(ok(r.run("status"))["undo"], [])

    CITING: tuple[tuple[str, str, str, str], ...] = (
        ("link", "I", "I-1 — Elsewhere.\n*supports:* I-6 in IDEA-001", "I-1 supports it"),
        ("derived", "I", "I-1 — Derived.\n`derived` · from I-6 in IDEA-001 · 2026-12-15", "I-1 is derived from it"),
        ("answered by", "Qr", "Q-1 — Asked?\n*answered by:* I-6 in IDEA-001", "Q-1 is answered by it"),
        (
            "reopened",
            "Q",
            "Q-1 — Asked?\n*reopened:* 2026-12-15 · answer now I-6 in IDEA-001",
            "Q-1 was reopened by it",
        ),
        (
            "set aside",
            "I",
            "I-1 — Aside.\n*set aside:* 2026-12-15 · killed by I-6 in IDEA-001",
            "I-1 was set aside by it",
        ),
        (
            "invalidated by",
            "D",
            "D-1 — Gone.\n*invalidated by:* 2026-12-15 · I-6 in IDEA-001",
            "D-1 was invalidated by it",
        ),
        (
            "fixed by",
            "FLf",
            f"FL-1 — gap: No budget\n{REVIEWED}\n*fixed by:* 2026-12-15 · I-6 in IDEA-001 · Devon · given",
            "FL-1 is fixed by it",
        ),
    )

    def test_cited_by_another_idea(self):
        for name, key, entry, how in self.CITING:
            with self.subTest(name), temp_repo() as r:
                self.merged_repo(r)
                sections: dict[str, Any] = {key: [entry]}
                r.write_raw("IDEA-002", make_idea(id="IDEA-002", title="Other", **sections))
                out = refused(undo(r))
                self.assertEqual(out["error"], f"IDEA-002 cites I-6 in IDEA-001 ({how})")
                self.assertEqual(out["citations"], [out["error"]])
                self.assertIn("--withdraw-from IMPORT-001", out["hint"])
        with temp_repo() as r:
            self.merged_repo(r)
            text = make_idea(id="IDEA-002", title="Forked", forked_from="Q-10 in IDEA-001")
            r.write_raw("IDEA-002", text)
            self.assertEqual(refused(undo(r))["error"], "IDEA-002 cites Q-10 in IDEA-001 (the idea is forked from it)")
        with temp_repo() as r:
            # A citation of a number the merge did not hand out does not refuse.
            self.merged_repo(r)
            r.write_raw("IDEA-002", make_idea(id="IDEA-002", I=["I-1 — Old.\n*supports:* I-1 in IDEA-001"]))
            self.assertEqual(ok(undo(r))["warnings"], [])

    def test_cited_by_a_staging_file(self):
        with temp_repo() as r:
            self.merged_repo(r, others=[("IDEA-002", OTHER)])
            stage(r, "IDEA-002", f"**I-new1 — Billing retries.**\n{imp()}\n*supports:* I-6 in IDEA-001")
            self.assertEqual(refused(undo(r))["error"], "IMPORT-002 cites I-6 in IDEA-001 (I-new1 supports it)")
        with temp_repo() as r:
            other = make_idea(id="IDEA-002", title="Billing", Q=["Q-1 — Bill for retries?"])
            self.merged_repo(r, others=[("IDEA-002", other)])
            stage(r, "IDEA-002", "**answer Q-1 by I-6 in IDEA-001**\n")
            self.assertEqual(refused(undo(r))["error"], "IMPORT-002 cites I-6 in IDEA-001 (C-1 names it)")

    def test_new_idea_cited(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", target_idea())
            r.adopt_all()
            stage(r, "new", f"**I-new1 — A new claim.**\n{imp()}\n", extra=NEW)
            ok(merge(r, session=None))
            r.write_raw("IDEA-003", make_idea(id="IDEA-003", I=["I-1 — Cites.\n*supports:* I-1 in IDEA-002"]))
            self.assertEqual(refused(undo(r))["error"], "IDEA-003 cites I-1 in IDEA-002 (I-1 supports it)")
            r.write_raw(
                "IDEA-003", make_idea(id="IDEA-003", Qr=["Q-1 — Moved?\n*answered by:* I-1\n*forked to:* IDEA-002"])
            )
            self.assertEqual(refused(undo(r))["error"], "IDEA-003 cites IDEA-002 (Q-1 is forked to it)")

    def test_staged_against_the_idea(self):
        with temp_repo() as r:
            self.merged_repo(r)
            stage(r, "IDEA-001", f"**I-new1 — Later.**\n{imp()}")
            out = refused(undo(r))
            self.assertEqual(out["error"], "IMPORT-002 is staged against IDEA-001; merge or discard it first")
            ok(r.run("discard", "IMPORT-002"))
            ok(r.run("stage", "IDEA-001", "--hostile", session=S1))
            self.assertEqual(
                refused(undo(r))["error"], "IMPORT-003 is staged against IDEA-001; merge or discard it first"
            )

    def test_closed_contradiction_with_another_idea(self):
        contra = (
            f"FL-6 — contradiction: I-3 and CN-1 in IDEA-002 cannot both hold\n{REVIEWED}\n"
            "*targets:* I-3, CN-1 in IDEA-002"
        )
        with temp_repo() as r:
            text = target_idea(FL=[f"FL-1 — gap: No retry budget\n{REVIEWED}", contra.replace("FL-6", "FL-2")])
            r.write_raw("IDEA-001", text)
            r.write_raw("IDEA-002", OTHER)
            r.adopt_all()
            stage(r, "IDEA-001", "**flaw FL-2 → rejected** · Devon · the two ideas are about different queues\n")
            ok(merge(r, session=None))
            record = json.loads((record_dir(r) / "record.json").read_text())
            self.assertEqual(
                record["closed_contradictions"], [{"flaw": "FL-2", "how": "rejected", "names": "CN-1 in IDEA-002"}]
            )
            out = refused(undo(r))
            self.assertEqual(out["error"], "IMPORT-001 rejected FL-2, which names CN-1 in IDEA-002")
            self.assertIn("--withdraw-from IMPORT-001", out["hint"])

    def test_committed_warning(self):
        with temp_repo() as r:
            self.merged_repo(r)
            self.assertEqual(ok(undo(r))["warnings"], [])
            r.commit()
            self.assertEqual(
                ok(undo(r))["warnings"],
                [
                    (
                        "IDEA-001 as merged is committed; if it was pushed, teammates may have its new numbers, "
                        "and a correcting import is safer"
                    )
                ],
            )
            ok(undo(r, 1, "--approved-by", "Priya"))

    def test_approver_and_flags(self):
        with temp_repo() as r:
            self.merged_repo(r)
            self.assertEqual(refused(undo(r, 1, "--approved-by", "Priya, Devon"))["error"].split(" ")[0], "the")
            code, _out, err = undo(r, 1, "--approved-by", "Priya", "--forget")
            self.assertEqual(code, 2, err)
            code, _out, err = r.run("undo", "IDEA-001")
            self.assertEqual(code, 2, err)


# ------------------------------------------------------------------ the record, the receipt, status and --forget


class RecordTest(unittest.TestCase):
    def test_record_and_receipt(self):
        with temp_repo() as r:
            setup(r)
            out = stage(r, "IDEA-001", ADDS, session=S1, extra=["--source", W, str(source(r))])
            settle(r, out)
            before = r.read("IDEA-001")
            set_now("2026-12-15T10:00:00Z")
            rc = ok(merge(r))
            set_now(None)
            self.assertIs(rc["undo"], True)
            folder = record_dir(r)
            record = json.loads((folder / "record.json").read_text())
            sha = hashlib.sha256(SOURCE.encode()).hexdigest()
            self.assertEqual(
                record,
                {
                    "import": "IMPORT-001",
                    "target": "IDEA-001",
                    "new": False,
                    "merged": "2026-12-15T10:00:00Z",
                    "sources": [{"name": W, "sha256": sha}],
                    "created": ["R-3", "A-2", "Q-10", "O-3", "I-6", "RK-6", "FL-6"],
                    "changes": [
                        f"C-1 · cite R-1 · {W}, Constraints",
                        "C-2 · link O-2 · supports · I-6",
                        "C-3 · answer Q-2 by I-6",
                        "C-4 · prioritize R-2 · must · Priya said so",
                    ],
                    "before_sha256": hashlib.sha256(before.encode()).hexdigest(),
                    "after_sha256": hashlib.sha256(r.path("IDEA-001").read_bytes()).hexdigest(),
                    "counts_for": [],
                    "closed_contradictions": [],
                },
            )
            self.assertEqual((folder / "undo" / "before.md").read_text(), before)
            self.assertIn("**I-new1 — The vendor accepts", (folder / "undo" / "staging.md").read_text())
            self.assertTrue((folder / "undo" / "staging-record" / "sources" / "sources.json").is_file())
            self.assertTrue((folder / "undo" / "target-record" / "check.json").is_file())
            self.assertIn(".imports/", (r.ideas / ".gitignore").read_text())
            status = ok(r.run("status"))
            self.assertEqual(
                status["undo"],
                [
                    {
                        "id": "IDEA-001",
                        "import": "IMPORT-001",
                        "merged": "2026-12-15T10:00:00Z",
                        "sources": [{"name": W, "sha256": sha}],
                    }
                ],
            )

    def test_forget(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", target_idea())
            r.adopt_all()
            stage(r, "IDEA-001", ADDS)
            ok(merge(r, session=None))
            out = ok(undo(r, 1, "--forget"))
            self.assertEqual(out, {"ok": True, "import": "IMPORT-001", "forgotten": True})
            self.assertFalse(record_dir(r).exists())
            self.assertIn("there is no record of it in this checkout", refused(undo(r))["error"])
            self.assertEqual(
                refused(undo(r, 1, "--forget"))["error"], "there is no record of IMPORT-001 in this checkout"
            )
            self.assertEqual(ok(r.run("status"))["undo"], [])
            self.assertEqual(stage(r, "IDEA-001", f"**I-new1 — i**\n{imp()}")["id"], "IMPORT-002")

    def test_same_numbers_again(self):
        with temp_repo() as r:
            setup(r)
            staged(r, ADDS)
            first = ok(merge(r))["created"]
            ok(undo(r, 1, "--approved-by", "Priya"))
            again = ok(merge(r))
            self.assertEqual(again["created"], first)
            self.assertIs(again["checked"], True)
            ok(undo(r, 1, "--approved-by", "Priya"))
            # CUJ 20: fixed, checked and merged again; the numbers are handed out afresh.
            out = ok(r.run("drop", "IMPORT-001", "--items", "R-new1,A-new1", session=S1))
            settle(r, out)
            self.assertEqual(ok(merge(r))["created"]["Q-new1"], "Q-10")

    def test_counters_carried_forward(self):
        with temp_repo() as r:
            setup(r)
            staged(r, ADDS)
            ok(merge(r))
            first = ok(r.run("review-bundle", "IDEA-001", "--full", session=S1))["review"]["check"]
            record_check(r, "IDEA-001", first, "I-6 | I-6 says more than its passage | narrow it")
            late = ok(r.run("review-bundle", "IDEA-001", "--full", session=S1))["review"]["check"]
            self.assertTrue((record_dir(r) / "undo").is_dir(), "checks write no idea file")
            ok(undo(r, 1, "--approved-by", "Priya"))
            cj = json.loads((r.ideas / ".review" / "IDEA-001" / "check.json").read_text())
            self.assertEqual((cj["next"], cj["running"]), (late + 1, None))
            fj = json.loads((r.ideas / ".review" / "IDEA-001" / "findings.json").read_text())
            self.assertEqual(fj["next"], 2)
            self.assertEqual([f["id"] for f in fj["findings"]], [])
            out = refused(r.run("findings", "IDEA-001", "--record", str(late), stdin="No findings.", session=S1))
            self.assertIn(f"check {late}", out["error"])


SOURCE = (
    "# Retry\n\n## Constraints\n\nA run must report its retries.\n\n## Vendor behaviour\n\nThe vendor keeps limits.\n"
)


def source(r: Repo) -> Path:
    p = r.root.parent / "wiki.txt"
    p.write_text(SOURCE)
    return p


# ------------------------------------------------------------------ cut short, finished by the next writing session


class CutShortTest(unittest.TestCase):
    def prepared(self, r: Repo) -> dict[str, Any]:
        setup(r)
        staged(r, ADDS)
        return files(r)

    def test_merge_cut_after_the_record(self):
        from idea import staging

        with temp_repo() as r:
            before = self.prepared(r)
            with mock.patch("idea.store.Session.save", cut), self.assertRaises(Cut):
                staging.merge(in_process(r), "IMPORT-001", "Priya", digest(r), session=S1)
            self.assertTrue((record_dir(r) / "record.json").is_file())
            ok(r.run("reindex"))
            self.assertFalse(record_dir(r).exists())
            self.assertEqual(files(r), before)
            ok(merge(r))

    def test_merge_cut_before_its_cleanup(self):
        from idea import staging

        with temp_repo() as r:
            before = self.prepared(r)
            with mock.patch("idea.store.Session.remove", cut), self.assertRaises(Cut):
                staging.merge(in_process(r), "IMPORT-001", "Priya", digest(r), session=S1)
            self.assertTrue(sfile(r).is_file())
            self.assertIn("I-6", r.read("IDEA-001"))
            ok(r.run("reindex"))
            self.assertFalse(sfile(r).exists())
            self.assertFalse((r.ideas / ".review" / "IMPORT-001").exists())
            self.assertEqual(
                refused(r.run("merge", "IMPORT-001", "--approved-by", "P", "--expect", "x"))["error"],
                "IMPORT-001 does not exist",
            )
            ok(undo(r, 1, "--approved-by", "Priya"))
            self.assertEqual(files(r), before)

    STEPS = (
        "idea.merged.restore",
        "idea.merged._put_back_target_record",
        "idea.merged._put_back_idea",
        "idea.review.write_counts",
        "idea.merged._delete",
    )

    def test_undo_cut_at_each_step(self):
        from idea import merged

        for step in self.STEPS:
            with self.subTest(step), temp_repo() as r:
                before = self.prepared(r)
                ok(merge(r))
                with mock.patch(step, cut), self.assertRaises(Cut):
                    merged.undo(in_process(r), "IMPORT-001", "Priya")
                self.assertTrue(json.loads((record_dir(r) / "record.json").read_text())["undoing"])
                self.assertEqual(ok(r.run("status"))["undo"], [])
                ok(r.run("reindex"))
                self.assertEqual(files(r), before)
                self.assertFalse(record_dir(r).exists())

    def test_new_idea_undo_cut_before_clearing_the_selection(self):
        from idea import merged

        with temp_repo() as r:
            setup(r)
            out = stage(r, "new", f"**I-new1 — A new claim.**\n{imp()}\n", session=S1, extra=NEW)
            settle(r, out)
            ok(merge(r))
            with mock.patch("idea.state.clear_if", cut), self.assertRaises(Cut):
                merged.undo(in_process(r), "IMPORT-001", "Priya")
            self.assertFalse(r.path("IDEA-002").exists())
            ok(r.run("reindex"))
            self.assertIsNone(ok(r.run("status"))["selected"])


@unittest.skipUnless(os.environ.get("IDEA_PERF"), "set IDEA_PERF=1 to run timing tests")
class PerfTest(unittest.TestCase):
    def test_undo_on_big_target(self):
        from tests.perf import big_idea, big_staging

        with temp_repo() as r:
            lines = big_idea(r)
            for n in range(2, 32):
                r.write_raw(f"IDEA-{n:03d}", make_idea(id=f"IDEA-{n:03d}", I=["I-1 — x\n*supports:* I-1 in IDEA-001"]))
            r.adopt_all()
            stage(r, "IDEA-001", big_staging())
            t = time.perf_counter()
            ok(merge(r, session=None))
            merge_time = time.perf_counter() - t
            t = time.perf_counter()
            ok(undo(r))
            preview = time.perf_counter() - t
            t = time.perf_counter()
            ok(undo(r, 1, "--approved-by", "Priya"))
            applied = time.perf_counter() - t
            print(
                f"\nmerge {merge_time * 1000:.0f} ms, undo preview {preview * 1000:.0f} ms, apply {applied * 1000:.0f} ms ({lines} lines, 30 other ideas)"
            )
            self.assertLess(preview, 1.0)
            self.assertLess(applied, 1.0)


if __name__ == "__main__":
    unittest.main()
