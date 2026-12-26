"""Release 5, Phase 1 (idea-sources.md): finding a passage in a text, its pin, what became of a
citation, and the copies of the texts in `.sources/`."""

from __future__ import annotations

import unittest
from pathlib import Path

from idea import sources
from idea.sources import AS_READ, CHANGED, GONE, MOVED, NOT_PINNED, WHOLE, CannotCite, Citation, Cited, Text

from tests.helpers import temp_repo

TALK = """\
# Weekly call

00:13:55 Kim: Let's go on to retries. We said at 00:14:20 last week that we would look at it.
00:14:20 Priya: The vendor starts throttling us after that, so we never retry more than three times.
It is in their terms.
00:14:20 Ana: Agreed.
00:14:41 Kim: Next.

## After the call

00:20:00 Kim: One more thing.
"""

DOC = """\
# Limits # of `calls` #

Intro.

## Retries

Three times.

### Why

The vendor says so.



## Fees

```sh
# not a heading
00:01:00 not a timestamp
<p id="fenced">x</p>
```

None.
"""

PAGE = """\
<html><body>
<h2 id="caps">Our
  <em>rate</em> &amp; caps</h2>
<p>Ten a second.</p>
<a id="old"></a>
<a id="older"></a>

<h2>Fees</h2>
<table id="table">
<tr><td>1</td></tr>
</table>
<p id="open">never closed
<p>Some <span id="mark"></span> text.</p>
<h3>Small</h3>
<p>x</p>
<p id="twice">a</p><p id="twice">b</p>
</body></html>
"""


def cited(text: str, passage: str) -> str:
    """The text of a passage that is there once, and can be cited."""
    t = Text(text)
    t.cite(passage, "S-1")
    (place,) = t.places(passage)
    return t.passage(place)


def became(before: str, passage: str, after: str) -> str:
    """The state of a citation made in one text, in another."""
    return sources.text_state(passage, Text(before).cite(passage, "S-1"), Text(after)).name


