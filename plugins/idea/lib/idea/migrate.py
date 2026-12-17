"""Migrating release 2's contradictions (idea-hostile-review.md, "Migrating release 2's
contradictions").

Every writing command migrates the folder first, inside its own `store.writing()` session and
under its lock: each idea not yet migrated, of any status, gains `## Flaws` and `### Fixed`,
and each legacy conflict (a pair of standing entries joined by a `contradicts` link, each side
in an active or resolved idea, at least one active) becomes one open contradiction Flaw.

Which idea receives a pair: the one idea of a pair within it; across two ideas, the active
side; when both are active, the side that carries the link, and when both carry one, the
lower-numbered idea. An idea changed outside the writer, or one that does not parse, is not
migrated, and a pair that goes into it waits for it.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import TYPE_CHECKING, Any, NamedTuple, cast

from . import clock, digests, index
from .document import Entry, Idea, Link, Node, Provenance, Ref, SchemaError, idea_number, parse

if TYPE_CHECKING:
    from .store import Session, Store

REVIEWER = "release 2 contradicts link"
FOLLOWED = ("active", "resolved")
_MIGRATED_RE = re.compile(r"^## Flaws$", re.MULTILINE)

# Where a `contradicts` link line is: (idea number, entry's place in the file, link, ref).
Place = tuple[int, int, int, int]


class Migration:
    """What migrating the folder did, for a command's result: the ideas that gained Flaws,
    and those that could not be migrated, with why."""

    def __init__(self) -> None:
        self.migrated: list[dict[str, Any]] = []
        self.not_migrated: list[dict[str, str]] = []
        self.done: list[str] = []  # every idea migrated, with Flaws or without

    def add(self, other: Migration) -> None:
        self.migrated += other.migrated
        self.done += other.done
        self.not_migrated = [x for x in self.not_migrated if x["id"] not in set(other.done)]
        self.not_migrated += [x for x in other.not_migrated if x not in self.not_migrated]

    def fields(self) -> dict[str, Any]:
        """`migrated` and `not_migrated`, each when not empty."""
        out: dict[str, Any] = {}
        if self.migrated:
            out["migrated"] = self.migrated
        if self.not_migrated:
            out["not_migrated"] = self.not_migrated
        return out


class Side(NamedTuple):
    """One side of a legacy conflict: the entry, followed forward, and the first `contradicts`
    link line it carries to the other side (None when it carries none)."""

    node: Node
    link: Place | None


class Pair:
    """An unordered pair of entries joined by `contradicts`, with the links each side carries."""

    def __init__(self, a: Node, b: Node) -> None:
        self.links: dict[Node, Place] = {}
        self.nodes = (a, b)

    def carry(self, node: Node, place: Place) -> None:
        if node not in self.links or place < self.links[node]:
            self.links[node] = place

    def sides(self) -> list[Side]:
        return [Side(n, self.links.get(n)) for n in self.nodes]


def migrate_folder(s: Session, trusted: tuple[str, ...] = ()) -> Migration:
    """Migrate every idea of the folder not yet migrated, in number order, saving each, the
    index and the digests at once. `trusted` names ideas the outside-change check passes (the
    idea `adopt` just adopted)."""
    store = s.store
    result = Migration()
    pending, every = _read_folder(s, result, trusted)
    if not pending:
        return result
    pairs = _legacy_pairs(every)
    received: dict[str, list[tuple[tuple[int, Place], Side, Side]]] = {}
    for pair in pairs.values():
        home = _receiving_idea(pair, every)
        if home in pending:
            first, second = _ordered(pair, home)
            key = (0 if any(n[0] == home for n in pair.links) else 1, _first_link(pair, home))
            received.setdefault(home, []).append((key, first, second))
    today = clock.today()
    moved: dict[str, tuple[str, str]] = {}
    for idea_id, (idea, path) in pending.items():
        flaws = [_new_flaw(idea, first, second, today) for _key, first, second in sorted(received.get(idea_id, []))]
        idea.migrated = True
        idea.header["updated"] = today
        before = _digest(path)
        s.save(idea, path)
        moved[idea_id] = (before, _digest(path))
        result.done.append(idea_id)
        if flaws:
            result.migrated.append({"id": idea_id, "flaws": flaws})
    index.write(store.ideas_dir)
    digests.record(store.state_dir, s.written, s.removed)
    s.checker = digests.OutsideChecker(store.state_dir, store.root, store.ideas_dir)
    _write_counts(s, [*pending, *(i for x in result.migrated for i in _sides_elsewhere(x, every))])
    carry_digests(store, moved)
    return result


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def carry_digests(store: Store, moved: dict[str, tuple[str, str]]) -> None:
    """The checks of staging files pending against a migrated idea read it before the
    migration: carry their recorded target digest over to the migrated file, so that a
    migration alone neither makes every item new nor stops a quick check standing in."""
    from . import review, staging

    for import_id, p in staging.staging_files(store):
        try:
            st = staging.parse_staging_or_none(p.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            continue
        if st is None or st.is_new or st.target not in moved:
            continue
        cj = review.read_check(store, import_id)
        if cj is None:
            continue
        before, after = moved[st.target]
        changed = False
        for key in ("last", "full"):
            rec: Any = cj.get(key)
            if isinstance(rec, dict) and cast("dict[str, Any]", rec).get("target_digest") == before:
                rec["target_digest"] = after
                changed = True
        if changed:
            review.write_check(store, import_id, cj)


def _sides_elsewhere(migrated: dict[str, Any], every: dict[str, Idea]) -> list[str]:
    """The other ideas a migrated idea's new Flaws target, whose counts change with it."""
    out: list[str] = []
    for f in migrated["flaws"]:
        for side in str(f["pair"]).split(" contradicts "):
            _entry, _, other = side.partition(" in ")
            if other and other in every and other not in out:
                out.append(other)
    return out


