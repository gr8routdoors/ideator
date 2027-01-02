"""Applying a report to an idea: the eight steps of G§10."""

from __future__ import annotations

import copy
import re
from collections.abc import Callable, Iterable
from typing import TYPE_CHECKING, Any
from typing import Callable as RuntimeCallable

from . import citations, closure, flaws, grammar
from .check import Problem, check_idea, failures, take_down_problems
from .citations import Citation
from .document import (
    Entry,
    HistoryRow,
    Idea,
    Link,
    Load,
    Node,
    Note,
    Provenance,
    PrunedFlaw,
    Ref,
    Traced,
    fix_kind_of,
    fix_stands_for,
    prefix_of,
)
from .matching import BadMatch, SourceMatch, match_sources
from .report import Directive, NewEntry, Report

if TYPE_CHECKING:
    from .store import Store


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
        self.sources: list[SourceMatch] = []  # what each staged source that is cited became (release 5)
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
        # Release 3: {"flaw", "type", "target", "now"} for each target of an open Flaw this
        # report left not standing; the Flaws whose fix stopped standing, reopened or re-added.
        self.fixable: list[dict[str, str]] = []
        self.reopened_flaws: list[str] = []
        self.readded_flaws: list[dict[str, str]] = []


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
    if k == "flaw":
        return f"fixed by {d.by}" if d.state == "fixed" else d.state
    if k == "withdraw":
        return "withdrawn"  # `_name_dependents` adds the entries left citing it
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
    flaw_condition: bool = True,
    store: Store | None = None,
    staged: bool = False,
) -> tuple[Idea, Result]:
    """Apply `report` to a copy of `idea` (see `_apply_report`). On refusal, the exception's
    `result` holds the Result as far as it got (`assigned`, `changed`, `moved`), so a staging
    file can trace the refusal to an item (idea-import.md, Phase 3, step 12). `store`, when
    given, lets the Flaw condition find the other ideas whose Flaws target the dependency set,
    and Effects name the entries of other ideas left citing a withdrawn entry. `staged` says
    the report is made from a staging file, the only place a `withdraw` comes from (release 4)."""
    res = Result()
    try:
        return _apply_report(
            res,
            idea,
            report,
            reconcile=reconcile,
            orig_load=load,
            today=today,
            others=others,
            gate=gate,
            flaw_condition=flaw_condition,
            store=store,
            staged=staged,
        )
    except Refused as ex:
        if getattr(ex, "result", None) is None:
            ex.result = res
        raise


def _apply_report(
    res: Result,
    idea: Idea,
    report: Report,
    *,
    reconcile: bool,
    orig_load: Load | None,
    today: str,
    others: Iterable[str],
    gate: Gate | None,
    flaw_condition: bool,
    store: Store | None,
    staged: bool,
) -> tuple[Idea, Result]:
    """Apply `report` (a parsed Report) to a copy of `idea`. Return (new idea, Result).

    Raise Refused naming the report line and the rule; nothing is changed on refusal.
    A take-down from another idea changes a copy of the resolved idea it names; from then
    on `load` returns the copy, and `Result.others_written` lists it. `others` names the
    active and resolved ideas whose `contradicts` links (release 2) or `targets` links into
    this idea count for the Flaw condition. `gate(idea, result, load)`, when given, is called
    with the applied copy just before the Flaw condition: the record gates of a confirming
    report read the idea as the report leaves it ("Gates"), and may refuse. With
    `flaw_condition` false, the Flaw condition is not applied (a full check prepared for a
    confirmation).
    """
    _refuse_unless_changeable(idea, report, reconcile=reconcile, staged=staged)
    changed = copy.deepcopy(idea)
    mapping = _number_placeholders(changed, report.placeholders)
    res.assigned = dict(mapping)
    _refuse_lost_citations(idea, report)
    res.sources = _match_sources(changed, report)
    rep = report.renumber({**mapping, **{match.staged: match.source for match in res.sources}})
    run = _Run(changed, idea, orig_load, today, res)
    _file_new_entries(run, rep.new_entries)
    for d in rep.directives:
        _apply_directive(run, d)
    _set_aside(run, _check_written_links(run))
    _check_fixes(run)
    _check_take_downs_settle_contradictions(run)
    _reopen_questions(run)
    _readd_pruned_questions(run)
    _reopen_flaws(run)
    _readd_pruned_flaws(run)
    _list_fixable(run)
    _name_dependents(run, store)
    _update_header(run)
    _check_invariants(run)
    if gate is not None:
        gate(run.idea, res, run.load)
    if flaw_condition:
        _refuse_legacy_conflict(run, report.confirms(), others)
        _refuse_open_flaws(run, report.confirms(), others, store)
    res.others_written = list(run.copies.values())
    return run.idea, res