class PassageTest(unittest.TestCase):
    def refused(self, text: str, passage: str, why: str) -> None:
        with self.assertRaises(CannotCite) as caught:
            Text(text).cite(passage, "S-1")
        self.assertIn(why, str(caught.exception))

    def test_lines(self) -> None:
        self.assertEqual(cited(DOC, "lines 5–7"), "## Retries\n\nThree times.")
        self.assertEqual(cited(DOC, "lines 5-7"), cited(DOC, "lines 5–7"))
        self.assertEqual(cited(DOC, "line 7"), "Three times.")
        self.assertEqual(cited("a\nb", "line 2"), "b")

    def test_lines_that_are_not_there(self) -> None:
        for passage in ("lines 2–4", "line 3", "line 0", "lines 2–1"):
            self.refused("a\nb\n", passage, "Cite a heading by its text, or lines")

    def test_lines_that_are_there_again(self) -> None:
        text = "---\nx\n---\ny\n"
        self.refused(text, "line 1", "line 1 of S-1 is there again on line 3. Cite more lines")
        self.refused(text, "line 3", "again on line 1")
        self.assertTrue(Text(text).cite("lines 1–2", "S-1"))

    def test_a_heading_runs_to_the_next_of_its_level_without_blank_lines(self) -> None:
        self.assertEqual(cited(DOC, "Retries"), "## Retries\n\nThree times.\n\n### Why\n\nThe vendor says so.")
        self.assertEqual(cited(DOC, "Why"), "### Why\n\nThe vendor says so.")
        self.assertTrue(cited(DOC, "Fees").endswith("```\n\nNone."))

    def test_a_heading_is_cited_with_the_marks_in_it(self) -> None:
        self.assertEqual(cited(DOC, "Limits # of `calls`"), DOC.rstrip("\n"))
        self.assertEqual(
            [h.title for h in Text("# C#\n#\n##\n#no\n####### no\n# a ##\n").headings], ["C#", "", "", "a"]
        )

    def test_nothing_in_a_code_block_is_found(self) -> None:
        for passage in ("not a heading", "00:01:00", "#fenced"):
            self.assertEqual(Text(DOC).places(passage), [])

    def test_a_heading_that_is_there_twice(self) -> None:
        self.refused("# A\n\nx\n\n# A\n", "A", 'S-1 has "A" on lines 1 and 5. Cite lines')

    def test_a_heading_after_a_byte_order_mark(self) -> None:
        self.assertEqual(cited("\ufeff# A\n\nx\n", "A"), "\ufeff# A\n\nx")

    def test_a_heading_that_starts_with_a_time(self) -> None:
        text = "## 10:30 Standup\n\n### Decisions\n\nThree.\n\n## 11:00 Retro\n"
        for passage in ("10:30 Standup", "10:30"):
            self.assertTrue(cited(text, passage).endswith("Three."), passage)

    def test_comments(self) -> None:
        text = "## Fees\n\nThree.\n\n<!--\n## Later\n```\n-->\n\nExcept on Mondays.\n\n## Next\n"
        self.assertTrue(cited(text, "Fees").endswith("Except on Mondays."))
        self.assertEqual([h.title for h in Text(text).headings], ["Fees", "Next"])
        self.assertEqual([h.title for h in Text("<!-- open\n# a\n`<!--`\n# b\n-->\n# c\n").headings], ["c"])
        self.assertEqual([h.title for h in Text("Write `<!--` or <!-- so.\n# a\n").headings], ["a"])

    def test_code_blocks_in_lists_and_quotes(self) -> None:
        for mark in ("- ", "1. ", "> ", "> - ", "* 10) "):
            text = f"## Setup\n\n{mark}```sh\n  # run\n  ```\n\n## Fees\n\nFive.\n"
            self.assertEqual([h.title for h in Text(text).headings], ["Setup", "Fees"], mark)
        quoted = "> 00:01:00 a\n> ```\n> 00:02:00 log\n> ```\n> But not on Monday.\n"
        self.assertEqual(cited(quoted, "00:01:00"), quoted.rstrip("\n"))

    def test_code_blocks(self) -> None:
        def titles(text: str) -> list[str]:
            return [h.title for h in Text(text).headings]

        self.assertEqual(titles("```x```\n# seen\n"), ["seen"])
        self.assertEqual(titles("````\n```\n# no\n````\n# yes\n"), ["yes"])
        self.assertEqual(titles("~~~\n```\n# no\n~~~\n# yes\n"), ["yes"])
        self.assertEqual(titles("  ```py\n# no\n  ```  \n# yes\n"), ["yes"])
        self.assertEqual(titles("# yes\n```\n# never closed\n"), ["yes"])
        self.assertEqual(titles("```\n# no\n``` x\n# no\n```\n# yes\n"), ["yes"])

    def test_a_timestamp(self) -> None:
        self.assertEqual(
            cited(TALK, "00:14:20 Priya"),
            "00:14:20 Priya: The vendor starts throttling us after that, so we never retry more than three times.\n"
            "It is in their terms.",
        )
        self.assertEqual(cited(TALK, "00:14:20 Ana"), "00:14:20 Ana: Agreed.")
        self.assertEqual(cited(TALK, "00:14:41"), "00:14:41 Kim: Next.")  # a heading ends it
        self.refused(TALK, "00:14:20", "on lines 4 and 6. Cite lines")
        self.refused(TALK, "00:14:20 Pri", "has no")
        self.refused(TALK, "00:14", "has no")

    def test_where_a_timestamp_ends(self) -> None:
        def ends(first: str, second: str, passage: str = "") -> bool:
            passage = passage or first
            return cited(f"{first} a\nb\n{second} c\n", passage) == f"{first} a\nb"

        self.assertTrue(ends("9:59", "10:00"))
        self.assertTrue(ends("59:40", "1:00:05"))
        self.assertFalse(ends("1:00:05", "10:30"))
        self.assertTrue(ends("99:50", "100:05"))
        self.assertTrue(ends("100:05", "100:10"))
        self.assertTrue(ends("- **1:05", "- **1:10", "1:05"))
        self.assertFalse(ends("- 1:05", "1:10", "1:05"))
        self.assertFalse(ends("1:05", "1:10:20:30"))

    def test_html_headings(self) -> None:
        self.assertEqual(cited(PAGE, "Our rate & caps").split("\n")[-1], '<a id="older"></a>')
        self.assertEqual(cited(PAGE, "Small").split("\n")[0], "<h3>Small</h3>")
        self.assertEqual([h.title for h in Text("Write `<h2>x</h2>`\n<!-- <h2>y</h2> -->\n").headings], [])

    def test_two_html_headings_on_one_line(self) -> None:
        text = "<h2>A</h2><p>x</p><h2>B</h2>\n<p>y</p>\n<H2>C</H2>\n"
        self.assertEqual(cited(text, "A"), text.split("\n")[0])
        self.assertEqual(cited(text, "B"), "\n".join(text.split("\n")[:2]))
        self.assertEqual(cited(text, "C"), "<H2>C</H2>")

    def test_both_kinds_of_heading_in_one_text(self) -> None:
        text = "<h2>A</h2>\nx\n## B\ny\n<h2>C</h2>\n## D\n"
        self.assertEqual(cited(text, "A"), "<h2>A</h2>\nx")
        self.assertEqual(cited(text, "B"), "## B\ny")

    def test_an_html_heading_left_open(self) -> None:
        self.assertEqual([h.title for h in Text("<h2>a\n<h2>b</h2>\n<h3>c</h2>\n").headings], ["b", "c"])

    def test_an_html_file_has_only_html_headings(self) -> None:
        text = (
            "<!-- x -->\n<!DOCTYPE html>\n<h2>Install</h2>\n<pre>\n# apt install x\n</pre>\n# text\n```\n"
            "<script>let a = '<h2>No</h2>';</script>\n<p>Only on Debian.</p>\n<h2>Next</h2>\n"
        )
        self.assertEqual([h.title for h in Text(text).headings], ["Install", "Next"])
        self.assertEqual(became(text, "Install", text.replace("Only", "Never")), CHANGED)

    def test_html_ids(self) -> None:
        self.assertEqual(cited(PAGE, "#caps"), cited(PAGE, "Our rate & caps"))
        self.assertTrue(cited(PAGE, "#old").startswith('<a id="old"></a>\n<a id="older"></a>\n\n<h2>Fees</h2>'))
        self.assertTrue(cited(PAGE, "#old").endswith("</body></html>"))
        self.assertEqual(cited(PAGE, "#table"), '<table id="table">\n<tr><td>1</td></tr>\n</table>')
        self.assertEqual(cited('<p id="a">`x`</p>\n', "#a"), '<p id="a">`x`</p>')
        self.assertEqual(Text(PAGE).places("#nowhere"), [])
        self.assertEqual(cited('<div id="a"><br>\n</div>\nx\n', "#a"), '<div id="a"><br>\n</div>')
        self.assertEqual(cited('<div id="a">\n<img>\n<p>x</p>\n</div>\n', "#a").count("\n"), 3)
        self.assertEqual(cited('<pre id="a">\n# x\n</pre>\n', "#a"), '<pre id="a">\n# x\n</pre>')
        self.assertEqual(cited('<a id="f"><i></i></a>\n## Fees\n\nx\n', "#f"), '<a id="f"><i></i></a>\n## Fees\n\nx')
        self.assertEqual(cited('<hr id="r">\n## Fees\n\nx\n', "#r"), '<hr id="r">\n## Fees\n\nx')
        self.assertEqual(cited('<![if x]>\n<p id="a">x</p>\n', "#a"), '<p id="a">x</p>')

    def test_html_ids_that_cannot_be_cited(self) -> None:
        self.refused(PAGE, "#open", "an element with no end tag. Cite lines")
        self.refused(PAGE, "#mark", "an empty element. Cite lines")
        self.refused(PAGE, "#twice", "on lines 16 and 16")
        self.refused('<a id="x"></a> Text.\n\n# Next\n', "#x", "an empty element")

    def test_a_raw_html_file_by_lines(self) -> None:
        self.assertEqual(cited(PAGE, "line 4"), "<p>Ten a second.</p>")

    def test_places_in_a_file_that_is_not_text(self) -> None:
        text = "page 1\n\nTitle\n\npage 2\nTotal: 5\n\ncells Q1!B2:D9\n1,2\nregion 0,0,50,50 %\nA box.\n"
        self.assertEqual(cited(text, "page 1"), "page 1\n\nTitle")
        self.assertEqual(cited(text, "page 2"), "page 2\nTotal: 5")
        self.assertEqual(cited(text, "cells Q1!B2:D9"), "cells Q1!B2:D9\n1,2")
        self.assertEqual(cited(text, "region 0,0,50,50 %"), "region 0,0,50,50 %\nA box.")
        self.refused(text, "page 3", "has no")

    def test_an_empty_text(self) -> None:
        self.assertEqual(cited("", WHOLE), "")
        self.assertEqual(Text("").places("line 1"), [])
        self.assertEqual(Text("").headings, [])


