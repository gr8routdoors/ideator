"""Release 5, Phase 2 (idea-sources.md): sources and citations when the idea is no longer as it was
when an import was staged, on another branch or after another merge, and what a write must not lose."""

from __future__ import annotations

import subprocess
import unittest
from pathlib import Path

from idea import citations, document
from idea import sources as idea_sources

from tests.helpers import make_idea, set_today
from tests.test_importing import PAGE, PDF, Importing, cite, insight, source
from tests.test_staging import merge, sfile

METHOD = "# Limits\n\nThe client allows 5 calls.\n\n# Method\n\nMeasured by hand.\n"


class Later(Importing):
    def setUp(self) -> None:
        super().setUp()
        for name in ("a", "b", "c"):
            self.write(f"docs/{name}.md", METHOD.replace("client", f"client {name}"))

    def compared(self, ident: str) -> list[str]:
        """The reasons of an entry's citations that still count."""
        entry = document.parse(self.r.read("IDEA-001")).get(ident)
        assert entry is not None
        return [c.reason for c in citations.compared(entry.passages())]

    def pin(self, ident: str, number: int = 0) -> str:
        entry = document.parse(self.r.read("IDEA-001")).get(ident)
        assert entry is not None
        return str(entry.passages()[number].cited)

    def switched(self) -> None:
        """The idea as another branch has it, where S-1 is another document."""
        self.r.write_raw(
            "IDEA-001", self.r.read("IDEA-001").replace("docs/a.md", "docs/c.md").replace("— A**", "— C**")
        )
        self.r.commit()


class SwitchedBranchTest(Later):
    def setUp(self) -> None:
        super().setUp()
        self.staged(source(1, "A", "`docs/a.md`"), insight(1, "one", "Limits"))
        self.merged()

    def test_same_as_shows_which_source(self) -> None:
        done = self.staged(source(1, "B", "`docs/b.md`", same_as="S-1"), cite("A-1"))
        self.assertEqual(done.effects["sources"][0]["title"], "A")
        self.assertIn("- Source: S-new1 → S-1 (known as A) · `docs/b.md`\n", self.file())
        self.switched()
        code, out, _err = merge(self.r, n=self.number)
        self.assertEqual((code, out["effects_changed"]), (1, True))
        self.assertIn("S-1 (known as C)", str(out["added"]))

    def test_a_repeated_citation(self) -> None:
        line = self.entry("I-2").splitlines()[1]
        self.staged(f"**A-new1 — It is five.**\n{line}\n")
        self.r.write_raw("IDEA-001", make_idea(id="IDEA-001", A=["A-1 — a"], I=["I-1 — i"]))
        self.r.commit()
        code, out, _err = merge(self.r, n=self.number)
        self.assertEqual(code, 1)
        self.assertIn("A-new1 repeats the citation 'S-1, Limits", str(out))

    def test_copies_and_imports_stay_out_of_git(self) -> None:
        """Each write looks at the .gitignore of the branch that it is on."""
        ignore = self.r.ideas / ".gitignore"
        ignore.write_text("", encoding="utf-8")
        self.staged(source(1, "A", "`docs/a.md`"), cite("A-1"))
        self.assertLessEqual({".sources/", ".imports/"}, set(ignore.read_text("utf-8").splitlines()))
        listed = subprocess.run(
            ["git", "status", "--porcelain", "-uall"], cwd=self.r.root, capture_output=True, text=True, check=True
        )
        self.assertNotRegex(listed.stdout, r"\.(sources|imports|review)/")


class LateTest(Later):
    def test_a_repeated_citation_that_another_import_replaced(self) -> None:
        self.staged(source(1, "A", "`docs/a.md`"), insight(1, "one", "Limits"))
        self.merged()
        self.staged(f"**A-new1 — It is five.**\n{self.entry('I-2').splitlines()[1]}\n")
        late = self.number
        self.write("docs/a.md", METHOD.replace("5", "6"))
        self.staged(source(1, "A", "`docs/a.md`"), cite("I-2", passage="Limits", in_place_of=self.pin("I-2")))
        self.merged()
        merge(self.r, n=late)  # its effects are not what was shown
        code, out, _err = merge(self.r, n=late)
        self.assertEqual(code, 1)
        self.assertIn("no entry of IDEA-001 has it any more", out["error"])

    def test_an_address_stays_where_it_was_read_last(self) -> None:
        text = self.write("page.md", METHOD, self.beside)
        given = ["--source", "S-new1", text]
        old, moved = PAGE, "https://new.example.org/limits"
        set_today("2026-12-01")
        self.staged(source(1, "Limits", old), insight(1, "one", "Limits"), given=given)
        self.merged()
        self.staged(source(1, "Limits", old), cite("A-1", passage="Limits"), given=given)
        late = self.number
        set_today("2027-01-10")
        self.staged(source(1, "Limits", moved, same_as="S-1"), cite("A-2", passage="Limits"), given=given)
        self.merged()
        self.merged(late)
        self.assertIn(f"*address:* {moved}\n*also at:* {old}\n", self.sources())
        set_today("2027-01-11")
        self.staged(source(1, "Limits", old), cite("A-3", passage="Limits"), given=given)
        self.merged()
        self.assertIn(f"*address:* {old}\n*also at:* {moved}\n", self.sources())


