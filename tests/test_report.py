from __future__ import annotations

import unittest

from idea.document import Link, Note
from idea.report import ReportError, parse_report


def err(text: str) -> tuple[int, str]:
    try:
        parse_report(text)
    except ReportError as ex:
        return ex.line, ex.message
    raise AssertionError("no error")


class ReportParseTest(unittest.TestCase):
    def test_each_directive_form(self):
        text = "\n".join(
            [
                "**move A-1 → D** · invalidated · Wrong.",
                '**move CN-1 -> Q as "Is it?"** · demoted · Unsure.',
                "**merge I-2 → I-1** · Same thing.",
                "**answer Q-1 by CN-2 in IDEA-002**",
                "**link O-1** · addresses · Q-1, IDEA-001",
                "**link I-1** · rests on · A-2, R-1 in IDEA-003",
                "**confirm CN-1** · Devon",
                "**prioritize R-1** · won't · Out of scope.",
                "**risk RK-1 → mitigated** · Added a cap.",
                "**risk RK-1 -> open** · Cap removed.",
                "**risk RK-1 → accepted** · Devon · We live with it.",
                "**risk RK-1 → closed** · No longer relevant.",
                "**risk RK-2 → happened as I-3** · It happened.",
            ]
        )
        r = parse_report(text)
        kinds = [d.kind for d in r.directives]
        self.assertEqual(
            kinds,
            [
                "move",
                "move",
                "merge",
                "answer",
                "link",
                "link",
                "confirm",
                "prioritize",
                "risk",
                "risk",
                "risk",
                "risk",
                "risk",
            ],
        )
        d = r.directives
        self.assertEqual((d[1].entry, d[1].target, d[1].headline, d[1].op), ("CN-1", "Q", "Is it?", "demoted"))
        self.assertEqual(str(d[3].by), "CN-2 in IDEA-002")
        self.assertEqual([str(x) for x in d[4].refs], ["Q-1", "IDEA-001"])
        self.assertEqual(d[7].priority, "won't")
        self.assertEqual((d[10].state, d[10].person), ("accepted", "Devon"))
        self.assertEqual((d[12].state, d[12].caused), ("happened", "I-3"))

    def test_new_entries_and_escaping(self):
        r = parse_report(
            "\n".join(
                [
                    "**I-new1 — Found it.**",
                    "`discovered` · a.py · 2026-12-15",
                    "Body.",
                    "",
                    "\\*not a tail*",
                    "\\**move A-1 → D** · not a directive",
                    "*narrows:* Q-1",
                    "",
                    "**CN-new1 — Decided.**",
                    "`derived` · from I-new1 · 2026-12-15",
                    "*confirmed by:* Devon · 2026-12-15",
                    "*rests on:* I-new1",
                ]
            )
        )
        a, b = r.new_entries
        self.assertEqual(a.body, ["Body.", "", "*not a tail*", "**move A-1 → D** · not a directive"])
        self.assertEqual([t.name if isinstance(t, Link) else t for _, t in a.tail], ["narrows"])
        self.assertEqual(str(b.provenance.from_refs[0]), "I-new1")
        self.assertIsInstance(b.tail[0][1], Note)
        self.assertIsInstance(b.tail[1][1], Link)
        self.assertEqual(r.placeholders, ["I-new1", "CN-new1"])

    def test_errors_name_line_and_rule(self):
        self.assertEqual(err("**Q-new1 — q?**\n`stated` · D · 2026-12-15\n**move Q-1 → X** · killed · x")[0], 3)
        self.assertIn("not a kind", err("**move Q-1 → X** · killed · x")[1])
        self.assertIn("unknown operation", err("**move Q-1 → D** · binned · x")[1])
        self.assertIn("unknown link", err("**link Q-1** · likes · Q-2")[1])
        self.assertIn("unknown priority", err("**prioritize R-1** · maybe · x")[1])
        self.assertIn("unknown risk state", err("**risk RK-1 → gone** · x")[1])
        self.assertIn("provenance", err("**Q-new1 — q?**\n`guessed` · - · 2026-12-15")[1])
        self.assertIn("real number", err("**Q-3 — q?**\n`stated` · D · 2026-12-15")[1])
        self.assertIn("discarding is a move", err("**D-new1 — d**\n`assumed` · - · 2026-12-15")[1])
        self.assertIn("not allowed on a question", err("**Q-new1 — q?**\n`assumed` · - · 2026-12-15\n*meets:* R-1")[1])
        self.assertIn(
            "not allowed on a insight",
            err("**I-new1 — i**\n`assumed` · - · 2026-12-15\n*priority:* must · 2026-12-15 · x")[1],
        )
        self.assertIn(
            "written by the writer", err("**Q-new1 — q?**\n`assumed` · - · 2026-12-15\n*answered by:* I-1")[1]
        )
        imported_cn = parse_report("**CN-new1 — c**\n`imported` · doc.md, p2 · 2026-12-15")
        self.assertEqual(imported_cn.new_entries[0].provenance.kind, "imported")
        self.assertIn("no new entry defines", err("**link Q-1** · narrows · I-new2")[1])
        self.assertIn("no new entry defines", err("**move A-1 → D** · invalidated · See I-new4.")[1])
        self.assertIn("' · '", err("**move A-1 → D** · invalidated · a · b")[1])
        self.assertIn("', '", err("**confirm CN-1** · Devon, Sam")[1])
        self.assertIn("outside any entry", err("stray text")[1])
        self.assertIn("empty", err("\n\n")[1])
        self.assertIn(
            "defined twice",
            err("**Q-new1 — a?**\n`assumed` · - · 2026-12-15\n**Q-new1 — b?**\n`assumed` · - · 2026-12-15")[1],
        )

    def test_reconciling_items(self):
        r = parse_report(
            "\n".join(
                [
                    "**I-new1 — x**",
                    "`assumed` · - · 2026-12-15",
                    "*kills:* Q-1",
                    "**R-new1 — r**",
                    "`stated` · D · 2026-12-15",
                    "*priority:* should · 2026-12-15 · x",
                    "**link I-1** · supersedes · I-2",
                    "**link I-1** · narrows · Q-2",
                    "**risk RK-1 → mitigated** · x",
                    "**risk RK-1 → accepted** · D · x",
                ]
            )
        )
        self.assertEqual([ln for ln, _ in r.reconciling()], [3, 6, 7, 10])


