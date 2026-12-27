"""Release 5, Phase 3 (idea-sources.md, "Has a source changed?" and "Keeping the text"): `idea sources`,
its `--forget`, and the warnings of `idea check`."""

from __future__ import annotations

import json
import os
import statistics
import time
import unittest
from collections.abc import Callable
from pathlib import Path
from typing import Any
from unittest import mock

from idea import addresses, sources

from tests.helpers import make_idea
from tests.test_importing import PAGE, PDF, Importing, cite, insight, source
from tests.test_staging import sfile

POLICY = """# Policy

## Limits

A client makes at most three attempts.

## Rules

Wait a second between two of them.
"""


class Looking(Importing):
    """An idea with an entry that rests on `docs/policy.md`."""

    def setUp(self) -> None:
        super().setUp()
        self.policy = self.write("docs/policy.md", POLICY)

    def add(self, *report: str, given: list[object] | None = None) -> Any:
        self.staged(*report, given=given or [])
        return self.merged()

    def add_limits(self) -> None:
        self.add(source(1, "Policy", "`docs/policy.md`"), insight(1, "three", "Limits", why="It sets the number."))

    def edit(self, old: str, new: str) -> None:
        text = self.policy.read_text(encoding="utf-8")
        self.assertIn(old, text)
        self.policy.write_text(text.replace(old, new), encoding="utf-8")

    def look(self, *args: object) -> list[dict[str, Any]]:
        code, out, err = self.r.run("sources", "IDEA-001", *(str(a) for a in args))
        self.assertEqual(code, 0, (out, err))
        return out["sources"]

    def cited(self, *args: object, name: str = "S-1") -> list[dict[str, Any]]:
        return next(row for row in self.look(*args) if row["source"] == name)["citations"]

    def states(self, *args: object, name: str = "S-1") -> list[str]:
        return [row["state"] for row in self.cited(*args, name=name)]

    def refusal(self, *args: object) -> str:
        code, out, err = self.r.run("sources", "IDEA-001", *(str(a) for a in args))
        self.assertEqual(code, 1, (out, err))
        return out["error"]

    def many_files(self, *, merged: bool = True) -> None:
        """Twenty files of 100 KB, each cited three times."""
        report: list[str] = []
        for n in range(1, 21):
            body = "".join(f"## Part {i}\n\nThe value is {n * i}.\n{'filler ' * 40}\n\n" for i in range(330))
            self.write(f"docs/big-{n}.md", body)
            report.append(source(n, f"Big {n}", f"`docs/big-{n}.md`"))
        report += [insight(n + 1, f"value {n}", f"Part {n}", name=f"S-new{n % 20 + 1}") for n in range(60)]
        self.staged(*report)
        if merged:
            self.merged()

    def change_many_files(self) -> None:
        for file in (self.r.root / "docs").glob("big-*.md"):
            file.write_text(file.read_text(encoding="utf-8").replace("value", "amount"), encoding="utf-8")

    def scratch(self, name: str, text: str | bytes) -> Path:
        return self.write(name, text, folder=self.r.ideas / ".scratch")


