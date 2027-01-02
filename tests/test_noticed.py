"""Release 5, Phase 3 (idea-sources.md, "Has a source changed?"): what session start says of the sources
of the selected idea, once for each change."""

from __future__ import annotations

import json
import os
import subprocess
import unittest

from idea import noticed

from tests.helpers import make_idea
from tests.test_comparing import Looking, median_seconds
from tests.test_hooks import RUN, hook
from tests.test_importing import PAGE, cite, insight, source

LIMITS_CHANGED = "Sources of IDEA-001 changed: what I-2 rests on in S-1 (Limits)."


class Starting(Looking):
    """An idea that rests on a file, selected, and sessions that start."""

    def setUp(self) -> None:
        super().setUp()
        self.add_limits()
        self.assertEqual(self.r.run("select", "IDEA-001")[0], 0)

    def start(self) -> tuple[str, str]:
        """The message to the person, and the text for the agent."""
        env = {"CLAUDE_PLUGIN_DATA": str(self.r.state)}
        out = hook("session-start", {"cwd": str(self.r.root), "source": "startup"}, env)
        return out["systemMessage"], out["hookSpecificOutput"]["additionalContext"]

    def told(self) -> str:
        """The line on the sources, the same in both or in neither."""
        message, context = self.start()
        lines = [line for line in message.splitlines() if line.startswith("Sources of")]
        self.assertEqual([line for line in context.splitlines() if line.startswith("Sources of")], lines)
        return "\n".join(lines)


