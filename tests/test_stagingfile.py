from __future__ import annotations

import copy
import re
import unittest
from typing import Any

from idea.frontmatter import SchemaError
from idea.matching import SourceMatch
from idea.stagingfile import parse_staging, render_effects, render_staging, same_but_for_numbers

from tests.helpers import GRAMMAR, fixture


def g13_example() -> str:
    text = GRAMMAR.read_text(encoding="utf-8")
    section = text.split("### 13. Import staging files", 1)[1].split("\n## Choices made in this grammar", 1)[0]
    return re.findall(r"```text\n(---\n.*?)```", section, re.DOTALL)[0]


LAST = '{"R": 1, "A": 0, "Q": 0, "O": 0, "I": 2, "CN": 1, "RK": 0, "C": 2}'
NEW = f"""---
id: "IMPORT-001"
target: "new"
title: "Vendor rate limits"
created: "2026-12-15"
updated: "2026-12-15"
sources: ["Retry meeting"]
target_digest: ""
last_used: {LAST}
resolves_into: ["docs/adr/"]
budget_lines: 1000
---

# IMPORT-001 — New idea: Vendor rate limits

Nothing in this file is an idea yet. It becomes one when the person approves it.

## Problem

Batch jobs hit the vendor's rate limit.
\\## not a heading

## Requirements

**R-new1 — A run must finish within 30 minutes.**
`imported` · S-new1, 00:14:20 Priya · sha256:0123456789abcdef · 2026-12-15 · Priya states the window and why it is fixed.
*priority:* must · 2026-12-15 · Priya said it is a must

## Assumptions

*(none yet)*

## Open questions

*(none yet)*

## Options

*(none yet)*

## Insights

**I-new2 — The vendor sends Retry-After.**
`imported` · docs/meetings/retries.md, 00:20:05 Sam · 2026-12-15
Sam read it from the vendor's docs.
*supports:* CN-new1

## Conclusions

**CN-new1 — The job honours Retry-After.**
`imported` · docs/meetings/retries.md, 00:41:00 Priya · 2026-12-15
*rests on:* I-new2
*meets:* R-new1

## Risks

*(none yet)*

## Sources

**S-new1 — Retry meeting**
*address:* `docs/meetings/retries.md`
*type:* document · text/markdown
*read:* 2026-12-15 · text sha256:{"0123456789abcdef" * 4}

## Changes

- C-2 · **link I-new2** · narrows · R-new1

## Effects

- New entries: R-new1 → R-1, I-new2 → I-1, CN-new1 → CN-1
- Changes: none
- Reopens: none
- Re-adds: none
- Set aside: none
- Open conflicts added: none
- Blocked: none
- Size after merge: 61 of 1000 lines
"""

KNOWN = SourceMatch("S-new1", "S-2", True, "", "`docs/a.md`", ("not as on the remote branch",))
NEW_SOURCE = SourceMatch("S-new2", "S-3", False, "same file name as S-2", "https://example.org/a.md", ())

EFFECTS: dict[str, Any] = {
    "numbers": {"I-new1": "I-2"},
    "sources": [KNOWN, NEW_SOURCE],
    "changes": [
        {"entry": "CN-1", "how": "demoted to O-3", "item": "C-1"},
        {"entry": "R-1", "how": "also in", "item": "C-2"},
    ],
    "reopens": ["Q-1"],
    "readds": [{"id": "Q-4", "from": "Q-2"}],
    "set_aside": ["O-1"],
    "flaws": ["FL-2 (fix now D-1)", "FL-1 → FL-5 (re-added)"],
    "blocked": [{"item": "C-3", "message": "x"}],
    "warnings": ["Q-1 is resolved by O-3, which I-new1 contradicts"],
    "size": {"lines": 200, "limit": 1000},
}


