"""Release 5, Phase 1 (idea-sources.md, "Addresses"): what a report gives, made into the one stored
form; the stored form, read back; which addresses are the same; and the address of a file in a
clone, asked of real git, with no network."""

from __future__ import annotations

import contextlib
import os
import random
import re
import subprocess
import tempfile
import unittest
from collections.abc import Generator
from pathlib import Path
from unittest import mock

from idea import addresses, gitutil
from idea.addresses import BadAddress, RepoFile, Stored

GITHUB = "https://github.com/acme/platform"
SERVER = "ssh://git@git.corp.example:7999/finance/billing.git"
NOWHERE = Path("/nowhere")


def stored(given: str) -> str:
    """The stored form of an address that needs nothing from this machine."""
    return addresses.store(given, NOWHERE).address


class Refusals(unittest.TestCase):
    def refused(self, given: str, why: str, root: Path = NOWHERE) -> str:
        with self.assertRaises(BadAddress) as caught:
            addresses.store(given, root)
        self.assertIn(why, str(caught.exception))
        return str(caught.exception)


class GivenTest(Refusals):
    """Both tables of "A file in another repository", and what is refused."""

    def test_a_link_and_its_branch(self) -> None:
        link = f"{GITHUB}/blob/feature/limits/docs/x.md"
        self.assertEqual(stored(f"{link} · branch `feature/limits`"), f"{GITHUB}/blob/feature%2Flimits/docs/x.md")
        self.assertEqual(stored(f"{GITHUB}/blob/main/a.md · default branch `main`"), f"{GITHUB}/blob/HEAD/a.md")
        self.refused(link, "say it after the link")
        self.refused(f"{link} · branch `main`", "does not have the branch `main`")
        self.refused(f"{link} · branch `feat`", "does not have the branch `feat`")
        self.refused(f"{link} · default branch", "say the default branch's name too")
        self.refused(f"{link} · branch `refs/heads/feature/limits`", "without the refs/heads/")

    def test_a_link_that_tells_its_branch(self) -> None:
        for link in (f"{GITHUB}/blob/HEAD/a.md", f"{GITHUB}/blob/release%2F2/a.md"):
            self.assertEqual(stored(link), link)
        self.assertEqual(
            stored(f"{GITHUB}/blob/release%2f2/a.md · branch `release/2`"), f"{GITHUB}/blob/release%2F2/a.md"
        )
        self.assertEqual(stored(f"{GITHUB}/blob/HEAD/a.md · default branch `main`"), f"{GITHUB}/blob/HEAD/a.md")
        self.refused(f"{GITHUB}/blob/HEAD/a.md · branch `main`", "does not have the branch")
        self.refused(f"{GITHUB}/blob/release%2F2/a.md · branch `release`", "does not have the branch")

    def test_the_links_of_each_host(self) -> None:
        said = " · branch `release/2`"
        for given, address in (
            (f"{GITHUB}/raw/release/2/a.md", f"{GITHUB}/blob/release%2F2/a.md"),
            (
                "https://raw.githubusercontent.com/acme/platform/refs/heads/release/2/a.md",
                f"{GITHUB}/blob/release%2F2/a.md",
            ),
            ("https://raw.githubusercontent.com/acme/platform/release/2/a.md", f"{GITHUB}/blob/release%2F2/a.md"),
            (
                "https://gitlab.com/acme/tools/app/-/raw/release/2/a.md?ref_type=heads",
                "https://gitlab.com/acme/tools/app/-/blob/release%2F2/a.md",
            ),
            (
                "https://git.corp.example:8443/acme/app/-/blob/release/2/a.md",
                "https://git.corp.example:8443/acme/app/-/blob/release%2F2/a.md",
            ),
            (
                "https://bitbucket.org/acme/platform/src/release/2/a.md",
                "git+https://bitbucket.org/acme/platform@release/2#a.md",
            ),
            (
                "https://bitbucket.org/acme/platform/raw/release/2/a.md",
                "git+https://bitbucket.org/acme/platform@release/2#a.md",
            ),
            (
                "https://codeberg.org/acme/platform/raw/branch/release/2/a.md",
                "git+https://codeberg.org/acme/platform@release/2#a.md",
            ),
        ):
            self.assertEqual(stored(given + said), address, given)
        self.refused("https://codeberg.org/acme/platform/src/commit/abc/a.md", "commit or a tag")

    def test_what_is_taken_off_a_link(self) -> None:
        for end in ("?plain=1", "#L10-L20", "?plain=1&utm_source=x#L3"):
            self.assertEqual(stored(f"{GITHUB}/blob/main/a.md{end} · branch `main`"), f"{GITHUB}/blob/main/a.md")

    def test_a_link_is_decoded_once(self) -> None:
        given = f"{GITHUB}/blob/HEAD/docs/Gr%C3%B6%C3%9Fe%20%231%2520.md"
        self.assertEqual(stored(given), f"{GITHUB}/blob/HEAD/docs/Größe%20%231%2520.md")
        self.refused(f"{GITHUB}/blob/HEAD/%FF.md", "not UTF-8")

    def test_ordinary_pages(self) -> None:
        for page in (
            "https://ghe.corp.example/acme/platform/blob/main/a.md",
            "https://www.example.org/news/blob/monster/movie",
            f"{GITHUB}/tree/main/docs",
            f"{GITHUB}/blob/main",
            f"{GITHUB}/blob/main/",
            f"{GITHUB}/issues/12",
            "https://codeberg.org/acme/platform/src/",
            GITHUB,
        ):
            self.assertEqual(stored(page), page)
            self.refused(f"{page} · branch `main`", "not a link to a file as the writer knows them")

    def test_a_repository_and_a_file_in_words(self) -> None:
        short = "git@git.corp.example:finance/billing.git"
        self.assertEqual(
            stored(f"{short} · `docs/Größe #1.md` · branch `release/2`"),
            "git+ssh://git@git.corp.example/finance/billing.git@release/2#docs/Größe%20%231.md",
        )
        self.assertEqual(
            stored(f"{short} · `a.md` · default branch"), "git+ssh://git@git.corp.example/finance/billing.git#a.md"
        )
        self.assertEqual(stored(f"{short} · `a%20.md` · default branch `x`").partition("#")[2], "a%2520.md")
        self.assertEqual(
            stored("git@github.com:acme/platform.git · `a.md` · default branch"), f"{GITHUB}/blob/HEAD/a.md"
        )
        self.refused(f"{short} · `a.md`", "say the branch")
        self.refused("git@work:a/b.git · `a.md` · default branch", "names nothing a teammate could use")
        for path in ("/etc/a", "../a", "a/../b", "./a", "a//b", "a/"):
            self.refused(f"{short} · `{path}` · default branch", "not the path of a file")
        self.refused(f"{short} · `a.md` · branch `HEAD`", "a branch called HEAD")

    def test_the_other_form(self) -> None:
        address = f"git+{SERVER}@release/2#docs/Größe%20%231.md"
        self.assertEqual(stored(address), address)
        self.assertEqual(
            stored("git+https://github.com/acme/platform.git@release/2#a.md"), f"{GITHUB}/blob/release%2F2/a.md"
        )
        self.refused(f"{address} · branch `release/2`", "has its branch in it")
        self.refused(f"git+{SERVER}", "ends with '#' and the file's path")
        self.refused(f"git+{SERVER}#", "ends with '#' and the file's path")
        self.refused(f"git+{SERVER}@HEAD#a.md", "a branch called HEAD")
        self.refused(f"git+{SERVER}?x=1#a.md", "no parameters")
        self.refused("git+file:///srv/a.git#a.md", "over SSH, HTTPS or HTTP")

    def test_other_addresses_stay_as_they_are(self) -> None:
        for url in (
            "https://acme.atlassian.net/wiki/spaces/ENG/pages/123456789/On+Call+Guide",
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "s3://acme-research/interviews/2026-03-02%20Ana.mp3?versionId=3/L4",
            "https://doi.org/10.1000/xyz(123)*_a_",
            "mid:CAF=abc+12@mail.example.org",
            "kb://acme/team-a/doc/42?rev=9#part",
            "https://docs.example/#/billing",
            "https://docs.example/#!billing",
            "https://example.org/a?b=1&b=2&&c",
            "https://example.org/a?",
            "HTTPS://Example.org",
        ):
            self.assertEqual(stored(url), url)
        self.assertEqual(stored("none · pasted by Kim"), "none · pasted by Kim")

    def test_what_is_taken_off_an_ordinary_page(self) -> None:
        for given, address in (
            ("https://example.org/a#limits", "https://example.org/a"),
            ("https://example.org/a?id=1&utm_source=x&gclid=2", "https://example.org/a?id=1"),
            ("https://example.org/a?utm_source=x", "https://example.org/a"),
            ("https://example.org/a#:~:text=and/or", "https://example.org/a"),
            ("https://example.org/#/b:~:text=and", "https://example.org/#/b"),
        ):
            self.assertEqual(stored(given), address)

    def test_secrets(self) -> None:
        for given, name in (
            ("https://b.s3.amazonaws.com/a.pdf?X-Amz-Credential=s3cr3t&X-Amz-Signature=s3cr3t", "x-amz-credential"),
            ("https://raw.githubusercontent.com/acme/platform/main/a.md?token=s3cr3t", "token"),
            ("https://example.org/a#access_token=s3cr3t", "access_token"),
            ("https://example.org/#/a?sig=s3cr3t", "sig"),
            ("kb://acme/doc?api%5Fkey=s3cr3t", "api_key"),
            ("https://kim:s3cr3t@example.org/a", "password"),
            ("kb://kim:s3cr3t@acme/doc", "password"),
            ("https://s3cr3t@example.org/a", "user name"),
            ("https://s3cr3t@github.com/acme/platform/blob/main/a.md · branch `main`", "user name"),
            ("https://kim:s3cr3t@git.corp.example/a/b.git · `a.md` · default branch", "password"),
            ("kim.b:s3cr3t@git.corp.example/a/b.git · `a.md` · default branch", "names nothing"),
            ("https://kim:pa/s3cr3t@example.org/a", "no host"),
            ("https://kim:s3cr3t#x@example.org/a", "no host"),
            ("https:/kim:s3cr3t@example.org/a", "no host"),
            ("`https://kim:s3cr3t@example.org/a`", "only a path stands in backticks"),
            (
                "git@git.corp.example:a/b.git · `https://kim:s3cr3t@h.org/a` · default branch",
                "the path of the file in it",
            ),
            ("none · from https://kim:s3cr3t@example.org/a", "password"),
            ("https://example.org/#/access_token=s3cr3t", "access_token"),
            ("https://example.org/#!token=s3cr3t", "token"),
            ("https://example.org/a?accessToken=s3cr3t", "accesstoken"),
            ("https://example.org/a?Api-Key=s3cr3t", "api-key"),
            ("https://example.org/a?next=https%3A%2F%2Fx.org%2F%3Ftoken%3Ds3cr3t", "token"),
            ("git+https://kim:s3cr3t@git.corp.example/a/b.git#a.md", "password"),
        ):
            self.assertNotIn("s3cr3t", self.refused(given, name))
        self.assertEqual(
            stored("https://kim@bitbucket.org/acme/platform.git · `a.md` · default branch"),
            "git+https://bitbucket.org/acme/platform#a.md",
        )

    def test_what_is_no_address(self) -> None:
        for given in ("", "a b", "https://example.org/a b", "`a.md` · branch `x`", "none · a\nb"):
            self.refused(given, "")
        for given in ("docs/a.md", "none", "https://x.org\x00", "https://x.org/\ud800", "C:\\kim\\a.txt"):
            self.refused(given, "this is not a URL")
        self.refused("none · a\nb", "a line break")
        self.refused("none · pasted by Kim · on Slack", "must not contain ' · '")
        self.refused("none ·  Kim", "must not start or end with spaces")

    def test_names_that_cannot_be_written(self) -> None:
        for encoded in ("%60", "%0A", "%0D", "%00"):
            self.refused(f"{GITHUB}/blob/HEAD/a{encoded}.md", "cannot be written")
        for path in ("a\x00b", "a\ud800"):
            self.refused(f"`{path}`", "cannot be written")
        self.refused(f"`{'a' * 300}`", "there is no file")

    def test_branches_that_git_does_not_allow(self) -> None:
        for name in ("main/", "/main", " main", "main~1", "a..b", "refs/tags/v1", "refs", "@"):
            self.refused(f"git@git.corp.example:a/b.git · `a.md` · branch `{name}`", "git allows no branch")
        self.refused(f"git+{SERVER}@#a.md", "git allows no branch")

    def test_the_short_form_has_no_place_after_git(self) -> None:
        self.refused("git+git@git.corp.example:a/b.git@main#x", "starts with git+ssh://")


