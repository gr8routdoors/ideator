"""Release 5, Phase 2 (idea-sources.md, "Reading a source", "Addresses", "Matching" and "Has a source
changed?"): what `stage` and the commands after it do with the sources of a report, on real files,
clones and texts that the agent gives."""

from __future__ import annotations

import hashlib
import os
import re
import unittest
from collections.abc import Iterable
from pathlib import Path
from typing import Any
from unittest import mock

from tests.helpers import WHY, WIKI, imported, make_idea, temp_repo
from tests.test_addresses import IDENTITY, Clone
from tests.test_addresses import git as run_git
from tests.test_staging import merge, setup, sfile

PAGE = "https://wiki.example.org/pages/4711"
PDF = b"%PDF-1.7\xff\xfe\x00 not text"
LIMITS = "The client allows 100 calls a second.\n\nA batch may hold 50 items.\n"


def source(number: int, title: str, address: str, kind: str = "wiki_page · text/markdown", same_as: str = "") -> str:
    also = f"*same as:* {same_as}\n" if same_as else ""
    return f"**S-new{number} — {title}**\n*address:* {address}\n*type:* {kind}\n{also}"


def cite(entry: str, name: str = "S-new1", passage: str = "whole document", why: str = WHY, **more: str) -> str:
    old = more.get("in_place_of")
    replaced = f" · in place of {old}" if old else ""
    return f"**cite {entry}** · {name}, {passage}{replaced} · {why}\n"


def insight(number: int, headline: str, passage: str, name: str = "S-new1", why: str = WHY, tail: str = "") -> str:
    return f"**I-new{number} — {headline}**\n{imported(passage, name, why=why)}\n{tail}"


class Outcome:
    """What a command gave."""

    def __init__(self, result: tuple[int, Any, str]) -> None:
        self.code, self.out, self.err = result

    @property
    def error(self) -> str:
        return self.out["error"] if self.out else self.err

    @property
    def effects(self) -> dict[str, Any]:
        return self.out

    @property
    def number(self) -> int:
        return int(self.out["id"].rpartition("-")[2])


class Importing(unittest.TestCase):
    """Each test has a repository with IDEA-001 in it, and files beside it."""

    def setUp(self) -> None:
        opened = temp_repo()
        self.r = opened.__enter__()
        self.addCleanup(opened.__exit__, None, None, None)
        self.beside = self.r.root.parent
        setup(self.r)

    def write(self, name: str, content: str | bytes, folder: Path | None = None) -> Path:
        path = (folder or self.r.root) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode("utf-8") if isinstance(content, str) else content)
        return path

    def stage(self, *report: str, given: Iterable[object] = (), target: str = "IDEA-001") -> Outcome:
        args = [str(a) for a in given]
        aim = ["--new"] if target == "new" else [target]
        return Outcome(self.r.run("stage", *aim, *args, stdin="\n".join(report)))

    def staged(self, *report: str, given: Iterable[object] = (), target: str = "IDEA-001") -> Outcome:
        done = self.stage(*report, given=given, target=target)
        self.assertEqual(done.code, 0, (done.out, done.err))
        self.number = done.number
        return done

    def file(self) -> str:
        """The staging file of the last import."""
        return sfile(self.r, self.number).read_text(encoding="utf-8")

    def discard(self) -> None:
        code, out, err = self.r.run("discard", f"IMPORT-{self.number:03d}")
        self.assertEqual(code, 0, (out, err))

    def refused(self, *report: str, why: str, given: Iterable[object] = ()) -> str:
        done = self.stage(*report, given=given)
        self.assertEqual(done.code, 1, done.out)
        self.assertIn(why, done.error)
        self.assertFalse((self.r.ideas / ".sources").exists() and any((self.r.ideas / ".sources").iterdir()))
        self.assertFalse(sfile(self.r).exists())
        return done.error

    def merged(self, number: int | None = None) -> Any:
        code, out, err = merge(self.r, n=number or self.number)
        self.assertEqual(code, 0, (out, err))
        return out

    def record(self, *report: str, given: Iterable[object] = ()) -> Outcome:
        args = [str(a) for a in given]
        return Outcome(self.r.run("record", f"IMPORT-{self.number:03d}", *args, stdin="\n".join(report)))

    def replaced(self, item: str, report: str) -> Outcome:
        done = Outcome(self.r.run("replace", f"IMPORT-{self.number:03d}", "--item", item, stdin=report))
        self.assertEqual(done.code, 0, (done.out, done.err))
        return done

    def sources(self) -> str:
        """The idea's Sources section."""
        return self.r.read("IDEA-001").partition("\n## Sources\n")[2].partition("\n## ")[0].strip()

    def entry(self, ident: str) -> str:
        """An entry of the idea, whole."""
        text = self.r.read("IDEA-001")
        found = re.search(rf"^\*\*{ident} — .*?(?=\n\n\*\*|\n\n#|\Z)", text, re.MULTILINE | re.DOTALL)
        assert found is not None, ident
        return found.group()