class SessionStartTest(Starting):
    def test_once_for_each_change(self) -> None:
        self.assertEqual(self.told(), "")
        self.edit("three", "five")
        self.assertEqual(self.told(), LIMITS_CHANGED)
        self.assertEqual(self.told(), "")
        self.edit("a second", "a minute")  # elsewhere in the file
        self.assertEqual(self.told(), "")
        self.edit("five", "six")
        self.assertEqual(self.told(), LIMITS_CHANGED)
        self.edit("six", "three")  # as it was read
        self.assertEqual(self.told(), "")
        self.edit("three", "six")
        self.assertEqual(self.told(), LIMITS_CHANGED)

    def test_gone_and_back(self) -> None:
        text = self.policy.read_text(encoding="utf-8")
        self.policy.unlink()
        self.assertEqual(self.told(), LIMITS_CHANGED)
        self.assertEqual(self.told(), "")
        self.policy.write_text("# Policy\n", encoding="utf-8")  # the section is gone as it was
        self.assertEqual(self.told(), "")
        self.policy.write_text(text, encoding="utf-8")
        self.assertEqual(self.told(), "")

    def test_a_later_entry_and_a_second_citation_of_it(self) -> None:
        self.add(source(1, "Policy", "`docs/policy.md`"), insight(1, "three too", "Limits"))
        self.edit("three", "five")
        self.assertEqual(self.told(), "Sources of IDEA-001 changed: what I-2 and I-3 rest on in S-1 (Limits).")
        self.add(source(1, "Policy", "`docs/policy.md`"), cite("I-2", passage="Limits", why="Five will do too."))
        self.assertEqual(self.told(), "")
        self.add(source(1, "Policy", "`docs/policy.md`"), insight(1, "wait", "Rules"))
        self.edit("a second", "a minute")
        self.assertEqual(self.told(), "Sources of IDEA-001 changed: what I-4 rests on in S-1 (Rules).")

    def test_nothing_for_a_page_or_another_idea(self) -> None:
        page = self.scratch("page.md", "Text.\n")
        self.add(source(1, "Page", PAGE), insight(1, "text", "whole document"), given=["--source", "S-new1", page])
        self.r.write_raw("IDEA-002", make_idea("IDEA-002"))
        self.r.adopt_all()
        self.assertEqual(self.r.run("select", "IDEA-002")[0], 0)
        self.edit("three", "five")
        self.assertEqual(self.told(), "")
        self.assertEqual(self.r.run("select", "IDEA-001")[0], 0)
        self.assertEqual(self.told(), LIMITS_CHANGED)

    def test_five_are_named_and_the_rest_counted(self) -> None:
        self.write("docs/parts.md", "".join(f"## Part {n}\n\nText {n}.\n\n" for n in range(8)))
        self.add(source(1, "Parts", "`docs/parts.md`"), *(insight(n + 1, f"part {n}", f"Part {n}") for n in range(8)))
        self.write("docs/parts.md", "".join(f"## Part {n}\n\nOther {n}.\n\n" for n in range(8)))
        line = self.told()
        self.assertIn("what I-7 rests on in S-2 (Part 4); and 3 more: `idea sources IDEA-001` lists them", line)
        self.assertEqual(self.told(), "")

    def test_a_name_that_hides_something(self) -> None:
        self.write("docs/odd.md", f"## Odd \u202e\x1b[31m{'x' * 100}\n\nOne.\n")
        self.add(source(1, "Odd", "`docs/odd.md`"), insight(1, "odd", "lines 1–3"))
        text = self.r.read("IDEA-001").replace("S-2, lines 1–3", f"S-2, Odd \u202e\x1b[31m{'x' * 100}")
        self.r.write_raw("IDEA-001", text)
        self.write("docs/odd.md", "Two.\n")
        line = self.told()
        self.assertIn("S-2 (Odd \\u202e\\u001b[31mxxx", line)
        self.assertIn("x…)", line)
        self.assertLess(len(line), 160)

    def test_at_the_limit_only_the_person_is_told(self) -> None:
        for n in range(2, 12):
            title = f"{n} " + "a rather long title " * 6
            count = 3 if n > 7 else 0
            text = make_idea(f"IDEA-{n:03d}", title=title.strip(), update_count=4, reports_since_progress=count)
            self.r.write_raw(f"IDEA-{n:03d}", text)
        self.r.adopt_all()
        without = self.start()[1]
        self.edit("three", "five")
        message, context = self.start()
        self.assertIn(LIMITS_CHANGED, message)
        self.assertLessEqual(len(context), 2000)
        self.assertEqual(context, without)
        shown = [line for line in context.splitlines() if line.startswith("- IDEA")]
        self.assertEqual(len(shown), len([line for line in without.splitlines() if line.startswith("- IDEA")]))

    def test_a_damaged_note_of_what_was_told(self) -> None:
        self.edit("three", "five")
        state = self.r.state / "told-sources.json"
        ideas = json.dumps(str(self.r.ideas.resolve()))
        for broken in ("not json", "[]", '{"x": 1}', f"{{{ideas}: 1}}", f'{{{ideas}: {{"IDEA-001": []}}}}'):
            state.write_text(broken, encoding="utf-8")
            with self.subTest(broken):
                self.assertEqual(self.told(), LIMITS_CHANGED)
                self.assertEqual(self.told(), "")

    def test_what_nobody_was_shown_is_not_noted(self) -> None:
        self.edit("three", "five")
        env = {**os.environ, "CLAUDE_PLUGIN_DATA": str(self.r.state), "PYTHONUNBUFFERED": ""}
        payload = json.dumps({"cwd": str(self.r.root), "source": "startup"})
        read_end, write_end = os.pipe()
        os.close(read_end)
        try:
            command = ["/bin/sh", str(RUN), "session-start"]
            subprocess.run(command, input=payload, text=True, stdout=write_end, env=env, check=False)
        finally:
            os.close(write_end)
        self.assertEqual(self.told(), LIMITS_CHANGED)

    def test_a_change_undone_leaves_nothing_noted(self) -> None:
        self.edit("three", "five")
        self.told()
        self.edit("five", "three")
        self.told()
        self.assertEqual(json.loads((self.r.state / "told-sources.json").read_text(encoding="utf-8")), {})

    def test_a_large_file_is_left_to_the_commands(self) -> None:
        self.edit("three", "five")
        text = self.policy.read_text(encoding="utf-8")
        self.policy.write_text(text + "x" * noticed.MAX_BYTES, encoding="utf-8")
        self.assertEqual((self.told(), self.states()), ("", ["changed"]))
        self.policy.write_text(text, encoding="utf-8")
        self.assertEqual(self.told(), LIMITS_CHANGED)

    def test_every_place_of_the_name_counts(self) -> None:
        self.edit("three", "five")
        self.policy.write_text(self.policy.read_text(encoding="utf-8") + "\n## Limits\n\nTwo.\n", encoding="utf-8")
        self.assertEqual(self.told(), LIMITS_CHANGED)
        self.edit("Two.", "Four.")
        self.assertEqual(self.told(), LIMITS_CHANGED)

    def test_an_idea_from_before_release_5(self) -> None:
        old = "I-1 — three\n`imported` · docs/policy.md, Limits · 2026-11-01"
        self.r.write_raw("IDEA-001", make_idea(release=4, I=[old]))
        self.edit("three", "five")
        self.assertEqual(self.told(), "")


@unittest.skipUnless(os.environ.get("IDEA_PERF"), "set IDEA_PERF=1 to run timing tests")
class PerfTest(Looking):
    def test_the_line(self) -> None:
        self.many_files()
        from idea.store import Store

        store = Store(self.r.ideas, self.r.state)
        idea = store.reader().load("IDEA-001")
        assert idea is not None
        self.assertLess(median_seconds(lambda: noticed.news(store, idea)), 0.2)
        self.change_many_files()
        self.assertLess(median_seconds(lambda: noticed.news(store, idea)), 1)


if __name__ == "__main__":
    unittest.main()
