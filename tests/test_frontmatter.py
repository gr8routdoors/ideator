import unittest

from idea.frontmatter import SchemaError, read_header, write_header
from tests.helpers import fixture


class FrontmatterTest(unittest.TestCase):
    def setUp(self):
        self.text = fixture("example-day3.md")

    def test_round_trip(self):
        header, body = read_header(self.text)
        self.assertEqual(header["update_count"], 3)
        self.assertEqual(header["resolves_into"], ["docs/designs/batch-retries.md"])
        self.assertEqual(write_header(header) + body, self.text)

    def bad(self, old, new):
        with self.assertRaises(SchemaError) as cm:
            read_header(self.text.replace(old, new, 1))
        return str(cm.exception)

    def test_missing_field(self):
        self.assertIn("'movements' is missing", self.bad("movements: 2\n", ""))

    def test_unknown_field(self):
        self.assertIn("unknown header field 'colour'", self.bad('movements: 2\n', 'colour: 1\n'))

    def test_out_of_order(self):
        msg = self.bad('opened: "2026-12-13"\nupdated: "2026-12-15"', 'updated: "2026-12-15"\nopened: "2026-12-13"')
        self.assertIn("out of order", msg)

    def test_wrong_types(self):
        self.assertIn("'update_count' must be", self.bad("update_count: 3", 'update_count: "3"'))
        self.assertIn("'status' must be", self.bad('status: "active"', 'status: "done"'))
        self.assertIn("'opened' must be", self.bad('opened: "2026-12-13"', 'opened: "13 Dec"'))
        self.assertIn("'resolves_into' must be", self.bad('resolves_into: ["docs', 'resolves_into: [1, "docs'))
        self.assertIn("not valid JSON", self.bad('title: "Retry', 'title: Retry'))

    def test_extra_field_at_end(self):
        self.assertIn("unknown header field 'extra'", self.bad("budget_lines: 1000\n", "budget_lines: 1000\nextra: 1\n"))

    def test_no_header(self):
        with self.assertRaises(SchemaError):
            read_header("# no header\n")


if __name__ == "__main__":
    unittest.main()