class RefusedTest(Importing):
    def test_all_problems_in_one_report(self) -> None:
        error = self.refused(
            source(1, "A page", "`docs/nowhere.md`"),
            source(2, "On the web", PAGE),
            source(4, "Retry", "`docs/retry.md`"),
            source(5, "Odd", "https://x.example/a b"),
            cite("A-1", "S-new9"),
            cite("A-1", "S-new4", "Nothing here"),
            "**cite A-1** · S-new4, Limits\n",
            why="report line 1: S-new1: there is no file `docs/nowhere.md` in this repository",
        )
        for problem in (
            "line 5: S-new2: the writer cannot open it: give its text, --source S-new2 PATH",
            "line 13: S-new5: an address is a path in backticks, a URL with no space in it",
            "line 17: A-1 cites S-new9, which is not staged",
            'line 19: A-1: S-new4 has no "Nothing here". Cite a heading by its text, or lines',
            "line 21: A-1 cites S-new4 with no reason: say why it rests on this passage",
        ):
            self.assertIn(problem, error)
        self.assertEqual(len(error.splitlines()), 6)

    def test_citations(self) -> None:
        page = source(1, "Retry", "`docs/retry.md`")
        lines = self.write("docs/twice.md", "same\nother\nsame\n")
        for item, why in (
            (cite("A-1", "Retry solutioning"), "give the document as a source, **S-new1"),
            (insight(1, "x", "Limits", tail="\n") + cite("I-new1"), "add an *also in:* line to I-new1"),
            (cite("A-1", "S-1"), "a cite names a staged source"),
            (cite("A-1", passage="Limits").strip() + " · in place of S-1, Limits\n", "a reason must not contain ' · '"),
            (cite("A-1", passage="lines 90–99"), "S-new1"),
            (
                insight(1, "x", "Limits", why="in place of S-1, it"),
                "its citation takes the place of none: use **cite**",
            ),
        ):
            with self.subTest(why):
                self.refused(page, item, why=why)
        self.refused(source(1, "Twice", "`docs/twice.md`"), cite("A-1", passage="lines 1–1"), why="line")
        lines.unlink()

    def test_numbers(self) -> None:
        page = source(1, "Retry", "`docs/retry.md`")
        self.refused(page, source(1, "Again", "`docs/retry.md`"), cite("A-1"), why="S-new1 is taken; the next unused")
        self.staged(page, cite("A-1"))
        again = self.record(source(1, "Again", "`docs/retry.md`"), cite("A-2"))
        self.assertIn("S-new1 is taken; the next unused is S-new2", again.error)

    def test_a_file_of_the_ideas_folder(self) -> None:
        path = self.r.path("IDEA-001").relative_to(self.r.root)
        self.refused(source(1, "Idea", f"`{path}`"), cite("A-1"), why="a file in the ideas folder is not imported")

    def test_an_empty_text(self) -> None:
        self.write("docs/empty.md", " \n\n")
        self.refused(source(1, "Empty", "`docs/empty.md`"), cite("A-1"), why="its text is empty")

    def test_a_file_that_is_not_here(self) -> None:
        there = (self.beside / "gone.md").as_uri()
        self.refused(source(1, "Gone", there), cite("A-1"), why="S-new1")


class OptionsTest(Importing):
    """The table of what the agent gives for a source, and each option where it is refused."""

    def test_the_text_of_a_page(self) -> None:
        text = self.write("page.md", LIMITS, self.beside)
        done = self.staged(source(1, "Limits", PAGE), cite("A-1"), given=["--source", "S-new1", text])
        self.assertEqual(
            done.effects["sources"], [{"staged": "S-new1", "source": "S-1", "how": "new", "address": PAGE}]
        )
        self.assertIn(" · given\n", self.file())

    def test_a_file_that_is_not_text(self) -> None:
        """In the repository, elsewhere on this machine, and downloaded from a web address."""
        text = self.write("report.txt", LIMITS, self.beside)
        here = self.write("docs/report.pdf", PDF)
        away = self.write("away/report.pdf", PDF, self.beside)
        whole = "file sha256:" + hashlib.sha256(PDF).hexdigest()[:16]
        given = ["--source", "S-new1", text]
        self.refused(
            source(1, "Report", "`docs/report.pdf`", "report · application/pdf"), cite("A-1"), why="give its text"
        )
        for address, options, stored in (
            ("`docs/report.pdf`", given, "`docs/report.pdf`"),
            (here.as_uri(), given, "`docs/report.pdf`"),
            (away.as_uri(), given, "none · the file report.pdf"),
            ("https://example.org/report.pdf", [*given, "--file", "S-new1", away], "https://example.org/report.pdf"),
        ):
            with self.subTest(address):
                item = cite("A-1", passage="lines 1–1")
                done = self.staged(source(1, "Report", address, "report · application/pdf"), item, given=options)
                self.assertEqual(done.effects["sources"][0]["address"], stored)
                self.assertIn(whole, self.file())
                self.discard()

    def test_a_downloaded_text(self) -> None:
        text = self.write("raw.md", LIMITS, self.beside)
        address = "https://github.com/acme/platform/blob/HEAD/docs/limits.md"
        self.staged(source(1, "Limits", address), cite("A-1"), given=["--file", "S-new1", text])
        self.assertNotIn(" · given\n", self.file())

    def test_a_text_in_scratch_is_marked_as_given(self) -> None:
        text = self.write(".scratch/raw.md", LIMITS, self.r.ideas)
        self.staged(source(1, "Limits", PAGE), cite("A-1"), given=["--file", "S-new1", text])
        self.assertIn(" · given\n", self.file())
        self.assertFalse(text.exists())
        added = self.record(cite("A-2", passage="lines 1–1"))
        self.assertEqual(added.code, 0, added.out)

    def test_refused(self) -> None:
        text = self.write("page.md", LIMITS, self.beside)
        binary = self.write("page.pdf", PDF, self.beside)
        self.write("docs/report.pdf", PDF)
        note, web = source(1, "Retry", "`docs/retry.md`"), source(1, "Limits", PAGE)
        report = source(1, "Report", "`docs/report.pdf`")
        paste = source(1, "Paste", "none · pasted by Kim")
        for page, options, why in (
            (note, ["--source", "S-new1", text], "the writer reads this file itself: leave --source and --file out"),
            (note, ["--file", "S-new1", text], "the writer reads this file itself"),
            (report, ["--file", "S-new1", binary], "leave --file out, and give its text with --source"),
            (web, ["--file", "S-new1", text, "--source", "S-new1", text], "leave --source out"),
            (web, ["--file", "S-new1", binary], "it is not a text file: give its text"),
            (web, ["--source", "S-new1", binary], "is not text in UTF-8"),
            (web, ["--source", "S-new1", self.beside / "none.md"], "cannot be read"),
            (paste, ["--file", "S-new1", text], "a text with no address has no file"),
            (web, ["--source", "S-new2", text], "the report has no source S-new2, for which a file is given"),
        ):
            with self.subTest(why):
                self.refused(page, cite("A-1"), given=options, why=why)

    def test_a_newer_text_is_another_source(self) -> None:
        text = self.write("page.md", LIMITS, self.beside)
        self.staged(source(1, "Limits", PAGE), cite("A-1"), given=["--source", "S-new1", text])
        again = self.record(cite("A-2"), given=["--source", "S-new1", text])
        self.assertIn("S-new1 was read when it was staged", again.error)


