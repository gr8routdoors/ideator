"""What the writer keeps for each user of each repository (keyed by the ideas folder's absolute path): the
active idea, and the changed sources that the person has been told of."""

from __future__ import annotations

import fcntl
import json
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from typing import Any, cast

from .frontmatter import SchemaError, read_header
from .index import PathLike, atomic_write, find

ACTIVE = "active.json"
TOLD = "told-sources.json"


def _key(ideas_dir: PathLike) -> str:
    return str(Path(ideas_dir).resolve())


def _read(state_dir: PathLike, name: str = ACTIVE) -> dict[str, Any]:
    try:
        return _as_dict(json.loads((Path(state_dir) / name).read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return {}


def _as_dict(value: Any) -> dict[str, Any]:
    """What a file holds there, or nothing when it is damaged."""
    return cast("dict[str, Any]", value) if isinstance(value, dict) else {}


def _write(state_dir: PathLike, data: dict[str, Any], name: str = ACTIVE) -> None:
    atomic_write(Path(state_dir) / name, json.dumps(data, indent=1, sort_keys=True) + "\n")


@contextmanager
def _locked(state_dir: PathLike) -> Generator[None, None, None]:
    Path(state_dir).mkdir(parents=True, exist_ok=True)
    with open(Path(state_dir) / "active.lock", "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def set_active(state_dir: PathLike, ideas_dir: PathLike, idea_id: str | None) -> None:
    with _locked(state_dir):
        d = _read(state_dir)
        if idea_id is None:
            d.pop(_key(ideas_dir), None)
        else:
            d[_key(ideas_dir)] = idea_id
        _write(state_dir, d)


def clear_if(state_dir: PathLike, ideas_dir: PathLike, idea_id: str) -> None:
    """Select no idea, when the selected idea is `idea_id` (a quick undo removed it)."""
    with _locked(state_dir):
        d = _read(state_dir)
        if d.get(_key(ideas_dir)) == idea_id:
            d.pop(_key(ideas_dir))
            _write(state_dir, d)


def get_active(state_dir: PathLike, ideas_dir: PathLike) -> tuple[str, str, Path] | None:
    """(idea ID, title, path) of the selected idea, or None. A closed or missing one is cleared."""
    idea_id: Any = _read(state_dir).get(_key(ideas_dir))
    if not idea_id:
        return None
    p = find(ideas_dir, idea_id)
    header: dict[str, Any] | None = None
    if p is not None:
        try:
            header, _ = read_header(p.read_text(encoding="utf-8"))
        except (SchemaError, OSError, UnicodeDecodeError):
            header = None
    if header is None or p is None or header["status"] != "active":
        if header is not None or p is None:
            with _locked(state_dir):
                d = _read(state_dir)
                if d.get(_key(ideas_dir)) == idea_id:
                    d.pop(_key(ideas_dir))
                    _write(state_dir, d)
        return None
    return idea_id, header["title"], p


def told(state_dir: PathLike, ideas_dir: PathLike, idea_id: str) -> dict[str, list[str]]:
    """{a passage that an entry of the idea rests on: what it was when the person was told that it changed}."""
    return _as_dict(_as_dict(_read(state_dir, TOLD).get(_key(ideas_dir))).get(idea_id))


def set_told(state_dir: PathLike, ideas_dir: PathLike, idea_id: str, passages: dict[str, list[str]]) -> None:
    with _locked(state_dir):
        d = _read(state_dir, TOLD)
        ideas = _as_dict(d.get(_key(ideas_dir)))
        ideas.pop(idea_id, None)
        if passages:
            ideas[idea_id] = passages
        d[_key(ideas_dir)] = ideas
        if not ideas:
            del d[_key(ideas_dir)]
        _write(state_dir, d, TOLD)