class RepositoryFileTest(Looking):
    def test_each_state(self) -> None:
        self.add(
            source(1, "Policy", "`docs/policy.md`"),
            insight(1, "three", "Limits", why="It sets the number."),
            insight(2, "wait", "lines 9–9", why="It sets the pause."),
        )
        self.assertEqual(self.states(), ["as read", "as read"])
        self.edit("## Limits\n", "New line.\n\n## Limits\n")
        moved = self.cited()[1]
        self.assertEqual((moved["state"], moved["place"], moved["reason"]), ("moved", "line 11", "It sets the pause."))
        self.assertEqual(self.states()[0], "as read")
        self.edit("three", "five")
        self.edit("a second", "a minute")
        self.assertEqual(self.states(), ["changed", "changed"])
        self.policy.write_text("# Policy\n", encoding="utf-8")
        self.assertEqual(self.states(), ["passage gone", "passage gone"])
        self.policy.unlink()
        row = self.look()[0]
        self.assertEqual(row["state"], "gone")
        self.assertEqual(
            row["citations"][0],
            {"entry": "I-2", "passage": "Limits", "read_on": "2026-12-15", "reason": "It sets the number."},
        )

    def test_nothing_is_written(self) -> None:
        self.add_limits()
        self.r.commit()
        self.edit("three", "five")
        self.look()
        self.assertEqual(self.r.git("status", "--porcelain").split(), ["M", "docs/policy.md"])

    def test_as_read_when_one_of_two_places_is(self) -> None:
        self.add_limits()
        self.policy.write_text("## Limits\n\nOther.\n\n" + POLICY, encoding="utf-8")
        self.assertEqual(self.states(), ["as read"])

    def test_lines_that_are_there_twice_now_are_changed(self) -> None:
        self.add(source(1, "Policy", "`docs/policy.md`"), insight(1, "wait", "lines 9–9"))
        self.edit("# Policy\n", "Wait a second between two of them.\n\n# Policy\n")
        self.assertEqual(self.states(), ["changed"])

    def test_a_file_that_the_writer_may_not_see_is_not_gone(self) -> None:
        self.add_limits()
        with mock.patch.object(Path, "stat", side_effect=PermissionError):
            self.assertTrue(addresses.is_there(self.policy))
        self.assertFalse(addresses.is_there(self.policy / "below"))
        self.assertFalse(addresses.is_there(self.policy.with_name("x" * 300)))
        self.policy.unlink()
        self.policy.mkdir()
        self.assertEqual(self.look()[0]["state"], "gone")

    def test_the_line_ends_of_windows_change_nothing(self) -> None:
        self.add_limits()
        self.policy.write_bytes(POLICY.replace("\n", "\r\n").encode())
        self.assertEqual(self.states(), ["as read"])

    def test_two_citations_of_one_source_and_one_changed(self) -> None:
        self.add_limits()
        self.add(source(1, "Policy", "`docs/policy.md`"), cite("I-2", passage="Rules", why="The pause adds up."))
        self.edit("a second", "a minute")
        self.assertEqual(
            [(row["passage"], row["state"], row.get("reason")) for row in self.cited()],
            [("Limits", "as read", None), ("Rules", "changed", "The pause adds up.")],
        )

    def test_a_citation_that_took_the_place_is_as_read(self) -> None:
        self.add_limits()
        self.edit("three", "five")
        old = "S-1, Limits · " + sources.Text(POLICY).cite("Limits", "S-1")
        self.add(
            source(1, "Policy", "`docs/policy.md`"),
            cite("I-2", passage="Limits", why="Five now, and the plan allows for it.", in_place_of=old),
        )
        self.assertEqual(self.states(), ["as read"])

    def test_the_successor_of_an_entry_is_as_read(self) -> None:
        self.add_limits()
        self.edit("three", "five")
        self.add(
            source(1, "Policy", "`docs/policy.md`"),
            insight(1, "five", "Limits", tail="*supersedes:* I-2\n"),
        )
        self.assertEqual([(row["entry"], row["state"]) for row in self.cited()], [("I-3", "as read")])

    def test_a_gone_source_that_no_standing_entry_cites(self) -> None:
        self.add_limits()
        self.add(source(1, "Policy", "`docs/policy.md`"), insight(1, "none", "Rules", tail="*kills:* I-2\n"))
        self.add(
            source(1, "Policy", "`docs/policy.md`"),
            "**I-new1 — all of them wrong**\n`stated` · Devon · 2026-12-15\n*kills:* I-3\n",
        )
        self.policy.unlink()
        row = self.look()[0]
        self.assertEqual((row["state"], row["citations"]), ("gone", []))

    def test_a_path_that_leads_out_of_the_repository_is_not_read(self) -> None:
        self.add_limits()
        self.write("secret.md", "## Limits\n", folder=self.beside)
        for address in ("`../secret.md`", "`docs/link.md`"):
            with self.subTest(address):
                (self.r.root / "docs/link.md").unlink(missing_ok=True)
                (self.r.root / "docs/link.md").symlink_to(self.beside / "secret.md")
                text = self.r.read("IDEA-001").replace("*address:* `docs/policy.md`", f"*address:* {address}")
                self.r.write_raw("IDEA-001", text)
                self.assertEqual(self.look()[0]["state"], "not read here")
                self.r.write_raw("IDEA-001", text.replace(address, "`docs/policy.md`"))

    def test_a_link_that_leads_to_itself(self) -> None:
        self.add_limits()
        self.policy.unlink()
        self.policy.symlink_to("policy.md")
        self.assertEqual(self.look()[0]["state"], "not read here")
        for args in (["check", "IDEA-001"], ["passages", "IDEA-001", "I-2"]):
            self.assertEqual(self.r.run(*args)[0], 0)

    def test_an_idea_from_before_release_5(self) -> None:
        old = "I-1 — three\n`imported` · docs/policy.md, Limits · 2026-11-01"
        self.r.write_raw("IDEA-002", make_idea("IDEA-002", release=4, I=[old]))
        before = self.r.read("IDEA-002")
        code, out, err = self.r.run("sources", "IDEA-002")
        self.assertEqual(code, 0, (out, err))
        (row,) = out["sources"]
        self.assertEqual((row["source"], row["address"], row["state"]), ("S-1", "`docs/policy.md`", "read"))
        self.assertEqual([c["state"] for c in row["citations"]], ["not pinned"])
        self.assertEqual(self.r.read("IDEA-002"), before)

    def test_refusals(self) -> None:
        self.add_limits()
        text = self.write("text.md", POLICY, folder=self.beside)
        self.assertIn("IDEA-001 has no source S-7", self.refusal("--source", "S-7", text))
        self.assertIn("S-1: the writer reads this file itself", self.refusal("--source", "S-1", text))
        self.policy.unlink()
        self.assertIn("there is no such file", self.refusal("--source", "S-1", text))
        self.assertEqual(self.r.run("sources", "IDEA-009")[1]["error"], "IDEA-009 does not exist")