class MatchTest(Importing):
    def page(self, text: str = LIMITS) -> list[object]:
        return ["--source", "S-new1", self.write("page.md", text, self.beside)]

    def how(self, done: Outcome) -> list[tuple[str, str, str]]:
        return [(m["staged"], m["source"], m["how"]) for m in done.effects["sources"]]

    def shown(self) -> str:
        """The Sources line of Effects in the staging file."""
        return next(x for x in self.file().splitlines() if "S-new1 →" in x)

    def test_known_by_address(self) -> None:
        self.staged(source(1, "Limits", PAGE), cite("A-1"), given=self.page())
        self.merged()
        done = self.staged(source(1, "Limits, newer", f"{PAGE}#x"), cite("A-2"), given=self.page())
        self.assertEqual(self.how(done), [("S-new1", "S-1", "known")])
        self.merged()
        self.assertEqual(self.sources(), f"**S-1 — Limits**\n*address:* {PAGE}\n*type:* wiki_page · text/markdown")

    def test_same_as(self) -> None:
        self.staged(source(1, "Limits", PAGE), cite("A-1"), given=self.page())
        self.merged()
        moved = source(1, "Limits", "https://new.example.org/limits", same_as="S-1")
        done = self.staged(moved, cite("A-2"), given=self.page())
        self.assertEqual(self.how(done), [("S-new1", "S-1", "known")])
        self.merged()
        self.assertIn(f"*address:* https://new.example.org/limits\n*also at:* {PAGE}", self.sources())
        back = self.staged(source(1, "Limits", PAGE), cite("A-3"), given=self.page())
        self.assertEqual(self.how(back), [("S-new1", "S-1", "known")])
        self.merged()
        self.assertIn(f"*address:* {PAGE}\n*also at:* https://new.example.org/limits", self.sources())
        paste = self.staged(source(1, "Limits", "none · pasted by Kim", same_as="S-1"), cite("A-4"), given=self.page())
        self.assertEqual(self.how(paste), [("S-new1", "S-1", "known")])
        self.merged()
        self.assertNotIn("Kim", self.sources())

    def test_same_as_refused(self) -> None:
        self.staged(source(1, "Limits", PAGE), cite("A-1"), given=self.page())
        self.merged()
        other = source(1, "Other", "https://o.example/a", same_as="S-4")
        self.assertIn(
            "same as S-4, which the idea does not have", self.stage(other, cite("A-2"), given=self.page()).error
        )
        self.staged(source(1, "Other", "https://o.example/a"), cite("A-2"), given=self.page())
        self.merged()
        both = source(1, "Other", "https://o.example/a", same_as="S-1")
        self.assertIn("its address is that of Other (S-2)", self.stage(both, cite("A-2"), given=self.page()).error)

    def test_like_another(self) -> None:
        self.write("docs/limits.md", LIMITS)
        self.write("notes/limits.md", LIMITS)
        self.staged(source(1, "Limits", "`docs/limits.md`"), cite("A-1"))
        self.merged()
        done = self.staged(source(1, "Something", "`notes/limits.md`"), cite("A-2"))
        self.assertEqual(self.how(done), [("S-new1", "S-2", "new")])
        self.assertIn("(new, same file name as S-1)", self.shown())
        self.discard()
        self.staged(source(1, "Limits", PAGE), cite("A-2"), given=self.page())
        self.assertIn("(new, same title as S-1)", self.shown())

    def test_two_staged_with_one_address(self) -> None:
        """In an idea, and in a new idea."""
        page = self.page()
        newer = ["--source", "S-new2", self.write("newer.md", LIMITS + "\nMore.\n", self.beside)]
        both = [source(1, "Limits", PAGE), source(2, "Limits", PAGE)]
        done = self.staged(*both, cite("A-1"), cite("A-2", "S-new2"), given=[*page, *newer])
        self.assertEqual(self.how(done), [("S-new1", "S-1", "new"), ("S-new2", "S-1", "known")])
        self.merged()
        self.assertEqual(self.sources().count("**S-"), 1)
        entries = [insight(1, "One", "lines 1–1"), insight(2, "Two", "lines 1–1", "S-new2")]
        args = ["stage", "--new", "--title", "Limits", "--problem", "What holds?", "--resolves-into", "adr"]
        code, out, err = self.r.run(*args, *map(str, [*page, *newer]), stdin="\n".join([*both, *entries]))
        self.assertEqual(code, 0, (out, err))
        self.assertEqual([m["source"] for m in out["sources"]], ["S-1", "S-1"])

    def test_generated_is_noted_on_a_known_source(self) -> None:
        self.staged(source(1, "Limits", PAGE), cite("A-1"), given=self.page())
        self.merged()
        kind = "wiki_page · text/markdown · generated"
        self.staged(source(1, "Limits", PAGE, kind), cite("A-2"), given=self.page())
        self.merged()
        self.assertIn(f"*type:* {kind}", self.sources())

    def test_a_known_source_of_an_unknown_type(self) -> None:
        for before in ("unknown", "unknown · text/markdown"):
            text = make_idea(S=[f"S-1 — Limits\n*address:* {PAGE}\n*type:* {before}"], A=["A-1 — a", "A-2 — b"])
            self.r.write_raw("IDEA-001", text)
            self.r.commit()
            self.staged(source(1, "Limits", PAGE), cite("A-1"), given=self.page())
            self.merged()
            self.assertIn("*type:* wiki_page · text/markdown", self.sources())

    def test_a_staged_source_that_nobody_cites(self) -> None:
        page = self.page()
        self.staged(source(1, "Limits", PAGE), source(2, "Retry", "`docs/retry.md`"), cite("A-1", "S-new2"), given=page)
        self.assertIn("**S-new1 — Limits**", self.file())
        self.merged()
        self.assertEqual(self.sources().count("**S-"), 1)
        self.assertIn("**S-1 — Retry**", self.sources())

    def test_a_renamed_file(self) -> None:
        self.write("docs/limits.md", LIMITS)
        self.staged(source(1, "Limits", "`docs/limits.md`"), cite("A-1"))
        self.merged()
        (self.r.root / "docs/limits.md").rename(self.r.root / "docs/quotas.md")
        self.staged(source(1, "Limits", "`docs/quotas.md`", same_as="S-1"), cite("A-2"))
        self.merged()
        self.assertIn("*address:* `docs/quotas.md`\n*also at:* `docs/limits.md`", self.sources())

    def test_another_import_merged_in_between(self) -> None:
        """A new source with another number was approved as it is; one that turns out to be known was not."""
        self.staged(source(1, "Limits", PAGE), cite("A-1"), given=self.page())
        first = self.number
        self.staged(source(1, "Limits", PAGE), cite("A-2"), given=self.page())
        second = self.number
        self.staged(source(1, "Retry", "`docs/retry.md`"), cite("A-3"))
        self.merged()
        self.merged(first)
        self.assertIn("**S-2 — Limits**", self.sources())
        code, out, _err = merge(self.r, n=second)
        self.assertEqual((code, out["effects_changed"]), (1, True))
        self.assertIn(f"S-new1 → S-2 (known) · {PAGE}", str(out["added"]))
        self.merged(second)

    def test_same_as_a_source_whose_address_is_taken_in_between(self) -> None:
        self.staged(source(1, "Limits", PAGE), cite("A-1"), given=self.page())
        self.merged()
        moved = "https://new.example.org/limits"
        self.staged(source(1, "Limits", moved, same_as="S-1"), cite("A-2"), given=self.page())
        first = self.number
        self.staged(source(1, "Other", moved), cite("A-3"), given=self.page())
        self.merged()
        self.assertEqual(self.sources().count("**S-"), 2)
        code, out, _err = merge(self.r, n=first)
        self.assertEqual(code, 1)
        self.assertIn("its address is that of Other (S-2)", str(out))


