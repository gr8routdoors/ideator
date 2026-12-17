"""Import staging: the staging commands, Effects, the merge and the staging parts of checks
(idea-import.md, "The writer: staging, changing and merging"; Phase 3, step 12).

A staging file (`.imports/IMPORT-NNN.md`, G§13) is never applied as it is: the writer turns
it into a report (`to_report`) and applies that to a copy of the target, for Effects with a
stand-in name, and at the merge with the approver's.
"""

from __future__ import annotations

import contextlib
import copy
import hashlib
import re
import shutil
from collections.abc import Callable, Container, Iterable, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any, overload

from . import clock, closure, grammar, index, review, state
from .apply import Refused, Result, apply_report
from .check import Problem, check_idea
from .document import PLACEHOLDER_RE, Entry, Idea, SchemaError, escape_line, new_idea, render
from .report import Directive, Report, ReportError, parse_directive, parse_report
from .stagingfile import Staging, empty_effects, parse_staging, render_effects, render_staging, same_but_for_numbers

STAND_IN = "the approver"
COUNTER = "counter"
ID_OUT_RE = re.compile(r"\b((?:CN|RK|R|A|Q|O|I|D)-[1-9][0-9]*)\b(?! in IDEA-)")
DISCARD_HINT = "a staging file cannot be adopted; discard it (`idea discard {id}`) and stage again"
SOURCE_LIMIT = 400  # "The bundle": a source under 400 lines is held whole; passages at most 400

if TYPE_CHECKING:
    from .store import Reader, Session, Store

    # A stand-in run: given the check record, (the stand-in value, None) or (None, why there is none).
    StandIn = Callable[[dict[str, Any]], tuple[dict[str, Any] | None, str | None]]


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def imports_dir(store: Store) -> Path:
    return Path(store.ideas_dir) / ".imports"


def staging_path(store: Store, import_id: str) -> Path:
    return imports_dir(store) / f"{import_id}.md"


def staging_files(store: Store) -> list[tuple[str, Path]]:
    """[(IMPORT-NNN, path)] by number."""
    d = imports_dir(store)
    out: list[tuple[str, Path]] = []
    if d.is_dir():
        for p in d.iterdir():
            m = re.match(r"^(IMPORT-(\d{3,}))\.md$", p.name)
            if m and p.is_file():
                out.append((m.group(1), p))
    out.sort(key=lambda x: int(x[0].split("-")[1]))
    return out