class RoundTripTest(unittest.TestCase):
    def test_g13_example(self):
        text = g13_example()
        st = parse_staging(text)
        self.assertEqual(render_staging(st), text)
        self.assertEqual([e.id for e in st.entries()], ["Q-new1", "O-new1", "O-new2", "I-new1", "I-new2", "FL-new1"])
        self.assertEqual(st.changes[0][0], "C-1")
        self.assertRegex(st.changes[0][1], r"^\*\*cite R-1\*\* · S-new1, Constraints · sha256:[0-9a-f]{16} · The page ")
        self.assertEqual(st.effects["numbers"]["I-new1"], "I-2")
        self.assertEqual(st.effects["flaws"], [])
        self.assertNotIn("conflicts", st.effects)
        self.assertEqual(st.effects["size"], {"lines": 228, "limit": 1000})

    def test_staged_source(self):
        (source,) = parse_staging(g13_example()).sources
        self.assertEqual(
            (source.id, source.title, source.kind), ("S-new1", "Retry solutioning", "wiki_page · text/html")
        )
        assert source.reading is not None
        self.assertEqual((source.reading.date, source.reading.file, source.reading.given), ("2026-12-15", None, True))

    def test_what_a_staged_source_may_hold(self):
        example = g13_example()
        read = next(line for line in example.split("\n") if line.startswith("*read:*"))
        digits = "ab" * 32
        for new in (
            read.replace(" · given", ""),
            read.replace(" · given", f" · file sha256:{digits} · given"),
            read + " · default branch taken to be `main` · not as on the remote branch",
        ):
            text = example.replace(read, "*same as:* S-3\n" + new)
            st = parse_staging(text)
            self.assertEqual(st.sources[0].same_as, "S-3")
            self.assertEqual(render_staging(st), text)

    def test_no_sources_section_when_there_are_none(self):
        text = fixture("staging-release2.md")
        self.assertNotIn("## Sources", render_staging(parse_staging(text)))
        self.assertEqual(parse_staging(text).sources, [])

    def test_release_2_example_still_read(self):
        """The example as release 2 wrote it: a staged `contradicts` link and its Effects line."""
        text = fixture("staging-release2.md")
        st = parse_staging(text)
        self.assertEqual(render_staging(st), text)
        self.assertEqual(st.effects["conflicts"], ["I-new2 contradicts CN-1"])
        self.assertNotIn("flaws", st.effects)

    def test_later_placeholder_cited(self):
        st = parse_staging(g13_example())
        q = st.sections["Q"][0]
        self.assertEqual([str(r) for r in q.provenance.from_refs], ["I-new2", "CN-1"])

    def test_new(self):
        st = parse_staging(NEW)
        self.assertEqual(render_staging(st), NEW)
        self.assertEqual(st.problem, ["Batch jobs hit the vendor's rate limit.", "## not a heading"])
        self.assertEqual(st.header["budget_lines"], 1000)
        self.assertEqual(st.sections["CN"][0].tail[0].render(), "*rests on:* I-new2")

    def test_effects_lines_round_trip(self):
        value = copy.deepcopy(EFFECTS)
        text = g13_example()
        old = text.split("## Effects\n\n", 1)[1]
        st = parse_staging(text.replace(old, render_effects(value) + "\n"))
        value["blocked"] = [{"item": "C-3", "message": None}]
        self.assertEqual(st.effects, value)
        whole = dict(value, blocked=[{"item": None, "message": None}])
        self.assertIn("- Blocked: the whole file", render_effects(whole))


class Refusing(unittest.TestCase):
    def bad(self, old: str, new: str, text: str | None = None) -> str:
        text = text or g13_example()
        assert old in text, old
        with self.assertRaises(SchemaError) as cm:
            parse_staging(text.replace(old, new, 1))
        msg = str(cm.exception)
        self.assertRegex(msg, r"^line \d+: ")
        return msg


class RefusalTest(Refusing):
    def test_heading_with_real_number(self):
        self.assertIn("placeholder", self.bad("**I-new1 — The vendor", "**I-2 — The vendor"))

    def test_resolved_section(self):
        self.assertIn("'### Resolved'", self.bad("## Options\n", "### Resolved\n\n*(none yet)*\n\n## Options\n"))

    def test_missing_intro(self):
        self.assertIn(
            "intro line",
            self.bad("Nothing in this file is in IDEA-001 yet. It is merged when the person approves it.\n\n", ""),
        )

    def test_header_out_of_order(self):
        self.assertIn(
            "out of order",
            self.bad('created: "2026-12-15"\nupdated: "2026-12-15"', 'updated: "2026-12-15"\ncreated: "2026-12-15"'),
        )

    def test_budget_lines_on_target(self):
        self.assertIn("budget_lines", self.bad("last_used:", "budget_lines: 1000\nlast_used:"))

    def test_malformed_change_line(self):
        self.assertIn("change line", self.bad("- C-2 · **answer", "- C-2 **answer"))
        self.assertIn("not a report directive", self.bad("- C-2 · **answer Q-2 by I-new1**", "- C-2 · **ask Q-2**"))
        self.assertIn(
            "take-down",
            self.bad("- C-2 · **answer Q-2 by I-new1**", "- C-2 · **invalidate A-2 in IDEA-003 by I-1** · x"),
        )

    def test_malformed_effects_line(self):
        self.assertIn("Reopens", self.bad("- Reopens: none\n", ""))
        self.assertIn("is not", self.bad("- Reopens: none", "- Reopens: Q-1 and Q-2"))
        self.assertIn("Size after merge", self.bad("- Size after merge: 228 of 1000 lines", "- Size: 228"))

    def test_other_deviations(self):
        self.bad("# IMPORT-002 — Import into IDEA-001: Retry", "# IMPORT-002 — Import into IDEA-009: Retry")
        self.bad("## Changes to IDEA-001", "## Changes")
        self.bad("\n## Effects\n", "\n\n## Effects\n")
        self.bad("## Insights\n\n", "## Insights\n")