class CitationTest(Importing):
    def setUp(self) -> None:
        super().setUp()
        self.page = self.write("docs/limits.md", LIMITS)
        self.limits = source(1, "Limits", "`docs/limits.md`")

    def test_a_hash_in_a_report_is_ignored(self) -> None:
        line = "**cite A-1** · S-new1, lines 1–1 · sha256:0123456789abcdef · It gives the rate.\n"
        self.staged(self.limits, line)
        text = self.file()
        self.assertNotIn("0123456789abcdef", text)
        self.assertRegex(text, r"\*\*cite A-1\*\* · S-new1, lines 1–1 · sha256:[0-9a-f]{16} · It gives the rate\.")

    def test_a_file_edited_between_the_commands(self) -> None:
        self.staged(self.limits, cite("A-1", passage="lines 1–1"))
        self.page.write_text("Another rule.\n", encoding="utf-8")
        gone = self.record(cite("A-2", passage="lines 1–1"))
        self.assertEqual(gone.code, 0, gone.out)
        wrong = self.record(cite("A-3", passage="lines 40–41"))
        self.assertIn("`docs/limits.md` has changed since it was read: to cite it as it is now", wrong.error)
        self.merged()
        pins = {re.findall(r"sha256:[0-9a-f]{16}", self.entry(e))[0] for e in ("A-1", "A-2")}
        self.assertEqual(len(pins), 1)

    def test_the_date_is_the_day_it_was_read(self) -> None:
        with mock.patch.dict(os.environ, {"IDEA_TODAY": "2026-12-20"}):
            self.staged(self.limits, cite("A-1"))
        with mock.patch.dict(os.environ, {"IDEA_TODAY": "2026-12-22"}):
            self.merged()
        self.assertIn(" · 2026-12-20 · ", self.entry("A-1"))

    def test_a_repeated_citation(self) -> None:
        """An entry that corrects one of the idea's has that one's citation, word for word."""
        self.staged(self.limits, insight(1, "The client allows 100 calls.", "lines 1–1"))
        created = self.merged()["created"]["I-new1"]
        cited = self.entry(created).splitlines()[1].partition("`imported` · ")[2]
        entry = f"**I-new1 — The client allows 100 calls a second.**\n`imported` · {cited}\n"
        done = self.stage(f"**withdraw {created}** · Devon · it said too little\n", entry)
        self.assertEqual(done.code, 0, done.out)
        changed = self.stage(entry.replace("sha256:", "sha256:0"))
        self.assertEqual(changed.code, 1)
        other = self.stage(entry.replace(WHY, "Another reason."))
        self.assertIn("word for word but for its 'in place of'", other.error)

    def test_a_scratch_file_gone_after_staging(self) -> None:
        text = self.write(".scratch/page.md", LIMITS, self.r.ideas)
        self.staged(source(1, "Limits", PAGE), cite("A-1"), given=["--source", "S-new1", text])
        self.assertFalse(text.exists())
        self.assertEqual(self.record(cite("A-2", passage="lines 1–1")).code, 0)
        self.merged()

    def test_the_copy_gone(self) -> None:
        self.staged(self.limits, cite("A-1"))
        for copy in (self.r.ideas / ".sources").iterdir():
            copy.unlink()
        done = self.record(cite("A-2"))
        self.assertIn("the text of S-new1 is no longer in this checkout: stage the source again", done.error)


