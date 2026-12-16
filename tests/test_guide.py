"""Checks that keep the user guide (docs/guide/) and the project README true.

The guide explains and links rather than copying the specs. What it does show is
checked here: its links and anchors, the example idea, the settings table, and
the messages quoted in Troubleshooting.
"""

import json
import re
import unittest

from tests.helpers import PLUGIN, ROOT

from idea.check import check_idea
from idea.document import parse, render
from idea.report import parse_report

GUIDE = ROOT / "docs" / "guide"
PAGES = [ROOT / "README.md"] + sorted(GUIDE.glob("*.md"))

LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
FENCE = re.compile(r"^```.*?^```", re.M | re.S)


def strip_code(text):
    """The text without fenced blocks or inline code, where links are not links."""
    text = FENCE.sub("", text)
    return re.sub(r"`[^`\n]*`", "", text)


def slug(heading):
    """GitHub's anchor for a heading."""
    s = heading.strip().lower()
    s = re.sub(r"[^\w\- ]", "", s)
    return s.replace(" ", "-")


def anchors(path):
    text = FENCE.sub("", path.read_text(encoding="utf-8"))
    found = set()
    for line in text.splitlines():
        m = re.match(r"#{1,6}\s+(.*)", line)
        if m:
            found.add(slug(m.group(1)))
    return found


def blocks(text, lang):
    return re.findall(r"^```" + lang + r"\n(.*?)^```", text, re.M | re.S)


class Links(unittest.TestCase):
    def test_every_relative_link_and_anchor_resolves(self):
        bad = []
        for page in PAGES:
            for target in LINK.findall(strip_code(page.read_text(encoding="utf-8"))):
                if re.match(r"[a-z]+:", target):
                    continue
                path, _, anchor = target.partition("#")
                dest = (page.parent / path).resolve() if path else page
                if not dest.exists():
                    bad.append(f"{page.relative_to(ROOT)}: {target} (no such file)")
                elif anchor and dest.suffix == ".md" and anchor not in anchors(dest):
                    bad.append(f"{page.relative_to(ROOT)}: {target} (no such heading)")
        self.assertEqual(bad, [])


class ExampleIdea(unittest.TestCase):
    """The example in "What's in an idea" was made by the writer; it must stay valid."""

    def setUp(self):
        md = blocks((GUIDE / "ideas.md").read_text(encoding="utf-8"), "markdown")
        self.idea = next(b for b in md if b.startswith("---\n"))
        self.report = next(b for b in md if b.startswith("**move"))

    def test_the_idea_is_a_valid_file(self):
        idea = parse(self.idea)
        self.assertEqual(render(idea), self.idea)
        failures = [p for p in check_idea(idea, {}.get) if p.severity == "failure"]
        self.assertEqual(failures, [])

    def test_the_report_parses(self):
        parse_report(self.report, known=frozenset())


class Settings(unittest.TestCase):
    def test_the_settings_table_matches_the_manifest(self):
        manifest = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        expected = {k: str(v.get("default")).lower() for k, v in manifest["userConfig"].items()}
        text = (GUIDE / "reference.md").read_text(encoding="utf-8")
        section = text.split("## Settings", 1)[1].split("\n## ", 1)[0]
        rows = re.findall(r"^\| `(\w+)` \| `([^`]*)` \|", section, re.M)
        self.assertEqual({k: v.lower() for k, v in rows}, expected)


class Troubleshooting(unittest.TestCase):
    """Each quoted message, split at the parts that vary, is still in the code."""

    def test_quoted_messages_exist_in_the_code(self):
        sources = "\n".join(
            p.read_text(encoding="utf-8")
            for p in list((PLUGIN / "lib" / "idea").glob("*.py"))
            + [PLUGIN / "hooks" / "run.sh", PLUGIN / "skills" / "idea" / "SKILL.md"]
        )
        # Join string literals split over lines ("…; "\n    "the …") as Python does.
        sources = re.sub(r'"\s*\n\s*f?"', "", sources)
        text = (GUIDE / "troubleshooting.md").read_text(encoding="utf-8")
        missing = []
        for quoted in re.findall(r"^\*\*`([^`]+)`", text, re.M) + re.findall(r", or `([^`]+)`", text):
            for chunk in re.split(r"…|\b(?:IDEA|IMPORT|[A-Z]{1,2})-\d+\b|\d+", quoted):
                chunk = chunk.strip(" :;,.()")
                if len(chunk) >= 12 and chunk not in sources:
                    missing.append(chunk)
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()
