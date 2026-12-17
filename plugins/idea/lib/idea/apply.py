"""Applying a report to an idea: the eight steps of G§10."""

from __future__ import annotations

import copy
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import Any
from typing import Callable as RuntimeCallable

from . import grammar
from .check import Problem, check_idea, failures, take_down_problems
from .document import Entry, HistoryRow, Idea, Link, Load, Note, Provenance, Ref, prefix_of
from .report import Directive, NewEntry, Report


class Refused(Exception):
    def __init__(
        self,
        message: str,
        hint: str | None = None,
        line: int | None = None,
        problem: Problem | None = None,
        extra: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.hint = hint
        self.extra = extra or {}  # more fields for the refusal's JSON (a running check)
        if line is None:
            m = re.match(r"^report line (\d+):", message)
            line = int(m.group(1)) if m else None
        self.line = line  # the report line refused, or None
        self.problem = problem  # step 8: the failing check.Problem
        self.result: Result | None = None  # set by apply_report: the Result as far as it got


class Result:
    def __init__(self) -> None:
        self.assigned: dict[str, str] = {}
        self.moved: dict[str, str] = {}
        self.reopened: list[str] = []
        self.readded: list[dict[str, str]] = []
        self.progress = False
        self.warnings: list[str] = []
        self.changed: list[
            tuple[str, str, int]
        ] = []  # (entry, how, report line) for existing entries a directive changed
        self.set_aside: list[str] = []  # entries step 5 set aside
        self.others_written: list[Idea] = []  # copies of resolved ideas that take-downs changed
        self.taken_down: list[dict[str, Any]] = []  # {"entry", "how", "rested_on_by", "answers"} per take-down


# `gate(idea, result, load)`: the record gates, called on the applied copy (see `_apply_report`).
Gate = RuntimeCallable[[Idea, Result, Load], None]


def _kind(p: str) -> str:
    return grammar.KIND_NAMES[p]


def _a(kind_name: str) -> str:
    return ("an " if kind_name[0] in "aeiou" else "a ") + kind_name


def take_down_verbs(prefix: str) -> str:
    """The verbs that take down an entry of this kind: "invalidate", "kill", "invalidate or kill"…"""
    return " or ".join(v for v in ("invalidate", "kill", "close") if prefix in grammar.TAKE_DOWNS[v])


def conflict_message(idea_id: str, conflicts: list[str], load: Load | None) -> str:
    """The open-conflict refusal (idea-import.md, "Gates")."""
    msg = (
        (f"{idea_id} has an open conflict: " if len(conflicts) == 1 else f"{idea_id} has open conflicts: ")
        + ", ".join(conflicts)
        + "; settle one side first (invalidate, kill or supersede it)"
    )
    for c in conflicts:
        for side in c.split(" contradicts "):
            m = re.match(r"^(\S+) in (IDEA-\d{3,})$", side)
            if not m:
                continue
            other = load(m.group(2)) if load else None
            if other is not None and other.status == "resolved":
                msg += (
                    f"; {side} is in a resolved idea: take it down from here with "
                    f"{take_down_verbs(prefix_of(m.group(1)))}"
                )
    return msg


def _changed_how(d: Directive, local: Callable[[str], str], idea: Idea) -> str | None:
    """What a directive does to an existing entry, in the terms of Effects (idea-import.md)."""
    k = d.kind
    if k == "cite":
        return "also in"
    if k == "answer":
        return f"answered by {d.by if d.by.idea and d.by.idea != idea.id else local(d.by.entry)}"
    if k == "merge":
        return f"merged into {local(d.into)}"
    if k == "link":
        return f"{d.name} " + ", ".join(str(r) for r in d.refs)
    if k == "confirm":
        return "confirmed"
    if k == "prioritize":
        return f"priority {d.priority}"
    if k == "risk":
        return f"happened as {local(d.caused)}" if d.state == "happened" else d.state
    return None


def apply_report(
    idea: Idea,
    report: Report,
    *,
    reconcile: bool,
    load: Load | None,
    today: str,
    others: Iterable[str] = (),
    gate: Gate | None = None,
    conflicts: bool = True,
) -> tuple[Idea, Result]:
    """Apply `report` to a copy of `idea` (see `_apply_report`). On refusal, the exception's
    `result` holds the Result as far as it got (`assigned`, `changed`, `moved`), so a staging
    file can trace the refusal to an item (idea-import.md, Phase 3, step 12)."""
    holder: list[Result] = []
    try:
        return _apply_report(
            holder,
            idea,
            report,
            reconcile=reconcile,
            orig_load=load,
            today=today,
            others=others,
            gate=gate,
            conflicts=conflicts,
        )
    except Refused as ex:
        if getattr(ex, "result", None) is None:
            ex.result = holder[0] if holder else Result()
        raise


def _apply_report(
    holder: list[Result],
    idea: Idea,
    report: Report,
    *,
    reconcile: bool,
    orig_load: Load | None,
    today: str,
    others: Iterable[str] = (),
    gate: Gate | None = None,
    conflicts: bool = True,
) -> tuple[Idea, Result]:
    """Apply `report` (a parsed Report) to a copy of `idea`. Return (new idea, Result).

    Raise Refused naming the report line and the rule; nothing is changed on refusal.
    A take-down from another idea changes a copy of the resolved idea it names; from then
    on `load` returns the copy, and `Result.others_written` lists it. `others` names the
    active and resolved ideas whose `contradicts` links into this idea count for the
    open-conflict rule (OQ7). `gate(idea, result, load)`, when given, is called with the
    applied copy just before the open-conflict rule: the record gates of a confirming report
    read the idea as the report leaves it ("Gates"), and may refuse. With `conflicts` false,
    the open-conflict rule is not applied (a full check prepared for a confirmation).
    """
    _refuse_unless_changeable(idea, report, reconcile=reconcile)
    changed = copy.deepcopy(idea)
    res = Result()
    holder.append(res)
    mapping = _number_placeholders(changed, report.placeholders)
    res.assigned = dict(mapping)
    rep = report.renumber(mapping)
    run = _Run(changed, idea, orig_load, today, res, set(mapping.values()))
    _file_new_entries(run, rep.new_entries)
    for d in rep.directives:
        _apply_directive(run, d)
    _set_aside(run, _check_written_links(run))
    _check_take_downs_settle_contradictions(run)
    _reopen_questions(run)
    _readd_pruned_questions(run)
    _update_header(run)
    _check_invariants(run)
    if gate is not None:
        gate(run.idea, res, run.load)
    if conflicts:
        _refuse_open_conflict(run, report.confirms(), others)
    res.others_written = list(run.copies.values())
    return run.idea, res


@dataclass
class _Run:
    """One application of a report: the copy it changes, and what it has done so far."""

    idea: Idea
    before: Idea
    orig_load: Load | None
    today: str
    res: Result
    new_ids: set[str]
    copies: dict[str, Idea] = field(default_factory=dict[str, Idea])  # idea ID -> changed copy of a resolved idea
    moved: dict[str, str] = field(default_factory=dict[str, str])  # old ID -> new ID for entries this report moved
    # (line, entry, Link) for each link this report writes
    written: list[tuple[int, Entry, Link]] = field(default_factory=list[tuple[int, Entry, Link]])
    # (directive, subject, end) for take-downs whose `contradicts` precondition is checked after step 5
    pending: list[tuple[Directive, str, str]] = field(default_factory=list[tuple[Directive, str, str]])

    def load(self, idea_id: str) -> Idea | None:
        if idea_id in self.copies:
            return self.copies[idea_id]
        if idea_id == self.idea.id:
            return self.idea  # the idea as this report changes it
        return self.orig_load(idea_id) if self.orig_load else None

    def local(self, ident: str) -> str:
        while ident in self.moved:
            ident = self.moved[ident]
        return ident

    def is_existing(self, d: Directive) -> bool:
        return getattr(d, "entry", None) not in self.new_ids

    def where_now(self, ident: str) -> str:
        end, _ = self.idea.follow(ident)
        if end == "-":
            return f"{ident} is no longer live: it was a risk that was closed"
        if end is None:
            return f"{ident} is not an entry of {self.idea.id}"
        return f"{ident} is no longer live; its content is now {end}"

    def live_subject(self, d: Directive, ident: str) -> Entry:
        cur = self.local(ident)
        e = self.idea.get(cur)
        if e is None:
            raise Refused(f"report line {d.line}: {self.where_now(cur)}")
        return e


def _refuse_unless_changeable(idea: Idea, report: Report, *, reconcile: bool) -> None:
    if idea.status != "active":
        raise Refused(
            f"{idea.id} is {idea.status}; only an active idea can change",
            f"run `idea restore {idea.id}` first if the person wants to reopen it",
        )
    if not reconcile:
        rec = report.reconciling()
        if rec:
            line, what = rec[0]
            raise Refused(
                f"report line {line}: {what} is accepted only in a reconciling report",
                "read the whole idea file, then send the report again with --reconcile",
            )


def _number_placeholders(idea: Idea, placeholders: list[str]) -> dict[str, str]:
    """G§10 step 2: number placeholders in order of first appearance, per prefix."""
    mapping: dict[str, str] = {}
    nexts: dict[str, int] = {}
    for ph in placeholders:
        p = ph.split("-")[0]
        if p not in nexts:
            nexts[p] = idea.next_number(p)
        mapping[ph] = f"{p}-{nexts[p]}"
        nexts[p] += 1
    return mapping


def _file_new_entries(run: _Run, new_entries: list[NewEntry]) -> None:
    """G§10 step 3: file new entries."""
    for ne in new_entries:
        e = Entry(ne.placeholder, ne.headline, ne.provenance, ne.body, [])
        for ln, t in ne.tail:
            if isinstance(t, Note):
                t.date = t.date or run.today
            e.tail.append(t)
            if isinstance(t, Link):
                run.written.append((ln, e, t))
        run.idea.add_entry(e)
        if e.prefix == "CN":
            run.res.progress = True


def _apply_directive(run: _Run, d: Directive) -> None:
    """G§10 step 4: one directive, in report order."""
    if d.kind in grammar.TAKE_DOWNS:
        _take_down(run, d)
        return
    if run.is_existing(d):
        how = _changed_how(d, run.local, run.idea)
        if how is not None:
            run.res.changed.append((d.entry, how, d.line))
    apply_kind = _DIRECTIVES.get(d.kind)
    if apply_kind is not None:
        apply_kind(run, d)


def _cite(run: _Run, d: Directive) -> None:
    e = run.live_subject(d, d.entry)
    if not run.idea.is_standing(e.id):
        aside_note = e.latest_note("set aside")
        why = "discarded" if e.prefix == "D" else f"set aside by {aside_note.by}" if aside_note else "taken down"
        raise Refused(f"report line {d.line}: {e.id} is not standing ({why}); cite needs a standing entry")
    e.tail.append(Note("also in", run.today, document=d.document, passage=d.passage))


def _move(run: _Run, d: Directive) -> None:
    """G§5: move an entry to another kind under a new identifier."""
    idea = run.idea
    e = run.live_subject(d, d.entry)
    to = d.target
    _refuse_illegal_move(d, e)
    old_id, old_head = e.id, e.headline
    idea.remove_entry(e)
    new_id = f"{to}-{idea.next_number(to)}"
    # The old identifier must count as allocated before numbering, so add History first.
    note = d.reason
    if d.headline is not None and d.headline != old_head:
        e.headline = d.headline
        note = f'{d.reason} (was: "{old_head}")'
    idea.history.append(HistoryRow(old_id, new_id, d.op, run.today, note))
    e.id = new_id
    e.resolved = False
    if to == "D":
        e.body.insert(0, f"{grammar.DISCARD_LINE[d.op]}: {d.reason}")
    idea.add_entry(e)
    run.moved[old_id] = new_id
    run.res.moved[old_id] = new_id
    if run.is_existing(d):
        run.res.changed.append((d.entry, f"{d.op} to {new_id}", d.line))
    if to == "CN" and d.op == "promoted":
        run.res.progress = True


def _refuse_illegal_move(d: Directive, e: Entry) -> None:
    frm, to = e.prefix, d.target
    if frm == "RK":
        raise Refused(f"report line {d.line}: a risk is never moved; change its state or close it")
    if frm == "D":
        raise Refused(f"report line {d.line}: a discarded entry cannot be moved")
    if frm == "Q" and e.resolved:
        raise Refused(f"report line {d.line}: {e.id} is a resolved question and cannot be moved")
    if (frm, to) not in grammar.LEGAL_MOVES[d.op]:
        extra = _illegal_move_hint(frm, to)
        raise Refused(f"report line {d.line}: {frm} → {to} is not a legal '{d.op}' move{extra}")


def _illegal_move_hint(frm: str, to: str) -> str:
    if frm == "Q" and to in ("I", "CN"):
        return "; a question is never promoted: record the answer as its own entry and send 'answer'"
    if frm == "R" and to != "D":
        return "; a requirement can only be invalidated; to drop it from scope set its priority to won't"
    legal = [op for op, pairs in grammar.LEGAL_MOVES.items() if (frm, to) in pairs]
    return f"; {frm} → {to} is '{legal[0]}'" if legal else ""


def _merge(run: _Run, d: Directive) -> None:
    idea = run.idea
    a = run.live_subject(d, d.entry)
    b = run.live_subject(d, d.into)
    _refuse_bad_merge(idea, d, a, b)
    idea.remove_entry(a)
    idea.history.append(HistoryRow(a.id, b.id, "merged", run.today, f'{d.reason} (was: "{a.headline}")'))
    # G§5: notes that count each, and take-down links, go to the kept entry, in order.
    b.tail.extend(t for t in a.tail if _carried_by_merge(t, idea.id))


def _refuse_bad_merge(idea: Idea, d: Directive, a: Entry, b: Entry) -> None:
    if a is b:
        raise Refused(f"report line {d.line}: an entry cannot be merged into itself")
    if a.prefix != b.prefix:
        raise Refused(f"report line {d.line}: merge joins entries of one kind; {a.id} and {b.id} differ")
    for x in (a, b):
        if not idea.is_standing(x.id):
            raise Refused(f"report line {d.line}: merge needs standing entries; {x.id} is not standing")
        if x.prefix == "Q" and x.resolved:
            raise Refused(f"report line {d.line}: {x.id} is a resolved question and cannot be merged")


def _carried_by_merge(t: Link | Note, idea_id: str) -> bool:
    if isinstance(t, Note):
        return t.kind in grammar.CUMULATIVE_NOTES
    return t.name == "invalidates" or (t.name == "kills" and any(r.idea and r.idea != idea_id for r in t.refs))


def _answer(run: _Run, d: Directive) -> None:
    idea = run.idea
    q = run.live_subject(d, d.entry)
    if q.prefix != "Q" or q.resolved or not idea.is_standing(q.id):
        raise Refused(f"report line {d.line}: answer needs an open question; {q.id} is not one")
    link = Link("answered by", [_answering_ref(run, d, q)])
    q.tail.append(link)
    run.written.append((d.line, q, link))
    idea.set_resolved(q, resolved=True)
    run.res.progress = True


def _answering_ref(run: _Run, d: Directive, q: Entry) -> Ref:
    by = d.by
    if not by.idea or by.idea == run.idea.id:
        by = Ref(run.local(by.entry), None)
        if not _is_standing_finding(run.idea, run.idea.follow(by.entry)[0]):
            raise Refused(
                f"report line {d.line}: {q.id} can be answered only by a standing insight or "
                f"conclusion; {by.entry} is not one"
            )
        return by
    other = run.load(by.idea)
    if other is None:
        raise Refused(f"report line {d.line}: {by.idea} does not exist")
    if not _is_standing_finding(other, other.follow(by.entry)[0]):
        raise Refused(f"report line {d.line}: {by} is not a standing insight or conclusion")
    return by


def _is_standing_finding(idea: Idea, end: str | None) -> bool:
    return end is not None and end != "-" and idea.is_standing(end) and prefix_of(end) in ("I", "CN")


def _link(run: _Run, d: Directive) -> None:
    e = run.live_subject(d, d.entry)
    rule = grammar.LINKS[d.name]
    if rule.on is not None and e.prefix not in rule.on:
        raise Refused(f"report line {d.line}: '{d.name}' is not allowed on a {_kind(e.prefix)} ({e.id})")
    link = Link(d.name, d.refs)
    e.tail.append(link)
    run.written.append((d.line, e, link))


def _confirm(run: _Run, d: Directive) -> None:
    e = run.live_subject(d, d.entry)
    if e.prefix != "CN" or not run.idea.is_standing(e.id):
        raise Refused(f"report line {d.line}: confirm needs a standing conclusion; {e.id} is not one")
    e.tail.append(Note("confirmed by", run.today, person=d.person))


def _prioritize(run: _Run, d: Directive) -> None:
    e = run.live_subject(d, d.entry)
    if e.prefix != "R" or not run.idea.is_standing(e.id):
        raise Refused(f"report line {d.line}: prioritize needs a standing requirement; {e.id} is not one")
    if run.idea.priority(e) == d.priority:
        raise Refused(f"report line {d.line}: {e.id} already has priority {d.priority}")
    e.tail.append(Note("priority", run.today, value=d.priority, reason=d.reason))


def _risk(run: _Run, d: Directive) -> None:
    idea = run.idea
    e = run.live_subject(d, d.entry)
    if e.prefix != "RK" or not idea.is_standing(e.id):
        raise Refused(f"report line {d.line}: {e.id} is not a standing risk")
    if d.state in ("open", "mitigated", "accepted"):
        if idea.risk_state(e) == d.state:
            raise Refused(f"report line {d.line}: {e.id} is already {d.state}")
        e.tail.append(Note("state", run.today, value=d.state, person=d.fields.get("person"), reason=d.reason))
        return
    closed = d.state == "closed"
    successor = "-" if closed else _caused_by_risk(run, d, e)
    idea.remove_entry(e)
    op = "closed" if closed else "happened"
    idea.history.append(HistoryRow(e.id, successor, op, run.today, f'{d.reason} (was: "{e.headline}")'))


def _caused_by_risk(run: _Run, d: Directive, risk: Entry) -> str:
    idea = run.idea
    caused = run.local(d.caused)
    c = idea.get(caused)
    if c is None or c is risk or not idea.is_standing(caused):
        raise Refused(
            f"report line {d.line}: a risk that happened must name a standing entry of "
            f"{idea.id} that it caused; {caused} is not one"
        )
    return caused


_DIRECTIVES: dict[str, RuntimeCallable[[_Run, Directive], None]] = {
    "cite": _cite,
    "move": _move,
    "merge": _merge,
    "answer": _answer,
    "link": _link,
    "confirm": _confirm,
    "prioritize": _prioritize,
    "risk": _risk,
}


def _check_written_links(run: _Run) -> list[tuple[int, str, str, str]]:
    """G§10 step 5: rewrite this report's links to entries this report moved and check their
    targets. Return the set-asides they make: (line, target, operation, by)."""
    aside: list[tuple[int, str, str, str]] = []
    for ln, e, link in run.written:
        link.refs = [Ref(run.local(r.entry), None) if (r.entry and not r.idea) else r for r in link.refs]
        rule = grammar.LINKS[link.name]
        for r in link.refs:
            if r.entry is None:
                _check_idea_target(run.idea, ln, link, r)
                continue
            tidea, end = _link_target(run, ln, link, r, r.entry)
            _check_target_kind(ln, link, e, r, end)
            if rule.sets_aside:
                if end == e.id:
                    raise Refused(f"report line {ln}: a link cannot set aside its own entry")
                if not tidea.is_standing(end):
                    raise Refused(f"report line {ln}: '{link.name}' needs standing targets; {end} is not standing")
                aside.append((ln, end, "killed" if link.name == "kills" else "superseded", e.id))
    return aside


def _check_idea_target(idea: Idea, ln: int, link: Link, r: Ref) -> None:
    rule = grammar.LINKS[link.name]
    if not rule.idea_ok or r.idea != idea.id:
        raise Refused(
            f"report line {ln}: '{link.name}' cannot point to {r.idea}"
            + ("; it may name only this idea's own ID" if rule.idea_ok else "")
        )


def _link_target(run: _Run, ln: int, link: Link, r: Ref, entry: str) -> tuple[Idea, str]:
    """The idea a link's target is in, and the live entry it follows to."""
    idea = run.idea
    if r.idea and r.idea != idea.id:
        if not grammar.LINKS[link.name].cross:
            raise Refused(
                f"report line {ln}: '{link.name}' must point into this idea, not {r.idea}"
                + ("; a resolved idea's entry is killed with **kill**" if link.name == "kills" else "")
            )
        other = run.load(r.idea)
        if other is None:
            raise Refused(f"report line {ln}: {r.idea} does not exist")
        if not other.is_allocated(entry):
            raise Refused(f"report line {ln}: {entry} is not an entry of {r.idea}")
        tidea, end = other, other.follow(entry)[0]
    else:
        if not idea.is_allocated(entry):
            raise Refused(f"report line {ln}: {entry} is not an entry of {idea.id}")
        tidea, end = idea, idea.follow(entry)[0]
    if end == "-":
        raise Refused(f"report line {ln}: {r} was a risk that was closed; a link cannot point to it")
    if end is None:
        raise Refused(f"report line {ln}: {r} cannot be followed to a live entry")
    return tidea, end


def _check_target_kind(ln: int, link: Link, e: Entry, r: Ref, end: str) -> None:
    rule = grammar.LINKS[link.name]
    kind = prefix_of(end)
    if rule.to is not None and kind not in rule.to:
        raise Refused(
            f"report line {ln}: '{link.name}' must point to "
            + " or ".join(_kind(k) + "s" for k in sorted(rule.to))
            + f"; {r} is a {_kind(kind)}"
        )
    if rule.same_kind and kind != e.prefix:
        raise Refused(
            f"report line {ln}: 'supersedes' must point to an entry of the same kind; "
            f"{e.id} is a {_kind(e.prefix)} and {r} is a {_kind(kind)}"
        )


def _set_aside(run: _Run, aside: list[tuple[int, str, str, str]]) -> None:
    """G§10 step 5: set aside the targets of this report's `kills` and `supersedes` links."""
    for ln, target, op, by in aside:
        t = run.idea.entry(target)
        if t.notes("set aside") and any(n.date == run.today and n.by == by for n in t.notes("set aside")):
            continue
        if not run.idea.is_standing(target):
            raise Refused(f"report line {ln}: {target} is already set aside")
        t.tail.append(Note("set aside", run.today, by_op=op, by=by))
    run.res.set_aside = [target for _, target, _, _ in aside]


def _check_take_downs_settle_contradictions(run: _Run) -> None:
    """The take-downs' `contradicts` precondition, once this report's links are written."""
    idea = run.idea
    for d, subject, end in run.pending:
        sub_id = idea.follow(run.local(subject))[0]
        old = run.orig_load(d.idea) if run.orig_load else None
        if old is None:  # cannot happen: the take-down loaded it in step 4
            raise Refused(f"report line {d.line}: {d.idea} does not exist")
        ok = any(
            r.idea == d.idea and old.follow(r.entry)[0] == end
            for link in idea.entry(sub_id).links("contradicts")
            for r in link.refs
        )
        ok = ok or any(
            r.idea == idea.id and idea.follow(r.entry)[0] == sub_id
            for link in old.entry(end).links("contradicts")
            for r in link.refs
        )
        if not ok:
            raise Refused(
                f"report line {d.line}: no 'contradicts' link joins {sub_id} and {end} in {d.idea}; "
                "a take-down settles a recorded contradiction"
            )


def _reopen_questions(run: _Run) -> None:
    """G§10 step 6: reopen each resolved question whose answer no longer stands."""
    idea, load = run.idea, run.load
    stood_before = {q.id: run.before.answer_stands(q, run.orig_load) for q in run.before.sections["Qr"]}
    for q in list(idea.sections["Qr"]):
        if idea.answer_stands(q, load):
            continue
        ref = idea.latest_answer(q)
        cross = ref is not None and ((ref.idea and ref.idea != idea.id) or idea.answer_taken_down(ref, load))
        if ref is not None and (stood_before.get(q.id) or cross):  # a resolved question has an answer
            idea.set_resolved(q, resolved=False)
            q.tail.append(Note("reopened", run.today, ref=idea.answer_now(ref, load)))
            run.res.reopened.append(q.id)
    run.res.reopened.sort(key=lambda i: int(i.split("-")[1]))


def _readd_pruned_questions(run: _Run) -> None:
    """G§10 step 6: re-add each pruned question whose answer no longer stands."""
    idea, today = run.idea, run.today
    readded_from = {
        e.provenance.from_refs[0].entry
        for e in idea.entries()
        if e.provenance.kind == "derived" and len(e.provenance.from_refs) == 1
    }
    for row in [r for r in run.before.history if r.op == "pruned"]:
        if row.old in readded_from or not _pruned_answer_lost(run, row.new):
            continue
        readded_from.add(row.old)
        nid = f"Q-{idea.next_number('Q')}"
        q = Entry(
            nid,
            row.note,
            Provenance("derived", from_refs=[Ref(row.old, None)], date=today),
            [],
            [Note("reopened", today, ref=idea.answer_now(Ref(row.new, None), run.load))],
        )
        idea.add_entry(q)
        run.res.readded.append({"id": nid, "from": row.old})


def _pruned_answer_lost(run: _Run, answer: str) -> bool:
    """The answer a pruned question rested on stood before the report, or was taken down, and stands no more."""
    if run.idea.answer_entity_stands(Ref(answer, None), run.load):
        return False
    return run.before.answer_entity_stands(Ref(answer, None), run.orig_load) or run.idea.answer_taken_down(
        Ref(answer, None), run.load
    )


def _update_header(run: _Run) -> None:
    """G§10 step 7: the header (G§7)."""
    h = run.idea.header
    h["updated"] = run.today
    h["update_count"] += 1
    if run.res.progress:
        h["reports_since_progress"] = 0
        h["last_progress"] = run.today
    else:
        h["reports_since_progress"] += 1
    new_rows = run.idea.history[len(run.before.history) :]
    h["movements"] += sum(1 for r in new_rows if r.op in grammar.MOVE_OPERATIONS)


def _check_invariants(run: _Run) -> None:
    """G§10 step 8: every invariant for this idea, for each idea a take-down changed, and
    invariant 12 for each idea named by a take-down link before or after the report."""
    problems = check_idea(run.idea, run.load)
    _refuse_failures(problems, None)
    for oid, other in run.copies.items():
        _refuse_failures(check_idea(other, run.load), oid)
    for oid in _ideas_named_by_take_downs(run):
        other = None if oid in run.copies else run.load(oid)
        if other is not None:
            _refuse_failures(take_down_problems(other, run.load), oid)
    run.res.warnings = [p.message for p in problems if p.severity == "warning"]


def _refuse_failures(problems: list[Problem], in_idea: str | None) -> None:
    bad = failures(problems)
    if not bad:
        return
    if in_idea is None:
        raise Refused("the report would break " + bad[0].message, "fix the report; nothing was written", problem=bad[0])
    raise Refused(
        f"the report would break, in {in_idea}, " + bad[0].message,
        "fix the report; nothing was written",
        problem=bad[0],
    )


def _ideas_named_by_take_downs(run: _Run) -> list[str]:
    named = [
        r.idea
        for x in (run.before, run.idea)
        for e in x.entries()
        for link in e.links()
        if link.name in ("invalidates", "kills")
        for r in link.refs
        if r.idea and r.idea != run.idea.id
    ]
    return list(dict.fromkeys(named))


def _refuse_open_conflict(run: _Run, confirming: list[tuple[int, str]], others: Iterable[str]) -> None:
    """OQ7: a report that confirms a conclusion needs an idea with no open conflict."""
    if not confirming:
        return
    open_conflicts = run.idea.open_conflicts(run.load, others)
    if open_conflicts:
        raise Refused(conflict_message(run.idea.id, open_conflicts, run.load), line=confirming[0][0])


def _take_down(run: _Run, d: Directive) -> None:
    """A take-down from another idea (G§5): change a copy of the resolved idea it names."""
    other, end = _take_down_target(run, d)
    subject = _take_down_subject(run, d)
    if d.idea not in run.copies:
        run.copies[d.idea] = copy.deepcopy(other)
    c = run.copies[d.idea]
    old = c.entry(end)
    how = {"invalidate": "invalidated", "kill": "killed", "close": "closed"}[d.kind]
    rested_on_by = _rested_on_by(c, end)
    answers = _answers_resting_on(c, end)
    today = run.today
    if d.kind == "invalidate":
        subject.tail.append(Link("invalidates", [Ref(end, d.idea)]))
        old.tail.append(Note("invalidated by", today, ref=Ref(subject.id, run.idea.id)))
        run.res.changed.append((subject.id, f"invalidates {end} in {d.idea}", d.line))
    elif d.kind == "kill":
        subject.tail.append(Link("kills", [Ref(end, d.idea)]))
        old.tail.append(Note("set aside", today, by_op="killed", by=subject.id, by_idea=run.idea.id))
        run.res.changed.append((subject.id, f"kills {end} in {d.idea}", d.line))
    else:
        c.remove_entry(old)
        c.history.append(HistoryRow(end, "-", "closed", today, f'{d.reason} (was: "{old.headline}")'))
    c.resolution.append(f"{today} · {how} · {end} by {subject.id} in {run.idea.id} · {d.reason}")
    c.header["updated"] = today
    run.res.taken_down.append(
        {"entry": f"{end} in {d.idea}", "how": how, "rested_on_by": rested_on_by, "answers": answers}
    )
    run.pending.append((d, subject.id, end))


def _take_down_target(run: _Run, d: Directive) -> tuple[Idea, str]:
    """The resolved idea a take-down names, and the standing entry in it that it takes down."""
    where = f"report line {d.line}"
    if d.idea == run.idea.id:
        raise Refused(f"{where}: {run.idea.id} is active; settle the conflict there with a move")
    other = run.load(d.idea)
    if other is None:
        raise Refused(f"{where}: {d.idea} does not exist")
    if other.status == "active":
        raise Refused(f"{where}: {d.idea} is active; settle the conflict there with a move")
    if other.status != "resolved":
        raise Refused(f"{where}: {d.idea} is {other.status}; an archived idea holds no open conflict")
    end, _ = other.follow(d.entry)
    if end is None or end == "-" or not other.is_standing(end):
        raise Refused(f"{where}: {d.entry} in {d.idea} is not standing")
    old_prefix = prefix_of(end)
    if old_prefix not in grammar.TAKE_DOWNS[d.kind]:
        raise Refused(f"{where}: {end} is {_a(_kind(old_prefix))}; use {take_down_verbs(old_prefix)}")
    return other, end


def _take_down_subject(run: _Run, d: Directive) -> Entry:
    """The standing insight or assumption of this idea that takes the entry down."""
    where = f"report line {d.line}"
    idea = run.idea
    if run.before.get(d.by) is None and run.local(d.by) == d.by:
        end_by, _ = run.before.follow(d.by)
        raise Refused(
            f"{where}: the entry that takes down must already be in {idea.id}; "
            + (f"{d.by} is no longer live" if end_by else f"{d.by} is not one of its entries")
        )
    subject = run.live_subject(d, d.by)
    if subject.prefix not in ("I", "A") or not idea.is_standing(subject.id):
        raise Refused(
            f"{where}: the entry that takes down must be a standing insight or assumption of "
            f"{idea.id}; {subject.id} is not one"
        )
    return subject


def _rested_on_by(c: Idea, end: str) -> list[str]:
    """Entries of `c` whose `rests on` links follow to `end`."""
    return [
        e.id
        for e in c.entries()
        if e.id != end
        and any(
            c.follow(r.entry)[0] == end
            for link in e.links("rests on")
            for r in link.refs
            if not r.idea or r.idea == c.id
        )
    ]


def _answers_resting_on(c: Idea, end: str) -> list[str]:
    """Questions of `c`, resolved or pruned, whose answer follows to `end`."""
    answers = [q.id for q in c.sections["Qr"] if _answer_follows_to(c, c.latest_answer(q), end)]
    answers += [row.old for row in c.history if row.op == "pruned" and c.follow(row.new)[0] == end]
    return answers


def _answer_follows_to(c: Idea, ref: Ref | None, end: str) -> bool:
    return ref is not None and (not ref.idea or ref.idea == c.id) and c.follow(ref.entry)[0] == end


def prunable(idea: Idea, load: Load | None = None) -> list[str]:
    """Questions `prune` would accept: resolved, answered from this idea, answer standing."""
    out: list[str] = []
    for q in idea.sections["Qr"]:
        ref = idea.latest_answer(q)
        if ref is not None and (not ref.idea or ref.idea == idea.id) and idea.answer_stands(q, load):
            out.append(q.id)
    return out
