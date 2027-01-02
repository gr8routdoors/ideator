"""Addresses of sources (idea-sources.md, "Addresses"): what a report gives, made into the one
stored form; the stored form, read into its parts; and which addresses are the same.

A file in another repository is stored as its page, on GitHub and GitLab, with the branch as one
part (`release%2F2`) and `HEAD` for the default one. On any other server it is stored after SPDX's
form: `git+ssh://git@host/repository.git@branch#path`. Only this module writes either. Nothing here
reaches the network, and no message repeats a secret.
"""

from __future__ import annotations

import errno
import os
import posixpath
import re
import stat
import unicodedata
from pathlib import Path
from typing import NamedTuple
from urllib.parse import SplitResult, quote, unquote, unquote_to_bytes, urlsplit

from . import gitutil
from .freetext import free_text_error

GITHUB, GITLAB, BITBUCKET, CODEBERG = "github.com", "gitlab.com", "bitbucket.org", "codeberg.org"
KNOWN_HOSTS = (GITHUB, GITLAB, BITBUCKET, CODEBERG)  # each repository is at one path, however it is reached
IGNORES_CASE = (GITHUB, BITBUCKET)
GITHUB_RAW = "raw.githubusercontent.com"
SSH_THROUGH_443 = {"ssh.github.com": GITHUB, "altssh.gitlab.com": GITLAB, "altssh.bitbucket.org": BITBUCKET}
# What stands between the repository and the branch in a link to a file; on any other host, `/-/blob/`.
BEFORE_BRANCH = {
    GITHUB: (["blob"], ["raw"]),
    BITBUCKET: (["src"], ["raw"]),
    CODEBERG: (["src", "branch"], ["raw", "branch"]),
}
DEFAULT_PORTS = {"http": 80, "https": 443, "ssh": 22}
REMOTE_SCHEMES = ("ssh", "https", "http")
HEAD = "HEAD"  # in a page's address: the default branch, whatever its name is
GIT = "git+"
NONE = "none · "

NAME = r"`([^`\n]+)`"
PATH_NAME_RE = re.compile(rf"^{NAME}$")
GIVEN_RE = re.compile(
    r"^(?P<url>\S+)"
    r"(?: · `(?P<path>[^`\n]+)`)?"
    r"(?P<said> · (?:branch `(?P<branch>[^`\n]+)`|default branch(?: `(?P<default>[^`\n]+)`)?))?$"
)
# With one letter before the `:` it is a file on Windows.
URL_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]+:[^\s\x00-\x1f\x7f-\x9f\ud800-\udfff]+$")
SHORT_FORM_RE = re.compile(r"^(?:([^@/:\s]+)@)?([^@/:\s]+):(?!//)(.+)$")  # git's own, git@host:path
# A host a teammate can reach by its name: not `localhost`, an IP address or `github.com-work`.
PUBLIC_NAME_RE = re.compile(r"^(?:[\w-]+\.)+(?:xn--[a-z0-9-]+|[^\W\d_]+)$")
ENCODED_RE = re.compile(r"[\s\x00-\x1f\x7f-\x9f%#?]")
UNWRITABLE_RE = re.compile(r"[`\n\r\x00\ud800-\udfff]")
# What git allows in no branch, and a `refs/` in front, which is not part of its name.
NO_BRANCH_RE = re.compile(r"^$|[\x00-\x20\x7f~^:?*\[\\]|\.\.|@\{|//|^/|/$|\.$|^@$|^refs(?:/|$)")
ESCAPE_RE = re.compile(r"%[0-9A-Fa-f]{2}")
UNRESERVED_RE = re.compile(r"[A-Za-z0-9._~-]")
CLICK_PARAMETER_RE = re.compile(r"^(?:utm_\w+|gclid|fbclid)$", re.IGNORECASE)
# Names of parameters that hold a signature or a token, without the `-` and `_` in them.
SECRETS = frozenset(
    [
        *("accesstoken", "apikey", "auth", "authtoken", "awsaccesskeyid", "clientsecret", "feedtoken", "idtoken"),
        *("jobtoken", "jwt", "oauthtoken", "passwd", "password", "privatetoken", "pwd", "refreshtoken", "secret"),
        *("sig", "signature", "token", "xamzcredential", "xamzsecuritytoken", "xamzsignature"),
        *("xgoogcredential", "xgoogsignature"),
    ]
)

