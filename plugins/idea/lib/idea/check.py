"""Integrity checks: the invariants of G§11 and the items of G§4."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from . import grammar
from .document import Entry, Idea, Link, Load, Note, Ref, free_text_error, prefix_of


class Problem:
    def __init__(self, idea: str, entry: str | None, severity: str, code: str, message: str) -> None:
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


def check_idea(idea: Idea, load: Load | None, path: str | Path | None = None) -> list[Problem]:
    """Every invariant of G§11 for one idea, and the G§4 items found from it."""
    problems: list[Problem] = []

    def fail(entry: str | None, code: str, msg: str) -> None:
        problems.append(Problem(idea.id, entry, "failure", code, msg))

    def warn(entry: str | None, code: str, msg: str) -> None:
        problems.append(Problem(idea.id, entry, "warning", code, msg))

    def info(entry: str | None, code: str, msg: str) -> None:
        problems.append(Problem(idea.id, entry, "info", code, msg))

    # 1. Form beyond what parsing checks: order within sections, free text.
    err = free_text_error(idea.title, "the title")
    if err:
        fail(None, "format", f"invariant 1: {err}")
    for key in grammar.SECTION_KEYS:
        nums = [e.number for e in idea.sections[key]]
        if nums != sorted(nums):
            fail(None, "format", f"invariant 1: entries under '{grammar.SECTION_TITLES[key]}' are not in number order")

    # 2. Name and folder.
    if path is not None:
        path = Path(path)
        if path.stem != idea.id:
            fail(None, "location", f"invariant 2: the header's id {idea.id} differs from the file name {path.name}")
        in_archive = path.parent.name == ".archive"
        if idea.status in ("active", "resolved") and in_archive:
            fail(None, "location", f"invariant 2: a {idea.status} idea must not be in .archive/")
        if idea.status in ("abandoned", "superseded") and not in_archive:
            fail(None, "location", f"invariant 2: a {idea.status} idea belongs in .archive/")

    # 3. No live identifier heads two entries.
    seen: set[str] = set()
    for e in idea.entries():
        if e.id in seen:
            fail(e.id, "duplicate-entry", f"invariant 3: {e.id} heads two entries")
        seen.add(e.id)

    # 4. Every citation names an allocated identifier.
    for e, ref, place in idea.citations():
        where = e.id if e else None
        if ref.idea and ref.idea != idea.id:
            other = load(ref.idea) if load else None
            if other is None:
                fail(where, "citation", f"invariant 4: {place} cites {ref}, but {ref.idea} does not exist")
            elif ref.entry is None or not other.is_allocated(ref.entry):
                fail(where, "citation", f"invariant 4: {place} cites {ref}, which {ref.idea} never allocated")
        elif ref.entry is None or not idea.is_allocated(ref.entry):
            fail(where, "citation", f"invariant 4: {place} cites {ref.entry}, which is not allocated")
    for e in idea.entries():
        for link in e.links("addresses"):
            for r in link.refs:
                if r.entry is None and r.idea != idea.id:
                    fail(e.id, "citation", f"invariant 4: 'addresses' may name only this idea's own ID, not {r.idea}")

    # 5. History rows.
    live = idea.live()
    for row in idea.history:
        if row.old in live:
            fail(row.old, "history", f"invariant 5: History row for {row.old}, which is still live")
        if row.new == "-":
            if row.op != "closed":
                fail(row.old, "history", f"invariant 5: only a 'closed' row may have '-' as New ({row.old})")
        elif not idea.is_allocated(row.new):
            fail(row.old, "history", f"invariant 5: History row {row.old} → {row.new} names an unallocated New")
        if row.op == "closed" and row.new != "-":
            fail(row.old, "history", f"invariant 5: a 'closed' row must have '-' as New ({row.old})")
        if row.op in ("closed", "happened") and prefix_of(row.old) != "RK":
            fail(row.old, "history", f"invariant 5: a '{row.op}' row must close a risk, not {row.old}")
    olds = [r.old for r in idea.history]
    for o in set(olds):
        if olds.count(o) > 1:
            fail(o, "history", f"invariant 5: {o} has two History rows")

    # 6. Moves are legal pairs; merges join one prefix; movements counts moves.
    moves = 0
    for row in idea.history:
        if row.op in grammar.MOVE_OPERATIONS:
            moves += 1
            pair = (prefix_of(row.old), prefix_of(row.new) if row.new != "-" else "-")
            if pair not in grammar.LEGAL_MOVES[row.op]:
                fail(row.old, "illegal-move", f"invariant 6: {row.old} → {row.new} is not a legal '{row.op}' move")
        elif row.op == "merged" and row.new != "-" and prefix_of(row.old) != prefix_of(row.new):
            fail(row.old, "illegal-merge", f"invariant 6: merge {row.old} → {row.new} joins different kinds")
    if idea.header["movements"] != moves:
        fail(None, "movements", f"invariant 6: movements is {idea.header['movements']} but History has {moves} moves")

    # 7. Kind-specific links and notes sit on entries whose lineage allows them.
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
                fail(
                    e.id,
                    code,
                    f"invariant 7: '{name}' is not allowed on {e.id}, which has never been a "
                    + " or ".join(grammar.KIND_NAMES[k] for k in sorted(allowed)),
                )

    # 8. Resolved exactly when the last answered-by/reopened line is an answered-by, and then it stands.
    for key in ("Q", "Qr"):
        for q in idea.sections[key]:
            marks = [
                t
                for t in q.tail
                if (isinstance(t, Link) and t.name == "answered by") or (isinstance(t, Note) and t.kind == "reopened")
            ]
            last_answered = bool(marks) and isinstance(marks[-1], Link)
            if key == "Q" and last_answered:
                fail(q.id, "resolved-state", f"invariant 8: {q.id} has an answer but is under Open questions")
            if key == "Qr":
                if not last_answered:
                    fail(q.id, "resolved-state", f"invariant 8: {q.id} is under Resolved without a current answer")
                elif not idea.answer_stands(q, load):
                    ref = idea.latest_answer(q)
                    # The last mark is an `answered by` link, so there is an answer: ref is not None.
                    if ref is not None and ((ref.idea and ref.idea != idea.id) or idea.answer_taken_down(ref, load)):
                        warn(
                            q.id,
                            "answer-gone",
                            f"{q.id} is answered by {ref}, which no longer stands; "
                            "the next report to this idea reopens it",
                        )
                    else:
                        fail(
                            q.id,
                            "resolved-state",
                            f"invariant 8: {q.id} is resolved but its answer {ref} no longer stands",
                        )

    # 9. Fork links match both ways.
    for q in idea.entries():
        for link in q.links("forked to"):
            target = link.refs[0].idea
            other = load(target) if load and target is not None else None
            if other is None:
                fail(q.id, "fork-link", f"invariant 9: {q.id} is forked to {target}, which does not exist")
                continue
            ff = other.forked_from
            if ff is None or ff.idea != idea.id or idea.follow(ff.entry)[0] != q.id:
                fail(q.id, "fork-link", f"invariant 9: {target} has no matching '*forked from:* {q.id} in {idea.id}'")
    if idea.forked_from:
        ff = idea.forked_from
        src = load(ff.idea) if load and ff.idea is not None else None
        if src is not None:
            end, _ = src.follow(ff.entry)
            e = src.get(end) if end not in (None, "-") else None
            if e is None or not any(r.idea == idea.id for link in e.links("forked to") for r in link.refs):
                fail(
                    None,
                    "fork-link",
                    f"invariant 9: {ff} has no matching '*forked to:* {idea.id}'; run `idea fork --repair {idea.id}`",
                )

    # 10. Imported conclusions carry a confirmed-by note.
    for e in idea.sections["CN"]:
        if e.provenance.kind == "imported" and not e.notes("confirmed by"):
            fail(
                e.id,
                "imported-unconfirmed",
                f"invariant 10: {e.id} is an imported conclusion with no 'confirmed by' note",
            )

    # 11. Set-aside notes name an entry that links to this one with kills or supersedes.
    for e in idea.entries():
        for n in e.notes("set aside"):
            if n.by_idea and n.by_idea != idea.id:
                continue  # a take-down from another idea: invariant 12
            link_name = "kills" if n.by_op == "killed" else "supersedes"
            end, _ = idea.follow(n.by)
            by = idea.get(end) if end not in (None, "-") else None
            ok = by is not None and any(
                idea.follow(r.entry)[0] == e.id
                for link in by.links(link_name)
                for r in link.refs
                if not r.idea or r.idea == idea.id
            )
            if not ok:
                fail(
                    e.id,
                    "set-aside",
                    f"invariant 11: {e.id} is set aside by {n.by}, which has no '{link_name}' link to it",
                )

    # 12. Take-downs from another idea: notes and links match both ways.
    problems.extend(take_down_problems(idea, load))

    # G§4 warnings and information.
    for cn, req in idea.fails_must(load):
        warn(cn, "fails-must", f"{cn} fails {req}, a must requirement")
    for q, answer, by in idea.contradicted_answers(load):
        warn(q, "contradicted-answer", f"{q} is resolved by {answer}, which {by} contradicts")
    readded_from = {
        e.provenance.from_refs[0].entry
        for e in idea.entries()
        if e.provenance.kind == "derived" and len(e.provenance.from_refs) == 1 and not e.provenance.from_refs[0].idea
    }
    for row in idea.history:
        if row.op == "pruned" and row.old not in readded_from and idea.answer_taken_down(Ref(row.new, None), load):
            warn(
                row.old,
                "pruned-answer-gone",
                f"{row.old} was pruned, and its answer {row.new} was taken down "
                "from another idea; the next report to this idea re-adds it",
            )
    for e in idea.entries():
        for n in e.notes("invalidated by"):
            if n.ref is None:  # parsing requires the entry an `invalidated by` note names
                continue
            other = load(n.ref.idea) if load and n.ref.idea is not None else None
            if other is None:
                continue
            end, _ = other.follow(n.ref.entry)
            if end in (None, "-") or not other.is_standing(end):
                info(e.id, "invalidated-by-gone", f"{e.id} is invalidated by {n.ref}, which no longer stands")
    for e, by in idea.set_aside_by_non_standing(load):
        info(e, "set-aside-by-gone", f"{e} is set aside by {by}, which no longer stands")
    for e, ref, end in idea.resting_on_discarded(load):
        info(e, "rests-on-discarded", f"{e} rests on {ref}, which is now {end}, a discarded entry")
    for e in idea.entries():
        if e.prefix == "D":
            continue
        for link in e.links("rests on"):
            for r in link.refs:
                tidea, end = idea.resolve_ref(r, load)
                if tidea is not None and end not in (None, "-") and tidea.taken_down(end):
                    now = end if tidea is idea else f"{end} in {tidea.id}"
                    was = "" if now == str(r) else f", which is now {now},"
                    info(
                        e.id,
                        "rests-on-taken-down",
                        f"{e.id} rests on {r}{was} taken down from another idea"
                        if was
                        else f"{e.id} rests on {r}, which was taken down from another idea",
                    )
    for a, b in idea.contradicting_pairs(load):
        info(a, "contradiction", f"{a} contradicts {b}")
    for rk in idea.gone_risks(load):
        info(rk, "risk-targets-gone", f"{rk} threatens only entries that are gone; does it still matter?")
    return problems


def take_down_problems(idea: Idea, load: Load | None) -> list[Problem]:
    """Invariant 12: every `invalidated by` note, and `set aside` note naming another idea,
    has its link; every `invalidates` link, and `kills` link into another idea, has its note."""
    problems: list[Problem] = []

    def fail(entry: str, msg: str) -> None:
        problems.append(Problem(idea.id, entry, "failure", "take-down-link", msg))

    def follow(ref: Ref) -> tuple[Idea | None, Entry | None]:
        other = load(ref.idea) if load and ref.idea is not None else None
        if other is None:
            return None, None
        end, _ = other.follow(ref.entry)
        return other, (other.get(end) if end not in (None, "-") else None)

    for e in idea.entries():
        for n in e.notes():
            if n.kind == "invalidated by" and n.ref is not None:
                by, link_name = n.ref, "invalidates"
            elif n.kind == "set aside" and n.by_idea and n.by_idea != idea.id:
                by, link_name = Ref(n.by, n.by_idea), "kills"
            else:
                continue
            other, ent = follow(by)
            if other is None:
                continue  # invariant 4
            ok = ent is not None and any(
                r.idea == idea.id and idea.follow(r.entry)[0] == e.id
                for link in ent.links(link_name)
                for r in link.refs
            )
            if not ok:
                fail(
                    e.id,
                    f"invariant 12: {e.id} is taken down by {by}, which has no '{link_name}' link to it; "
                    f"run `idea record --repair {idea.id}`",
                )
        for link in e.links():
            if link.name not in ("invalidates", "kills"):
                continue
            for r in link.refs:
                if not r.idea or r.idea == idea.id:
                    continue
                other, ent = follow(r)
                if other is None:
                    continue
                if link.name == "invalidates":
                    ok = ent is not None and any(
                        n.ref is not None and n.ref.idea == idea.id and idea.follow(n.ref.entry)[0] == e.id
                        for n in ent.notes("invalidated by")
                    )
                    note = "invalidated by"
                else:
                    ok = ent is not None and any(
                        n.by_idea == idea.id and idea.follow(n.by)[0] == e.id for n in ent.notes("set aside")
                    )
                    note = "set aside"
                if not ok:
                    fail(e.id, f"invariant 12: {e.id} {link.name} {r}, which has no '{note}' note naming it")
    return problems


def failures(problems: list[Problem]) -> list[Problem]:
    return [p for p in problems if p.severity == "failure"]


def parse_problem(idea_id: str, ex: Exception) -> Problem:
    return Problem(idea_id, None, "failure", "format", f"invariant 1: {ex}")
