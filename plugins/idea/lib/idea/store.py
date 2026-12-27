"""The writer's commands: lock, read, check, write atomically, rebuild the index, record digests."""

from __future__ import annotations

import contextlib
import fcntl
import os
import re
from collections.abc import Callable, Generator, Iterable, Iterator
from functools import partial
from pathlib import Path
from typing import Any

from . import addresses, clock, closure, digests, flaws, gitutil, index, merged, migrate, oldform, review, state
from .apply import Refused, Result, apply_report, conflict_message, prunable, prune_entry
from .check import Problem, check_idea, failures, parse_problem
from .document import (
    Idea,
    Link,
    Load,
    Ref,
    SchemaError,
    idea_number,
    new_idea,
    parse,
    render,
)
from .freetext import free_text_error
from .report import Report, ReportError, parse_report

PLUGIN_ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = PLUGIN_ROOT / "templates" / "idea.md"
OUTSIDE_HINT = "run `idea check {id}`; if the change is wanted, run `idea adopt {id}`, otherwise undo it"

# A node of the closure: (idea ID, entry ID).
Node = tuple[str, str]


class Store:
    def __init__(self, ideas_dir: str | Path, state_dir: str | Path) -> None:
        self.ideas_dir = Path(ideas_dir)
        self.state_dir = Path(state_dir)
        self.root = gitutil.toplevel(self.ideas_dir)
        # What a path in a source's address starts from: the repository, or the folder that holds the
        # ideas folder when git is not used.
        self.base = self.root or self.ideas_dir.resolve().parent
        # What migrating the folder did in this command's writing sessions (release 3).
        self.migration = migrate.Migration()

    def rel(self, path: str | Path) -> str:
        path = Path(path).resolve()
        if self.root is not None:
            try:
                return str(path.relative_to(self.root))
            except ValueError:
                pass
        return str(path)

    def reader(self) -> Reader:
        return Reader(self.ideas_dir)


class Reader:
    """Cached, lenient loading of ideas for following citations (None when missing or invalid)."""

    def __init__(self, ideas_dir: str | Path, overrides: dict[str, Idea | None] | None = None) -> None:
        self.ideas_dir = Path(ideas_dir)
        self.cache: dict[str, Idea | None] = {}
        self.overrides = overrides if overrides is not None else {}

    def load(self, idea_id: str) -> Idea | None:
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
    def __init__(self, store: Store) -> None:
        self.store = store
        self.reader = Reader(store.ideas_dir, overrides={})
        self.checker = digests.OutsideChecker(store.state_dir, store.root, store.ideas_dir)
        self.written: list[Path] = []
        self.removed: list[Path] = []
        # The merge record this session wrote (`merged.keep`), whose copies its own write keeps.
        self.merge_record: str | None = None

    def load(self, idea_id: str, *, check_outside: bool = True) -> tuple[Idea, Path]:
        p = index.find(self.store.ideas_dir, idea_id)
        if p is None:
            raise Refused(f"{idea_id} does not exist")
        if check_outside and self.checker.changed(p):
            raise Refused(f"{idea_id} was changed outside the writer", OUTSIDE_HINT.format(id=idea_id))
        try:
            idea = parse(p.read_text(encoding="utf-8"))
        except SchemaError as ex:
            raise Refused(f"{idea_id} is not a valid idea file: {ex}", OUTSIDE_HINT.format(id=idea_id)) from ex
        self.reader.overrides[idea_id] = idea
        return idea, p

    def save(self, idea: Idea, path: str | Path) -> None:
        index.atomic_write(path, render(idea))
        self.reader.overrides[idea.id] = idea
        self.written.append(Path(path))

    def save_text(self, path: str | Path, text: str) -> None:
        """Write a staging file, or an idea file a quick undo puts back, atomically; its digest
        is recorded like an idea's."""
        index.atomic_write(path, text)
        self.written.append(Path(path))

    def remove(self, path: str | Path) -> None:
        """Delete a staging file, or the new idea a quick undo takes back; its digest is dropped."""
        if Path(path).exists():
            os.unlink(path)
        self.removed.append(Path(path))
        self.written = [w for w in self.written if w.resolve() != Path(path).resolve()]

    def relocate(self, idea: Idea, old_path: str | Path, new_path: str | Path) -> None:
        Path(new_path).parent.mkdir(parents=True, exist_ok=True)
        self.save(idea, new_path)
        if Path(old_path).resolve() != Path(new_path).resolve():
            os.unlink(old_path)
            self.removed.append(Path(old_path))
            self.written = [w for w in self.written if w.resolve() != Path(old_path).resolve()]


@contextlib.contextmanager
def writing(store: Store, *, create: bool = False) -> Generator[Session, None, None]:
    """A writing session, under the folder's lock. It first finishes a merge or a quick undo
    cut short and migrates the folder; as it ends, it deletes the undo copies of every merge
    into an idea it wrote or removed but its own (idea-undo-and-reviewers.md, "The merge
    record"), rebuilds the index and records the digests of the files it saved."""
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
            merged.recover(s)
            store.migration.add(migrate.migrate_folder(s))
            merged.drop_copies(s)  # of a merge from before the upgrade: the idea is another file now
            s.written, s.removed = [], []
            yield s
        except BaseException:
            # A write cut short between two files (a take-down) leaves no outside change:
            # the index is rebuilt and the digests of the files saved are recorded.
            if s.written or s.removed:
                merged.drop_copies(s)
                index.write(d)
                digests.record(store.state_dir, s.written, s.removed)
            raise
        merged.drop_copies(s)
        index.write(d)
        digests.record(store.state_dir, s.written, s.removed)


# ------------------------------------------------------------------ helpers