class RepositoryTest(unittest.TestCase):
    def test_known_hosts(self) -> None:
        for url in (
            "git@github.com:acme/platform.git",
            "git@github.com:/acme/platform.git/",
            "ssh://git@github.com/acme/platform.git",
            "ssh://git@ssh.github.com:443/acme/platform.git",
            "https://github.com/acme/platform",
            "https://kim:s3cr3t@GitHub.com/acme/platform.git",
            "org-1@github.com:acme/platform",
        ):
            self.assertEqual(addresses.repository(url), GITHUB, url)
        self.assertEqual(addresses.repository("git@gitlab.com:a/b/c.git"), "https://gitlab.com/a/b/c")
        self.assertEqual(
            addresses.repository("ssh://git@altssh.bitbucket.org:443/a/b.git"), "https://bitbucket.org/a/b"
        )
        self.assertEqual(addresses.repository("ssh://git@altssh.gitlab.com:443/a/b/c.git"), "https://gitlab.com/a/b/c")
        self.assertIsNone(addresses.repository("https://github.com/acme"))
        self.assertIsNone(addresses.repository("https://github.com/acme/platform/wiki"))

    def test_other_servers(self) -> None:
        for url, repository in (
            (SERVER, SERVER),
            ("git.corp.example:finance/billing", "ssh://git.corp.example/finance/billing"),
            ("git@git.corp.example:/srv/git/b.git", "ssh://git@git.corp.example/srv/git/b.git"),
            ("https://kim:s3cr3t@git.corp.example:8443/a/b.git", "https://git.corp.example:8443/a/b.git"),
            ("https://dev.azure.com/acme/My%20Team/_git/app", "https://dev.azure.com/acme/My Team/_git/app"),
            ("http://git.xn--bcher-kva.example/a.git", "http://git.xn--bcher-kva.example/a.git"),
            ("git@git.example.xn--p1ai:a.git", "ssh://git@git.example.xn--p1ai/a.git"),
        ):
            self.assertEqual(addresses.repository(url), repository)

    def test_what_a_teammate_could_not_use(self) -> None:
        for url in (
            "/srv/git/billing.git",
            "../billing.git",
            "file:///srv/git/billing.git",
            "git@work:finance/billing.git",
            "git@github.com-work:acme/platform.git",
            "https://localhost:8080/a/b.git",
            "http://local_proxy@127.0.0.1:4000/git/a/b",
            "ssh://git@[::1]/a.git",
            "git://git.corp.example/a.git",
            "kim@git.corp.example:a.git",
            "https://git.corp.example/a.git?token=s3cr3t",
            "https://git.corp.example/",
            "https://git.corp.example:port/a.git",
            "https://git.corp.example/%FF.git",
            "kim.b:s3cr3t@git.corp.example/a/b.git",
            "ext::sh -c x",
            "",
        ):
            self.assertIsNone(addresses.repository(url), url)


