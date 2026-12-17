"""Small git helpers. Every call tolerates a missing git or a folder outside a repository."""

from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path


def _git(cwd: str | Path, *args: str) -> subprocess.CompletedProcess[str] | None:
    try:
        p = subprocess.run(["git", "-C", str(cwd), *list(args)], capture_output=True, text=True, check=False)
    except OSError:
        return None
    return p


def toplevel(path: str | Path) -> Path | None:
    """The git top level of `path`, or of its nearest existing parent; None outside git."""
    p = Path(path)
    while not p.exists():
        if p.parent == p:
            return None
        p = p.parent
    r = _git(p, "rev-parse", "--show-toplevel")
    if r is None or r.returncode != 0:
        return None
    return Path(r.stdout.strip()).resolve()


def head_blobs(root: str | Path, rel_dir: str | Path) -> dict[str, str]:
    """{relative path: blob sha} for files committed at HEAD under rel_dir."""
    r = _git(root, "ls-tree", "-r", "-z", "HEAD", "--", str(rel_dir) if str(rel_dir) else ".")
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