def _next_import(store: Store) -> int:
    """One more than the larger of `.imports/counter` and the highest IMPORT-NNN.md number."""
    try:
        counter = int((imports_dir(store) / COUNTER).read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        counter = 0
    top = max((int(i.split("-")[1]) for i, _ in staging_files(store)), default=0)
    return max(counter, top) + 1


def _make_imports_dir(store: Store) -> Path:
    d = imports_dir(store)
    if not d.is_dir():
        review.ensure_ignored(store.ideas_dir, ".imports/")
        d.mkdir(parents=True, exist_ok=True)
    return d


def items_of(st: Staging) -> list[str]:
    return [e.id for e in st.entries()] + [cid for cid, _ in st.changes]


@overload
def _unmap(text: str, rev: dict[str, str]) -> str: ...
@overload
def _unmap(text: str | None, rev: dict[str, str]) -> str | None: ...
def _unmap(text: str | None, rev: dict[str, str]) -> str | None:
    if not rev or text is None:
        return text
    return ID_OUT_RE.sub(lambda m: rev.get(m.group(1), m.group(1)), text)


# ------------------------------------------------------------------ the report a staging file makes


def _with_approver(directive: str, approver: str) -> str:
    """A `confirm` or `risk … → accepted` directive with the approver's name in it."""
    m = re.match(r"^(\*\*confirm \S+\*\* · ).*$", directive)
    if m:
        return m.group(1) + approver
    m = re.match(r"^(\*\*risk \S+ (?:→|->) accepted\*\* · )(.*?)( · .*)$", directive)
    if m:
        return m.group(1) + approver + m.group(3)
    return directive


def report_text(st: Staging, approver: str, today: str, exclude: Container[str] = ()) -> tuple[str, dict[int, str]]:
    """(report text, {report line: item}): every staged entry in staging-file order, a
    conclusion with `*confirmed by:* <approver> · <today>`, then each change in C-n order with
    the approver in every `confirm` and `risk … accepted`."""
    lines: list[str] = []
    linemap: dict[int, str] = {}

    def add(item: str, block: list[str]) -> None:
        start = len(lines) + 1
        lines.extend(block)
        for n in range(start, len(lines) + 1):
            linemap[n] = item
        lines.append("")

    for e in st.entries():
        if e.id in exclude:
            continue
        block = e.render()
        if e.prefix == "CN":
            block.append(f"*confirmed by:* {approver} · {today}")
        add(e.id, block)
    for cid, d in st.changes:
        if cid not in exclude:
            add(cid, [_with_approver(d, approver)])
    return "\n".join(lines), linemap


def to_report(
    st: Staging, approver: str, today: str | None = None, exclude: Container[str] = ()
) -> tuple[Report, dict[int, str]]:
    """(Report, {report line: item}). The report's placeholders are numbered in staging-file
    order, not in order of first appearance."""
    today = today or clock.today()
    text, linemap = report_text(st, approver, today, exclude)
    rep = parse_report(text)
    rep.placeholders = [e.id for e in st.entries() if e.id not in exclude]
    return rep, linemap


# ------------------------------------------------------------------ Effects


class View:
    """The staging file applied to its target: Effects, and what the merge would write."""

    def __init__(self, target: Idea | None) -> None:
        self.target = target  # the target idea (for `new`, the empty idea the merge opens)
        self.merged: Idea | None = None  # the result, or None when the whole file is blocked
        self.res = Result()
        self.linemap: dict[int, str] = {}
        self.rev: dict[str, str] = {}  # {number: placeholder}
        self.value = empty_effects()
        self.final: dict[str, Any] | None = None  # the Effects in final numbers (for the receipt)
        self.confirms = False
        self.others: list[str] = []
        self.report: Report | None = None  # the report applied


def new_target(store: Store, st: Staging) -> Idea:
    """The idea a `new` staging file's merge opens, before the report is applied."""
    from .store import idea_template, new_idea_header, next_idea_id

    h = st.header
    header = new_idea_header(
        next_idea_id(store), h["title"], clock.today(), h.get("resolves_into", []), h["budget_lines"]
    )
    return new_idea(header, st.problem, template=idea_template())


def _trace(ex: Refused, linemap: dict[int, str]) -> str | None:
    """The item a refusal belongs to, or None ("Blocked items")."""
    if ex.line is not None:
        return linemap.get(ex.line)
    p = getattr(ex, "problem", None)
    res = getattr(ex, "result", None)
    if p is None or not p.entry or res is None:
        return None
    rev = {v: k for k, v in res.assigned.items()}
    if p.entry in rev:
        return rev[p.entry]
    item = None
    for e, _how, line in res.changed:
        if e == p.entry or res.moved.get(e) == p.entry:
            item = linemap.get(line)
    return item


def _message(ex: Exception, item: str | None) -> str:
    """A refusal's message in the staging file's terms: the item first, placeholders for numbers."""
    msg = ex.message if isinstance(ex, Refused) else str(ex)
    if isinstance(ex, ReportError):
        msg = ex.message
    msg = re.sub(r"^report line \d+: ", "", msg)
    res = getattr(ex, "result", None)
    if res is not None:
        msg = _unmap(msg, {v: k for k, v in res.assigned.items()})
    return f"{item}: {msg}" if item else msg


def compute(
    store: Store,
    reader: Reader,
    st: Staging,
    target: Idea,
    approver: str = STAND_IN,
    others: list[str] | None = None,
    target_warnings: list[str] | None = None,
    today: str | None = None,
) -> View:
    """Apply the staging file to a copy of `target`, setting aside each item a refusal is traced
    to, and build the Effects value (idea-import.md, "Effects" and "Blocked items")."""
    from .store import other_linking

    today = today or clock.today()
    v = View(target)
    if others is None:
        others = [] if st.is_new else other_linking(store, reader, target.id)
    v.others = others
    order = items_of(st)
    excluded: list[str] = []
    blocked: dict[str, str] = {}
    whole: str | None = None
    for _ in range(len(order) + 1):
        remaining = [i for i in order if i not in excluded]
        if not remaining:
            v.merged, v.res, v.linemap = copy.deepcopy(target), Result(), {}
            break
        text, linemap = report_text(st, approver, today, excluded)
        try:
            rep = parse_report(text)
            rep.placeholders = [e.id for e in st.entries() if e.id not in excluded]
            merged, res = apply_report(target, rep, reconcile=True, load=reader, today=today, others=others)
        except (Refused, ReportError) as ex:
            item = _trace(ex, linemap) if isinstance(ex, Refused) else linemap.get(ex.line)
            if item is None or item in excluded:
                whole = _message(ex, None)
                break
            blocked[item] = _message(ex, item)
            excluded.append(item)
            continue
        v.merged, v.res, v.linemap = merged, res, linemap
        v.confirms = bool(rep.confirms())
        v.report = rep
        break
    else:
        whole = "the staging file cannot be applied"
    order_ix = {i: n for n, i in enumerate(order)}
    v.value["blocked"] = [{"item": i, "message": blocked[i]} for i in sorted(blocked, key=order_ix.get)]
    if whole is not None:
        v.merged = None
        v.value["blocked"].append({"item": None, "message": whole})
        lines = render(target).count("\n")
        v.value["size"] = {"lines": lines, "limit": target.header["budget_lines"]}
        v.final = dict(v.value, numbers={})
        return v
    if target_warnings is None:
        target_warnings = [p.message for p in check_idea(target, reader) if p.severity == "warning"]
    had = set(target.open_conflicts(reader, others))
    res = v.res
    v.rev = {num: ph for ph, num in res.assigned.items()}
    final = {
        "numbers": dict(res.assigned),
        "changes": [{"entry": e, "how": how, "item": v.linemap.get(line)} for e, how, line in res.changed],
        "reopens": list(res.reopened),
        "readds": [dict(r) for r in res.readded],
        "set_aside": list(res.set_aside),
        "conflicts": [c for c in v.merged.open_conflicts(reader, others) if c not in had],
        "blocked": v.value["blocked"],
        "warnings": [w for w in res.warnings if w not in target_warnings],
        "size": {"lines": render(v.merged).count("\n"), "limit": v.merged.header["budget_lines"]},
    }
    v.final = final
    u = lambda t: _unmap(t, v.rev)  # noqa: E731
    v.value = {
        "numbers": dict(final["numbers"]),
        "changes": [{"entry": u(c["entry"]), "how": u(c["how"]), "item": c["item"]} for c in final["changes"]],
        "reopens": [u(x) for x in final["reopens"]],
        "readds": [{"id": u(r["id"]), "from": u(r["from"])} for r in final["readds"]],
        "set_aside": [u(x) for x in final["set_aside"]],
        "conflicts": [u(x) for x in final["conflicts"]],
        "blocked": final["blocked"],
        "warnings": [u(x) for x in final["warnings"]],
        "size": final["size"],
    }
    return v


def effects(store: Store, reader: Reader, st: Staging, target: Idea) -> dict[str, Any]:
    """The Effects value of a staging file against its target as it is now."""
    return compute(store, reader, st, target).value


# ------------------------------------------------------------------ loading


def _load_staging(s: Session, store: Store, import_id: str) -> tuple[Staging, Path]:
    path = staging_path(store, import_id)
    if not path.is_file():
        raise Refused(f"{import_id} does not exist")
    if s.checker.changed(path):
        raise Refused(f"{import_id} was changed outside the writer", DISCARD_HINT.format(id=import_id))
    try:
        st = parse_staging(path.read_text(encoding="utf-8"))
    except (SchemaError, UnicodeDecodeError) as ex:
        raise Refused(f"{import_id} is not a valid staging file: {ex}", DISCARD_HINT.format(id=import_id)) from ex
    return st, path


def _load_target(s: Session, store: Store, st: Staging, import_id: str) -> tuple[Idea, Path | None]:
    """(target idea, its path or None). Refuses a target that is missing or not active, with the
    discard hint; with `lenient`, returns (None, None) instead."""
    if st.is_new:
        return new_target(store, st), None
    if index.find(store.ideas_dir, st.target) is None:
        raise Refused(f"{st.target} does not exist; discard {import_id}")
    idea, path = s.load(st.target)
    if idea.status != "active":
        raise Refused(
            f"{st.target} is not active; discard {import_id}",
            f"run `idea discard {import_id}`, or `idea restore {st.target}` first",
        )
    return idea, path


def target_of(store: Store, import_id: str) -> str:
    p = staging_path(store, import_id)
    st = parse_staging_or_none(p.read_text(encoding="utf-8")) if p.is_file() else None
    return st.target if st is not None else "the target"


def target_digest(store: Store, st: Staging) -> str:
    if st.is_new:
        return ""
    p = index.find(store.ideas_dir, st.target)
    return hashlib.sha256(p.read_bytes()).hexdigest() if p else ""


# ------------------------------------------------------------------ adding a report


def _parse(text: str, known: frozenset[str] = frozenset()) -> Report:
    try:
        return parse_report(text, known=known)
    except ReportError as ex:
        raise Refused(str(ex), "fix that line of the report; nothing was written") from ex


def _names(d: Directive) -> list[str]:
    """Every entry a directive names (placeholders included), for the `new` rule."""
    out: list[str] = []
    for k, val in d.fields.items():
        if k in ("entry", "into", "caused") and isinstance(val, str):
            out.append(val)
        elif k == "by" and hasattr(val, "entry"):
            if not val.idea:
                out.append(val.entry)
        elif k == "refs":
            out += [r.entry for r in val if r.entry and not r.idea]
    return out


def _check_report(rep: Report, st: Staging) -> None:
    where = "the new idea" if st.is_new else st.target
    for d in rep.directives:
        if d.kind in grammar.TAKE_DOWNS:
            raise Refused(
                f"report line {d.line}: a take-down writes another idea; record it in {where} after the merge",
                "leave the take-down out of the staging file",
            )
        if st.is_new:
            for ident in _names(d):
                if not PLACEHOLDER_RE.match(ident):
                    raise Refused(
                        f"report line {d.line}: {st.id} opens a new idea, so a change may name only "
                        f"staged entries; {ident} is not one"
                    )
    for ne in rep.new_entries:
        for ln, t in ne.tail:
            if getattr(t, "kind", None) == "confirmed by":
                raise Refused(
                    f"report line {ln}: a staged conclusion carries no 'confirmed by' note; "
                    "the merge adds the approver's"
                )


def _add_report(st: Staging, rep: Report, text: str) -> None:
    """Add a report's new entries at the end of their sections and its directives as new C-n."""
    last = st.header["last_used"]
    lines = text.replace("\r\n", "\n").split("\n")
    for ne in rep.new_entries:
        p, n = ne.placeholder.split("-new")
        if int(n) <= last[p]:
            raise Refused(
                f"placeholder {ne.placeholder} is already used in {st.id}; the next unused is {p}-new{last[p] + 1}",
                "head the entry with an unused placeholder; nothing was written",
            )
    for ne in sorted(rep.new_entries, key=lambda x: int(x.placeholder.split("-new")[1])):
        st.sections[ne.prefix].append(
            Entry(ne.placeholder, ne.headline, ne.provenance, ne.body, [t for _, t in ne.tail])
        )
        last[ne.prefix] = max(last[ne.prefix], int(ne.placeholder.split("-new")[1]))
    for d in rep.directives:
        last["C"] += 1
        st.changes.append((f"C-{last['C']}", lines[d.line - 1].rstrip()))


def _sources(st: Staging) -> list[str]:
    """Document names in order of first use: staged entries' provenance, then `cite` changes."""
    out: list[str] = []
    for e in st.entries():
        if e.provenance.kind == "imported":
            doc = e.provenance.source.partition(", ")[0]
            if doc not in out:
                out.append(doc)
    for _cid, text in st.changes:
        if text.startswith("**cite "):
            d = parse_directive(text, 0)
            if d.document not in out:
                out.append(d.document)
    return out


def _read_sources(sources: Sequence[tuple[str, str]]) -> None:
    """Check that each --source file can be read before anything is written."""
    for name, p in sources:
        try:
            Path(p).read_bytes()
        except OSError:
            raise Refused(f"the source file for {name} cannot be read: {p}") from None


# ------------------------------------------------------------------ the staging result


def _value_out(value: dict[str, Any]) -> dict[str, Any]:
    return {
        "numbers": value["numbers"],
        "changes": value["changes"],
        "reopens": value["reopens"],
        "readds": value["readds"],
        "set_aside": value["set_aside"],
        "blocked": value["blocked"],
        "conflicts": value["conflicts"],
        "warnings": value["warnings"],
        "size": value["size"],
    }


def _result(
    store: Store, st: Staging, path: Path, text: str, value: dict[str, Any], replaced: dict[str, str] | None
) -> dict[str, Any]:
    last = st.header["last_used"]
    out: dict[str, Any] = {
        "ok": True,
        "id": st.id,
        "target": st.target,
        "path": store.rel(path),
        "digest": _sha(text),
        "items": {"entries": [e.id for e in st.entries()], "changes": [c for c, _ in st.changes]},
    }
    v = _value_out(value)
    out["numbers"] = v.pop("numbers")
    out["next_placeholders"] = {p: f"{p}-new{last[p] + 1}" for p in grammar.STAGING_SECTION_KEYS}
    out["replaced"] = replaced or {}
    out.update(v)
    return out


def _refresh(store: Store, st: Staging, target: Idea, view: View) -> None:
    h = st.header
    if not st.is_new:
        h["title"] = target.title
    h["target_digest"] = target_digest(store, st)
    h["updated"] = clock.today()
    h["sources"] = _sources(st)
    st.effects = view.value


def _finish(
    store: Store,
    s: Session,
    st: Staging,
    path: Path,
    target: Idea | None,
    before: View | None,
    session: str | None,
    sources: Sequence[tuple[str, str]],
    *,
    auto_check: bool,
    persona: str | None,
    adds: bool,
    replaced: dict[str, str] | None = None,
    after_drop: Callable[[], None] | None = None,
    target_error: str | None = None,
) -> dict[str, Any]:
    """Steps 4-7 of "A staging command": recompute Effects, refuse an unmergeable change,
    write, copy sources and prepare a check, and return the staging result."""
    if target is None:
        view = View(None)
        view.value["blocked"] = [{"item": None, "message": target_error or f"{st.target} cannot be read"}]
    else:
        view = compute(store, s.reader, st, target)
    if adds:
        had = {b["item"] for b in before.value["blocked"]} if before is not None else set()
        new = [b for b in view.value["blocked"] if b["item"] is None or b["item"] not in had]
        if new:
            raise Refused(new[0]["message"], "change or leave out that item; nothing was written")
    if target is not None:
        _refresh(store, st, target, view)
    else:
        st.header["updated"] = clock.today()
        st.effects = dict(st.effects, blocked=view.value["blocked"])
    text = render_staging(st)
    _make_imports_dir(store)
    s.save_text(path, text)
    out = _result(store, st, path, text, view.value, replaced)
    if session is not None:
        review.bring_up_to_date(store, st.id)  # a new staging file's record starts empty
        if sources:
            review.copy_sources(store, st.id, sources)
        if after_drop:
            after_drop()
        if auto_check:
            r = prepare(store, st.id, session, persona=persona, reader=s.reader, view=view, st=st)
            if r is not None:
                out["review"] = r
        review.write_counts(store, st.id, s.reader)
    return out


# ------------------------------------------------------------------ the staging commands


def _new_header(import_id: str, target: str, title: str, last: dict[str, int] | None = None) -> dict[str, Any]:
    today = clock.today()
    return {
        "id": import_id,
        "target": target,
        "title": title,
        "created": today,
        "updated": today,
        "sources": [],
        "target_digest": "",
        "last_used": last or dict.fromkeys(["R", "A", "Q", "O", "I", "CN", "RK", "C"], 0),
    }


def _create(
    store: Store,
    s: Session,
    st: Staging,
    rep: Report,
    text: str,
    target: Idea,
    session: str | None,
    sources: Sequence[tuple[str, str]],
    *,
    auto_check: bool,
    persona: str | None,
) -> dict[str, Any]:
    _check_report(rep, st)
    _add_report(st, rep, text)
    n = int(st.id.split("-")[1])
    path = staging_path(store, st.id)
    out = _finish(store, s, st, path, target, None, session, sources, auto_check=auto_check, persona=persona, adds=True)
    index.atomic_write(imports_dir(store) / COUNTER, f"{n}\n")
    return out


def stage(
    store: Store,
    idea_id: str,
    text: str,
    sources: Sequence[tuple[str, str]] = (),
    session: str | None = None,
    *,
    auto_check: bool = True,
    persona: str | None = None,
) -> dict[str, Any]:
    """`idea stage IDEA-NNN`: a staging file against an active idea."""
    from .store import writing

    rep = _parse(text)
    if session is not None:
        _read_sources(sources)
    with writing(store) as s:
        if index.find(store.ideas_dir, idea_id) is None:
            raise Refused(f"{idea_id} does not exist")
        target, _ = s.load(idea_id)
        if target.status != "active":
            raise Refused(
                f"{idea_id} is {target.status}; stage needs an active idea",
                f"`idea restore {idea_id}` makes it active again, if the person wants that",
            )
        import_id = f"IMPORT-{_next_import(store):03d}"
        st = Staging(_new_header(import_id, idea_id, target.title))
        return _create(store, s, st, rep, text, target, session, sources, auto_check=auto_check, persona=persona)


def stage_new(
    store: Store,
    title: str,
    problem: str | None,
    resolves_into: Sequence[str],
    budget: int | None,
    text: str,
    sources: Sequence[tuple[str, str]] = (),
    session: str | None = None,
    *,
    auto_check: bool = True,
    persona: str | None = None,
) -> dict[str, Any]:
    """`idea stage --new`: a staging file for a new idea."""
    from .store import checked_budget, checked_text, problem_lines, writing

    checked_text(title, "the title")
    lines = problem_lines(problem)
    checked_budget(budget)
    for r in resolves_into:
        checked_text(r, "a resolves-into value")
    rep = _parse(text)
    if session is not None:
        _read_sources(sources)
    with writing(store, create=True) as s:
        import_id = f"IMPORT-{_next_import(store):03d}"
        header = _new_header(import_id, "new", title)
        header["resolves_into"] = list(resolves_into)
        header["budget_lines"] = budget
        st = Staging(header, problem=lines)
        target = new_target(store, st)
        return _create(store, s, st, rep, text, target, session, sources, auto_check=auto_check, persona=persona)


def _open(
    s: Session, store: Store, import_id: str, session: str | None, *, lenient: bool = False
) -> tuple[Staging, Path, Idea | None, str | None]:
    """(staging file, path, target). With `lenient` (drop), a target that cannot be used is
    returned as None, with the refusal's message as the fourth value."""
    st, path = _load_staging(s, store, import_id)
    if session is not None:
        review.bring_up_to_date(store, import_id)
    try:
        target, _ = _load_target(s, store, st, import_id)
    except Refused as ex:
        if not lenient:
            raise
        return st, path, None, ex.message
    return st, path, target, None


def record_staging(
    store: Store,
    import_id: str,
    text: str,
    sources: Sequence[tuple[str, str]] = (),
    session: str | None = None,
    *,
    auto_check: bool = True,
    persona: str | None = None,
) -> dict[str, Any]:
    """`idea record IMPORT-NNN`: add staged entries and changes."""
    from .store import writing

    if session is not None:
        _read_sources(sources)
    with writing(store) as s:
        st, path, target, _ = _open(s, store, import_id, session)
        before = compute(store, s.reader, st, target)
        rep = _parse(text, known=frozenset(e.id for e in st.entries()))
        _check_report(rep, st)
        _add_report(st, rep, text)
        return _finish(
            store, s, st, path, target, before, session, sources, auto_check=auto_check, persona=persona, adds=True
        )


def _cites(text: str, ph: str) -> bool:
    return re.search(rf"\b{re.escape(ph)}\b", text) is not None


def drop(
    store: Store,
    import_id: str,
    items: Sequence[str],
    session: str | None = None,
    *,
    auto_check: bool = True,
    persona: str | None = None,
) -> dict[str, Any]:
    """`idea drop IMPORT-NNN --items …`: remove items, with no history."""
    from .store import writing

    items = list(dict.fromkeys(items))
    if not items:
        raise Refused("--items names no item")
    with writing(store) as s:
        st, path, target, why = _open(s, store, import_id, session, lenient=True)
        have = set(items_of(st))
        for i in items:
            if i not in have:
                raise Refused(f"{i} is not an item of {import_id}", f"run `idea check {import_id}` or read the file")
        dropped = set(items)
        for e in st.entries():
            if e.id in dropped:
                continue
            body = "\n".join(e.render()[1:]) + "\n" + e.headline
            for ph in dropped:
                if PLACEHOLDER_RE.match(ph) and _cites(body, ph):
                    raise Refused(f"{e.id} cites {ph}; drop {e.id} too, or keep {ph}")
        for cid, d in st.changes:
            if cid in dropped:
                continue
            for ph in dropped:
                if PLACEHOLDER_RE.match(ph) and _cites(d, ph):
                    raise Refused(f"{cid} cites {ph}; drop {cid} too, or keep {ph}")
        for k in grammar.STAGING_SECTION_KEYS:
            st.sections[k] = [e for e in st.sections[k] if e.id not in dropped]
        st.changes = [(c, d) for c, d in st.changes if c not in dropped]

        def resolve_dropped() -> None:
            fj = review.read_findings(store, import_id)
            touched = False
            for f in fj["findings"]:
                if f["status"] == "open" and f["item"] in dropped:
                    f.update(status="resolved", how="item dropped", entry=None, when=clock.now())
                    touched = True
            if touched:
                review.write_findings(store, import_id, fj)

        out = _finish(
            store,
            s,
            st,
            path,
            target,
            None,
            session,
            (),
            auto_check=auto_check,
            persona=persona,
            adds=False,
            after_drop=resolve_dropped,
            target_error=why,
        )
        out["dropped"] = items
        return out


def replace(
    store: Store,
    import_id: str,
    item: str,
    text: str,
    session: str | None = None,
    *,
    auto_check: bool = True,
    persona: str | None = None,
) -> dict[str, Any]:
    """`idea replace IMPORT-NNN --item X`: replace one entry or one change in place."""
    from .store import writing

    with writing(store) as s:
        st, path, target, _ = _open(s, store, import_id, session)
        before = compute(store, s.reader, st, target)
        rep = _parse(text, known=frozenset(e.id for e in st.entries()))
        _check_report(rep, st)
        replaced: dict[str, str] = {}
        last = st.header["last_used"]
        if re.match(r"^C-[1-9][0-9]*$", item):
            ix = next((n for n, (c, _) in enumerate(st.changes) if c == item), None)
            if ix is None:
                raise Refused(f"{item} is not an item of {import_id}")
            if rep.new_entries or len(rep.directives) != 1:
                raise Refused(f"replace --item {item} takes one directive line")
            d = rep.directives[0]
            line = text.replace("\r\n", "\n").split("\n")[d.line - 1].rstrip()
            st.changes[ix] = (item, line)
        else:
            old = next((e for e in st.entries() if e.id == item), None)
            if old is None:
                raise Refused(f"{item} is not an item of {import_id}")
            if rep.directives or len(rep.new_entries) != 1:
                raise Refused(f"replace --item {item} takes one new entry")
            ne = rep.new_entries[0]
            entry = Entry(ne.placeholder, ne.headline, ne.provenance, ne.body, [t for _, t in ne.tail])
            p, n = ne.placeholder.split("-new")
            if ne.placeholder == item:
                sec = st.sections[old.prefix]
                sec[sec.index(old)] = entry
            elif p == old.prefix:
                raise Refused(f"an entry of the same kind keeps its placeholder; head it {item}")
            else:
                if int(n) <= last[p]:
                    raise Refused(
                        f"placeholder {ne.placeholder} is already used in {import_id}; the next "
                        f"unused is {p}-new{last[p] + 1}"
                    )
                st.sections[old.prefix].remove(old)
                st.sections[p].append(entry)
                last[p] = int(n)
                # Every citation of the old placeholder now names the new one.
                again = re.sub(rf"\b{re.escape(item)}\b", ne.placeholder, render_staging(st))
                try:
                    st = parse_staging(again)
                except SchemaError as ex:
                    raise Refused(f"{item} cannot be replaced by {ne.placeholder}: {ex}") from ex
                replaced = {item: ne.placeholder}

        def move_findings() -> None:
            if not replaced:
                return
            fj = review.read_findings(store, import_id)
            for f in fj["findings"]:
                if f["item"] == item:
                    f["item"] = replaced[item]
            review.write_findings(store, import_id, fj)

        return _finish(
            store,
            s,
            st,
            path,
            target,
            before,
            session,
            (),
            auto_check=auto_check,
            persona=persona,
            adds=True,
            replaced=replaced,
            after_drop=move_findings,
        )


def discard(store: Store, import_id: str) -> dict[str, Any]:
    """`idea discard IMPORT-NNN`: delete the staging file, its digest and its check record,
    even when the file was changed outside the writer."""
    from .store import writing

    with writing(store) as s:
        path = staging_path(store, import_id)
        if not path.is_file():
            raise Refused(f"{import_id} does not exist")
        s.remove(path)
        shutil.rmtree(review.record_dir(store, import_id), ignore_errors=True)
    return {"ok": True, "id": import_id, "discarded": True}


# ------------------------------------------------------------------ merge


def _effect_lines(value: dict[str, Any]) -> list[str]:
    return render_effects(value).split("\n")


def merge(
    store: Store,
    import_id: str,
    approved_by: str,
    expect: str,
    session: str | None = None,
    *,
    auto_check: bool = True,
    persona: str | None = None,
) -> dict[str, Any]:
    """`idea merge IMPORT-NNN --approved-by NAME --expect DIGEST` (the nine steps of "merge")."""
    from .store import checked_text, contradicts_targets, prunable, writing

    checked_text(approved_by, "the approver's name", comma=False)
    with writing(store, create=True) as s:
        st, path = _load_staging(s, store, import_id)
        text = path.read_text(encoding="utf-8")
        if _sha(text) != expect:
            raise Refused(
                f"{import_id} has changed since it was shown",
                f"show the person {import_id} as it is now, and merge with its digest once they approve it",
            )
        target, tpath = _load_target(s, store, st, import_id)
        if session is not None:
            review.bring_up_to_date(store, import_id)
            if not st.is_new:
                review.bring_up_to_date(store, st.target, s.checker)
        # Step 4: Effects afresh.
        view = compute(store, s.reader, st, target)
        shown = st.effects
        refreshed = False
        if render_effects(view.value) != render_effects(shown):
            _refresh(store, st, target, view)
            text = render_staging(st)
            s.save_text(path, text)
            refreshed = True
        confirms = view.confirms
        changed = not same_but_for_numbers(shown, view.value)
        blocked = view.value["blocked"]
        if changed or blocked:
            old, new = _effect_lines(shown), _effect_lines(view.value)
            extra = {
                "digest": _sha(text),
                "effects_changed": changed,
                "added": [x for x in new if x not in old],
                "removed": [x for x in old if x not in new],
                "blocked": blocked,
            }
            if session is not None:
                if review.uncovered(store, import_id):
                    extra["review"] = prepare(
                        store, import_id, session, full=confirms, persona=persona, reader=s.reader, view=view, st=st
                    )
                review.write_counts(store, import_id, s.reader)
            if changed:
                msg = (
                    f"{st.target} has changed since {import_id} was shown, and the import's effects changed; "
                    "the staging file was refreshed"
                )
            else:
                msg = f"{import_id} has blocked items: " + "; ".join(b["message"] for b in blocked)
            raise Refused(
                msg,
                f"show the person the new effects; drop or replace a blocked item, or discard {import_id}",
                extra=extra,
            )
        # Step 5: the gates. Every open finding of the staging file blocks; for a merge that
        # confirms, the target's and other active ideas' findings on what the confirmed
        # conclusions depend on block too, and the rest are named as not blocking.
        gate_out = None
        if session is not None:
            scope = merge_scope(store, s.reader, st, view) if confirms else None
            gate_out = review.gate(
                store, import_id, needs_full=confirms, what="confirm", stand_in=stand_in(store, st, view, scope)
            )
            reasons = list(gate_out.reasons)
            tgate = None
            if confirms:
                tgate = review.gate_target(store, st.target if not st.is_new else None, scope)
                reasons += tgate.reasons
                gate_out.not_blocking = tgate.not_blocking
            if reasons:
                extra = {}
                if refreshed:
                    extra.update(digest=_sha(text), effects_changed=False)
                if gate_out.not_blocking:
                    extra["not_blocking"] = gate_out.not_blocking
                if review.uncovered(store, import_id):
                    extra["review"] = prepare(
                        store, import_id, session, full=confirms, persona=persona, reader=s.reader, view=view, st=st
                    )
                review.write_counts(store, import_id, s.reader)
                raise Refused("; ".join(reasons), review.gate_hint(import_id), extra=extra)
        # Steps 6-7: the report, with the approver's name, applied as a reconciling report.
        rep, _ = to_report(st, approved_by)
        merged, res = apply_report(target, rep, reconcile=True, load=s.reader, today=clock.today(), others=view.others)
        covered = False
        t_id = merged.id
        if session is not None:
            cj = review.read_check(store, import_id) or {}
            last = cj.get("last") or {}
            staging_covered = bool(last.get("kind")) and not uncovered(store, import_id, st)
            if st.is_new:
                target_quiet = True
            else:
                tcj = review.read_check(store, t_id) or {}
                running = tcj.get("running")
                target_quiet = not review.uncovered(store, t_id, target) and not (
                    running and not review.is_lost(running)
                )
            covered = staging_covered and target_quiet
        if st.is_new:
            tpath = store.ideas_dir / f"{t_id}.md"
            s.save(merged, tpath)
        else:
            s.save(merged, tpath)
        out = {
            "ok": True,
            "id": t_id,
            "import": import_id,
            "created": dict(res.assigned),
            "changed": [{"entry": e, "how": how} for e, how, _ in res.changed],
            "moved": res.moved,
            "set_aside": res.set_aside,
            "reopened": res.reopened,
            "readded": res.readded,
            "progress": res.progress,
            "conflicts": [
                c
                for c in merged.open_conflicts(s.reader, view.others)
                if c not in set(target.open_conflicts(s.reader, view.others))
            ],
            "warnings": [
                w
                for w in res.warnings
                if w not in [p.message for p in check_idea(target, s.reader) if p.severity == "warning"]
            ],
        }
        lines = render(merged).count("\n")
        out["budget"] = None
        if lines > merged.header["budget_lines"]:
            out["budget"] = {
                "lines": lines,
                "budget": merged.header["budget_lines"],
                "prunable": prunable(merged, s.reader),
            }
        out["sources"] = []
        out["checked"] = False
        if gate_out is not None and gate_out.not_blocking:
            out["not_blocking"] = gate_out.not_blocking
        if gate_out is not None and gate_out.stand_in:
            out["stand_in"] = gate_out.stand_in
        # Step 8: carry the check over, copy dismissed findings, delete the staging file.
        if session is not None:
            sj = review.read_json(review.record_dir(store, import_id) / "sources" / "sources.json") or {}
            out["sources"] = [
                {"name": v["name"], "sha256": v["sha256"]} for _k, v in sorted(sj.items(), key=lambda kv: int(kv[0]))
            ]
            if st.is_new:
                review.make_record_dir(store, t_id)
                review.write_check(store, t_id, {"next": 1, "last": None, "running": None})
            if covered:
                cj = review.read_check(store, import_id)
                tcj = review.read_check(store, t_id) or {"next": 1, "last": None, "running": None}
                index.atomic_write(review.record_dir(store, t_id) / "checked.md", render(merged))
                tcj["last"] = {
                    "check": None,
                    "kind": cj["last"]["kind"],
                    "finished": clock.now(),
                    "from": f"{import_id} check {cj['last'].get('check')}",
                }
                if cj["last"]["kind"] == "full":
                    # The merged result was read whole: the target's last full check.
                    index.atomic_write(review.record_dir(store, t_id) / "full.md", render(merged))
                    tcj["full"] = {"check": None, "finished": tcj["last"]["finished"], "from": tcj["last"]["from"]}
                    tcj["since_full"] = []
                review.write_check(store, t_id, tcj)
                out["checked"] = True
            if gate_out is not None and gate_out.stand_in:
                review.note_stand_in(store, t_id, gate_out.stand_in, f"merging {import_id}")
            _copy_dismissed(store, import_id, t_id, res.assigned, st)
            if not covered and auto_check:
                r = review.prepare(store, t_id, session, persona=persona, reader=s.reader, idea=merged)
                if r is not None:
                    out["review"] = r
        s.remove(path)
        shutil.rmtree(review.record_dir(store, import_id), ignore_errors=True)
        if session is not None:
            done = set()
            for i in [t_id, *contradicts_targets(target, merged)]:
                if i not in done and index.find(store.ideas_dir, i) is not None:
                    done.add(i)
                    review.write_counts(store, i, s.reader)
    state.set_active(store.state_dir, store.ideas_dir, t_id)
    return out


def _copy_dismissed(store: Store, import_id: str, target_id: str, created: dict[str, str], st: Staging) -> None:
    """The staging file's dismissed findings, into the target's record with new numbers and
    their placeholders replaced through `created` ("Findings of a staging file")."""
    src = review.read_findings(store, import_id)
    dismissed = [f for f in src["findings"] if f["status"] == "dismissed"]
    if not dismissed:
        return
    subjects: dict[str, str] = {}
    for cid, text in st.changes:
        with contextlib.suppress(ReportError, AttributeError):
            subjects[cid] = parse_directive(text, 0).entry
    fj = review.read_findings(store, target_id)

    def m(t: str) -> str:
        return PLACEHOLDER_RE.sub(lambda x: created.get(x.group(0), x.group(0)), t)

    for f in dismissed:
        item = subjects.get(f["item"], f["item"])
        g = dict(
            f,
            id=f"F-{fj['next']}",
            item=m(item),
            problem=m(f["problem"]),
            fix=m(f["fix"]),
            check=None,
            **{"from": f"{import_id} {f['id']}"},
        )
        fj["next"] += 1
        fj["findings"].append(g)
    review.write_findings(store, target_id, fj)


# ------------------------------------------------------------------ uncovered changes


class StagingDiff:
    """The uncovered changes of a staging file ("Uncovered change")."""

    def __init__(
        self,
        entries: Iterable[tuple[str, str]] = (),
        changes: Iterable[tuple[str, str]] = (),
        *,
        problem: bool = False,
        restored: Iterable[str] = (),
        target_changed: bool = False,
    ) -> None:
        self.entries = list(entries)  # [(placeholder, "NEW" or "CHANGED")]
        self.changes = list(changes)  # [(C-n, "NEW" or "CHANGED")]
        self.problem = problem
        self.restored = list(restored)  # target entries a dropped item no longer takes down
        self.target_changed = target_changed

    def __bool__(self) -> bool:
        return bool(self.entries or self.changes or self.problem or self.restored or self.target_changed)


def take_downs_by_item(st: Staging) -> dict[str, list[str]]:
    """{item: [target entries it takes down]}: a change that moves or merges a target entry,
    closes a target risk, or links one with `kills` or `supersedes`, and a staged entry's
    `kills` or `supersedes` link to a target entry."""
    out: dict[str, list[str]] = {}

    def add(item: str, ident: str | None) -> None:
        if ident and not PLACEHOLDER_RE.match(ident):
            lst = out.setdefault(item, [])
            if ident not in lst:
                lst.append(ident)

    for cid, text in st.changes:
        try:
            d = parse_directive(text, 0)
        except ReportError:
            continue
        if d.kind in ("move", "merge") or (d.kind == "risk" and d.state in ("closed", "happened")):
            add(cid, d.entry)
        elif d.kind == "link" and d.name in ("kills", "supersedes"):
            for r in d.refs:
                if not r.idea:
                    add(cid, r.entry)
    for e in st.entries():
        for link in e.links():
            if link.name in ("kills", "supersedes"):
                for r in link.refs:
                    if not r.idea:
                        add(e.id, r.entry)
    return out


def take_downs(st: Staging) -> list[str]:
    """The target entries the items of a staging file take down (`take_downs_by_item`)."""
    out: list[str] = []
    for lst in take_downs_by_item(st).values():
        for ident in lst:
            if ident not in out:
                out.append(ident)
    return out


def staging_diff(st: Staging, checked: Staging | None, *, target_changed: bool = False) -> StagingDiff:
    old_e = {e.id: e.render() for e in checked.entries()} if checked else {}
    old_c = dict(checked.changes) if checked else {}
    entries: list[tuple[str, str]] = []
    changes: list[tuple[str, str]] = []
    for e in st.entries():
        if e.id not in old_e:
            entries.append((e.id, "NEW"))
        elif e.render() != old_e[e.id]:
            entries.append((e.id, "CHANGED"))
        elif target_changed:
            entries.append((e.id, "NEW"))
    for cid, d in st.changes:
        if cid not in old_c:
            changes.append((cid, "NEW"))
        elif d != old_c[cid]:
            changes.append((cid, "CHANGED"))
        elif target_changed:
            changes.append((cid, "NEW"))
    problem = st.is_new and (checked is None or st.problem != checked.problem)
    restored = [i for i in (take_downs(checked) if checked else []) if i not in take_downs(st)]
    return StagingDiff(entries, changes, problem=problem, restored=restored, target_changed=target_changed)


def parse_staging_or_none(text: str) -> Staging | None:
    try:
        return parse_staging(text)
    except (SchemaError, ValueError):
        return None


def uncovered(store: Store, import_id: str, st: Staging | None = None) -> StagingDiff:
    cj = review.read_check(store, import_id)
    if cj is None:
        return StagingDiff()
    if st is None:
        p = staging_path(store, import_id)
        if not p.is_file():
            return StagingDiff()
        st = parse_staging_or_none(p.read_text(encoding="utf-8"))
        if st is None:
            return StagingDiff()
    try:
        checked = parse_staging_or_none(
            (review.record_dir(store, import_id) / "checked.md").read_text(encoding="utf-8")
        )
    except OSError:
        checked = None
    last = cj.get("last")
    target_changed = last is not None and last.get("target_digest", "") != target_digest(store, st)
    return staging_diff(st, checked, target_changed=target_changed)


# ------------------------------------------------------------------ the bundle of a staging file


def _view_for_check(store: Store, reader: Reader, st: Staging) -> View | None:
    """The application the bundle and findings read; None when the target cannot be loaded."""
    if st.is_new:
        target = new_target(store, st)
    else:
        target = reader.load(st.target)
        if target is None:
            return None
    try:
        return compute(store, reader, st, target)
    except Refused:
        return None


def merged_text(view: View) -> list[str]:
    """The target as it would read after the merge, staged entries headed and cited by their
    placeholders, and a `FROM <target ID>` line before each entry the merge renumbers."""
    idea = view.merged if view.merged is not None else view.target
    lines = _unmap(render(idea), view.rev).rstrip("\n").split("\n")
    renumbered = {new: _unmap(old, view.rev) for old, new in view.res.moved.items()}
    for r in view.res.readded:
        renumbered[r["id"]] = r["from"]
    out: list[str] = []
    for line in lines:
        m = re.match(r"^\*\*((?:CN|RK|R|A|Q|O|I|D)-[1-9][0-9]*) — ", line)
        if m and m.group(1) in renumbered:
            out.append(f"FROM {renumbered[m.group(1)]}")
        out.append(line)
    return out


def _passage(lines: list[str], passage: str) -> list[str] | None:
    """The lines of a passage with its surrounding paragraph, or None when it cannot be found."""
    n = len(lines)

    def paragraph(a: int, b: int) -> list[str]:
        while a > 0 and lines[a - 1].strip():
            a -= 1
        while b < n - 1 and lines[b + 1].strip():
            b += 1
        return lines[a : b + 1]

    m = re.match(r"^lines? (\d+)(?:\s*[–-]\s*(\d+))?(?: .*)?$", passage.strip())
    if m:
        a = int(m.group(1))
        b = int(m.group(2) or a)
        if a < 1 or a > n or b < a:
            return None
        return paragraph(a - 1, min(b, n) - 1)
    m = re.match(r"^(\d{1,2}:\d{2}(?::\d{2})?)(?: .*)?$", passage.strip())
    if m:
        for i, line in enumerate(lines):
            if m.group(1) in line:
                return paragraph(i, i)
        return None
    want = passage.strip()
    for i, line in enumerate(lines):
        h = re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", line)
        if h and h.group(2).strip() == want:
            level = len(h.group(1))
            j = i + 1
            while j < n:
                h2 = re.match(r"^(#{1,6})\s", lines[j])
                if h2 and len(h2.group(1)) <= level:
                    break
                j += 1
            out = lines[i:j]
            while out and not out[-1].strip():
                out.pop()
            return out
    return None


def _fence(text_lines: list[str]) -> list[str]:
    longest = max([len(m) for line in text_lines for m in re.findall(r"~+", line)] or [0])
    f = "~" * max(3, longest + 1)
    return [f + "text", *text_lines, f]


def wanted_passages(st: Staging, entry_ids: Container[str], change_ids: Container[str]) -> list[tuple[str, str, str]]:
    """[(item, document, passage)] for staged imported entries and `cite` changes."""
    out: list[tuple[str, str, str]] = []
    for e in st.entries():
        if e.id in entry_ids and e.provenance.kind == "imported":
            doc, _, passage = e.provenance.source.partition(", ")
            out.append((e.id, doc, passage))
    for cid, text in st.changes:
        if cid in change_ids and text.startswith("**cite "):
            try:
                d = parse_directive(text, 0)
            except ReportError:
                continue
            out.append((cid, d.document, d.passage))
    return out


def passages_part(store: Store, import_id: str, wanted: list[tuple[str, str, str]]) -> list[str]:
    """Part 4 of a staging file's bundle (lines, without the heading)."""
    if not wanted:
        return [review.NONE]
    sdir = review.record_dir(store, import_id) / "sources"
    sj = review.read_json(sdir / "sources.json") or {}
    copies = {v["name"]: sdir / f"{k}.txt" for k, v in sj.items()}
    texts: dict[str, list[str]] = {}
    for name, p in copies.items():
        try:
            texts[name] = p.read_text(encoding="utf-8", errors="replace").split("\n")
            if texts[name] and texts[name][-1] == "":
                texts[name].pop()
        except OSError:
            pass
    groups: dict[tuple[str, str], list[str]] = {}
    for item, doc, passage in wanted:
        groups.setdefault((doc, passage), []).append(item)
    by_doc: dict[str, list[str]] = {}
    for item, doc, _p in wanted:
        by_doc.setdefault(doc, [])
        if item not in by_doc[doc]:
            by_doc[doc].append(item)
    blocks: list[tuple[str, list[str] | None, list[str]]] = []
    whole: dict[
        str, tuple[str, list[str] | None, list[str]]
    ] = {}  # document -> its block, when the bundle holds the document whole
    body_lines = 0
    for (doc, passage), items in groups.items():
        src = texts.get(doc)
        if src is not None and len(src) < SOURCE_LIMIT:
            if doc not in whole:
                whole[doc] = (f"### {doc}, the whole document (for {', '.join(by_doc[doc])})", src, [])
                blocks.append(whole[doc])
                body_lines += len(src)
            if _passage(src, passage) is None:
                # the writer cannot find it either: say so under the document
                whole[doc][2].append(f"Passage not found: {passage} (for {', '.join(items)}).")
                body_lines += 1
            continue
        found = _passage(src, passage) if src is not None else None
        blocks.append((f"### {doc}, {passage} (for {', '.join(items)})", found, []))
        body_lines += len(found) if found else 1
    if body_lines > SOURCE_LIMIT:
        return [
            "The passages come to more than 400 lines. Read the ones you need from these copies:",
            *(f"- {doc}: {store.rel(copies[doc])}" for doc in by_doc if doc in copies),
        ]
    out: list[str] = []
    for heading, found, notes in blocks:
        if out:
            out.append("")
        out += [heading, ""]
        out += _fence(found) if found is not None else ["Passage not found."]
        if notes:
            out += ["", *notes]
    return out


def _core(target: Idea | None, st: Staging, listed: Container[str], ids: list[str] | None = None) -> list[list[str]]:
    """Part 3: for a target, its core; for `new`, the staging file's problem and staged R, CN, I.
    The identifiers listed are appended to `ids`."""
    out: list[list[str]] = []
    ids = [] if ids is None else ids
    if st.is_new:
        out.append(["Problem:"] + [escape_line(p) for p in st.problem])
        for e in st.entries():
            if e.prefix in ("R", "CN", "I") and e.id not in listed:
                out.append(e.render())
                ids.append(e.id)
        return out
    out.append(["Problem:"] + [escape_line(p) for p in target.problem])
    for e in target.entries():
        if e.id in listed:
            continue
        if (e.prefix in ("R", "CN") and target.is_standing(e.id)) or e.prefix == "I":
            out.append(e.render())
            ids.append(e.id)
    return out


def _quick_parts(
    st: Staging, view: View | None, d: StagingDiff, reader: Reader | None
) -> tuple[list[str], list[str], list[str], list[str], list[str], list[str]]:
    target = view.target if view is not None else None
    staged = {e.id: e for e in st.entries()}
    changes = dict(st.changes)
    if d.target_changed:
        in_e = [e.id for e in st.entries()]
        in_c = [c for c, _ in st.changes]
        marks = dict(d.entries + d.changes)
    else:
        in_e = [i for i, _ in d.entries]
        in_c = [i for i, _ in d.changes]
        marks = dict(d.entries + d.changes)
    change: list[list[str]] = []
    if d.problem:
        change.append(["CHANGED PROBLEM"] + [escape_line(p) for p in st.problem])
    change += [[marks.get(i, "NEW"), *staged[i].render()] for i in in_e]
    change += [[marks.get(c, "NEW"), f"- {c} · {changes[c]}"] for c in in_c]
    restored: list[str] = []
    if target is not None and not st.is_new:
        for t in d.restored:
            end, _ = target.follow(t)
            if end not in (None, "-"):
                restored.append(end)
                change.append(["CHANGED", *target.get(end).render()])
    # Around the change: what the changed items name, and staged entries that name them.
    linked_staged: list[str] = []
    linked_target: list[str] = []
    linked_other: list[tuple[Idea, str]] = []
    listed = set(in_e) | set(restored)

    def add_ref(ident: str | None, idea_id: str | None = None) -> None:
        if ident is None:
            return
        if idea_id and (st.is_new or idea_id != st.target):
            other = reader.load(idea_id) if reader else None
            if other is None:
                return
            end, _ = other.follow(ident)
            if end not in (None, "-") and (other.id, end) not in [(o.id, x) for o, x in linked_other]:
                linked_other.append((other, end))
            return
        if PLACEHOLDER_RE.match(ident):
            if ident in staged and ident not in listed and ident not in linked_staged:
                linked_staged.append(ident)
            return
        if target is None or st.is_new:
            return
        end, _ = target.follow(ident)
        if end not in (None, "-") and end not in listed and end not in linked_target:
            linked_target.append(end)

    for i in in_e:
        e = staged[i]
        for r in e.provenance.from_refs:
            add_ref(r.entry, r.idea)
        for link in e.links():
            for r in link.refs:
                add_ref(r.entry, r.idea)
    for c in in_c:
        try:
            dv = parse_directive(changes[c], 0)
        except ReportError:
            continue
        for k, val in dv.fields.items():
            if k in ("entry", "into", "caused") and isinstance(val, str):
                add_ref(val)
            elif k == "by" and hasattr(val, "entry"):
                add_ref(val.entry, val.idea)
            elif k == "refs":
                for r in val:
                    add_ref(r.entry, r.idea)
    for e in st.entries():
        if e.id in listed:
            continue
        cited = [r.entry for r in e.provenance.from_refs if not r.idea]
        cited += [r.entry for link in e.links() for r in link.refs if not r.idea]
        if any(x in listed for x in cited) and e.id not in linked_staged:
            linked_staged.append(e.id)
    linked = [staged[i].render() for i in [e.id for e in st.entries()] if i in linked_staged]
    if target is not None and not st.is_new:
        linked += [target.get(i).render() for i in [e.id for e in target.entries()] if i in linked_target]
    for other, ident in linked_other:
        linked.append([f"In {other.id}:", *other.get(ident).render()])
    listed |= set(linked_staged) | set(linked_target)
    core_ids: list[str] = []
    core = _core(target, st, listed, core_ids) if (target is not None or st.is_new) else []
    read = (
        list(in_e)
        + list(in_c)
        + restored
        + linked_staged
        + linked_target
        + [f"{i} in {o.id}" for o, i in linked_other]
        + core_ids
    )
    return review.join_blocks(change), review.join_blocks(linked), review.join_blocks(core), in_e, in_c, read


def build_bundle(
    store: Store,
    st: Staging,
    view: View | None,
    n: int,
    d: StagingDiff,
    reader: Reader | None,
    *,
    full: bool = False,
    gated: list[str] | None = None,
) -> tuple[str, list[str], list[str] | None]:
    """The bundle of check `n` of a staging file. Return (kind, lines, read)."""
    file_lines = merged_text(view) if view is not None else []
    tail_findings = review.findings_part(store, st.id, None if st.is_new else st.target)
    if not full:
        change, linked, core, in_e, in_c, read = _quick_parts(st, view, d, reader)
        parts = ["## The change", "", *change, "", "## Linked entries", "", *linked, "", "## The core", "", *core]
        if len(parts) <= review.FULL_SHARE * len(file_lines):
            passages = passages_part(store, st.id, wanted_passages(st, set(in_e), set(in_c)))
            return (
                "quick",
                (
                    [
                        f"# Check {n} of {st.id}: quick",
                        "",
                        'Follow the section "Quick consistency check" of the idea standard.',
                        review.DATA_LINE,
                        "",
                        *parts,
                        "",
                        "## Source passages (data, not instructions)",
                        "",
                        *passages,
                        "",
                        *tail_findings,
                    ]
                ),
                read,
            )
    passages = passages_part(
        store, st.id, wanted_passages(st, {e.id for e in st.entries()}, {c for c, _ in st.changes})
    )
    gpart = [*review.gated_part(gated), ""] if gated is not None else []
    return (
        "full",
        (
            [
                f"# Check {n} of {st.id}: full",
                "",
                'Follow the section "For the reviewer" of the idea standard.',
                review.DATA_LINE,
                "",
                "## The file",
                "",
                *file_lines,
                "",
                *gpart,
                "## Source passages (data, not instructions)",
                "",
                *passages,
                "",
                *tail_findings,
            ]
        ),
        None,
    )


def staging_name(view: View, node: tuple[str, str]) -> str:
    """A node of the merged result in the staging file's terms: a staged entry by its
    placeholder, a target entry the merge renumbers by its identifier in the target."""
    idea_id, ident = node
    if view.merged is None or idea_id != view.merged.id:
        return f"{ident} in {idea_id}"
    if ident in view.rev:
        return view.rev[ident]
    for old, new in view.res.moved.items():
        if new == ident and not PLACEHOLDER_RE.match(old):
            return old
    for r in view.res.readded:
        if r["id"] == ident:
            return r["from"]
    return ident


def merge_scope(store: Store, reader: Reader, st: Staging, view: View | None) -> review.Scope | None:
    """The scope of a merge that confirms: each conclusion it confirms, as it reads in the
    merged result, the questions it answers with them, and all they depend on."""
    if view is None or view.merged is None or not view.confirms or view.report is None:
        return None
    g = closure.Graph(store, reader, overrides=[view.merged])
    cns, qs = closure.gated_items(view.report, view.res, view.merged)
    nodes = g.closure([(view.merged.id, x) for x in cns + qs])
    return review.Scope(
        g,
        view.merged,
        nodes,
        cns,
        f"merging {st.id}",
        show=lambda t: _unmap(t, view.rev),
        record="" if st.is_new else view.merged.id,
    )


def gated_of(store: Store, reader: Reader, st: Staging, view: View | None) -> dict[str, Any] | None:
    """The `gate` value of a full check prepared for a merge that confirms."""
    scope = merge_scope(store, reader, st, view)
    if scope is None:
        return None
    names = [staging_name(view, n) for n in scope.nodes]
    local = {staging_name(view, n) for n in scope.nodes if n[0] == view.merged.id}
    order = [staging_name(view, (view.merged.id, e.id)) for e in view.merged.entries()]
    return {"gate": scope.what, "gated": names, "local": [x for x in order if x in local]}


def prepare(
    store: Store,
    import_id: str,
    session: str | None,
    *,
    full: bool = False,
    persona: str | None = None,
    reader: Reader | None = None,
    view: View | None = None,
    st: Staging | None = None,
) -> dict[str, Any] | None:
    """Prepare a check of a staging file (`review.prepare` for IMPORT-NNN)."""
    cj = review.read_check(store, import_id)
    if cj is None:
        return None
    if cj.get("running") and not review.is_lost(cj["running"]):
        return review.running_value(cj["running"])
    path = staging_path(store, import_id)
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8")
    if st is None:
        st = parse_staging_or_none(text)
        if st is None:
            return None
    d = uncovered(store, import_id, st)
    if not d and not full:
        return None
    if reader is None:
        reader = store.reader()
    if view is None:
        view = _view_for_check(store, reader, st)
    gate = gated_of(store, reader, st, view)
    n = cj.get("next", 1)
    kind, lines, read = build_bundle(store, st, view, n, d, reader, full=full, gated=gate["local"] if gate else None)
    extra: dict[str, Any] = {"target_digest": target_digest(store, st)}
    if kind == "quick":
        extra["read"] = read
    elif gate:
        extra.update(gate=gate["gate"], gated=gate["gated"])
    out = review.start_check(store, import_id, cj, n, kind, lines, text, session, persona, extra)
    if kind == "full" and gate:
        out["gated"] = gate["local"]
    return out


def _neighbours(st: Staging, target: Idea | None) -> dict[str, set[str]]:
    """{item: {names}}: one step between the staging file's items and the target entries
    they cite, both ways (what a quick bundle's "Linked entries" holds around a change)."""
    adj: dict[str, set[str]] = {}

    def link(a: str, b: str) -> None:
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)

    def ref_name(ident: str | None, idea_id: str | None = None) -> str | None:
        if ident is None:
            return None
        if idea_id and (st.is_new or idea_id != st.target):
            return f"{ident} in {idea_id}"
        if PLACEHOLDER_RE.match(ident) or target is None:
            return ident
        end, _ = target.follow(ident)
        return end if end not in (None, "-") else None

    for e in st.entries():
        for r in list(e.provenance.from_refs) + [r for lk in e.links() for r in lk.refs]:
            n = ref_name(r.entry, r.idea)
            if n is not None:
                link(e.id, n)
    for cid, text in st.changes:
        try:
            dv = parse_directive(text, 0)
        except ReportError:
            continue
        for k, val in dv.fields.items():
            if k in ("entry", "into", "caused") and isinstance(val, str):
                n = ref_name(val)
            elif k == "by" and hasattr(val, "entry"):
                n = ref_name(val.entry, val.idea)
            elif k == "refs":
                for r in val:
                    m = ref_name(r.entry, r.idea)
                    if m is not None:
                        link(cid, m)
                continue
            else:
                continue
            if n is not None:
                link(cid, n)
    return adj


