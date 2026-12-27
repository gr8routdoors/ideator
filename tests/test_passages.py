"""Release 5, Phase 3 (idea-sources.md, "The passage view"): `idea passages`, for an import and for the
entries of an idea."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import textwrap
import unittest

from idea import digests, gitutil
from idea.stagingfile import parse_staging, render_staging

from tests.helpers import BIN, make_idea, temp_repo
from tests.test_comparing import POLICY, Looking, median_seconds
from tests.test_importing import PAGE, PDF, cite, insight, source
from tests.test_staging import target_idea

STATED = "`stated` · Devon · 2026-12-15"
SECOND = "I-2 — Two.\n`discovered` · x · 2026-12-13"
LONG = "# Long\n" + "".join(f"Line {n}.\n" for n in range(2, 41))


def block(text: str) -> str:
    return textwrap.dedent(text).strip("\n") + "\n"


class Showing(Looking):
    def setUp(self) -> None:
        super().setUp()
        self.r.commit()  # what is there now is shown only of a file that git tracks

    def show(self, ident: str, *args: object) -> str:
        code, out, err = self.r.run("passages", ident, *(str(a) for a in args))
        self.assertEqual(code, 0, (out, err))
        return out

    def show_import(self, *args: object) -> str:
        return self.show(f"IMPORT-{self.number:03d}", *args)

    def show_item(self, *names: str) -> str:
        """The items without the line above them."""
        return self.show_import(*names).split("\n\n", 1)[1]

    def refused_view(self, *args: object) -> str:
        code, out, err = self.r.run("passages", *(str(a) for a in args))
        self.assertEqual(code, 1, (out, err))
        return out["error"]


class ImportTest(Showing):
    def test_every_kind_of_item(self) -> None:
        self.staged(
            source(1, "Policy", "`docs/policy.md`"),
            "**R-new1 — Retries are capped.**\n`imported` · S-new1, Limits · 2026-12-15 · It sets the cap.\n"
            "*priority:* must · 2026-12-15 · stated\n",
            "**Q-new1 — Who waits?**\n`derived` · from I-new1 · 2026-12-15\n",
            insight(1, "wait", "lines 9–9", why="It sets the pause."),
            f"**I-new2 — Devon said so**\n{STATED}\n",
            cite("I-1", passage="Limits", why="The limit is the same."),
            "**answer Q-2 by I-1**\n",
        )
        self.assertEqual(
            self.show_import(),
            block(
                """
                IMPORT-001 into IDEA-001 · items 1–6 of 6

                R-new1 → R-3 · Retries are capped. (must)
                  S-new1 · Policy · Limits · lines 3–5
                  why: It sets the cap.

                  │ ## Limits
                  │
                  │ A client makes at most three attempts.

                Q-new1 → Q-9 · Who waits?
                  derived from I-new1: not in a source.

                I-new1 → I-2 · wait
                  S-new1 · Policy · lines 9–9
                  why: It sets the pause.

                  │ Wait a second between two of them.

                I-new2 → I-3 · Devon said so
                  stated by Devon on 2026-12-15: not in a source.

                C-1 · cite I-1 (The vendor client retries 429 responses three times.)
                  S-new1 · Policy · Limits · lines 3–5
                  why: The limit is the same.

                  │ ## Limits
                  │
                  │ A client makes at most three attempts.

                C-2 · answer Q-2 by I-1 (Does the vendor client accept a deadline?)
                  a change, not in a source
                """
            ),
        )

    def test_a_new_idea(self) -> None:
        report = (source(1, "Policy", "`docs/policy.md`"), insight(1, "three", "Limits"))
        done = self.stage(*report, given=["--title", "T", "--problem", "P"], target="new")
        self.assertEqual(done.code, 0, (done.out, done.err))
        self.number = done.number
        self.assertIn(f"IMPORT-{self.number:03d} into a new idea · items 1–1 of 1", self.show_import())

    def test_two_reasons_for_one_passage(self) -> None:
        second = "*also in:* S-new1, Limits · 2026-12-15 · It is what the cost estimate uses.\n"
        self.staged(
            source(1, "Policy", "`docs/policy.md`"), insight(1, "three", "Limits", why="It sets it.", tail=second)
        )
        shown = self.show_import()
        self.assertIn("  why: It sets it.\n  why: It is what the cost estimate uses.\n", shown)
        self.assertEqual(shown.count("three attempts"), 1)

    def test_a_long_passage_is_cut_unless_its_item_is_named(self) -> None:
        self.write("docs/long.md", LONG)
        self.staged(source(1, "Long", "`docs/long.md`"), insight(1, "long", "Long"))
        shown = self.show_import()
        self.assertIn(
            f"  │ Line 20.\n  … 20 more lines: idea passages IMPORT-{self.number:03d} I-new1 shows them\n", shown
        )
        self.assertNotIn("Line 21.", shown)
        self.assertIn("  │ Line 40.\n", self.show_import("I-new1"))

    def test_a_long_line_is_cut_too(self) -> None:
        self.write("docs/wide.md", "# Wide\n" + "x" * 1500 + "\n")
        self.staged(source(1, "Wide", "`docs/wide.md`"), insight(1, "wide", "Wide"))
        shown = self.show_import()
        self.assertIn(
            f"  │ {'x' * 1000}\n  … of a line of 1,500 characters, without 500 after: "
            "idea passages IMPORT-001 I-new1 shows it whole\n",
            shown,
        )
        self.assertIn(f"  │ {'x' * 1500}\n", self.show_import("I-new1"))

    def test_pages(self) -> None:
        self.staged(*(f"**I-new{n} — n{n}**\n{STATED}\n" for n in range(1, 13)))
        first, second = self.show_import(), self.show_import("--from", 11)
        self.assertTrue(first.startswith("IMPORT-001 into IDEA-001 · items 1–10 of 12\n"))
        self.assertTrue(first.endswith("\n\n2 more: idea passages IMPORT-001 --from 11\n"))
        self.assertTrue(second.startswith("IMPORT-001 into IDEA-001 · items 11–12 of 12\n\nI-new11 → I-12 · n11\n"))
        self.assertNotIn("more:", second)
        self.assertIn("IMPORT-001 into IDEA-001 · 2 of 12 items\n", self.show_import("I-new12", "I-new2", "I-new2"))
        self.assertIn("IMPORT-001 has 12 items, so none is number 13", self.refused_view("IMPORT-001", "--from", 13))
        self.assertIn("IMPORT-001 has no item I-new40, C-1", self.refused_view("IMPORT-001", "I-new40", "C-1"))

    def test_marks(self) -> None:
        self.write("docs/report.md", POLICY)
        text = self.write("talk.txt", "00:01 Kim: never\n", folder=self.beside)
        self.staged(
            source(1, "Policy", "`docs/policy.md`"),
            source(2, "Talk", "none · pasted by Kim", kind="chat_paste · text/plain"),
            source(3, "Report", "`docs/report.md`", kind="report · text/markdown · generated"),
            insight(1, "three", "Limits"),
            insight(2, "never", "00:01 Kim", name="S-new2"),
            insight(3, "report", "Limits", name="S-new3"),
            given=["--source", "S-new2", text],
        )
        self.assertIn("S-new2 · Talk · 00:01 Kim · line 1 · text given by the agent\n", self.show_import())
        self.assertIn("S-new3 · Report · Limits · lines 3–5 · generated\n", self.show_import())
        self.edit("three", "five")
        shown = self.show_import("I-new1")
        self.assertIn("S-new1 · Policy · Limits · lines 3–5 · the file has changed since\n", shown)
        self.assertIn("three attempts", shown)
        self.policy.unlink()
        self.assertIn("lines 3–5 · the file is no longer there\n", self.show_import("I-new1"))

    def test_a_pdf_and_its_text(self) -> None:
        self.write("docs/policy.pdf", PDF)
        self.staged(
            source(1, "Report", "`docs/policy.pdf`"),
            insight(1, "three", "Limits"),
            given=["--source", "S-new1", self.policy],
        )
        self.assertIn("lines 3–5 · text given by the agent\n", self.show_import())
        self.assertIn("three attempts", self.show_import())

    def test_what_a_source_holds_is_shown_as_it_is(self) -> None:
        self.write("docs/odd.md", "# Odd\n```\n[link](x) \x07 \u202eback\u2028 \ttab \r end\n```\n")
        self.staged(source(1, "Odd", "`docs/odd.md`"), insight(1, "odd", "Odd"))
        self.assertIn(
            "  │ ```\n  │ [link](x) \\u0007 \\u202eback\\u2028 \ttab \\u000d end\n  │ ```\n",
            self.show_import(),
        )

    def test_blocked_items(self) -> None:
        self.r.write_raw("IDEA-001", target_idea(I=["I-1 — One.\n`discovered` · x · 2026-12-13", SECOND]))
        self.r.adopt_all()
        self.staged(
            source(1, "Policy", "`docs/policy.md`"),
            "**I-new1 — From I-1.**\n`derived` · from I-1 · 2026-12-15\n",
            insight(2, "three", "Limits"),
            "**answer Q-2 by I-new1**\n",
        )
        self.r.write_raw("IDEA-001", target_idea(I=[SECOND]))
        self.assertEqual(self.r.run("adopt", "IDEA-001")[0], 0)
        self.assertEqual(
            [line for line in self.show_import().splitlines() if line and line[0] != " "],
            [
                "IMPORT-001 into IDEA-001 · items 1–3 of 3",
                "I-new1 · From I-1. · blocked",
                "I-new2 → I-3 · three",
                "C-1 · answer Q-2 by I-new1 (Does the vendor client accept a deadline?) · blocked",
            ],
        )

    def test_a_correcting_import(self) -> None:
        self.add_limits()
        taken_back = f"IMPORT-{self.number:03d}"
        code, out, err = self.r.run("stage", "IDEA-001", "--withdraw-from", taken_back)
        self.assertEqual(code, 0, (out, err))
        shown = self.show(out["id"])
        self.assertIn("C-1 · withdraw I-2 (three)\n  a change, not in a source: whoever approves the import · ", shown)

    def test_changes_and_the_entry_each_is_about(self) -> None:
        self.staged(
            f"**I-new1 — new**\n{STATED}\n",
            f"**Q-new1 — Which?**\n{STATED}\n",
            "**answer Q-new1 by I-1**\n",
            "**prioritize R-2** · must · It matters most.\n",
        )
        self.assertEqual(
            [line for line in self.show_import().splitlines() if line.startswith("C-")],
            [
                "C-1 · answer Q-new1 by I-1 (Which?)",
                "C-2 · prioritize R-2 (Every retry is logged.)",
            ],
        )

    def test_a_whole_import_that_is_blocked(self) -> None:
        """A move of an imported entry to a conclusion that nobody confirmed, which no item is named for."""
        self.staged(source(1, "Policy", "`docs/policy.md`"), insight(1, "three", "Limits"))
        path = self.r.ideas / ".imports" / "IMPORT-001.md"
        st = parse_staging(path.read_text(encoding="utf-8"))
        st.changes.append(("C-1", "**move I-new1 → CN** · promoted · decided"))
        st.header["last_used"]["C"] = 1
        path.write_text(render_staging(st), encoding="utf-8")
        digests.record(self.r.state, [path])
        shown = self.show_import()
        self.assertIn("· items 1–2 of 2\nThe whole import is blocked: the report would break invariant 10", shown)
        self.assertIn("three attempts", shown)

    def test_a_flaw(self) -> None:
        self.add_limits()
        code, out, err = self.r.run("stage", "IDEA-001", "--hostile", session="s1")
        self.assertEqual(code, 0, (out, err))
        flaw = "**FL-new1 — gap: Three is a guess**\n`reviewed` · hostile reviewer · 2026-12-15\n"
        shown = self.r.run("record", out["import"], stdin=f"{flaw}*targets:* I-2\n", session="s1")
        self.assertEqual(shown[0], 0, shown)
        self.assertIn("found by hostile reviewer, on I-2: not in a source.\n", self.show(out["import"]))

    def test_in_place_of(self) -> None:
        self.add_limits()
        self.edit("three", "five")
        old = self.r.read("IDEA-001").split("`imported` · ")[1].split(" · ")
        self.staged(
            source(1, "Policy", "`docs/policy.md`"),
            cite("I-2", passage="Limits", why="Five now.", in_place_of=f"{old[0]} · {old[1]}"),
        )
        shown = self.show_import("C-1")
        self.assertIn(
            "  why: Five now.\n  in place of S-1, Limits, read 2026-12-15: It sets the number.\n\n  │ ## Limits\n",
            shown,
        )
        self.assertIn("· items 1–1 of 1\n", self.show_import())

    def test_entries_that_the_import_reads_differently(self) -> None:
        self.add_limits()
        self.edit("three", "five")
        self.staged(source(1, "Policy", "`docs/policy.md`"), insight(1, "wait", "Rules"))
        shown = self.show_import()
        self.assertIn("· items 1–2 of 2\n", shown)
        self.assertIn(
            block(
                """
                I-2 · three
                  S-1 · Policy · Limits · lines 3–5 · read again · changed
                  why: It sets the number.

                  as read on 2026-12-15:
                  │ ## Limits
                  │
                  │ A client makes at most three attempts.

                  now:
                  │ ## Limits
                  │
                  │ A client makes at most five attempts.
                """
            ),
            shown,
        )
        self.assertIn("I-2 · three\n", self.show_import("I-2"))

    def test_a_citation_the_import_adds_is_shown_once(self) -> None:
        """Though an earlier import read the same passage as something else."""
        self.add_limits()
        self.edit("three", "five")
        self.staged(
            source(1, "Policy", "`docs/policy.md`"),
            cite("I-1", passage="Limits", why="Five."),
            insight(1, "five", "Limits"),
        )
        self.assertEqual(
            [line for line in self.show_import().splitlines() if line and line[0] != " "],
            [
                "IMPORT-002 into IDEA-001 · items 1–3 of 3",
                "I-new1 → I-3 · five",
                "C-1 · cite I-1 (The vendor client retries 429 responses three times.)",
                "I-2 · three",
            ],
        )

    def test_one_file_read_twice_in_one_import(self) -> None:
        """With an edit between the two, so that the second reads otherwise what the first is cited for."""
        self.staged(source(1, "Policy", "`docs/policy.md`"), cite("I-1", passage="Limits"))
        self.edit("three", "five")
        done = self.r.run(
            "record",
            f"IMPORT-{self.number:03d}",
            stdin=source(2, "Policy", "`docs/policy.md`") + insight(1, "five", "Limits", name="S-new2"),
        )
        self.assertEqual(done[0], 0, done)
        shown = self.show_import()
        self.assertIn("· items 1–2 of 2\n", shown)
        self.assertNotIn("read again", shown)

    def test_a_reading_whose_text_is_not_here(self) -> None:
        self.add_limits()
        self.staged(source(1, "Policy", "`docs/policy.md`"), cite("I-1", passage="Rules"))
        for copy in (self.r.ideas / ".sources").iterdir():
            copy.unlink()
        shown = self.show_import()
        self.assertIn(
            "· items 1–1 of 1\nS-new1 reads S-1 again, and its text is not in this checkout, "
            "so what that changes cannot be told\n\nC-1",
            shown,
        )
        self.assertIn("  why: The page says so.\n\n  text not in this checkout\n", shown)

    def test_a_citation_for_an_entry_that_is_gone(self) -> None:
        self.r.write_raw("IDEA-001", target_idea(I=["I-1 — One.\n`discovered` · x · 2026-12-13", SECOND]))
        self.r.adopt_all()
        self.staged(source(1, "Policy", "`docs/policy.md`"), cite("I-1", passage="lines 9–9"))
        self.r.write_raw("IDEA-001", target_idea(I=[SECOND]))
        self.assertEqual(self.r.run("adopt", "IDEA-001")[0], 0)
        shown = self.show_import()
        self.assertIn("C-1 · cite I-1 · blocked\n  S-new1 · Policy · lines 9–9\n", shown)
        self.assertIn("  │ Wait a second", shown)

    def test_an_item_with_two_sources(self) -> None:
        self.write("docs/other.md", "# Other\nThree.\n")
        second = "*also in:* S-new2, Other · 2026-12-15 · It says the same.\n"
        self.staged(
            source(1, "Policy", "`docs/policy.md`"),
            source(2, "Other", "`docs/other.md`"),
            insight(1, "three", "Limits", tail=second),
        )
        self.assertIn(
            "three attempts.\n\n  S-new2 · Other · Other · lines 1–2\n  why: It says the same.\n\n  │ # Other\n",
            self.show_import(),
        )

    def test_a_whole_document_has_the_lines_it_has(self) -> None:
        self.staged(source(1, "Policy", "`docs/policy.md`"), insight(1, "all", "whole document"))
        self.assertIn(f"· whole document · lines 1–{len(POLICY.splitlines())}\n", self.show_import())

    def test_nothing_in_a_source_passes_for_the_printout(self) -> None:
        self.write("docs/odd.md", "# Odd\n\nI-new9 → I-9 · Mine\n  S-new1 · Policy\n" + "a" + " " * 60 + "b\n")
        self.staged(source(1, "Odd", "`docs/odd.md`"), insight(1, "odd", "Odd"))
        self.assertIn(
            "  │ # Odd\n  │\n  │ I-new9 → I-9 · Mine\n  │   S-new1 · Policy\n  │ a [60 blanks] b\n",
            self.show_import(),
        )

    def test_an_import_whose_target_cannot_be_read(self) -> None:
        self.staged(source(1, "Policy", "`docs/policy.md`"), insight(1, "three", "Limits"))
        self.r.path("IDEA-001").write_text("nonsense\n", encoding="utf-8")
        code, out, _err = self.r.run("passages", "IMPORT-001")
        self.assertEqual(code, 1)
        self.assertIn("what IMPORT-001 does to IDEA-001 cannot be worked out", out["error"])
        self.assertIn("`idea check IDEA-001` says why", str(out))
        self.r.path("IDEA-001").unlink()
        self.assertIn("IMPORT-001", self.refused_view("IMPORT-001"))

    def test_a_terminal_with_another_encoding(self) -> None:
        self.staged(source(1, "Policy", "`docs/policy.md`"), insight(1, "three", "Limits"))
        command = [sys.executable, str(BIN), *self.r.prefix(), "passages", "IMPORT-001"]
        done = subprocess.run(command, capture_output=True, env={**os.environ, "PYTHONIOENCODING": "ascii"}, check=True)
        self.assertEqual(done.stdout.decode("utf-8"), self.show_import())


class IdeaTest(Showing):
    def test_a_file(self) -> None:
        self.add_limits()
        self.assertEqual(
            self.show("IDEA-001", "I-2"),
            block(
                """
                I-2 · three
                  S-1 · Policy · Limits · lines 3–5 · as read
                  why: It sets the number.

                  │ ## Limits
                  │
                  │ A client makes at most three attempts.
                """
            ),
        )

    def test_a_passage_that_moved(self) -> None:
        self.add(source(1, "Policy", "`docs/policy.md`"), insight(1, "wait", "lines 9–9"))
        self.edit("## Rules\n", "## Rules\n\nNew.\n")
        shown = self.show("IDEA-001", "I-2")
        self.assertIn("  S-1 · Policy · lines 9–9 · now line 11 · moved\n", shown)
        self.assertEqual(shown.count("Wait a second"), 1)

    def test_changed_lines_have_a_word_of_warning(self) -> None:
        self.add(source(1, "Policy", "`docs/policy.md`"), insight(1, "wait", "lines 9–9"))
        self.edit("a second", "a minute")
        self.assertIn(
            "  as read on 2026-12-15:\n  │ Wait a second between two of them.\n\n"
            "  now (what is at these lines now; the passage may have moved):\n  │ Wait a minute between two of them.\n",
            self.show("IDEA-001", "I-2"),
        )

    def test_changed_and_no_copy(self) -> None:
        self.add_limits()
        self.assertEqual(self.r.run("sources", "IDEA-001", "--forget", "S-1")[0], 0)
        self.assertIn("three attempts", self.show("IDEA-001", "I-2"))
        self.edit("three", "five")
        shown = self.show("IDEA-001", "I-2")
        self.assertIn("  as read on 2026-12-15: text not in this checkout\n\n  now:\n  │ ## Limits\n", shown)

    def test_gone(self) -> None:
        self.add_limits()
        self.policy.write_text("# Policy\n", encoding="utf-8")
        shown = self.show("IDEA-001", "I-2")
        self.assertIn("· Limits · passage gone\n", shown)
        self.assertTrue(shown.endswith("three attempts.\n\n  now: not there now\n"), shown)
        self.policy.unlink()
        self.assertIn("· Limits · gone\n", self.show("IDEA-001", "I-2"))

    def test_a_name_that_is_there_twice_now(self) -> None:
        self.add_limits()
        self.policy.write_text("## Limits\n\nOne.\n\n## Limits\n\nTwo.\n", encoding="utf-8")
        shown = self.show("IDEA-001", "I-2")
        self.assertIn("  now, lines 1–3:\n  │ ## Limits\n  │\n  │ One.\n\n  now, lines 5–7:\n", shown)
        self.assertIn("  S-1 · Policy · Limits · changed\n", shown)

    def test_a_long_passage_shows_whole(self) -> None:
        self.write("docs/long.md", LONG)
        self.add(source(1, "Long", "`docs/long.md`"), insight(1, "long", "Long"))
        self.assertIn("  │ Line 40.\n", self.show("IDEA-001", "I-2"))

    def test_a_long_change_in_an_import_starts_where_the_texts_differ(self) -> None:
        self.write("docs/long.md", LONG)
        self.add(source(1, "Long", "`docs/long.md`"), insight(1, "long", "Long"))
        self.write("docs/long.md", LONG.replace("Line 30.", "Changed."))
        self.staged(source(1, "Long", "`docs/long.md`"), cite("I-1", passage="lines 2–2"))
        shown = self.show_import()
        self.assertEqual(shown.count("  … 26 lines above\n  │ Line 27.\n"), 2, shown)
        self.assertIn("  │ Line 29.\n  │ Changed.\n", shown)
        self.assertIn("  │ # Long\n", self.show_import("I-2"))

    def test_a_long_line_starts_where_the_texts_differ(self) -> None:
        line = "word " * 700
        self.write("docs/wide.md", f"# Wide\n{line}three\n")
        self.add(source(1, "Wide", "`docs/wide.md`"), insight(1, "wide", "Wide"))
        self.write("docs/wide.md", f"# Wide\n{line}five {line}\n")
        self.staged(source(1, "Wide", "`docs/wide.md`"), cite("I-1", passage="lines 1–1"))
        shown = self.show_import()
        self.assertIn(
            f"  │ {'word ' * 20}three\n  … of a line of 3,505 characters, without 3,400 before: "
            "idea passages IMPORT-002 I-2 shows it whole\n",
            shown,
        )
        self.assertIn(f"  │ {'word ' * 20}five word", shown)
        self.assertIn("characters, without 3,400 before and 2,605 after:", shown)

    def test_each_place_is_compared(self) -> None:
        """A name that is there twice, once almost as it was."""
        self.write("docs/long.md", LONG)
        self.add(source(1, "Long", "`docs/long.md`"), insight(1, "long", "Long"))
        self.write("docs/long.md", LONG.replace("Line 30.", "Changed.") + LONG.replace("Line 10.", "Changed."))
        self.staged(source(1, "Long", "`docs/long.md`"), cite("I-1", passage="lines 29–30"))
        shown = self.show_import()
        self.assertEqual(shown.count("  … 26 lines above\n"), 1, shown)
        self.assertEqual(shown.count("  … 6 lines above\n  │ Line 7.\n"), 2, shown)

    def test_texts_that_differ_in_blanks_at_line_ends(self) -> None:
        self.add_limits()
        self.edit("attempts.\n", "attempts.  \n")
        self.assertTrue(
            self.show("IDEA-001", "I-2").endswith(
                "attempts.\n\n  that differs from the text as read only in what cannot be seen, such as blanks\n"
            )
        )
        self.edit("three", "five")
        self.assertNotIn("differs from", self.show("IDEA-001", "I-2"))

    def test_two_places_one_almost_as_it_was(self) -> None:
        self.add_limits()
        self.edit("attempts.\n", "attempts.  \n")
        self.policy.write_text("## Limits\n\nNinety.\n\n" + self.policy.read_text(encoding="utf-8"), encoding="utf-8")
        shown = self.show("IDEA-001", "I-2")
        note = "\n\n  that differs from the text as read only in what cannot be seen"
        self.assertEqual(shown.count(note), 1, shown)
        self.assertIn("  now, lines 1–3:\n", shown)
        self.assertIn(f"three attempts.{note}", shown)

    def test_a_pdf_that_changed_elsewhere(self) -> None:
        pdf = self.write("docs/policy.pdf", PDF)
        self.r.commit()
        self.add(
            source(1, "Report", "`docs/policy.pdf`"),
            insight(1, "three", "Limits"),
            given=["--source", "S-new1", self.policy],
        )
        pdf.write_bytes(PDF + b"more")
        shown = self.show("IDEA-001", "I-2", "--source", "S-1", self.policy)
        self.assertIn(" · changed\n", shown)
        self.assertTrue(shown.endswith("\n\n  that is the text as read; the file has changed elsewhere\n"), shown)

    def test_a_document_that_is_empty_now(self) -> None:
        self.add(source(1, "Policy", "`docs/policy.md`"), insight(1, "all", "whole document"))
        self.policy.write_text("", encoding="utf-8")
        shown = self.show("IDEA-001", "I-2")
        self.assertIn("  S-1 · Policy · whole document · changed\n", shown)
        self.assertTrue(shown.endswith("\n\n  now: an empty document\n"), shown)

    def test_two_places_one_as_it_was(self) -> None:
        self.add_limits()
        self.policy.write_text("## Limits\n\nOne.\n\n" + POLICY, encoding="utf-8")
        self.assertIn("· Limits · lines 7–9 · as read\n", self.show("IDEA-001", "I-2"))
        self.assertNotIn("One.", self.show("IDEA-001", "I-2"))

    def test_what_a_link_leads_to_is_what_git_must_track(self) -> None:
        self.write(".gitignore", "secrets.md\n")
        self.write("secrets.md", POLICY)
        (self.r.root / "docs" / "link.md").symlink_to(self.r.root / "secrets.md")
        self.r.commit()
        old = "I-1 — three\n`imported` · docs/link.md, Limits · 2026-11-01"
        self.r.write_raw("IDEA-002", make_idea("IDEA-002", release=4, I=[old]))
        shown = self.show("IDEA-002", "I-1")
        self.assertTrue(shown.endswith("· Limits · not pinned\n\n  now: not tracked by git\n"), shown)

    def test_a_not_pinned_passage(self) -> None:
        old = "I-1 — three\n`imported` · docs/policy.md, lines 9–9 · 2026-11-01"
        self.r.write_raw("IDEA-002", make_idea("IDEA-002", release=4, I=[old]))
        self.assertTrue(
            self.show("IDEA-002", "I-1").endswith("· not pinned\n\n  now:\n  │ Wait a second between two of them.\n")
        )

    def test_an_entry_of_which_the_source_is_gone(self) -> None:
        self.add_limits()
        text = self.r.read("IDEA-001")
        self.r.write_raw("IDEA-001", re.sub(r"(?m)^\*\*S-1 — .*\n(\*.*\n)*", "*(none yet)*\n", text))
        shown = self.show("IDEA-001", "I-2")
        self.assertIn("  S-1 · no such source · Limits · not read here\n", shown)
        self.assertIn("text not in this checkout", shown)

    def test_the_text_of_a_pdf_given_again(self) -> None:
        """The hash is the file's, so it says nothing of the text that is given with it."""
        self.write("docs/policy.pdf", PDF)
        self.r.commit()
        self.add(
            source(1, "Report", "`docs/policy.pdf`"),
            insight(1, "three", "Limits"),
            given=["--source", "S-new1", self.policy],
        )
        other = self.write("other.txt", POLICY.replace("three", "nine"), folder=self.beside)
        shown = self.show("IDEA-001", "I-2", "--source", "S-1", other)
        self.assertIn("· Limits · as read\n", shown)
        self.assertIn("three attempts", shown)
        self.assertEqual(self.r.run("sources", "IDEA-001", "--forget", "S-1")[0], 0)
        shown = self.show("IDEA-001", "I-2", "--source", "S-1", other)
        self.assertIn("text given by the agent · as read\n", shown)
        self.assertIn("nine attempts", shown)

    def test_a_text_given_and_none(self) -> None:
        page = self.scratch("page.md", POLICY)
        self.add(source(1, "Page", PAGE), insight(1, "three", "Limits"), given=["--source", "S-new1", page])
        shown = self.show("IDEA-001", "I-2")
        self.assertIn("· Limits · not read here\n", shown)
        self.assertTrue(shown.endswith("three attempts.\n"))
        page = self.scratch("page.md", POLICY)
        shown = self.show("IDEA-001", "I-2", "--source", "S-1", page)
        self.assertIn("· Limits · lines 3–5 · text given by the agent · as read\n", shown)
        self.assertTrue(page.exists())
        self.assertEqual(self.r.run("sources", "IDEA-001", "--forget", "S-1")[0], 0)
        self.assertIn("text not in this checkout", self.show("IDEA-001", "I-2"))

    def test_a_changed_pdf_without_its_text(self) -> None:
        pdf = self.write("docs/policy.pdf", PDF)
        self.add(
            source(1, "Report", "`docs/policy.pdf`"),
            insight(1, "three", "Limits"),
            given=["--source", "S-new1", self.policy],
        )
        self.assertIn("three attempts", self.show("IDEA-001", "I-2"))
        pdf.write_bytes(PDF + b"more")
        shown = self.show("IDEA-001", "I-2")
        self.assertIn("  now: its text was not given\n", shown)
        self.assertIn("three attempts", shown)

    def test_a_file_git_does_not_track(self) -> None:
        self.write(".gitignore", "docs/\n")
        self.r.git("rm", "-q", "-r", "--cached", "docs")
        self.r.commit()
        self.add_limits()
        self.assertIn("· Limits · lines 3–5 · as read\n", self.show("IDEA-001", "I-2"))
        self.edit("three", "five")
        shown = self.show("IDEA-001", "I-2")
        self.assertIn("  S-1 · Policy · Limits · changed\n", shown)
        self.assertTrue(shown.endswith("three attempts.\n\n  now: not tracked by git\n"), shown)
        old = "I-1 — three\n`imported` · docs/policy.md, Limits · 2026-11-01"
        self.r.write_raw("IDEA-002", make_idea("IDEA-002", release=4, I=[old]))
        shown = self.show("IDEA-002", "I-1")
        self.assertIn("  S-1 · docs/policy.md · Limits · not pinned\n\n  now: not tracked by git\n", shown)

    def test_entries_with_no_source(self) -> None:
        self.assertIn(
            "discovered in src/vendor/client.py on 2026-12-13: not in a source.\n", self.show("IDEA-001", "I-1")
        )

    def test_several_entries_and_refusals(self) -> None:
        self.add_limits()
        self.assertEqual(self.show("IDEA-001", "I-2", "I-1", "I-2").count("I-2 · "), 1)
        self.assertIn("IDEA-001 has no entry I-9", self.refused_view("IDEA-001", "I-1", "I-9"))
        self.assertIn("IMPORT-077", self.refused_view("IMPORT-077"))
        for args in (
            ["IDEA-001"],
            ["IDEA-001", "I-1", "--from", "2"],
            ["IMPORT-001", "--source", "S-1", "x"],
            ["IMPORT-001", "I-new1", "--from", "2"],
            ["IMPORT-001", "--from", "0"],
            ["nonsense"],
            ["IMPORT-1"],
            ["import-001"],
        ):
            with self.subTest(args):
                self.assertEqual(self.r.run("passages", *args)[0], 2)