class StoredFormTest(Refusals):
    REPOSITORIES = (
        GITHUB,
        "https://gitlab.com/acme/tools/app",
        "https://bitbucket.org/acme/platform",
        SERVER,
        "https://git.corp.example/@scope/billing",
    )
    BRANCHES = (None, "main", "release/2", "a@b", "fix#1", "100%", "a%2Fb", "größe", "@b", "blob")
    PATHS = ("a b.md", "a#b.md", "Größe.md", "a%20b.md", "node_modules/@types/a.d.ts", "a?b", "-/blob/x/y", "#")

    def test_written_and_read_back(self) -> None:
        for repository in self.REPOSITORIES:
            for branch in self.BRANCHES:
                for path in self.PATHS:
                    self.read_back(RepoFile(repository, branch, path))
        self.read_back(RepoFile("https://git.corp.example/a/b", "release/2", "ä b.md", page=True))

    def read_back(self, file: RepoFile) -> None:
        address = file.stored()
        read = addresses.read(address)
        self.assertEqual(read and read[:3], file[:3], address)
        self.assertNotRegex(address, r"\s")
        self.assertTrue(addresses.as_stored(address), address)
        if "/" not in (file.branch or "/") and not address.startswith("git+"):
            address += f" · branch `{file.branch}`"  # a page needs it, like any link
        self.assertEqual(stored(address), file.stored())

    def test_random_names(self) -> None:
        rng = random.Random(5)
        letters = "ab/@#%&=;,+.-_äß漢🎉2F"
        in_paths = letters + "?:~ \t[\\"

        def name(letters: str) -> str:
            parts = re.sub(r"\.+", ".", "".join(rng.choices(letters, k=rng.randint(1, 12)))).split("/")
            return "/".join(p for p in parts if p not in ("", ".", "..")) or "x"

        for _ in range(3000):
            branch = None if rng.random() < 0.1 else f"b{name(letters)}b"
            self.read_back(RepoFile(rng.choice(self.REPOSITORIES), branch, name(in_paths)))

    def test_as_the_writer_would_store_it(self) -> None:
        for address in (
            "`docs/a b.md`",
            "none · pasted by Kim",
            "file:///home/kim/a.md",
            f"{GITHUB}/blob/main/a.md",
            f"git+{SERVER}#a.md",
            "https://example.org/a?b=1",
            "kb://acme/doc#x",
        ):
            self.assertTrue(addresses.as_stored(address), address)
        for address in (
            "`./docs/a.md`",
            "`../a.md`",
            "`..`",
            "`/a.md`",
            "docs/a.md",
            f"{GITHUB}.git/blob/main/a.md",
            f"{GITHUB}/raw/main/a.md",
            f"{GITHUB}/blob/main/a.md?plain=1",
            f"{GITHUB}/blob/main/a.md#L10",
            f"{GITHUB}/blob/HEAD/%C3%B6.md",
            "https://raw.githubusercontent.com/acme/platform/main/a.md",
            "https://bitbucket.org/acme/platform/src/main/a.md",
            f"git+{SERVER}@HEAD#a.md",
            f"git+{SERVER}",
            f"git+{SERVER}@#a.md",
            "https://codeberg.org/acme/platform/src/commit/abc/a.md",
            "git+https://github.com/acme/platform#a.md",
            "https://example.org/a#limits",
            "https://example.org/a?utm_source=x",
            "https://kim@example.org/a",
            "https://example.org/a?token=x",
        ):
            self.assertFalse(addresses.as_stored(address), address)


