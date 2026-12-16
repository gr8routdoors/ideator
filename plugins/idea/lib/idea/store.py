"""The writer's commands: lock, read, check, write atomically, rebuild the index, record digests."""

import contextlib
import fcntl
import os
import re
from pathlib import Path

from . import clock, digests, gitutil, index, state
from .apply import Refused, apply_report, conflict_message, prunable
from .check import Problem, check_idea, failures, parse_problem
from .document import (HistoryRow, Link, Ref, SchemaError, free_text_error, idea_number,
                       new_idea, parse, render)
from .report import ReportError, parse_report

PLUGIN_ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = PLUGIN_ROOT / "templates" / "idea.md"
OUTSIDE_HINT = "run `idea check {id}`; if the change is wanted, run `idea adopt {id}`, otherwise undo it"


class Store:
    def __init__(self, ideas_dir, state_dir):
        self.ideas_dir = Path(ideas_dir)
        self.state_dir = Path(state_dir)
        self.root = gitutil.toplevel(self.ideas_dir)

    def rel(self, path):
        path = Path(path).resolve()
        if self.root is not None:
            try:
                return str(path.relative_to(self.root))
            except ValueError:
                pass
        return str(path)

    def reader(self):
        return Reader(self.ideas_dir)


class Reader:
    """Cached, lenient loading of ideas for following citations (None when missing or invalid)."""

    def __init__(self, ideas_dir, overrides=None):
        self.ideas_dir = Path(ideas_dir)
        self.cache = {}
        self.overrides = overrides if overrides is not None else {}

    def load(self, idea_id):
        if idea_id in self.overrides:
            return self.overrides[idea_id]
        if idea_id not in self.cache:
            p = index.find(self.ideas_dir, idea_id)
            try:
                self.cache[idea_id] = parse(p.read_text(encoding="utf-8")) if p else None
            except (SchemaError, OSError, UnicodeDecodeError):
                self.cache[idea_id] = None
        return self.cache[idea_id]

    __call__ = load


class Session:
    def __init__(self, store):
        self.store = store
        self.reader = Reader(store.ideas_dir, overrides={})
        self.checker = digests.OutsideChecker(store.state_dir, store.root, store.ideas_dir)
        self.written = []
        self.removed = []

    def load(self, idea_id, check_outside=True):
        p = index.find(self.store.ideas_dir, idea_id)
        if p is None:
            raise Refused(f"{idea_id} does not exist")
        if check_outside and self.checker.changed(p):
            raise Refused(f"{idea_id} was changed outside the writer", OUTSIDE_HINT.format(id=idea_id))
        try:
            idea = parse(p.read_text(encoding="utf-8"))
        except SchemaError as ex:
            raise Refused(f"{idea_id} is not a valid idea file: {ex}", OUTSIDE_HINT.format(id=idea_id))
        self.reader.overrides[idea_id] = idea
        return idea, p

    def save(self, idea, path):
        index.atomic_write(path, render(idea))
        self.reader.overrides[idea.id] = idea
        self.written.append(Path(path))

    def relocate(self, idea, old_path, new_path):
        Path(new_path).parent.mkdir(parents=True, exist_ok=True)
        self.save(idea, new_path)
        if Path(old_path).resolve() != Path(new_path).resolve():
            os.unlink(old_path)
            self.removed.append(Path(old_path))
            self.written = [w for w in self.written if w.resolve() != Path(old_path).resolve()]


