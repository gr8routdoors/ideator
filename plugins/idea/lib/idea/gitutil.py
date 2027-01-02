"""Small git helpers. Every call tolerates a missing git or a folder outside a repository, and
none reaches the network."""

from __future__ import annotations

import hashlib
import os
import subprocess
from pathlib import Path
from typing import NamedTuple

# A partial clone fetches what it lacks when it is asked for it. No protocol is allowed, so it cannot.
OFFLINE = {"GIT_ALLOW_PROTOCOL": "none", "GIT_NO_LAZY_FETCH": "1", "GIT_TERMINAL_PROMPT": "0"}
# Git sets these for what it starts, a hook for example, and then they win over the folder it is asked about.
ABOUT_ANOTHER_REPOSITORY = frozenset(
    [
        *("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE", "GIT_PREFIX", "GIT_NAMESPACE"),
        *("GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES"),
    ]
)
HEADS = "refs/heads/"


def _git(cwd: str | Path, *args: str) -> subprocess.CompletedProcess[str] | None:
    env = {name: value for name, value in os.environ.items() if name not in ABOUT_ANOTHER_REPOSITORY}
    try:
        return subprocess.run(
            ["git", "-C", str(cwd), *args],
            capture_output=True,
            encoding="utf-8",
            errors="surrogateescape",
            check=False,
            env={**env, **OFFLINE},
        )
    except OSError:
        return None


def _answer(cwd: str | Path, *args: str) -> str | None:
    """What git prints, without its last line end; None when it fails or prints nothing."""
    r = _git(cwd, *args)
    if r is None or r.returncode != 0:
        return None
    return r.stdout.rstrip("\n") or None


def toplevel(path: str | Path) -> Path | None:
    """The git top level of `path`, or of its nearest existing parent; None outside git."""
    p = Path(path)
    while not p.exists():
        if p.parent == p:
            return None
        p = p.parent
    top = _answer(p, "rev-parse", "--show-toplevel")
    return Path(top).resolve() if top is not None else None


def head_blobs(root: str | Path, rel_dir: str | Path) -> dict[str, str]:
    """{relative path: blob sha} for files committed at HEAD under rel_dir."""
    r = _git(root, "ls-tree", "-r", "-z", "HEAD", "--", str(rel_dir) or ".")
    if r is None or r.returncode != 0:
        return {}
    out: dict[str, str] = {}
    for rec in r.stdout.split("\0"):
        if not rec:
            continue
        meta, _, path = rec.partition("\t")
        parts = meta.split()
        if len(parts) == 3 and parts[1] == "blob":
            out[path] = parts[2]
    return out


def blob_sha(data: bytes) -> str:
    """What `git hash-object` gives for this content (no filters)."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def grep_idea_ids(root: str | Path, exclude_rel: str | Path | None) -> set[str]:
    """IDs mentioned in tracked files outside the ideas folder (one `git grep`)."""
    args = ["grep", "-h", "-o", "-E", "IDEA-[0-9]{3,}", "--", "."]
    if exclude_rel:
        args.append(f":(exclude){exclude_rel}")
    r = _git(root, *args)
    if r is None or r.returncode not in (0, 1):
        return set()
    return set(r.stdout.split())


# ------------------------------------------------------------------ a clone, as it is on this machine


class Remote(NamedTuple):
    name: str
    url: str  # as the clone's settings have it; it can hold a password


def remote(root: str | Path) -> Remote | None:
    """`origin`, or the only remote there is. `git remote get-url` is not used: it fills in the
    person's private `insteadOf` settings, sometimes with a token in them."""
    settings = _answer(root, "config", "--null", "--get-regexp", r"^remote\..*\.url$") or ""
    urls: dict[str, str] = {}
    for setting in settings.split("\0"):
        key, _, url = setting.partition("\n")
        if url:
            urls.setdefault(key[len("remote.") : -len(".url")], url)
    if "origin" in urls:
        return Remote("origin", urls["origin"])
    return Remote(*next(iter(urls.items()))) if len(urls) == 1 else None


def remote_branch(root: str | Path, remote_name: str) -> str | None:
    """The branch of the remote that the clone's branch follows, or the one with the clone's own
    branch name; None when the clone is on no branch."""
    head = _answer(root, "symbolic-ref", "--quiet", "HEAD")
    if head is None or not head.startswith(HEADS):
        return None
    local = head[len(HEADS) :]
    followed = _answer(root, "config", "--get", f"branch.{local}.merge") or ""
    if _answer(root, "config", "--get", f"branch.{local}.remote") == remote_name and followed.startswith(HEADS):
        return followed[len(HEADS) :]
    return local


def default_branch(root: str | Path, remote_name: str) -> str | None:
    """The remote's default branch as the clone noted it when it was made; None when it did not."""
    prefix = f"refs/remotes/{remote_name}/"
    head = _answer(root, "symbolic-ref", "--quiet", f"{prefix}HEAD")
    return head[len(prefix) :] if head is not None and head.startswith(prefix) else None


def as_on_remote(root: str | Path, remote_name: str, branch: str, path: str) -> bool:
    """Whether the file is as on that branch, as the clone last saw it on the remote."""
    theirs = _answer(root, "rev-parse", "--verify", "--quiet", f"refs/remotes/{remote_name}/{branch}:{path}")
    return theirs is not None and theirs == _answer(root, "hash-object", "--", path)


def name_in_git(root: str | Path, path: str) -> str:
    """The path in git's letter case, which a file system that ignores case does not tell."""
    listed = _answer(root, "ls-files", "-z", "--", f":(icase,literal){path}") or ""
    names = [n for n in listed.split("\0") if n]
    if path in names:
        return path
    file = Path(root, path)
    same = [n for n in names if Path(root, n).exists() and Path(root, n).samefile(file)]
    return same[0] if len(same) == 1 else path


def is_tracked(root: Path, file: Path) -> bool:
    """Whether the repository at `root` tracks this file: the one that a symbolic link leads to, not the link.
    A file of another repository inside it is not tracked."""
    real, top = real_path(file), real_path(root)
    return top in real.parents and _answer(top, "ls-files", "--", f":(literal){real.relative_to(top)}") is not None


def real_path(path: Path) -> Path:
    """The path without symbolic links. `Path.resolve` raises for a link that leads to itself, before Python 3.13."""
    return Path(os.path.realpath(path))


def ensure_ignored(ideas_dir: str | Path, line: str) -> None:
    """Append `line` to the ideas folder's .gitignore when it is missing."""
    gi = Path(ideas_dir) / ".gitignore"
    gi.parent.mkdir(parents=True, exist_ok=True)
    text = gi.read_text(encoding="utf-8") if gi.exists() else ""
    if line in text.splitlines():
        return
    if text and not text.endswith("\n"):
        text += "\n"
    gi.write_text(text + line + "\n", encoding="utf-8")