class GivenTest(Looking):
    """What the writer cannot open, and the agent gives."""

    def setUp(self) -> None:
        super().setUp()
        self.page = self.scratch("page.md", POLICY)

    def add_page(self) -> None:
        self.add(
            source(1, "Page", PAGE), insight(1, "three", "Limits", why="N."), given=["--source", "S-new1", self.page]
        )

    def test_a_page(self) -> None:
        self.add_page()
        (row,) = self.look()
        self.assertEqual((row["state"], row["citations"][0]["read_on"]), ("not read here", "2026-12-15"))
        self.assertNotIn("state", row["citations"][0])
        copy = self.r.root / row["copy"]
        self.assertEqual(copy.read_text(encoding="utf-8"), POLICY)
        self.assertEqual(self.states("--source", "S-1", copy), ["as read"])
        self.assertTrue(copy.exists())

    def test_the_file_in_scratch_stays_when_something_changed(self) -> None:
        self.add_page()
        now = self.scratch("now.md", POLICY.replace("three", "five"))
        (row,) = self.look("--source", "S-1", now)
        self.assertEqual((row["given"], row["citations"][0]["state"]), (True, "changed"))
        self.assertTrue(now.exists())
        now.write_text(f"New.\n{POLICY}", encoding="utf-8")
        self.assertEqual(self.states("--source", "S-1", now), ["as read"])
        self.assertFalse(now.exists())

    def test_a_pdf_in_the_repository(self) -> None:
        pdf = self.write("docs/policy.pdf", PDF)
        self.add(
            source(1, "Report", "`docs/policy.pdf`"),
            insight(1, "three", "Limits", why="N."),
            given=["--source", "S-new1", self.page],
        )
        self.assertEqual(self.states(), ["as read"])
        pdf.write_bytes(PDF + b"more")
        self.assertEqual(self.states(), ["changed"])
        self.assertEqual(self.states("--source", "S-1", self.scratch("now.md", POLICY)), ["changed"])

    def test_a_pdf_that_is_a_text_file_now(self) -> None:
        """What git leaves in its place when a large file was not fetched."""
        pdf = self.write("docs/policy.pdf", PDF)
        self.add(
            source(1, "Report", "`docs/policy.pdf`"),
            insight(1, "three", "Limits", why="N."),
            given=["--source", "S-new1", self.page],
        )
        self.assertEqual((self.states(), "given" in self.look()[0]), (["as read"], False))
        pdf.write_text("version 1\n", encoding="utf-8")
        self.assertEqual(self.states(), ["changed"])

        done = self.stage(source(1, "Report", "`docs/policy.pdf`"), cite("I-1"))
        self.assertIn("what I-2 rests on (Limits) has changed · N.", str(done.effects))

    def test_a_pdf_read_again(self) -> None:
        """Its text is the agent's, and its hash the file's."""
        pdf = self.write("docs/policy.pdf", PDF)
        report = source(1, "Report", "`docs/policy.pdf`")
        self.add(report, insight(1, "three", "Limits", why="N."), given=["--source", "S-new1", self.page])
        changed = "what I-2 rests on (Limits) has changed"
        again = self.scratch("again.md", POLICY)
        done = self.stage(report, insight(1, "wait", "Rules"), given=["--source", "S-new1", again])
        self.assertNotIn(changed, str(done.effects))
        pdf.write_bytes(PDF + b"more")
        again = self.scratch("again.md", POLICY.replace("three", "five"))
        done = self.stage(report, insight(1, "wait", "Rules"), given=["--source", "S-new1", again])
        self.assertIn(changed, str(done.effects))
        code, out, _err = self.r.run("passages", f"IMPORT-{done.number:03d}", "I-2")
        self.assertEqual(code, 0, out)
        self.assertIn("read again", out)
        self.assertIn("five attempts", out)

    def test_a_file_that_cannot_be_opened(self) -> None:
        self.add_page()
        self.assertIn("missing.md", self.refusal("--source", "S-1", self.beside / "missing.md"))
        self.assertIn("missing.pdf", self.refusal("--file", "S-1", self.beside / "missing.pdf"))

    def test_a_text_file_given_is_marked_when_it_is_in_scratch(self) -> None:
        """Nobody can tell who wrote what is there."""
        self.add_page()
        (row,) = self.look("--file", "S-1", self.write("page.md", POLICY, folder=self.beside))
        self.assertNotIn("given", row)
        (row,) = self.look("--file", "S-1", self.scratch("page.md", POLICY))
        self.assertTrue(row["given"])

    def test_one_file_in_scratch_for_two_sources(self) -> None:
        """It stays while what changed in one of them can still be imported."""
        self.add_page()
        other = self.scratch("other.md", POLICY.replace("three", "five"))
        second = PAGE.replace("example.org", "example.com")
        self.add(source(1, "Second", second), insight(1, "five", "Limits"), given=["--source", "S-new1", other])
        text = self.scratch("now.md", POLICY)
        self.look("--source", "S-1", text, "--source", "S-2", text)
        self.assertTrue(text.exists())

    def test_a_downloaded_pdf_and_only_its_text(self) -> None:
        pdf = self.write("policy.pdf", PDF, folder=self.beside)
        self.add(
            source(1, "Report", "https://example.org/policy.pdf"),
            insight(1, "three", "Limits", why="N."),
            given=["--source", "S-new1", self.page, "--file", "S-new1", pdf],
        )
        text = self.scratch("now.md", POLICY)
        (row,) = self.look("--source", "S-1", text)
        self.assertEqual((row["state"], row["citations"]), ("read", []))
        self.assertEqual(
            row["left_out"],
            [{"entry": "I-2", "passage": "Limits", "read_on": "2026-12-15", "needs": "its file", "reason": "N."}],
        )
        self.assertTrue(text.exists())
        self.assertEqual(self.states("--file", "S-1", pdf), ["as read"])

    def test_a_page_and_only_a_file_that_is_not_text(self) -> None:
        self.add_page()
        pdf = self.write("policy.pdf", PDF, folder=self.beside)
        (row,) = self.look("--file", "S-1", pdf)
        self.assertEqual((row["citations"], row["left_out"][0]["needs"], "given" in row), ([], "its text", False))
        self.scratch("policy.pdf", PDF)
        (row,) = self.look("--file", "S-1", self.r.ideas / ".scratch" / "policy.pdf")
        self.assertTrue(row["given"])

    def test_what_lacks_its_text_is_left_out(self) -> None:
        self.add_page()
        pdf = self.write("policy.pdf", PDF, folder=self.beside)
        text = self.scratch("again.md", POLICY)
        self.add(
            source(1, "Page", PAGE),
            cite("I-2", passage="Rules", why="The pause adds up."),
            given=["--source", "S-new1", text, "--file", "S-new1", pdf],
        )
        (row,) = self.look("--file", "S-1", pdf)
        self.assertEqual([(c["passage"], c["state"]) for c in row["citations"]], [("Rules", "as read")])
        self.assertEqual(
            row["left_out"],
            [{"entry": "I-2", "passage": "Limits", "read_on": "2026-12-15", "needs": "its text", "reason": "N."}],
        )