@contextlib.contextmanager
def writing(store, create=False):
    d = store.ideas_dir
    if create:
        d.mkdir(parents=True, exist_ok=True)
    elif not d.is_dir():
        raise Refused(f"there is no ideas folder at {d}", "open an idea first with `idea open`")
    gi = d / ".gitignore"
    if not gi.exists():
        gi.write_text(".lock\n", encoding="utf-8")
    with open(d / ".lock", "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        s = Session(store)
        try:
            yield s
        except BaseException:
            # A write cut short between two files (a take-down) leaves no outside change:
            # the index is rebuilt and the digests of the files saved are recorded.
            if s.written or s.removed:
                index.write(d)
                digests.record(store.state_dir, store.root, s.written, s.removed)
            raise
        index.write(d)
        digests.record(store.state_dir, store.root, s.written, s.removed)


# ------------------------------------------------------------------ helpers

def _text(value, what, comma=True):
    err = free_text_error(value, what, comma=comma)
    if err:
        raise Refused(err)
    return value


def _problem_lines(text):
    if text is None or not text.strip():
        raise Refused("the problem must not be empty")
    lines = text.replace("\r\n", "\n").strip("\n").split("\n")
    return lines


def _budget(n):
    if n is None or n < 100:
        raise Refused("the size budget must be at least 100 lines")
    return n


def _active(idea, what):
    if idea.status != "active":
        raise Refused(f"{idea.id} is {idea.status}; {what} needs an active idea",
                      f"`idea restore {idea.id}` makes it active again, if the person wants that")


def _touch(idea):
    idea.header["updated"] = clock.today()


def _new_header(idea_id, title, today, resolves_into, budget):
    return {"id": idea_id, "title": title, "status": "active", "opened": today, "updated": today,
            "last_progress": today, "update_count": 0, "reports_since_progress": 0, "movements": 0,
            "resolves_into": list(resolves_into), "budget_lines": budget}


def _template():
    return TEMPLATE.read_text(encoding="utf-8")


def _next_id(store):
    return f"IDEA-{index.next_idea_number(store.ideas_dir):03d}"


# ------------------------------------------------------------------ commands

def open_idea(store, title, problem, resolves_into=(), budget=None):
    _text(title, "the title")
    lines = _problem_lines(problem)
    _budget(budget)
    for r in resolves_into:
        _text(r, "a resolves-into value")
    with writing(store, create=True) as s:
        idea_id = _next_id(store)
        today = clock.today()
        idea = new_idea(_new_header(idea_id, title, today, resolves_into, budget), lines, template=_template())
        s.save(idea, store.ideas_dir / f"{idea_id}.md")
    state.set_active(store.state_dir, store.ideas_dir, idea_id)
    return {"ok": True, "id": idea_id, "selected": True}


def _status_of(text):
    m = re.search(r'^status: "([a-z]+)"$', text, re.M)
    return m.group(1) if m else None


def other_linking(store, reader, idea_id):
    """The other active or resolved ideas that may hold a `contradicts` link into this one.

    index.yml holds only headers, so this scans the files, and parses (through `reader`) only
    those with a `*contradicts:*` line naming ` in <idea_id>`.
    """
    pattern = re.compile(rf"^\*contradicts:\* .*\bin {re.escape(idea_id)}(?:,|$)", re.M)
    out = []
    for oid, p in index.idea_files(store.ideas_dir):
        if oid == idea_id:
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if _status_of(text) not in ("active", "resolved") or not pattern.search(text):
            continue
        if reader.load(oid) is not None and oid not in out:
            out.append(oid)
    return out


def _elsewhere(store, reader, entry, old_idea, except_ids):
    """Entries of other active ideas that `rest on` the taken-down entry, and their questions
    it answers (idea-import.md, "Conflicts with a resolved idea")."""
    out = []
    needle = f" in {old_idea.id}"
    for oid, p in index.idea_files(store.ideas_dir):
        if oid in except_ids:
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if _status_of(text) != "active" or needle not in text:
            continue
        other = reader.load(oid)
        if other is None:
            continue

        def names(r):
            return r.idea == old_idea.id and old_idea.follow(r.entry)[0] == entry

        for e in other.entries():
            if any(names(r) for link in e.links("rests on") for r in link.refs):
                out.append(f"{e.id} in {oid}")
        for q in other.sections["Qr"]:
            ref = other.latest_answer(q)
            if ref is not None and names(ref):
                out.append(f"{q.id} in {oid}")
    return out


def record(store, idea_id, report_text, reconcile=False):
    try:
        rep = parse_report(report_text)
    except ReportError as ex:
        raise Refused(str(ex), "fix that line of the report; nothing was written")
    with writing(store) as s:
        idea, path = s.load(idea_id)
        # A take-down writes into the resolved idea it names: load it now, which refuses
        # an outside change and makes the reader return it.
        olds = {}
        for d in rep.take_downs():
            if d.idea != idea_id and d.idea not in olds and index.find(store.ideas_dir, d.idea) is not None:
                olds[d.idea] = s.load(d.idea)
        others = other_linking(store, s.reader, idea_id) if rep.confirms() else ()
        new, res = apply_report(idea, rep, reconcile, s.reader, clock.today(), others)
        for td in res.taken_down:
            entry, _, old_id = td["entry"].partition(" in ")
            td["elsewhere"] = _elsewhere(store, s.reader, entry, olds[old_id][0], {idea_id, old_id})
        for other in res.others_written:
            s.save(other, olds[other.id][1])
        try:
            s.save(new, path)
        except Exception as ex:
            if res.others_written:
                written = ", ".join(o.id for o in res.others_written)
                raise Refused(f"{idea_id} could not be written after {written} was: {ex}",
                              f"run `idea record --repair {res.others_written[0].id}`")
            raise
    lines = render(new).count("\n")
    budget = None
    if lines > new.header["budget_lines"]:
        budget = {"lines": lines, "budget": new.header["budget_lines"], "prunable": prunable(new, s.reader)}
    out = {"ok": True, "id": idea_id, "assigned": res.assigned, "moved": res.moved,
           "reopened": res.reopened, "readded": res.readded, "progress": res.progress,
           "warnings": res.warnings, "budget": budget}
    if res.taken_down:
        out["taken_down"] = res.taken_down
    return out


def record_repair(store, idea_id):
    """Add the missing half of a take-down cut short: the link on the active idea's entry
    for each `invalidated by` note, and `set aside` note naming another idea, in `idea_id`."""
    repaired = []
    with writing(store) as s:
        old, _ = s.load(idea_id, check_outside=False)
        changed = {}
        for e in old.entries():
            for n in e.notes():
                if n.kind == "invalidated by":
                    by, link_name = n.ref, "invalidates"
                elif n.kind == "set aside" and n.by_idea and n.by_idea != idea_id:
                    by, link_name = Ref(n.by, n.by_idea), "kills"
                else:
                    continue
                if by.idea not in changed:
                    if index.find(store.ideas_dir, by.idea) is None:
                        raise Refused(f"{by.idea} does not exist")
                    changed[by.idea] = (s.load(by.idea), False)
                (other, path), dirty = changed[by.idea]
                end, _ = other.follow(by.entry)
                ent = other.get(end) if end not in (None, "-") else None
                if ent is None:
                    raise Refused(f"{by} can no longer be followed to a live entry")
                if any(r.idea == idea_id and old.follow(r.entry)[0] == e.id
                       for link in ent.links(link_name) for r in link.refs):
                    continue
                _active(other, "record --repair")
                ent.tail.append(Link(link_name, [Ref(e.id, idea_id)]))
                changed[by.idea] = ((other, path), True)
                repaired.append(f"{end} {link_name} {e.id} in {idea_id}")
        if not repaired:
            raise Refused(f"no take-down link is missing for {idea_id}; nothing to repair")
        first = None
        for oid, ((other, path), dirty) in changed.items():
            if dirty:
                _touch(other)
                s.save(other, path)
                first = first or oid
    return {"ok": True, "id": first, "repaired": repaired}


def fork(store, src_id, qid, title, problem=None, budget=None):
    _text(title, "the title")
    _budget(budget)
    with writing(store) as s:
        src, src_path = s.load(src_id)
        _active(src, "fork")
        q = src.get(qid)
        if q is None:
            end, _ = src.follow(qid)
            raise Refused(f"{qid} is not live in {src_id}" + (f"; its content is now {end}" if end else ""))
        if q.prefix != "Q" or q.resolved or not src.is_standing(qid):
            raise Refused(f"only an open question can be forked; {qid} is not one")
        if q.links("forked to"):
            raise Refused(f"{qid} has already been forked to {q.links('forked to')[0].refs[0]}")
        lines = _problem_lines(problem) if problem is not None else [q.headline]
        new_id = _next_id(store)
        today = clock.today()
        new = new_idea(_new_header(new_id, title, today, [], budget), lines,
                       forked_from=Ref(qid, src_id), template=_template())
        s.save(new, store.ideas_dir / f"{new_id}.md")
        q.tail.append(Link("forked to", [Ref(None, new_id)]))
        _touch(src)
        s.save(src, src_path)
    state.set_active(store.state_dir, store.ideas_dir, new_id)
    return {"ok": True, "id": new_id, "selected": True}


def fork_repair(store, idea_id):
    with writing(store) as s:
        new, _ = s.load(idea_id, check_outside=False)
        ff = new.forked_from
        if ff is None:
            raise Refused(f"{idea_id} was not forked from another idea")
        src, src_path = s.load(ff.idea)
        _active(src, "fork --repair")
        end, _ = src.follow(ff.entry)
        q = src.get(end) if end not in (None, "-") else None
        if q is None:
            raise Refused(f"{ff} can no longer be followed to a live entry")
        if any(r.idea == idea_id for l in q.links("forked to") for r in l.refs):
            raise Refused(f"{end} in {ff.idea} already has '*forked to:* {idea_id}'; nothing to repair")
        q.tail.append(Link("forked to", [Ref(None, idea_id)]))
        _touch(src)
        s.save(src, src_path)
    return {"ok": True, "id": ff.idea, "repaired": f"{end} forked to {idea_id}"}


def _simple_change(store, idea_id, what, change):
    with writing(store) as s:
        idea, path = s.load(idea_id)
        _active(idea, what)
        change(idea)
        _touch(idea)
        s.save(idea, path)
    return {"ok": True, "id": idea_id}


def set_resolves_into(store, idea_id, add=None, drop=None):
    def change(idea):
        values = idea.header["resolves_into"]
        if add is not None:
            _text(add, "a resolves-into value")
            if add in values:
                raise Refused(f"{idea_id} already resolves into '{add}'")
            values.append(add)
        else:
            if drop not in values:
                raise Refused(f"{idea_id} does not resolve into '{drop}'")
            values.remove(drop)
    out = _simple_change(store, idea_id, "resolves-into", change)
    return out


def retitle(store, idea_id, title=None, problem=None):
    if title is None and problem is None:
        raise Refused("give --title, --problem or both")
    if title is not None:
        _text(title, "the title")
    lines = _problem_lines(problem) if problem is not None else None

    def change(idea):
        if title is not None:
            idea.header["title"] = title
        if lines is not None:
            idea.problem = lines
    return _simple_change(store, idea_id, "retitle", change)


def set_budget(store, idea_id, lines):
    _budget(lines)

    def change(idea):
        idea.header["budget_lines"] = lines
    return _simple_change(store, idea_id, "budget", change)


def prune(store, idea_id, entries):
    pruned = []
    with writing(store) as s:
        idea, path = s.load(idea_id)
        _active(idea, "prune")
        for qid in entries:
            q = idea.get(qid)
            if q is None or q.prefix != "Q":
                raise Refused(f"{qid} is not a question of {idea_id}")
            if not q.resolved:
                raise Refused(f"{qid} is not answered; only answered questions can be pruned")
            ref = idea.latest_answer(q)
            if ref.idea and ref.idea != idea.id:
                raise Refused(f"{qid} is answered from {ref.idea}; a question answered from another idea is not pruned")
            if not idea.answer_stands(q, s.reader):
                raise Refused(f"{qid}'s answer {ref} no longer stands; it cannot be pruned")
            end, _ = idea.follow(ref.entry)
            idea.remove_entry(q)
            idea.history.append(HistoryRow(qid, end, "pruned", clock.today(), q.headline))
            pruned.append(qid)
        _touch(idea)
        s.save(idea, path)
    return {"ok": True, "id": idea_id, "pruned": pruned}


def _all_ideas(store, reader, except_id=None):
    for idea_id, _p in index.idea_files(store.ideas_dir):
        if idea_id != except_id:
            other = reader.load(idea_id)
            if other is not None:
                yield other


def open_items(store, idea, reader):
    """What closing lists: open questions, risks not closed (here and elsewhere), must failures."""
    left = []
    for q in idea.sections["Q"]:
        if idea.is_standing(q.id):
            forks = [r.idea for l in q.links("forked to") for r in l.refs]
            left.append((q.id, forks[-1] if forks else None))
    risks = [(rk.id, idea.risk_state(rk)) for rk in idea.sections["RK"] if idea.is_standing(rk.id)]
    for other in _all_ideas(store, reader, idea.id):
        seen = set()
        for rk, st, _ref in idea.threatened_here(other, reader):
            if rk not in seen:
                seen.add(rk)
                risks.append((f"{rk} in {other.id}", st))
    fails = [(cn, str(req)) for cn, req in idea.fails_must(reader)]
    return left, risks, fails


def resolve(store, idea_id, summary):
    _text(summary, "the summary")
    with writing(store) as s:
        idea, path = s.load(idea_id)
        _active(idea, "resolve")
        conflicts = idea.open_conflicts(s.reader, other_linking(store, s.reader, idea_id))
        if conflicts:
            raise Refused(conflict_message(idea_id, conflicts, s.reader))
        today = clock.today()
        left, risks, fails = open_items(store, idea, s.reader)
        idea.resolution.append(f"{today} · resolved · {summary}")
        if left:
            idea.resolution.append(f"{today} · left open · " + ", ".join(
                q + (f" (forked to {f})" if f else "") for q, f in left))
        if risks:
            idea.resolution.append(f"{today} · risks not closed · " + ", ".join(f"{r} ({st})" for r, st in risks))
        if fails:
            idea.resolution.append(f"{today} · fails a must · " + ", ".join(f"{c} fails {r}" for c, r in fails))
        idea.header["status"] = "resolved"
        _touch(idea)
        s.save(idea, path)
    return {"ok": True, "id": idea_id, "status": "resolved", "left_open": [q for q, _ in left],
            "risks_not_closed": [{"id": r, "state": st} for r, st in risks],
            "fails_must": [{"entry": c, "requirement": r} for c, r in fails]}


def archive(store, idea_id, status, reason, by=None):
    _text(reason, "the reason")
    if status not in ("abandoned", "superseded"):
        raise Refused("--status must be abandoned or superseded")
    if status == "superseded" and not by:
        raise Refused("a superseded idea names the idea that replaces it (--by IDEA-NNN)")
    if status == "abandoned" and by:
        raise Refused("--by goes only with --status superseded")
    with writing(store) as s:
        idea, path = s.load(idea_id)
        if status == "abandoned":
            _active(idea, "archive --status abandoned")
        elif idea.status not in ("active", "resolved"):
            raise Refused(f"{idea_id} is {idea.status}; only an active or resolved idea can be superseded")
        today = clock.today()
        if status == "superseded":
            if by == idea_id:
                raise Refused("an idea cannot supersede itself")
            if index.find(store.ideas_dir, by) is None:
                raise Refused(f"{by} does not exist")
            idea.resolution.append(f"{today} · superseded by {by} · {reason}")
        else:
            idea.resolution.append(f"{today} · abandoned · {reason}")
        idea.header["status"] = status
        _touch(idea)
        new_path = store.ideas_dir / ".archive" / f"{idea_id}.md"
        s.relocate(idea, path, new_path)
    return {"ok": True, "id": idea_id, "status": status, "path": store.rel(new_path)}


def restore(store, idea_id):
    with writing(store) as s:
        idea, path = s.load(idea_id)
        if idea.status == "active":
            raise Refused(f"{idea_id} is already active")
        idea.resolution.append(f"{clock.today()} · restored")
        idea.header["status"] = "active"
        _touch(idea)
        new_path = store.ideas_dir / f"{idea_id}.md"
        s.relocate(idea, path, new_path)
    return {"ok": True, "id": idea_id, "status": "active", "path": store.rel(new_path)}


def adopt(store, idea_id):
    with writing(store) as s:
        p = index.find(store.ideas_dir, idea_id)
        if p is None:
            raise Refused(f"{idea_id} does not exist")
        try:
            idea = parse(p.read_text(encoding="utf-8"))
        except SchemaError as ex:
            raise Refused(f"{idea_id} cannot be adopted: invariant 1: {ex}", "undo the change, or fix the file by hand")
        except UnicodeDecodeError:
            raise Refused(f"{idea_id} cannot be adopted: it is not UTF-8 text")
        s.reader.overrides[idea_id] = idea
        bad = failures(check_idea(idea, s.reader, path=p))
        if bad:
            raise Refused(f"{idea_id} cannot be adopted: " + "; ".join(b.message for b in bad[:3]),
                          "undo the change, or fix the file by hand and adopt again")
        s.written.append(p)
    return {"ok": True, "id": idea_id, "adopted": True}


def select(store, idea_id):
    if idea_id is None:
        state.set_active(store.state_dir, store.ideas_dir, None)
        return {"ok": True, "id": None, "selected": False}
    p = index.find(store.ideas_dir, idea_id)
    if p is None:
        raise Refused(f"{idea_id} does not exist")
    reader = store.reader()
    idea = reader.load(idea_id)
    if idea is None:
        raise Refused(f"{idea_id} is not a valid idea file", f"run `idea check {idea_id}`")
    if idea.status != "active":
        raise Refused(f"{idea_id} is {idea.status}; only an active idea can be selected")
    state.set_active(store.state_dir, store.ideas_dir, idea_id)
    return {"ok": True, "id": idea_id, "selected": True}


def reindex(store):
    with writing(store):
        pass
    return {"ok": True, "id": None, "reindexed": True}


# ------------------------------------------------------------------ whole-folder check

def check(store, idea_id=None):
    """Failures, warnings and information for one idea, or for every idea and the index."""
    reader = store.reader()
    checker = digests.OutsideChecker(store.state_dir, store.root, store.ideas_dir)
    files = index.idea_files(store.ideas_dir)
    problems = []
    if idea_id is not None and not any(i == idea_id for i, _ in files):
        raise Refused(f"{idea_id} does not exist")
    by_id = {}
    for i, p in files:
        by_id.setdefault(i, []).append(p)
    ideas = {}
    for i, paths in by_id.items():
        for p in paths:
            try:
                ideas.setdefault(i, parse(p.read_text(encoding="utf-8")))
            except (SchemaError, UnicodeDecodeError) as ex:
                if idea_id in (None, i):
                    problems.append(parse_problem(i, ex))
    targets = [idea_id] if idea_id else sorted(by_id, key=idea_number)
    for i in targets:
        paths = by_id.get(i, [])
        if len(paths) > 1:
            problems.append(Problem(i, None, "failure", "duplicate-idea",
                                    f"invariant 3: {i} is used by two files: " + ", ".join(store.rel(p) for p in paths)))
        for p in paths:
            if checker.changed(p):
                problems.append(Problem(i, None, "failure", "changed-outside",
                                        f"{store.rel(p)} was changed outside the writer; " + OUTSIDE_HINT.format(id=i)))
        idea = ideas.get(i)
        if idea is None:
            continue
        problems += check_idea(idea, reader, path=paths[0])
        for other in ideas.values():
            if other.id == i:
                continue
            if other.status in ("active", "resolved"):
                for a in idea.open_conflicts(reader, [other.id]):
                    side, _, here = a.partition(" contradicts ")
                    if side.endswith(f" in {other.id}"):
                        problems.append(Problem(i, here, "info", "contradiction", a))
            for rk, st, ref in idea.threatened_here(other, reader):
                problems.append(Problem(i, ref.entry, "info", "risk-elsewhere",
                                        f"{rk} in {other.id} ({st}) threatens {ref.entry}"))
    if idea_id is None:
        if store.ideas_dir.is_dir() and index.differs(store.ideas_dir):
            problems.append(Problem(None, None, "failure", "index",
                                    "index.yml differs from a rebuild from the idea headers; run `idea reindex`"))
        for i in index.stored_ids(store.ideas_dir):
            if i not in by_id:
                problems.append(Problem(i, None, "failure", "missing-file",
                                        f"index.yml lists {i}, but it has no file"))
    return problems