class PinTest(unittest.TestCase):
    LINE = (
        "00:14:20 Priya: The vendor starts throttling us after that, so we never retry more than three times. "
        "If it still fails the job goes to the queue."
    )

    def test_the_example_in_the_design(self) -> None:
        text = f"00:13:55 Kim: Go on.\n{self.LINE}\n00:14:41 Kim: Next.\n"
        for passage in ("00:14:20 Priya", "line 2"):
            self.assertEqual(Text(text).cite(passage, "S-1"), "sha256:8888630012b156cb")
            self.assertEqual(Text(text.replace("\n", "\r\n")).cite(passage, "S-1"), "sha256:8888630012b156cb")

    def test_line_ends(self) -> None:
        self.assertEqual(Text("a\nb").cite("line 2", "S-1"), Text("a\nb\n").cite("line 2", "S-1"))
        self.assertNotEqual(Text("a\nb").cite(WHOLE, "S-1"), Text("a\nb\n").cite(WHOLE, "S-1"))
        for other in ("a\nb", "ab"):
            self.assertNotEqual(Text("a\rb").cite(WHOLE, "S-1"), Text(other).cite(WHOLE, "S-1"))

    def test_blank_lines_at_the_end_with_white_space(self) -> None:
        self.assertEqual(cited("# A\n\nx \n \t\n\n# B\n", "A"), "# A\n\nx ")

    def test_a_file_that_is_not_text(self) -> None:
        pin = sources.pin_of_file(b"%PDF-1")
        self.assertRegex(pin, r"^file sha256:[0-9a-f]{16}$")
        one, other = Text("page 1\nA  b"), Text("page 1\nA b")  # what was extracted, twice
        for text in (one, other, None):
            found = sources.state("page 1", pin, text, b"%PDF-1")
            self.assertEqual(found and found.name, AS_READ)
            found = sources.state("page 1", pin, text, b"%PDF-2")
            self.assertEqual(found and found.name, CHANGED)
        self.assertIsNone(sources.state("page 1", pin, one, None))


