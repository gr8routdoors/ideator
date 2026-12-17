"""Applying a report to an idea: the eight steps of G§10."""

from __future__ import annotations

import copy
import re
from collections.abc import Callable, Iterable
from typing import Any
from typing import Callable as RuntimeCallable

from . import grammar
from .check import Problem, check_idea, failures, take_down_problems
from .document import Entry, HistoryRow, Idea, Link, Load, Note, Ref, prefix_of
from .report import Directive, Report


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
    before = idea
    idea = copy.deepcopy(idea)
    res = Result()
    holder.append(res)
    copies: dict[str, Idea] = {}  # idea ID -> changed copy of a resolved idea

    def load(idea_id: str) -> Idea | None:
        if idea_id in copies:
            return copies[idea_id]
        if idea_id == idea.id:
            return idea  # the idea as this report changes it
        return orig_load(idea_id) if orig_load else None

    # Step 2: number placeholders in order of first appearance, per prefix.
    mapping: dict[str, str] = {}
    nexts: dict[str, int] = {}
    for ph in report.placeholders:
        p = ph.split("-")[0]
        if p not in nexts:
            nexts[p] = idea.next_number(p)
        mapping[ph] = f"{p}-{nexts[p]}"
        nexts[p] += 1
    res.assigned = dict(mapping)
    rep = report.renumber(mapping)

    written: list[tuple[int, Entry, Link]] = []  # (line, entry, Link) for links written by this report
    moved_map: dict[str, str] = {}

    def local(ident: str) -> str:
        while ident in moved_map:
            ident = moved_map[ident]
        return ident

    def where_now(ident: str) -> str:
        end, _ = idea.follow(ident)
        if end == "-":
            return f"{ident} is no longer live: it was a risk that was closed"
        if end is None:
            return f"{ident} is not an entry of {idea.id}"
        return f"{ident} is no longer live; its content is now {end}"

    def live_subject(d: Directive, ident: str) -> Entry:
        cur = local(ident)
        e = idea.get(cur)
        if e is None:
            raise Refused(f"report line {d.line}: {where_now(cur)}")
        return e

    new_ids = set(mapping.values())
    pending: list[
        tuple[Directive, str, str]
    ] = []  # take-downs whose `contradicts` precondition is checked after step 5

    # Step 3: file new entries.
    for ne in rep.new_entries:
        e = Entry(ne.placeholder, ne.headline, ne.provenance, ne.body, [])
        for ln, t in ne.tail:
            if isinstance(t, Note):
                t.date = t.date or today
            e.tail.append(t)
            if isinstance(t, Link):
                written.append((ln, e, t))
        idea.add_entry(e)
        if e.prefix == "CN":
            res.progress = True

    # Step 4: directives in report order.
    for d in rep.directives:
        k = d.kind
        existing = getattr(d, "entry", None) not in new_ids
        if k in grammar.TAKE_DOWNS:
            _take_down(d, idea, before, load, copies, local, live_subject, today, res, pending)
            continue
        if existing:
            how = _changed_how(d, local, idea)
            if how is not None:
                res.changed.append((d.entry, how, d.line))
        if k == "cite":
            e = live_subject(d, d.entry)
            if not idea.is_standing(e.id):
                aside_note = e.latest_note("set aside")
                why = (
                    "discarded" if e.prefix == "D" else f"set aside by {aside_note.by}" if aside_note else "taken down"
                )
                raise Refused(f"report line {d.line}: {e.id} is not standing ({why}); cite needs a standing entry")
            e.tail.append(Note("also in", today, document=d.document, passage=d.passage))
        elif k == "move":
            e = live_subject(d, d.entry)
            frm, to = e.prefix, d.target
            if frm == "RK":
                raise Refused(f"report line {d.line}: a risk is never moved; change its state or close it")
            if frm == "D":
                raise Refused(f"report line {d.line}: a discarded entry cannot be moved")
            if frm == "Q" and e.resolved:
                raise Refused(f"report line {d.line}: {e.id} is a resolved question and cannot be moved")
            if (frm, to) not in grammar.LEGAL_MOVES[d.op]:
                legal = [op for op, pairs in grammar.LEGAL_MOVES.items() if (frm, to) in pairs]
                extra = ""
                if frm == "Q" and to in ("I", "CN"):
                    extra = "; a question is never promoted: record the answer as its own entry and send 'answer'"
                elif frm == "R" and to != "D":
                    extra = "; a requirement can only be invalidated; to drop it from scope set its priority to won't"
                elif legal:
                    extra = f"; {frm} → {to} is '{legal[0]}'"
                raise Refused(f"report line {d.line}: {frm} → {to} is not a legal '{d.op}' move{extra}")
            old_id, old_head = e.id, e.headline
            idea.remove_entry(e)
            new_id = f"{to}-{idea.next_number(to)}"
            # The old identifier must count as allocated before numbering, so add History first.
            note = d.reason
            if d.headline is not None and d.headline != old_head:
                e.headline = d.headline
                note = f'{d.reason} (was: "{old_head}")'
            idea.history.append(HistoryRow(old_id, new_id, d.op, today, note))
            e.id = new_id
            e.resolved = False
            if to == "D":
                e.body.insert(0, f"{grammar.DISCARD_LINE[d.op]}: {d.reason}")
            idea.add_entry(e)
            moved_map[old_id] = new_id
            res.moved[old_id] = new_id
            if existing:
                res.changed.append((d.entry, f"{d.op} to {new_id}", d.line))
            if to == "CN" and d.op == "promoted":
                res.progress = True
        elif k == "merge":
            a = live_subject(d, d.entry)
            b = live_subject(d, d.into)
            if a is b:
                raise Refused(f"report line {d.line}: an entry cannot be merged into itself")
            if a.prefix != b.prefix:
                raise Refused(f"report line {d.line}: merge joins entries of one kind; {a.id} and {b.id} differ")
            for x in (a, b):
                if not idea.is_standing(x.id):
                    raise Refused(f"report line {d.line}: merge needs standing entries; {x.id} is not standing")
                if x.prefix == "Q" and x.resolved:
                    raise Refused(f"report line {d.line}: {x.id} is a resolved question and cannot be merged")
            idea.remove_entry(a)
            idea.history.append(HistoryRow(a.id, b.id, "merged", today, f'{d.reason} (was: "{a.headline}")'))
            # G§5: notes that count each, and take-down links, go to the kept entry, in order.
            for t in a.tail:
                if (isinstance(t, Note) and t.kind in grammar.CUMULATIVE_NOTES) or (
                    isinstance(t, Link)
                    and (
                        t.name == "invalidates"
                        or (t.name == "kills" and any(r.idea and r.idea != idea.id for r in t.refs))
                    )
                ):
                    b.tail.append(t)
        elif k == "answer":
            q = live_subject(d, d.entry)
            if q.prefix != "Q" or q.resolved or not idea.is_standing(q.id):
                raise Refused(f"report line {d.line}: answer needs an open question; {q.id} is not one")
            by = d.by
            if not by.idea or by.idea == idea.id:
                by = Ref(local(by.entry), None)
                end, _ = idea.follow(by.entry)
                if end in (None, "-") or not idea.is_standing(end) or prefix_of(end) not in ("I", "CN"):
                    raise Refused(
                        f"report line {d.line}: {q.id} can be answered only by a standing insight or "
                        f"conclusion; {by.entry} is not one"
                    )
            else:
                other = load(by.idea)
                if other is None:
                    raise Refused(f"report line {d.line}: {by.idea} does not exist")
                end, _ = other.follow(by.entry)
                if end in (None, "-") or not other.is_standing(end) or prefix_of(end) not in ("I", "CN"):
                    raise Refused(f"report line {d.line}: {by} is not a standing insight or conclusion")
            link = Link("answered by", [by])
            q.tail.append(link)
            written.append((d.line, q, link))
            idea.set_resolved(q, resolved=True)
            res.progress = True
        elif k == "link":
            e = live_subject(d, d.entry)
            rule = grammar.LINKS[d.name]
            if rule.on is not None and e.prefix not in rule.on:
                raise Refused(f"report line {d.line}: '{d.name}' is not allowed on a {_kind(e.prefix)} ({e.id})")
            link = Link(d.name, d.refs)
            e.tail.append(link)
            written.append((d.line, e, link))
        elif k == "confirm":
            e = live_subject(d, d.entry)
            if e.prefix != "CN" or not idea.is_standing(e.id):
                raise Refused(f"report line {d.line}: confirm needs a standing conclusion; {e.id} is not one")
            e.tail.append(Note("confirmed by", today, person=d.person))
        elif k == "prioritize":
            e = live_subject(d, d.entry)
            if e.prefix != "R" or not idea.is_standing(e.id):
                raise Refused(f"report line {d.line}: prioritize needs a standing requirement; {e.id} is not one")
            if idea.priority(e) == d.priority:
                raise Refused(f"report line {d.line}: {e.id} already has priority {d.priority}")
            e.tail.append(Note("priority", today, value=d.priority, reason=d.reason))
        elif k == "risk":
            e = live_subject(d, d.entry)
            if e.prefix != "RK" or not idea.is_standing(e.id):
                raise Refused(f"report line {d.line}: {e.id} is not a standing risk")
            if d.state in ("open", "mitigated", "accepted"):
                if idea.risk_state(e) == d.state:
                    raise Refused(f"report line {d.line}: {e.id} is already {d.state}")
                e.tail.append(Note("state", today, value=d.state, person=d.fields.get("person"), reason=d.reason))
            elif d.state == "closed":
                idea.remove_entry(e)
                idea.history.append(HistoryRow(e.id, "-", "closed", today, f'{d.reason} (was: "{e.headline}")'))
            else:  # happened
                caused = local(d.caused)
                c = idea.get(caused)
                if c is None or c is e or not idea.is_standing(caused):
                    raise Refused(
                        f"report line {d.line}: a risk that happened must name a standing entry of "
                        f"{idea.id} that it caused; {caused} is not one"
                    )
                idea.remove_entry(e)
                idea.history.append(HistoryRow(e.id, caused, "happened", today, f'{d.reason} (was: "{e.headline}")'))

    # Step 5: rewrite this report's links to entries this report moved; check targets; set aside.
    aside: list[tuple[int, str, str, str]] = []
    for ln, e, link in written:
        link.refs = [Ref(local(r.entry), None) if (r.entry and not r.idea) else r for r in link.refs]
        rule = grammar.LINKS[link.name]
        for r in link.refs:
            if r.entry is None:
                if not rule.idea_ok or r.idea != idea.id:
                    raise Refused(
                        f"report line {ln}: '{link.name}' cannot point to {r.idea}"
                        + ("; it may name only this idea's own ID" if rule.idea_ok else "")
                    )
                continue
            if r.idea and r.idea != idea.id:
                if not rule.cross:
                    raise Refused(
                        f"report line {ln}: '{link.name}' must point into this idea, not {r.idea}"
                        + ("; a resolved idea's entry is killed with **kill**" if link.name == "kills" else "")
                    )
                other = load(r.idea)
                if other is None:
                    raise Refused(f"report line {ln}: {r.idea} does not exist")
                if not other.is_allocated(r.entry):
                    raise Refused(f"report line {ln}: {r.entry} is not an entry of {r.idea}")
                tidea, end = other, other.follow(r.entry)[0]
            else:
                if not idea.is_allocated(r.entry):
                    raise Refused(f"report line {ln}: {r.entry} is not an entry of {idea.id}")
                tidea, end = idea, idea.follow(r.entry)[0]
            if end == "-":
                raise Refused(f"report line {ln}: {r} was a risk that was closed; a link cannot point to it")
            if end is None:
                raise Refused(f"report line {ln}: {r} cannot be followed to a live entry")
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
            if rule.sets_aside:
                if end == e.id:
                    raise Refused(f"report line {ln}: a link cannot set aside its own entry")
                if not tidea.is_standing(end):
                    raise Refused(f"report line {ln}: '{link.name}' needs standing targets; {end} is not standing")
                aside.append((ln, end, "killed" if link.name == "kills" else "superseded", e.id))
    for ln, target, op, by in aside:
        t = idea.entry(target)
        if t.notes("set aside") and any(n.date == today and n.by == by for n in t.notes("set aside")):
            continue
        if not idea.is_standing(target):
            raise Refused(f"report line {ln}: {target} is already set aside")
        t.tail.append(Note("set aside", today, by_op=op, by=by))
    res.set_aside = [target for _, target, _, _ in aside]

    # The take-downs' `contradicts` precondition, once this report's links are written.
    for d, subject, end in pending:
        sub_id = idea.follow(local(subject))[0]
        old = orig_load(d.idea) if orig_load else None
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

    # Step 6: reopen and re-add.
    stood_before = {q.id: before.answer_stands(q, orig_load) for q in before.sections["Qr"]}
    for q in list(idea.sections["Qr"]):
        if idea.answer_stands(q, load):
            continue
        ref = idea.latest_answer(q)
        cross = ref is not None and ((ref.idea and ref.idea != idea.id) or idea.answer_taken_down(ref, load))
        if ref is not None and (stood_before.get(q.id) or cross):  # a resolved question has an answer
            idea.set_resolved(q, resolved=False)
            q.tail.append(Note("reopened", today, ref=idea.answer_now(ref, load)))
            res.reopened.append(q.id)
    res.reopened.sort(key=lambda i: int(i.split("-")[1]))
    readded_from = {
        e.provenance.from_refs[0].entry
        for e in idea.entries()
        if e.provenance.kind == "derived" and len(e.provenance.from_refs) == 1
    }
    for row in [r for r in before.history if r.op == "pruned"]:
        was = before.answer_entity_stands(Ref(row.new, None), orig_load)
        now = idea.answer_entity_stands(Ref(row.new, None), load)
        taken = not now and idea.answer_taken_down(Ref(row.new, None), load)
        if (was or taken) and not now and row.old not in readded_from:
            readded_from.add(row.old)
            from .document import Provenance

            nid = f"Q-{idea.next_number('Q')}"
            q = Entry(
                nid,
                row.note,
                Provenance("derived", from_refs=[Ref(row.old, None)], date=today),
                [],
                [Note("reopened", today, ref=idea.answer_now(Ref(row.new, None), load))],
            )
            idea.add_entry(q)
            res.readded.append({"id": nid, "from": row.old})

    # Step 7: the header (G§7).
    h = idea.header
    h["updated"] = today
    h["update_count"] += 1
    if res.progress:
        h["reports_since_progress"] = 0
        h["last_progress"] = today
    else:
        h["reports_since_progress"] += 1
    added = len(idea.history) - len(before.history)
    h["movements"] += sum(1 for r in idea.history[len(before.history) :] if r.op in grammar.MOVE_OPERATIONS)
    del added

    # Step 8: every invariant for this idea, for each idea a take-down changed, and
    # invariant 12 for each idea named by a take-down link before or after the report.
    problems = check_idea(idea, load)
    bad = failures(problems)
    if bad:
        raise Refused("the report would break " + bad[0].message, "fix the report; nothing was written", problem=bad[0])
    for oid, other in copies.items():
        bad = failures(check_idea(other, load))
        if bad:
            raise Refused(
                f"the report would break, in {oid}, " + bad[0].message,
                "fix the report; nothing was written",
                problem=bad[0],
            )
    named: list[str] = []
    for x in (before, idea):
        for e in x.entries():
            for link in e.links():
                if link.name == "invalidates" or link.name == "kills":
                    named += [r.idea for r in link.refs if r.idea and r.idea != idea.id]
    for oid in dict.fromkeys(named):
        if oid in copies:
            continue
        other = load(oid)
        if other is None:
            continue
        bad = failures(take_down_problems(other, load))
        if bad:
            raise Refused(
                f"the report would break, in {oid}, " + bad[0].message,
                "fix the report; nothing was written",
                problem=bad[0],
            )
    res.warnings = [p.message for p in problems if p.severity == "warning"]

    if gate is not None:
        gate(idea, res, load)
    # OQ7: a report that confirms a conclusion needs an idea with no open conflict.
    confirming = report.confirms()
    if confirming and conflicts:
        open_conflicts = idea.open_conflicts(load, others)
        if open_conflicts:
            raise Refused(conflict_message(idea.id, open_conflicts, load), line=confirming[0][0])
    res.others_written = list(copies.values())
    return idea, res


