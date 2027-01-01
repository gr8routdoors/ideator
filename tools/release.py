"""Publish the releases whose notes are marked ready (.github/workflows/release.yml runs this).

Each file in docs/releases/, `vX.Y.Z.md`, opens with a header that says whether the release may be
published, and from which commit. docs/releases/README.md describes it. This script

*   plans: lists the ready releases that GitHub does not have yet, and checks what each one names;
*   publishes: creates the tag at the named commit, then the GitHub release with the file's title
    and notes, and reads both back.

It never moves a tag or edits a release: a tag at another commit is an error, and a release that
exists is left alone, so running it again changes nothing. What the files say is data: it reaches
git and GitHub as arguments and JSON, never through a shell.

Usage: python3 tools/release.py plan
       python3 tools/release.py publish --checked JSON
`plan` prints the pending releases as JSON, and adds them to $GITHUB_OUTPUT as `releases`. `publish`
takes that JSON, and publishes only the releases in it.
Environment: GITHUB_REPOSITORY (owner/name), and GH_TOKEN for `gh`.
Exit codes: 0 done, or nothing to do; 1 something is wrong, and it says what.
"""

from __future__ import annotations

import argparse
import json
import os
import posixpath
import re
import subprocess
import sys
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

ROOT = Path(__file__).resolve().parent.parent
NOTES_DIR = "docs/releases"
MANIFEST = "plugins/idea/.claude-plugin/plugin.json"
SUITE = "e2e/phase5.py"  # a commit from before the end-to-end checks existed has none to run