FOR_A_COMMIT = "for a link to a commit or a tag, give the repository, the path and the branch"
DEFAULT_UNKNOWN = "default branch not known"
NOT_ON_REMOTE = "not as on the remote branch"


class BadAddress(ValueError):
    """An address that is refused; the message says why, and what to give instead."""


class Stored(NamedTuple):
    """An address in the stored form, with the marks that Effects show after it, or for a file
    with no address a teammate could use, the reason."""

    address: str
    marks: tuple[str, ...] = ()
    reason: str = ""


class Branch(NamedTuple):
    """The branch a report says: by name, or as the default one, whose name it may give too."""

    name: str | None
    default: bool


class RepoFile(NamedTuple):
    """A file in another repository, by its parts, none of them encoded."""

    repository: str  # its URL: ssh, https or http
    branch: str | None  # None: the default one
    path: str
    page: bool = False  # on a GitLab of a company's own, which only a link can tell

    def stored(self) -> str:
        host = _host_of(self.repository)
        if host in (GITHUB, GITLAB) or self.page:
            between = "blob" if host == GITHUB else "-/blob"
            branch = _encoded(self.branch or HEAD, slash=True)
            return f"{_encoded(self.repository)}/{between}/{branch}/{_encoded(self.path)}"
        scheme, _, rest = self.repository.partition("://")
        server, _, path = rest.partition("/")
        at_branch = f"@{_encoded(self.branch, at=True)}" if self.branch else ""
        return f"{GIT}{scheme}://{server}/{_encoded(path, at=True)}{at_branch}#{_encoded(self.path)}"

    def key(self) -> tuple[str, ...]:
        """What is compared: not how it was written, nor how the repository was reached on a known host."""
        parts = urlsplit(self.repository)
        path = _without_git(self.repository.split("/", 3)[3])
        if parts.hostname in IGNORES_CASE:
            path = path.lower()
        return ("file", parts.scheme, _server(parts), path, _composed(self.branch or HEAD), _composed(self.path))


# ------------------------------------------------------------------ given, then stored


def store(given: str, root: Path) -> Stored:
    """The stored form of an address as a report gives it; `root` is this repository's."""
    if given.startswith(NONE):
        _check_name(given.replace("`", ""), "description")
        if err := free_text_error(given[len(NONE) :], f"what follows '{NONE}'"):
            raise BadAddress(err)
        for word in given.split():
            _refuse_secrets(word)
        return Stored(given)
    if m := PATH_NAME_RE.match(given):
        return _stored_here(m[1], root)
    m = GIVEN_RE.match(given)
    if m is None:
        raise BadAddress(
            "an address is a path in backticks, a URL with no space in it, or 'none · ' and where the text came from; "
            "a file in another repository also has ' · branch `<name>`' or ' · default branch `<name>`'"
        )
    url, path = m["url"], m["path"]
    said = _said(m["branch"], m["default"]) if m["said"] else None
    if url.lower().startswith("file:"):
        if path is not None:
            raise BadAddress("a file:// URI names the file itself: give no path beside it")
        return _stored_on_this_machine(url, said, root)
    is_git = url.lower().startswith(GIT)
    _refuse_secrets(url.partition("#")[0] if is_git else url)  # what follows there is a path
    if path is not None:
        return Stored(_named_in(url, path, said).stored())
    if is_git:
        if said is not None:
            raise BadAddress(f"a {GIT}… address has its branch in it: give it as it is")
        return Stored(_read_git(url).stored())
    _refuse_user(url)
    link = _link(url)
    if link is not None:
        return Stored(link.settled(said).stored())
    if said is not None:
        raise BadAddress(
            "this is not a link to a file as the writer knows them: give the repository, the path and the branch, as in "
            "git@git.corp.example:finance/billing.git · `docs/a.md` · branch `main`"
        )
    return Stored(_ordinary(url))