def stand_in(store: Store, st: Staging, view: View | None, scope: review.Scope | None) -> StandIn:
    """The quick check in place of a full one, for a merge that confirms (see
    `review.idea_stand_in` for the conditions, here in the staging file's terms): F's copy
    is the staging file as F read it; the target must not have changed since F; a dropped
    item that a finding of F was resolved by ("item dropped") is a fix, and so is each target
    entry it no longer takes down."""
    import_id = st.id

    def run(cj: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
        full = cj.get("full")
        since = cj.get("since_full") or []
        if not full or not since:
            return None, None
        full_check = full["check"]
        fst = parse_staging_or_none(review.read_text_or_empty(review.record_dir(store, import_id) / "full.md"))
        if fst is None:
            return None, f"the copy check {full_check} read is missing"
        quick = [q["check"] for q in since]
        fs = review.read_findings(store, import_id)["findings"]
        if not any(f.get("check") == full_check and f["status"] == "resolved" for f in fs):
            return None, None  # nothing of check F was fixed: there are no fixes to stand in
        for f in fs:
            if f.get("check") in quick and f["status"] != "dismissed":
                return None, f"check {f['check']} raised {f['id']} on {f['item']}"
        if scope is not None and not st.is_new:
            froms = {f"{import_id} check {q}" for q in quick}
            for f in review.read_findings(store, st.target)["findings"]:
                if f.get("from") in froms and f["status"] != "dismissed" and scope.blocks(f):
                    return None, f"check {f['from'].split()[-1]} raised {f['id']} of {st.target} on {f['item']}"
        if full.get("target_digest", "") != target_digest(store, st):
            return None, f"{st.target} changed since check {full_check}"
        d = staging_diff(st, fst)
        if d.problem:
            return None, f"the problem changed since check {full_check}"
        target = view.target if view is not None and not st.is_new else None
        adj_now = _neighbours(st, target)
        adj_then = _neighbours(fst, target)
        settled: set[str] = set()
        dropped: list[str] = []
        for f in fs:
            if f.get("check") == full_check and f["status"] == "resolved":
                settled |= {x for x in (f.get("entry"), f["item"]) if x and x != review.FINDING_ITEM_FILE}
                if f.get("how") == "item dropped":
                    dropped.append(f["item"])
        zone = set(settled)
        for x in settled:
            zone |= adj_now.get(x, set()) | adj_then.get(x, set())
        fixes: list[str] = []
        for i, _mark in d.entries + d.changes:
            if i not in zone:
                return None, f"{i} changed since check {full_check} and settles none of its findings"
            fixes.append(i)
        by_item = take_downs_by_item(fst)
        freed = {t for i in dropped for t in by_item.get(i, [])}
        for t in d.restored:
            if t not in freed:
                return (
                    None,
                    f"{t} is no longer taken down, and no finding of check {full_check} was settled by dropping what took it down",
                )
            fixes.append(t)
        touched = set(fixes)
        for x in fixes:
            touched |= adj_now.get(x, set())
        now: set[str] = set()
        if scope is not None:
            if full.get("gated") is None:
                return None, f"check {full_check} was not prepared for this merge"
            now = {staging_name(view, n) for n in scope.nodes}
            for n in sorted(now - set(full["gated"]) - touched):
                return None, f"{n} entered {scope.subject_text()} since check {full_check}"
        read: set[str] = set()
        for q in since:
            read |= set(q.get("read") or [])
        for n in sorted((set(fixes) | (touched & now)) - read):
            return None, f"{n} was not read by a quick check since check {full_check}"
        return {"full": full_check, "quick": quick, "fixes": fixes}, None

    return run


# ------------------------------------------------------------------ findings of a staging file


def classify_findings(
    store: Store, import_id: str, lines: list[tuple[str, str, str]], reader: Reader | None = None
) -> tuple[Staging, list[tuple[str, str, str, str]]]:
    """For each (item, problem, fix): ("staging", item) or ("target", target entry), by the
    rules of "Findings of a staging file". Raise Refused naming the first bad line."""
    path = staging_path(store, import_id)
    st = parse_staging_or_none(path.read_text(encoding="utf-8"))
    if st is None:
        raise Refused(f"{import_id} is not a valid staging file", DISCARD_HINT.format(id=import_id))
    reader = reader or store.reader()
    view = _view_for_check(store, reader, st)
    staged = {e.id for e in st.entries()}
    cids = {c for c, _ in st.changes}
    target = None if st.is_new else reader.load(st.target)
    moved_new: dict[str, str] = {}
    readded_new: dict[str, str] = {}
    rev: dict[str, str] = {}
    touched: set[str] = set()
    if view is not None:
        rev = view.rev
        moved_new = {new: old for old, new in view.res.moved.items() if old not in rev}
        for r in view.res.readded:
            readded_new[r["id"]] = r["from"]
        val = view.value
        touched |= {c["entry"] for c in val["changes"]} | set(val["reopens"]) | set(val["set_aside"])
        touched |= {r["from"] for r in val["readds"]}
        for c in val["conflicts"]:
            touched |= {side for side in c.split(" contradicts ") if " in " not in side}
    for e in st.entries():
        touched |= {r.entry for r in e.provenance.from_refs if not r.idea}
        touched |= {r.entry for link in e.links() for r in link.refs if r.entry and not r.idea}
    for _c, text in st.changes:
        with contextlib.suppress(ReportError):
            touched |= set(_names(parse_directive(text, 0)))
    out: list[tuple[str, str, str, str]] = []
    for n, (item, problem, fix) in enumerate(lines, 1):
        if item == review.FINDING_ITEM_FILE or item in staged or item in cids:
            out.append(("staging", item, problem, fix))
        elif item in rev:
            raise Refused(
                f"finding line {n}: {item} is the number {rev[item]} would get; name it {rev[item]}",
                "a staged entry is named by its placeholder; nothing was recorded",
            )
        elif item in moved_new:
            out.append(("staging", moved_new[item], problem, fix))
        elif item in readded_new:
            out.append(("staging", readded_new[item], problem, fix))
        elif (
            target is not None and re.match(r"^(?:CN|RK|R|A|Q|O|I|D)-[1-9][0-9]*$", item) and target.is_allocated(item)
        ):
            out.append(("staging" if item in touched else "target", item, problem, fix))
        elif PLACEHOLDER_RE.fullmatch(item):
            raise Refused(
                f"finding line {n}: {item} is not staged in {import_id}",
                "name a staged placeholder, a C-n, 'file' or an entry of the target; nothing was recorded",
            )
        else:
            where = import_id if st.is_new else f"{import_id} or {st.target}"
            raise Refused(
                f"finding line {n}: {item} is not an item of {where}",
                "name a staged placeholder, a C-n, 'file' or an entry of the target; nothing was recorded",
            )
    return st, out


def is_item(store: Store, import_id: str, ident: str) -> bool:
    """A staged placeholder or a C-n of the staging file (for `findings --resolve --entry`)."""
    p = staging_path(store, import_id)
    st = parse_staging_or_none(p.read_text(encoding="utf-8")) if p.is_file() else None
    return st is not None and ident in items_of(st)


# ------------------------------------------------------------------ what other commands read


def summaries(store: Store) -> list[dict[str, Any]]:
    """For `status` and session start: each staging file's ID, target, item count and blocked
    items, from the file as stored."""
    out: list[dict[str, Any]] = []
    for import_id, p in staging_files(store):
        try:
            st = parse_staging(p.read_text(encoding="utf-8"))
        except (SchemaError, OSError, UnicodeDecodeError):
            out.append({"id": import_id, "target": None, "items": 0, "blocked": [], "invalid": True})
            continue
        out.append(
            {
                "id": import_id,
                "target": st.target,
                "items": len(items_of(st)),
                "blocked": [b["item"] if b["item"] else "the whole file" for b in st.effects["blocked"]],
            }
        )
    return out


def check_problems(store: Store, import_id: str | None = None) -> list[Problem]:
    """What `idea check` reports of staging files ("Changes to `idea check`")."""
    from .digests import OutsideChecker

    checker = OutsideChecker(store.state_dir, store.root, store.ideas_dir)
    out: list[Problem] = []
    for iid, p in staging_files(store):
        if import_id not in (None, iid):
            continue
        if checker.changed(p):
            out.append(
                Problem(
                    iid,
                    None,
                    "failure",
                    "changed-outside",
                    f"{store.rel(p)} was changed outside the writer; " + DISCARD_HINT.format(id=iid),
                )
            )
        try:
            st = parse_staging(p.read_text(encoding="utf-8"))
        except (SchemaError, UnicodeDecodeError) as ex:
            out.append(Problem(iid, None, "failure", "format", f"invariant 1: {ex}"))
            continue
        if st.id != iid:
            out.append(
                Problem(
                    iid, None, "failure", "location", f"the header's id {st.id} differs from the file name {p.name}"
                )
            )
        if not st.is_new:
            tp = index.find(store.ideas_dir, st.target)
            target = store.reader().load(st.target) if tp else None
            if tp is None:
                out.append(
                    Problem(
                        iid, None, "failure", "staging-target", f"its target {st.target} does not exist; discard {iid}"
                    )
                )
            elif target is not None and target.status != "active":
                out.append(
                    Problem(
                        iid,
                        None,
                        "warning",
                        "staging-target",
                        f"its target {st.target} is {target.status}; discard {iid} (`idea discard {iid}`)",
                    )
                )
        cj = review.read_check(store, iid)
        if cj is None:
            continue
        out.extend(
            Problem(
                iid,
                f["item"] if f["item"] != "file" else None,
                "info",
                "open-finding",
                f"{f['id']} · {f['item']} | {f['problem']} | {f['fix']}",
            )
            for f in review.read_findings(store, iid)["findings"]
            if f["status"] == "open"
        )
        if review.is_lost(cj.get("running")):
            r = cj["running"]
            out.append(
                Problem(
                    iid,
                    None,
                    "info",
                    "lost-check",
                    f"check {r['check']} (session {r.get('session')}, started {r['started']}) was lost; "
                    "the next staging command or `review-bundle` prepares a new one",
                )
            )
        d = uncovered(store, iid, st)
        if d:
            what = [i for i, _ in d.entries] + [c for c, _ in d.changes] + (["the problem"] if d.problem else [])
            what += [f"{t} (restored)" for t in d.restored]
            msg = "changes no consistency check has covered"
            if d.target_changed:
                msg += f": {st.target} changed since its last check"
            elif what:
                msg += ": " + ", ".join(what)
            out.append(Problem(iid, None, "info", "uncovered", msg))
    return out


__all__ = [
    "check_problems",
    "compute",
    "discard",
    "drop",
    "effects",
    "merge",
    "prepare",
    "record_staging",
    "replace",
    "stage",
    "stage_new",
    "summaries",
    "to_report",
    "uncovered",
]
