"""What a gate gates, and all it depends on (idea-import.md, "Gates", "The dependency set").

A gate's *gated items* are what the person is asked to agree to. Their *dependency set* is
every entry they depend on, followed transitively, across ideas, each entry visited once.
Entry X depends on entry Y in exactly these cases, each identifier followed forward through
History first (G§6):

    on X, read forward:   `derived` · from Y,  rests on: Y,  meets: Y,  fails: Y,  addresses: Y
    on Y, read backward:  supports: X,  narrows: X,  threatens: X,  mitigates: X (X a risk),
                          supersedes: X

Nothing else counts, and none of these counts the other way round. An entry that does not
stand (discarded, killed, invalidated, taken down from another idea) is in the set, but its
own dependencies are not followed; one set aside by `supersedes` is in the set with its
superseder only. A chain that ends at `-` is dropped, except that a graph made with
`keep_withdrawn` keeps an entry withdrawn by a correcting import (release 4) as a node of its
own, whose dependencies are not followed, so that the check sees what rests on it. An entry of an abandoned or superseded idea is in the set but not followed,
and links held in such an idea are not read. Only active ideas' records hold findings that
count (`blocking`).
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable, Iterator
from typing import TYPE_CHECKING

from . import index
from .document import ENTRY_ID_RE, Idea, Load, Ref

if TYPE_CHECKING:
    from .apply import Result
    from .report import Report
    from .store import Store

FORWARD = ("rests on", "meets", "fails", "addresses")
BACKWARD = ("supports", "narrows", "threatens", "mitigates", "supersedes")
FOLLOWED = ("active", "resolved")

# (idea ID, entry ID): an entry of some idea, a node of the dependency relation.
Node = tuple[str, str]


def name(node: Node, home: str | None) -> str:
    """`CN-2`, or `R-3 in IDEA-004` for an entry of another idea than `home`."""
    idea_id, ident = node
    return ident if idea_id == home else f"{ident} in {idea_id}"


def _status_of(text: str) -> str | None:
    m = re.search(r'^status: "([a-z]+)"$', text, re.MULTILINE)
    return m.group(1) if m else None


def _backward_links_into(idea_id: str, idea: Idea, holder: Idea, *, own: bool) -> Iterator[tuple[str, str]]:
    """(entry of `holder`, live entry of `idea` it names) for each backward link from `holder`
    into `idea`; `own` when `holder` is `idea` itself, whose links may omit the idea ID."""
    for e in holder.entries():
        for link in e.links():
            if link.name not in BACKWARD:
                continue
            for r in link.refs:
                if r.entry is None or not _names_idea(r, idea_id, own=own):
                    continue
                end, _ = idea.follow(r.entry)
                if end is None or end == "-" or (link.name == "mitigates" and not end.startswith("RK-")):
                    continue
                yield e.id, end


def _names_idea(r: Ref, idea_id: str, *, own: bool) -> bool:
    return not (r.idea and r.idea != idea_id) if own else r.idea == idea_id


def _cited_as(idea: Idea, r: Ref) -> str | None:
    """The entry of `idea` a citation names, followed forward: live, or withdrawn."""
    traced = idea.traced(Ref(r.entry, None), None)
    if traced is not None and traced.live:
        return traced.ident
    return idea.withdrawn_as(r.entry)


class Graph:
    """The dependency relation over the ideas a loader returns. `load(idea_id)` returns the
    idea as the gate reads it (the gated idea as the command would leave it). Without a store,
    no idea file is read: only the ideas `load` returns for the identifiers links name."""

    def __init__(
        self, store: Store | None, load: Load, overrides: Iterable[Idea] = (), *, keep_withdrawn: bool = False
    ) -> None:
        self.store = store
        self.load = load
        self.keep_withdrawn = keep_withdrawn
        # Ideas read as given rather than from their files: the gated idea as the command
        # would leave it (a `new` import's merged idea is not on disk at all).
        self.overrides = {x.id: x for x in overrides}
        self._incoming: dict[str, dict[str, list[Node]]] = {}
        self._texts: list[tuple[str, str]] | None = None

    # ---- ideas
    def idea(self, idea_id: str) -> Idea | None:
        if idea_id in self.overrides:
            return self.overrides[idea_id]
        return self.load(idea_id)

    def _files(self) -> list[tuple[str, str]]:
        """(idea ID, text) of every idea file, read once per gate."""
        if self._texts is None:
            self._texts = []
            files = index.idea_files(self.store.ideas_dir) if self.store is not None else []
            for oid, p in files:
                try:
                    self._texts.append((oid, p.read_text(encoding="utf-8")))
                except (OSError, UnicodeDecodeError):
                    continue
        return self._texts

    def holders_linking_into(self, idea_id: str) -> list[Idea]:
        """The active and resolved ideas, other than `idea_id`, that may hold a link into it."""
        needle = f" in {idea_id}"
        seen: set[str] = set()
        out: list[Idea] = []
        for x in self.overrides.values():
            if x.id != idea_id and x.status in FOLLOWED:
                seen.add(x.id)
                out.append(x)
        for oid, text in self._files():
            if oid == idea_id or oid in seen:
                continue
            if needle not in text or _status_of(text) not in FOLLOWED:
                continue
            other = self.load(oid)
            if other is not None and other.status in FOLLOWED:
                seen.add(oid)
                out.append(other)
        return out

    def incoming(self, idea_id: str) -> dict[str, list[Node]]:
        """{entry: [(idea ID, entry ID)]}: the entries whose backward links name it."""
        if idea_id in self._incoming:
            return self._incoming[idea_id]
        out: dict[str, list[Node]] = {}
        idea = self.idea(idea_id)
        if idea is not None:
            holders = [(idea_id, idea)] + [(other.id, other) for other in self.holders_linking_into(idea_id)]
            for holder_id, holder in holders:
                for holder_entry, end in _backward_links_into(idea_id, idea, holder, own=holder is idea):
                    nodes = out.setdefault(end, [])
                    if (holder_id, holder_entry) not in nodes:
                        nodes.append((holder_id, holder_entry))
        self._incoming[idea_id] = out
        return out

    def citing(self, idea_id: str, idents: Collection[str]) -> dict[str, list[Node]]:
        """{entry: [(idea ID, entry ID)]} for each of `idents` of `idea_id`: the standing
        entries, there and in the other ideas that link into it, that cite it, followed forward
        (`Entry.dependency_refs`), whether it is live or withdrawn (release 4)."""
        out: dict[str, list[Node]] = {ident: [] for ident in idents}
        idea = self.idea(idea_id)
        if idea is None:
            return out
        for holder in [idea, *self.holders_linking_into(idea_id)]:
            for e in holder.entries():
                if not holder.is_standing(e.id):
                    continue
                for r in e.dependency_refs():
                    cited = _cited_as(idea, r) if _names_idea(r, idea_id, own=holder is idea) else None
                    if cited in out and cited != e.id and (holder.id, e.id) not in out[cited]:
                        out[cited].append((holder.id, e.id))
        return out

    # ---- one step
    def _ref_node(self, idea: Idea, ref: Ref) -> Node | None:
        if ref.entry is None:
            return None
        target = idea
        if ref.idea and ref.idea != idea.id:
            other = self.idea(ref.idea)
            if other is None:
                return None
            target = other
        end, _ = target.follow(ref.entry)
        if end == "-" and self.keep_withdrawn:
            withdrawn = target.withdrawn_as(ref.entry)
            return None if withdrawn is None else (target.id, withdrawn)
        return None if end in (None, "-") else (target.id, end)

    def dependencies(self, node: Node) -> list[Node]:
        """The entries `node` depends on, by the table above; [] for an entry whose own
        dependencies are not followed."""
        idea_id, ident = node
        idea = self.idea(idea_id)
        if idea is None or idea.status not in FOLLOWED:
            return []
        e = idea.get(ident)
        if e is None:
            return []
        aside = e.latest_note("set aside")
        if e.prefix == "D" or e.notes("invalidated by") or idea.taken_down(e):
            return []
        if aside is not None:
            if aside.by_op != "superseded":
                return []
            return [n for n in self.incoming(idea_id).get(ident, []) if self._is_link(n, "supersedes", node)]
        out: list[Node] = []
        for r in e.provenance.from_refs:
            n = self._ref_node(idea, r)
            if n is not None:
                out.append(n)
        for link in e.links():
            if link.name in FORWARD:
                for r in link.refs:
                    n = self._ref_node(idea, r)
                    if n is not None:
                        out.append(n)
        out += self.incoming(idea_id).get(ident, [])
        return out

    def _is_link(self, holder: Node, link_name: str, target: Node) -> bool:
        hidea = self.idea(holder[0])
        if hidea is None:
            return False
        e = hidea.get(holder[1])
        if e is None:
            return False
        return any(self._ref_node(hidea, r) == target for link in e.links(link_name) for r in link.refs)

    # ---- the set
    def closure(self, start: Iterable[Node | None]) -> list[Node]:
        """Every node reachable from `start` along dependencies, in the order found; each
        once, so loops end."""
        seen: dict[Node, bool] = {}
        todo: list[Node] = []
        for s in start:
            n: Node | None = None
            if s is not None:
                idea = self.idea(s[0])
                end = idea.follow(s[1])[0] if idea is not None else None
                n = (s[0], end) if end is not None and end != "-" else None
            if n is not None and n not in seen:
                seen[n] = True
                todo.append(n)
        i = 0
        while i < len(todo):
            for d in self.dependencies(todo[i]):
                if d not in seen:
                    seen[d] = True
                    todo.append(d)
            i += 1
        return todo

    def neighbours(self, node: Node) -> list[Node]:
        """One step along links and `derived` provenance, both ways, within the node's idea,
        and out of it: what a quick bundle's "Linked entries" holds around a change."""
        idea_id, ident = node
        idea = self.idea(idea_id)
        if idea is None:
            return []
        e = idea.get(ident)
        if e is None:
            return []
        out: list[Node] = []
        refs = list(e.provenance.from_refs) + [r for link in e.links() for r in link.refs]
        for r in refs:
            n = self._ref_node(idea, r)
            if n is not None and n not in out:
                out.append(n)
        for x in idea.entries():
            if x.id == ident:
                continue
            xrefs = list(x.provenance.from_refs) + [r for link in x.links() for r in link.refs]
            for r in xrefs:
                if r.entry is None or (r.idea and r.idea != idea_id):
                    continue
                if idea.follow(r.entry)[0] == ident and (idea_id, x.id) not in out:
                    out.append((idea_id, x.id))
        return out