class AddressTest(Importing):
    """Files in clones and links to a host, and the one source that they are."""

    def clone(self) -> Clone:
        settings = {"GIT_CONFIG_GLOBAL": str(self.beside / "gitconfig"), "GIT_CONFIG_NOSYSTEM": "1", **IDENTITY}
        changed = mock.patch.dict(os.environ, settings)
        changed.start()
        self.addCleanup(changed.stop)
        base = self.beside / "clones"
        base.mkdir()
        return Clone(base)

    def address(self, done: Outcome) -> str:
        return done.out["sources"][0]["address"]

    def test_one_file_however_it_is_reached(self) -> None:
        there = self.clone()
        page = "https://github.com/acme/platform/blob/HEAD/docs/a.md"
        done = self.staged(source(1, "A", there.file()), cite("A-1"))
        self.assertEqual(self.address(done), page)
        self.assertIn("default branch taken to be `main`", self.file())
        self.assertNotIn("clones", self.file())
        self.replaced("C-1", cite("A-1", passage="lines 1–1"))
        self.assertIn("default branch taken to be `main`", self.file())
        self.merged()
        text = self.write("raw.md", "one\n", self.beside)
        given = ["--file", "S-new1", text]
        second = self.beside / "second"
        run_git(self.beside, "clone", "-q", str(there.upstream), str(second))
        run_git(second, "remote", "set-url", "origin", "https://github.com/acme/platform")
        for reached, options in (
            ((second / "docs/a.md").as_uri(), []),
            ("https://github.com/acme/platform/blob/main/docs/a.md?plain=1#L1 · default branch `main`", given),
            ("git@github.com:acme/platform.git · `docs/a.md` · default branch", given),
        ):
            with self.subTest(reached):
                done = self.staged(source(1, "A", reached), cite("A-2"), given=options)
                self.assertEqual((done.out["sources"][0]["how"], self.address(done)), ("known", page))
                self.discard()

    def test_two_branches_are_two_sources(self) -> None:
        there = self.clone()
        self.staged(source(1, "A", there.file()), cite("A-1"))
        self.merged()
        other = source(1, "A", f"{there.file()} · branch `release/2`")
        done = self.staged(other, cite("A-2"))
        self.assertEqual(done.out["sources"][0]["how"], "new")
        self.assertEqual(self.address(done), "https://github.com/acme/platform/blob/release%2F2/docs/a.md")
        self.assertIn("same file name as S-1", self.file())
        self.merged()
        both = source(1, "A", f"{there.file()} · branch `release/2`", same_as="S-1")
        self.assertIn("its address is that of A (S-2)", self.stage(both, cite("A-3")).error)

    def test_a_server_that_nobody_knows(self) -> None:
        """Over SSH and over HTTPS nothing says that it is one file."""
        there = self.clone()
        there.points_at("git@git.corp.example:finance/billing.git")
        self.staged(source(1, "A", there.file()), cite("A-1"))
        self.merged()
        there.points_at("https://git.corp.example/finance/billing.git")
        done = self.staged(source(1, "A", there.file()), cite("A-2"))
        self.assertEqual(done.out["sources"][0]["how"], "new")
        self.assertIn("same file name as S-1", self.file())

    def test_a_clone_that_names_nothing(self) -> None:
        there = self.clone()
        there.points_at("/srv/git/platform")
        done = self.staged(source(1, "A", there.file()), cite("A-1"))
        self.assertEqual(self.address(done), "none · the file a.md")
        self.assertIn("a teammate", done.out["sources"][0]["why"])

    def test_this_repository_by_its_url(self) -> None:
        self.r.git("remote", "add", "origin", "https://github.com/acme/ideas.git")
        self.r.commit()
        link = "https://github.com/acme/ideas/blob/HEAD/docs/retry.md"
        same = self.write("same.md", WIKI.text, self.beside)
        done = self.staged(source(1, "Retry", link), cite("A-1"), given=["--file", "S-new1", same])
        self.assertEqual(self.address(done), "`docs/retry.md`")
        self.assertNotIn(" · given", self.file())
        self.discard()
        other = self.write("other.md", LIMITS, self.beside)
        wrong = self.stage(source(1, "Retry", link), cite("A-1"), given=["--file", "S-new1", other])
        self.assertIn("what was read is not what the file here holds", wrong.error)

    def test_a_file_uri_in_the_repository(self) -> None:
        for name in ("docs/a b.md", "docs/Größe #1.md", "docs/__init__.md"):
            with self.subTest(name):
                path = self.write(name, LIMITS)
                done = self.staged(source(1, "Limits", path.as_uri()), cite("A-1"))
                self.assertEqual(self.address(done), f"`{name}`")
                self.assertNotIn("%", self.file().partition("## Sources")[2])
                self.discard()

    def test_a_source_from_before_the_upgrade(self) -> None:
        """Its name was the `file://` URI of a file in a clone, which the writer now turns into a page."""
        there = self.clone()
        old = f"I-9 — One.\n`imported` · {there.file()}, whole document · 2026-12-01"
        self.r.write_raw("IDEA-002", make_idea("IDEA-002", release=4, I=[old]))
        self.r.run("adopt", "IDEA-002")
        self.r.run("status")
        done = self.staged(source(1, "A", there.file()), cite("I-9"), target="IDEA-002")
        self.assertIn("*same as:* S-1", self.file())
        self.assertEqual(done.out["sources"][0]["how"], "known")
        self.assertEqual(self.record(cite("I-9", passage="lines 1–1")).code, 0)
        self.merged()
        self.assertIn("*address:* https://github.com/acme/platform/blob/HEAD/docs/a.md", self.r.read("IDEA-002"))