class SourceRefusalTest(Refusing):
    def test_no_reading(self):
        read = next(line for line in g13_example().split("\n") if line.startswith("*read:*"))
        self.assertIn("*read:*", self.bad(read + "\n", ""))
        self.assertIn("64 digits", self.bad(read, "*read:* 2026-12-15 · text sha256:ab"))

    def test_address_not_as_stored(self):
        address = "*address:* https://wiki.example.org/pages/4711"
        self.assertIn("an address must be", self.bad(address, "*address:* docs/a.md"))

    def test_source_of_an_idea(self):
        self.assertIn("S-newN", self.bad("**S-new1 — Retry solutioning**", "**S-1 — Retry solutioning**"))

    def test_section_in_its_place(self):
        section = g13_example().split("## Sources\n", 1)[1].split("## Changes", 1)[0]
        self.bad("## Sources\n" + section, "## Sources\n\n*(none yet)*\n\n")

    def test_effects_line(self):
        line = "- Source: S-new1 → S-1 (new) · https://wiki.example.org/pages/4711"
        self.assertIn("Source", self.bad(line, line.replace("(new)", "(found)")))


class SameButForNumbersTest(unittest.TestCase):
    def changed(self, **kw: Any) -> dict[str, Any]:
        b = copy.deepcopy(EFFECTS)
        for k, v in kw.items():
            b[k] = v
        return b

    def test_numbers_only(self):
        self.assertTrue(same_but_for_numbers(EFFECTS, self.changed(numbers={"I-new1": "I-3"})))
        self.assertTrue(same_but_for_numbers(EFFECTS, self.changed(size={"lines": 230, "limit": 1000})))
        moved = self.changed(
            changes=[
                {"entry": "CN-1", "how": "demoted to O-4", "item": "C-1"},
                {"entry": "R-1", "how": "also in", "item": "C-2"},
            ],
            warnings=["Q-1 is resolved by O-4, which I-new1 contradicts"],
        )
        self.assertTrue(same_but_for_numbers(EFFECTS, moved))
        self.assertTrue(same_but_for_numbers(EFFECTS, self.changed(readds=[{"id": "Q-5", "from": "Q-2"}])))
        self.assertTrue(same_but_for_numbers(EFFECTS, self.changed(blocked=[{"item": "C-3", "message": None}])))

    def test_more_than_numbers(self):
        self.assertFalse(same_but_for_numbers(EFFECTS, self.changed(changes=EFFECTS["changes"][:1])))
        self.assertFalse(same_but_for_numbers(EFFECTS, self.changed(flaws=[])))
        self.assertTrue(
            same_but_for_numbers(EFFECTS, self.changed(flaws=["FL-2 (fix now D-1)", "FL-1 → FL-6 (re-added)"]))
        )
        self.assertFalse(same_but_for_numbers(EFFECTS, self.changed(warnings=[])))
        self.assertFalse(same_but_for_numbers(EFFECTS, self.changed(blocked=[{"item": "C-2", "message": "x"}])))
        self.assertFalse(same_but_for_numbers(EFFECTS, self.changed(readds=[{"id": "Q-4", "from": "Q-3"}])))
        self.assertFalse(same_but_for_numbers(EFFECTS, self.changed(reopens=[])))

    def test_sources(self):
        """What the person saw of a source: its address, known or new, and which known one."""

        def same(*sources: SourceMatch) -> bool:
            return same_but_for_numbers(EFFECTS, self.changed(sources=list(sources)))

        self.assertTrue(same(KNOWN, NEW_SOURCE._replace(source="S-7")))
        self.assertTrue(same(KNOWN._replace(marks=()), NEW_SOURCE._replace(like="")))
        self.assertFalse(same(KNOWN._replace(source="S-1"), NEW_SOURCE))
        self.assertFalse(same(KNOWN, NEW_SOURCE._replace(known=True)))
        self.assertFalse(same(KNOWN, NEW_SOURCE._replace(address="https://example.org/b.md")))
        self.assertFalse(same(KNOWN))

    def test_release_2_effects_differ_from_release_3(self):
        """A release 2 file's Effects, read, differ from the same computed by release 3, even with
        no conflict: its merge is refused once, with `effects_changed` (G§13)."""
        old = {k: v for k, v in copy.deepcopy(EFFECTS).items() if k != "flaws"}
        old["conflicts"] = []
        self.assertFalse(same_but_for_numbers(old, self.changed(flaws=[])))