def checked_text(value: str, what: str, *, comma: bool = True) -> str:
    err = free_text_error(value, what, comma=comma)
    if err:
        raise Refused(err)
    return value


def problem_lines(text: str | None) -> list[str]:
    if text is None or not text.strip():
        raise Refused("the problem must not be empty")
    return text.replace("\r\n", "\n").strip("\n").split("\n")


def checked_budget(n: int | None) -> int:
    if n is None or n < 100:
        raise Refused("the size budget must be at least 100 lines")
    return n


def _active(idea: Idea, what: str) -> None:
    if idea.status != "active":
        raise Refused(
            f"{idea.id} is {idea.status}; {what} needs an active idea",
            f"`idea restore {idea.id}` makes it active again, if the person wants that",
        )


def _touch(idea: Idea) -> None:
    idea.header["updated"] = clock.today()


def new_idea_header(
    idea_id: str, title: str, today: str, resolves_into: Iterable[str], budget: int | None
) -> dict[str, Any]:
    return {
        "id": idea_id,
        "title": title,
        "status": "active",
        "opened": today,
        "updated": today,
        "last_progress": today,
        "update_count": 0,
        "reports_since_progress": 0,
        "movements": 0,
        "resolves_into": list(resolves_into),
        "budget_lines": budget,
    }


def idea_template() -> str:
    return TEMPLATE.read_text(encoding="utf-8")


def next_idea_id(store: Store) -> str:
    return f"IDEA-{index.next_idea_number(store.ideas_dir):03d}"


# ------------------------------------------------------------------ check records (--session)
#
# With a session, a writing command brings the record of each file it writes up to date,
# applies the record gates, writes, prepares a check of each file "The commands" lists, and
# updates counts.json (idea-import.md, "What the writer keeps"). Without one, none of this runs.


def _before(store: Store, s: Session, session: str | None, *ids: str) -> None:
    if session is None:
        return
    for i in ids:
        review.bring_up_to_date(store, i, s.checker)


def _refuse_gate(g: review.GateResult, idea_id: str) -> None:
    if g.message:
        raise Refused(
            g.message, review.gate_hint(idea_id), extra={"not_blocking": g.not_blocking} if g.not_blocking else None
        )


def _canon(res: Result | None, home_id: str) -> Callable[[Node], Node | None]:
    """A node of the idea as a report leaves it, in the terms of the idea before the report:
    an entry the report adds is None; one it moves, its identifier before."""
    added: set[str] = set(res.assigned.values()) if res is not None else set()
    back = {v: k for k, v in res.moved.items()} if res is not None else {}

    def c(node: Node) -> Node | None:
        if node[0] != home_id:
            return node
        if node[1] in added:
            return None
        return (node[0], back.get(node[1], node[1]))

    return c


def confirm_scope(store: Store, rep: Report, res: Result | None, new: Idea, load: Load) -> review.Scope:
    """The scope of a confirming report's gate: the conclusions it confirms and the questions
    it answers with them, in `new`, the idea with the report applied (or, when it could not
    be applied, the idea as it stands), and all they depend on."""
    g = closure.Graph(store, load, overrides=[new])
    cns, qs = closure.gated_items(rep, res, new)
    nodes = g.closure([(new.id, x) for x in cns + qs])
    names = cns or [ident for _l, ident in rep.confirms()]
    return review.Scope(g, new, nodes, names, f"confirming {closure.subject(names)}")


def _confirm_gate(
    store: Store, idea_id: str, before: Idea, rep: Report, res: Result | None, new: Idea, load: Load
) -> review.GateResult:
    scope = confirm_scope(store, rep, res, new, load)
    return review.gate(
        store,
        idea_id,
        needs_full=True,
        what="confirm",
        idea=before,
        scope=scope,
        stand_in=review.idea_stand_in(store, idea_id, before, scope, _canon(res, idea_id)),
    )


def g_subject(rep: Report, res: Result | None, new: Idea) -> list[str]:
    cns, _qs = closure.gated_items(rep, res, new)
    return cns or [ident for _l, ident in rep.confirms()]


def resolve_scope(store: Store, idea: Idea, load: Load) -> review.Scope:
    """The scope of `resolve`: the idea as a whole; its standing conclusions' set reaches the
    other ideas whose findings also block (sub-question E)."""
    g = closure.Graph(store, load, overrides=[idea])
    cns = [e.id for e in idea.sections["CN"] if idea.is_standing(e.id)]
    nodes = g.closure([(idea.id, x) for x in cns])
    return review.Scope(g, idea, nodes, cns, f"resolving {idea.id}", all_own=True)


def contradicts_targets(*ideas: Idea | None) -> list[str]:
    """The other ideas that the `contradicts` and `targets` links of these ideas point into."""
    out: list[str] = []
    for idea in ideas:
        if idea is None:
            continue
        for e in idea.entries():
            for link in e.links("contradicts") + e.links("targets"):
                for r in link.refs:
                    if r.idea and r.idea != idea.id and r.idea not in out:
                        out.append(r.idea)
    return out


def _after(
    store: Store,
    s: Session,
    session: str | None,
    out: dict[str, Any],
    written: Iterable[str],
    prepare: Iterable[str] = (),
    *,
    auto_check: bool = True,
    linked: Iterable[str] = (),
) -> None:
    """Prepare a check of each file in `prepare` that has an uncovered change, then update
    counts.json for each file written and each idea its `contradicts` links point into."""
    if session is None:
        return
    if auto_check:
        for i in prepare:
            r = review.prepare(store, i, session, reader=s.reader)
            if r is not None:
                out["review"] = r
    done: set[str] = set()
    for i in list(written) + list(linked):
        if i not in done and index.find(store.ideas_dir, i) is not None:
            done.add(i)
            review.write_counts(store, i, s.reader)


