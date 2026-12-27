"""CUJs 24 to 26 and 28 to 30 of idea-sources.md, at the writer level. Each test plays the agent's part:
fixed reports, the person's choices as `replace` and `merge` calls, and edits of the documents."""

from __future__ import annotations

import os
import shutil
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from tests.helpers import make_idea
from tests.test_addresses import IDENTITY
from tests.test_addresses import git as run_git
from tests.test_importing import cite, insight, source
from tests.test_noticed import Starting
from tests.test_passages import Showing

MEETING = """# Retry design review

00:03:10 Lena: How long is the queue kept?

00:14:20 Priya: The vendor starts throttling us after that, so we never
retry more than three times. If it still fails the job goes to the queue.

00:16:05 Sam: It would be good if it survived a restart.
"""
RETRIES = "docs/meetings/2026-12-10-retries.md"
WHY_THREE = "Priya sets the cap at three, and gives the vendor's throttling as the cause."
LIMIT_PAGE = "https://wiki.example.org/pages/77"


class Journey(Showing):
    def outcome(self, *args: object, stdin: str = "") -> Any:
        """What a command that succeeds gives."""
        code, out, err = self.r.run(*(str(a) for a in args), stdin=stdin)
        self.assertEqual(code, 0, (out, err))
        return out


class Cuj24CheckingAgainstTheSource(Journey):
    def test_each_item_beside_its_passage(self) -> None:
        self.write(RETRIES, MEETING)
        self.add_limits()  # I-2, and S-1
        self.r.commit()
        done = self.staged(
            source(1, "Retry design review, 10 Dec", f"`{RETRIES}`", "meeting_transcript · text/markdown"),
            insight(1, "Retries are capped at three attempts", "00:14:20 Priya", why=WHY_THREE),
            "**Q-new1 — How long is the queue kept?**\n"
            "`imported` · S-new1, 00:03:10 Lena · 2026-12-15 · Lena asks it, and nobody answers.\n",
            "**R-new1 — The queue survives a restart.**\n"
            "`imported` · S-new1, 00:16:05 Sam · 2026-12-15 · Sam asks for it.\n"
            '*priority:* must · 2026-12-15 · 00:16:05 Sam: "it would be good"\n',
            cite("I-2", passage="00:14:20 Priya", why="Priya gives the same cap."),
        )
        shown = self.show_item("I-new1")
        passage = (
            "  why: Priya sets the cap at three, and gives the vendor's throttling as the cause.\n\n"
            "  │ 00:14:20 Priya: The vendor starts throttling us after that, so we never\n"
            "  │ retry more than three times. If it still fails the job goes to the queue.\n"
        )
        self.assertIn(f"I-new1 → {done.out['numbers']['I-new1']} · Retries are capped at three attempts\n", shown)
        self.assertIn(passage, shown)
        whole = self.show_import()
        for item in ("Q-new1 →", "R-new1 →", "C-1 ·"):
            self.assertIn(f"\n{item}", whole)

        # "I-new1 should say what happens after the third." The passage and the reason stay as they are.
        better = "Retries are capped at three attempts, and a job that still fails goes to the queue"
        self.replaced("I-new1", insight(1, better, "00:14:20 Priya", why=WHY_THREE))
        shown = self.show_item("I-new1")
        self.assertIn(better, shown)
        self.assertIn(passage, shown)
        last = self.replaced(
            "R-new1",
            "**R-new1 — The queue survives a restart.**\n"
            "`imported` · S-new1, 00:16:05 Sam · 2026-12-15 · Sam asks for it.\n"
            "*priority:* should · 2026-12-15 · Priya made it a should\n",
        )

        receipt = self.outcome("merge", "IMPORT-002", "--approved-by", "Priya", "--expect", last.out["digest"])
        made = receipt["created"]
        self.assertEqual(sorted(made), ["I-new1", "Q-new1", "R-new1"])
        self.assertEqual(
            receipt["sources"], [{"staged": "S-new1", "source": "S-2", "how": "new", "address": f"`{RETRIES}`"}]
        )
        self.assertIn(better, self.entry(made["I-new1"]))
        self.assertIn("*priority:* should", self.entry(made["R-new1"]))
        self.assertIn("Priya gives the same cap.", self.entry("I-2"))
        self.assertIn("It sets the number.", self.entry("I-2"))  # its first citation stands


