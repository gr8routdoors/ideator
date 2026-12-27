"""Active ideas and the stalled ranking (idea-plugin.md, "Stalled ranking")."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import TYPE_CHECKING, Any

from . import clock, digests, flaws, gitutil, index, merged, review, state
from .check import check_idea
from .document import Idea

if TYPE_CHECKING:
    from .store import Reader, Store


def _summary(
    store: Store, idea: Idea, path: Path, reader: Reader, others: Iterable[str] = (), now: str | None = None
) -> dict[str, Any]:
    problems = check_idea(idea, reader)
    open_flaws = open_flaw_items(idea, reader, others)
    text: str | None
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        text = None
    rec: dict[str, Any] = review.summary(store, idea.id, text, now) or {
        "open_findings": [],
        "uncovered": False,
        "check": None,
        "lost": False,
    }
    return {
        "id": idea.id,
        "title": idea.title,
        "path": store.rel(path),
        "last_progress": idea.header["last_progress"],
        "open_questions": sum(1 for q in idea.sections["Q"] if idea.is_standing(q.id)),
        "open_risks": sum(1 for rk in idea.sections["RK"] if idea.is_standing(rk.id) and idea.risk_state(rk) == "open"),
        "warnings": sum(1 for p in problems if p.severity == "warning"),
        "movements": idea.header["movements"],
        "thrash": idea.thrash(),
        "open_findings": len(rec["open_findings"]),
        "open_flaws": len(open_flaws),
        "migrated": idea.migrated,
        "uncovered": rec["uncovered"],
        "check": rec["check"],
        # for session start: finding numbers, open Flaws with their types, a lost check
        "finding_ids": rec["open_findings"],
        "flaws": open_flaws,
        "lost_check": rec["lost"],
    }


def open_flaw_items(idea: Idea, reader: Reader, others: Iterable[str] = ()) -> list[dict[str, Any]]:
    """The open Flaws on an idea ("Hooks and status"): for an idea not yet migrated, its legacy
    conflicts; then its own open Flaws and the open contradictions of other active ideas that
    target it. `others` names the ideas whose links into it count."""
    others = list(others)
    load = reader.load
    return flaws.legacy_listed(idea, load, others) + flaws.listed(flaws.open_on(idea, load, others), idea)


def unmigrated(loaded: Iterable[tuple[str, Path, Idea | None]], reader: Reader) -> dict[str, Any]:
    """The ideas of every status not yet migrated, and release 2's open conflicts among them
    (a pair counted once), with the ideas that hold one, for session start."""
    ideas: list[str] = []
    pairs: set[frozenset[tuple[str, str]]] = set()
    holding: list[str] = []
    for idea_id, _p, idea in loaded:
        if idea is None or idea.migrated:
            continue
        ideas.append(idea_id)
        if idea.status not in ("active", "resolved"):
            continue
        found = [frozenset(p) for p in idea.legacy_pairs(reader.load) if _one_active(p, reader)]
        if found and idea_id not in holding:
            holding.append(idea_id)
        pairs.update(found)
    return {"ideas": ideas, "contradictions": len(pairs), "in": holding}


def _one_active(pair: tuple[tuple[str, str], tuple[str, str]], reader: Reader) -> bool:
    for idea_id, _e in pair:
        idea = reader.load(idea_id)
        if idea is not None and idea.status == "active":
            return True
    return False


def signals(store: Store, idea: Idea, mentioned: set[str] | None, today: str | None = None) -> list[str]:
    """The stalled signals an active idea trips."""
    today = today or clock.today()
    h = idea.header
    out: list[str] = []
    if store.root is not None and mentioned is not None and h["update_count"] >= 3:
        landed = idea.id in mentioned
        for v in h["resolves_into"]:
            if ("/" in v or v.endswith(".md")) and (store.root / v).exists():
                landed = True
        if not landed:
            out.append("nothing landed")
    if h["update_count"] == 0 and h["opened"] < today:
        out.append("never recorded")
    if h["reports_since_progress"] >= 3:
        out.append("questions frozen")
    return out


def mentioned_ids(store: Store) -> set[str] | None:
    if store.root is None:
        return None
    rel: str | None
    try:
        rel = str(Path(store.ideas_dir).resolve().relative_to(store.root))
    except ValueError:
        rel = None
    return gitutil.grep_idea_ids(store.root, rel)


def status(store: Store) -> dict[str, Any]:
    reader = store.reader()
    checker = digests.OutsideChecker(store.state_dir, store.root, store.ideas_dir)
    ideas: list[dict[str, Any]] = []
    stalled: list[dict[str, Any]] = []
    outside: list[str] = []
    mentioned: set[str] | None = None
    files = index.idea_files(store.ideas_dir)
    loaded: list[tuple[str, Path, Idea | None]] = []
    for idea_id, path in files:
        if checker.changed(path):
            outside.append(idea_id)
        loaded.append((idea_id, path, reader.load(idea_id)))
    # Open Flaws and legacy conflicts: links in active and resolved ideas count, read from the ideas loaded here.
    into: dict[str, list[str]] = {}
    for i, _p, idea in loaded:
        if idea is not None and idea.status in ("active", "resolved"):
            for e in idea.entries():
                for link in e.links("contradicts") + e.links("targets"):
                    for r in link.refs:
                        if r.idea and r.idea != i:
                            into.setdefault(r.idea, []).append(i)
    now = clock.now()
    for idea_id, path, idea in loaded:
        if idea is None or idea.status != "active":
            continue
        s = _summary(store, idea, path, reader, sorted(set(into.get(idea_id, []))), now)
        ideas.append(s)
        if idea.header["update_count"] >= 3 and mentioned is None:
            mentioned = mentioned_ids(store)
        sig = signals(store, idea, mentioned)
        if sig:
            stalled.append(dict(s, signals=sig, reports_since_progress=idea.header["reports_since_progress"]))
    stalled.sort(key=lambda x: (-len(x["signals"]), -x["reports_since_progress"]))
    sel = state.get_active(store.state_dir, store.ideas_dir)
    from .staging import summaries

    old = unmigrated(loaded, reader)
    return {
        "ok": True,
        "ideas": ideas,
        "stalled": stalled,
        "outside": outside,
        "selected": sel[0] if sel else None,
        "index_differs": bool(files) and index.differs(store.ideas_dir),
        "imports": summaries(store),
        # The migration is a write, so it ends the quick undo of an earlier merge.
        "undo": [merge for merge in merged.undoable(store) if merge["id"] not in old["ideas"]],
        "unmigrated": old,
    }