class SameTest(unittest.TestCase):
    def test_the_same(self) -> None:
        for one, other in (
            ("HTTPS://Example.org:443", "https://example.org/"),
            ("https://example.org/%c3%bc", "https://example.org/ü"),
            ("https://example.org/%7Ekim/%61", "https://example.org/~kim/a"),
            ("kb://Acme/%c3", "KB://acme/%C3"),
            ("`docs/u\u0308.md`", "`docs/ü.md`"),
            (f"{GITHUB}/blob/HEAD/u\u0308.md", f"{GITHUB}/blob/HEAD/%C3%BC.md"),
            (f"{GITHUB}/blob/main/a.md?plain=1#L3", f"{GITHUB}/blob/main/a.md"),
            ("https://github.com/Acme/Platform/blob/main/a.md", f"{GITHUB}/blob/main/a.md"),
            ("git+https://GitHub.com/acme/platform.git@main#a.md", f"{GITHUB}/blob/main/a.md"),
            ("git+ssh://git@github.com/acme/platform@release/2#a.md", f"{GITHUB}/blob/release%2F2/a.md"),
            ("https://bitbucket.org/Acme/Platform/src/main/a.md", "git+https://bitbucket.org/acme/platform@main#a.md"),
            ("http://git.corp.example:80/a/-/blob/u\u0308/x", "http://git.corp.example/a/-/blob/ü/x"),
            ("https://[::1]:8443/a/b/-/blob/HEAD/x.md", "https://[::1]:8443/a/b/-/raw/HEAD/x.md"),
            ("nonesuch://x", "nonesuch://x"),
            ("git+ssh://git@git.corp.example:22/a/b.git/#x", "git+ssh://git.corp.example/a/b#x"),
        ):
            self.assertTrue(addresses.same(one, other), (one, other))

    def test_not_the_same(self) -> None:
        for one, other in (
            ("http://example.org/a", "https://example.org/a"),
            ("https://www.example.org/a", "https://example.org/a"),
            ("https://example.org/a", "https://example.org/A"),
            ("https://example.org/a", "https://example.org/a/"),
            ("https://example.org/a%2Fb", "https://example.org/a/b"),
            ("https://example.org/a?x=1", "https://example.org/a"),
            ("https://docs.example/#/a", "https://docs.example/#/b"),
            ("`docs/a.md`", "`docs/A.md`"),
            ("`docs/a.md`", f"{GITHUB}/blob/HEAD/docs/a.md"),
            (f"{GITHUB}/blob/HEAD/a.md", f"{GITHUB}/blob/main/a.md"),
            (f"{GITHUB}/blob/HEAD/a.md", f"{GITHUB}/blob/HEAD/A.md"),
            ("https://gitlab.com/a/b/-/blob/HEAD/x", "https://gitlab.com/A/b/-/blob/HEAD/x"),
            ("git+ssh://git@git.corp.example/a/b#x", "git+https://git.corp.example/a/b#x"),
            ("git+ssh://git@git.corp.example:7999/a/b#x", "git+ssh://git@git.corp.example/a/b#x"),
            ("none · pasted by Kim", "none · pasted by Kim"),
            ("file:///a.md", "file:///a.md"),
        ):
            self.assertFalse(addresses.same(one, other), (one, other))

    def test_any_text_can_be_compared(self) -> None:
        for text in ("https://x/\ud800", "https://[x/", "git+", "`", "", "https://x:y/-/blob/a/b", "a:"):
            self.assertFalse(addresses.same(text, "https://example.org/"))

    def test_a_clone_over_ssh_and_the_page_of_one_file(self) -> None:
        clone = addresses.repository("git@github.com:acme/platform.git") or ""
        page = f"{GITHUB}/blob/release/2/a.md · branch `release/2`"
        self.assertEqual(RepoFile(clone, "release/2", "a.md").stored(), stored(page))


