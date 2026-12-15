"""Digests of idea files as the writer last wrote or adopted them, and outside-change detection."""

import fcntl
import hashlib
import json
import os
from pathlib import Path

from . import gitutil
from .index import atomic_write


def _path(state_dir):
    return Path(state_dir) / "digests.json"


def load(state_dir):
    p = _path(state_dir)
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _key(path):
    return str(Path(path).resolve())


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def record(state_dir, repo_root, paths, removed=()):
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

    def __init__(self, state_dir, repo_root, ideas_dir):
        self.stored = load(state_dir)
        self.root = repo_root
        self.ideas_dir = Path(ideas_dir).resolve()
        self._head = None

    def head(self):
        if self._head is None:
            self._head = {}
            if self.root is not None:
                try:
                    rel = self.ideas_dir.relative_to(self.root)
                except ValueError:
                    rel = None
                if rel is not None:
                    self._head = gitutil.head_blobs(self.root, rel)
        return self._head

    def changed(self, path):
        path = Path(path).resolve()
        if not path.is_file():
            return False
        data = path.read_bytes()
        if self.stored.get(str(path)) == sha256(data):
            return False
        if self.root is not None:
            try:
                rel = str(path.relative_to(self.root))
            except ValueError:
                rel = None
            if rel is not None and self.head().get(rel) == gitutil.blob_sha(data):
                return False
        return True


def changed_outside(state_dir, repo_root, path, ideas_dir=None):
    return OutsideChecker(state_dir, repo_root, ideas_dir or Path(path).parent).changed(path)