# ------------------------------------------------------------------ commands


def open_idea(
    store: Store,
    title: str,
    problem: str | None,
    resolves_into: Iterable[str] = (),
    budget: int | None = None,
    session: str | None = None,
) -> dict[str, Any]:
    checked_text(title, "the title")
    lines = problem_lines(problem)
    checked_budget(budget)
    for r in resolves_into:
        checked_text(r, "a resolves-into value")
    with writing(store, create=True) as s:
        idea_id = next_idea_id(store)
        today = clock.today()
        idea = new_idea(new_idea_header(idea_id, title, today, resolves_into, budget), lines, template=idea_template())
        s.save(idea, store.ideas_dir / f"{idea_id}.md")
        out = {"ok": True, "id": idea_id, "selected": True}
        _before(store, s, session, idea_id)  # the new idea's record starts as a baseline
        _after(store, s, session, out, [idea_id])
    state.set_active(store.state_dir, store.ideas_dir, idea_id)
    return out


def _status_of(text: str) -> str | None:
    m = re.search(r'^status: "([a-z]+)"$', text, re.MULTILINE)
    return m.group(1) if m else None


def other_linking(store: Store, reader: Reader, idea_id: str) -> list[str]:
    """The other active or resolved ideas that may hold a `contradicts` or `targets` link into
    this one.

    index.yml holds only headers, so this scans the files, and parses (through `reader`) only
    those with a `*contradicts:*` or `*targets:*` line naming ` in <idea_id>`.
    """
    pattern = re.compile(rf"^\*(?:contradicts|targets):\* .*\bin {re.escape(idea_id)}(?:,|$)", re.MULTILINE)
    out: list[str] = []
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


def _elsewhere(store: Store, reader: Reader, entry: str, old_idea: Idea, except_ids: Iterable[str]) -> list[str]:
    """Entries of other active ideas that `rest on` the taken-down entry, and their questions
    it answers (idea-import.md, "Conflicts with a resolved idea")."""
    out: list[str] = []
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

        def names(r: Ref) -> bool:
            return r.idea == old_idea.id and old_idea.follow(r.entry)[0] == entry

        out.extend(
            f"{e.id} in {oid}"
            for e in other.entries()
            if any(names(r) for link in e.links("rests on") for r in link.refs)
        )
        for q in other.sections["Qr"]:
            ref = other.latest_answer(q)
            if ref is not None and names(ref):
                out.append(f"{q.id} in {oid}")
    return out


def _parsed_report(report_text: str, idea_id: str) -> Report:
    try:
        rep = parse_report(report_text)
    except ReportError as ex:
        raise Refused(str(ex), "fix that line of the report; nothing was written") from ex
    if rep.imports():
        line = min([s.line for s in rep.sources] + [c.line for c in rep.citations()])
        raise Refused(
            f"report line {line}: an imported claim cannot be recorded in {idea_id} directly",
            f"imported claims are staged first: run `idea stage {idea_id}`",
        )
    return rep


def _taken_down_ideas(store: Store, s: Session, rep: Report, idea_id: str) -> dict[str, tuple[Idea, Path]]:
    """The resolved ideas the report's take-downs name, loaded: a take-down writes into the
    resolved idea it names, so loading it now refuses an outside change and makes the reader
    return it."""
    olds: dict[str, tuple[Idea, Path]] = {}
    for d in rep.take_downs():
        if d.idea != idea_id and d.idea not in olds and index.find(store.ideas_dir, d.idea) is not None:
            olds[d.idea] = s.load(d.idea)
    return olds


def _apply_gated(
    store: Store, s: Session, idea_id: str, idea: Idea, rep: Report, *, reconcile: bool, gated: bool
) -> tuple[Idea, Result, review.GateResult | None]:
    """Apply the report. The record gates are applied to the idea as the report would leave it,
    before the open-conflict rule; a report that cannot be applied is gated as the idea stands."""
    others = other_linking(store, s.reader, idea_id) if rep.confirms() else ()
    gate_results: list[review.GateResult] = []

    def on_gate(new_idea: Idea, res_so_far: Result, load: Load) -> None:
        gate_results.append(_confirm_gate(store, idea_id, idea, rep, res_so_far, new_idea, load))
        _refuse_gate(gate_results[-1], idea_id)

    hook = on_gate if gated else None
    try:
        new, res = apply_report(
            idea, rep, reconcile=reconcile, load=s.reader, today=clock.today(), others=others, gate=hook, store=store
        )
    except Refused:
        if hook is not None and not gate_results:
            _refuse_gate(_confirm_gate(store, idea_id, idea, rep, None, idea, s.reader), idea_id)
        raise
    return new, res, gate_results[-1] if gate_results else None


def _save_recorded(
    s: Session, idea_id: str, new: Idea, path: Path, res: Result, olds: dict[str, tuple[Idea, Path]]
) -> None:
    """Write the resolved ideas the take-downs changed, then the idea."""
    for other in res.others_written:
        s.save(other, olds[other.id][1])
    try:
        s.save(new, path)
    except Exception as ex:
        if res.others_written:
            written = ", ".join(o.id for o in res.others_written)
            raise Refused(
                f"{idea_id} could not be written after {written} was: {ex}",
                f"run `idea record --repair {res.others_written[0].id}`",
            ) from ex
        raise


def _gate_checks(
    store: Store, idea_id: str, g: review.GateResult | None, rep: Report, res: Result, new: Idea
) -> dict[str, Any]:
    checks: dict[str, Any] = {}
    if g is not None and g.stand_in:
        review.note_stand_in(store, idea_id, g.stand_in, f"confirming {closure.subject(g_subject(rep, res, new))}")
        checks["stand_in"] = g.stand_in
    if g is not None and g.not_blocking:
        checks["not_blocking"] = g.not_blocking
    return checks