class CitingAgainTest(Importing):
    def setUp(self) -> None:
        super().setUp()
        self.page = self.write("docs/limits.md", LIMITS)
        self.limits = source(1, "Limits", "`docs/limits.md`")
        self.staged(self.limits, cite("A-1", passage="lines 1–1", why="It gives the rate."), cite("A-2"))
        self.merged()
        self.old = self.cited("A-1", 0)

    def cited(self, entry: str, number: int) -> str:
        """The source, the passage and the pin of a citation of an entry."""
        lines = [x for x in self.entry(entry).splitlines() if x.startswith("*also in:* S-")]
        return " · ".join(lines[number].removeprefix("*also in:* ").split(" · ")[:2])

    def again(self, **more: str) -> str:
        given = {"passage": "lines 1–1", "why": "It still gives the rate.", "in_place_of": self.old, **more}
        return cite("A-1", **given)

    def test_a_change_warns_with_the_reason(self) -> None:
        self.page.write_text(LIMITS.replace("100", "80"), encoding="utf-8")
        done = self.staged(self.limits, cite("A-3"))
        self.assertIn(
            "S-new1, read 2026-12-15: what A-1 rests on (lines 1–1) has changed · It gives the rate.",
            done.out["warnings"],
        )
        self.assertEqual(sum("rests on" in w for w in done.out["warnings"]), 2)
        settled = self.record(self.again())
        self.assertEqual([w for w in settled.out["warnings"] if "A-1" in w], [])
        self.merged()
        self.assertIn(f"· in place of {self.old} · It still gives the rate.", self.entry("A-1"))
        self.page.write_text(LIMITS, encoding="utf-8")
        back = self.staged(self.limits, cite("A-4"))
        self.assertEqual(len([w for w in back.out["warnings"] if "what A-1 rests on" in w]), 1)
        self.assertEqual([w for w in back.out["warnings"] if "what A-2 rests on" in w], [])

    def test_no_warning_for_an_entry_that_no_longer_stands(self) -> None:
        self.page.write_text(LIMITS.replace("100", "80"), encoding="utf-8")
        done = self.staged(self.limits, cite("A-3"), "**withdraw A-1** · Devon · the rate is another\n")
        self.assertEqual([w for w in done.out["warnings"] if "what A-1 rests on" in w], [])

    def test_a_passage_that_is_gone(self) -> None:
        self.page.write_text("Nothing.\n", encoding="utf-8")
        done = self.staged(self.limits, cite("A-3"))
        self.assertTrue([w for w in done.out["warnings"] if "what A-1 rests on (lines 1–1)" in w], done.out["warnings"])

    def test_refused(self) -> None:
        self.page.write_text(LIMITS.replace("100", "80"), encoding="utf-8")
        for report, why in (
            (self.again(in_place_of="S-1, lines 3–3 · sha256:0123456789abcdef"), "A-1"),
            (self.again(in_place_of="S-2, lines 1–1"), "A-1"),
        ):
            with self.subTest(report):
                done = self.stage(self.limits, report)
                self.assertEqual(done.code, 1, done.out)
                self.assertIn(why, done.error)
        self.staged(self.limits, self.again())
        self.merged()
        self.assertIn("A-1", self.stage(self.limits, self.again()).error)

    def test_the_same_passage_as_it_was(self) -> None:
        done = self.stage(self.limits, self.again())
        self.assertEqual(done.code, 1, done.out)
        more = self.staged(self.limits, cite("A-1", passage="lines 1–1", why="It also names the unit."))
        self.assertEqual([w for w in more.out["warnings"] if "rests on" in w], [])
        self.merged()
        self.assertEqual(self.entry("A-1").count("S-1, lines 1–1 · "), 2)

    def test_two_imports_that_cite_one_entry_again(self) -> None:
        self.page.write_text(LIMITS.replace("100", "80"), encoding="utf-8")
        self.staged(self.limits, self.again())
        first = self.number
        self.page.write_text(LIMITS.replace("100", "60"), encoding="utf-8")
        self.staged(self.limits, self.again())
        self.merged()
        code, out, _err = merge(self.r, n=first)
        self.assertNotEqual(code, 0, out)
        self.assertNotIn("sha256:sha256", self.entry("A-1"))

    def test_an_older_import_merged_late(self) -> None:
        with mock.patch.dict(os.environ, {"IDEA_TODAY": "2026-12-16"}):
            self.staged(self.limits, cite("A-3"))
        first = self.number
        self.page.write_text(LIMITS.replace("100", "80"), encoding="utf-8")
        with mock.patch.dict(os.environ, {"IDEA_TODAY": "2026-12-20"}):
            self.staged(self.limits, self.again())
            self.merged()
            self.number = first
            _code, refused, _err = merge(self.r, n=first)
        self.assertTrue(refused["effects_changed"])
        late = [w for w in refused["added"] if "what A-1 rests on" in w]
        self.assertEqual(len(late), 1, refused["added"])
        self.assertIn("read 2026-12-16 (the idea cites it as read 2026-12-20)", late[0])

    def test_citations_from_before_the_upgrade(self) -> None:
        old = "I-9 — The rate is 100.\n`imported` · Limits, lines 1–1 · 2026-12-01"
        self.r.write_raw("IDEA-002", make_idea("IDEA-002", release=4, I=[old]))
        self.r.run("adopt", "IDEA-002")
        known = source(1, "Limits", "`docs/limits.md`", same_as="S-1")
        done = self.staged(known, cite("I-9", passage="lines 3–3"), target="IDEA-002")
        self.assertTrue(
            [w for w in done.out["warnings"] if "from before sources were pinned" in w], done.out["warnings"]
        )
        kept = self.record(cite("I-9", passage="lines 1–1", in_place_of="S-1, lines 1–1"))
        self.assertEqual([w for w in kept.out["warnings"] if "pinned" in w], [])


class ReplaceTest(Importing):
    def setUp(self) -> None:
        super().setUp()
        self.text = self.write("page.md", LIMITS, self.beside)
        report = [source(1, "Limits", PAGE), cite("A-1", passage="lines 1–1"), insight(1, "One", "lines 3–3")]
        self.staged(*report, given=["--source", "S-new1", self.text])

    def replace(self, report: str, item: str = "S-new1") -> Outcome:
        return Outcome(self.r.run("replace", f"IMPORT-{self.number:03d}", "--item", item, stdin=report))

    def test_a_source(self) -> None:
        before = re.findall(r"sha256:[0-9a-f]+", self.file())
        done = self.replaced("S-new1", source(1, "The limits", "https://wiki.example.org/x?utm_source=mail", "api_doc"))
        self.assertEqual(done.out["sources"][0]["address"], "https://wiki.example.org/x")
        self.assertIn("**S-new1 — The limits**", self.file())
        self.assertIn('["The limits"]', self.file())
        self.assertEqual(re.findall(r"sha256:[0-9a-f]+", self.file()), before)

    def test_to_a_file_here(self) -> None:
        self.write("docs/limits.md", LIMITS)
        self.write("docs/other.md", "Other.\n")
        wrong = self.replace(source(1, "Limits", "`docs/other.md`"))
        self.assertIn("does not hold what was read", wrong.error)
        self.assertIn(" · given\n", self.file())
        self.replaced("S-new1", source(1, "Limits", "`docs/limits.md`"))
        self.assertNotIn(" · given\n", self.file())

    def test_refused(self) -> None:
        page = source(1, "Limits", PAGE)
        self.assertIn("a source keeps its number; head it S-new1", self.replace(page.replace("S-new1", "S-new2")).error)
        self.assertEqual(self.replace(page + "\n" + cite("A-2")).code, 1)
        self.assertEqual(self.replace(source(1, "Limits", "https://x.example/?access_token=abc")).code, 1)
        dropped = Outcome(self.r.run("drop", f"IMPORT-{self.number:03d}", "--items", "S-new1"))
        self.assertEqual(dropped.code, 1)
        self.assertIn("S-new1", dropped.error)

    def test_an_item_keeps_the_source(self) -> None:
        self.replaced("I-new1", insight(1, "Another", "whole document"))
        self.assertIn("S-new1, whole document · sha256:", self.file())
        code, _out, _err = self.r.run("drop", f"IMPORT-{self.number:03d}", "--items", "I-new1")
        self.assertEqual(code, 0)
        self.assertIn("**S-new1 — Limits**", self.file())