def _write_counts(s: Session, ids: list[str]) -> None:
    """`counts.json`, in release 3's shape, for each idea migrated, and each other idea a new
    Flaw targets, that already has a check record: the prompt notice reads it, and the
    migration leaves no uncovered change ("Migrating release 2's contradictions", "When")."""
    from . import review

    for idea_id in dict.fromkeys(ids):
        if review.record_dir(s.store, idea_id).is_dir():
            review.write_counts(s.store, idea_id, s.reader)


def _read_folder(
    s: Session, result: Migration, trusted: tuple[str, ...]
) -> tuple[dict[str, tuple[Idea, Path]], dict[str, Idea]]:
    """(the ideas to migrate now, with their paths; every idea that parses, by ID)."""
    pending: dict[str, tuple[Idea, Path]] = {}
    every: dict[str, Idea] = {}
    for idea_id, path in index.idea_files(s.store.ideas_dir):
        if idea_id in every:
            continue
        try:
            text = path.read_text(encoding="utf-8")
            idea = parse(text)
        except (OSError, UnicodeDecodeError, SchemaError) as ex:
            if not _MIGRATED_RE.search(_read_or_empty(path)):
                result.not_migrated.append({"id": idea_id, "reason": f"not a valid idea file: {ex}"})
            continue
        every[idea_id] = idea
        if idea.migrated:
            continue
        if idea_id not in trusted and s.checker.changed(path):
            result.not_migrated.append({"id": idea_id, "reason": "changed outside the writer"})
            continue
        pending[idea_id] = (idea, path)
    return pending, every


def _read_or_empty(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def _legacy_pairs(every: dict[str, Idea]) -> dict[frozenset[Node], Pair]:
    """Each pair of standing entries joined by a `contradicts` link, followed forward, between
    ideas that are active or resolved, at least one active; with where each side's links are."""
    pairs: dict[frozenset[Node], Pair] = {}
    for holder in every.values():
        if holder.status not in FOLLOWED:
            continue
        for at, e in enumerate(holder.entries()):
            if not holder.is_standing(e.id):
                continue
            for li, link in enumerate(e.links("contradicts")):
                for ri, r in enumerate(link.refs):
                    other = _standing_end(holder, r, every)
                    if other is None:
                        continue
                    here: Node = (holder.id, e.id)
                    statuses = {holder.status, every[other[0]].status}
                    if other == here or "active" not in statuses:
                        continue
                    key = frozenset((here, other))
                    pair = pairs.setdefault(key, Pair(here, other))
                    pair.carry(here, (idea_number(holder.id), at, li, ri))
    return pairs


def _standing_end(holder: Idea, r: Ref, every: dict[str, Idea]) -> Node | None:
    idea = holder if not r.idea or r.idea == holder.id else every.get(r.idea)
    if idea is None or idea.status not in FOLLOWED:
        return None
    end = idea.live_end(r.entry)
    return (idea.id, end) if end is not None and idea.is_standing(end) else None


def _receiving_idea(pair: Pair, every: dict[str, Idea]) -> str:
    a, b = (n[0] for n in pair.nodes)
    if a == b:
        return a
    active = [i for i in (a, b) if every[i].status == "active"]
    if len(active) == 1:
        return active[0]
    carriers = sorted({n[0] for n in pair.links}, key=idea_number)
    return carriers[0]


def _ordered(pair: Pair, home: str) -> tuple[Side, Side]:
    """(first, second): the side carrying the link first; when both carry one, the side whose
    link is earlier in the receiving idea's file (across two ideas, the side in it)."""
    a, b = pair.sides()
    if a.link is None or b.link is None:
        return (a, b) if a.link is not None else (b, a)
    if a.node[0] != b.node[0]:
        return (a, b) if a.node[0] == home else (b, a)
    return (a, b) if a.link < b.link else (b, a)


def _first_link(pair: Pair, home: str) -> Place:
    """The pair's first `contradicts` link line in the receiving idea's file, or, for a pair
    placed there from another idea, in that idea's file."""
    own = [p for n, p in pair.links.items() if n[0] == home]
    return min(own) if own else min(pair.links.values())


def _new_flaw(idea: Idea, first: Side, second: Side, today: str) -> dict[str, str]:
    """Add the open contradiction Flaw for the pair; return its line of the result."""
    one, two = idea.name(first.node), idea.name(second.node)
    carriers = f"link on {one}" if second.link is None else f"links on {one} and {two}"
    fl = Entry(
        f"FL-{idea.next_number('FL')}",
        f"{one} and {two} cannot both hold",
        Provenance("reviewed", REVIEWER, None, today),
        [f"Recorded in release 2 by the contradicts {carriers}."],
        [Link("targets", [_cited(idea, first.node), _cited(idea, second.node)])],
        flaw_type="contradiction",
    )
    idea.add_entry(fl)
    return {"flaw": fl.id, "pair": f"{one} contradicts {two}"}


def _cited(idea: Idea, node: Node) -> Ref:
    return Ref(node[1], None if node[0] == idea.id else node[0])