def git(folder: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(folder), *args], check=True, capture_output=True, text=True).stdout.strip()


class Clone:
    """A clone of a repository on disk, whose remote's URL then says it is somewhere else."""

    def __init__(self, base: Path) -> None:
        self.base = base
        self.here = base / "here"  # the repository with the ideas
        self.upstream = base / "upstream"
        self.root = base / "clone"
        for folder in (self.here, self.upstream):
            folder.mkdir()
            git(folder, "init", "-q", "-b", "main")
            (folder / "docs").mkdir()
            (folder / "docs" / "a.md").write_text("one\n", encoding="utf-8")
            (folder / "docs" / "Größe #1.md").write_text("two\n", encoding="utf-8")
            git(folder, "add", "-A")
            git(folder, "commit", "-q", "-m", "first")
        git(self.upstream, "branch", "release/2")
        git(base, "clone", "-q", str(self.upstream), str(self.root))
        self.points_at("git@github.com:acme/platform.git")

    def points_at(self, url: str) -> None:
        git(self.root, "remote", "set-url", "origin", url)

    def file(self, name: str = "docs/a.md") -> str:
        return (self.root / name).as_uri()

    def store(self, given: str | None = None) -> Stored:
        return addresses.store(given or self.file(), self.here)


IDENTITY = {
    **{f"GIT_{who}_NAME": "Test" for who in ("AUTHOR", "COMMITTER")},
    **{f"GIT_{who}_EMAIL": "t@example.com" for who in ("AUTHOR", "COMMITTER")},
}


