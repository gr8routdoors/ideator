"""Open Flaws at the gates (idea-hostile-review.md, "Gates"): which open Flaws hold back
confirming a conclusion or resolving an idea, and the refusal that names them.

An open Flaw holds back a gate when one of its targets, followed forward, is in the gated set:
the conclusion confirmed and its dependency set (`closure.Graph`), or, for `resolve`, every
entry of the idea and its dependency set. The Flaws that count are those of the gated idea and
of every other active idea; a contradiction one of whose targets is in an abandoned or
superseded idea neither gates nor counts.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any, NamedTuple

from . import closure
from .document import Entry, Idea, Load, Node, Ref

ARCHIVED = ("abandoned", "superseded")


class Blocker(NamedTuple):
    """An open Flaw that holds back a gate: the idea it is in, the Flaw, and the gated entry
    one of its targets leads to."""

    idea: Idea
    flaw: Entry
    node: Node


def gate_node(idea: Idea, ref: Ref, load: Load | None, set_aside_now: dict[Node, Node]) -> Node | None:
    """Where a target counts at a gate ("Following forward"): followed forward through History,
    stopping at a `pruned` row; one set aside by a `kills` or `supersedes` link of the report
    being applied counts as the entry whose link set it aside, and one superseded earlier as
    the entry that superseded it."""
    traced = idea.traced(ref, load)
    seen: set[Node] = set()
    while traced is not None and traced.live and traced.node not in seen:
        seen.add(traced.node)
        if traced.node in set_aside_now:
            return set_aside_now[traced.node]
        aside = traced.idea.entry(traced.ident).latest_note("set aside")
        if aside is None or aside.by_op != "superseded" or aside.by_idea:
            return traced.node
        traced = traced.idea.traced(Ref(aside.by, None), load)
    return None


def counts(idea: Idea, fl: Entry, load: Load | None) -> bool:
    """A Flaw counts unless one of its targets is in an archived idea."""
    for r in fl.targets():
        other = load(r.idea) if r.idea and r.idea != idea.id and load else None
        if other is not None and other.status in ARCHIVED:
            return False
    return True


def blockers_in(
    holder: Idea, nodes: set[Node], load: Load | None, set_aside_now: dict[Node, Node] | None = None
) -> list[Blocker]:
    """The open Flaws of `holder` with a target that leads into `nodes`, each once."""
    out: list[Blocker] = []
    for fl in holder.open_flaws():
        if not counts(holder, fl, load):
            continue
        hit = next(
            (n for n in (gate_node(holder, r, load, set_aside_now or {}) for r in fl.targets()) if n in nodes),
            None,
        )
        if hit is not None:
            out.append(Blocker(holder, fl, hit))
    return out


def holders(graph: closure.Graph, home: Idea, nodes: Iterable[Node], others: Iterable[str]) -> list[Idea]:
    """The other active ideas whose Flaws may target `nodes`: the ideas the nodes are in, those
    `others` names, and those whose files name one of those ideas."""
    ideas = list(dict.fromkeys([n[0] for n in nodes] + list(others)))
    found: dict[str, Idea] = {}
    for idea_id in ideas:
        candidates = [graph.idea(idea_id), *graph.holders_linking_into(idea_id)]
        for x in candidates:
            if x is not None and x.id != home.id and x.status == "active":
                found.setdefault(x.id, x)
    return [found[k] for k in sorted(found)]


def confirm_blockers(
    graph: closure.Graph,
    idea: Idea,
    conclusion: str,
    load: Load | None,
    others: Iterable[str] = (),
    set_aside_now: dict[Node, Node] | None = None,
) -> list[Blocker]:
    """The open Flaws that hold back confirming `conclusion` of `idea` (as the command leaves
    it): those targeting it or an entry of its dependency set, here or in another active idea."""
    nodes = set(graph.closure([(idea.id, conclusion)]))
    out = blockers_in(idea, nodes, load, set_aside_now)
    for other in holders(graph, idea, nodes, others):
        out += blockers_in(other, nodes, load, set_aside_now)
    return out


def resolve_blockers(graph: closure.Graph, idea: Idea, load: Load | None, others: Iterable[str] = ()) -> list[Blocker]:
    """The open Flaws that hold back resolving `idea`: every open Flaw of its own, and those of
    other active ideas that target an entry of it or of its dependency set (OQ6, OQ9)."""
    own = [Blocker(idea, fl, (idea.id, fl.id)) for fl in idea.open_flaws() if counts(idea, fl, load)]
    standing = [(idea.id, e.id) for e in idea.sections["CN"] if idea.is_standing(e.id)]
    nodes = {(idea.id, e.id) for e in idea.entries()} | set(graph.closure(standing))
    out = own
    for other in holders(graph, idea, nodes, others):
        out += blockers_in(other, nodes, load)
    return out


def open_on(idea: Idea, load: Load | None, others: Iterable[str] = ()) -> list[Blocker]:
    """The open Flaws on an idea, for status and counts ("Hooks and status"): its own, and the
    open Flaws of each active idea `others` names one of whose targets, followed forward, is an
    entry of it (only a contradiction can name another idea's entry)."""
    out = [Blocker(idea, fl, (idea.id, fl.id)) for fl in idea.open_flaws() if counts(idea, fl, load)]
    for oid in dict.fromkeys(others):
        other = load(oid) if load is not None and oid != idea.id else None
        if other is None or other.status != "active":
            continue
        for fl in other.open_flaws():
            nodes = [gate_node(other, r, load, {}) for r in fl.targets()]
            hit = next((n for n in nodes if n is not None and n[0] == idea.id), None)
            if hit is not None and counts(other, fl, load):
                out.append(Blocker(other, fl, hit))
    return out


def listed(blockers: Iterable[Blocker], home: Idea) -> list[dict[str, str]]:
    """`[{"id": "FL-1", "type": "contradiction"}, {"id": "FL-3 in IDEA-002", …}]`."""
    return [{"id": home.name((b.idea.id, b.flaw.id)), "type": b.flaw.flaw_type or ""} for b in blockers]


def legacy_listed(idea: Idea, load: Load | None, others: Iterable[str] = ()) -> list[dict[str, Any]]:
    """Release 2's open conflicts of an idea not yet migrated, counted as open contradictions
    until the next write migrates them: `{"id": "I-3 contradicts CN-1", "type":
    "contradiction", "legacy": true}`."""
    return [{"id": c, "type": "contradiction", "legacy": True} for c in idea.legacy_conflicts(load, others)]


# ---- refusals


def _named(b: Blocker, home: Idea) -> str:
    where = "" if b.idea.id == home.id else f" in {b.idea.id}"
    return f"{b.flaw.id}{where} ({b.flaw.flaw_type})"


def _closings(b: Blocker) -> str:
    """The closings a Flaw allows (OQ2: a contradiction cannot be accepted)."""
    return "fix or reject" if b.flaw.flaw_type == "contradiction" else "fix, accept or reject"


def closing_hint(blockers: list[Blocker], home: Idea) -> str:
    """ "fix, accept or reject it first", "settle it there", or one clause per closing:
    "fix or reject FL-1, and fix, accept or reject FL-2, first"."""
    if len(blockers) == 1:
        b = blockers[0]
        return "settle it there" if b.idea.id != home.id else f"{_closings(b)} it first"
    own: dict[str, list[str]] = {}
    for b in blockers:
        if b.idea.id == home.id:
            own.setdefault(_closings(b), []).append(b.flaw.id)
    elsewhere = [f"settle {b.flaw.id} in {b.idea.id} there" for b in blockers if b.idea.id != home.id]
    if len(own) == 1 and not elsewhere:
        return f"{next(iter(own))} each first"
    clauses = [f"{how} {closure.subject(ids)}" for how, ids in own.items()] + elsewhere
    return ", and ".join(clauses) + ", first"


def _flaws_phrase(blockers: list[Blocker], home: Idea) -> str:
    names = ", ".join(_named(b, home) for b in blockers)
    return ("an open Flaw: " if len(blockers) == 1 else "open Flaws: ") + names


def confirm_refusal(home: Idea, conclusion: str, blockers: list[Blocker]) -> str:
    """ "IDEA-001 cannot confirm CN-4 as a conclusion: it is targeted by an open Flaw: FL-2
    (unsupported); fix, accept or reject it first", naming the entries of its dependency set
    the Flaws target when they are not the conclusion itself."""
    targeted = list(dict.fromkeys(home.name(b.node) for b in blockers))
    if targeted == [conclusion]:
        what = "it is targeted by"
    else:
        verb = "is" if len(targeted) == 1 else "are"
        what = f"{closure.subject(targeted)}, in what it depends on, {verb} targeted by"
    return (
        f"{home.id} cannot confirm {conclusion} as a conclusion: {what} {_flaws_phrase(blockers, home)}; "
        + closing_hint(blockers, home)
    )


def resolve_refusal(home: Idea, blockers: list[Blocker]) -> str:
    """ "IDEA-014 has open Flaws: FL-5 (error), FL-7 (gap); fix, accept or reject each first"."""
    own = [b for b in blockers if b.idea.id == home.id]
    has = f"{home.id} has {_flaws_phrase(own, home)}" if own else f"{home.id} is targeted by"
    if own and len(own) < len(blockers):
        has += "; it is targeted by"
    elsewhere = [b for b in blockers if b.idea.id != home.id]
    if elsewhere:
        has += " " + _flaws_phrase(elsewhere, home)
    return f"{has}; {closing_hint(blockers, home)}"
