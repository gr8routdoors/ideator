"""Release 5 (idea-sources.md): citations and sources as the files have them, and which of an
entry's citations still count."""

from __future__ import annotations

import unittest

from idea import citations
from idea.citations import BadSource, Citation, Cited, Source, StagedSource

DAY = "2026-12-15"
OLD = Cited("S-1", "Limits", "sha256:9be07712ac3d5e40")
NEW = Cited("S-1", "Limits", "sha256:41d0c6a7e95b3f28")
ONE_BEFORE_PINNING = Citation(Cited("wiki/Retry", "Limits", None), DAY)


def cites(cited: Cited, reason: str, old: Cited | None = None) -> Citation:
    return Citation(cited, DAY, reason, old)


class CitationTest(unittest.TestCase):
    def test_round_trips(self) -> None:
        for citation in (cites(OLD, "The cap."), cites(NEW, "The cap.", OLD), ONE_BEFORE_PINNING):
            with self.subTest(citation=citation):
                self.assertEqual(citations.parse_citation(citation.render()), citation)
                self.assertIsNone(citations.filed_error(citation))
        self.assertEqual(
            cites(NEW, "The cap.", OLD).render(),
            "S-1, Limits · sha256:41d0c6a7e95b3f28 · 2026-12-15 · "
            "in place of S-1, Limits · sha256:9be07712ac3d5e40 · The cap.",
        )

    def test_a_passage_with_a_comma(self) -> None:
        cited = citations.parse_citation(f"S-1, Limits, and why · {OLD.pin} · {DAY} · x").cited
        self.assertEqual((cited.source, cited.passage), ("S-1", "Limits, and why"))

    def test_refused(self) -> None:
        for text, message in (
            (f"S-1 · {DAY}", "a citation starts with '<source>, <passage>'"),
            ("S-1, Limits", "must have the date"),
            (f"S-1, Limits · {OLD.pin} · 2026-13-40 · x", "must have the date"),
            (f"S-1, Limits · {OLD.pin} · {DAY} · x · y", "a reason must not contain ' · '"),
            (f"S-1, Limits · {OLD.pin} · {DAY} · in place of S-1, Limits · in place of S-1, x", "must not start with"),
            (f"S-1, Limits · {DAY} · {OLD.pin}", "a reason must not start with a hash"),
        ):
            with self.subTest(text=text), self.assertRaises(BadSource) as cm:
                citations.parse_citation(text)
            self.assertIn(message, str(cm.exception))

    def test_what_an_idea_file_takes(self) -> None:
        no_pin = Cited("S-1", "Limits", None)
        for citation, message in (
            (cites(no_pin, "The cap."), "a citation with a reason must have a hash"),
            (cites(OLD, ""), "a citation with a hash must have a reason"),
            (cites(OLD._replace(source="wiki/Retry"), "x"), "must name a source, S-n, not 'wiki/Retry'"),
        ):
            self.assertIn(message, citations.filed_error(citation) or "")