@contextlib.contextmanager
def clone() -> Generator[Clone, None, None]:
    with tempfile.TemporaryDirectory(prefix="idea-test-") as base:
        settings = {"GIT_CONFIG_GLOBAL": str(Path(base) / "gitconfig"), "GIT_CONFIG_NOSYSTEM": "1", **IDENTITY}
        with mock.patch.dict(os.environ, settings):
            yield Clone(Path(base).resolve())


class CloneTest(Refusals):
    MAIN = f"{GITHUB}/blob/HEAD/docs/a.md"
    TAKEN = "default branch taken to be `main`"

    def test_the_default_branch(self) -> None:
        with clone() as c:
            self.assertEqual(c.store(), Stored(self.MAIN, (self.TAKEN,)))
            self.assertEqual(c.store(c.file("docs/Größe #1.md")).address, f"{GITHUB}/blob/HEAD/docs/Größe%20%231.md")
            git(c.root, "remote", "set-head", "origin", "--delete")
            self.assertEqual(c.store(), Stored(f"{GITHUB}/blob/main/docs/a.md", (addresses.DEFAULT_UNKNOWN,)))
            self.assertEqual(c.store(f"{c.file()} · default branch `main`"), Stored(self.MAIN))

    def test_another_branch(self) -> None:
        with clone() as c:
            git(c.root, "switch", "-q", "release/2")
            self.assertEqual(c.store(), Stored(f"{GITHUB}/blob/release%2F2/docs/a.md"))
            self.assertEqual(c.store(f"{c.file()} · branch `main`"), Stored(self.MAIN, (self.TAKEN,)))
            self.assertEqual(c.store(f"{c.file()} · default branch"), Stored(self.MAIN))
            git(c.root, "switch", "-q", "-c", "mine", "--track", "origin/release/2")
            self.assertEqual(c.store().address, f"{GITHUB}/blob/release%2F2/docs/a.md")
            git(c.root, "switch", "-q", "-c", "new", "--no-track")
            self.assertEqual(c.store(), Stored(f"{GITHUB}/blob/new/docs/a.md", (addresses.NOT_ON_REMOTE,)))

    def test_a_branch_that_follows_a_local_one(self) -> None:
        with clone() as c:
            git(c.root, "switch", "-q", "-c", "topic", "--track", "main")
            self.assertEqual(c.store().address, f"{GITHUB}/blob/topic/docs/a.md")

    def test_on_no_branch(self) -> None:
        with clone() as c:
            git(c.root, "switch", "-q", "--detach")
            self.assertEqual(c.store(), Stored(self.MAIN, (self.TAKEN,)))
            (c.root / "docs" / "a.md").write_text("edited\n", encoding="utf-8")
            self.refused(c.file(), "the clone is on no branch", c.here)
            said = c.store(f"{c.file()} · branch `release/2`")
            self.assertEqual(said, Stored(f"{GITHUB}/blob/release%2F2/docs/a.md", (addresses.NOT_ON_REMOTE,)))

    def test_not_as_on_the_remote_branch(self) -> None:
        with clone() as c:
            marks = (addresses.NOT_ON_REMOTE, self.TAKEN)
            (c.root / ".gitignore").write_text("ignored.md\n", encoding="utf-8")
            for name in ("never-added.md", "ignored.md"):
                (c.root / name).write_text("x\n", encoding="utf-8")
                self.assertEqual(c.store(c.file(name)).marks, marks)
            (c.root / "docs" / "a.md").write_text("edited\n", encoding="utf-8")
            self.assertEqual(c.store().marks, marks)
            git(c.root, "commit", "-q", "-a", "-m", "not pushed")
            self.assertEqual(c.store().marks, marks)

    def test_a_remote_that_names_nothing(self) -> None:
        with clone() as c:
            for url in (str(c.upstream), "git@work:a/b.git", "kim@git.corp.example:a/b.git"):
                c.points_at(url)
                self.assertEqual(c.store().address, "none · the file a.md")
                self.assertIn("no remote", c.store().reason)
            git(c.root, "remote", "remove", "origin")
            self.assertEqual(c.store().address, "none · the file a.md")

    def test_names_in_a_clone(self) -> None:
        with clone() as c:
            git(c.root, "switch", "-q", "-c", "fix#1@home%")
            self.assertEqual(c.store().address, f"{GITHUB}/blob/fix%231@home%25/docs/a.md")
            (c.root / "a`b").write_text("x\n", encoding="utf-8")
            self.refused((c.root / "a`b").as_uri(), "cannot be written", c.here)

    def test_the_letter_case_that_git_has(self) -> None:
        with clone() as c:
            os.link(c.root / "docs" / "a.md", c.root / "docs" / "A.MD")  # as if the file system ignored case
            self.assertEqual(c.store(c.file("docs/A.MD")).address, self.MAIN)

    def test_no_commit_yet(self) -> None:
        with clone() as c:
            new = c.base / "new"
            new.mkdir()
            git(new, "init", "-q", "-b", "main")
            git(new, "remote", "add", "origin", "git@github.com:acme/new.git")
            (new / "a.md").write_text("x\n", encoding="utf-8")
            self.assertEqual(
                c.store((new / "a.md").as_uri()),
                Stored(
                    "https://github.com/acme/new/blob/main/a.md", (addresses.NOT_ON_REMOTE, addresses.DEFAULT_UNKNOWN)
                ),
            )
            said = c.store(f"{(new / 'a.md').as_uri()} · default branch")
            self.assertEqual(said, Stored("https://github.com/acme/new/blob/HEAD/a.md", (addresses.DEFAULT_UNKNOWN,)))
            git(c.root, "remote", "set-head", "origin", "--delete")
            git(c.root, "switch", "-q", "--detach")
            self.refused(c.file(), "nothing shows that the file is as on the default one", c.here)

    def test_a_linked_worktree_and_a_hook_of_git(self) -> None:
        with clone() as c:
            tree = c.base / "tree"
            git(c.root, "worktree", "add", "-q", str(tree), "-b", "side")
            self.assertEqual(c.store((tree / "docs" / "a.md").as_uri()).address, f"{GITHUB}/blob/side/docs/a.md")
            of_the_hook = {"GIT_DIR": str(c.here / ".git"), "GIT_INDEX_FILE": str(c.here / ".git" / "index")}
            with mock.patch.dict(os.environ, of_the_hook):
                self.assertEqual(c.store(), Stored(self.MAIN, (self.TAKEN,)))
                self.assertEqual(c.store("`docs/a.md`"), Stored("`docs/a.md`"))

    def test_windows_line_ends_in_the_checkout(self) -> None:
        with clone() as c:
            git(c.root, "config", "core.autocrlf", "true")
            (c.root / "docs" / "a.md").write_bytes(b"one\r\n")
            self.assertEqual(c.store(), Stored(self.MAIN, (self.TAKEN,)))

    def test_which_remote(self) -> None:
        with clone() as c:
            git(c.root, "remote", "rename", "origin", "company")
            self.assertEqual(c.store(), Stored(self.MAIN, (self.TAKEN,)))
            git(c.root, "remote", "add", "fork", "git@github.com:kim/platform.git")
            self.assertEqual(c.store().address, "none · the file a.md")
            git(c.root, "remote", "add", "origin", "git@github.com:other/platform.git")
            self.assertEqual(c.store().address, "https://github.com/other/platform/blob/main/docs/a.md")

    def test_no_token_or_password_anywhere(self) -> None:
        with clone() as c:
            c.points_at("https://kim:s3cr3t@git.corp.example/a/b.git")
            git(
                c.root,
                "config",
                "--global",
                "url.https://s3cr3t@git.corp.example/.insteadOf",
                "https://git.corp.example/",
            )
            self.assertEqual(c.store().address, "git+https://git.corp.example/a/b.git#docs/a.md")
            c.points_at("https://git.corp.example/a/b.git")
            self.assertNotIn("s3cr3t", repr(c.store()))

    def test_a_server_of_ones_own(self) -> None:
        with clone() as c:
            c.points_at(SERVER)
            self.assertEqual(c.store().address, f"git+{SERVER}#docs/a.md")

    def test_a_submodule(self) -> None:
        with clone() as c:
            git(c.here, "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(c.upstream), "lib")
            git(c.here / "lib", "remote", "set-url", "origin", "git@github.com:acme/platform.git")
            for given in ("`lib/docs/a.md`", (c.here / "lib" / "docs" / "a.md").as_uri()):
                self.assertEqual(addresses.store(given, c.here).address, self.MAIN)

    def test_a_partial_clone_fetches_nothing(self) -> None:
        with clone() as c:
            git(c.upstream, "config", "uploadpack.allowFilter", "true")
            partial = c.base / "partial"
            git(c.base, "clone", "-q", "--filter=blob:none", "--no-checkout", c.upstream.as_uri(), str(partial))
            (partial / "docs").mkdir()
            (partial / "docs" / "a.md").write_text("one\n", encoding="utf-8")
            self.assertTrue(gitutil.as_on_remote(partial, "origin", "main", "docs/a.md"))
            (partial / "docs" / "a.md").write_text("two\n", encoding="utf-8")
            self.assertFalse(gitutil.as_on_remote(partial, "origin", "main", "docs/a.md"))
            missing = git(partial, "rev-list", "--objects", "--all", "--missing=print")
            self.assertEqual(sum(line.startswith("?") for line in missing.splitlines()), 2)
            with mock.patch.object(gitutil.subprocess, "run", wraps=subprocess.run) as run:
                gitutil.as_on_remote(partial, "origin", "main", "docs/a.md")
            for call in run.call_args_list:  # git itself is told not to use the network
                self.assertEqual(call.kwargs["env"]["GIT_NO_LAZY_FETCH"], "1")
                self.assertEqual(call.kwargs["env"]["GIT_ALLOW_PROTOCOL"], "none")

    def test_files_elsewhere(self) -> None:
        with clone() as c:
            alone = c.base / "retro notes.txt"
            alone.write_text("x\n", encoding="utf-8")
            self.assertEqual(c.store(alone.as_uri()).address, "none · the file retro notes.txt")
            self.assertIn("git finds no repository", c.store(alone.as_uri()).reason)
            self.assertEqual(c.store("file:///home/kim/gone.md").address, "none · the file gone.md")
            self.assertEqual(c.store("file://nas/share/a.md").address, "none · the file a.md")
            self.assertEqual(c.store(f"file://nas{c.here}/docs/a.md").address, "none · the file a.md")
            self.assertEqual(c.store("file:///tmp/x%0Ay%FF%00").address, "none · the file x?y??")
            self.assertEqual(c.store("file:///" + "a" * 300).address, f"none · the file {'a' * 300}")
            for uri in (c.file("docs/x") + "#1.md", "file:a.md", "file:///a%20b?c"):
                self.refused(uri, "percent-encoded", c.here)
            self.refused(f"{c.file()} · `docs/a.md` · branch `main`", "names the file itself", c.here)

    def test_a_file_in_this_repository(self) -> None:
        with clone() as c:
            for given in (
                "`docs/a.md`",
                "`./docs/../docs/a.md`",
                (c.here / "docs" / "a.md").as_uri(),
                f"file://localhost{c.here}/docs/a.md",
            ):
                self.assertEqual(c.store(given), Stored("`docs/a.md`"))
            self.assertEqual(c.store("`docs/Größe #1.md`"), Stored("`docs/Größe #1.md`"))
            self.refused("`docs/none.md`", "there is no file", c.here)
            self.refused("`docs`", "there is no file", c.here)
            self.refused("`.git/config`", "not the path of a file", c.here)
            self.refused(f"{(c.here / 'docs/a.md').as_uri()} · branch `main`", "has no branch", c.here)

    def test_a_path_that_leads_out(self) -> None:
        with clone() as c:
            outside = c.base / "secret.txt"
            outside.write_text("s3cr3t\n", encoding="utf-8")
            (c.here / "link.md").symlink_to(outside)
            (c.here / "inner.md").symlink_to(c.here / "docs" / "a.md")
            for path in ("../secret.txt", "docs/../../secret.txt", str(outside), "link.md"):
                self.refused(f"`{path}`", "leads out of this repository", c.here)
            self.assertEqual(c.store("`inner.md`"), Stored("`docs/a.md`"))

    def test_without_git(self) -> None:
        with clone() as c, mock.patch.dict(os.environ, {"PATH": ""}):
            self.assertEqual(c.store().address, "none · the file a.md")
            self.assertEqual(c.store("`docs/a.md`"), Stored("`docs/a.md`"))


if __name__ == "__main__":
    unittest.main()