class Cuj25ThePageChanged(Journey, Starting):
    def setUp(self) -> None:
        super().setUp()
        self.r.commit()

    def test_a_changed_limit_is_imported_again(self) -> None:
        self.edit("three", "five")
        self.r.commit()
        said = "Sources of IDEA-001 changed: what I-2 rests on in S-1 (Limits)."
        self.assertEqual([self.told(), self.told()], [said, ""])
        shown = self.show("IDEA-001", "I-2")
        for part in ("why: It sets the number.", "at most three attempts", "at most five attempts"):
            self.assertIn(part, shown)

        done = self.staged(
            source(1, "Policy", "`docs/policy.md`"),
            insight(1, "five", "Limits", why="It gives the new number.", tail="*supersedes:* I-2\n"),
        )
        self.assertEqual([(s["source"], s["how"]) for s in done.out["sources"]], [("S-1", "known")])
        new = self.merged()["created"]["I-new1"]
        self.assertIn(f"*set aside:* 2026-12-15 · superseded by {new}", self.entry("I-2"))
        self.assertEqual([(row["entry"], row["state"]) for row in self.cited()], [(new, "as read")])
        self.assertEqual(self.told(), "")

    def test_an_entry_that_still_holds(self) -> None:
        self.edit("## Rules", "## The rules")  # another section
        self.assertEqual(self.told(), "")
        self.edit("three", "3")  # the same number
        self.assertIn("what I-2 rests on in S-1 (Limits)", self.told())
        old = self.entry("I-2").splitlines()[1].split(" · ")
        pinned = " · ".join(old[1:3])  # the citation, with its hash
        self.staged(
            source(1, "Policy", "`docs/policy.md`"),
            cite("I-2", passage="Limits", why="It sets the number.", in_place_of=pinned),
        )
        self.merged()
        self.assertEqual(self.states(), ["as read"])
        self.assertEqual(self.told(), "")


class Cuj26APageThatIsNotHere(Journey):
    PAGE = "# Limits\n\nThe client allows 5 calls.\n"

    def test_read_again_before_a_confirmation(self) -> None:
        first = self.scratch("first.md", self.PAGE)
        self.add(
            source(1, "Limits", LIMIT_PAGE),
            insight(1, "five calls", "line 3", why="It gives the number."),
            given=["--source", "S-new1", first],
        )
        row = self.look()[0]
        self.assertEqual((row["state"], row["citations"][0]["read_on"]), ("not read here", "2026-12-15"))

        again = self.scratch("limits-page.md", self.PAGE + "\n# Contacts\n\nAsk Kim.\n")
        self.assertEqual(self.states("--source", "S-1", again), ["as read"])
        self.assertFalse(again.exists())

        changed = self.scratch("limits-page.md", self.PAGE.replace("5", "50"))
        self.assertEqual(self.states("--source", "S-1", changed), ["changed"])
        self.assertTrue(changed.exists())  # there to stage
        done = self.staged(
            source(1, "Limits", LIMIT_PAGE),
            insight(1, "fifty calls", "line 3", tail="*supersedes:* I-2\n"),
            given=["--source", "S-new1", changed],
        )
        self.assertEqual(done.out["sources"][0]["source"], "S-1")
        self.assertFalse(changed.exists())


class Cuj28PastedText(Journey):
    def test_the_text_is_forgotten_and_the_reasons_stay(self) -> None:
        chat = "Kim: we drop anything older than a day.\n"
        self.add(
            source(1, "Chat with Kim", "none · pasted by Sam", "pasted_text"),
            insight(1, "old jobs are dropped", "line 1", why="Kim gives the age."),
            given=["--source", "S-new1", self.scratch("chat.txt", chat)],
        )
        copies = self.r.ideas / ".sources"
        self.assertEqual([p.read_text(encoding="utf-8") for p in self.texts(copies)], [chat])
        before = self.r.read("IDEA-001")
        self.outcome("sources", "IDEA-001", "--forget", "S-1")
        self.assertEqual(self.r.read("IDEA-001"), before)
        self.assertIn("*address:* none · pasted by Sam", before)
        self.assertIn("Kim gives the age.", before)
        left = [p for p in self.r.ideas.rglob("*") if p.is_file() and chat.strip() in p.read_text("utf-8", "replace")]
        self.assertEqual(left, [])

    @staticmethod
    def texts(folder: Path) -> list[Path]:
        return [p for p in folder.rglob("*") if p.is_file() and p.name != "seen.json"]