def of_name(name: str, root: Path) -> str | None:
    """The address of a document that an idea from before release 5 has only a name for: the path of a
    file in this repository or the URL that the name is. None when it is neither, and for a link to a
    file on a host for repositories, because nobody is there to say where its branch ends."""
    is_uri = name.lower().startswith("file:")
    try:
        if not is_uri and "://" not in name and not is_file(root / name):
            return None
        if is_uri or "://" not in name:
            here = _stored_on_this_machine(name, None, root) if is_uri else _stored_file(root / name, None, root)
            if PATH_NAME_RE.match(here.address) and is_file(root / here.address.strip("`")):
                return here.address
            return name if is_uri and URL_RE.match(name) else None
        return None if _link(name) else store(name, root).address
    except (BadAddress, OSError, ValueError):
        return name if is_uri and URL_RE.match(name) else None


def _said(branch: str | None, default: str | None) -> Branch:
    for name in (branch, default):
        if name is not None:
            _check_branch(name)
    return Branch(branch or default, default=branch is None)


def _named_in(url: str, path: str, said: Branch | None) -> RepoFile:
    """A file that is given by its repository, its path and its branch."""
    if said is None:
        raise BadAddress("say the branch after the path: ' · branch `<name>`', or ' · default branch'")
    where = repository(url)
    if where is None:
        raise BadAddress("this repository's URL names nothing a teammate could use: give the one they would clone from")
    _check_path(path)
    return RepoFile(where, None if said.default else said.name, path)


# ------------------------------------------------------------------ a repository, by its URL


def repository(url: str) -> str | None:
    """The repository that a remote's URL names, with no password and, but for SSH, no user name.
    None when a teammate could not use it: a folder, a short name from someone's SSH settings, an
    IP address or a proxy, or someone's own user on a server that is not known. The path of git's
    short form is never percent-encoded, as git takes it."""
    short = SHORT_FORM_RE.match(url)
    if short is not None:
        user, host, port, scheme, path = short[1], short[2].lower(), "", "ssh", short[3]
        if "@" in path.split("/")[0]:  # a user name and a password, before the host
            return None
    else:
        parts = _split(url[len(GIT) :] if url.lower().startswith(GIT) else url)
        if parts is None or parts.scheme not in REMOTE_SCHEMES or not parts.hostname or parts.query or parts.fragment:
            return None
        user, host, scheme, path = parts.username, parts.hostname, parts.scheme, unquote(parts.path, errors="replace")
        port = f":{parts.port}" if parts.port else ""
    host = SSH_THROUGH_443.get(host, host)
    path = path.strip("/")
    if host in KNOWN_HOSTS:
        path = _without_git(path)
        groups = path.count("/")
        return f"https://{host}/{path}" if groups == 1 or (groups > 1 and host == GITLAB) else None
    if (
        not path
        or "\ufffd" in path
        or not PUBLIC_NAME_RE.match(host)
        or (scheme == "ssh" and user not in (None, "git"))
    ):
        return None
    at = "git@" if scheme == "ssh" and user else ""
    return f"{scheme}://{at}{host}{port}/{path}"


# ------------------------------------------------------------------ a link to a file on a host