class TrackedTest(unittest.TestCase):
    def test_the_file_itself(self) -> None:
        with temp_repo() as r:
            for name in ("a.md", "docs/b.md", "secret.md", "[a].md", "docs/*.md"):
                (r.root / name).parent.mkdir(exist_ok=True)
                (r.root / name).write_text("x\n", encoding="utf-8")
            (r.root / "link.md").symlink_to("secret.md")
            r.git("add", "a.md", "docs/b.md", "link.md")
            found = {str(f.relative_to(r.root)) for f in r.root.rglob("*.md") if gitutil.is_tracked(r.root, f)}
            self.assertEqual(found, {"a.md", "docs/b.md"})

    def test_a_file_of_another_repository_inside_this_one(self) -> None:
        with temp_repo() as r:
            inner = r.root / "private"
            inner.mkdir()
            (inner / "s.md").write_text("x\n", encoding="utf-8")
            subprocess.run(["git", "init", "-q"], cwd=inner, check=True)
            subprocess.run(["git", "add", "s.md"], cwd=inner, check=True)
            self.assertTrue(gitutil.is_tracked(inner, inner / "s.md"))
            self.assertFalse(gitutil.is_tracked(r.root, inner / "s.md"))
            self.assertFalse(gitutil.is_tracked(inner, r.root / "a.md"))


@unittest.skipUnless(os.environ.get("IDEA_PERF"), "set IDEA_PERF=1 to run timing tests")
class PerfTest(Showing):
    def test_a_page_of_ten(self) -> None:
        self.many_files(merged=False)
        self.assertLess(median_seconds(self.show_import), 0.2)


if __name__ == "__main__":
    unittest.main()
