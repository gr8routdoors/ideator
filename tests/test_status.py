from __future__ import annotations

import json
import unittest
from typing import Any

from idea.sources import digest

from tests.helpers import WIKI, Repo, make_idea, set_now, temp_repo
from tests.test_staging import CUJ7, ST, merge, setup, stage


def stalled(r: Repo) -> tuple[dict[str, Any], Any]:
    code, out, _ = r.run("status")
    assert code == 0, out
    return {s["id"]: s["signals"] for s in out["stalled"]}, out


class StatusTest(unittest.TestCase):
    def test_new_idea_trips_nothing(self):
        with temp_repo() as r:
            r.run("open", "--title", "T", "--problem", "P")
            self.assertEqual(stalled(r)[0], {})

    def test_never_recorded(self):
        with temp_repo() as r:
            r.write_raw(
                "IDEA-001",
                make_idea(update_count=0, opened="2026-12-14", updated="2026-12-14", last_progress="2026-12-14"),
            )
            r.write_raw(
                "IDEA-002",
                make_idea(
                    id="IDEA-002", update_count=0, opened="2026-12-15", updated="2026-12-15", last_progress="2026-12-15"
                ),
            )
            r.adopt_all()
            self.assertEqual(stalled(r)[0], {"IDEA-001": ["never recorded"]})

    def test_questions_frozen(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", make_idea(update_count=2, reports_since_progress=2))
            r.adopt_all()
            self.assertEqual(stalled(r)[0], {})
            r.run("record", "IDEA-001", stdin="**I-new1 — i**\n`assumed` · - · 2026-12-15")
            self.assertEqual(stalled(r)[0], {"IDEA-001": ["nothing landed", "questions frozen"]})

    def test_nothing_landed(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", make_idea(update_count=3))
            r.write_raw("IDEA-002", make_idea(id="IDEA-002", update_count=3))
            r.write_raw("IDEA-003", make_idea(id="IDEA-003", update_count=3, resolves_into=["docs/retry.md"]))
            r.write_raw("IDEA-004", make_idea(id="IDEA-004", update_count=3, resolves_into=["SPEC-014"]))
            r.write_raw("IDEA-005", make_idea(id="IDEA-005", update_count=2))
            (r.root / "notes.md").write_text("See IDEA-002 for why.\n")
            (r.root / "docs").mkdir()
            (r.root / "docs" / "retry.md").write_text("design\n")
            r.adopt_all()
            r.commit()
            self.assertEqual(stalled(r)[0], {"IDEA-001": ["nothing landed"], "IDEA-004": ["nothing landed"]})

    def test_ranking_age_and_closed(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", make_idea(update_count=5, reports_since_progress=3, opened="2020-01-01"))
            r.write_raw("IDEA-002", make_idea(id="IDEA-002", update_count=3, reports_since_progress=9))
            r.write_raw(
                "IDEA-003", make_idea(id="IDEA-003", update_count=3, reports_since_progress=1, opened="2001-01-01")
            )
            r.write_raw(
                "IDEA-004",
                make_idea(
                    id="IDEA-004",
                    status="resolved",
                    update_count=0,
                    opened="2020-01-01",
                    resolution=["2026-12-14 · resolved · done"],
                ),
            )
            r.adopt_all()
            sig, out = stalled(r)
            self.assertEqual([s["id"] for s in out["stalled"]], ["IDEA-002", "IDEA-001", "IDEA-003"])
            self.assertNotIn("IDEA-004", sig)
            self.assertEqual([i["id"] for i in out["ideas"]], ["IDEA-001", "IDEA-002", "IDEA-003"])

    def test_counts_and_outside(self):
        with temp_repo() as r:
            r.write_raw(
                "IDEA-001",
                make_idea(
                    Q=["Q-1 — a?", "Q-2 — b?\n*set aside:* 2026-12-13 · killed by I-1"],
                    I=["I-1 — i\n*kills:* Q-2"],
                    RK=[
                        "RK-1 — r\n*threatens:* I-1",
                        "RK-2 — s\n*threatens:* I-1\n*state:* mitigated · 2026-12-13 · x",
                    ],
                    history=[("A-1", "I-1", "promoted", "x"), ("I-9", "A-2", "demoted", "y")],
                    A=["A-2 — a"],
                ),
            )
            r.adopt_all()
            _code, out, _ = r.run("status")
            i = out["ideas"][0]
            self.assertEqual(
                (i["open_questions"], i["open_risks"], i["movements"], i["path"]), (1, 1, 2, ".ideas/IDEA-001.md")
            )
            r.write_raw("IDEA-001", r.read("IDEA-001").replace("a?", "edited?"))
            self.assertEqual(r.run("status")[1]["outside"], ["IDEA-001"])


class CheckFieldsTest(unittest.TestCase):
    def test_status_fields(self):
        with temp_repo() as r:
            r.write_raw(
                "IDEA-001",
                make_idea(
                    release=2,
                    Q=["Q-1 — q?"],
                    CN=["CN-1 — c"],
                    I=["I-1 — The vendor client retries.\n*contradicts:* CN-1"],
                ),
            )
            r.adopt_all()
            set_now("2026-12-15T10:00:00Z")
            r.run(
                "record",
                "IDEA-001",
                stdin="**O-new1 — o**\n`stated` · Devon · 2026-12-15\n*addresses:* Q-1",
                session="S1",
            )
            idea = r.run("status")[1]["ideas"][0]
            self.assertEqual(
                (idea["open_findings"], idea["open_flaws"], idea["uncovered"], idea["check"]),
                (0, 1, True, {"check": 1, "started": "2026-12-15T10:00:00Z", "session": "S1"}),
            )
            # The write migrated the file: the legacy conflict is FL-1 now.
            self.assertEqual((idea["flaws"], idea["migrated"]), ([{"id": "FL-1", "type": "contradiction"}], True))
            r.run("findings", "IDEA-001", "--record", "1", stdin="O-1 | x | y", session="S1")
            idea = r.run("status")[1]["ideas"][0]
            self.assertEqual(
                (idea["open_findings"], idea["open_flaws"], idea["uncovered"], idea["check"]), (1, 1, False, None)
            )

    def test_no_persona_missing(self):
        """Release 4: status shows no "persona missing", for an idea with a check record or without."""
        with temp_repo() as r:
            r.run("open", "--title", "T", "--problem", "P")
            r.run("open", "--title", "U", "--problem", "P")
            r.run("record", "IDEA-001", stdin="**I-new1 — i**\n`stated` · Devon · 2026-12-15", session="S1")
            ideas = r.run("status")[1]["ideas"]
            self.assertEqual(len(ideas), 2)
            for idea in ideas:
                self.assertNotIn("persona_missing", idea)


class StagingStatusTest(unittest.TestCase):
    def test_status_imports(self):
        with temp_repo() as r:
            setup(r)
            stage(r, "IDEA-001", CUJ7)
            out = r.run("status")[1]
            self.assertEqual(
                out["imports"],
                [
                    {
                        "id": "IMPORT-001",
                        "target": "IDEA-001",
                        "items": 7,
                        "flaws": 1,
                        "hostile": False,
                        "for_review": False,
                        "before_pinning": None,
                        "blocked": [],
                    }
                ],
            )

    def test_status_undo(self):
        """Release 4: `undo` names, per idea, the merge that can be quickly undone, until the
        next write to the idea."""
        with temp_repo() as r:
            setup(r)
            self.assertEqual(r.run("status")[1]["undo"], [])
            stage(r, "IDEA-001", CUJ7)
            set_now("2026-12-15T09:30:00Z")
            code, rc, _ = merge(r)
            set_now(None)
            self.assertEqual(code, 0, rc)
            self.assertEqual(
                r.run("status")[1]["undo"],
                [
                    {
                        "id": "IDEA-001",
                        "import": "IMPORT-001",
                        "merged": "2026-12-15T09:30:00Z",
                        "sources": [{"source": "S-1", "title": WIKI.title, "text": digest(WIKI.text)}],
                    }
                ],
            )
            r.run("record", "IDEA-001", stdin=f"**I-new1 — later**\n{ST}")
            self.assertEqual(r.run("status")[1]["undo"], [])

    def test_status_undo_ends_with_the_migration(self):
        """A merge that release 4 made: any command that could undo it migrates the idea first."""
        with temp_repo() as r:
            r.write_raw("IDEA-001", make_idea(release=4))
            r.commit()
            now = digest(r.read("IDEA-001"))
            record = {"import": "IMPORT-001", "target": "IDEA-001", "new": False, "merged": "2026-12-15T09:30:00Z"}
            folder = r.ideas / ".imports" / "merged" / "IMPORT-001"
            (folder / "undo").mkdir(parents=True)
            (folder / "record.json").write_text(json.dumps({**record, "sources": [], "after_sha256": now}))
            out = r.run("status")[1]
            self.assertEqual((out["unmigrated"]["ideas"], out["undo"]), (["IDEA-001"], []))


if __name__ == "__main__":
    unittest.main()
