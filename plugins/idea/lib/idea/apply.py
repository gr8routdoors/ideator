"""Applying a report to an idea: the eight steps of G§10."""

import copy

from . import grammar as G
from .check import check_idea, failures
from .document import Entry, HistoryRow, Link, Note, Ref, prefix_of
from .report import PLACEHOLDER_RE, Report


class Refused(Exception):
    def __init__(self, message, hint=None):
        super().__init__(message)
        self.message = message
        self.hint = hint


class Result:
    def __init__(self):
        self.assigned = {}
        self.moved = {}
        self.reopened = []
        self.readded = []
        self.progress = False
        self.warnings = []


def _kind(p):
    return G.KIND_NAMES[p]


def apply_report(idea, report, reconcile, load, today):
    """Apply `report` (a parsed Report) to a copy of `idea`. Return (new idea, Result).

    Raise Refused naming the report line and the rule; nothing is changed on refusal.
    """
    if idea.status != "active":
        raise Refused(f"{idea.id} is {idea.status}; only an active idea can change",
                      f"run `idea restore {idea.id}` first if the person wants to reopen it")
    if not reconcile:
        rec = report.reconciling()
        if rec:
            line, what = rec[0]
            raise Refused(f"report line {line}: {what} is accepted only in a reconciling report",
                          "read the whole idea file, then send the report again with --reconcile")
    before = idea
    idea = copy.deepcopy(idea)
    res = Result()

    # Step 2: number placeholders in order of first appearance, per prefix.
    mapping = {}
    nexts = {}
    for ph in report.placeholders:
        p = ph.split("-")[0]
        if p not in nexts:
            nexts[p] = idea.next_number(p)
        mapping[ph] = f"{p}-{nexts[p]}"
        nexts[p] += 1
    res.assigned = dict(mapping)
    rep = report.renumber(mapping)

    written = []   # (line, entry, Link) for links written by this report
    moved_map = {}

    def local(ident):
        while ident in moved_map:
            ident = moved_map[ident]
        return ident

    def where_now(ident):
        end, _ = idea.follow(ident)
        if end == "-":
            return f"{ident} is no longer live: it was a risk that was closed"
        if end is None:
            return f"{ident} is not an entry of {idea.id}"
        return f"{ident} is no longer live; its content is now {end}"

    def live_subject(d, ident):
        cur = local(ident)
        e = idea.get(cur)
        if e is None:
            raise Refused(f"report line {d.line}: {where_now(cur)}")
        return e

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
        if k == "move":
            e = live_subject(d, d.entry)
            frm, to = e.prefix, d.target
            if frm == "RK":
                raise Refused(f"report line {d.line}: a risk is never moved; change its state or close it")
            if frm == "D":
                raise Refused(f"report line {d.line}: a discarded entry cannot be moved")
            if frm == "Q" and e.resolved:
                raise Refused(f"report line {d.line}: {e.id} is a resolved question and cannot be moved")
            if (frm, to) not in G.LEGAL_MOVES[d.op]:
                legal = [op for op, pairs in G.LEGAL_MOVES.items() if (frm, to) in pairs]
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
                e.body.insert(0, f"{G.DISCARD_LINE[d.op]}: {d.reason}")
            idea.add_entry(e)
            moved_map[old_id] = new_id
            res.moved[old_id] = new_id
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
        elif k == "answer":
            q = live_subject(d, d.entry)
            if q.prefix != "Q" or q.resolved or not idea.is_standing(q.id):
                raise Refused(f"report line {d.line}: answer needs an open question; {q.id} is not one")
            by = d.by
            if not by.idea or by.idea == idea.id:
                by = Ref(local(by.entry), None)
                end, _ = idea.follow(by.entry)
                if end in (None, "-") or not idea.is_standing(end) or prefix_of(end) not in ("I", "CN"):
                    raise Refused(f"report line {d.line}: {q.id} can be answered only by a standing insight or "
                                  f"conclusion; {by.entry} is not one")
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
            idea.set_resolved(q, True)
            res.progress = True
        elif k == "link":
            e = live_subject(d, d.entry)
            rule = G.LINKS[d.name]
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
                    raise Refused(f"report line {d.line}: a risk that happened must name a standing entry of "
                                  f"{idea.id} that it caused; {caused} is not one")
                idea.remove_entry(e)
                idea.history.append(HistoryRow(e.id, caused, "happened", today, f'{d.reason} (was: "{e.headline}")'))

    # Step 5: rewrite this report's links to entries this report moved; check targets; set aside.
    aside = []
    for ln, e, link in written:
        link.refs = [Ref(local(r.entry), None) if (r.entry and not r.idea) else r for r in link.refs]
        rule = G.LINKS[link.name]
        for r in link.refs:
            if r.entry is None:
                if not rule.idea_ok or r.idea != idea.id:
                    raise Refused(f"report line {ln}: '{link.name}' cannot point to {r.idea}"
                                  + ("; it may name only this idea's own ID" if rule.idea_ok else ""))
                continue
            if r.idea and r.idea != idea.id:
                if not rule.cross:
                    raise Refused(f"report line {ln}: '{link.name}' must point into this idea, not {r.idea}")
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
                raise Refused(f"report line {ln}: '{link.name}' must point to "
                              + " or ".join(_kind(k) + "s" for k in sorted(rule.to)) + f"; {r} is a {_kind(kind)}")
            if rule.same_kind and kind != e.prefix:
                raise Refused(f"report line {ln}: 'supersedes' must point to an entry of the same kind; "
                              f"{e.id} is a {_kind(e.prefix)} and {r} is a {_kind(kind)}")
            if rule.sets_aside:
                if end == e.id:
                    raise Refused(f"report line {ln}: a link cannot set aside its own entry")
                if not tidea.is_standing(end):
                    raise Refused(f"report line {ln}: '{link.name}' needs standing targets; {end} is not standing")
                aside.append((ln, end, "killed" if link.name == "kills" else "superseded", e.id))
    for ln, target, op, by in aside:
        t = idea.get(target)
        if t.notes("set aside") and any(n.date == today and n.by == by for n in t.notes("set aside")):
            continue
        if not idea.is_standing(target):
            raise Refused(f"report line {ln}: {target} is already set aside")
        t.tail.append(Note("set aside", today, by_op=op, by=by))

    # Step 6: reopen and re-add.
    stood_before = {q.id: before.answer_stands(q, load) for q in before.sections["Qr"]}
    for q in list(idea.sections["Qr"]):
        if idea.answer_stands(q, load):
            continue
        ref = idea.latest_answer(q)
        cross = ref is not None and ref.idea and ref.idea != idea.id
        if stood_before.get(q.id) or cross:
            idea.set_resolved(q, False)
            q.tail.append(Note("reopened", today, ref=idea.answer_now(ref, load)))
            res.reopened.append(q.id)
    res.reopened.sort(key=lambda i: int(i.split("-")[1]))
    readded_from = {e.provenance.from_refs[0].entry for e in idea.entries()
                    if e.provenance.kind == "derived" and len(e.provenance.from_refs) == 1}
    for row in [r for r in before.history if r.op == "pruned"]:
        was = before.answer_entity_stands(Ref(row.new, None), load)
        now = idea.answer_entity_stands(Ref(row.new, None), load)
        if was and not now and row.old not in readded_from:
            from .document import Provenance
            nid = f"Q-{idea.next_number('Q')}"
            q = Entry(nid, row.note, Provenance("derived", from_refs=[Ref(row.old, None)], date=today), [],
                      [Note("reopened", today, ref=idea.answer_now(Ref(row.new, None), load))])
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
    h["movements"] += sum(1 for r in idea.history[len(before.history):] if r.op in G.MOVE_OPERATIONS)
    del added

    # Step 8: every invariant for this idea.
    problems = check_idea(idea, load)
    bad = failures(problems)
    if bad:
        raise Refused("the report would break " + bad[0].message,
                      "fix the report; nothing was written")
    res.warnings = [p.message for p in problems if p.severity == "warning"]
    return idea, res


def prunable(idea, load=None):
    """Questions `prune` would accept: resolved, answered from this idea, answer standing."""
    out = []
    for q in idea.sections["Qr"]:
        ref = idea.latest_answer(q)
        if ref is not None and (not ref.idea or ref.idea == idea.id) and idea.answer_stands(q, load):
            out.append(q.id)
    return out