class CheckTest(Looking):
    def warnings(self, *idea: str) -> list[tuple[str, str]]:
        code, out, _err = self.r.run("check", *idea)
        self.assertEqual(code, 0, out)
        return [(p["entry"], p["message"]) for p in out["problems"] if p["code"] == "source-changed"]

    def test_warnings_for_the_idea_that_is_named(self) -> None:
        self.add_limits()
        self.assertEqual(self.warnings("IDEA-001"), [])
        self.edit("three", "five")
        self.assertEqual(
            self.warnings("IDEA-001"), [("I-2", "what it rests on in S-1 (Limits) has changed · It sets the number.")]
        )
        self.assertEqual(self.warnings(), [])
        self.policy.write_text("# Policy\n", encoding="utf-8")
        self.assertIn("S-1 (Limits) is no longer there", self.warnings("IDEA-001")[0][1])
        self.policy.unlink()
        self.assertIn("S-1 (Limits) is in a file that is no longer there", self.warnings("IDEA-001")[0][1])

    def test_no_warning_for_an_idea_from_before_release_5(self) -> None:
        """It has no source to name: `idea sources` shows what its upgrade would make of them."""
        old = "I-1 — three\n`imported` · docs/none.md, Limits · 2026-11-01"
        self.r.write_raw("IDEA-002", make_idea("IDEA-002", release=4, I=[old]))
        self.r.commit()
        self.assertEqual(self.warnings("IDEA-002"), [])

    def test_lines_that_moved_are_no_warning(self) -> None:
        self.add(source(1, "Policy", "`docs/policy.md`"), insight(1, "wait", "lines 9–9"))
        self.edit("## Rules\n", "## Rules\n\nNew.\n")
        self.assertEqual(self.states(), ["moved"])
        self.assertEqual(self.warnings("IDEA-001"), [])