class ComparedTest(unittest.TestCase):
    def test_one_passage_for_two_reasons(self) -> None:
        both = [cites(OLD, "The cap."), cites(OLD, "The cause.")]
        self.assertEqual(citations.compared(both), both)

    def test_in_place_of_takes_every_reason_of_that_citation(self) -> None:
        other = cites(OLD._replace(source="S-2"), "Another source.")
        cap, cause = cites(NEW, "The cap.", OLD), cites(NEW, "The cause.", OLD)
        old = [cites(OLD, "The cap."), cites(OLD, "The cause."), other]
        self.assertEqual(citations.compared([*old, cap, cause]), [other, cap, cause])

    def test_a_later_citation_without_it_takes_nothing(self) -> None:
        both = [cites(OLD, "The cap."), cites(NEW, "The cap.")]
        self.assertEqual(citations.compared(both), both)

    def test_another_passage_or_source_can_take_its_place(self) -> None:
        for new in (Cited("S-1", "Caps", NEW.pin), Cited("S-3", "line 4", NEW.pin)):
            last = cites(new, "The cap.", OLD)
            self.assertEqual(citations.compared([cites(OLD, "The cap."), last]), [last])

    def test_one_from_before_release_5(self) -> None:
        old = Citation(Cited("S-1", "Limits", None), DAY)
        new = cites(NEW, "The cap.", old.cited)
        self.assertEqual(citations.compared([old, new]), [new])

    def test_what_goes_to_another_entry(self) -> None:
        self.assertEqual(citations.carried([cites(OLD, "x"), cites(NEW, "y", OLD)]), [cites(NEW, "y")])

    def test_where_an_entry_is_from(self) -> None:
        moved = Cited("S-2", "Caps", NEW.pin)
        self.assertEqual(citations.origins([cites(OLD, "x"), cites(moved, "More.")]), ["S-1"])
        self.assertEqual(citations.origins([cites(OLD, "x"), cites(NEW, "x", OLD), cites(moved, "x", NEW)]), ["S-2"])
        both = [cites(OLD, "x"), cites(NEW, "x", OLD), cites(moved, "x", OLD)]
        self.assertEqual(citations.origins(both), ["S-1", "S-2"])

    def test_what_a_citation_can_take_the_place_of(self) -> None:
        before = [cites(OLD, "x"), cites(NEW, "x", OLD)]
        self.assertIsNone(citations.replacement_error(cites(Cited("S-1", "Caps", OLD.pin), "x", NEW), before))
        self.assertIn("is as it was", citations.replacement_error(cites(NEW, "y", NEW), before) or "")
        self.assertIn("no citation", citations.replacement_error(cites(NEW, "y", OLD), before) or "")


class SourceTest(unittest.TestCase):
    def test_round_trip(self) -> None:
        chunk = [
            "**S-2 — Retry solutioning**",
            "*address:* `docs/retry.md`",
            "*also at:* `docs/old.md`",
            "*also at:* https://example.com/retry",
            "*type:* wiki_page · text/markdown · generated",
        ]
        source = citations.parse_source(chunk)
        self.assertEqual(source.render(), chunk)
        self.assertEqual((source.number, len(source.also_at)), (2, 2))
        self.assertTrue(citations.is_generated(source.kind))

    def test_refused(self) -> None:
        head, address, kind = "**S-2 — Retry**", "*address:* `docs/retry.md`", "*type:* wiki_page"
        lines = "a source has these lines, in this order"
        for chunk, message in (
            (["**S-new2 — x**", address, kind], "a source is headed by S-n, not S-newN"),
            ([head, kind], lines),
            ([head, kind, address], lines),
            ([head, address, address, kind], lines),
            ([head, "*address:* docs/retry.md", kind], "an address must be a path in backticks"),
            ([head, address, "*type:* Wiki Page"], "a type must be a lowercase word"),
            ([head, address, kind, "*seen:* yesterday"], "is not a line of a source"),
        ):
            with self.subTest(chunk=chunk), self.assertRaises(BadSource) as cm:
                citations.parse_source(chunk)
            self.assertIn(message, str(cm.exception))

    def test_named_by_number_title_or_address(self) -> None:
        one = Source("S-1", "Retry", "`docs/retry.md`", "wiki_page", ["`docs/old.md`"])
        two = Source("S-2", "Retry", "https://example.com/a")
        for name, found in (
            ("S-2", [two]),
            ("Retry", [one, two]),
            ("docs/old.md", [one]),
            ("HTTPS://Example.com/a", [two]),
            ("docs/other.md", []),
        ):
            self.assertEqual(citations.by_name([one, two], name), found, name)

    def test_a_staged_source(self) -> None:
        chunk = ["**S-new1 — Retry**", "*address:* `docs/retry.md`", "*type:* wiki_page", "*same as:* S-2"]
        source = citations.parse_reported_source(chunk)
        self.assertIsInstance(source, StagedSource)
        self.assertEqual((source.number, source.same_as), (1, "S-2"))


if __name__ == "__main__":
    unittest.main()