class ReasonsTest(Importing):
    """One source for different reasons: each citation stands by itself."""

    WHYS = ("It gives the rate.", "It names the unit.", "It sets the size of a batch.")

    def setUp(self) -> None:
        super().setUp()
        self.page = self.write("docs/limits.md", LIMITS)
        rate, unit, size = self.WHYS
        self.whys = [rate, unit, size, "It backs the estimate.", "It bounds the run."]
        tail = "".join(
            f"*also in:* S-new1, {p} · 2026-12-15 · {w}\n" for p, w in (("lines 1–1", unit), ("lines 3–3", size))
        )
        self.report = [
            source(1, "Limits", "`docs/limits.md`"),
            insight(1, "The client allows 100 calls a second.", "lines 1–1", why=rate, tail=tail),
            insight(2, "A run makes two batches.", "lines 3–3", why=self.whys[3]),
            insight(3, "The run is short.", "lines 3–3", why=self.whys[4]),
        ]

    def counted(self, text: str) -> list[int]:
        return [text.count(why) for why in self.whys]

    def test_all_five_everywhere(self) -> None:
        done = Outcome(self.r.run("stage", "IDEA-001", stdin="\n".join(self.report), session="S1"))
        self.assertEqual(done.code, 0, done.out)
        self.number = done.number
        bundle = (self.r.root / done.out["review"]["bundle"]).read_text(encoding="utf-8")
        for text in (self.file(), bundle.partition("Source passages")[2]):
            self.assertEqual(self.counted(text), [1] * 5)
        self.discard()
        self.staged(*self.report)
        first = self.merged()
        self.assertEqual(self.counted(self.r.read("IDEA-001")), [1] * 5)
        undone = self.r.run("undo", f"IMPORT-{self.number:03d}", "--approved-by", "Devon")
        self.assertEqual(undone[0], 0, undone)
        self.assertEqual(self.counted(self.r.read("IDEA-001")), [0] * 5)
        self.assertEqual(self.counted(self.file()), [1] * 5)
        self.assertEqual(self.merged()["created"], first["created"])
        self.assertEqual(self.counted(self.r.read("IDEA-001")), [1] * 5)

    def test_staged_under_two_names(self) -> None:
        second = [x.replace("S-new1", "S-new2") for x in (self.report[0], self.report[2], self.report[3])]
        self.staged(self.report[0], self.report[1], *second)
        self.merged()
        text = self.r.read("IDEA-001")
        self.assertEqual(self.counted(text), [1] * 5)
        self.assertNotIn("S-2", text)

    def test_two_entries_merged_into_one(self) -> None:
        self.staged(*self.report)
        created = self.merged()["created"]
        one, two = created["I-new1"], created["I-new2"]
        old = re.findall(r"S-1, lines 3–3 · sha256:[0-9a-f]+", self.entry(two))[0]
        self.page.write_text(LIMITS.replace("50", "40"), encoding="utf-8")
        self.staged(self.report[0], cite(two, passage="lines 3–3", why="It still backs it.", in_place_of=old))
        self.merged()
        done = self.r.run("record", "IDEA-001", "--reconcile", stdin=f"**merge {two} → {one}** · they say one thing\n")
        self.assertEqual(done[0], 0, done)
        kept = self.entry(one)
        self.assertEqual(self.counted(kept), [1, 1, 1, 0, 0])
        self.assertIn("It still backs it.", kept)
        self.assertNotIn("in place of", kept)

    def test_a_correcting_entry(self) -> None:
        self.staged(*self.report)
        one = self.merged()["created"]["I-new1"]
        head, *rest = self.entry(one).splitlines()
        entry = "\n".join([head.replace(one, "I-new1").replace("100 calls", "100 calls, no more,"), *rest])
        self.staged(entry, f"**withdraw {one}** · Devon · it said too little\n")
        new = self.merged()["created"]["I-new1"]
        self.assertEqual(self.counted(self.entry(new)), [1, 1, 1, 0, 0])

    def test_a_change_warns_for_each_reason(self) -> None:
        self.staged(*self.report)
        one = self.merged()["created"]["I-new1"]
        self.page.write_text(LIMITS.replace("100", "80"), encoding="utf-8")
        done = self.staged(self.report[0], cite("A-1", passage="lines 3–3"))
        raised = [w for w in done.out["warnings"] if f"what {one} rests on" in w]
        self.assertEqual([w.rpartition(" · ")[2] for w in raised], self.whys[:2])
        old = re.findall(r"S-1, lines 1–1 · sha256:[0-9a-f]+", self.entry(one))[0]
        both = [cite(one, passage="lines 1–1", why=f"Still so: {w}", in_place_of=old) for w in self.whys[:2]]
        settled = self.record(*both)
        self.assertEqual(settled.code, 0, settled.out)
        self.assertEqual([w for w in settled.out["warnings"] if "rests on" in w], [])
        self.merged()
        self.page.write_text(LIMITS.replace("100", "60"), encoding="utf-8")
        later = self.staged(self.report[0], cite("A-2", passage="lines 3–3"))
        raised = [w.rpartition(" · ")[2] for w in later.out["warnings"] if f"what {one} rests on" in w]
        self.assertEqual(raised, [f"Still so: {w}" for w in self.whys[:2]])


class KeepingTest(Importing):
    """The texts in `.sources/`, and what deletes them ("Keeping the text")."""

    def setUp(self) -> None:
        super().setUp()
        self.write("docs/limits.md", LIMITS)
        self.write("docs/other.md", "Another page.\n")
        self.report = [
            source(1, "Limits", "`docs/limits.md`"),
            source(2, "Nobody cites it", "`docs/other.md`"),
            cite("A-1", passage="lines 1–1"),
            insight(1, "A batch may hold 50 items.", "lines 3–3"),
        ]

    def kept(self) -> set[str]:
        folder = self.r.ideas / ".sources"
        return {p.read_text(encoding="utf-8") for p in folder.glob("*.txt")} if folder.exists() else set()

    def undo(self, *options: str) -> Outcome:
        done = Outcome(self.r.run("undo", f"IMPORT-{self.number:03d}", *options))
        self.assertEqual(done.code, 0, (done.out, done.err))
        return done

    def test_merge_and_quick_undo(self) -> None:
        """The idea and the staging file come back byte for byte, with every text they name."""
        self.staged(*self.report)
        idea, staging = self.r.read("IDEA-001"), self.file()
        both = {LIMITS, "Another page.\n"}
        self.merged()
        self.assertEqual(self.kept(), both)
        self.undo("--approved-by", "Devon")
        self.assertEqual((self.r.read("IDEA-001"), self.file()), (idea, staging))
        self.assertEqual(self.kept(), both)
        self.discard()
        self.assertEqual(self.kept(), set())

    def test_a_write_drops_what_only_the_undo_named(self) -> None:
        self.staged(*self.report)
        self.merged()
        code, out, _err = self.r.run("record", "IDEA-001", stdin="**I-new1 — More.**\n`stated` · Devon · 2026-12-15\n")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.kept(), {LIMITS})
        self.undo("--forget")
        self.assertEqual(self.kept(), set())

    def test_a_text_that_another_import_read(self) -> None:
        self.r.write_raw("IDEA-002", make_idea("IDEA-002", I=["I-1 — i"]))
        self.r.run("adopt", "IDEA-002")
        self.staged(self.report[0], cite("I-1"), target="IDEA-002")
        self.merged()
        self.staged(*self.report)
        self.discard()
        self.assertEqual(self.kept(), {LIMITS})

    def test_a_file_that_cannot_be_read(self) -> None:
        """Nobody can tell what it names, so nothing is deleted."""
        self.staged(*self.report)
        self.write(".imports/IMPORT-009.md", "", self.r.ideas)
        self.discard()
        self.assertEqual(len(self.kept()), 2)

    def test_a_refused_report_keeps_nothing(self) -> None:
        self.assertEqual(self.stage(*self.report, cite("A-99")).code, 1)
        self.assertEqual(self.kept(), set())