class ForgetTest(Looking):
    def copies(self) -> list[Path]:
        return sorted((self.r.ideas / ".sources").glob("*.txt"))

    def forget(self, name: str = "S-1") -> int:
        code, out, err = self.r.run("sources", "IDEA-001", "--forget", name)
        self.assertEqual(code, 0, (out, err))
        return out["deleted"]

    def test_every_copy_goes_and_every_command_goes_on(self) -> None:
        self.add_limits()
        first = f"IMPORT-{self.number:03d}"
        self.edit("three", "five")
        self.add(source(1, "Policy", "`docs/policy.md`"), cite("I-2", passage="Rules", why="The pause adds up."))
        self.assertEqual(len(self.copies()), 2)
        self.assertEqual(self.forget(), 2)
        self.assertEqual(self.copies(), [])
        self.assertEqual(self.forget(), 0)
        self.assertNotIn("copy", self.look()[0])
        self.assertIn("text not in this checkout", self.r.run("passages", "IDEA-001", "I-2")[1])
        for command in (
            ["check", "IDEA-001"],
            ["status"],
            ["review-bundle", "IDEA-001"],
            ["undo", f"IMPORT-{self.number:03d}"],
            ["stage", "IDEA-001", "--withdraw-from", first],
        ):
            code, out, err = self.r.run(*command, session="s1")
            self.assertEqual(code, 0, (command, out, err))

    def test_refused_while_an_import_waits_on_it(self) -> None:
        self.add_limits()
        self.staged(source(1, "Another", "`docs/policy.md`"), insight(1, "again", "Rules"))
        self.assertIn(f"IMPORT-{self.number:03d} is waiting", self.refusal("--forget", "S-1"))
        self.assertEqual(len(self.copies()), 1)
        self.discard()
        self.assertEqual(self.forget(), 1)

    def test_refused_while_a_hostile_review_keeps_it(self) -> None:
        self.add_limits()
        args = ["stage", "IDEA-001", "--hostile", "--source", "S-1", str(self.policy)]
        code, out, err = self.r.run(*args, session="s1")
        self.assertEqual(code, 0, (out, err))
        self.assertIn(f"{out['import']} is waiting", self.refusal("--forget", "S-1"))
        self.assertEqual(self.r.run("discard", out["import"])[0], 0)
        self.assertEqual(self.forget(), 1)

    def test_refused_while_an_import_that_read_it_again_waits(self) -> None:
        self.add_limits()
        self.edit("three", "five")
        self.staged(source(1, "Another", "`docs/policy.md`"), insight(1, "five", "Limits"))
        self.assertIn(f"IMPORT-{self.number:03d} is waiting", self.refusal("--forget", "S-1"))
        self.assertEqual(len(self.copies()), 2)

    def test_a_reading_that_nothing_cites_goes_too(self) -> None:
        self.add_limits()
        self.edit("three", "five")
        self.write("docs/other.md", "Other.\n")
        self.add(
            source(1, "Again", "`docs/policy.md`"),
            source(2, "Other", "`docs/other.md`"),
            insight(1, "other", "whole document", name="S-new2"),
        )
        self.assertEqual(len(self.copies()), 3)
        self.assertEqual(self.forget(), 2)
        self.assertEqual([copy.read_text(encoding="utf-8") for copy in self.copies()], ["Other.\n"])

    def test_two_sources_with_one_title(self) -> None:
        self.add_limits()
        self.write("docs/other.md", "Other.\n")
        self.add(source(1, "Policy", "`docs/other.md`"), insight(1, "other", "whole document"))
        rows = {row["source"]: (self.r.root / row["copy"]).read_text(encoding="utf-8") for row in self.look()}
        self.assertEqual(rows, {"S-1": POLICY, "S-2": "Other.\n"})
        self.assertEqual(self.forget("S-2"), 1)
        self.assertEqual([copy.read_text(encoding="utf-8") for copy in self.copies()], [POLICY])

    def test_the_newest_whole_copy_is_named(self) -> None:
        self.add_limits()
        self.edit("three", "five")
        self.add(source(1, "Policy", "`docs/policy.md`"), cite("I-2", passage="Rules", why="The pause adds up."))
        newest = self.r.root / self.look()[0]["copy"]
        self.assertIn("five", newest.read_text(encoding="utf-8"))
        newest.write_text("cut short", encoding="utf-8")
        self.assertEqual((self.r.root / self.look()[0]["copy"]).read_text(encoding="utf-8"), POLICY)

    def test_refused_while_a_record_cannot_be_read(self) -> None:
        self.add_limits()
        record = self.r.ideas / ".imports" / "merged" / f"IMPORT-{self.number:03d}" / "record.json"
        whole = record.read_text(encoding="utf-8")
        damaged = json.dumps({**json.loads(whole), "sources": None})
        mine = self.write("notes.txt", "Mine.\n")
        path = os.path.relpath(mine, self.r.ideas / ".sources").removesuffix(".txt")
        outside = json.dumps({**json.loads(whole), "sources": [{"source": "S-1", "title": "Policy", "text": path}]})
        for text in (
            "",
            whole[:40],
            "[]",
            damaged,
            json.dumps({**json.loads(whole), "sources": [{"text": "x"}]}),
            outside,
        ):
            with self.subTest(text[:20]):
                record.write_text(text, encoding="utf-8")
                self.assertIn(f"the record of IMPORT-{self.number:03d} cannot be read", self.refusal("--forget", "S-1"))
                self.assertEqual((len(self.copies()), mine.exists()), (1, True))
                self.look()
                self.assertEqual(self.r.run("status")[0], 0)
        self.assertEqual(self.r.run("undo", f"IMPORT-{self.number:03d}", "--forget")[0], 0)
        self.assertEqual((self.copies(), self.forget()), ([], 0))

    def test_refused_while_a_waiting_import_cannot_be_read(self) -> None:
        self.add_limits()
        self.staged(source(1, "Policy", "`docs/policy.md`"), insight(1, "wait", "Rules"))
        sfile(self.r, self.number).write_text("cut", encoding="utf-8")
        self.assertIn(f"IMPORT-{self.number:03d} cannot be read", self.refusal("--forget", "S-1"))

    def test_refused_while_a_merged_hostile_review_keeps_it(self) -> None:
        self.add_limits()
        args = ["stage", "IDEA-001", "--hostile", "--source", "S-1", str(self.policy)]
        import_id = self.r.run(*args, session="s1")[1]["import"]
        kept = self.r.ideas / ".imports" / "merged" / f"IMPORT-{self.number:03d}" / "undo" / "staging-record"
        (self.r.ideas / ".review" / import_id).rename(kept)
        self.assertEqual(self.r.run("discard", import_id)[0], 0)
        self.assertIn("the record of the hostile review", self.refusal("--forget", "S-1"))
        names = kept / "sources" / "sources.json"
        for text in ("null", "[]", '{"1": {}}', '{"1": {"name": ["S-2"]}}', '{"x": {"name": "S-2"}}', "cut"):
            with self.subTest(text):
                names.write_text(text, encoding="utf-8")
                self.assertIn("sources.json is damaged", self.refusal("--forget", "S-1"))

    def test_by_title_when_the_number_is_another_now(self) -> None:
        self.add_limits()
        other = self.write("docs/other.md", "Other.\n")
        text = self.r.read("IDEA-001").replace(
            "**S-1 — Policy**", "**S-1 — Other**\n*address:* `docs/other.md`\n*type:* note\n\n**S-2 — Policy**"
        )
        self.r.write_raw("IDEA-001", text.replace("S-1, Limits", "S-2, Limits"))
        self.assertEqual(self.r.run("adopt", "IDEA-001")[0], 0)
        self.assertTrue(other.exists())
        self.assertEqual(self.forget("S-1"), 0)
        self.assertEqual(self.forget("S-2"), 1)

    def test_the_bundles_that_hold_the_text_go_too(self) -> None:
        self.staged(source(1, "Policy", "`docs/policy.md`"), insight(1, "three", "Limits"))
        import_id = f"IMPORT-{self.number:03d}"
        self.assertEqual(self.r.run("review-bundle", import_id, session="s1")[0], 0)
        kept = self.r.ideas / ".review" / import_id
        self.assertTrue(list(kept.glob("bundle-*.md")))
        self.merged()
        self.forget()
        holding = [p for p in self.r.ideas.rglob("*") if p.is_file() and "at most three attempts" in p.read_text()]
        self.assertEqual(holding, [])

    def test_refusals(self) -> None:
        self.add_limits()
        self.assertIn("IDEA-001 has no source S-4", self.refusal("--forget", "S-4"))
        self.assertIn("IDEA-001 has no source", self.refusal("--forget", ""))
        code, _out, err = self.r.run("sources", "IDEA-001", "--forget", "S-1", "--source", "S-1", "x")
        self.assertEqual(code, 2, err)
        self.assertFalse(sfile(self.r, 9).exists())


def median_seconds(run: Callable[[], object]) -> float:
    def once() -> float:
        start = time.perf_counter()
        run()
        return time.perf_counter() - start

    return statistics.median(once() for _ in range(5))


@unittest.skipUnless(os.environ.get("IDEA_PERF"), "set IDEA_PERF=1 to run timing tests")
class PerfTest(Looking):
    def test_sources(self) -> None:
        self.many_files()
        self.assertLess(median_seconds(self.look), 0.2)
        self.change_many_files()
        self.assertLess(median_seconds(self.look), 1)


if __name__ == "__main__":
    unittest.main()
