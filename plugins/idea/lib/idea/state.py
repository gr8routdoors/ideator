"""The active idea, per user per repository (keyed by the ideas folder's absolute path)."""

import fcntl
import json
from pathlib import Path

from .frontmatter import SchemaError, read_header
from .index import atomic_write, find


def _key(ideas_dir):
    return str(Path(ideas_dir).resolve())


def _read(state_dir):
    try:
        return json.loads((Path(state_dir) / "active.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _write(state_dir, data):
    atomic_write(Path(state_dir) / "active.json", json.dumps(data, indent=1, sort_keys=True) + "\n")


def _locked(state_dir):
    Path(state_dir).mkdir(parents=True, exist_ok=True)
    f = open(Path(state_dir) / "active.lock", "a")
    fcntl.flock(f, fcntl.LOCK_EX)
    return f


def set_active(state_dir, ideas_dir, idea_id):
    with _locked(state_dir):
        d = _read(state_dir)
        if idea_id is None:
            d.pop(_key(ideas_dir), None)
        else:
            d[_key(ideas_dir)] = idea_id
        _write(state_dir, d)


def get_active(state_dir, ideas_dir):
    """(idea ID, title, path) of the selected idea, or None. A closed or missing one is cleared."""
    idea_id = _read(state_dir).get(_key(ideas_dir))
    if not idea_id:
        return None
    p = find(ideas_dir, idea_id)
    header = None
    if p is not None:
        try:
            header, _ = read_header(p.read_text(encoding="utf-8"))
        except (SchemaError, OSError, UnicodeDecodeError):
            header = None
    if header is None or header["status"] != "active":
        if header is not None or p is None:
            with _locked(state_dir):
                d = _read(state_dir)
                if d.get(_key(ideas_dir)) == idea_id:
                    d.pop(_key(ideas_dir))
                    _write(state_dir, d)
        return None
    return idea_id, header["title"], p
