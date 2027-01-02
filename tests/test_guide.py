"""Checks that keep the user guide (docs/guide/) and the project README true.

The guide explains and links rather than copying the specs. What it does show
exactly is checked here, one class per kind of fact; each class says what it
checks. Anything else the guide states is kept true by the review steps in
docs/releases/README.md, "Keeping the user guide current".
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from idea import grammar, sources
from idea.check import check_idea
from idea.document import Idea, parse, render
from idea.report import parse_report

from tests.helpers import PLUGIN, ROOT

GUIDE = ROOT / "docs" / "guide"
PAGES = [ROOT / "README.md", *sorted(GUIDE.glob("*.md"))]

LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
FENCE = re.compile(r"^```.*?^```", re.MULTILINE | re.DOTALL)


def strip_code(text: str) -> str:
    """The text without fenced blocks or inline code, where links are not links."""
    text = FENCE.sub("", text)
    return re.sub(r"`[^`\n]*`", "", text)


def slug(heading: str) -> str:
    """GitHub's anchor for a heading."""
    s = heading.strip().lower()
    s = re.sub(r"[^\w\- ]", "", s)
    return s.replace(" ", "-")


def anchors(path: Path) -> set[str]:
    text = FENCE.sub("", path.read_text(encoding="utf-8"))
    found: set[str] = set()
    for line in text.splitlines():
        m = re.match(r"#{1,6}\s+(.*)", line)
        if m:
            found.add(slug(m.group(1)))
    return found


def blocks(text: str, lang: str) -> list[str]:
    return re.findall(r"^```" + lang + r"\n(.*?)^```", text, re.MULTILINE | re.DOTALL)


class Links(unittest.TestCase):
    """Every relative link and anchor in the README and the guide resolves."""

    def test_every_relative_link_and_anchor_resolves(self):
        bad: list[str] = []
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
    """The example idea in "What's in an idea" is a valid idea file that renders
    byte for byte, `idea check` gives it the information item the page describes,
    and each report shown parses."""

    def setUp(self):
        md = blocks((GUIDE / "ideas.md").read_text(encoding="utf-8"), "markdown")
        self.idea = next(b for b in md if b.startswith("---\n"))
        self.reports = [b for b in md if b.startswith("**")]

    def test_the_idea_is_a_valid_file(self):
        idea = parse(self.idea)
        self.assertEqual(render(idea), self.idea)
        no_ideas: dict[str, Idea] = {}
        problems = check_idea(idea, no_ideas.get)
        self.assertEqual([p for p in problems if p.severity == "failure"], [])
        # The page says `idea check` points out that RK-1 threatens only a dropped option.
        self.assertIn(("info", "risk-targets-gone"), {(p.severity, p.code) for p in problems})

    def test_the_reports_parse(self):
        self.assertEqual(len(self.reports), 2)
        for report in self.reports:
            parse_report(report, known=frozenset())


class Vocabulary(unittest.TestCase):
    """The kinds, priorities, risk states, provenances, links, moves and statuses
    named in "What's in an idea" are the grammar's."""

    def setUp(self):
        self.text = FENCE.sub("", (GUIDE / "ideas.md").read_text(encoding="utf-8"))

    def section(self, heading: str) -> str:
        return self.text.split(f"## {heading}\n", 1)[1].split("\n## ", 1)[0]

    def test_kinds(self):
        rows = re.findall(r"^\| `(\w+)` \| (\w+) \|", self.section("Entries"), re.MULTILINE)
        self.assertEqual([p for p, _ in rows], grammar.PREFIXES)

    def test_priorities_and_risk_states(self):
        entries = self.section("Entries")
        for word in grammar.PRIORITIES + grammar.RISK_STATES:
            self.assertIn(f"`{word}`", entries)

    def test_provenance(self):
        rows = re.findall(r"^\| `(\w+)` \|", self.section("Where each entry came from"), re.MULTILINE)
        source = (PLUGIN / "lib" / "idea" / "document.py").read_text(encoding="utf-8")
        m = re.search(r"\^`\(([a-z|]+)\)`", source)
        assert m is not None
        kinds = m.group(1).split("|")
        self.assertEqual(sorted(rows), sorted(kinds))

    def test_links(self):
        named = set(re.findall(r"`([a-z ]+)`", self.section("Links and notes").split("**Notes**")[0]))
        named -= {"set aside"}  # the note the two setting-aside links write
        self.assertTrue(named <= set(grammar.LINKS), named - set(grammar.LINKS))
        guide = "\n".join(p.read_text(encoding="utf-8") for p in PAGES)
        missing = [link for link in grammar.LINKS if f"`{link}`" not in guide]
        self.assertEqual(missing, [])

    def test_statuses(self):
        named = set(re.findall(r"\*\*([a-z]+):?\*\*", self.section("Statuses")))
        source = (PLUGIN / "lib" / "idea" / "frontmatter.py").read_text(encoding="utf-8")
        m = re.search(r'"status", lambda v: v in \(([^)]*)\)', source)
        assert m is not None
        statuses = m.group(1)
        self.assertEqual(named, set(re.findall(r'"(\w+)"', statuses)))

    def test_moves(self):
        moves = re.findall(r"^\*   \*\*(\w+)\*\*,", self.section("How an idea changes"), re.MULTILINE)
        self.assertEqual(sorted(moves), sorted(grammar.MOVE_OPERATIONS))