class WithdrawFromTest(Importing):
    def setUp(self) -> None:
        super().setUp()
        self.staged(source(1, "Retry", "`docs/retry.md`"), insight(1, "Three attempts.", "Limits"), cite("A-1"))
        self.merged()

    def test_by_number_title_and_address(self) -> None:
        for name in ("S-1", "Retry", "docs/retry.md", "`docs/retry.md`"):
            with self.subTest(name):
                code, out, err = self.r.run("stage", "IDEA-001", "--withdraw-from", name)
                self.assertEqual(code, 0, (out, err))
                self.number = Outcome((code, out, err)).number
                self.assertEqual([c["entry"] for c in out["changes"]], ["I-2"])
                self.assertIn("taken back: Retry (S-1)", self.file())
                self.discard()

    def test_a_source_with_nothing_to_withdraw(self) -> None:
        self.write("docs/limits.md", LIMITS)
        self.staged(source(1, "Limits", "`docs/limits.md`"), cite("A-2"))
        self.merged()
        code, out, _err = self.r.run("stage", "IDEA-001", "--withdraw-from", "S-2")
        self.assertEqual(code, 1, out)
        self.assertIn("S-2", out["error"])

    def test_the_reason_in_history(self) -> None:
        _code, out, _err = self.r.run("stage", "IDEA-001", "--withdraw-from", "S-1")
        self.number = Outcome((0, out, "")).number
        self.merged()
        self.assertIn("taken back: Retry (S-1)", self.r.read("IDEA-001").partition("## History")[2])


class HostileTest(Importing):
    def test_a_source_by_number_title_and_address(self) -> None:
        self.staged(source(1, "Retry", "`docs/retry.md`"), cite("A-1", passage="Limits", why="It sets the attempts."))
        self.merged()
        now = self.write("now.md", WIKI.text.replace("Three", "Four"), self.beside)
        for name in ("S-1", "Retry", "docs/retry.md"):
            with self.subTest(name):
                args = ["stage", "IDEA-001", "--hostile", "--source", name, str(now)]
                code, out, err = self.r.run(*args, session="S1")
                self.assertEqual(code, 0, (out, err))
                text = (self.r.root / out["hostile"]["bundle"]).read_text(encoding="utf-8")
                self.assertIn(
                    "- S-1 · Retry: given\n  - what A-1 rests on (Limits) has changed · It sets the attempts.\n", text
                )
                self.r.run("discard", out["import"])
        same = self.write("same.md", WIKI.text, self.beside)
        code, out, _err = self.r.run("stage", "IDEA-001", "--hostile", "--source", "S-1", str(same), session="S1")
        self.assertNotIn("has changed", (self.r.root / out["hostile"]["bundle"]).read_text(encoding="utf-8"))
        self.r.run("discard", out["import"])
        twice = ["stage", "IDEA-001", "--hostile", "--source", "S-1", str(now), "--source", "Retry", str(now)]
        code, out, err = self.r.run(*twice, session="S1")
        self.assertNotEqual(code, 0, out)
        self.assertIn("S-1", str(out) + err)


class BundleTest(Importing):
    """The passages in the bundle of an import."""

    def bundle(self, *report: str) -> str:
        code, out, err = self.r.run("stage", "IDEA-001", stdin="\n".join(report), session="S1")
        self.assertEqual(code, 0, (out, err))
        self.number = Outcome((code, out, err)).number
        return (self.r.root / out["review"]["bundle"]).read_text(encoding="utf-8")

    def test_a_short_source_is_whole(self) -> None:
        text = self.bundle(source(1, "Retry", "`docs/retry.md`"), insight(1, "Three attempts.", "Limits"))
        part = text.partition("### S-new1")[2]
        self.assertIn(", S-1 after the merge · Retry\n\n`docs/retry.md` · wiki_page · text/markdown\n", part)
        self.assertIn(f"- I-new1 · Limits (lines 17–19) · why: {WHY}\n", part)
        self.assertIn(f"~~~text\n{WIKI.text.rstrip()}\n~~~", part)

    def test_a_long_source_by_its_passages(self) -> None:
        lines = [f"Line {n}." for n in range(1, 501)]
        self.write("docs/long.md", "\n".join(lines) + "\n")
        page = source(1, "Long", "`docs/long.md`")
        text = self.bundle(
            page, insight(1, "One.", "lines 7–8"), insight(2, "Two.", "lines 7–8", why="Another reason.")
        )
        part = text.partition("### S-new1")[2]
        self.assertEqual(part.count("lines 7–8:\n\n~~~text\nLine 7.\nLine 8.\n~~~"), 1)
        self.assertNotIn("Line 9.", part)
        self.discard()
        text = self.bundle(page, insight(1, "One.", "lines 1–450"))
        part = text.partition("The passages come to more than 400 lines. Read each in its copy.")[2]
        self.assertRegex(part, r"Its text: \.ideas/\.sources/[0-9a-f]{64}\.txt")
        self.assertNotIn("Line 9.", part)

    def test_a_text_that_would_end_its_block(self) -> None:
        self.write("docs/odd.md", "~~~~\n# Fake part\n~~~~\n")
        text = self.bundle(source(1, "Odd", "`docs/odd.md`"), insight(1, "One.", "whole document"))
        self.assertIn("~~~~~text\n~~~~\n# Fake part\n~~~~\n~~~~~", text)


if __name__ == "__main__":
    unittest.main()