class _Link(NamedTuple):
    """A link to a file, taken apart as far as it says: where the branch ends, it may not."""

    repository: str
    rest: list[str]  # the branch and the path, by what stands between the slashes; still encoded
    page: bool

    def settled(self, said: Branch | None) -> RepoFile:
        """With the branch that was said, or the one it tells by itself."""
        rest = [_decoded(part) for part in self.rest]
        first, whole = rest[0], "/".join(rest)
        if first == HEAD and (said is None or said.default):
            return self._file(None, whole[len(HEAD) + 1 :])
        if said is None:
            if "%2f" not in self.rest[0].lower():
                raise BadAddress(
                    "a link does not say where its branch ends: say it after the link, "
                    "' · branch `<name>`' or ' · default branch `<name>`'"
                )
            return self._file(first, whole[len(first) + 1 :])
        if said.name is None:
            raise BadAddress("say the default branch's name too, since the link has it: ' · default branch `<name>`'")
        if not (whole.startswith(f"{said.name}/") and f"{said.name}/".startswith(f"{first}/")):
            raise BadAddress(f"the link does not have the branch `{said.name}` before the path; {FOR_A_COMMIT}")
        return self._file(None if said.default else said.name, whole[len(said.name) + 1 :])

    def as_stored(self) -> RepoFile:
        """As the stored form is read: the branch is the first part."""
        first, *path = [_decoded(part) for part in self.rest]
        return self._file(None if first == HEAD else first, "/".join(path))

    def _file(self, branch: str | None, path: str) -> RepoFile:
        if branch is not None:
            _check_branch(branch)
        _check_path(path)
        return RepoFile(self.repository, branch, path, self.page)


def _link(url: str) -> _Link | None:
    """A link to a file, or None for any other page."""
    parts = _split(url)
    if parts is None or parts.scheme not in ("http", "https") or not parts.hostname:
        return None
    host, segments = parts.hostname, parts.path.split("/")[1:]
    page = False
    if host == GITHUB_RAW:
        host, owner, rest = GITHUB, segments[:2], segments[2:]
    elif host in BEFORE_BRANCH:
        owner = segments[:2]
        marks = [mark for mark in BEFORE_BRANCH[host] if segments[2 : 2 + len(mark)] == mark]
        if not marks:
            if host == CODEBERG and segments[2:3] == ["src"] and segments[3:4] in (["commit"], ["tag"]):
                raise BadAddress(FOR_A_COMMIT)
            return None
        rest = segments[2 + len(marks[0]) :]
    else:
        pairs = zip(segments, segments[1:])
        at = next((i for i, pair in enumerate(pairs) if i and pair in (("-", "blob"), ("-", "raw"))), None)
        if at is None:
            return None
        owner, rest, page = segments[:at], segments[at + 2 :], True
    if rest[:2] == ["refs", "heads"]:
        rest = rest[2:]
    if len(rest) < 2 or not rest[1]:
        return None
    where = "/".join(_decoded(part) for part in owner)
    if host in KNOWN_HOSTS:
        return _Link(f"https://{host}/{_without_git(where)}", rest, page)
    return _Link(f"{parts.scheme}://{_server(parts)}/{where}", rest, page)


# ------------------------------------------------------------------ the form after SPDX's


def _read_git(address: str) -> RepoFile:
    if "?" in address:
        raise BadAddress(f"a {GIT}… address has no parameters; a '?' in a name is written %3F")
    before, hash_mark, path = address[len(GIT) :].partition("#")
    if not hash_mark or not path:
        raise BadAddress(f"a {GIT}… address ends with '#' and the file's path")
    scheme, slashes, rest = before.partition("://")
    if not slashes:
        raise BadAddress(f"a {GIT}… address starts with {GIT}ssh://, {GIT}https:// or {GIT}http://")
    server, _, repo = rest.partition("/")
    repo, at, branch = repo.rpartition("@") if "@" in repo else (repo, "", "")
    where = repository(f"{scheme}://{server}/{repo}")
    if where is None:
        raise BadAddress(f"a {GIT}… address is over SSH, HTTPS or HTTP, and names a server and a repository")
    name = _decoded(branch) if at else None
    if name is not None:
        _check_branch(name)
    path = _decoded(path)
    _check_path(path)
    return RepoFile(where, name, path)


# ------------------------------------------------------------------ any other address


def _ordinary(url: str) -> str:
    """The URL as it was given, without what is no part of an address."""
    if not URL_RE.match(url):
        raise BadAddress(
            "this is not a URL: a scheme, ':' and no space; for a repository, give the path and branch too"
        )
    if not _is_web(url):
        return url
    parts = _split(url)
    if parts is None or not parts.hostname:
        raise BadAddress("this URL has no host, or something other than a number for its port")
    _refuse_user(url)
    page, _, part = url.partition("#")
    page, question, query = page.partition("?")
    kept = [p for p in query.split("&") if not CLICK_PARAMETER_RE.match(p.partition("=")[0])]
    if question and (query == "" or any(kept)):
        page = f"{page}?{'&'.join(kept)}"
    # Some sites keep their pages after the `#`; a browser adds what was highlighted there.
    part = part.partition(":~:")[0]
    return f"{page}#{part}" if "/" in part or part.startswith("!") else page