def gated_items(report: Report, res: Result | None, idea: Idea) -> tuple[list[str], list[str]]:
    """(conclusions, questions) a confirming report gates, as identifiers of `idea`, the idea
    with the report applied: each conclusion it confirms (a `confirm`, a move to CN, a new
    conclusion) and each question it answers with one of them (sub-question A). With `res`
    None (the report could not be applied), the identifiers the report names that are live in
    `idea`."""
    assigned: dict[str, str] = res.assigned if res is not None else {}
    moved: dict[str, str] = res.moved if res is not None else {}
    cns: list[str] = []
    for _line, ident in report.confirms():
        if ident in assigned:
            end = assigned[ident]
        elif ident in moved:
            end = moved[ident]
        else:
            end, _ = idea.follow(ident) if ENTRY_ID_RE.match(ident or "") else (None, None)
        if end not in (None, "-") and idea.get(end) is not None and end not in cns:
            cns.append(end)
    qs: list[str] = []
    for d in report.directives:
        if d.kind != "answer":
            continue
        by = d.by
        if by.idea and by.idea != idea.id:
            continue
        b = assigned.get(by.entry) or moved.get(by.entry)
        if b is None:
            b, _ = idea.follow(by.entry) if ENTRY_ID_RE.match(by.entry or "") else (None, None)
        if b not in cns:
            continue
        q = assigned.get(d.entry) or moved.get(d.entry)
        if q is None:
            q, _ = idea.follow(d.entry) if ENTRY_ID_RE.match(d.entry or "") else (None, None)
        if q not in (None, "-") and idea.get(q) is not None and q not in qs:
            qs.append(q)
    return cns, qs


def subject(names: Iterable[str]) -> str:
    """ "CN-2", "CN-2 and CN-3", "CN-2, CN-3 and CN-4"."""
    items = list(names)
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def item_node(idea: Idea | None, item: str | None) -> Node | None:
    """A finding's item followed forward in its idea, or None (`file`, or gone)."""
    if idea is None or not ENTRY_ID_RE.match(item or ""):
        return None
    end, _ = idea.follow(item)
    return None if end in (None, "-") else (idea.id, end)
