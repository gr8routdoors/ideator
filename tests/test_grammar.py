from __future__ import annotations

import re
import unittest

from idea import grammar

from tests.helpers import GRAMMAR


def grammar_table(heading: str, *, header_in_heading: bool = False) -> list[list[str]]:
    """Rows of the first table after a line containing `heading` in idea-grammar.md."""
    text = GRAMMAR.read_text(encoding="utf-8")
    after = text.split(heading, 1)[1]
    rows: list[list[str]] = []
    started = False
    for line in after.split("\n"):
        if line.startswith("|"):
            started = True
            cells = [c.strip() for c in line.strip("|").split("|")]
            if not set(cells[0]) <= set("-"):
                rows.append(cells)
        elif started:
            break
    return rows if header_in_heading else rows[1:]


KIND_WORDS = {
    "requirements": "R",
    "requirement": "R",
    "assumptions": "A",
    "assumption": "A",
    "questions": "Q",
    "question": "Q",
    "options": "O",
    "option": "O",
    "insights": "I",
    "insight": "I",
    "conclusions": "CN",
    "conclusion": "CN",
    "risks": "RK",
    "risk": "RK",
    "flaws": "FL",
    "flaw": "FL",
}


class GrammarTablesTest(unittest.TestCase):
    def test_legal_moves_match_grammar(self):
        rows = grammar_table("**Legal moves.**")
        from_doc: dict[str, set[tuple[str, str]]] = {}
        for cell, pairs, _meaning in rows:
            op = cell.strip("`")
            found: set[tuple[str, str]] = set()
            for a, b in re.findall(r"`([A-Z]+)`→`([A-Z]+)`", pairs):
                found.add((a, b))
            m = re.match(r"^`R`, `A`, `I`, `CN` → `D`$", pairs)
            if m:
                found = {(k, "D") for k in ("R", "A", "I", "CN")}
            m = re.match(r"^`Q`, `O`, `I` → `D`$", pairs)
            if m:
                found = {(k, "D") for k in ("Q", "O", "I")}
            from_doc[op] = found
        self.assertEqual(from_doc, grammar.LEGAL_MOVES)

    def test_links_match_grammar(self):
        rows = grammar_table("| Link | Meaning | Allowed on | Points to |", header_in_heading=True)
        names: set[str] = set()
        for cell, _meaning, on, to in rows:
            name = cell.strip("`")
            names.add(name)
            if name == "forked from":
                continue
            rule = grammar.LINKS[name]
            if on == "any kind":
                self.assertIsNone(rule.on, name)
            else:
                kinds = {KIND_WORDS[w] for w in re.findall(r"[a-z]+", on) if w in KIND_WORDS}
                self.assertEqual(rule.on, kinds, name)
            self.assertEqual(rule.cross, "another" in to, name)
            if to.startswith(("entries", "standing entries of the same kind")):
                self.assertIsNone(rule.to, name)
            elif name == "forked to":
                pass
            else:
                kinds = {KIND_WORDS[w] for w in re.findall(r"[a-z]+", to) if w in KIND_WORDS}
                self.assertEqual(rule.to, kinds, name)
            self.assertEqual(rule.sets_aside, name in ("kills", "supersedes"), name)
            self.assertEqual(rule.same_kind, "same kind" in to, name)
            self.assertEqual(rule.idea_ok, "own ID" in to, name)
        self.assertEqual(names - {"forked from"}, set(grammar.LINKS))

    def test_notes_match_grammar(self):
        rows = grammar_table("| Note | On | Meaning |", header_in_heading=True)
        doc: dict[str, set[str] | None] = {}
        for name, on, _ in rows:
            kinds = {KIND_WORDS[w] for w in re.findall(r"[a-z]+", on.lower()) if w in KIND_WORDS}
            doc[name.strip("`")] = None if on == "any kind" else kinds
        self.assertEqual(doc, grammar.NOTES)

    def test_move_operations(self):
        self.assertEqual(grammar.MOVE_OPERATIONS, {"promoted", "demoted", "invalidated", "killed", "reframed"})

    def test_history_operations_match_grammar(self):
        """G§9's `operation` production names every History operation, `withdrawn` (release 4) too."""
        text = GRAMMAR.read_text(encoding="utf-8")
        production = text.split("operation      =", 1)[1].split(";", 1)[0]
        self.assertEqual(set(re.findall(r'"([a-z]+)"', production)), set(grammar.HISTORY_OPERATIONS))
        self.assertIn("withdrawn", grammar.HISTORY_OPERATIONS)
        self.assertNotIn("withdrawn", grammar.MOVE_OPERATIONS)

    def test_withdraw_directive(self):
        """G§10: `withdraw` is a directive of its own, reconciling, and staged only (release 4)."""
        text = GRAMMAR.read_text(encoding="utf-8")
        production = text.split("directive      =", 1)[1].split(";", 1)[0]
        self.assertIn("withdraw", re.findall(r"[a-z-]+", production))
        self.assertIn('withdraw       = "**withdraw " entry-id "** · " person " · " reason ;', text)
        self.assertIn("withdraw", grammar.RECONCILING["directives"])
        self.assertEqual(grammar.STAGED_ONLY_DIRECTIVES, {"withdraw"})


if __name__ == "__main__":
    unittest.main()
