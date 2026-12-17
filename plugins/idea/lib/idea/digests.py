"""Digests of idea files as the writer last wrote or adopted them, and outside-change detection."""

from __future__ import annotations

import fcntl
import hashlib
import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any, cast

from . import gitutil
from .index import PathLike, atomic_write


def _path(state_dir: PathLike) -> Path:
    return Path(state_dir) / "digests.json"


def load(state_dir: PathLike) -> dict[str, Any]:
    p = _path(state_dir)
    try:
        return cast("dict[str, Any]", json.loads(p.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return {}


def _key(path: PathLike) -> str:
    return str(Path(path).resolve())


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def record(
    state_dir: PathLike, repo_root: PathLike | None, paths: Iterable[PathLike], removed: Iterable[PathLike] = ()
) -> None:
    """Store the digest of each path (and forget removed ones), under the state lock."""
    Path(state_dir).mkdir(parents=True, exist_ok=True)
    with open(Path(state_dir) / "digests.lock", "a") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        d = load(state_dir)
        for p in removed:
            d.pop(_key(p), None)
        for p in paths:
            d[_key(p)] = sha256(Path(p).read_bytes())
        atomic_write(_path(state_dir), json.dumps(d, indent=1, sort_keys=True) + "\n")


class OutsideChecker:
    """Reports files changed outside the writer: matching neither the stored hash nor HEAD."""

    def __init__(self, state_dir: PathLike, repo_root: PathLike | None, ideas_dir: PathLike) -> None:
        self.stored = load(state_dir)
        self.root = repo_root
        self.ideas_dir = Path(ideas_dir).resolve()
        self._head: dict[str, str] | None = None

    def head(self) -> dict[str, str]:
        if self._head is None:
            self._head = {}
            if self.root is not None:
                rel: Path | None
                try:
                    rel = self.ideas_dir.relative_to(self.root)
                except ValueError:
                    rel = None
                if rel is not None:
                    self._head = gitutil.head_blobs(self.root, rel)
        return self._head

    def changed(self, path: PathLike) -> bool:
        target = Path(path).resolve()
        if not target.is_file():
            return False
        data = target.read_bytes()
        if self.stored.get(str(target)) == sha256(data):
            return False
        if self.root is not None:
            rel_str: str | None
            try:
                rel_str = str(target.relative_to(self.root))
            except ValueError:
                rel_str = None
            if rel_str is not None and self.head().get(rel_str) == gitutil.blob_sha(data):
                return False
        return True


def changed_outside(
    state_dir: PathLike, repo_root: PathLike | None, path: PathLike, ideas_dir: PathLike | None = None
) -> bool:
    return OutsideChecker(state_dir, repo_root, ideas_dir or Path(path).parent).changed(path)