class Cuj29Upgrading(Journey):
    BATCHING = "docs/meetings/2026-11-03-batching.md"

    def test_a_name_becomes_a_source_and_is_imported_again_later(self) -> None:
        self.write(self.BATCHING, "# Batching\n\nA batch holds 50 items.\n\nThe job runs at two.\n")
        old = [
            f"I-1 — A batch holds 50 items.\n`imported` · {self.BATCHING}, line 3 · 2026-11-04",
            f"I-2 — The job runs at two.\n`imported` · {self.BATCHING}, line 5 · 2026-11-04",
        ]
        self.r.write_raw("IDEA-006", make_idea("IDEA-006", release=4, I=old))
        self.r.commit()
        migrated = self.outcome("migrate")["migrated"]
        self.assertEqual([(row["id"], row["sources"]) for row in migrated], [("IDEA-006", 1)])
        text = self.r.read("IDEA-006")
        self.assertIn(f"**S-1 — {self.BATCHING}**\n*address:* `{self.BATCHING}`\n", text)
        self.assertIn("`imported` · S-1, line 3 · 2026-11-04\n", text)
        self.assertEqual(self.states_of_six(), {"I-1": ["not pinned"], "I-2": ["not pinned"]})

        done = self.staged(
            source(1, "Batching", f"`{self.BATCHING}`"),
            cite("I-1", passage="line 3", why="It gives the size.", in_place_of="S-1, line 3"),
            target="IDEA-006",
        )
        self.assertEqual([(s["source"], s["how"]) for s in done.out["sources"]], [("S-1", "known")])
        self.assertIn("I-2", self.file().partition("## Effects")[2])
        self.merged()
        self.assertEqual(self.states_of_six(), {"I-1": ["as read"], "I-2": ["not pinned"]})

    def states_of_six(self) -> dict[str, list[str]]:
        found: dict[str, list[str]] = {}
        for row in self.outcome("sources", "IDEA-006")["sources"][0]["citations"]:
            found.setdefault(row["entry"], []).append(row["state"])
        return found


class Cuj30AnotherRepository(Journey):
    STORED = "https://github.com/acme/platform/blob/release%2F2/docs/limits.md"
    TEXT = "# Limits\n\nThe client allows 5 calls.\n\n# Contacts\n\nAsk Kim.\n"

    def setUp(self) -> None:
        super().setUp()
        settings = {"GIT_CONFIG_GLOBAL": str(self.beside / "gitconfig"), "GIT_CONFIG_NOSYSTEM": "1", **IDENTITY}
        changed = mock.patch.dict(os.environ, settings)
        changed.start()
        self.addCleanup(changed.stop)
        self.platform = self.beside / "home" / "devon" / "work" / "platform"
        upstream = self.beside / "upstream"
        upstream.mkdir()
        run_git(upstream, "init", "-q", "-b", "main")
        self.write("docs/limits.md", self.TEXT, upstream)
        run_git(upstream, "add", "-A")
        run_git(upstream, "commit", "-q", "-m", "first")
        run_git(upstream, "branch", "release/2")
        run_git(self.beside, "clone", "-q", "-b", "release/2", str(upstream), str(self.platform))
        run_git(self.platform, "remote", "set-url", "origin", "git@github.com:acme/platform.git")

    def test_from_a_clone_to_a_teammate_without_one(self) -> None:
        file = self.platform / "docs" / "limits.md"
        done = self.staged(
            source(1, "Limits", file.as_uri()), insight(1, "five calls", "line 3", why="It gives the number.")
        )
        self.assertEqual(done.out["sources"][0]["address"], self.STORED)
        self.assertIn(self.STORED, self.file().partition("## Effects")[2])
        self.assertNotIn("devon", self.file())
        self.merged()
        self.assertNotIn(str(self.beside), self.r.read("IDEA-001"))

        shutil.rmtree(self.platform)  # a teammate's machine
        self.assertEqual(self.look()[0]["state"], "not read here")
        now = self.scratch("limits.md", self.TEXT.replace("Kim", "Lena"))
        self.assertEqual(self.states("--file", "S-1", now), ["as read"])

        # The branch is deleted: the file on the default branch, as the same source.
        now = self.scratch("limits.md", self.TEXT)
        self.staged(
            source(
                1,
                "Limits",
                "https://github.com/acme/platform/blob/main/docs/limits.md · default branch `main`",
                same_as="S-1",
            ),
            cite("A-1", passage="line 3", why="It gives the number that the client knows."),
            given=["--file", "S-new1", now],
        )
        self.merged()
        self.assertIn("*address:* https://github.com/acme/platform/blob/HEAD/docs/limits.md", self.sources())
        self.assertNotIn("S-2", self.sources())


if __name__ == "__main__":
    unittest.main()