def over_budget(new: Idea, reader: Reader) -> dict[str, Any] | None:
    lines = render(new).count("\n")
    if lines > new.header["budget_lines"]:
        return {"lines": lines, "budget": new.header["budget_lines"], "prunable": prunable(new, reader)}
    return None


def record(
    store: Store,
    idea_id: str,
    report_text: str,
    *,
    reconcile: bool = False,
    session: str | None = None,
    auto_check: bool = True,
) -> dict[str, Any]:
    rep = _parsed_report(report_text, idea_id)
    with writing(store) as s:
        idea, path = s.load(idea_id)
        olds = _taken_down_ideas(store, s, rep, idea_id)
        _before(store, s, session, idea_id, *olds)
        gated = session is not None and bool(rep.confirms())
        new, res, g = _apply_gated(store, s, idea_id, idea, rep, reconcile=reconcile, gated=gated)
        for td in res.taken_down:
            entry, _, old_id = td["entry"].partition(" in ")
            td["elsewhere"] = _elsewhere(store, s.reader, entry, olds[old_id][0], {idea_id, old_id})
        _save_recorded(s, idea_id, new, path, res, olds)
        checks = _gate_checks(store, idea_id, g, rep, res, new)
        _after(
            store,
            s,
            session,
            checks,
            [idea_id] + [o.id for o in res.others_written],
            [idea_id],
            auto_check=auto_check,
            linked=contradicts_targets(idea, new),
        )
    out: dict[str, Any] = {
        "ok": True,
        "id": idea_id,
        "assigned": res.assigned,
        "moved": res.moved,
        "reopened": res.reopened,
        "readded": res.readded,
        "fixable": res.fixable,
        "reopened_flaws": res.reopened_flaws,
        "readded_flaws": res.readded_flaws,
        "progress": res.progress,
        "warnings": res.warnings,
        "budget": over_budget(new, s.reader),
    }
    if res.taken_down:
        out["taken_down"] = res.taken_down
    out.update(checks)
    return out


def record_repair(store: Store, idea_id: str, session: str | None = None, *, auto_check: bool = True) -> dict[str, Any]:
    """Add the missing half of a take-down cut short: the link on the active idea's entry
    for each `invalidated by` note, and `set aside` note naming another idea, in `idea_id`."""
    repaired: list[str] = []
    with writing(store) as s:
        old, _ = s.load(idea_id, check_outside=False)
        changed: dict[str, tuple[tuple[Idea, Path], bool]] = {}
        for e in old.entries():
            for n in e.notes():
                if n.kind == "invalidated by":
                    by, link_name = n.ref, "invalidates"
                elif n.kind == "set aside" and n.by_idea and n.by_idea != idea_id:
                    by, link_name = Ref(n.by, n.by_idea), "kills"
                else:
                    continue
                if by is None or by.idea is None:  # the grammar gives both notes an entry in an idea
                    raise SchemaError(f"{e.id}: a take-down note names no idea")
                if by.idea not in changed:
                    if index.find(store.ideas_dir, by.idea) is None:
                        raise Refused(f"{by.idea} does not exist")
                    changed[by.idea] = (s.load(by.idea), False)
                    _before(store, s, session, by.idea)
                (other, path), _dirty = changed[by.idea]
                end, _ = other.follow(by.entry)
                ent = other.get(end) if end not in (None, "-") else None
                if ent is None:
                    raise Refused(f"{by} can no longer be followed to a live entry")
                if any(
                    r.idea == idea_id and old.follow(r.entry)[0] == e.id
                    for link in ent.links(link_name)
                    for r in link.refs
                ):
                    continue
                _active(other, "record --repair")
                ent.tail.append(Link(link_name, [Ref(e.id, idea_id)]))
                changed[by.idea] = ((other, path), True)
                repaired.append(f"{end} {link_name} {e.id} in {idea_id}")
        if not repaired:
            raise Refused(f"no take-down link is missing for {idea_id}; nothing to repair")
        first = None
        dirty_ids: list[str] = []
        for oid, ((other, path), dirty) in changed.items():
            if dirty:
                _touch(other)
                s.save(other, path)
                first = first or oid
                dirty_ids.append(oid)
        out: dict[str, Any] = {"ok": True, "id": first, "repaired": repaired}
        _after(store, s, session, out, dirty_ids, dirty_ids, auto_check=auto_check)
    return out


def fork(
    store: Store,
    src_id: str,
    qid: str,
    title: str,
    problem: str | None = None,
    budget: int | None = None,
    session: str | None = None,
    *,
    auto_check: bool = True,
) -> dict[str, Any]:
    checked_text(title, "the title")
    checked_budget(budget)
    with writing(store) as s:
        src, src_path = s.load(src_id)
        _active(src, "fork")
        _before(store, s, session, src_id)
        q = src.get(qid)
        if q is None:
            end, _ = src.follow(qid)
            raise Refused(f"{qid} is not live in {src_id}" + (f"; its content is now {end}" if end else ""))
        if q.prefix != "Q" or q.resolved or not src.is_standing(qid):
            raise Refused(f"only an open question can be forked; {qid} is not one")
        if q.links("forked to"):
            raise Refused(f"{qid} has already been forked to {q.links('forked to')[0].refs[0]}")
        lines = problem_lines(problem) if problem is not None else [q.headline]
        new_id = next_idea_id(store)
        today = clock.today()
        new = new_idea(
            new_idea_header(new_id, title, today, [], budget),
            lines,
            forked_from=Ref(qid, src_id),
            template=idea_template(),
        )
        s.save(new, store.ideas_dir / f"{new_id}.md")
        q.tail.append(Link("forked to", [Ref(None, new_id)]))
        _touch(src)
        s.save(src, src_path)
        out = {"ok": True, "id": new_id, "selected": True}
        _before(store, s, session, new_id)  # the new idea's record starts as a baseline
        _after(store, s, session, out, [src_id, new_id], [src_id], auto_check=auto_check)
    state.set_active(store.state_dir, store.ideas_dir, new_id)
    return out


