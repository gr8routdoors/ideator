"""The release script (tools/release.py): the notes' header, what is pending, and publishing.

Git is real, in a scratch repository; GitHub is a stand-in that, like the real one, refuses to
create a tag that exists. `RepositoryNotes` holds this repository's own notes files to the header.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.helpers import ROOT
from tools import release
from tools.release import Notes, Release, ReleaseError

COMMIT = "a" * 40


def notes_text(status: str = "ready", commit: str = COMMIT, title: str = "idea 0.1.0", body: str = "# Notes\n") -> str:
    return f"<!-- release\nstatus: {status}\ncommit: {commit}\ntitle: {title}\n-->\n\n-----\n\n{body}"


class Header(unittest.TestCase):
    def refused(self, text: str, tag: str = "v0.1.0") -> str:
        with self.assertRaises(ReleaseError) as caught:
            release.parse_notes(tag, text)
        return str(caught.exception)

    def test_reads_the_header_and_the_notes_below_the_line(self):
        notes = release.parse_notes("v0.1.0", notes_text(title="idea 0.1.0: $(x) `y`", body="# A\n\n---\n\nB\n"))
        self.assertEqual(
            (notes.status, notes.commit, notes.title, notes.version),
            ("ready", COMMIT, "idea 0.1.0: $(x) `y`", "0.1.0"),
        )
        self.assertEqual(notes.body.strip(), "# A\n\n---\n\nB")

    def test_a_draft_may_leave_the_commit_out_but_a_ready_release_may_not(self):
        self.assertEqual(release.parse_notes("v0.1.0", notes_text("draft", commit="")).commit, "")
        self.assertIn("full 40-character commit ID", self.refused(notes_text("ready", commit="")))
        self.assertIn("full 40-character commit ID", self.refused(notes_text("ready", commit="trunk")))
        self.assertIn("full 40-character commit ID", self.refused(notes_text("draft", commit="a" * 7)))

    def test_refuses_what_it_cannot_read(self):
        self.assertIn("release header", self.refused("# Notes only\n"))
        self.assertIn("release header", self.refused("<!-- Release notes for v0.1.0 (DRAFT) -->\n\n---\n\n# N\n"))
        self.assertIn("status must be", self.refused(notes_text("Ready")))
        self.assertIn("title and notes", self.refused(notes_text(title="")))
        self.assertIn("title and notes", self.refused(notes_text(body=" \n")))
        self.assertIn("unknown or repeated field", self.refused(notes_text("draft\nstatus: ready")))
        self.assertIn("unknown or repeated field", self.refused(notes_text("draft\nstate: ready")))
        self.assertIn("named for its tag", self.refused(notes_text(), tag="v0.1"))
        self.assertIn("named for its tag", self.refused(notes_text(), tag="v0.1.0-rc1"))


class Links(unittest.TestCase):
    def test_relative_links_become_addresses_at_the_tag(self):
        body = (
            "[a](../guide/upgrading.md#from-03) [b](README.md) [`c`](../../README.md) "
            "[web](https://example.com/x) [here](#notes) [mail](mailto:a@example.com) `code (../x.md)`\n"
        )
        notes = release.parse_notes("v0.1.0", notes_text(body=body))
        self.assertEqual(
            release.linked_paths(notes), ["docs/guide/upgrading.md", "docs/releases/README.md", "README.md"]
        )
        base = "https://github.com/o/r/blob/v0.1.0"
        self.assertEqual(
            release.published_body(notes, "o/r"),
            f"[a]({base}/docs/guide/upgrading.md#from-03) [b]({base}/docs/releases/README.md) "
            f"[`c`]({base}/README.md) [web](https://example.com/x) [here](#notes) [mail](mailto:a@example.com) "
            "`code (../x.md)`\n",
        )


class FakeGitHub:
    """GitHub over the scratch repository's own tags, keeping what each release was created with."""

    repository = "o/r"

    def __init__(self, repo: Path) -> None:
        self.repo = repo
        self.created: list[Release] = []
        self.latest: str | None = None
        self.bodies: dict[str, str] = {}
        self.fail_release = False

    def releases(self) -> list[Release]:
        return list(self.created)

    def create_tag(self, tag: str, commit: str) -> None:
        done = subprocess.run(["git", "-C", str(self.repo), "tag", tag, commit], capture_output=True, check=False)
        if done.returncode != 0:
            raise ReleaseError(f"GitHub refused to create the tag {tag}")

    def tag_target(self, tag: str) -> str:
        return release.Git(self.repo).tag_commit(tag) or ""

    def create_release(self, tag: str, title: str, body: str, *, latest: bool) -> Release:
        if self.fail_release:
            raise ReleaseError("GitHub refused to publish")
        made = Release(tag, draft=False, url=f"https://github.com/o/r/releases/tag/{tag}")
        self.created.append(made)
        self.bodies[tag] = f"{title}|{body}"
        if latest:
            self.latest = tag
        return made