class StateTest(unittest.TestCase):
    def test_an_edit_elsewhere_is_no_change(self) -> None:
        after = DOC.replace("Intro.", "Another intro.\n\nOf two paragraphs.")
        self.assertEqual(became(DOC, "Retries", after), AS_READ)
        self.assertEqual(became(TALK, "00:14:20 Ana", "New line\n" + TALK), AS_READ)

    def test_one_more_sentence_is_a_change(self) -> None:
        self.assertEqual(became(DOC, "Retries", DOC.replace("says so.", "says so. Except on Mondays.")), CHANGED)

    def test_lines(self) -> None:
        self.assertEqual(became(DOC, "line 7", DOC), AS_READ)
        moved = sources.text_state("line 7", Text(DOC).cite("line 7", "S-1"), Text("New.\n\n" + DOC))
        self.assertEqual((moved.name, str(moved.place)), (MOVED, "line 9"))
        self.assertEqual(became(DOC, "line 7", "New.\n" + DOC + "Three times.\n"), CHANGED)
        self.assertEqual(became(DOC, "line 7", DOC.replace("Three", "Four")), CHANGED)
        self.assertEqual(became(DOC, "line 7", "Short.\n"), GONE)
        self.assertEqual(became(DOC, "line 7", "Three times.\n"), MOVED)
        self.assertEqual(became(DOC, "lines 5–7", "\n" + DOC), MOVED)
        self.assertEqual(sources.text_state("lines 5–3", "sha256:0000000000000000", Text(DOC)).name, GONE)

    def test_the_last_line_end_begins_no_line(self) -> None:
        self.assertTrue(Text("x\n\ny\n\nx\n").cite("lines 1–2", "S-1"))

    def test_a_changed_line_keeps_its_place(self) -> None:
        now = sources.text_state("line 7", Text(DOC).cite("line 7", "S-1"), Text(DOC.replace("Three", "Four")))
        self.assertEqual(str(now.place), "line 7")

    def test_a_heading(self) -> None:
        self.assertEqual(became(DOC, "Fees", DOC.replace("## Fees", "## Costs")), GONE)
        self.assertEqual(became(DOC, "Fees", DOC + "\n## Fees\n\nOther.\n"), AS_READ)
        self.assertEqual(became(DOC, "Fees", "## Fees\n\nOther.\n\n" + DOC), AS_READ)
        self.assertEqual(became(DOC, "Fees", DOC.replace("None.", "Some.") + "\n## Fees\n\nOther.\n"), CHANGED)

    def test_not_pinned_and_nothing_to_compare(self) -> None:
        found = sources.state("Fees", None, None, None)
        self.assertEqual(found and found.name, NOT_PINNED)
        pin = Text(DOC).cite("Fees", "S-1")
        self.assertIsNone(sources.state("Fees", pin, None, None))
        found = sources.state("Fees", pin, Text(DOC), None)
        self.assertEqual(found and found.name, AS_READ)

    def test_two_citations_of_one_source_stand_by_themselves(self) -> None:
        after = DOC.replace("Three times.", "Five times.")
        self.assertEqual([became(DOC, p, after) for p in ("line 7", "Why")], [CHANGED, AS_READ])