IMP = "`imported` · S-new1, line 2 · 2026-12-15 · Says so."


class Release2ParseTest(unittest.TestCase):
    def test_cite(self):
        d = parse_report("**cite R-1** · S-new1, Constraints · Gives the limit.").directives[0]
        self.assertEqual((d.kind, d.entry, d.citation.cited.source), ("cite", "R-1", "S-new1"))
        self.assertEqual((d.citation.cited.passage, d.citation.reason), ("Constraints", "Gives the limit."))
        self.assertIn("a citation starts with '<source>, <passage>'", err("**cite R-1** · just-a-doc")[1])
        self.assertIn("' · '", err("**cite R-1** · S-new1, 00:14 · Priya · said so")[1])

    def test_a_new_entry_that_cites_twice(self):
        also = "*also in:* S-new2, line 3 · 2026-12-15 · Agrees."
        rep = parse_report(f"**I-new1 — i**\n{IMP}\n{also}")
        self.assertEqual([c.citation.reason for c in rep.citations()], ["Says so.", "Agrees."])

    def test_imported_requirement_needs_priority(self):
        self.assertIn("an imported requirement needs a priority note", err(f"**R-new1 — r**\n{IMP}")[1])
        r = parse_report(f"**R-new1 — r**\n{IMP}\n*priority:* must · 2026-12-15 · said as a must")
        self.assertEqual(r.new_entries[0].prefix, "R")

    def test_take_downs(self):
        r = parse_report(
            "**invalidate A-2 in IDEA-003 by I-4** · resends\n**kill O-2 in IDEA-003 by I-4** · x\n"
            "**close RK-1 in IDEA-003 by A-5** · gone"
        )
        self.assertEqual(
            [(d.kind, d.entry, d.idea, d.by) for d in r.directives],
            [
                ("invalidate", "A-2", "IDEA-003", "I-4"),
                ("kill", "O-2", "IDEA-003", "I-4"),
                ("close", "RK-1", "IDEA-003", "A-5"),
            ],
        )
        self.assertEqual([ln for ln, _ in r.reconciling()], [1, 2, 3])
        line, msg = err(f"**I-new1 — i**\n{IMP}\n**invalidate A-2 in IDEA-003 by I-new1** · x")
        self.assertEqual(line, 3)
        self.assertIn("the entry that takes down must already be in the idea; record it first", msg)
        self.assertIn("take-down must be", err("**invalidate A-2 by I-4** · x")[1])

    def test_invalidates_not_a_report_link(self):
        self.assertIn(
            "invalidates is written by **invalidate**", err("**link I-4** · invalidates · A-2 in IDEA-003")[1]
        )
        self.assertIn(
            "invalidates is written by **invalidate**",
            err("**I-new1 — i**\n`assumed` · - · 2026-12-15\n*invalidates:* A-2 in IDEA-003")[1],
        )

    def test_known_placeholders(self):
        r = parse_report("**link I-new2** · supports · Q-new1", known=frozenset({"I-new2", "Q-new1"}))
        self.assertEqual(r.directives[0].entry, "I-new2")
        with self.assertRaises(ReportError) as cm:
            parse_report("**link I-new2** · supports · Q-new3", known=frozenset({"I-new2"}))
        self.assertIn("no new entry defines", cm.exception.message)

    def test_imports_and_confirms(self):
        self.assertTrue(parse_report(f"**I-new1 — i**\n{IMP}").imports())
        self.assertTrue(parse_report("**cite R-1** · S-new1, line 1 · x").imports())
        self.assertFalse(parse_report("**I-new1 — i**\n`assumed` · - · 2026-12-15").imports())
        r = parse_report(
            "\n".join(
                [
                    "**confirm CN-1** · Devon",
                    "**move O-1 → CN** · promoted · chosen",
                    "**move I-1 → D** · killed · no",
                    "**CN-new1 — c**",
                    "`assumed` · - · 2026-12-15",
                ]
            )
        )
        self.assertEqual(r.confirms(), [(1, "CN-1"), (2, "O-1"), (4, "CN-new1")])