def fork_repair(store: Store, idea_id: str, session: str | None = None, *, auto_check: bool = True) -> dict[str, Any]:
    with writing(store) as s:
        new, _ = s.load(idea_id, check_outside=False)
        ff = new.forked_from
        if ff is None or ff.idea is None:  # a forked-from link always names its idea (G§9)
            raise Refused(f"{idea_id} was not forked from another idea")
        src, src_path = s.load(ff.idea)
        _active(src, "fork --repair")
        _before(store, s, session, ff.idea)
        end, _ = src.follow(ff.entry)
        q = src.get(end) if end not in (None, "-") else None
        if q is None:
            raise Refused(f"{ff} can no longer be followed to a live entry")
        if any(r.idea == idea_id for link in q.links("forked to") for r in link.refs):
            raise Refused(f"{end} in {ff.idea} already has '*forked to:* {idea_id}'; nothing to repair")
        q.tail.append(Link("forked to", [Ref(None, idea_id)]))
        _touch(src)
        s.save(src, src_path)
        out = {"ok": True, "id": ff.idea, "repaired": f"{end} forked to {idea_id}"}
        _after(store, s, session, out, [ff.idea], [ff.idea], auto_check=auto_check)
    return out


def _simple_change(
    store: Store,
    idea_id: str,
    what: str,
    change: Callable[[Idea], None],
    session: str | None = None,
    *,
    claims: bool = False,
    auto_check: bool = True,
) -> dict[str, Any]:
    """A change to the header or the problem. Only a changed problem holds a claim, so only
    it prepares a check ("The commands")."""
    with writing(store) as s:
        idea, path = s.load(idea_id)
        _active(idea, what)
        _before(store, s, session, idea_id)
        change(idea)
        _touch(idea)
        s.save(idea, path)
        out = {"ok": True, "id": idea_id}
        _after(store, s, session, out, [idea_id], [idea_id] if claims else (), auto_check=auto_check)
    return out


def set_resolves_into(
    store: Store,
    idea_id: str,
    add: str | None = None,
    drop: str | None = None,
    session: str | None = None,
) -> dict[str, Any]:
    def change(idea: Idea) -> None:
        values: list[str] = idea.header["resolves_into"]
        if add is not None:
            checked_text(add, "a resolves-into value")
            if add in values:
                raise Refused(f"{idea_id} already resolves into '{add}'")
            values.append(add)
        else:
            if drop not in values:
                raise Refused(f"{idea_id} does not resolve into '{drop}'")
            values.remove(drop)

    return _simple_change(store, idea_id, "resolves-into", change, session)


def retitle(
    store: Store,
    idea_id: str,
    title: str | None = None,
    problem: str | None = None,
    session: str | None = None,
    *,
    auto_check: bool = True,
) -> dict[str, Any]:
    if title is None and problem is None:
        raise Refused("give --title, --problem or both")
    if title is not None:
        checked_text(title, "the title")
    lines = problem_lines(problem) if problem is not None else None

    def change(idea: Idea) -> None:
        if title is not None:
            idea.header["title"] = title
        if lines is not None:
            idea.problem = lines

    return _simple_change(store, idea_id, "retitle", change, session, claims=lines is not None, auto_check=auto_check)


def set_budget(
    store: Store,
    idea_id: str,
    lines: int | None,
    session: str | None = None,
) -> dict[str, Any]:
    checked_budget(lines)

    def change(idea: Idea) -> None:
        idea.header["budget_lines"] = lines

    return _simple_change(store, idea_id, "budget", change, session)


def prune(
    store: Store,
    idea_id: str,
    entries: Iterable[str],
    session: str | None = None,
) -> dict[str, Any]:
    pruned: list[str] = []
    with writing(store) as s:
        idea, path = s.load(idea_id)
        _active(idea, "prune")
        _before(store, s, session, idea_id)
        for ident in entries:
            prune_entry(idea, ident, s.reader, clock.today())
            pruned.append(ident)
        _touch(idea)
        s.save(idea, path)
        _after(store, s, session, {}, [idea_id])
    return {"ok": True, "id": idea_id, "pruned": pruned}


def _all_ideas(store: Store, reader: Reader, except_id: str | None = None) -> Iterator[Idea]:
    for idea_id, _p in index.idea_files(store.ideas_dir):
        if idea_id != except_id:
            other = reader.load(idea_id)
            if other is not None:
                yield other


def open_items(
    store: Store, idea: Idea, reader: Reader
) -> tuple[list[tuple[str, str | None]], list[tuple[str, str]], list[tuple[str, str]]]:
    """What closing lists: open questions, risks not closed (here and elsewhere), must failures."""
    left: list[tuple[str, str | None]] = []
    for q in idea.sections["Q"]:
        if idea.is_standing(q.id):
            forks = [r.idea for link in q.links("forked to") for r in link.refs]
            left.append((q.id, forks[-1] if forks else None))
    risks = [(rk.id, idea.risk_state(rk)) for rk in idea.sections["RK"] if idea.is_standing(rk.id)]
    for other in _all_ideas(store, reader, idea.id):
        seen: set[str] = set()
        for rk, st, _ref in idea.threatened_here(other):
            if rk not in seen:
                seen.add(rk)
                risks.append((f"{rk} in {other.id}", st))
    fails = [(cn, str(req)) for cn, req in idea.fails_must(reader)]
    return left, risks, fails


