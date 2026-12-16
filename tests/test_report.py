import unittest

from idea.document import Link, Note
from idea.report import ReportError, parse_report


def err(text):
    try:
        parse_report(text)
    except ReportError as ex:
        return ex.line, ex.message
    raise AssertionError("no error")


class ReportParseTest(unittest.TestCase):
    def test_each_directive_form(self):
        text = "\n".join([
            '**move A-1 → D** · invalidated · Wrong.',
            '**move CN-1 -> Q as "Is it?"** · demoted · Unsure.',
            '**merge I-2 → I-1** · Same thing.',
            '**answer Q-1 by CN-2 in IDEA-002**',
            '**link O-1** · addresses · Q-1, IDEA-001',
            '**link I-1** · rests on · A-2, R-1 in IDEA-003',
            '**confirm CN-1** · Devon',
            "**prioritize R-1** · won't · Out of scope.",
            '**risk RK-1 → mitigated** · Added a cap.',
            '**risk RK-1 -> open** · Cap removed.',
            '**risk RK-1 → accepted** · Devon · We live with it.',
            '**risk RK-1 → closed** · No longer relevant.',
            '**risk RK-2 → happened as I-3** · It happened.',
        ])
        r = parse_report(text)
        kinds = [d.kind for d in r.directives]
        self.assertEqual(kinds, ["move", "move", "merge", "answer", "link", "link", "confirm", "prioritize",
                                 "risk", "risk", "risk", "risk", "risk"])
        d = r.directives
        self.assertEqual((d[1].entry, d[1].target, d[1].headline, d[1].op), ("CN-1", "Q", "Is it?", "demoted"))
        self.assertEqual(str(d[3].by), "CN-2 in IDEA-002")
        self.assertEqual([str(x) for x in d[4].refs], ["Q-1", "IDEA-001"])
        self.assertEqual(d[7].priority, "won't")
        self.assertEqual((d[10].state, d[10].person), ("accepted", "Devon"))
        self.assertEqual((d[12].state, d[12].caused), ("happened", "I-3"))

    def test_new_entries_and_escaping(self):
        r = parse_report("\n".join([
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
        ]))
        a, b = r.new_entries
        self.assertEqual(a.body, ["Body.", "", "*not a tail*", "**move A-1 → D** · not a directive"])
        self.assertEqual([t.name for _, t in a.tail], ["narrows"])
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
        self.assertIn("not allowed on a insight", err("**I-new1 — i**\n`assumed` · - · 2026-12-15\n*priority:* must · 2026-12-15 · x")[1])
        self.assertIn("written by the writer", err("**Q-new1 — q?**\n`assumed` · - · 2026-12-15\n*answered by:* I-1")[1])
        imported_cn = parse_report("**CN-new1 — c**\n`imported` · doc.md, p2 · 2026-12-15")
        self.assertEqual(imported_cn.new_entries[0].provenance.kind, "imported")
        self.assertIn("no new entry defines", err("**link Q-1** · narrows · I-new2")[1])
        self.assertIn("no new entry defines", err("**move A-1 → D** · invalidated · See I-new4.")[1])
        self.assertIn("' · '", err("**move A-1 → D** · invalidated · a · b")[1])
        self.assertIn("', '", err("**confirm CN-1** · Devon, Sam")[1])
        self.assertIn("outside any entry", err("stray text")[1])
        self.assertIn("empty", err("\n\n")[1])
        self.assertIn("defined twice", err("**Q-new1 — a?**\n`assumed` · - · 2026-12-15\n**Q-new1 — b?**\n`assumed` · - · 2026-12-15")[1])

    def test_reconciling_items(self):
        r = parse_report("\n".join([
            "**I-new1 — x**", "`assumed` · - · 2026-12-15", "*kills:* Q-1",
            "**R-new1 — r**", "`stated` · D · 2026-12-15", "*priority:* should · 2026-12-15 · x",
            "**link I-1** · supersedes · I-2", "**link I-1** · narrows · Q-2",
            "**risk RK-1 → mitigated** · x", "**risk RK-1 → accepted** · D · x",
        ]))
        self.assertEqual([ln for ln, _ in r.reconciling()], [3, 6, 7, 10])


if __name__ == "__main__":
    unittest.main()