class Publishing(unittest.TestCase):
    """Releases 0.1.0 and 0.2.0 of a scratch plugin, on trunk."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="idea-release-test-")
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        self.folder = self.repo / release.NOTES_DIR
        self.run_git("init", "-q", "-b", "trunk")
        self.first = self.commit_version("0.1.0")
        self.second = self.commit_version("0.2.0")
        self.git = release.Git(self.repo)
        self.github = FakeGitHub(self.repo)

    def run_git(self, *args: str) -> str:
        identity = ["-c", "user.name=T", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
        command = ["git", "-C", str(self.repo), *identity, *args]
        return subprocess.run(command, capture_output=True, text=True, check=True).stdout.strip()

    def commit_version(self, version: str) -> str:
        manifest = self.repo / release.MANIFEST
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text(json.dumps({"version": version}), encoding="utf-8")
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", version)
        return self.run_git("rev-parse", "HEAD")

    def note(self, tag: str, commit: str, status: str = "ready", body: str = "# Notes\n") -> None:
        self.folder.mkdir(parents=True, exist_ok=True)  # git removes it with its last file
        text = notes_text(status, commit, f"idea {tag[1:]}", body)
        (self.folder / f"{tag}.md").write_text(text, encoding="utf-8")

    def pending(self) -> list[Notes]:
        return release.pending(release.read_all_notes(self.folder), self.git, self.github.releases())

    def publish(self) -> list[str]:
        checked = release.as_plan(self.pending(), self.git)
        return [made.tag for made in release.publish_checked(checked, self.folder, self.git, self.github)]

    def refused(self) -> str:
        with self.assertRaises(ReleaseError) as caught:
            self.publish()
        return str(caught.exception)

    def test_publishes_the_ready_releases_oldest_first_and_nothing_the_second_time(self):
        self.note("v0.2.0", self.second)
        self.note("v0.1.0", self.first)
        self.assertEqual(self.publish(), ["v0.1.0", "v0.2.0"])
        self.assertEqual(self.git.tag_commit("v0.1.0"), self.first)
        self.assertEqual(self.git.tag_commit("v0.2.0"), self.second)
        self.assertEqual(self.github.bodies["v0.1.0"], "idea 0.1.0|# Notes\n")
        self.assertEqual(self.github.latest, "v0.2.0")
        self.assertEqual(self.publish(), [])
        self.assertEqual(len(self.github.created), 2)

    def test_drafts_and_skipped_releases_are_never_pending(self):
        self.note("v0.1.0", self.first, "skipped")
        self.note("v0.2.0", self.second, "draft")
        self.assertEqual(self.pending(), [])

    def test_an_older_version_published_later_is_not_the_latest(self):
        self.note("v0.2.0", self.second)
        self.publish()
        self.note("v0.1.0", self.first)
        self.assertEqual(self.publish(), ["v0.1.0"])
        self.assertEqual(self.github.latest, "v0.2.0")

    def test_versions_are_compared_as_numbers(self):
        self.assertGreater(release.version_key("v0.10.0"), release.version_key("v0.9.9"))

    def test_a_tag_at_another_commit_is_refused_and_stays(self):
        self.run_git("tag", "v0.2.0", self.first)
        self.note("v0.2.0", self.second)
        self.assertIn("already tagged", self.refused())
        self.assertEqual(self.git.tag_commit("v0.2.0"), self.first)
        self.assertEqual(self.github.created, [])

    def test_a_run_cut_short_after_the_tag_is_finished_by_the_next(self):
        self.note("v0.2.0", self.second)
        self.github.fail_release = True
        self.assertIn("refused to publish", self.refused())
        self.github.fail_release = False
        self.assertEqual(self.publish(), ["v0.2.0"])

    def test_an_annotated_tag_counts_as_its_commit(self):
        self.run_git("tag", "-a", "-m", "release", "v0.2.0", self.second)
        self.note("v0.2.0", self.second)
        self.assertEqual(self.publish(), ["v0.2.0"])
        self.assertEqual(self.pending(), [])

    def test_a_draft_release_on_github_is_not_doubled(self):
        self.github.created.append(Release("v0.2.0", draft=True, url=""))
        self.note("v0.2.0", self.second)
        self.assertIn("unpublished draft", self.refused())
        self.assertIsNone(self.git.tag_commit("v0.2.0"))

    def test_only_what_was_checked_is_published(self):
        self.note("v0.1.0", self.first)
        checked = release.as_plan(self.pending(), self.git)
        self.note("v0.2.0", self.second)
        made = release.publish_checked(checked, self.folder, self.git, self.github)
        self.assertEqual([each.tag for each in made], ["v0.1.0"])
        moved = [{"tag": "v0.2.0", "commit": self.first}]
        self.assertEqual(release.publish_checked(moved, self.folder, self.git, self.github), [])

    def test_the_commit_must_be_on_trunk_and_be_that_version(self):
        self.note("v0.2.0", self.first)
        self.assertIn("the plugin's version", self.refused())
        self.note("v0.2.0", COMMIT)
        self.assertIn("not a commit on trunk", self.refused())
        self.run_git("checkout", "-q", "-b", "side", self.first)
        aside = self.commit_version("0.2.0")
        self.run_git("checkout", "-q", "trunk")
        self.note("v0.2.0", aside)
        self.assertIn("not a commit on trunk", self.refused())

    def test_a_link_to_a_file_the_commit_lacks_is_refused(self):
        self.note("v0.2.0", self.second, body="[m](../../plugins/idea/.claude-plugin/plugin.json) [g](../gone.md)\n")
        self.assertIn("'docs/gone.md'", self.refused())

    def test_the_plan_says_whether_the_commit_has_the_full_suite(self):
        (self.repo / "e2e").mkdir()
        (self.repo / release.SUITE).write_text("", encoding="utf-8")
        with_suite = self.commit_version("0.3.0")
        self.note("v0.1.0", self.first)
        self.note("v0.3.0", with_suite)
        self.assertEqual(
            release.as_plan(self.pending(), self.git),
            [
                {"tag": "v0.1.0", "commit": self.first, "has_e2e": False},
                {"tag": "v0.3.0", "commit": with_suite, "has_e2e": True},
            ],
        )


class RepositoryNotes(unittest.TestCase):
    def test_every_notes_file_here_has_a_header_the_release_workflow_can_read(self):
        found = release.read_all_notes(ROOT / release.NOTES_DIR)
        self.assertIn("v0.2.0", [notes.tag for notes in found])
        for notes in found:
            self.assertEqual(notes.title, f"idea {notes.version}")


if __name__ == "__main__":
    unittest.main()