def resolve(
    store: Store,
    idea_id: str,
    summary: str,
    session: str | None = None,
) -> dict[str, Any]:
    checked_text(summary, "the summary")
    with writing(store) as s:
        idea, path = s.load(idea_id)
        _active(idea, "resolve")
        _before(store, s, session, idea_id)
        g = None
        if session is not None:
            scope = resolve_scope(store, idea, s.reader)
            g = review.gate(
                store,
                idea_id,
                needs_full=True,
                what="resolve",
                idea=idea,
                scope=scope,
                stand_in=review.idea_stand_in(store, idea_id, idea, scope),
            )
            _refuse_gate(g, idea_id)
        others = other_linking(store, s.reader, idea_id)
        conflicts = idea.legacy_conflicts(s.reader, others)
        if conflicts:
            raise Refused(conflict_message(idea_id, conflicts, s.reader))
        blockers = flaws.resolve_blockers(closure.Graph(store, s.reader, overrides=[idea]), idea, s.reader, others)
        if blockers:
            raise Refused(flaws.resolve_refusal(idea, blockers))
        today = clock.today()
        left, risks, fails = open_items(store, idea, s.reader)
        idea.resolution.append(f"{today} · resolved · {summary}")
        accepted = [fl.id for fl in idea.sections["FL"] if idea.flaw_state(fl) == "accepted"]
        if accepted:
            idea.resolution.append(f"{today} · flaws accepted · " + ", ".join(accepted))
        if left:
            idea.resolution.append(
                f"{today} · left open · " + ", ".join(q + (f" (forked to {f})" if f else "") for q, f in left)
            )
        if risks:
            idea.resolution.append(f"{today} · risks not closed · " + ", ".join(f"{r} ({st})" for r, st in risks))
        if fails:
            idea.resolution.append(f"{today} · fails a must · " + ", ".join(f"{c} fails {r}" for c, r in fails))
        idea.header["status"] = "resolved"
        _touch(idea)
        s.save(idea, path)
        if g is not None and g.stand_in:
            review.note_stand_in(store, idea_id, g.stand_in, f"resolving {idea_id}")
        _after(store, s, session, {}, [idea_id])
    out: dict[str, Any] = {
        "ok": True,
        "id": idea_id,
        "status": "resolved",
        "left_open": [q for q, _ in left],
        "risks_not_closed": [{"id": r, "state": st} for r, st in risks],
        "fails_must": [{"entry": c, "requirement": r} for c, r in fails],
    }
    if g is not None and g.stand_in:
        out["stand_in"] = g.stand_in
    return out


def archive(
    store: Store,
    idea_id: str,
    status: str,
    reason: str,
    by: str | None = None,
    session: str | None = None,
) -> dict[str, Any]:
    checked_text(reason, "the reason")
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
        _before(store, s, session, idea_id)
        today = clock.today()
        if status == "superseded":
            if by == idea_id:
                raise Refused("an idea cannot supersede itself")
            if by is None or index.find(store.ideas_dir, by) is None:  # by is given: checked above
                raise Refused(f"{by} does not exist")
            idea.resolution.append(f"{today} · superseded by {by} · {reason}")
        else:
            idea.resolution.append(f"{today} · abandoned · {reason}")
        idea.header["status"] = status
        _touch(idea)
        new_path = store.ideas_dir / ".archive" / f"{idea_id}.md"
        s.relocate(idea, path, new_path)
        _after(store, s, session, {}, [idea_id], linked=contradicts_targets(idea))
    return {"ok": True, "id": idea_id, "status": status, "path": store.rel(new_path)}


def restore(store: Store, idea_id: str, session: str | None = None) -> dict[str, Any]:
    with writing(store) as s:
        idea, path = s.load(idea_id)
        if idea.status == "active":
            raise Refused(f"{idea_id} is already active")
        _before(store, s, session, idea_id)
        idea.resolution.append(f"{clock.today()} · restored")
        idea.header["status"] = "active"
        _touch(idea)
        new_path = store.ideas_dir / f"{idea_id}.md"
        s.relocate(idea, path, new_path)
        _after(store, s, session, {}, [idea_id], linked=contradicts_targets(idea))
    return {"ok": True, "id": idea_id, "status": "active", "path": store.rel(new_path)}


def adopt(store: Store, idea_id: str, session: str | None = None, *, auto_check: bool = True) -> dict[str, Any]:
    if review.is_staging(idea_id):
        raise Refused(
            f"a staging file cannot be adopted; discard it (`idea discard {idea_id}`) and stage again",
            f"discard it (`idea discard {idea_id}`) and stage again",
        )
    with writing(store) as s:
        p = index.find(store.ideas_dir, idea_id)
        if p is None:
            raise Refused(f"{idea_id} does not exist")
        try:
            idea = parse(p.read_text(encoding="utf-8"))
        except SchemaError as ex:
            raise Refused(
                f"{idea_id} cannot be adopted: invariant 1: {ex}", "undo the change, or fix the file by hand"
            ) from ex
        except UnicodeDecodeError:
            raise Refused(f"{idea_id} cannot be adopted: it is not UTF-8 text") from None
        oldform.give_sources(idea, partial(addresses.of_name, root=store.base))
        s.reader.overrides[idea_id] = idea
        bad = failures(check_idea(idea, s.reader, path=p))
        if bad:
            raise Refused(
                f"{idea_id} cannot be adopted: " + "; ".join(b.message for b in bad[:3]),
                "undo the change, or fix the file by hand and adopt again",
            )
        # The adopted change stays uncovered: the next check covers it.
        _before(store, s, session, idea_id)
        s.written.append(p)
        digests.record(store.state_dir, [p])
        store.migration.add(migrate.migrate_folder(s, trusted=(idea_id,)))
        out: dict[str, Any] = {"ok": True, "id": idea_id, "adopted": True}
        if elsewhere := _files_elsewhere(idea):
            out["addresses"] = elsewhere
        _after(
            store,
            s,
            session,
            out,
            [idea_id],
            [idea_id],
            auto_check=auto_check,
            linked=contradicts_targets(idea),
        )
    return out