class _Run:
    """One application of a report: the copy it changes, and what it has done so far."""

    __slots__ = (
        "aside_by",
        "before",
        "copies",
        "fixes",
        "idea",
        "orig_load",
        "pending",
        "res",
        "today",
        "withdrawn",
        "written",
    )

    def __init__(self, idea: Idea, before: Idea, orig_load: Load | None, today: str, res: Result) -> None:
        self.idea = idea
        self.before = before
        self.orig_load = orig_load
        self.today = today
        self.res = res
        self.copies: dict[str, Idea] = {}  # idea ID -> changed copy of a resolved idea
        # (line, entry, Link) for each link this report writes
        self.written: list[tuple[int, Entry, Link]] = []
        # (directive, subject, end) for take-downs whose `contradicts` precondition is checked after step 5
        self.pending: list[tuple[Directive, str, str]] = []
        # (directive, Flaw, its new `fixed by` note) for each fix, checked once the report is applied
        self.fixes: list[tuple[Directive, Entry, Note]] = []
        # each entry this report's `kills` and `supersedes` links set aside -> the entry whose link did
        self.aside_by: dict[Node, Node] = {}
        # report line -> the entry this report's `withdraw` on that line withdrew (release 4)
        self.withdrawn: dict[int, str] = {}

    @property
    def new_ids(self) -> set[str]:
        """The entries this report creates."""
        return set(self.res.assigned.values())

    def load(self, idea_id: str) -> Idea | None:
        if idea_id in self.copies:
            return self.copies[idea_id]
        if idea_id == self.idea.id:
            return self.idea  # the idea as this report changes it
        return self.orig_load(idea_id) if self.orig_load else None

    def local(self, ident: str) -> str:
        while ident in self.res.moved:
            ident = self.res.moved[ident]
        return ident

    def is_existing(self, d: Directive) -> bool:
        return getattr(d, "entry", None) not in self.new_ids

    def where_now(self, ident: str) -> str:
        end, _ = self.idea.follow(ident)
        if end == "-":
            return f"{ident} is no longer live: {_ended(self.idea, ident)}"
        if end is None:
            return f"{ident} is not an entry of {self.idea.id}"
        return f"{ident} is no longer live; its content is now {end}"

    def shown(self, ident: str) -> str:
        """An entry as the report names it: a new entry by its placeholder."""
        return next((ph for ph, real in self.res.assigned.items() if real == ident), ident)

    def withdrawn_here(self, r: Ref) -> str | None:
        """The entry of this idea this report withdrew that `r`, followed forward, ends at."""
        if r.entry is None or (r.idea and r.idea != self.idea.id):
            return None
        ident = self.idea.withdrawn_as(r.entry)
        return ident if ident in self.withdrawn.values() else None

    def live_subject(self, d: Directive, ident: str) -> Entry:
        cur = self.local(ident)
        e = self.idea.get(cur)
        if e is None:
            raise Refused(f"report line {d.line}: {self.where_now(cur)}")
        return e


def _ended(idea: Idea, ident: str) -> str:
    """Why an identifier that follows to `-` is no longer live."""
    if idea.withdrawn(ident):
        return "it was withdrawn"
    _end, path = idea.follow(ident)
    return "it was a Flaw that was rejected" if path[-1:] == ["rejected"] else "it was a risk that was closed"


