from __future__ import annotations

import unittest

from idea.frontmatter import SchemaError, read_header, read_staging_header, write_header, write_staging_header

from tests.helpers import fixture


class FrontmatterTest(unittest.TestCase):
    def setUp(self):
        self.text = fixture("example-day3.md")

    def test_round_trip(self):
        header, body = read_header(self.text)
        self.assertEqual(header["update_count"], 3)
        self.assertEqual(header["resolves_into"], ["docs/designs/batch-retries.md"])
        self.assertEqual(write_header(header) + body, self.text)

    def bad(self, old: str, new: str) -> str:
        with self.assertRaises(SchemaError) as cm:
            read_header(self.text.replace(old, new, 1))
        return str(cm.exception)

    def test_missing_field(self):
        self.assertIn("'movements' is missing", self.bad("movements: 2\n", ""))

    def test_unknown_field(self):
        self.assertIn("unknown header field 'colour'", self.bad("movements: 2\n", "colour: 1\n"))

    def test_out_of_order(self):
        msg = self.bad('opened: "2026-12-13"\nupdated: "2026-12-15"', 'updated: "2026-12-15"\nopened: "2026-12-13"')
        self.assertIn("out of order", msg)

    def test_wrong_types(self):
        self.assertIn("'update_count' must be", self.bad("update_count: 3", 'update_count: "3"'))
        self.assertIn("'status' must be", self.bad('status: "active"', 'status: "done"'))
        self.assertIn("'opened' must be", self.bad('opened: "2026-12-13"', 'opened: "13 Dec"'))
        self.assertIn("'resolves_into' must be", self.bad('resolves_into: ["docs', 'resolves_into: [1, "docs'))
        self.assertIn("not valid JSON", self.bad('title: "Retry', "title: Retry"))

    def test_extra_field_at_end(self):
        self.assertIn(
            "unknown header field 'extra'", self.bad("budget_lines: 1000\n", "budget_lines: 1000\nextra: 1\n")
        )

    def test_no_header(self):
        with self.assertRaises(SchemaError):
            read_header("# no header\n")


DIGEST = "9c1e4b7a0d2f6e8c3b5a7d9f1e0c2b4a6d8f0e1c3b5a7d9f2e4c6b8a0d1f3e5c"
LAST = '{"R": 0, "A": 0, "Q": 1, "O": 2, "I": 2, "CN": 0, "RK": 0, "C": 3}'
TARGET_HEADER = (
    "---\n"
    'id: "IMPORT-002"\ntarget: "IDEA-001"\ntitle: "Retry policy"\ncreated: "2026-12-15"\n'
    f'updated: "2026-12-15"\nsources: ["wiki/Retry"]\ntarget_digest: "{DIGEST}"\nlast_used: {LAST}\n'
    "---\n\nbody\n"
)
NEW_HEADER = (
    "---\n"
    'id: "IMPORT-001"\ntarget: "new"\ntitle: "Vendor limits"\ncreated: "2026-12-15"\n'
    f'updated: "2026-12-15"\nsources: []\ntarget_digest: ""\nlast_used: {LAST}\nresolves_into: []\nbudget_lines: 1000\n'
    "---\n\nbody\n"
)


class StagingHeaderTest(unittest.TestCase):
    def test_round_trips(self):
        for text in (TARGET_HEADER, NEW_HEADER):
            header, body = read_staging_header(text)
            self.assertEqual(write_staging_header(header) + body, text)
        self.assertEqual(read_staging_header(NEW_HEADER)[0]["budget_lines"], 1000)

    def bad(self, text: str, old: str, new: str) -> str:
        with self.assertRaises(SchemaError) as cm:
            read_staging_header(text.replace(old, new, 1))
        return str(cm.exception)

    def test_refusals(self):
        for text in (TARGET_HEADER, NEW_HEADER):
            with self.subTest(target=text.split("\n")[2]):
                self.assertIn(
                    "'sources' is missing",
                    self.bad(text, 'sources: ["wiki/Retry"]\n' if "IDEA" in text else "sources: []\n", ""),
                )
                self.assertIn("unknown header field 'extra'", self.bad(text, "last_used", "extra: 1\nlast_used"))
                self.assertIn(
                    "out of order",
                    self.bad(
                        text,
                        'created: "2026-12-15"\nupdated: "2026-12-15"',
                        'updated: "2026-12-15"\ncreated: "2026-12-15"',
                    ),
                )
        self.assertIn(
            "unknown header field 'budget_lines'", self.bad(TARGET_HEADER, "last_used", "budget_lines: 1000\nlast_used")
        )
        self.assertIn("'budget_lines' is missing", self.bad(NEW_HEADER, "budget_lines: 1000\n", ""))
        self.assertIn("'resolves_into' is missing", self.bad(NEW_HEADER, "resolves_into: []\n", ""))

    def test_field_values(self):
        self.assertIn("'id' must be", self.bad(TARGET_HEADER, 'id: "IMPORT-002"', 'id: "IDEA-002"'))
        self.assertIn("'target' must be", self.bad(TARGET_HEADER, 'target: "IDEA-001"', 'target: "IMPORT-001"'))
        self.assertIn("'target_digest' must be", self.bad(TARGET_HEADER, DIGEST, DIGEST.upper()))
        self.assertIn("'last_used' must be", self.bad(TARGET_HEADER, ', "C": 3}', "}"))
        self.assertIn("'last_used' must be", self.bad(TARGET_HEADER, '"C": 3', '"C": -1'))

    def test_idea_headers_unchanged(self):
        text = fixture("example-day3.md")
        header, body = read_header(text)
        self.assertEqual(write_header(header) + body, text)
        with self.assertRaises(SchemaError):
            read_header(TARGET_HEADER)


if __name__ == "__main__":
    unittest.main()


class Release3StagingHeaderTest(unittest.TestCase):
    """Release 3: `last_used` with or without `FL`, and the optional `for_review` and `review` keys."""

    def test_last_used_with_fl(self):
        text = TARGET_HEADER.replace('"RK": 0, "C"', '"RK": 0, "FL": 2, "C"')
        header, body = read_staging_header(text)
        self.assertEqual(header["last_used"]["FL"], 2)
        self.assertEqual(write_staging_header(header) + body, text)

    def test_optional_keys(self):
        both = TARGET_HEADER.replace("\n---\n\nbody", '\nfor_review: true\nreview: "hostile"\n---\n\nbody')
        for text in (both, both.replace("for_review: true\n", ""), both.replace('review: "hostile"\n', "")):
            with self.subTest(text=text):
                header, body = read_staging_header(text)
                self.assertEqual(write_staging_header(header) + body, text)
        with self.assertRaises(SchemaError):
            read_staging_header(both.replace("for_review: true", "for_review: false"))
        swapped = TARGET_HEADER.replace("\n---\n\nbody", '\nreview: "hostile"\nfor_review: true\n---\n\nbody')
        with self.assertRaises(SchemaError):
            read_staging_header(swapped)
        with self.assertRaises(SchemaError):
            read_header(TARGET_HEADER.replace("\n---\n\nbody", "\nfor_review: true\n---\n\nbody"))