def _files_elsewhere(idea: Idea) -> list[dict[str, Any]]:
    """Each address of a file in another repository, with the branch and the path read from it: a
    person who writes one by hand can mean another branch than the one it says."""
    out: list[dict[str, Any]] = []
    for source in idea.sources:
        for address in (source.address, *source.also_at):
            file = addresses.read(address)
            if file is not None:
                out.append(
                    {
                        "source": source.id,
                        "address": address,
                        "repository": file.repository,
                        "branch": file.branch,
                        "path": file.path,
                    }
                )
    return out


def select(store: Store, idea_id: str | None) -> dict[str, Any]:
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


def _confirming_gate(store: Store, file_id: str, text: str, reader: Reader) -> dict[str, Any]:
    """For `review-bundle --full --confirming`: the gated set of the confirming report, as the
    idea would read after it, named in the idea's terms before it ("Gated entries")."""
    if review.is_staging(file_id):
        raise Refused("--confirming goes only with an idea; a staging file's gated entries come from its merge")
    try:
        rep = parse_report(text)
    except ReportError as ex:
        raise Refused(f"the confirming report: {ex}", "fix that line of the report; nothing was prepared") from ex
    if not rep.confirms():
        raise Refused(
            "the report given with --confirming confirms no conclusion",
            "pass the report that confirms, as it will be sent",
        )
    idea = reader.load(file_id)
    if idea is None:
        raise Refused(f"{file_id} is not a valid idea file", f"run `idea check {file_id}`")
    try:
        new, res = apply_report(idea, rep, reconcile=True, load=reader, today=clock.today(), flaw_condition=False)
    except Refused as ex:
        raise Refused(
            f"the confirming report cannot be applied: {ex.message}", "fix the report; nothing was prepared"
        ) from ex
    scope = confirm_scope(store, rep, res, new, reader)
    canon = _canon(res, file_id)
    nodes = [canon(n) for n in scope.nodes]
    nodes = [n for n in nodes if n is not None]
    local = {i for o, i in nodes if o == file_id}
    return {
        "gate": scope.what,
        "gated": [closure.name(n, file_id) for n in nodes],
        "local": [e.id for e in idea.entries() if e.id in local],
    }


def review_bundle(
    store: Store,
    file_id: str,
    *,
    full: bool = False,
    session: str | None = None,
    confirming: str | None = None,
) -> dict[str, Any]:
    """Prepare a check by hand ("The commands"): with `full`, the full check of the gates;
    with `confirming` (the confirming report's text), one that lists the gated entries."""
    with review.locked(store):
        path = review.file_path(store, file_id)
        if path is None:
            raise Refused(f"{file_id} does not exist")
        checker = digests.OutsideChecker(store.state_dir, store.root, store.ideas_dir)
        if checker.changed(path):
            hint = (
                f"a staging file cannot be adopted; discard it (`idea discard {file_id}`) and stage again"
                if review.is_staging(file_id)
                else OUTSIDE_HINT.format(id=file_id)
            )
            raise Refused(f"{file_id} was changed outside the writer", hint)
        if review.is_staging(file_id):
            from . import staging

            staging.refuse_unless_current(path)
        review.bring_up_to_date(store, file_id, checker)
        busy = review.running_refusal(store, file_id)
        if busy is not None:
            raise busy
        reader = store.reader()
        gate = _confirming_gate(store, file_id, confirming, reader) if confirming is not None else None
        out = review.prepare(store, file_id, session, full=full, reader=reader, gate=gate)
        review.write_counts(store, file_id, reader)
    if out is None:
        return {"ok": True, "nothing_to_check": True}
    return {"ok": True, "review": out}


def findings(
    store: Store,
    file_id: str,
    record: int | None = None,
    text: str = "",
    incomplete: str | None = None,
    resolve: str | None = None,
    how: str | None = None,
    entry: str | None = None,
    session: str | None = None,
    *,
    auto_check: bool = True,
) -> dict[str, Any]:
    """`findings ID`, `findings ID --record N`, `findings ID --resolve F-n --how TEXT [--entry E]`."""
    with review.locked(store):
        if record is not None:
            return review.record_findings(store, file_id, record, text, incomplete, session, auto_check=auto_check)
        if resolve is not None:
            return review.resolve_finding(store, file_id, resolve, how or "", entry)  # it refuses an empty --how
        return review.list_findings(store, file_id)


def migrate_ideas(store: Store) -> dict[str, Any]:
    """`idea migrate`: migrate the folder and nothing else (OQ5)."""
    with writing(store):
        pass
    return {"ok": True, "migrated": [], **store.migration.fields()}


def reindex(store: Store) -> dict[str, Any]:
    with writing(store):
        pass
    return {"ok": True, "id": None, "reindexed": True}


# ------------------------------------------------------------------ whole-folder check