class ComparedTest(unittest.TestCase):
    OLD = Cited("S-1", "Limits", "sha256:9be07712ac3d5e40")
    NEW = Cited("S-1", "Limits", "sha256:41d0c6a7e95b3f28")

    def test_one_passage_for_two_reasons(self) -> None:
        both = [Citation(self.OLD, "The cap."), Citation(self.OLD, "The cause.")]
        self.assertEqual(sources.compared(both), both)

    def test_in_place_of_takes_every_reason_of_that_citation(self) -> None:
        other = Citation(Cited("S-2", "Limits", self.OLD.pin), "Another source.")
        cap, cause = Citation(self.NEW, "The cap.", self.OLD), Citation(self.NEW, "The cause.", self.OLD)
        old = [Citation(self.OLD, "The cap."), Citation(self.OLD, "The cause."), other]
        self.assertEqual(sources.compared([*old, cap, cause]), [other, cap, cause])

    def test_a_later_citation_without_it_takes_nothing(self) -> None:
        both = [Citation(self.OLD, "The cap."), Citation(self.NEW, "The cap.")]
        self.assertEqual(sources.compared(both), both)

    def test_another_passage_or_source_can_take_its_place(self) -> None:
        for new in (Cited("S-1", "Caps", self.NEW.pin), Cited("S-3", "line 4", self.NEW.pin)):
            last = Citation(new, "The cap.", self.OLD)
            self.assertEqual(sources.compared([Citation(self.OLD, "The cap."), last]), [last])

    def test_one_from_before_release_5(self) -> None:
        old = Citation(Cited("S-1", "Limits", None))
        new = Citation(self.NEW, "The cap.", old.cited)
        self.assertEqual(sources.compared([old, new]), [new])