def _refuse_unless_changeable(idea: Idea, report: Report, *, reconcile: bool, staged: bool) -> None:
    if idea.status != "active":
        raise Refused(
            f"{idea.id} is {idea.status}; only an active idea can change",
            f"run `idea restore {idea.id}` first if the person wants to reopen it",
        )
    withdraws = [d for d in report.directives if d.kind in grammar.STAGED_ONLY_DIRECTIVES]
    if withdraws and not staged:
        raise Refused(
            f"report line {withdraws[0].line}: 'withdraw' is accepted only from a staging file, at its merge",
            f"stage it: `idea stage {idea.id}` with the withdraw among the changes, "
            f"or `idea stage {idea.id} --withdraw-from IMPORT-NNN`",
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


def _match_sources(idea: Idea, report: Report) -> list[SourceMatch]:
    """Give the idea each staged source that an item of the report cites (release 5)."""
    first_cited: dict[str, int] = {}
    for reported in report.citations():
        first_cited.setdefault(reported.citation.cited.source, reported.line)
    staged = sorted((s.source for s in report.sources if s.source.id in first_cited), key=lambda s: s.number)
    last_read: dict[str, str] = {}
    for citation in (c for e in idea.entries() for c in e.passages()):
        last_read[citation.cited.source] = max(citation.date, last_read.get(citation.cited.source, ""))
    try:
        return match_sources(idea.sources, staged, last_read)
    except BadMatch as ex:
        raise Refused(f"report line {first_cited[ex.staged]}: {ex.message}") from ex


def _refuse_lost_citations(idea: Idea, report: Report) -> None:
    """A staged entry that corrects one of the idea's can repeat its citations, as long as one still
    has them: the idea may have changed since, and then `S-1` can be another document."""
    there: list[Citation] | None = None
    for reported in report.citations():
        citation = reported.citation
        if reported.is_cite or citation.names_document or citations.is_staged(citation.cited.source):
            continue
        if there is None:
            there = [c for e in idea.entries() for c in citations.carried(e.passages())]
        if citation not in there:
            raise Refused(
                f"report line {reported.line}: {reported.entry} repeats the citation '{citation.render()}', and no "
                f"entry of {idea.id} has it any more",
                f"give {reported.entry} a citation of a staged source, or leave it out",
            )


def _file_new_entries(run: _Run, new_entries: list[NewEntry]) -> None:
    """G§10 step 3: file new entries."""
    for ne in new_entries:
        e = Entry(ne.placeholder, ne.headline, ne.provenance, ne.body, [], flaw_type=ne.flaw_type)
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
    if e.prefix == "FL":
        raise Refused(f"report line {d.line}: {e.id} is a Flaw; a Flaw is never cited from a document")
    if not run.idea.is_standing(e.id):
        aside_note = e.latest_note("set aside")
        why = "discarded" if e.prefix == "D" else f"set aside by {aside_note.by}" if aside_note else "taken down"
        raise Refused(f"report line {d.line}: {e.id} is not standing ({why}); cite needs a standing entry")
    before = run.before.get(d.entry)
    if err := citations.replacement_error(d.citation, before.passages() if before else []):
        raise Refused(f"report line {d.line}: {err}")
    _add_citation(e, d.citation, len(before.passages()) if before else 0)


def _add_citation(e: Entry, citation: Citation, earlier: int) -> None:
    """Add a citation to an entry that had `earlier` ones before this import. One that takes the place
    of some goes right after those, because it leaves what this import adds as it is."""
    at = len(e.tail)
    if citation.in_place_of is not None:
        cited = [(i, t.citation) for i, t in enumerate(e.tail) if isinstance(t, Note) and t.citation]
        added = cited[earlier - (1 if e.provenance.citation else 0) :]
        at = next((i for i, c in added if c.in_place_of is None), at)
    e.tail.insert(at, Note.also_in(citation))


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
    run.res.moved[old_id] = new_id
    if run.is_existing(d):
        run.res.changed.append((d.entry, f"{d.op} to {new_id}", d.line))
    if to == "CN" and d.op == "promoted":
        run.res.progress = True


def _refuse_illegal_move(d: Directive, e: Entry) -> None:
    frm, to = e.prefix, d.target
    if frm == "FL":
        raise Refused(f"report line {d.line}: {e.id} is a Flaw: fix, accept or reject it")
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
    _refuse_merging_a_contradiction(run, d, a, b)
    idea.remove_entry(a)
    idea.history.append(HistoryRow(a.id, b.id, "merged", run.today, f'{d.reason} (was: "{a.headline}")'))
    # G§5: its citations, notes that count each, and take-down links go to the kept entry, in order.
    b.tail.extend(Note.also_in(c) for c in citations.carried(a.passages()))
    b.tail.extend(t for t in a.tail if _carried_by_merge(t, idea.id))


def _refuse_bad_merge(idea: Idea, d: Directive, a: Entry, b: Entry) -> None:
    if a is b:
        raise Refused(f"report line {d.line}: an entry cannot be merged into itself")
    for x in (a, b):
        if x.prefix == "FL":
            raise Refused(f"report line {d.line}: {x.id} is a Flaw: fix, accept or reject it")
    if a.prefix != b.prefix:
        raise Refused(f"report line {d.line}: merge joins entries of one kind; {a.id} and {b.id} differ")
    for x in (a, b):
        if not idea.is_standing(x.id):
            raise Refused(f"report line {d.line}: merge needs standing entries; {x.id} is not standing")
        if x.prefix == "Q" and x.resolved:
            raise Refused(f"report line {d.line}: {x.id} is a resolved question and cannot be merged")


def _refuse_merging_a_contradiction(run: _Run, d: Directive, a: Entry, b: Entry) -> None:
    """G§5: merging never joins the two targets of an open contradiction."""
    idea = run.idea
    both = {(idea.id, a.id), (idea.id, b.id)}
    for fl in idea.open_flaws():
        if fl.flaw_type == "contradiction" and idea.target_ends(fl.targets(), run.load) == both:
            raise Refused(
                f"report line {d.line}: {fl.id} records that {a.id} and {b.id} contradict; fix or reject {fl.id} first"
            )


def _carried_by_merge(t: Link | Note, idea_id: str) -> bool:
    if isinstance(t, Note):
        return t.kind in grammar.CUMULATIVE_NOTES and t.citation is None
    return t.name == "invalidates" or (t.name == "kills" and any(r.idea and r.idea != idea_id for r in t.refs))


def _answer(run: _Run, d: Directive) -> None:
    idea = run.idea
    q = run.live_subject(d, d.entry)
    if q.prefix != "Q" or not idea.is_standing(q.id) or (q.resolved and not _answer_withdrawn_here(run, q)):
        raise Refused(f"report line {d.line}: answer needs an open question; {q.id} is not one")
    link = Link("answered by", [_answering_ref(run, d, q)])
    q.tail.append(link)
    run.written.append((d.line, q, link))
    idea.set_resolved(q, resolved=True)
    run.res.progress = True


def _answer_withdrawn_here(run: _Run, q: Entry) -> bool:
    """Release 4: a resolved question whose answer stopped standing earlier in this report,
    which *answer* answers again (with no `reopened` note)."""
    stood = run.before.get(q.id) is not None and run.before.answer_stands(q.id, run.orig_load)
    return stood and not run.idea.answer_stands(q, run.load)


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
    if e.prefix == "FL":
        _refuse_unless_targets_can_grow(run, d, e)
    rule = grammar.LINKS[d.name]
    if rule.on is not None and e.prefix not in rule.on:
        raise Refused(f"report line {d.line}: '{d.name}' is not allowed on a {_kind(e.prefix)} ({e.id})")
    link = Link(d.name, d.refs)
    e.tail.append(link)
    run.written.append((d.line, e, link))


def _refuse_unless_targets_can_grow(run: _Run, d: Directive, fl: Entry) -> None:
    """G§4: a Flaw carries only `targets` links, and only an open Flaw other than a
    contradiction gains targets after it is raised."""
    where = f"report line {d.line}"
    if d.name != "targets":
        raise Refused(f"{where}: {fl.id} is a Flaw; a Flaw carries only 'targets' links")
    if fl.flaw_type == "contradiction":
        raise Refused(f"{where}: {fl.id} is a contradiction: its two targets are fixed when it is raised")
    if fl.fixed:
        raise Refused(f"{where}: {fl.id} is fixed: it gains no targets")
    if run.idea.flaw_state(fl) == "accepted":
        raise Refused(f"{where}: {fl.id} is accepted: it gains no targets")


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


def _flaw(run: _Run, d: Directive) -> None:
    """G§5: fix, accept, withdraw the acceptance of, or reject a Flaw."""
    fl = run.live_subject(d, d.entry)
    if fl.prefix != "FL":
        raise Refused(f"report line {d.line}: {fl.id} is not a Flaw")
    if fl.fixed:
        raise Refused(f"report line {d.line}: {fl.id} is fixed: it is settled, and is pruned or reopens")
    _FLAW_CHANGES[d.state](run, d, fl)


def _fix_flaw(run: _Run, d: Directive, fl: Entry) -> None:
    """Move the Flaw into Fixed with a `fixed by` note; the fix is checked once the report is
    applied (`_check_fixes`)."""
    if run.idea.flaw_state(fl) == "accepted":
        raise Refused(
            f"report line {d.line}: {fl.id} is accepted; withdraw the acceptance first (**flaw {fl.id} → open**)"
        )
    by = d.by if d.by.idea and d.by.idea != run.idea.id else Ref(run.local(d.by.entry), None)
    note = Note("fixed by", run.today, person=d.person, reason=d.reason, ref=by)
    fl.tail.append(note)
    run.idea.set_fixed(fl, fixed=True)
    run.fixes.append((d, fl, note))
    run.res.progress = True


def _accept_flaw(run: _Run, d: Directive, fl: Entry) -> None:
    if fl.flaw_type == "contradiction":
        raise Refused(f"report line {d.line}: {fl.id} is a contradiction and cannot be accepted; fix or reject it")
    if run.idea.flaw_state(fl) == "accepted":
        raise Refused(f"report line {d.line}: {fl.id} is already accepted")
    fl.tail.append(Note("state", run.today, value="accepted", person=d.person, reason=d.reason))


def _withdraw_acceptance(run: _Run, d: Directive, fl: Entry) -> None:
    if run.idea.flaw_state(fl) != "accepted":
        raise Refused(f"report line {d.line}: {fl.id} is open; '→ open' withdraws an acceptance")
    fl.tail.append(Note("state", run.today, value="open", person=d.person, reason=d.reason))


def _reject_flaw(run: _Run, d: Directive, fl: Entry) -> None:
    """The Flaw leaves the file, into a `rejected` History row that keeps what it said."""
    run.idea.remove_entry(fl)
    was = PrunedFlaw.of("", fl).summary
    run.idea.history.append(HistoryRow(fl.id, "-", "rejected", run.today, f'{d.person}: {d.reason} (was: "{was}")'))


_FLAW_CHANGES: dict[str, RuntimeCallable[[_Run, Directive, Entry], None]] = {
    "fixed": _fix_flaw,
    "accepted": _accept_flaw,
    "open": _withdraw_acceptance,
    "rejected": _reject_flaw,
}


def _withdraw(run: _Run, d: Directive) -> None:
    """Release 4: remove an entry that should never have been there, with its links and notes,
    into a `withdrawn` History row; what rested on it is handled as for any entry that stops
    standing (G§10 step 6)."""
    idea = run.idea
    e = run.live_subject(d, d.entry)
    _refuse_bad_withdraw(run, d, e)
    idea.remove_entry(e)
    idea.history.append(HistoryRow(e.id, "-", "withdrawn", run.today, f'{d.person}: {d.reason} (was: "{e.headline}")'))
    run.withdrawn[d.line] = e.id


def _refuse_bad_withdraw(run: _Run, d: Directive, e: Entry) -> None:
    """The preconditions of a withdraw ("Correcting imports")."""
    why = withdraw_refusal(run.idea, e)
    if why is not None:
        raise Refused(f"report line {d.line}: {why}")


def withdraw_refusal(idea: Idea, e: Entry) -> str | None:
    """Why a live entry cannot be withdrawn, or None: a Flaw (rejected instead), a question
    forked to another idea (invariant 9 there), an entry of a take-down in either direction
    (invariant 12 here or in the other idea)."""
    if e.prefix == "FL":
        return f"{e.id} is a Flaw; a Flaw is rejected instead: **flaw {e.id} → rejected**"
    forked = [str(r) for r in _refs_of(e, "forked to")]
    if forked:
        return (
            f"{e.id} was forked to {', '.join(forked)}; withdrawing it would leave that idea's "
            "'forked from' without a match"
        )
    took_down = [
        str(r)
        for link in e.links()
        if link.name in ("invalidates", "kills")
        for r in link.refs
        if r.idea and r.idea != idea.id
    ]
    if took_down:
        return (
            f"{e.id} took down {', '.join(took_down)} while that idea was resolved; "
            "withdrawing it would leave the take-down without the entry that made it"
        )
    by = [n.ref.idea for n in e.notes("invalidated by") if n.ref is not None] + [
        n.by_idea for n in e.notes("set aside") if n.by_idea and n.by_idea != idea.id
    ]
    if by:
        return (
            f"{e.id} was taken down from {by[0]} while that idea was resolved; "
            "withdrawing it would break that idea's record of the take-down"
        )
    return None


def _refs_of(e: Entry, name: str) -> list[Ref]:
    return [r for link in e.links(name) for r in link.refs]


_DIRECTIVES: dict[str, RuntimeCallable[[_Run, Directive], None]] = {
    "cite": _cite,
    "move": _move,
    "merge": _merge,
    "answer": _answer,
    "link": _link,
    "confirm": _confirm,
    "prioritize": _prioritize,
    "risk": _risk,
    "flaw": _flaw,
    "withdraw": _withdraw,
}


def _check_written_links(run: _Run) -> list[tuple[int, str, str, str]]:
    """G§10 step 5: rewrite this report's links to entries this report moved and check their
    targets. Return the set-asides they make: (line, target, operation, by)."""
    aside: list[tuple[int, str, str, str]] = []
    for ln, e, link in run.written:
        if link.name == "targets":
            _check_targets_link(run, ln, e, link)
            continue
        link.refs = [Ref(run.local(r.entry), None) if (r.entry and not r.idea) else r for r in link.refs]
        rule = grammar.LINKS[link.name]
        for r in link.refs:
            if r.entry is None:
                _check_idea_target(run.idea, ln, link, r)
                continue
            _refuse_link_to_withdrawn(run, ln, e, r)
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
        raise Refused(f"report line {ln}: {r} is no longer live ({_ended(tidea, entry)}); a link cannot point to it")
    if end is None:
        raise Refused(f"report line {ln}: {r} cannot be followed to a live entry")
    return tidea, end


def _refuse_link_to_withdrawn(run: _Run, ln: int, holder: Entry, r: Ref) -> None:
    """Release 4: a link to an entry the same report withdraws is refused; a correction either
    supersedes the entry or withdraws it, not both."""
    withdrawn = run.withdrawn_here(Ref(run.local(r.entry), None) if r.entry and not r.idea else r)
    if withdrawn is not None:
        raise Refused(f"report line {ln}: {run.shown(holder.id)} links to {r.entry}, which this import withdraws")


def _check_targets_link(run: _Run, ln: int, fl: Entry, link: Link) -> None:
    """G§4: a `targets` link names its targets as they stood when the report began (a Flaw is
    about what it read), so it is not rewritten through this report's moves; an entry the
    report adds is read as the report leaves it."""
    for r in link.refs:
        if r.entry is None:
            _check_idea_target(run.idea, ln, link, r)
            continue
        _refuse_link_to_withdrawn(run, ln, fl, r)
        before = not (r.idea and r.idea != run.idea.id) and run.before.is_allocated(r.entry)
        if before:
            tidea, end = run.before, run.before.live_end(r.entry)
            if end is None:
                raise Refused(f"report line {ln}: {r} cannot be followed to a live entry")
        else:
            tidea, end = _link_target(run, ln, link, r, r.entry)
        _check_target_kind(ln, link, fl, r, end)
        _check_flaw_target(run, ln, fl, r, tidea, end)


def _check_flaw_target(run: _Run, ln: int, fl: Entry, r: Ref, tidea: Idea, end: str) -> None:
    """G§4: a Flaw targets standing entries; only a contradiction, an entry of another active
    or resolved idea."""
    if tidea.id != run.idea.id and fl.flaw_type != "contradiction":
        raise Refused(
            f"report line {ln}: {fl.id} is {_a(fl.flaw_type or 'Flaw')}; only a contradiction targets another idea"
        )
    if tidea.status not in ("active", "resolved"):
        raise Refused(f"report line {ln}: {r} is in {tidea.id}, which is {tidea.status}; a Flaw cannot target it")
    # Standing when written: before this report's directives (a contradiction recorded with the
    # take-down that settles it), or once they are applied (an entry this report adds).
    if not tidea.is_standing(end) and not _stands(run.before.traced(r, run.orig_load)):
        raise Refused(f"report line {ln}: 'targets' needs standing entries; {r} is not standing")


def _check_target_kind(ln: int, link: Link, e: Entry, r: Ref, end: str) -> None:
    rule = grammar.LINKS[link.name]
    kind = prefix_of(end)
    if kind == "FL":
        raise Refused(f"report line {ln}: {r} is a Flaw; no link points to a Flaw")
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
    run.aside_by = {(run.idea.id, target): (run.idea.id, by) for _, target, _, by in aside}


def _check_fixes(run: _Run) -> None:
    """ "Fixing a Flaw": each fix is (a) a change made in this report that stands, or (b) a
    target taken down; a contradiction only (b). The note keeps the fix followed forward."""
    idea, load = run.idea, run.load
    for d, fl, note in run.fixes:
        fix = note.ref or Ref()
        end = idea.traced(fix, load)
        if end is None:
            raise Refused(f"report line {d.line}: {fix} cannot be followed to an entry")
        if fix_kind_of(idea, fix, fl.targets(), load) == "a":
            _check_change_fixes(run, d, fl, fix)
        note.ref = Ref(end.ident, None if end.idea is idea else end.idea.id)


def _check_change_fixes(run: _Run, d: Directive, fl: Entry, fix: Ref) -> None:
    """A fix of kind (a): an entry this report added or moved, standing, not a Flaw."""
    idea, load = run.idea, run.load
    where = f"report line {d.line}"
    if fl.flaw_type == "contradiction":
        raise Refused(
            f"{where}: {fl.id} is a contradiction, fixed only when one of its targets is taken down; "
            f"{fix} is not one of them"
        )
    end = idea.traced(fix, load)
    made = run.new_ids | set(run.res.moved.values())
    if end is None or (fix.idea and fix.idea != idea.id) or not {fix.entry, end.ident} & made:
        if end is not None and end.node in idea.target_ends(fl.targets(), load):
            raise Refused(f"{where}: {fix} is a target of {fl.id} and still stands; a target is never its fix")
        raise Refused(
            f"{where}: {fix} was not added or changed by this report, and an existing entry is not a fix",
            f"if {fix} already covers the problem, reject {fl.id} (already covered by {fix})",
        )
    if prefix_of(end.ident) == "FL":
        raise Refused(f"{where}: {fix} is a Flaw; a Flaw is never a fix")
    if not fix_stands_for(idea, fix, fl.targets(), load):
        why = "a target made a conclusion" if end.stands else "not standing"
        raise Refused(f"{where}: {fix} does not fix {fl.id}: it is {why}")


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


def _readded_from(idea: Idea) -> set[str]:
    """The pruned entries already re-added: the single `derived` source of an entry."""
    return {
        e.provenance.from_refs[0].entry or ""
        for e in idea.entries()
        if e.provenance.kind == "derived" and len(e.provenance.from_refs) == 1
    }


def _readd_pruned_questions(run: _Run) -> None:
    """G§10 step 6: re-add each pruned question whose answer no longer stands."""
    idea, today = run.idea, run.today
    readded_from = _readded_from(idea)
    for row in [r for r in run.before.history if r.op == "pruned" and prefix_of(r.old) == "Q"]:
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


def _reopen_flaws(run: _Run) -> None:
    """G§5 item 8: reopen each fixed Flaw whose fix stood before the report and no longer
    does, or was taken down from another idea."""
    idea, load = run.idea, run.load
    fixed_now = {fl.id for _d, fl, _n in run.fixes}
    stood_before = {fl.id: run.before.fix_stands(fl, run.orig_load) for fl in run.before.sections["FLf"]}
    for fl in list(idea.sections["FLf"]):
        if fl.id in fixed_now or idea.fix_stands(fl, load):
            continue
        fix = idea.latest_fix(fl)
        if fix is not None and (stood_before.get(fl.id) or idea.fix_taken_down(fl, load)):
            idea.set_fixed(fl, fixed=False)
            fl.tail.append(Note("reopened", run.today, value="fix", ref=idea.answer_now(fix, load)))
            run.res.reopened_flaws.append(fl.id)


def _readd_pruned_flaws(run: _Run) -> None:
    """G§5 item 9: re-add, once, each pruned Flaw whose fix of kind (a) stood before the
    report and does not after it, or was taken down from another idea."""
    idea, load, today = run.idea, run.load, run.today
    readded_from = _readded_from(idea)
    for row in [r for r in run.before.history if r.op == "pruned" and prefix_of(r.old) == "FL"]:
        pruned = PrunedFlaw.read(row.note)
        if pruned is None or row.old in readded_from or not _pruned_fix_lost(run, Ref(row.new, None), pruned):
            continue
        readded_from.add(row.old)
        standing = [r for r in pruned.targets if _stands(idea.traced(r, load))]
        tail: list[Link | Note] = [Link("targets", standing)] if standing else []
        tail.append(Note("reopened", today, value="fix", ref=idea.answer_now(Ref(row.new, None), load)))
        nid = f"FL-{idea.next_number('FL')}"
        body = [f"Raised by {pruned.reviewer}; re-added because its fix {row.new} no longer stands."]
        prov = Provenance("derived", from_refs=[Ref(row.old, None)], date=today)
        idea.add_entry(Entry(nid, pruned.headline, prov, body, tail, flaw_type=pruned.flaw_type))
        run.res.readded_flaws.append({"id": nid, "from": row.old})


def _stands(traced: Traced | None) -> bool:
    return traced is not None and traced.stands


def _pruned_fix_lost(run: _Run, fix: Ref, pruned: PrunedFlaw) -> bool:
    """A pruned Flaw's fix of kind (a) stood before the report, or was taken down, and does not stand now."""
    idea, load = run.idea, run.load
    if fix_kind_of(idea, fix, pruned.targets, load) == "b" or fix_stands_for(idea, fix, pruned.targets, load):
        return False
    stood = fix_stands_for(run.before, fix, pruned.targets, run.orig_load)
    return stood or idea.answer_taken_down(fix, load)


def _list_fixable(run: _Run) -> None:
    """`fixable`: each target of an open Flaw that stood before the report and does not after."""
    idea, before = run.idea, run.before
    for fl in idea.open_flaws():
        for r in fl.targets():
            now = idea.traced(r, run.load)
            if now is None or now.stands or not _stands(before.traced(r, run.orig_load)):
                continue
            run.res.fixable.append(
                {
                    "flaw": fl.id,
                    "type": fl.flaw_type or "",
                    "target": str(r),
                    "now": idea.name(now.node) if now.live else "-",
                }
            )


def _name_dependents(run: _Run, store: Store | None) -> None:
    """Effects' `how` of a withdrawn entry (release 4): `withdrawn, linked from O-5, Q-1 in
    IDEA-006`, the standing entries, here and in the other ideas the writer can read, left
    citing it once the report is applied."""
    if not run.withdrawn:
        return
    graph = closure.Graph(store, run.load, overrides=[run.idea])
    citing = graph.citing(run.idea.id, list(run.withdrawn.values()))
    # A question this report reopens or re-adds no longer cites its old answer (CUJ 19).
    reopened = {(run.idea.id, q) for q in [*run.res.reopened, *(r["id"] for r in run.res.readded)]}
    changed: list[tuple[str, str, int]] = []
    for entry, how, line in run.res.changed:
        linkers = [n for n in citing.get(run.withdrawn[line], []) if n not in reopened] if line in run.withdrawn else []
        named = ", linked from " + ", ".join(closure.name(n, run.idea.id) for n in linkers) if linkers else ""
        changed.append((entry, how + named, line))
    run.res.changed = changed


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
    where = f", in {in_idea}," if in_idea else ""
    raise Refused(
        f"the report would break{where} " + bad[0].message, "fix the report; nothing was written", problem=bad[0]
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


def _refuse_legacy_conflict(run: _Run, confirming: list[tuple[int, str]], others: Iterable[str]) -> None:
    """Release 2's open-conflict rule (OQ7), kept for an idea not yet migrated: a report that
    confirms a conclusion needs an idea with no legacy conflict."""
    if not confirming:
        return
    conflicts = run.idea.legacy_conflicts(run.load, others)
    if conflicts:
        raise Refused(conflict_message(run.idea.id, conflicts, run.load), line=confirming[0][0])


def _refuse_open_flaws(
    run: _Run, confirming: list[tuple[int, str]], others: Iterable[str], store: Store | None
) -> None:
    """The Flaw condition ("Gates"): no open Flaw, here or in another active idea, targets a
    conclusion this report confirms or an entry of its dependency set, in the idea as the
    report leaves it."""
    if not confirming:
        return
    graph = closure.Graph(store, run.load, overrides=[run.idea])
    others = list(others)
    for line, cn in _confirmed_conclusions(run, confirming):
        blockers = flaws.confirm_blockers(graph, run.idea, cn, run.load, others, run.aside_by)
        if blockers:
            raise Refused(flaws.confirm_refusal(run.idea, cn, blockers), line=line)


def _confirmed_conclusions(run: _Run, confirming: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """(line, conclusion) for each conclusion the report confirms, as the report leaves it."""
    out: list[tuple[int, str]] = []
    for line, ident in confirming:
        end = run.idea.live_end(run.res.assigned.get(ident) or run.local(ident))
        if end is not None and prefix_of(end) == "CN" and end not in [cn for _l, cn in out]:
            out.append((line, end))
    return out


def _take_down(run: _Run, d: Directive) -> None:
    """A take-down from another idea (G§5): change a copy of the resolved idea it names."""
    other, end = _take_down_target(run, d)
    subject = _take_down_subject(run, d)
    if d.idea not in run.copies:
        run.copies[d.idea] = copy.deepcopy(other)
    c = run.copies[d.idea]
    old = c.entry(end)
    how = {"invalidate": "invalidated", "kill": "killed", "close": "closed"}[d.kind]
    if run.idea.has_flaws_section:
        _refuse_unless_contradiction_recorded(run, d, subject, end)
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
    if not run.idea.has_flaws_section:
        run.pending.append((d, subject.id, end))


def _refuse_unless_contradiction_recorded(run: _Run, d: Directive, subject: Entry, end: str) -> None:
    """G§5: a take-down from another idea needs an open contradiction Flaw of this idea that
    targets both the subject and the old entry."""
    idea = run.idea
    pair = {(idea.id, subject.id), (d.idea, end)}
    if any(
        fl.flaw_type == "contradiction" and idea.target_ends(fl.targets(), run.load) == pair for fl in idea.open_flaws()
    ):
        return
    raise Refused(
        f"report line {d.line}: no open contradiction Flaw of {idea.id} targets both {subject.id} and "
        f"{end} in {d.idea}; a take-down settles a recorded contradiction",
        f"record it first: **FL-new1 — contradiction: …** with *targets:* {subject.id}, {end} in {d.idea}",
    )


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
    answers += [
        row.old for row in c.history if row.op == "pruned" and prefix_of(row.old) == "Q" and c.follow(row.new)[0] == end
    ]
    return answers


def _answer_follows_to(c: Idea, ref: Ref | None, end: str) -> bool:
    return ref is not None and (not ref.idea or ref.idea == c.id) and c.follow(ref.entry)[0] == end


def prunable(idea: Idea, load: Load | None = None) -> list[str]:
    """What `prune` would accept: resolved questions answered from this idea whose answer
    stands, then fixed Flaws whose fix stands and leads to an entry of this idea."""
    out = [q.id for q in idea.sections["Qr"] if _question_prune_problem(idea, q, load) is None]
    return out + [fl.id for fl in idea.sections["FLf"] if _flaw_prune_problem(idea, fl, load) is None]


def prune_entry(idea: Idea, ident: str, load: Load | None, today: str) -> None:
    """G§5 prune: remove a resolved question into a History row leading to its answer, or a
    fixed Flaw into one leading to its fix (release 3). Raise Refused naming why not."""
    e = idea.get(ident)
    if e is None or e.prefix not in ("Q", "FL"):
        raise Refused(f"{ident} is not a question or a Flaw of {idea.id}")
    problem = _question_prune_problem(idea, e, load) if e.prefix == "Q" else _flaw_prune_problem(idea, e, load)
    if problem is not None:
        raise Refused(problem)
    if e.prefix == "Q":
        end = idea.live_end((idea.latest_answer(e) or Ref()).entry)
        note = e.headline
    else:
        end = idea.live_end((idea.latest_fix(e) or Ref()).entry)
        note = PrunedFlaw.of(idea.reviewer(e), e).note()
    idea.remove_entry(e)
    idea.history.append(HistoryRow(ident, end or "-", "pruned", today, note))


def _question_prune_problem(idea: Idea, q: Entry, load: Load | None) -> str | None:
    if not q.resolved:
        return f"{q.id} is not answered; only answered questions can be pruned"
    ref = idea.latest_answer(q)
    if ref is None:  # a resolved question has an answer (G§9)
        return f"{q.id} is not answered; only answered questions can be pruned"
    if ref.idea and ref.idea != idea.id:
        return f"{q.id} is answered from {ref.idea}; a question answered from another idea is not pruned"
    if not idea.answer_stands(q, load) or idea.live_end(ref.entry) is None:
        return f"{q.id}'s answer {ref} no longer stands; it cannot be pruned"
    return None


def _flaw_prune_problem(idea: Idea, fl: Entry, load: Load | None) -> str | None:
    if not fl.fixed:
        return f"{fl.id} is not fixed; only fixed Flaws can be pruned"
    fix = idea.latest_fix(fl)
    end = idea.traced(fix, load) if fix is not None else None
    if end is None or end.idea is not idea or not end.live:
        return f"{fl.id}'s fix {fix} is not an entry of {idea.id}; it cannot be pruned"
    if not idea.fix_stands(fl, load):
        return f"{fl.id}'s fix {fix} no longer stands; it cannot be pruned"
    return None