class WithdrawReportTest(unittest.TestCase):
    """Release 4: `**withdraw E** · person · reason` (G§10)."""

    def test_withdraw(self):
        rep = parse_report(
            "**withdraw I-7** · Priya · the meeting notes were a draft\n**withdraw CN-3** · Priya · same\n"
        )
        got = [(d.kind, d.entry, d.person, d.reason) for d in rep.directives]
        self.assertEqual(
            got,
            [
                ("withdraw", "I-7", "Priya", "the meeting notes were a draft"),
                ("withdraw", "CN-3", "Priya", "same"),
            ],
        )
        self.assertEqual(rep.reconciling(), [(1, "'withdraw'"), (2, "'withdraw'")])

    def test_refusals(self):
        cases = [
            ("**withdraw I-new1** · Priya · x\n", "a staged entry is never withdrawn; drop it from the staging file"),
            ("**withdraw I-1** · Priya\n", "a withdraw must be '**withdraw <entry>** · <person> · <reason>'"),
            ("**withdraw I-1**\n", "a withdraw must be"),
            ("**withdraw I-1** · Pri, ya · x\n", "must not contain ', '"),
            ("**withdraw I-1** · Priya · x · y\n", "a withdraw must be"),
        ]
        for text, want in cases:
            with self.subTest(text=text):
                self.assertIn(want, err(text)[1])


if __name__ == "__main__":
    unittest.main()


class FlawReportTest(unittest.TestCase):
    """Release 3: new Flaws and the `flaw` directive."""

    def test_new_flaw(self):
        rep = parse_report(
            "**FL-new1 — contradiction: R-3 caps retries at three; I-9 describes five**\n"
            "`reviewed` · hostile reviewer · 2026-12-16\nThe two disagree.\n*targets:* R-3, I-9\n"
        )
        ne = rep.new_entries[0]
        self.assertEqual((ne.placeholder, ne.flaw_type), ("FL-new1", "contradiction"))
        self.assertEqual(ne.headline, "R-3 caps retries at three; I-9 describes five")
        link = ne.tail[0][1]
        assert isinstance(link, Link)
        self.assertEqual((link.name, [str(r) for r in link.refs]), ("targets", ["R-3", "I-9"]))
        renumbered = rep.renumber({"FL-new1": "FL-1"})
        self.assertEqual(renumbered.new_entries[0].flaw_type, "contradiction")

    def test_flaw_directives(self):
        rep = parse_report(
            "**I-new1 — Fixed.**\n`stated` · Priya · 2026-12-16\n"
            "**flaw FL-4 → fixed by I-new1** · Priya · I-new1 covers it\n"
            "**flaw FL-3 → accepted** · Priya · tidy later\n"
            "**flaw FL-3 -> open** · Priya · not after all\n"
            "**flaw FL-2 → rejected** · Priya · same as FL-1\n"
            "**flaw FL-5 → fixed by CN-1 in IDEA-004** · Priya · taken down there\n"
        )
        got = [(d.entry, d.state, str(d.by) if d.by else None, d.person, d.reason) for d in rep.flaw_directives()]
        self.assertEqual(
            got,
            [
                ("FL-4", "fixed", "I-new1", "Priya", "I-new1 covers it"),
                ("FL-3", "accepted", None, "Priya", "tidy later"),
                ("FL-3", "open", None, "Priya", "not after all"),
                ("FL-2", "rejected", None, "Priya", "same as FL-1"),
                ("FL-5", "fixed", "CN-1 in IDEA-004", "Priya", "taken down there"),
            ],
        )
        self.assertEqual([what for _, what in rep.reconciling()], ["'flaw'"] * 5)

    def test_refusals(self):
        cases = [
            ("**flaw FL-1 → closed** · Priya · x\n", "a flaw directive must be"),
            ("**flaw FL-1 → accepted** · Priya\n", "a flaw directive must be"),
            ("**flaw I-1 → accepted** · Priya · x\n", "I-1 is not a Flaw"),
            ("**flaw FL-1 → fixed by** · Priya · x\n", "a flaw directive must be"),
            ("**flaw FL-1 → accepted** · Pri, ya · x\n", "must not contain ', '"),
            ("**FL-new1 — style: nits**\n`reviewed` · hostile reviewer · 2026-12-16\n", "must start with its type"),
            ("**FL-new1 — gap: none**\n`reviewed` · a; b · 2026-12-16\n", "must not contain '; '"),
        ]
        for text, want in cases:
            with self.subTest(text=text):
                self.assertIn(want, err(text)[1])
