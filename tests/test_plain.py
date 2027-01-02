"""Release 5, Phase 3: how a line of someone else's text is printed (idea-sources.md, "The passage view")."""

from __future__ import annotations

import unittest

from idea import plain


class PlainTest(unittest.TestCase):
    def test_shown_as_they_are(self) -> None:
        for line in (
            "",
            "  indented\tcode",
            "é e\u0301 ü ß",
            "עִבְרִית",
            "می\u200cخوب",
            "क्\u200dष",
            "👩\u200d👩\u200d👧 ❤\ufe0f 1\ufe0f\u20e3 👨🏽\u200d💻 👩\u200d⚕\ufe0f 🇪🇸",
            " " * 40 + "deep",
        ):
            with self.subTest(ascii(line)):
                self.assertEqual(plain.shown(line), line)

    def test_shown_as_codes(self) -> None:
        for line, shown in (
            ("a\x07\x1b[2Kb", "a\\u0007\\u001b[2Kb"),
            ("a\u202eb\u2066c\u200f", "a\\u202eb\\u2066c\\u200f"),
            ("a\u2028b", "a\\u2028b"),
            ("a\u200bb\u00ad\ufeff", "a\\u200bb\\u00ad\\ufeff"),
            ("pa\u200dy\u200c", "pa\\u200dy\\u200c"),
            ("\u3164x\u2800y", "\\u3164x\\u2800y"),
            ("🏴\U000e0067\U000e007f", "🏴\\U000e0067\\U000e007f"),
            ("a\ufe0f葛\U000e0100", "a\\ufe0f葛\\U000e0100"),
            ("Z" + "\u0301" * 6, "Z" + "\u0301" * 4 + "\\u0301" * 2),
            ("lone \ud800", "lone \\ud800"),
            ("中\u200d文 한\u200c국", "中\\u200d文 한\\u200c국"),
            ("wait!\ufe0fnow", "wait!\\ufe0fnow"),
        ):
            with self.subTest(ascii(line)):
                self.assertEqual(plain.shown(line), shown)

    def test_long_runs_of_blanks(self) -> None:
        self.assertEqual(plain.shown("a" + " " * 41 + "b"), "a [41 blanks] b")
        self.assertEqual(plain.shown("a" + "\t" * 9 + "b"), "a [9 blanks] b")
        self.assertEqual(plain.shown("a" + "\u2003" * 50 + "b"), "a [50 blanks] b")
        self.assertEqual(plain.shown("a" + " " * 60), "a")
        self.assertEqual(plain.shown("a" + " \t" * 20 + "b"), "a [40 blanks] b")
        for line in (" " * 40 + "b", "\t" * 8 + "b", "a  b"):
            self.assertEqual(plain.shown(line), line)

    def test_texts_that_look_alike(self) -> None:
        for other in ("at most three ", "at\u00a0most  three", "at most three"):
            self.assertTrue(plain.look_alike(["at most three"], [other]))
        self.assertTrue(plain.look_alike(["caf\u00e9"], ["cafe\u0301"]))
        for others in (["at most five"], ["at most thr\u200bee"], ["at most three", "more"], []):
            self.assertFalse(plain.look_alike(["at most three"], others))


if __name__ == "__main__":
    unittest.main()