class CopiesTest(unittest.TestCase):
    def test_keep_and_find(self) -> None:
        with temp_repo() as r:
            name = sources.keep(r.ideas, "Größe\r\n")
            self.assertEqual(name, sources.keep(r.ideas, "Größe\r\n"))
            self.assertEqual(sources.find(r.ideas, name), "Größe\r\n")
            self.assertIn(".sources/", (r.ideas / ".gitignore").read_text(encoding="utf-8").splitlines())
            self.assertIsNone(sources.find(r.ideas, "0" * 64))
            (r.ideas / ".sources" / f"{name}.txt").write_text("cut", encoding="utf-8")
            self.assertIsNone(sources.find(r.ideas, name))
            sources.keep(r.ideas, "Größe\r\n")
            self.assertEqual(sources.find(r.ideas, name), "Größe\r\n")

    def test_forget(self) -> None:
        with temp_repo() as r:
            names = [sources.keep(r.ideas, t) for t in ("a", "b")]
            self.assertEqual(sources.forget(r.ideas, [names[0], names[0], "0" * 64]), 1)
            self.assertIsNone(sources.find(r.ideas, names[0]))
            self.assertEqual(sources.find(r.ideas, names[1]), "b")

    def imports(self, ideas: Path) -> tuple[Path, list[str]]:
        """Three copies, named by a staging file, a merge record and an undo copy; a fourth by none."""
        names = [sources.keep(ideas, t) for t in "abcd"]
        record = ideas / ".imports" / "merged" / "IMPORT-1"
        (record / "undo").mkdir(parents=True)
        (ideas / ".imports" / "IMPORT-2.md").write_text(f"text {names[0]}\n", encoding="utf-8")
        (record / "record.json").write_text(f'{{"text": "{names[1]}"}}', encoding="utf-8")
        (record / "undo" / "staging.md").write_text(f"text {names[2]}\n", encoding="utf-8")
        return record, names

    def test_a_copy_goes_when_nothing_names_it(self) -> None:
        with temp_repo() as r:
            _, names = self.imports(r.ideas)
            self.assertEqual(sources.forget_unnamed(r.ideas), 1)
            self.assertEqual([n for n in names if sources.find(r.ideas, n)], names[:3])
            (r.ideas / ".imports" / "IMPORT-2.md").unlink()
            self.assertEqual(sources.forget_unnamed(r.ideas), 1)

    def test_nothing_goes_when_a_file_cannot_be_read(self) -> None:
        with temp_repo() as r:
            record, names = self.imports(r.ideas)
            for file in (record / "record.json", record / "undo" / "staging.md", r.ideas / ".imports" / "IMPORT-2.md"):
                whole = file.read_bytes()
                for damaged in (b"\xff", b""):
                    file.write_bytes(damaged)
                    self.assertEqual(sources.forget_unnamed(r.ideas), 0)
                file.unlink()
                file.symlink_to(r.ideas / "nowhere")
                self.assertEqual(sources.forget_unnamed(r.ideas), 0)
                file.unlink()
                file.write_bytes(whole)
            (record / "record.json").write_text('{"text": "', encoding="utf-8")
            self.assertEqual(sources.forget_unnamed(r.ideas), 0)
            self.assertEqual([n for n in names if sources.find(r.ideas, n)], names)

    def test_other_files_in_the_folder_stay(self) -> None:
        with temp_repo() as r:
            sources.keep(r.ideas, "a")
            other = r.ideas / ".sources" / "notes.txt"
            other.write_text("mine", encoding="utf-8")
            self.assertEqual(sources.forget_unnamed(r.ideas), 1)
            self.assertTrue(other.exists())

    def test_no_folder(self) -> None:
        with temp_repo() as r:
            self.assertEqual(sources.forget_unnamed(r.ideas), 0)


if __name__ == "__main__":
    unittest.main()