def _take_down(
    d: Directive,
    idea: Idea,
    before: Idea,
    load: Load,
    copies: dict[str, Idea],
    local: Callable[[str], str],
    live_subject: Callable[[Directive, str], Entry],
    today: str,
    res: Result,
    pending: list[tuple[Directive, str, str]],
) -> None:
    """A take-down from another idea (G§5): change a copy of the resolved idea it names."""
    where = f"report line {d.line}"
    if d.idea == idea.id:
        raise Refused(f"{where}: {idea.id} is active; settle the conflict there with a move")
    other = load(d.idea)
    if other is None:
        raise Refused(f"{where}: {d.idea} does not exist")
    if other.status == "active":
        raise Refused(f"{where}: {d.idea} is active; settle the conflict there with a move")
    if other.status != "resolved":
        raise Refused(f"{where}: {d.idea} is {other.status}; an archived idea holds no open conflict")
    end, _ = other.follow(d.entry)
    if end in (None, "-") or not other.is_standing(end):
        raise Refused(f"{where}: {d.entry} in {d.idea} is not standing")
    old_prefix = prefix_of(end)
    if old_prefix not in grammar.TAKE_DOWNS[d.kind]:
        raise Refused(f"{where}: {end} is {_a(_kind(old_prefix))}; use {take_down_verbs(old_prefix)}")
    if before.get(d.by) is None and local(d.by) == d.by:
        end_by, _ = before.follow(d.by)
        raise Refused(
            f"{where}: the entry that takes down must already be in {idea.id}; "
            + (f"{d.by} is no longer live" if end_by else f"{d.by} is not one of its entries")
        )
    subject = live_subject(d, d.by)
    if subject.prefix not in ("I", "A") or not idea.is_standing(subject.id):
        raise Refused(
            f"{where}: the entry that takes down must be a standing insight or assumption of "
            f"{idea.id}; {subject.id} is not one"
        )
    if d.idea not in copies:
        copies[d.idea] = copy.deepcopy(other)
    c = copies[d.idea]
    old = c.entry(end)
    how = {"invalidate": "invalidated", "kill": "killed", "close": "closed"}[d.kind]
    rested_on_by = [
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
    answers = [
        q.id
        for q in c.sections["Qr"]
        if (lambda ref: ref is not None and (not ref.idea or ref.idea == c.id) and c.follow(ref.entry)[0] == end)(
            c.latest_answer(q)
        )
    ]
    answers += [row.old for row in c.history if row.op == "pruned" and c.follow(row.new)[0] == end]
    if d.kind == "invalidate":
        subject.tail.append(Link("invalidates", [Ref(end, d.idea)]))
        old.tail.append(Note("invalidated by", today, ref=Ref(subject.id, idea.id)))
        res.changed.append((subject.id, f"invalidates {end} in {d.idea}", d.line))
    elif d.kind == "kill":
        subject.tail.append(Link("kills", [Ref(end, d.idea)]))
        old.tail.append(Note("set aside", today, by_op="killed", by=subject.id, by_idea=idea.id))
        res.changed.append((subject.id, f"kills {end} in {d.idea}", d.line))
    else:
        c.remove_entry(old)
        c.history.append(HistoryRow(end, "-", "closed", today, f'{d.reason} (was: "{old.headline}")'))
    c.resolution.append(f"{today} · {how} · {end} by {subject.id} in {idea.id} · {d.reason}")
    c.header["updated"] = today
    res.taken_down.append({"entry": f"{end} in {d.idea}", "how": how, "rested_on_by": rested_on_by, "answers": answers})
    pending.append((d, subject.id, end))


def prunable(idea: Idea, load: Load | None = None) -> list[str]:
    """Questions `prune` would accept: resolved, answered from this idea, answer standing."""
    out: list[str] = []
    for q in idea.sections["Qr"]:
        ref = idea.latest_answer(q)
        if ref is not None and (not ref.idea or ref.idea == idea.id) and idea.answer_stands(q, load):
            out.append(q.id)
    return out