class CitationsOfOneImportTest(Later):
    def test_a_new_reason_beside_a_replacement(self) -> None:
        """What takes the place of a citation leaves the reasons that the same import adds, in either order."""
        self.staged(
            source(1, "A", "`docs/a.md`"),
            insight(1, "one", "Limits", why="First."),
            insight(2, "two", "Limits", why="Second."),
            insight(3, "three", "Limits", why="Third."),
            insight(4, "four", "Limits", why="Fourth."),
        )
        self.merged()
        for one, other, order in (("I-2", "I-3", 1), ("I-4", "I-5", -1)):
            pinned = self.pin(one)
            changes = [
                cite(one, passage="Limits", why="New."),
                cite(one, passage="Method", why="Moved.", in_place_of=pinned),
            ]
            self.staged(source(1, "A", "`docs/a.md`"), *changes[::order])
            self.merged()
            self.assertCountEqual(self.compared(one), ["New.", "Moved."], order)
            self.assertEqual(len(self.compared(other)), 1)

    def test_withdraw_from_each_source_in_its_place(self) -> None:
        for name in ("b", "c"):
            self.setUp()
            self.staged(source(1, "A", "`docs/a.md`"), insight(1, "one", "Limits"))
            self.merged()
            pinned = self.pin("I-2")
            self.staged(
                source(1, "B", "`docs/b.md`"),
                source(2, "C", "`docs/c.md`"),
                cite("I-2", "S-new1", "Limits", in_place_of=pinned),
                cite("I-2", "S-new2", "Limits", in_place_of=pinned),
            )
            self.merged()
            code, out, _err = self.r.run("stage", "IDEA-001", "--withdraw-from", f"docs/{name}.md")
            self.assertEqual(code, 0, out)
            self.assertIn("**withdraw I-2**", sfile(self.r, 3).read_text(encoding="utf-8"))


class ReplacedTest(Later):
    def test_a_text_file_for_one_that_is_not_text(self) -> None:
        pdf, text = self.write("a.pdf", PDF, self.beside), self.write("a.txt", METHOD, self.beside)
        address = "https://example.org/a.pdf"
        given = ["--file", "S-new1", pdf, "--source", "S-new1", text]
        self.staged(source(1, "A", address), cite("A-1", passage="Limits"), given=given)
        self.write("docs/same.md", METHOD)
        code, out, _err = self.r.run(
            "replace", "IMPORT-001", "--item", "S-new1", stdin=source(1, "A", "`docs/same.md`")
        )
        self.assertEqual(code, 1)
        self.assertIn("does not hold what was read", out["error"])

    def test_another_kind_leaves_documents_as_they_are(self) -> None:
        self.write("docs/I-new1.md", METHOD.replace("# Limits", "# About this"))
        self.staged(
            source(1, "Notes on I-new1", "`docs/I-new1.md`"),
            insight(1, "one", "About this", why="As I-new1 says."),
            "**A-new1 — It follows I-new1.**\n`derived` · from I-new1 · 2026-12-10\n",
        )
        done = self.replaced("I-new1", f"**Q-new1 — one?**\n{self.line('About this').replace('I-new1', 'Q-new1')}\n")
        self.assertEqual(done.code, 0)
        text = self.file()
        self.assertIn("**S-new1 — Notes on I-new1**\n*address:* `docs/I-new1.md`\n", text)
        self.assertIn("S-new1, About this · sha256:", text)
        self.assertIn("`derived` · from Q-new1", text)

    def line(self, passage: str) -> str:
        return f"`imported` · S-new1, {passage} · 2026-12-10 · As I-new1 says."


class HostileTest(Later):
    def test_a_lone_carriage_return(self) -> None:
        page = self.write("docs/a.md", METHOD.replace("allows 5", "allows\r5"))
        self.staged(source(1, "A", "`docs/a.md`"), cite("A-1", passage="Limits"))
        self.merged()
        code, out, _err = self.r.run("stage", "IDEA-001", "--hostile", "--source", "S-1", str(page), session="S1")
        self.assertEqual(code, 0, out)
        self.assertNotIn("has changed", (self.r.root / out["hostile"]["bundle"]).read_text(encoding="utf-8"))


class CutShortTest(Later):
    def test_a_staging_file_cut_short_keeps_every_copy(self) -> None:
        self.staged(source(1, "A", "`docs/a.md`"), cite("A-1"))
        waiting = sfile(self.r, self.number)
        self.staged(source(1, "B", "`docs/b.md`"), cite("A-2"))
        waiting.write_text(waiting.read_text(encoding="utf-8").partition("## Sources")[0], encoding="utf-8")
        copies = Path(self.r.ideas) / idea_sources.FOLDER
        self.discard()
        self.assertEqual(len(list(copies.iterdir())), 2)


if __name__ == "__main__":
    unittest.main()
