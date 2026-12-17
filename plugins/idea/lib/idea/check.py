"""Integrity checks: the invariants of G§11 and the items of G§4."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import grammar
from .document import Entry, Idea, Link, Load, Note, Ref, free_text_error, prefix_of


class Problem:
    def __init__(self, idea: str | None, entry: str | None, severity: str, code: str, message: str) -> None:
        self.idea = idea
        self.entry = entry
        self.severity = severity  # failure | warning | info
        self.code = code
        self.message = message

    def to_dict(self) -> dict[str, Any]:
        return {
            "idea": self.idea,
            "entry": self.entry,
            "severity": self.severity,
            "code": self.code,
            "message": self.message,
        }

    def __repr__(self) -> str:
        return f"Problem({self.severity} {self.code} {self.idea} {self.entry}: {self.message})"


@dataclass
class _Checking:
    idea: Idea
    load: Load | None
    path: Path | None
    problems: list[Problem]

    def fail(self, entry: str | None, code: str, msg: str) -> None:
        self.problems.append(Problem(self.idea.id, entry, "failure", code, msg))

    def warn(self, entry: str | None, code: str, msg: str) -> None:
        self.problems.append(Problem(self.idea.id, entry, "warning", code, msg))

    def info(self, entry: str | None, code: str, msg: str) -> None:
        self.problems.append(Problem(self.idea.id, entry, "info", code, msg))

    def other(self, idea_id: str | None) -> Idea | None:
        return self.load(idea_id) if self.load and idea_id is not None else None


def check_idea(idea: Idea, load: Load | None, path: str | Path | None = None) -> list[Problem]:
    """Every invariant of G§11 for one idea, and the G§4 items found from it."""
    checking = _Checking(idea, load, Path(path) if path is not None else None, [])
    for check in _INVARIANTS + _ITEMS:
        check(checking)
    return checking.problems


# G§11 invariants


def _form_beyond_parsing(c: _Checking) -> None:
    """1. Form beyond what parsing checks: order within sections, free text."""
    err = free_text_error(c.idea.title, "the title")
    if err:
        c.fail(None, "format", f"invariant 1: {err}")
    for key in grammar.SECTION_KEYS:
        nums = [e.number for e in c.idea.sections[key]]
        if nums != sorted(nums):
            c.fail(
                None, "format", f"invariant 1: entries under '{grammar.SECTION_TITLES[key]}' are not in number order"
            )


def _name_and_folder(c: _Checking) -> None:
    """2. Name and folder."""
    idea, path = c.idea, c.path
    if path is None:
        return
    if path.stem != idea.id:
        c.fail(None, "location", f"invariant 2: the header's id {idea.id} differs from the file name {path.name}")
    in_archive = path.parent.name == ".archive"
    if idea.status in ("active", "resolved") and in_archive:
        c.fail(None, "location", f"invariant 2: a {idea.status} idea must not be in .archive/")
    if idea.status in ("abandoned", "superseded") and not in_archive:
        c.fail(None, "location", f"invariant 2: a {idea.status} idea belongs in .archive/")


def _one_entry_per_identifier(c: _Checking) -> None:
    """3. No live identifier heads two entries."""
    seen: set[str] = set()
    for e in c.idea.entries():
        if e.id in seen:
            c.fail(e.id, "duplicate-entry", f"invariant 3: {e.id} heads two entries")
        seen.add(e.id)


def _citations_allocated(c: _Checking) -> None:
    """4. Every citation names an allocated identifier."""
    idea = c.idea
    for e, ref, place in idea.citations():
        where = e.id if e else None
        if ref.idea and ref.idea != idea.id:
            other = c.load(ref.idea) if c.load else None
            if other is None:
                c.fail(where, "citation", f"invariant 4: {place} cites {ref}, but {ref.idea} does not exist")
            elif ref.entry is None or not other.is_allocated(ref.entry):
                c.fail(where, "citation", f"invariant 4: {place} cites {ref}, which {ref.idea} never allocated")
        elif ref.entry is None or not idea.is_allocated(ref.entry):
            c.fail(where, "citation", f"invariant 4: {place} cites {ref.entry}, which is not allocated")
    for e in idea.entries():
        for r in _refs(e.links("addresses")):
            if r.entry is None and r.idea != idea.id:
                c.fail(e.id, "citation", f"invariant 4: 'addresses' may name only this idea's own ID, not {r.idea}")


def _history_rows(c: _Checking) -> None:
    """5. History rows."""
    idea = c.idea
    live = idea.live()
    for row in idea.history:
        if row.old in live:
            c.fail(row.old, "history", f"invariant 5: History row for {row.old}, which is still live")
        if row.new == "-":
            if row.op != "closed":
                c.fail(row.old, "history", f"invariant 5: only a 'closed' row may have '-' as New ({row.old})")
        elif not idea.is_allocated(row.new):
            c.fail(row.old, "history", f"invariant 5: History row {row.old} → {row.new} names an unallocated New")
        if row.op == "closed" and row.new != "-":
            c.fail(row.old, "history", f"invariant 5: a 'closed' row must have '-' as New ({row.old})")
        if row.op in ("closed", "happened") and prefix_of(row.old) != "RK":
            c.fail(row.old, "history", f"invariant 5: a '{row.op}' row must close a risk, not {row.old}")
    olds = [r.old for r in idea.history]
    for o in set(olds):
        if olds.count(o) > 1:
            c.fail(o, "history", f"invariant 5: {o} has two History rows")


def _moves_and_merges(c: _Checking) -> None:
    """6. Moves are legal pairs; merges join one prefix; movements counts moves."""
    idea = c.idea
    moves = 0
    for row in idea.history:
        if row.op in grammar.MOVE_OPERATIONS:
            moves += 1
            pair = (prefix_of(row.old), prefix_of(row.new) if row.new != "-" else "-")
            if pair not in grammar.LEGAL_MOVES[row.op]:
                c.fail(row.old, "illegal-move", f"invariant 6: {row.old} → {row.new} is not a legal '{row.op}' move")
        elif row.op == "merged" and row.new != "-" and prefix_of(row.old) != prefix_of(row.new):
            c.fail(row.old, "illegal-merge", f"invariant 6: merge {row.old} → {row.new} joins different kinds")
    if idea.header["movements"] != moves:
        c.fail(None, "movements", f"invariant 6: movements is {idea.header['movements']} but History has {moves} moves")


def _kind_specific_tails(c: _Checking) -> None:
    """7. Kind-specific links and notes sit on entries whose lineage allows them."""
    idea = c.idea
    for e in idea.entries():
        kinds = None
        for t in e.tail:
            name = t.name if isinstance(t, Link) else t.kind
            allowed = grammar.KIND_SPECIFIC.get(name)
            if allowed is None:
                continue
            if kinds is None:
                kinds = idea.lineage_kinds(e.id)
            if not kinds & allowed:
                code = "illegal-link" if isinstance(t, Link) else "illegal-note"
                c.fail(
                    e.id,
                    code,
                    f"invariant 7: '{name}' is not allowed on {e.id}, which has never been a "
                    + " or ".join(grammar.KIND_NAMES[k] for k in sorted(allowed)),
                )


def _resolved_state(c: _Checking) -> None:
    """8. Resolved exactly when the last answered-by/reopened line is an answered-by, and then it stands."""
    for q in c.idea.sections["Q"]:
        if _last_mark_is_answer(q):
            c.fail(q.id, "resolved-state", f"invariant 8: {q.id} has an answer but is under Open questions")
    for q in c.idea.sections["Qr"]:
        if not _last_mark_is_answer(q):
            c.fail(q.id, "resolved-state", f"invariant 8: {q.id} is under Resolved without a current answer")
        elif not c.idea.answer_stands(q, c.load):
            _answer_no_longer_stands(c, q)


def _last_mark_is_answer(q: Entry) -> bool:
    marks = [
        t
        for t in q.tail
        if (isinstance(t, Link) and t.name == "answered by") or (isinstance(t, Note) and t.kind == "reopened")
    ]
    return bool(marks) and isinstance(marks[-1], Link)


def _answer_no_longer_stands(c: _Checking, q: Entry) -> None:
    idea = c.idea
    ref = idea.latest_answer(q)
    # The last mark is an `answered by` link, so there is an answer: ref is not None.
    if ref is not None and ((ref.idea and ref.idea != idea.id) or idea.answer_taken_down(ref, c.load)):
        c.warn(
            q.id,
            "answer-gone",
            f"{q.id} is answered by {ref}, which no longer stands; the next report to this idea reopens it",
        )
    else:
        c.fail(q.id, "resolved-state", f"invariant 8: {q.id} is resolved but its answer {ref} no longer stands")


def _fork_links(c: _Checking) -> None:
    """9. Fork links match both ways."""
    idea = c.idea
    for q in idea.entries():
        for link in q.links("forked to"):
            target = link.refs[0].idea
            other = c.other(target)
            if other is None:
                c.fail(q.id, "fork-link", f"invariant 9: {q.id} is forked to {target}, which does not exist")
                continue
            ff = other.forked_from
            if ff is None or ff.idea != idea.id or idea.follow(ff.entry)[0] != q.id:
                c.fail(q.id, "fork-link", f"invariant 9: {target} has no matching '*forked from:* {q.id} in {idea.id}'")
    ff = idea.forked_from
    src = c.other(ff.idea) if ff else None
    if ff is None or src is None:
        return
    e = _entry_at_end(src, ff.entry)
    if e is None or not any(r.idea == idea.id for r in _refs(e.links("forked to"))):
        c.fail(
            None,
            "fork-link",
            f"invariant 9: {ff} has no matching '*forked to:* {idea.id}'; run `idea fork --repair {idea.id}`",
        )


def _imported_conclusions_confirmed(c: _Checking) -> None:
    """10. Imported conclusions carry a confirmed-by note."""
    for e in c.idea.sections["CN"]:
        if e.provenance.kind == "imported" and not e.notes("confirmed by"):
            c.fail(
                e.id,
                "imported-unconfirmed",
                f"invariant 10: {e.id} is an imported conclusion with no 'confirmed by' note",
            )


def _set_aside_has_link(c: _Checking) -> None:
    """11. Set-aside notes name an entry that links to this one with kills or supersedes."""
    idea = c.idea
    for e in idea.entries():
        for n in e.notes("set aside"):
            if n.by_idea and n.by_idea != idea.id:
                continue  # a take-down from another idea: invariant 12
            link_name = "kills" if n.by_op == "killed" else "supersedes"
            by = _entry_at_end(idea, n.by)
            ok = by is not None and any(
                idea.follow(r.entry)[0] == e.id for r in _refs(by.links(link_name)) if not r.idea or r.idea == idea.id
            )
            if not ok:
                c.fail(
                    e.id,
                    "set-aside",
                    f"invariant 11: {e.id} is set aside by {n.by}, which has no '{link_name}' link to it",
                )


def _take_downs_match(c: _Checking) -> None:
    """12. Take-downs from another idea: notes and links match both ways."""
    c.problems.extend(take_down_problems(c.idea, c.load))


_INVARIANTS: tuple[Callable[[_Checking], None], ...] = (
    _form_beyond_parsing,
    _name_and_folder,
    _one_entry_per_identifier,
    _citations_allocated,
    _history_rows,
    _moves_and_merges,
    _kind_specific_tails,
    _resolved_state,
    _fork_links,
    _imported_conclusions_confirmed,
    _set_aside_has_link,
    _take_downs_match,
)


# G§4 warnings and information


def _fails_must(c: _Checking) -> None:
    for cn, req in c.idea.fails_must(c.load):
        c.warn(cn, "fails-must", f"{cn} fails {req}, a must requirement")


def _contradicted_answers(c: _Checking) -> None:
    for q, answer, by in c.idea.contradicted_answers(c.load):
        c.warn(q, "contradicted-answer", f"{q} is resolved by {answer}, which {by} contradicts")


def _pruned_answer_gone(c: _Checking) -> None:
    idea = c.idea
    readded_from = {
        e.provenance.from_refs[0].entry
        for e in idea.entries()
        if e.provenance.kind == "derived" and len(e.provenance.from_refs) == 1 and not e.provenance.from_refs[0].idea
    }
    for row in idea.history:
        if row.op == "pruned" and row.old not in readded_from and idea.answer_taken_down(Ref(row.new, None), c.load):
            c.warn(
                row.old,
                "pruned-answer-gone",
                f"{row.old} was pruned, and its answer {row.new} was taken down "
                "from another idea; the next report to this idea re-adds it",
            )


def _invalidated_by_gone(c: _Checking) -> None:
    for e in c.idea.entries():
        for n in e.notes("invalidated by"):
            if n.ref is None:  # parsing requires the entry an `invalidated by` note names
                continue
            other = c.other(n.ref.idea)
            if other is None:
                continue
            end, _ = other.follow(n.ref.entry)
            if end in (None, "-") or not other.is_standing(end):
                c.info(e.id, "invalidated-by-gone", f"{e.id} is invalidated by {n.ref}, which no longer stands")


def _set_aside_by_gone(c: _Checking) -> None:
    for e, by in c.idea.set_aside_by_non_standing(c.load):
        c.info(e, "set-aside-by-gone", f"{e} is set aside by {by}, which no longer stands")


def _rests_on_discarded(c: _Checking) -> None:
    for e, ref, end in c.idea.resting_on_discarded(c.load):
        c.info(e, "rests-on-discarded", f"{e} rests on {ref}, which is now {end}, a discarded entry")


def _rests_on_taken_down(c: _Checking) -> None:
    idea = c.idea
    for e in idea.entries():
        if e.prefix == "D":
            continue
        for r in _refs(e.links("rests on")):
            tidea, end = idea.resolve_ref(r, c.load)
            if tidea is None or end in (None, "-") or not tidea.taken_down(end):
                continue
            now = end if tidea is idea else f"{end} in {tidea.id}"
            was = "" if now == str(r) else f", which is now {now},"
            c.info(
                e.id,
                "rests-on-taken-down",
                f"{e.id} rests on {r}{was} taken down from another idea"
                if was
                else f"{e.id} rests on {r}, which was taken down from another idea",
            )


def _contradictions(c: _Checking) -> None:
    for a, b in c.idea.contradicting_pairs(c.load):
        c.info(a, "contradiction", f"{a} contradicts {b}")


def _risks_targeting_gone(c: _Checking) -> None:
    for rk in c.idea.gone_risks(c.load):
        c.info(rk, "risk-targets-gone", f"{rk} threatens only entries that are gone; does it still matter?")


_ITEMS: tuple[Callable[[_Checking], None], ...] = (
    _fails_must,
    _contradicted_answers,
    _pruned_answer_gone,
    _invalidated_by_gone,
    _set_aside_by_gone,
    _rests_on_discarded,
    _rests_on_taken_down,
    _contradictions,
    _risks_targeting_gone,
)


def _refs(links: Iterable[Link]) -> Iterator[Ref]:
    return (r for link in links for r in link.refs)


def _entry_at_end(idea: Idea, ident: str | None) -> Entry | None:
    end, _ = idea.follow(ident)
    return idea.get(end) if end not in (None, "-") else None


# Invariant 12


def take_down_problems(idea: Idea, load: Load | None) -> list[Problem]:
    """Invariant 12: every `invalidated by` note, and `set aside` note naming another idea,
    has its link; every `invalidates` link, and `kills` link into another idea, has its note."""
    c = _Checking(idea, load, None, [])
    for e in idea.entries():
        _take_down_notes_have_links(c, e)
        _take_down_links_have_notes(c, e)
    return c.problems


def _followed(c: _Checking, ref: Ref) -> tuple[Idea | None, Entry | None]:
    other = c.other(ref.idea)
    if other is None:
        return None, None
    return other, _entry_at_end(other, ref.entry)


def _take_down_by(idea: Idea, n: Note) -> tuple[Ref, str] | None:
    if n.kind == "invalidated by" and n.ref is not None:
        return n.ref, "invalidates"
    if n.kind == "set aside" and n.by_idea and n.by_idea != idea.id:
        return Ref(n.by, n.by_idea), "kills"
    return None


def _take_down_notes_have_links(c: _Checking, e: Entry) -> None:
    idea = c.idea
    for n in e.notes():
        taken_down = _take_down_by(idea, n)
        if taken_down is None:
            continue
        by, link_name = taken_down
        other, ent = _followed(c, by)
        if other is None:
            continue  # invariant 4
        ok = ent is not None and any(
            r.idea == idea.id and idea.follow(r.entry)[0] == e.id for r in _refs(ent.links(link_name))
        )
        if not ok:
            c.fail(
                e.id,
                "take-down-link",
                f"invariant 12: {e.id} is taken down by {by}, which has no '{link_name}' link to it; "
                f"run `idea record --repair {idea.id}`",
            )


def _take_down_links_have_notes(c: _Checking, e: Entry) -> None:
    idea = c.idea
    for link in e.links():
        if link.name not in ("invalidates", "kills"):
            continue
        for r in link.refs:
            if not r.idea or r.idea == idea.id:
                continue
            other, ent = _followed(c, r)
            if other is None:
                continue
            note = "invalidated by" if link.name == "invalidates" else "set aside"
            if ent is None or not _has_take_down_note(idea, e, ent, note):
                c.fail(
                    e.id,
                    "take-down-link",
                    f"invariant 12: {e.id} {link.name} {r}, which has no '{note}' note naming it",
                )


def _has_take_down_note(idea: Idea, e: Entry, ent: Entry, note: str) -> bool:
    if note == "invalidated by":
        return any(
            n.ref is not None and n.ref.idea == idea.id and idea.follow(n.ref.entry)[0] == e.id
            for n in ent.notes("invalidated by")
        )
    return any(n.by_idea == idea.id and idea.follow(n.by)[0] == e.id for n in ent.notes("set aside"))


def failures(problems: list[Problem]) -> list[Problem]:
    return [p for p in problems if p.severity == "failure"]


def parse_problem(idea_id: str, ex: Exception) -> Problem:
    return Problem(idea_id, None, "failure", "format", f"invariant 1: {ex}")