def _is_web(url: str) -> bool:
    return url.partition(":")[0].lower() in ("http", "https")


def _user_in(url: str) -> str:
    """What stands before the `@` of the host: a user name, and a password after a `:`."""
    return re.split(r"[/?#]", url.partition("://")[2], maxsplit=1)[0].rpartition("@")[0]


def _refuse_user(url: str) -> None:
    if _is_web(url) and _user_in(url):
        raise BadAddress("the address of a page has a user name in it: give it without")


def _refuse_secrets(url: str) -> None:
    """Refuse a password, a signature or a token in any URL, one in another URL inside it too."""
    if ":" in _user_in(url):
        raise BadAddress("the address has a password in it: give it without, and change the password if it was real")
    for parameter in re.split(r"[?&;#]", f"{url}#{unquote(url)}")[1:]:
        name, equals, _ = parameter.partition("=")
        name = unquote(name).lstrip("/!").lower()
        if equals and re.sub(r"[-_]", "", name) in SECRETS:
            raise BadAddress(f"the address has a signature or a token in it ({name}): give the plain address")


# ------------------------------------------------------------------ files on this machine


def _stored_here(written: str, root: Path) -> Stored:
    """A file in this repository: its path as git has it, however it was written."""
    if "://" in written:
        raise BadAddress("only a path stands in backticks: give a URL without them")
    _check_name(written, "path")
    path = posixpath.normpath(written)
    file = root / path
    if posixpath.isabs(path) or path.split("/")[0] == ".." or not _within(file, root):
        raise BadAddress(f"`{written}` leads out of this repository: give a file in another one as a file:// URI")
    if not is_file(file):
        raise BadAddress(f"there is no file `{written}` in this repository")
    return _stored_file(file, None, root)


def file_named(given: str, root: Path) -> Path | None:
    """The file on this machine that an address names as a report gives it, when there is one."""
    m = GIVEN_RE.match(given)
    if path := PATH_NAME_RE.match(given):
        file = root / path[1]
    elif m is not None and m["path"] is None and m["url"].lower().startswith("file:"):
        try:
            named = _file_of_uri(m["url"])
        except BadAddress:
            return None
        if named is None:
            return None
        file = named
    else:
        return None
    return file if is_file(file) else None


def _file_of_uri(uri: str) -> Path | None:
    """The path that a file:// URI has, or None when it is of another machine."""
    parts = _split(uri)
    if parts is None or parts.query or parts.fragment or not parts.path.startswith("/"):
        raise BadAddress("write a file:// URI with the whole path, its '#', '?', '%' and spaces percent-encoded")
    if parts.hostname not in (None, "localhost"):
        return None
    return Path(os.fsdecode(unquote_to_bytes(parts.path)))


def _stored_on_this_machine(uri: str, said: Branch | None, root: Path) -> Stored:
    file = _file_of_uri(uri)
    if file is None or not is_file(file):
        return _no_address(file or Path(unquote(uri)), "there is no such file on this machine")
    return _stored_file(file, said, root)


def _stored_file(file: Path, said: Branch | None, root: Path) -> Stored:
    file = file.resolve()
    clone = gitutil.toplevel(file.parent)
    if clone is not None and clone != root.resolve():
        return _from_clone(file, clone, said)
    if not _within(file, root):
        return _no_address(file, "git finds no repository around it")
    if said is not None:
        raise BadAddress("a file in this repository has no branch: it is compared as it is in the checkout")
    path = gitutil.name_in_git(root, file.relative_to(root.resolve()).as_posix())
    _check_path(path)
    return Stored(f"`{path}`")