class WithdrawInStagingTest(unittest.TestCase):
    """Release 4: a `withdraw` change, its Effects `how`, and `fix now -` (G§13)."""

    def withdrawing(self) -> str:
        text = g13_example()
        text = text.replace(
            "- C-2 · **answer Q-2 by I-new1**\n",
            "- C-2 · **answer Q-2 by I-new1**\n- C-3 · **withdraw I-1** · Priya · taken back: wiki/Old\n",
            1,
        ).replace('"C": 2', '"C": 3')
        return text.replace("- Flaws reopened: none\n", "- Flaws reopened: FL-3 (fix now -)\n")

    def test_round_trip(self):
        text = self.withdrawing()
        st = parse_staging(text)
        self.assertEqual(render_staging(st), text)
        self.assertEqual(st.changes[-1], ("C-3", "**withdraw I-1** · Priya · taken back: wiki/Old"))
        self.assertEqual(st.effects["flaws"], ["FL-3 (fix now -)"])

    def test_effects_how_with_linkers(self):
        value = copy.deepcopy(EFFECTS)
        value["changes"] = [{"entry": "I-1", "how": "withdrawn, linked from O-5, Q-1 in IDEA-006", "item": "C-3"}]
        value["flaws"] = ["FL-3 (fix now -)"]
        rendered = render_effects(value)
        self.assertIn("- Changes: I-1: withdrawn, linked from O-5, Q-1 in IDEA-006 (C-3)\n", rendered)
        text = g13_example()
        st = parse_staging(text.replace(text.split("## Effects\n\n", 1)[1], rendered + "\n"))
        self.assertEqual(st.effects["changes"], value["changes"])
        self.assertEqual(st.effects["flaws"], ["FL-3 (fix now -)"])

    def test_refused_in_a_hostile_review(self):
        text = re.sub(r"^(last_used: .*)$", r'\1\nreview: "hostile"', self.withdrawing(), count=1, flags=re.MULTILINE)
        with self.assertRaises(SchemaError) as cm:
            parse_staging(text)
        self.assertRegex(str(cm.exception), r"^line \d+: a hostile review holds only Flaws; a withdraw is not staged")


if __name__ == "__main__":
    unittest.main()


class FlawsInStagingTest(unittest.TestCase):
    """Release 3: a staging file with a `## Flaws` section and release 3's Effects line."""

    def flawed(self) -> str:
        text = g13_example()
        gap = (
            "**FL-new2 — gap: No rollback is described**\n"
            "`reviewed` · hostile reviewer · 2026-12-16\n*targets:* O-new1\n\n"
        )
        text = text.replace("\n## Sources\n", f"\n{gap}## Sources\n", 1).replace('"FL": 1', '"FL": 2')
        return text.replace(
            "- Flaws reopened: none\n", "- Flaws reopened: FL-3 (fix now D-4), FL-2 → FL-9 (re-added)\n"
        )

    def test_round_trip(self):
        text = self.flawed()
        st = parse_staging(text)
        self.assertEqual(render_staging(st), text)
        self.assertEqual([e.id for e in st.entries()][-2:], ["FL-new1", "FL-new2"])
        self.assertEqual(st.sections["FL"][1].flaw_type, "gap")
        self.assertEqual(st.effects["flaws"], ["FL-3 (fix now D-4)", "FL-2 → FL-9 (re-added)"])

    def test_release_2_file_has_no_flaws_section(self):
        st = parse_staging(fixture("staging-release2.md"))
        self.assertFalse(st.has_flaws_section)
        self.assertNotIn("## Flaws", render_staging(st))
        self.assertNotIn("flaws", st.effects)