DRAFT, READY, SKIPPED = STATUSES = ("draft", "ready", "skipped")
TAG = re.compile(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
COMMIT = re.compile(r"[0-9a-f]{40}")
HEADER = re.compile(r"\A<!-- release\n(?P<fields>(?:[a-z]+:[^\n]*\n)+)-->\n\s*\n-{3,}\n(?P<body>.*)\Z", re.DOTALL)
# Plain links only, [text](path) or [text](path#anchor), which is how this repository writes them.
RELATIVE_LINK = re.compile(r"(?<=\]\()(?![a-z][a-z0-9+.-]*:|[#/])(?P<path>[^)\s#]+)(?P<anchor>#[^)\s]*)?(?=\))")


class ReleaseError(Exception):
    """A release cannot be planned or published; the message says which, and why."""


# ------------------------------------------------------------------ the notes


@dataclass(frozen=True)
class Notes:
    """One notes file: its header, and the text to publish."""

    tag: str
    status: str
    commit: str
    title: str
    body: str

    @property
    def version(self) -> str:
        return self.tag[1:]


def version_key(tag: str) -> tuple[int, ...]:
    """Orders tags by version: v0.10.0 comes after v0.9.0."""
    return tuple(int(part) for part in tag[1:].split("."))


def parse_notes(tag: str, text: str) -> Notes:
    """The notes file of `tag`. Every file is held to this, so a mistake shows before the release."""
    if not TAG.fullmatch(tag):
        raise ReleaseError(f"{tag}.md: a notes file is named for its tag, vX.Y.Z.md")
    match = HEADER.match(text)
    if not match:
        raise ReleaseError(f"{tag}.md: it must open with the release header, then a line of dashes (see README.md)")
    fields: dict[str, str] = {}
    for line in match["fields"].rstrip("\n").split("\n"):
        name, _, value = line.partition(":")
        if name in fields or name not in ("status", "commit", "title"):
            raise ReleaseError(f"{tag}.md: its header has an unknown or repeated field, {name!r}")
        fields[name] = value.strip()
    notes = Notes(tag, fields.get("status", ""), fields.get("commit", ""), fields.get("title", ""), match["body"])
    if notes.status not in STATUSES:
        raise ReleaseError(f"{tag}.md: its status must be one of {', '.join(STATUSES)}, not {notes.status!r}")
    if not notes.title or not notes.body.strip():
        raise ReleaseError(f"{tag}.md: it needs a title and notes")
    if not COMMIT.fullmatch(notes.commit) and (notes.commit or notes.status == READY):
        raise ReleaseError(f"{tag}.md: its commit must be a full 40-character commit ID, not {notes.commit!r}")
    return notes


def read_all_notes(folder: Path) -> list[Notes]:
    """Every release's notes, oldest version first."""
    notes = [parse_notes(path.stem, path.read_text(encoding="utf-8")) for path in folder.glob("v*.md")]
    return sorted(notes, key=lambda each: version_key(each.tag))


def linked_paths(notes: Notes) -> list[str]:
    """The repository paths the notes link to."""
    return [_repository_path(match["path"]) for match in RELATIVE_LINK.finditer(notes.body)]


def published_body(notes: Notes, repository: str) -> str:
    """The notes as GitHub shows them: on a release page a relative link leads nowhere, so each one
    becomes the address of that file at the tag."""

    def absolute(match: re.Match[str]) -> str:
        path = _repository_path(match["path"])
        return f"https://github.com/{repository}/blob/{notes.tag}/{path}{match['anchor'] or ''}"

    return RELATIVE_LINK.sub(absolute, notes.body).strip() + "\n"


def _repository_path(link: str) -> str:
    return posixpath.normpath(posixpath.join(NOTES_DIR, link))


# ------------------------------------------------------------------ git and GitHub


class Git:
    """Reads the checkout, which has the whole history and every tag."""

    def __init__(self, root: Path) -> None:
        self.root = root

    def _run(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(["git", "-C", str(self.root), *args], capture_output=True, text=True, check=False)

    def tag_commit(self, tag: str) -> str | None:
        done = self._run("rev-parse", "--verify", "--quiet", f"refs/tags/{tag}^{{commit}}")
        return done.stdout.strip() if done.returncode == 0 else None

    def is_on_trunk(self, commit: str) -> bool:
        """Whether the commit is part of the checked-out history, which is trunk's."""
        return self._run("merge-base", "--is-ancestor", commit, "HEAD").returncode == 0

    def has_path(self, commit: str, path: str) -> bool:
        return self._run("cat-file", "-e", f"{commit}:{path}").returncode == 0

    def plugin_version(self, commit: str) -> str | None:
        done = self._run("show", f"{commit}:{MANIFEST}")
        return json.loads(done.stdout).get("version") if done.returncode == 0 else None


@dataclass(frozen=True)
class Release:
    """A release GitHub has. Drafts show only to a token that can write."""

    tag: str
    draft: bool
    url: str


class GitHub(Protocol):
    """What publishing needs of GitHub."""

    repository: str

    def releases(self) -> list[Release]: ...

    def create_tag(self, tag: str, commit: str) -> None:
        """Create the tag; GitHub refuses when it exists, so this can never move one."""
        ...

    def tag_target(self, tag: str) -> str:
        """The object the tag points to on GitHub now."""
        ...

    def create_release(self, tag: str, title: str, body: str, *, latest: bool) -> Release: ...


class GhCli:
    """GitHub through `gh api`."""

    def __init__(self, repository: str) -> None:
        self.repository = repository

    def _api(self, step: str, path: str, *options: str, payload: dict[str, Any] | None = None) -> str:
        command = ["gh", "api", f"repos/{self.repository}/{path}", *options]
        if payload is not None:
            command += ["--method", "POST", "--input", "-"]
        data = None if payload is None else json.dumps(payload)
        done = subprocess.run(command, input=data, capture_output=True, text=True, check=False)
        if done.returncode != 0:
            raise ReleaseError(f"GitHub refused to {step}: {done.stderr.strip()}")
        return done.stdout

    def releases(self) -> list[Release]:
        fields = ".[] | {tag_name, draft, html_url} | tojson"
        rows = self._api("list the releases", "releases?per_page=100", "--paginate", "--jq", fields)
        return [_release(json.loads(row)) for row in rows.split("\n") if row]

    def create_tag(self, tag: str, commit: str) -> None:
        self._api(f"create the tag {tag}", "git/refs", payload={"ref": f"refs/tags/{tag}", "sha": commit})

    def tag_target(self, tag: str) -> str:
        return json.loads(self._api(f"read the tag {tag} back", f"git/ref/tags/{tag}"))["object"]["sha"]

    def create_release(self, tag: str, title: str, body: str, *, latest: bool) -> Release:
        payload = {
            "tag_name": tag,
            "name": title,
            "body": body,
            "draft": False,
            "prerelease": False,
            "make_latest": "true" if latest else "false",
        }
        return _release(json.loads(self._api(f"publish the release {tag}", "releases", payload=payload)))


def _release(raw: dict[str, Any]) -> Release:
    return Release(raw["tag_name"], raw["draft"], raw["html_url"])


# ------------------------------------------------------------------ planning and publishing


def pending(all_notes: Iterable[Notes], git: Git, releases: Iterable[Release]) -> list[Notes]:
    """The ready releases that are not published yet. Raises when a ready release is wrong."""
    published = {release.tag for release in releases if not release.draft}
    found: list[Notes] = []
    for notes in all_notes:
        if notes.status != READY:
            continue
        tagged = git.tag_commit(notes.tag)
        if tagged not in (None, notes.commit):
            raise ReleaseError(
                f"{notes.tag} is already tagged at {tagged}, not at {notes.commit}; a tag is never moved"
            )
        if tagged and notes.tag in published:
            continue
        check_commit(notes, git)
        found.append(notes)
    return found


def check_commit(notes: Notes, git: Git) -> None:
    """The commit a ready release names is on trunk, and is that release."""
    if not git.is_on_trunk(notes.commit):
        raise ReleaseError(f"{notes.tag}: {notes.commit} is not a commit on trunk")
    version = git.plugin_version(notes.commit)
    if version != notes.version:
        raise ReleaseError(f"{notes.tag}: the plugin's version at {notes.commit} is {version}")
    for path in linked_paths(notes):
        if not git.has_path(notes.commit, path):
            raise ReleaseError(f"{notes.tag}: its notes link to {path!r}, which {notes.commit} does not have")


def as_plan(found: Iterable[Notes], git: Git) -> list[dict[str, Any]]:
    """What the workflow's jobs need to know of each pending release."""
    return [{"tag": notes.tag, "commit": notes.commit, "has_e2e": git.has_path(notes.commit, SUITE)} for notes in found]


def publish(notes: Notes, git: Git, github: GitHub) -> Release:
    """Tag the commit and publish the release. A run cut short between the two is finished by the next."""
    existing = github.releases()
    if any(release.tag == notes.tag for release in existing):
        raise ReleaseError(f"{notes.tag}: GitHub has an unpublished draft of this release; publish or delete it first")
    if git.tag_commit(notes.tag) is None:
        github.create_tag(notes.tag, notes.commit)
        target = github.tag_target(notes.tag)
        if target != notes.commit:
            raise ReleaseError(f"{notes.tag}: GitHub has the tag at {target}, not at {notes.commit}")
    versions = [version_key(release.tag) for release in existing if not release.draft and TAG.fullmatch(release.tag)]
    latest = all(version_key(notes.tag) > version for version in versions)
    return github.create_release(notes.tag, notes.title, published_body(notes, github.repository), latest=latest)


def publish_checked(checked: Iterable[dict[str, Any]], folder: Path, git: Git, github: GitHub) -> list[Release]:
    """Publish the pending releases that were checked at the commit they name, oldest first."""
    passed = {(each["tag"], each["commit"]) for each in checked}
    due = [n for n in pending(read_all_notes(folder), git, github.releases()) if (n.tag, n.commit) in passed]
    return [publish(notes, git, github) for notes in due]


def main(argv: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description="Publish the releases whose notes are marked ready.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("plan", help="list the ready releases that are not published yet")
    publishing = commands.add_parser("publish", help="tag and publish them")
    publishing.add_argument("--checked", required=True, type=json.loads, help="the plan whose checks passed, as JSON")
    args = parser.parse_args(argv)
    folder, git, github = ROOT / NOTES_DIR, Git(ROOT), GhCli(os.environ["GITHUB_REPOSITORY"])
    try:
        if args.command == "plan":
            plan = json.dumps(as_plan(pending(read_all_notes(folder), git, github.releases()), git))
            print(f"Ready and not published yet: {plan}")
            if output := os.environ.get("GITHUB_OUTPUT"):
                with Path(output).open("a", encoding="utf-8") as file:
                    file.write(f"releases={plan}\n")
        else:
            for release in publish_checked(args.checked, folder, git, github):
                print(f"Published {release.tag}: {release.url}")
    except ReleaseError as error:
        print(f"release: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