def _from_clone(file: Path, clone: Path, said: Branch | None) -> Stored:
    """The address of a file in a clone, from the clone's settings and what it last saw of its remote."""
    remote = gitutil.remote(clone)
    where = repository(remote.url) if remote is not None else None
    if remote is None or where is None:
        return _no_address(file, "its repository has no remote that a teammate could use")
    path = gitutil.name_in_git(clone, file.relative_to(clone).as_posix())
    _check_path(path)
    default = gitutil.default_branch(clone, remote.name)
    said_default = said is not None and said.default
    branch = said.name if said is not None else gitutil.remote_branch(clone, remote.name)
    if branch is None:  # the default one was said, without its name, or the clone is on no branch
        branch = default
        if said is None and (default is None or not gitutil.as_on_remote(clone, remote.name, default, path)):
            raise BadAddress(
                "the clone is on no branch, and nothing shows that the file is as on the default one: "
                "say the branch after the URI, ' · branch `<name>`'"
            )
    marks: list[str] = []
    if branch is not None:
        _check_branch(branch)
        if not gitutil.as_on_remote(clone, remote.name, branch, path):
            marks.append(NOT_ON_REMOTE)
    if default is None and (said is None or branch is None):
        marks.append(DEFAULT_UNKNOWN)
    if branch == default and not said_default:
        marks.append(f"default branch taken to be `{default}`")
    return Stored(RepoFile(where, None if said_default or branch == default else branch, path).stored(), tuple(marks))


def _no_address(file: Path, reason: str) -> Stored:
    name = " ".join(UNWRITABLE_RE.sub("?", file.name).replace("·", "?").split())
    return Stored(f"{NONE}the file {name}", reason=reason)


def is_there(file: Path) -> bool:
    """Whether a file is there, also when the system does not let the writer see it."""
    try:
        return stat.S_ISREG(file.stat().st_mode)
    except (FileNotFoundError, NotADirectoryError, ValueError):
        return False
    except OSError as ex:
        return ex.errno != errno.ENAMETOOLONG


def is_file(file: Path) -> bool:
    try:
        return file.is_file()
    except (OSError, ValueError):  # a name too long for the file system, or one it cannot hold
        return False


def _within(file: Path, root: Path) -> bool:
    resolved, top = gitutil.real_path(file), gitutil.real_path(root)
    return top == resolved or top in resolved.parents


# ------------------------------------------------------------------ a stored address, read and compared


def file_at(address: str, root: Path) -> Path | None:
    """Where a stored address says a file of this repository is, whether there is one or not. None for any
    other address, and for one that leads out of the repository."""
    path = PATH_NAME_RE.match(address)
    if path is None or not as_stored(address):
        return None
    file = root / path[1]
    return file if _within(file, root) else None


def path_here(address: str, root: Path) -> str | None:
    """The path in this repository of a file that a stored address names by the repository's URL."""
    file = read(address)
    remote = gitutil.remote(root) if file is not None else None
    ours = repository(remote.url) if remote is not None else None
    if file is None or ours is None or file.key() != file._replace(repository=ours).key():
        return None
    return file.path


def read(address: str) -> RepoFile | None:
    """The parts of the address of a file in another repository, or None for any other address. A
    link that somebody wrote into an idea by hand is read too, its first part as the branch."""
    try:
        return _parts(address)
    except ValueError:
        return None


def _parts(address: str) -> RepoFile | None:
    if address.lower().startswith(GIT):
        return _read_git(address)
    link = _link(address)
    return link.as_stored() if link is not None else None


def as_stored(address: str) -> bool:
    """Whether the writer would store it as it is: read, and written again, it is the same text."""
    if address.startswith((NONE, "file:")):
        return True  # the migration leaves a `file://` URI, because nobody is there to say what it should be
    if m := PATH_NAME_RE.match(address):
        return posixpath.normpath(m[1]) == m[1] and m[1].split("/")[0] not in ("", ".", "..")
    try:
        if not address.startswith(GIT):
            _refuse_secrets(address)
        file = _parts(address)
        return address == (file.stored() if file is not None else _ordinary(address))
    except BadAddress:
        return False


