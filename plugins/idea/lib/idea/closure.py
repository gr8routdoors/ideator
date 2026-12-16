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
superseder only. An entry of an abandoned or superseded idea is in the set but not followed,
and links held in such an idea are not read. Only active ideas' records hold findings that
count (`blocking`).
"""

import re

from . import index
from .document import ENTRY_ID_RE

FORWARD = ("rests on", "meets", "fails", "addresses")
BACKWARD = ("supports", "narrows", "threatens", "mitigates", "supersedes")
FOLLOWED = ("active", "resolved")


def name(node, home):
    """`CN-2`, or `R-3 in IDEA-004` for an entry of another idea than `home`."""
    idea_id, ident = node
    return ident if idea_id == home else f"{ident} in {idea_id}"


def _status_of(text):
    m = re.search(r'^status: "([a-z]+)"$', text, re.M)
    return m.group(1) if m else None


class Graph:
    """The dependency relation over the ideas a loader returns. `load(idea_id)` returns the
    idea as the gate reads it (the gated idea as the command would leave it)."""

    def __init__(self, store, load, overrides=()):
        self.store = store
        self.load = load
        # Ideas read as given rather than from their files: the gated idea as the command
        # would leave it (a `new` import's merged idea is not on disk at all).
        self.overrides = {x.id: x for x in overrides}
        self._incoming = {}
        self._texts = None

    # ---- ideas
    def idea(self, idea_id):
        if idea_id in self.overrides:
            return self.overrides[idea_id]
        return self.load(idea_id)

    def _files(self):
        """(idea ID, text) of every idea file, read once per gate."""
        if self._texts is None:
            self._texts = []
            for oid, p in index.idea_files(self.store.ideas_dir):
                try:
                    self._texts.append((oid, p.read_text(encoding="utf-8")))
                except (OSError, UnicodeDecodeError):
                    continue
        return self._texts

    def _holders_linking_into(self, idea_id):
        """The active and resolved ideas, other than `idea_id`, that may hold a link into it."""
        needle = f" in {idea_id}"
        seen = set()
        out = []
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

    def incoming(self, idea_id):
        """{entry: [(idea ID, entry ID)]}: the entries whose backward links name it."""
        if idea_id in self._incoming:
            return self._incoming[idea_id]
        idea = self.idea(idea_id)
        out = {}
        if idea is None:
            self._incoming[idea_id] = out
            return out

        def add(end, node):
            if end not in (None, "-"):
                lst = out.setdefault(end, [])
                if node not in lst:
                    lst.append(node)

        for e in idea.entries():
            for link in e.links():
                if link.name not in BACKWARD:
                    continue
                for r in link.refs:
                    if r.entry is None or (r.idea and r.idea != idea_id):
                        continue
                    end, _ = idea.follow(r.entry)
                    if link.name == "mitigates" and (end in (None, "-") or not end.startswith("RK-")):
                        continue
                    add(end, (idea_id, e.id))
        for other in self._holders_linking_into(idea_id):
            for e in other.entries():
                for link in e.links():
                    if link.name not in BACKWARD:
                        continue
                    for r in link.refs:
                        if r.entry is None or r.idea != idea_id:
                            continue
                        end, _ = idea.follow(r.entry)
                        if link.name == "mitigates" and (end in (None, "-") or not end.startswith("RK-")):
                            continue
                        add(end, (other.id, e.id))
        self._incoming[idea_id] = out
        return out

    # ---- one step
    def _ref_node(self, idea, ref):
        if ref.entry is None:
            return None
        if ref.idea and ref.idea != idea.id:
            other = self.idea(ref.idea)
            if other is None:
                return None
            end, _ = other.follow(ref.entry)
            return None if end in (None, "-") else (other.id, end)
        end, _ = idea.follow(ref.entry)
        return None if end in (None, "-") else (idea.id, end)

    def dependencies(self, node):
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
            return [n for n in self.incoming(idea_id).get(ident, [])
                    if self._is_link(n, "supersedes", node)]
        out = []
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

    def _is_link(self, holder, link_name, target):
        hidea = self.idea(holder[0])
        e = hidea.get(holder[1]) if hidea is not None else None
        if e is None:
            return False
        return any(self._ref_node(hidea, r) == target for link in e.links(link_name) for r in link.refs)

    # ---- the set
    def closure(self, start):
        """Every node reachable from `start` along dependencies, in the order found; each
        once, so loops end."""
        seen = {}
        todo = []
        for n in start:
            if n is not None:
                idea = self.idea(n[0])
                end = idea.follow(n[1])[0] if idea is not None else None
                n = (n[0], end) if end not in (None, "-") else None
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

    def neighbours(self, node):
        """One step along links and `derived` provenance, both ways, within the node's idea,
        and out of it: what a quick bundle's "Linked entries" holds around a change."""
        idea_id, ident = node
        idea = self.idea(idea_id)
        e = idea.get(ident) if idea is not None else None
        if e is None:
            return []
        out = []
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


def gated_items(report, res, idea):
    """(conclusions, questions) a confirming report gates, as identifiers of `idea`, the idea
    with the report applied: each conclusion it confirms (a `confirm`, a move to CN, a new
    conclusion) and each question it answers with one of them (sub-question A). With `res`
    None (the report could not be applied), the identifiers the report names that are live in
    `idea`."""
    assigned = res.assigned if res is not None else {}
    moved = res.moved if res is not None else {}
    cns = []
    for _line, ident in report.confirms():
        if ident in assigned:
            end = assigned[ident]
        elif ident in moved:
            end = moved[ident]
        else:
            end, _ = idea.follow(ident) if ENTRY_ID_RE.match(ident or "") else (None, None)
        if end not in (None, "-") and idea.get(end) is not None and end not in cns:
            cns.append(end)
    qs = []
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


def subject(names):
    """"CN-2", "CN-2 and CN-3", "CN-2, CN-3 and CN-4"."""
    names = list(names)
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + " and " + names[-1]


def item_node(idea, item):
    """A finding's item followed forward in its idea, or None (`file`, or gone)."""
    if idea is None or not ENTRY_ID_RE.match(item or ""):
        return None
    end, _ = idea.follow(item)
    return None if end in (None, "-") else (idea.id, end)