def _record_problems(store: Store, idea: Idea) -> list[Problem]:
    """What `idea check` lists of a check record, as information: open findings, a lost
    check and, for an active idea, an uncovered change ("Changes to `idea check`")."""
    out: list[Problem] = []
    if review.read_check(store, idea.id) is None:
        return out
    out.extend(
        Problem(
            idea.id,
            f["item"] if f["item"] != "file" else None,
            "info",
            "open-finding",
            f"{f['id']} · {f['item']} | {f['problem']} | {f['fix']}",
        )
        for f in review.read_findings(store, idea.id)["findings"]
        if f["status"] == "open"
    )
    cj = review.read_check(store, idea.id)
    if cj is not None and review.is_lost(cj.get("running")):
        r = cj["running"]
        out.append(
            Problem(
                idea.id,
                None,
                "info",
                "lost-check",
                f"check {r['check']} (session {r.get('session')}, started {r['started']}) was lost; "
                "the next write or `review-bundle` prepares a new one",
            )
        )
    if idea.status == "active":
        d = review.uncovered(store, idea.id, idea)
        if d:
            what = ", ".join(i for i, _ in d.entries) + (
                ", the problem" if d.problem and d.entries else "the problem" if d.problem else ""
            )
            out.append(Problem(idea.id, None, "info", "uncovered", f"changes no consistency check has covered: {what}"))
    return out


def _parsed_ideas(by_id: dict[str, list[Path]], idea_id: str | None) -> tuple[dict[str, Idea], list[Problem]]:
    """Each idea parsed from its first file that parses, and the files that do not (for
    `idea_id`'s files only, when given)."""
    ideas: dict[str, Idea] = {}
    problems: list[Problem] = []
    for i, paths in by_id.items():
        for p in paths:
            try:
                ideas.setdefault(i, parse(p.read_text(encoding="utf-8")))
            except (SchemaError, UnicodeDecodeError) as ex:
                if idea_id in (None, i):
                    problems.append(parse_problem(i, ex))
    return ideas, problems


def _file_problems(store: Store, checker: digests.OutsideChecker, i: str, paths: list[Path]) -> list[Problem]:
    """Invariant 3, and the files changed outside the writer."""
    problems: list[Problem] = []
    if len(paths) > 1:
        problems.append(
            Problem(
                i,
                None,
                "failure",
                "duplicate-idea",
                f"invariant 3: {i} is used by two files: " + ", ".join(store.rel(p) for p in paths),
            )
        )
    problems.extend(
        Problem(
            i,
            None,
            "failure",
            "changed-outside",
            f"{store.rel(p)} was changed outside the writer; " + OUTSIDE_HINT.format(id=i),
        )
        for p in paths
        if checker.changed(p)
    )
    return problems


def _problems_between(idea: Idea, others: Iterable[Idea], reader: Reader) -> list[Problem]:
    """The contradictions with, and the risks of, the other ideas."""
    problems: list[Problem] = []
    for other in others:
        if other.id == idea.id:
            continue
        if other.status in ("active", "resolved"):
            for a in idea.legacy_conflicts(reader, [other.id]):
                side, _, here = a.partition(" contradicts ")
                if side.endswith(f" in {other.id}"):
                    problems.append(Problem(idea.id, here, "info", "contradiction", a))
        if other.status == "active" and idea.status in ("active", "resolved"):
            problems.extend(
                Problem(
                    idea.id,
                    b.node[1],
                    "info",
                    "flaw-elsewhere",
                    f"{b.flaw.id} in {other.id} ({b.flaw.flaw_type}) targets {b.node[1]}: {b.flaw.headline}",
                )
                for b in flaws.open_on(idea, reader.load, [other.id])
                if b.idea.id == other.id
            )
        problems.extend(
            Problem(idea.id, ref.entry, "info", "risk-elsewhere", f"{rk} in {other.id} ({st}) threatens {ref.entry}")
            for rk, st, ref in idea.threatened_here(other)
        )
    return problems


def _index_problems(store: Store, ids: Iterable[str]) -> list[Problem]:
    problems: list[Problem] = []
    if store.ideas_dir.is_dir() and index.differs(store.ideas_dir):
        problems.append(
            Problem(
                None,
                None,
                "failure",
                "index",
                "index.yml differs from a rebuild from the idea headers; run `idea reindex`",
            )
        )
    problems.extend(
        Problem(i, None, "failure", "missing-file", f"index.yml lists {i}, but it has no file")
        for i in index.stored_ids(store.ideas_dir)
        if i not in ids
    )
    return problems


def _source_problems(store: Store, idea: Idea) -> list[Problem]:
    """What an entry rests on and a file of the repository has no longer as it was read. The entry can
    still hold, so it is never a failure."""
    from . import comparing

    return [
        Problem(idea.id, entry, "warning", "source-changed", message)
        for entry, message in comparing.changed(store, idea)
    ]


def check(store: Store, idea_id: str | None = None) -> list[Problem]:
    """Failures, warnings and information for one idea or staging file, or for every idea,
    every staging file and the index."""
    from . import staging

    if idea_id is not None and review.is_staging(idea_id):
        if not staging.staging_path(store, idea_id).is_file():
            raise Refused(f"{idea_id} does not exist")
        return staging.check_problems(store, idea_id)
    reader = store.reader()
    checker = digests.OutsideChecker(store.state_dir, store.root, store.ideas_dir)
    files = index.idea_files(store.ideas_dir)
    if idea_id is not None and not any(i == idea_id for i, _ in files):
        raise Refused(f"{idea_id} does not exist")
    by_id: dict[str, list[Path]] = {}
    for i, p in files:
        by_id.setdefault(i, []).append(p)
    ideas, problems = _parsed_ideas(by_id, idea_id)
    targets = [idea_id] if idea_id else sorted(by_id, key=idea_number)
    for i in targets:
        paths = by_id.get(i, [])
        problems += _file_problems(store, checker, i, paths)
        idea = ideas.get(i)
        if idea is None:
            continue
        problems += check_idea(idea, reader, path=paths[0])
        problems += _problems_between(idea, ideas.values(), reader)
        problems += _record_problems(store, idea)
        if idea_id is not None:
            problems += _source_problems(store, idea)
    if idea_id is None:
        problems += _index_problems(store, by_id)
        problems += staging.check_problems(store)
    return problems