class Install(unittest.TestCase):
    """The install commands in the README and in Getting started are the same."""

    def test_readme_and_getting_started_install_alike(self):
        def commands(path: Path) -> list[str]:
            block = blocks(path.read_text(encoding="utf-8"), "bash")[0]
            return [line.split("#")[0].strip() for line in block.splitlines() if line.strip()]

        self.assertEqual(commands(ROOT / "README.md"), commands(GUIDE / "getting-started.md"))


class Settings(unittest.TestCase):
    """Reference's settings table has the manifest's keys, defaults, options and minimum."""

    def test_the_settings_table_matches_the_manifest(self):
        manifest = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        expected = {k: str(v.get("default")).lower() for k, v in manifest["userConfig"].items()}
        text = (GUIDE / "reference.md").read_text(encoding="utf-8")
        section = text.split("## Settings", 1)[1].split("\n## ", 1)[0]
        rows = re.findall(r"^\| `(\w+)` \| `([^`]*)` \| ([^|]*) \|", section, re.MULTILINE)
        self.assertEqual({k: v.lower() for k, v, _ in rows}, expected)
        for key, _, values in rows:
            spec = manifest["userConfig"][key]
            for option in spec.get("options", []):
                self.assertIn(f"`{option}`", values, key)
            if "min" in spec:
                self.assertIn(f"{spec['min']} or more", values, key)


class Reference(unittest.TestCase):
    """Reference's command table names real writer commands, and its Committed
    column agrees with what the writer puts in the ideas folder's .gitignore."""

    def setUp(self):
        self.text = (GUIDE / "reference.md").read_text(encoding="utf-8")

    def section(self, heading: str) -> str:
        return self.text.split(f"## {heading}\n", 1)[1].split("\n## ", 1)[0]

    def test_commands_exist(self):
        cli = (PLUGIN / "bin" / "idea").read_text(encoding="utf-8")
        commands = set(re.findall(r'add_parser\("([a-z-]+)"', cli))
        named = re.findall(r"^\| `([a-z-]+)", self.section("Running the writer yourself"), re.MULTILINE)
        self.assertGreater(len(named), 3)
        self.assertTrue(set(named) <= commands, set(named) - commands)

    def test_committed_column_matches_the_gitignore(self):
        lib = "\n".join(p.read_text(encoding="utf-8") for p in (PLUGIN / "lib" / "idea").glob("*.py"))
        lib = lib.replace('f"{FOLDER}/"', f'"{sources.FOLDER}/"')
        ignored = set(re.findall(r'ensure_ignored\([^,]+, "([^"]+)"\)', lib))
        ignored |= set(re.findall(r'gi\.write_text\("([^"\\]+)\\n"', lib))
        self.assertIn(".lock", ignored)
        rows = re.findall(r"^\| `([^`]+)` \| .* \| (yes|no) \|$", self.section("Files and folders"), re.MULTILINE)
        self.assertTrue(rows)
        for path, committed in rows:
            # .scratch/ ignores itself with a .gitignore of its own.
            hidden = path in ignored or path == ".scratch/"
            self.assertEqual(committed == "no", hidden, path)


class Version(unittest.TestCase):
    """The guide names the manifest's version as the current release."""

    def test_the_guide_names_the_manifest_version(self):
        manifest = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        text = (GUIDE / "README.md").read_text(encoding="utf-8")
        self.assertIn(f"the current release, v{manifest['version']},", text)


class Troubleshooting(unittest.TestCase):
    """Each quoted message, split at the parts that vary, is still in the code."""

    def test_quoted_messages_exist_in_the_code(self):
        code = "\n".join(
            p.read_text(encoding="utf-8")
            for p in [
                *list((PLUGIN / "lib" / "idea").glob("*.py")),
                PLUGIN / "hooks" / "run.sh",
                PLUGIN / "skills" / "idea" / "SKILL.md",
            ]
        )
        # Join string literals split over lines ("…; "\n    "the …") as Python does.
        code = re.sub(r'"\s*\n\s*f?"', "", code)
        text = (GUIDE / "troubleshooting.md").read_text(encoding="utf-8")
        missing: list[str] = []
        headings = re.findall(r"^### (.*)", text, re.MULTILINE)
        messages = [q for h in headings for q in re.findall(r"`([^`]+)`", h) if h.startswith("`")]
        self.assertGreater(len(messages), 15)
        # The example notices in Getting started, too. The code builds the summary
        # line from short parts and plurals, so only its longer parts are checked.
        for block in blocks((GUIDE / "getting-started.md").read_text(encoding="utf-8"), "text"):
            messages += [part for part in block.split(",") if len(part.strip()) >= 20]
        for quoted in messages:
            for piece in re.split(r"…|\b(?:IDEA|IMPORT|[A-Z]{1,2})-\d+\b|\d+|\n|—.*", quoted):
                chunk = piece.strip(" :;,.()")
                if len(chunk) >= 12 and chunk not in code:
                    missing.append(chunk)
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()
