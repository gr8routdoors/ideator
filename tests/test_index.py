from __future__ import annotations

import unittest

from idea import index

from tests.helpers import temp_repo


class IndexTest(unittest.TestCase):
    def test_rebuild_equals_stored(self):
        with temp_repo() as r:
            r.run("open", "--title", "One", "--problem", "p")
            r.run("open", "--title", "Two «unicode»", "--problem", "p", "--resolves-into", "docs/a.md")
            stored = (r.ideas / "index.yml").read_text(encoding="utf-8")
            self.assertEqual(stored, index.build(r.ideas))
            self.assertEqual(
                stored.splitlines()[2],
                'IDEA-002: {"title": "Two «unicode»", "status": "active", "opened": "2026-12-15", '
                '"resolves_into": ["docs/a.md"]}',
            )

    def test_conflict_markers_replaced_by_next_write(self):
        with temp_repo() as r:
            r.run("open", "--title", "One", "--problem", "p")
            (r.ideas / "index.yml").write_text("<<<<<<< HEAD\nIDEA-001: {}\n=======\n>>>>>>> other\n")
            _code, out, _ = r.run("check")
            self.assertIn("index", [p["code"] for p in out["problems"]])
            r.run("open", "--title", "Two", "--problem", "p")
            self.assertEqual((r.ideas / "index.yml").read_text(), index.build(r.ideas))
            self.assertEqual(r.run("check")[0], 0)

    def test_next_number_after_archived_idea(self):
        with temp_repo() as r:
            r.run("open", "--title", "One", "--problem", "p")
            r.run("open", "--title", "Two", "--problem", "p")
            r.run("archive", "IDEA-002", "--status", "abandoned", "--reason", "no")
            self.assertTrue((r.ideas / ".archive" / "IDEA-002.md").exists())
            _code, out, _ = r.run("open", "--title", "Three", "--problem", "p")
            self.assertEqual(out["id"], "IDEA-003")
            self.assertEqual(index.next_idea_number(r.ideas), 4)

    def test_reindex(self):
        with temp_repo() as r:
            r.run("open", "--title", "One", "--problem", "p")
            (r.ideas / "index.yml").write_text("junk\n")
            self.assertEqual(r.run("reindex")[0], 0)
            self.assertEqual((r.ideas / "index.yml").read_text(), index.build(r.ideas))


if __name__ == "__main__":
    unittest.main()