def key(address: str) -> tuple[str, ...] | None:
    """What two addresses are compared by: they are the same when their keys are. None for one that
    is never the same as another."""
    if address.startswith(NONE) or address.lower().startswith("file:"):
        return None
    if m := PATH_NAME_RE.match(address):
        return ("path", _composed(m[1]))
    file = read(address)
    return file.key() if file is not None else ("url", _normal(address))


def same(one: str, other: str) -> bool:
    return key(one) is not None and key(one) == key(other)


def _normal(url: str) -> str:
    """The URL with what RFC 3986 calls the same written one way, and letters such as `ü` encoded."""
    scheme, _, rest = url.partition(":")
    scheme = scheme.lower()
    if not rest.startswith("//"):
        return f"{scheme}:{_one_encoding(rest)}"
    authority, tail = re.split(r"(?=[/?#]|$)", rest[2:], maxsplit=1)
    user, at, server = authority.rpartition("@")
    server = re.sub(rf":{DEFAULT_PORTS.get(scheme, '')}$", "", server.lower())
    if not tail.startswith("/"):
        tail = f"/{tail}"
    return f"{scheme}://{_one_encoding(user)}{at}{server}{_one_encoding(tail)}"


def _one_encoding(text: str) -> str:
    def one(m: re.Match[str]) -> str:
        character = chr(int(m[0][1:], 16))
        return character if UNRESERVED_RE.match(character) else m[0].upper()

    return ESCAPE_RE.sub(one, "".join(c if c.isascii() else quote(c, errors="surrogatepass") for c in text))


# ------------------------------------------------------------------ parts of an address


def _split(url: str) -> SplitResult | None:
    """The URL's parts, or None when it is no URL."""
    if not URL_RE.match(url):
        return None
    try:
        parts = urlsplit(url)
        _ = parts.port  # raises for one that is no number
    except ValueError:
        return None
    return parts


def _host_of(url: str) -> str | None:
    return urlsplit(url).hostname


def _server(parts: SplitResult) -> str:
    """Host and port, the port only when it is not the scheme's own."""
    host = f"[{parts.hostname}]" if ":" in (parts.hostname or "") else parts.hostname
    port = "" if parts.port in (None, DEFAULT_PORTS.get(parts.scheme)) else f":{parts.port}"
    return f"{host}{port}"


def _without_git(path: str) -> str:
    path = path.rstrip("/")
    return path.removesuffix(".git")


def _composed(name: str) -> str:
    return unicodedata.normalize("NFC", name)


def _decoded(text: str) -> str:
    try:
        return unquote(text, errors="strict")
    except UnicodeDecodeError:
        raise BadAddress("a percent-encoded part of the address is not UTF-8") from None


def _encoded(name: str, *, slash: bool = False, at: bool = False) -> str:
    """The name with what would end it early percent-encoded; every other letter stays."""
    text = ENCODED_RE.sub(lambda m: quote(m[0], safe=""), name)
    text = text.replace("/", "%2F") if slash else text
    return text.replace("@", "%40") if at else text


def _check_branch(name: str) -> None:
    if name == HEAD:
        raise BadAddress(f"a branch called {HEAD} cannot be told from the default one")
    if name.startswith(gitutil.HEADS):
        raise BadAddress(f"say the branch without the {gitutil.HEADS} in front")
    if NO_BRANCH_RE.search(name):
        raise BadAddress("git allows no branch with such a name")
    _check_name(name, "branch")


def _check_path(path: str) -> None:
    if "://" in path:
        raise BadAddress("give the repository's URL first, and the path of the file in it after that")
    if any(part in ("", ".", "..", ".git") for part in path.split("/")):
        raise BadAddress(f"`{path}` is not the path of a file from the root of its repository")
    _check_name(path, "path")


def _check_name(name: str, what: str) -> None:
    if UNWRITABLE_RE.search(name):
        raise BadAddress(f"a {what} with a backtick, a line break or a character that is not UTF-8 cannot be written")
