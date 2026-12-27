"""The skill and the guide name commands of the writer as they are, and addresses that it takes."""

from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import re
import unittest
from collections.abc import Iterator
from importlib.machinery import SourceFileLoader
from pathlib import Path
from typing import Any

from idea import addresses

from tests.helpers import BIN, PLUGIN, ROOT, temp_repo

SKILL = PLUGIN / "skills" / "idea" / "SKILL.md"
STANDARDS = sorted((PLUGIN / "standards").glob("*.md"))
GUIDE = sorted((ROOT / "docs" / "guide").glob("*.md"))
GITHUB = "https://github.com/acme/platform"
BILLING = "git@git.corp.example:finance/billing.git · `docs/api.md` · branch `main`"
NAMED = re.compile(r"`idea (?!plugin )([a-z][a-z-]*)([^`]*)`")
OPTION = re.compile(r"(?<![\w-])--[a-z][a-z-]*")
QUOTED = re.compile(r'"[^"]*"')


def parser() -> argparse.ArgumentParser:
    """The writer's own command line."""
    loader = SourceFileLoader("idea_command", str(BIN))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    assert spec is not None
    module: Any = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module.build_parser()


def help_of(*command: str) -> str:
    shown = io.StringIO()
    with contextlib.redirect_stdout(shown), contextlib.suppress(SystemExit):
        parser().parse_args([*command, "--help"])
    return shown.getvalue()


def commands() -> dict[str, set[str]]:
    """Each command, and the options it takes, from what `--help` prints."""
    names = re.findall(r"^ {4}([a-z][a-z-]*) {2,}", help_of(), re.MULTILINE)
    return {name: set(OPTION.findall(help_of(name))) for name in names}


def named(path: Path) -> Iterator[tuple[int, str, set[str]]]:
    """Each command that a document names: its line, the command, and the options beside it. In a table
    of commands, the first cell can give more options outside the backticks of the command."""
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        row = line.startswith("| `idea ")
        found = NAMED.findall(line)
        for command, rest in found[:1] if row else found:
            beside = line.split(" | ")[0] if row else rest
            yield number, command, set(OPTION.findall(QUOTED.sub("", beside)))


class CommandsTest(unittest.TestCase):
    def test_every_command_and_option_exists(self) -> None:
        known = commands()
        for path in (SKILL, *STANDARDS, *GUIDE, ROOT / "README.md"):
            for number, command, options in named(path):
                with self.subTest(path=path.name, line=number, command=command):
                    self.assertIn(command, known)
                    self.assertLessEqual(options, known[command])

    def test_the_skill_names_every_command(self) -> None:
        """All but `hook`, which only the plugin's own hooks run."""
        skill = {command for _number, command, _options in named(SKILL)}
        self.assertEqual(set(commands()) - skill, {"hook"})


class AddressesTest(unittest.TestCase):
    """The addresses that the skill shows the agent."""

    def test_the_writer_takes_them(self) -> None:
        table = SKILL.read_text(encoding="utf-8").split("| The document | `*address:*` |")[1].split("\n\n")[0]
        rows = [line for line in table.splitlines() if line.startswith("    | ")]
        shown = {
            f"{GITHUB}/blob/release/2/docs/api.md · branch `release/2`": f"{GITHUB}/blob/release%2F2/docs/api.md",
            f"{GITHUB}/blob/main/docs/api.md · default branch `main`": f"{GITHUB}/blob/HEAD/docs/api.md",
            BILLING: "git+ssh://git@git.corp.example/finance/billing.git@main#docs/api.md",
            BILLING.replace("branch `main`", "default branch"): (
                "git+ssh://git@git.corp.example/finance/billing.git#docs/api.md"
            ),
            "https://wiki.example.com/x/Retry-solutioning": "https://wiki.example.com/x/Retry-solutioning",
            "none · pasted by Priya": "none · pasted by Priya",
        }
        self.assertIn(f"``{GITHUB}/blob/release/2/docs/api.md · branch `release/2` ``", rows[2])
        self.assertIn(f"`` {BILLING} ``", rows[2])
        self.assertIn("`none · pasted by Priya`", rows[4])
        with temp_repo() as r:
            for given, stored in shown.items():
                with self.subTest(given=given):
                    self.assertEqual(addresses.store(given, r.root).address, stored)


if __name__ == "__main__":
    unittest.main()
