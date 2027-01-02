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
from collections.abc import Callable, Container, Iterable, Mapping, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any, NamedTuple, NoReturn, cast, overload

from . import (
    citations,
    clock,
    closure,
    digests,
    flaws,
    gitutil,
    grammar,
    importing,
    index,
    readings,
    review,
    sources,
    state,
)
from .apply import Refused, Result, apply_report, withdraw_refusal
from .check import Problem, check_idea
from .citations import Source
from .document import (
    PLACEHOLDER_RE,
    PREFIX,
    Entry,
    Idea,
    Load,
    Ref,
    SchemaError,
    escape_line,
    new_idea,
    render,
)
from .documents import Documents, Workplace
from .freetext import SEP
from .frontmatter import LAST_USED_KEYS
from .passages import SOURCE_LIMIT, Bundled, Wanted, bundle_part, fence, wanted
from .report import SOURCE_LINE_RE, Directive, Report, ReportedSource, ReportError, parse_directive, parse_report
from .sources import Text
from .stagingfile import (
    RETIRED_LINK_RE,
    Staging,
    empty_effects,
    parse_staging,
    render_effects,
    render_staging,
    same_but_for_numbers,
)

STAND_IN = "the approver"
COUNTER = "counter"
NO_DOCUMENTS = Documents()
ID_OUT_RE = re.compile(rf"\b({PREFIX}-[1-9][0-9]*)\b(?! in IDEA-)")
STAGED_SOURCE_RE = re.compile(r"\bS-new[1-9][0-9]*\b")
_BOLD_RE = re.compile(r"^\*\*(.*?)\*\*")
DISCARD_HINT = "a staging file cannot be adopted; discard it (`idea discard {id}`) and stage again"

if TYPE_CHECKING:
    from .store import Reader, Session, Store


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
    """One more than the largest of `.imports/counter`, the highest IMPORT-NNN.md number and
    the highest merge record's (release 4), so that a lost counter never reuses a number."""
    from .merged import record_numbers

    try:
        counter = int((imports_dir(store) / COUNTER).read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        counter = 0
    top = max([int(i.split("-")[1]) for i, _ in staging_files(store)] + record_numbers(store), default=0)
    return max(counter, top) + 1


def _make_imports_dir(store: Store) -> Path:
    d = imports_dir(store)
    gitutil.ensure_ignored(store.ideas_dir, ".imports/")  # each time: another branch's .gitignore may lack it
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
    """A `confirm`, `risk … → accepted`, (release 3) `flaw` or (release 4) `withdraw` directive
    with the approver's name in it."""
    m = re.match(r"^(\*\*confirm \S+\*\* · ).*$", directive)
    if m:
        return m.group(1) + approver
    m = re.match(
        r"^(\*\*risk \S+ (?:→|->) accepted\*\* · |\*\*flaw .*?\*\* · |\*\*withdraw \S+\*\* · )(.*?)( · .*)$", directive
    )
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
    """(Report, {report line: item})."""
    text, linemap = report_text(st, approver, today or clock.today(), exclude)
    return _parsed(st, text, exclude), linemap


def _parsed(st: Staging, text: str, exclude: Container[str]) -> Report:
    """The report that `report_text` wrote. Its placeholders are numbered in staging-file order, not in
    order of first appearance; it has the sources of the staging file, and each `cite` the day its
    source was read."""
    rep = parse_report(text)
    rep.placeholders = [e.id for e in st.entries() if e.id not in exclude]
    rep.sources = [ReportedSource(0, source) for source in st.sources]
    for d in rep.directives:
        if d.kind == "cite":
            source = st.source(d.citation.cited.source)
            if source is not None and source.reading is not None:
                d.fields["citation"] = d.citation._replace(date=source.reading.date)
    return rep


# ------------------------------------------------------------------ Effects


class View:
    """The staging file applied to its target: Effects, and what the merge would write."""

    def __init__(self, target: Idea | None) -> None:
        self.target = target  # the target idea (for `new`, the empty idea the merge opens)
        self.merged: Idea | None = None  # the result, or None when the whole file is blocked
        self.res = Result()
        self.linemap: dict[int, str] = {}
        self.rev: dict[str, str] = {}  # {number: placeholder}
        self.value: dict[str, Any] = empty_effects()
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


def _apply_setting_aside(
    store: Store, v: View, reader: Reader, st: Staging, target: Idea, approver: str, today: str
) -> tuple[dict[str, str], str | None]:
    """Apply the report of every item not yet set aside; on a refusal, set aside the item it is
    traced to and apply again ("Blocked items"). Return ({item: message}, the refusal of the
    whole file or None)."""
    order = items_of(st)
    excluded: list[str] = []
    blocked: dict[str, str] = {}
    for _ in range(len(order) + 1):
        if all(i in excluded for i in order):
            v.merged, v.res, v.linemap = copy.deepcopy(target), Result(), {}
            return blocked, None
        text, linemap = report_text(st, approver, today, excluded)
        try:
            rep = _parsed(st, text, excluded)
            merged, res = apply_report(
                target, rep, reconcile=True, load=reader, today=today, others=v.others, store=store, staged=True
            )
        except (Refused, ReportError) as ex:
            item = _trace(ex, linemap) if isinstance(ex, Refused) else linemap.get(ex.line)
            if item is None or item in excluded:
                return blocked, _message(ex, None)
            blocked[item] = _message(ex, item)
            excluded.append(item)
            continue
        v.merged, v.res, v.linemap = merged, res, linemap
        v.confirms = bool(rep.confirms())
        v.report = rep
        return blocked, None
    return blocked, "the staging file cannot be applied"


def _block_whole(v: View, target: Idea, whole: str | None) -> None:
    v.merged = None
    v.value["blocked"].append({"item": None, "message": whole})
    lines = render(target).count("\n")
    v.value["size"] = {"lines": lines, "limit": target.header["budget_lines"]}
    v.final = dict(v.value, numbers={})


def flaws_reopened(merged: Idea, res: Result) -> list[str]:
    """Effects' `Flaws reopened` (release 3): `FL-3 (fix now D-4)` for each Flaw the report
    reopens, and `FL-3 → FL-9 (re-added)` for each pruned Flaw it re-adds."""
    out: list[str] = []
    for fl in res.reopened_flaws:
        note = merged.entry(fl).latest_note("reopened")
        out.append(f"{fl} (fix now {note.ref or '-'})" if note is not None else fl)
    out += [f"{r['from']} → {r['id']} (re-added)" for r in res.readded_flaws]
    return out


def _effects_in_numbers(v: View, merged: Idea, target_warnings: list[str], reread: list[str]) -> dict[str, Any]:
    """The Effects value in the numbers the merge would give (for the receipt). `reread` are the
    warnings of sources that were read again."""
    res = v.res
    return {
        "numbers": dict(res.assigned),
        "sources": list(res.sources),
        "changes": [{"entry": e, "how": how, "item": v.linemap.get(line)} for e, how, line in res.changed],
        "reopens": list(res.reopened),
        "readds": [dict(r) for r in res.readded],
        "set_aside": list(res.set_aside),
        "flaws": flaws_reopened(merged, res),
        "blocked": v.value["blocked"],
        "warnings": [w for w in res.warnings if w not in target_warnings] + reread,
        "size": {"lines": render(merged).count("\n"), "limit": merged.header["budget_lines"]},
    }


def _in_placeholders(final: dict[str, Any], rev: dict[str, str]) -> dict[str, Any]:
    """The Effects value with each staged entry named by its placeholder."""

    def u(t: str) -> str:
        return _unmap(t, rev)

    return {
        "numbers": dict(final["numbers"]),
        "sources": list(final["sources"]),
        "changes": [{"entry": u(c["entry"]), "how": u(c["how"]), "item": c["item"]} for c in final["changes"]],
        "reopens": [u(x) for x in final["reopens"]],
        "readds": [{"id": u(r["id"]), "from": u(r["from"])} for r in final["readds"]],
        "set_aside": [u(x) for x in final["set_aside"]],
        "flaws": [u(x) for x in final["flaws"]],
        "blocked": final["blocked"],
        "warnings": [u(x) for x in final["warnings"]],
        "size": final["size"],
    }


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
    blocked, whole = _apply_setting_aside(store, v, reader, st, target, approver, today)
    order_ix = {i: n for n, i in enumerate(items_of(st))}
    v.value["blocked"] = [{"item": i, "message": blocked[i]} for i in sorted(blocked, key=lambda i: order_ix[i])]
    if whole is not None or v.merged is None:
        _block_whole(v, target, whole)
        return v
    if target_warnings is None:
        target_warnings = [p.message for p in check_idea(target, reader) if p.severity == "warning"]
    v.rev = {num: ph for ph, num in v.res.assigned.items()}
    reread = readings.warnings(v.merged, st, v.res.sources, store.ideas_dir)
    v.final = _effects_in_numbers(v, v.merged, target_warnings, reread)
    v.value = _in_placeholders(v.final, v.rev)
    return v


def effects(store: Store, reader: Reader, st: Staging, target: Idea) -> dict[str, Any]:
    """The Effects value of a staging file against its target as it is now."""
    return compute(store, reader, st, target).value


# ------------------------------------------------------------------ loading


def load_staging(checker: digests.OutsideChecker, store: Store, import_id: str) -> tuple[Staging, Path]:
    path = staging_path(store, import_id)
    if not path.is_file():
        raise Refused(f"{import_id} does not exist")
    if checker.changed(path):
        raise Refused(f"{import_id} was changed outside the writer", DISCARD_HINT.format(id=import_id))
    try:
        st = parse_staging(path.read_text(encoding="utf-8"))
    except (SchemaError, UnicodeDecodeError) as ex:
        raise Refused(f"{import_id} is not a valid staging file: {ex}", DISCARD_HINT.format(id=import_id)) from ex
    refuse_before_pinning(st)
    # A release 2 staging file has no `FL` in `last_used` and no `## Flaws`: `FL` reads as 0, and
    # both are written from now on (G§13).
    st.header["last_used"] = {k: st.header["last_used"].get(k, 0) for k in LAST_USED_KEYS}
    st.has_flaws_section = True
    return st, path


def refuse_before_pinning(st: Staging) -> None:
    if st.names_documents():
        raise Refused(before_pinning(st), f"`idea discard {st.id}` removes it")


def before_pinning(st: Staging) -> str:
    """Why a staging file from before release 5 that cites a document can only be shown and discarded."""
    documents = ", ".join(st.header.get("sources") or ["its document"])
    return (
        f"{st.id} was staged before sources were pinned. Import {documents} again, with this file's items as a "
        "draft, then discard it."
    )


def retired_items(st: Staging) -> list[str]:
    """The items of a release 2 staging file that stage a `contradicts` link, retired in
    release 3: a staged entry carrying one, or a `link … · contradicts · …` change."""
    out = [e.id for e in st.entries() if e.links("contradicts")]
    return out + [cid for cid, d in st.changes if RETIRED_LINK_RE.match(d)]


def refuse_retired(st: Staging) -> None:
    """G§4 item 5: a staging file that stages a `contradicts` link is refused at merge and at
    its next staging command but `drop` and `replace`, which remove it."""
    items = retired_items(st)
    if items:
        raise Refused(
            f"{st.id} stages a contradicts link ({', '.join(items)}), retired in release 3: "
            "replace it with a contradiction Flaw",
            f"drop or replace {', '.join(items)} (`idea drop {st.id} --items …`), and stage the contradiction as "
            "**FL-newN — contradiction: …** with `*targets:*` naming both sides",
        )


def _load_target(s: Session, store: Store, st: Staging, import_id: str) -> tuple[Idea, Path | None]:
    """(target idea, its path or None). Refuses a target that is missing or not active, with the
    discard hint."""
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
    """Every entry of this idea a directive names (placeholders included), for the `new` rule."""
    return [ident for ident, idea_id in directive_refs(d) if ident and not idea_id]


FOR_REVIEW = "{id} is an import for review: stage the decision as an option"


def _refuse_for_review(rep: Report, st: Staging) -> None:
    """OQ8: an import for review stages no conclusion, no `confirm` and no move to `CN`."""
    if not st.header.get("for_review"):
        return
    lines = [ne.line for ne in rep.new_entries if ne.prefix == "CN"]
    lines += [d.line for d in rep.directives if d.kind == "confirm" or (d.kind == "move" and d.target == "CN")]
    if lines:
        raise Refused(
            f"report line {min(lines)}: " + FOR_REVIEW.format(id=st.id),
            "stage the decision as an option addressing its question, noting that the document records it as "
            "decided; nothing was written",
        )


def _check_report(rep: Report, st: Staging) -> None:
    where = "the new idea" if st.is_new else st.target
    _refuse_for_review(rep, st)
    if rep.sources and is_hostile(st):
        raise Refused(
            f"report line {rep.sources[0].line}: {st.id} is a hostile review, which holds only Flaws: it has no sources",
            f"stage the document with `idea stage {st.target}`",
        )
    for d in rep.directives:
        if d.kind in grammar.TAKE_DOWNS:
            raise Refused(
                f"report line {d.line}: a take-down writes another idea; record it in {where} after the merge",
                "leave the take-down out of the staging file",
            )
        if d.kind == "withdraw" and is_hostile(st):
            raise Refused(
                f"report line {d.line}: {st.id} is a hostile review, which holds only Flaws; "
                "a withdraw goes in a correcting import of its own",
                f"stage it with `idea stage {st.target}` after the review is merged",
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


def _take(store: Store, st: Staging, rep: Report, text: str, documents: Documents, target: Idea) -> importing.Taken:
    """Check a report and read its sources; the staging file has their texts until they are kept."""
    _check_report(rep, st)
    taken = importing.take(rep, text, documents, target, st, Workplace(store.base, store.ideas_dir))
    st.texts.update((sources.digest(t), t) for t in taken.texts)
    return taken


def _change_line(d: Directive, written: list[str]) -> str:
    """A change as the staging file has it: as the report wrote it, but a citation with its hash. The day
    is that of its source."""
    if d.kind != "cite":
        return written[d.line - 1].rstrip()
    return f"**cite {d.entry}** · {d.citation._replace(date='').render()}"


def _add_report(st: Staging, rep: Report, text: str) -> None:
    """Add a report's sources, its new entries at the end of their sections, and its directives as new C-n."""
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
            Entry(ne.placeholder, ne.headline, ne.provenance, ne.body, [t for _, t in ne.tail], flaw_type=ne.flaw_type)
        )
        last[ne.prefix] = max(last[ne.prefix], int(ne.placeholder.split("-new")[1]))
    for d in rep.directives:
        last["C"] += 1
        st.changes.append((f"C-{last['C']}", _change_line(d, lines)))
    st.sources += sorted((s.source for s in rep.sources), key=lambda source: source.number)


def _titles(st: Staging) -> list[str]:
    """The titles of the staged sources that items cite, in order of first use."""
    cited = [st.source(citation.cited.source) for _item, citation in st.citations()]
    return list(dict.fromkeys(source.title for source in cited if source is not None))


def _read_sources(sources: Sequence[tuple[str, str]]) -> None:
    """Check that each --source file can be read, and is text, before anything is written."""
    for name, p in sources:
        try:
            Path(p).read_text(encoding="utf-8")
        except OSError:
            raise Refused(f"the source file for {name} cannot be read: {p}") from None
        except UnicodeDecodeError:
            raise Refused(
                f"the source file for {name} is not text in UTF-8: {p}", "give the text extracted from it"
            ) from None


# ------------------------------------------------------------------ the staging result


def _value_out(value: dict[str, Any]) -> dict[str, Any]:
    return {
        "numbers": value["numbers"],
        "sources": [match.to_dict() for match in value["sources"]],
        "changes": value["changes"],
        "reopens": value["reopens"],
        "readds": value["readds"],
        "set_aside": value["set_aside"],
        "blocked": value["blocked"],
        "flaws_reopened": value.get("flaws", []),
        "warnings": value["warnings"],
        "size": value["size"],
    }


def _result(
    store: Store,
    st: Staging,
    path: Path,
    text: str,
    value: dict[str, Any],
    replaced: dict[str, str] | None,
    no_address: Mapping[str, str],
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
    for match in v["sources"]:
        if match["staged"] in no_address:
            match["why"] = no_address[match["staged"]]
    out["next_placeholders"] = {p: f"{p}-new{last.get(p, 0) + 1}" for p in grammar.STAGING_SECTION_KEYS}
    out["next_placeholders"]["S"] = f"S-new{citations.next_number(st.sources)}"
    out["replaced"] = replaced or {}
    out.update(v)
    return out


def _refresh(store: Store, st: Staging, target: Idea, view: View) -> None:
    h = st.header
    if not st.is_new:
        h["title"] = target.title
    h["target_digest"] = target_digest(store, st)
    h["updated"] = clock.today()
    h["sources"] = _titles(st)
    st.effects = view.value


def _finish(
    store: Store,
    s: Session,
    st: Staging,
    path: Path,
    target: Idea | None,
    before: View | None,
    session: str | None,
    *,
    auto_check: bool,
    adds: bool,
    given: Sequence[tuple[str, str]] = (),
    no_address: Mapping[str, str] | None = None,
    replaced: dict[str, str] | None = None,
    after_drop: Callable[[], None] | None = None,
    target_error: str | None = None,
) -> dict[str, Any]:
    """Steps 4-7 of "A staging command": recompute Effects, refuse an unmergeable change,
    write, and prepare a check, and return the staging result. `given` are the documents of a hostile
    review, which its check record keeps; `no_address` says why a source that was just read has none."""
    if target is None:
        view = View(None)
        unreadable: list[dict[str, Any]] = [{"item": None, "message": target_error or f"{st.target} cannot be read"}]
        view.value["blocked"] = unreadable
    else:
        view = compute(store, s.reader, st, target)
    if adds:
        had: set[str | None] = {b["item"] for b in before.value["blocked"]} if before is not None else set()
        new = [b for b in view.value["blocked"] if b["item"] is None or b["item"] not in had]
        if new:
            raise Refused(
                "\n".join(b["message"] for b in new), "change or leave out each of those items; nothing was written"
            )
    if target is not None:
        _refresh(store, st, target, view)
    else:
        st.header["updated"] = clock.today()
        st.effects = dict(st.effects, blocked=view.value["blocked"])
    text = render_staging(st)
    _make_imports_dir(store)
    for read in st.texts.values():
        sources.keep(store.ideas_dir, read)
    s.save_text(path, text)
    out = _result(store, st, path, text, view.value, replaced, no_address or {})
    if session is not None:
        review.bring_up_to_date(store, st.id)  # a new staging file's record starts empty
        if given:
            review.copy_sources(store, st.id, given)
        if after_drop:
            after_drop()
        if auto_check:
            r = prepare(store, st.id, session, reader=s.reader, view=view, st=st)
            if r is not None:
                out["review"] = r
        review.write_counts(store, st.id, s.reader)
    return out


# ------------------------------------------------------------------ the staging commands


def _new_header(import_id: str, target: str, title: str, *, for_review: bool = False) -> dict[str, Any]:
    today = clock.today()
    out: dict[str, Any] = {
        "id": import_id,
        "target": target,
        "title": title,
        "created": today,
        "updated": today,
        "sources": [],
        "target_digest": "",
        "last_used": dict.fromkeys(LAST_USED_KEYS, 0),
    }
    if for_review:
        out["for_review"] = True
    return out


def _create(
    store: Store,
    s: Session,
    st: Staging,
    rep: Report,
    text: str,
    target: Idea,
    session: str | None,
    documents: Documents,
    *,
    auto_check: bool,
) -> dict[str, Any]:
    taken = _take(store, st, rep, text, documents, target)
    _add_report(st, taken.report, text)
    n = int(st.id.split("-")[1])
    path = staging_path(store, st.id)
    out = _finish(store, s, st, path, target, None, session, auto_check=auto_check, adds=True, no_address=taken.reasons)
    index.atomic_write(imports_dir(store) / COUNTER, f"{n}\n")
    return out


def stage(
    store: Store,
    idea_id: str,
    text: str,
    documents: Documents = NO_DOCUMENTS,
    session: str | None = None,
    *,
    auto_check: bool = True,
    for_review: bool = False,
) -> dict[str, Any]:
    """`idea stage IDEA-NNN [--for-review]`: a staging file against an active idea."""
    from .store import writing

    rep = _parse(text)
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
        st = Staging(_new_header(import_id, idea_id, target.title, for_review=for_review))
        return _create(store, s, st, rep, text, target, session, documents, auto_check=auto_check)


def stage_new(
    store: Store,
    title: str,
    problem: str | None,
    resolves_into: Sequence[str],
    budget: int | None,
    text: str,
    documents: Documents = NO_DOCUMENTS,
    session: str | None = None,
    *,
    auto_check: bool = True,
    for_review: bool = False,
) -> dict[str, Any]:
    """`idea stage --new [--for-review]`: a staging file for a new idea."""
    from .store import checked_budget, checked_text, problem_lines, writing

    checked_text(title, "the title")
    lines = problem_lines(problem)
    checked_budget(budget)
    for r in resolves_into:
        checked_text(r, "a resolves-into value")
    rep = _parse(text)
    with writing(store, create=True) as s:
        import_id = f"IMPORT-{_next_import(store):03d}"
        header = _new_header(import_id, "new", title, for_review=for_review)
        header["resolves_into"] = list(resolves_into)
        header["budget_lines"] = budget
        st = Staging(header, problem=lines)
        target = new_target(store, st)
        return _create(store, s, st, rep, text, target, session, documents, auto_check=auto_check)


# ------------------------------------------------------------------ generated correcting imports (release 4)

IMPORT_ID_RE = re.compile(r"^IMPORT-\d{3,}$")
APPROVER = "<approver>"  # the name in a generated change: the merge writes the approver's


class _Withdrawal:
    """What `stage --withdraw-from` stages against `target`: a `withdraw` per entry, in order,
    and what it lists instead (`skipped`)."""

    def __init__(self, store: Store, target: Idea, load: Load) -> None:
        self.store = store
        self.target = target
        self.load = load
        self.entries: list[str] = []
        self.skipped: list[dict[str, str]] = []

    def skip(self, entry: str, why: str) -> None:
        if not any(x["entry"] == entry and x["why"] == why for x in self.skipped):
            self.skipped.append({"entry": entry, "why": why})

    def consider(self, ident: str, older: Container[str]) -> None:
        """Withdraw `ident`, followed forward, unless it is listed instead; `older` holds the
        entries whose merge into it does not take older content."""
        target = self.target
        end, path = target.follow(ident)
        if end is None or end == "-" or "pruned" in path:
            self.skip(ident, _not_live(target, ident, path))
            return
        if "merged" in path:
            self.skip(ident, f"merged into {end}; withdrawing {end} would take older content too")
            return
        absorbed = [r.old for r in target.history if r.op == "merged" and target.live_end(r.old) == end]
        absorbed = [a for a in absorbed if a not in older]
        if absorbed:
            self.skip(end, f"absorbed {', '.join(absorbed)} by a merge; withdrawing it would take older content too")
            return
        why = withdraw_refusal(target, target.entry(end))
        if why is not None:
            self.skip(end, why)
        elif end not in self.entries:
            self.entries.append(end)

    def list_resting(self) -> None:
        """The open Flaws on what it withdraws, with the change that closes each, and the
        entries left citing it (the dependents Effects will show)."""
        target, gone = self.target, set(self.entries)
        for fl in target.open_flaws():
            for t in (target.traced(r, self.load) for r in fl.targets()):
                if t is not None and t.idea is target and t.ident in gone:
                    self.skip(
                        fl.id,
                        f"an open Flaw on {t.ident}; add **flaw {fl.id} → fixed by {t.ident}** · {APPROVER} · "
                        "<reason> to close it by the withdraw",
                    )
        listed = {x["entry"] for x in self.skipped}
        graph = closure.Graph(self.store, self.load, overrides=[target])
        for ident, nodes in graph.citing(target.id, self.entries).items():
            for node in nodes:
                if (node[0] == target.id and node[1] in gone) or closure.name(node, target.id) in listed:
                    continue
                self.skip(closure.name(node, target.id), self._resting_why(graph.idea(node[0]), node[1], ident))

    def _resting_why(self, holder: Idea | None, entry: str, ident: str) -> str:
        """Why an entry that cites `ident` is listed: it cites it, or, answered by it, reopens."""
        q = holder.get(entry) if holder is not None else None
        answer = holder.latest_answer(q) if holder is not None and q is not None and q.resolved else None
        if answer is None or _gone_with(self, answer) != ident:
            return f"cites {ident}, which this import withdraws"
        if holder is self.target:
            return f"answered by {ident}, which this import withdraws: it reopens"
        return f"answered by {ident}, which this import withdraws: it reopens at that idea's next report"

    def report(self, reason: str) -> str:
        return "\n".join(f"**withdraw {e}** · {APPROVER} · {reason}" for e in self.entries)


def _not_live(target: Idea, ident: str, path: list[str]) -> str:
    if "pruned" in path:
        return "no longer live: pruned"
    if target.withdrawn(ident):
        return "no longer live: already withdrawn"
    return "no longer live" + (f": {path[-1]}" if path else "")


def _plan_from_record(w: _Withdrawal, record: dict[str, Any]) -> list[dict[str, str]]:
    """`--withdraw-from IMPORT-NNN`: what the import created, and its `changes` list."""
    created: list[str] = list(record.get("created", []))
    for ident in created:
        w.consider(ident, set(created))
    w.list_resting()
    return [c for c in (_change_then(w, text, set(created)) for text in record.get("changes", [])) if c]


def _source_named(target: Idea, name: str) -> Source:
    """The one source of the idea that a number, a title or an address names."""
    found = citations.by_name(target.sources, name)
    if not found:
        raise Refused(f"{target.id} has no source {name}", f"`{target.id}` lists its sources under ## Sources")
    if len(found) > 1:
        raise Refused(f"{name} names {', '.join(s.id for s in found)} of {target.id}: give the number")
    return found[0]


def _plan_from_source(w: _Withdrawal, source: str) -> None:
    """`--withdraw-from S-n`: every live entry but a Flaw that was imported from it, unless another
    source has taken its place, then what is `derived` from them and the entries it does not touch
    that name the source too."""
    target = w.target
    elsewhere: dict[str, str] = {}
    for e in list(target.entries()):
        if e.prefix == "FL" or e.provenance.citation is None:
            continue
        origins = citations.origins(e.passages())
        if source in origins:
            w.consider(e.id, ())
        elif e.provenance.citation.cited.source == source:
            elsewhere[e.id] = " and ".join(origins)
    w.list_resting()
    for e in target.entries():
        if e.id in w.entries:
            continue
        if e.id in elsewhere:
            w.skip(e.id, f"was imported from {source}, and now rests on {elsewhere[e.id]}, cited in its place")
        elif any(n.citation is not None and n.citation.cited.source == source for n in e.notes("also in")):
            w.skip(e.id, f"an 'also in' note names {source}; notes are never removed")


def _directive_of(text: str) -> tuple[str, Directive | None]:
    """A record change, `C-2 · answer Q-2 by I-8`, as (C-2, its directive)."""
    cid, _sep, rest = text.partition(" · ")
    head, sep, tail = rest.partition(" · ")
    try:
        return cid, parse_directive(f"**{head}**{sep}{tail}", 0)
    except ReportError:
        return cid, None


def _change_then(w: _Withdrawal, text: str, created: set[str]) -> dict[str, str] | None:
    """What becomes of one change the import made to an entry already there."""
    _cid, d = _directive_of(text)
    if d is None or d.kind == "withdraw" or getattr(d, "entry", None) in created:
        return None
    now = w.target.live_end(d.entry) or d.entry
    by = d.fields.get("by") if d.kind == "answer" or d.fields.get("state") == "fixed" else None
    if d.fields.get("state") == "happened":
        by = Ref(now)
    return {"change": text, "then": _then(d, now, _gone_with(w, by))}


def _gone_with(w: _Withdrawal, ref: Ref | None) -> str | None:
    """The entry it withdraws that `ref` (an answer or a fix) ends at, or None."""
    if ref is None or (ref.idea and ref.idea != w.target.id):
        return None
    end = w.target.live_end(ref.entry)
    return end if end in w.entries else None


def _then(d: Directive, now: str, gone: str | None) -> str:
    """What becomes of a change of kind `d.kind` on the entry now `now`; `gone` is the entry
    this import withdraws that its answer or fix ends at, if any."""
    if d.kind in ("answer", "flaw") and gone is not None:
        return f"{now} reopens when {gone} is withdrawn"
    if d.kind == "risk" and d.fields.get("state") == "happened":
        if gone is not None:
            return f"{d.entry} became {now}, which this import withdraws; stage a new risk to say {d.entry} again"
        return f"{d.entry} stays happened as {now}; stage a new risk to say {d.entry} again if it was wrong"
    if d.kind == "answer":
        return f"{now} stays answered by {d.by}; demote or supersede the answer if it was wrong"
    if d.kind == "move" and d.target == "D":
        return f"{now} stays discarded; stage a new entry to say {d.entry} again"
    if d.kind == "move":
        return f"{d.entry} stays {d.op} to {now}; move it back if it was wrong"
    if d.kind == "merge":
        return f"{d.entry} stays merged into {now}; stage a new entry to say {d.entry} again"
    return {
        "flaw": f"{now} stays {d.fields.get('state')}; stage a new decision on it if it was wrong",
        "cite": f"the 'also in' note on {now} stays; notes are never removed",
        "link": f"the link on {now} stays; links are never removed: stage an entry that says what is true",
        "confirm": f"{now} stays confirmed; demote it if it should not have been",
        "prioritize": "stage a new priority if it was wrong",
        "risk": f"{now} stays {d.fields.get('state')}; stage a new state if it was wrong",
    }.get(d.kind, "a withdraw does not take it back")


def _record_for(store: Store, idea_id: str, import_id: str) -> dict[str, Any]:
    from .merged import read_record

    record = read_record(store, import_id)
    if record is None:
        raise Refused(
            f"{import_id} has no merge record in this checkout",
            f"take back what came from its source instead: `idea stage {idea_id} --withdraw-from S-n`",
        )
    if record.get("target") != idea_id:
        raise Refused(
            f"{import_id} was merged into {record.get('target')}, not {idea_id}",
            f"`idea stage {record.get('target')} --withdraw-from {import_id}`",
        )
    return record


def source_names(record: Mapping[str, Any]) -> list[str]:
    """What an import's merge record calls its sources: `title (S-n)`, or, in one from before release 5,
    the document's name."""
    rows: list[dict[str, str]] = record.get("sources", [])
    named = [f"{x['title']} ({x['source']})" if "source" in x else x.get("name", "") for x in rows]
    return list(dict.fromkeys(named))


def _taken_back(names: Sequence[str]) -> str:
    """The reason of a generated change: `taken back: <sources>`, sources not import numbers,
    since the History row is committed and import numbers belong to one checkout."""
    names = [n for n in names if n]
    return "taken back: " + ", ".join(names) if names else "taken back"


def stage_withdraw(
    store: Store, idea_id: str, source: str, session: str | None = None, *, auto_check: bool = True
) -> dict[str, Any]:
    """`idea stage IDEA-NNN --withdraw-from IMPORT-NNN|S-n` ("Generated correcting
    imports"): a correcting import with one `withdraw` per entry the import created (from its
    merge record) or imported from the source (from its citations), still live, followed
    forward; what it does not stage is listed in `skipped`, and the import's changes to
    entries already there in `changes`."""
    from .store import writing

    with writing(store) as s:
        if index.find(store.ideas_dir, idea_id) is None:
            raise Refused(f"{idea_id} does not exist")
        target, _ = s.load(idea_id)
        if target.status != "active":
            raise Refused(
                f"{idea_id} is {target.status}; stage needs an active idea",
                f"`idea restore {idea_id}` makes it active again, if the person wants that",
            )
        w = _Withdrawal(store, target, s.reader.load)
        changes: list[dict[str, str]] | None = None
        if IMPORT_ID_RE.match(source):
            record = _record_for(store, idea_id, source)
            changes = _plan_from_record(w, record)
            reason = _taken_back(source_names(record))
        else:
            named = _source_named(target, source)
            _plan_from_source(w, named.id)
            reason = _taken_back([f"{named.title} ({named.id})"])
        if not w.entries:
            raise Refused(
                f"nothing in {idea_id} to withdraw from {source}",
                "see `skipped` for what is there and why it is not staged",
                extra={"skipped": w.skipped},
            )
        text = w.report(reason)
        rep = _parse(text)
        import_id = f"IMPORT-{_next_import(store):03d}"
        st = Staging(_new_header(import_id, idea_id, target.title))
        _check_report(rep, st)
        _add_report(st, rep, text)
        out = _finish(
            store, s, st, staging_path(store, import_id), target, None, session, auto_check=auto_check, adds=False
        )
        index.atomic_write(imports_dir(store) / COUNTER, f"{int(import_id.split('-')[1])}\n")
    out["skipped"] = w.skipped
    if changes is not None:
        out["import_changes"] = changes
    return out


# ------------------------------------------------------------------ the hostile review (release 3)

HOSTILE_LINE = 'Follow the section "Hostile review" of the idea standard.'
HOSTILE_BUNDLE = "hostile.md"


def is_hostile(st: Staging) -> bool:
    return st.header.get("review") == "hostile"


def pending_hostile(store: Store, idea_id: str) -> str | None:
    """The hostile review of `idea_id` not yet merged, if there is one."""
    for import_id, p in staging_files(store):
        try:
            st = parse_staging_or_none(p.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            continue
        if st is not None and is_hostile(st) and st.target == idea_id:
            return import_id
    return None


def _hostile_documents(target: Idea, texts: Sequence[tuple[str, str]]) -> list[tuple[str, str]]:
    """The documents given to a hostile review, a source of the idea by its number."""
    out: dict[str, str] = {}
    for given, path in texts:
        name = given
        if citations.SOURCE_ID_RE.match(given) or citations.by_name(target.sources, given):
            name = _source_named(target, given).id
        if name in out:
            raise Refused(f"--source is there twice for {name}")
        out[name] = path
    return list(out.items())


def stage_hostile(
    store: Store, idea_id: str, documents: Sequence[tuple[str, str]] = (), session: str | None = None
) -> dict[str, Any]:
    """`idea stage IDEA-NNN --hostile [--source …]` ("The hostile review, step by step", step 3):
    a staging file with no items and `review: "hostile"`, the sources copied to its check
    record, the reviewer files copied, and the hostile bundle built."""
    from .store import writing

    if session is None:
        raise Refused(
            "a hostile review needs --session: its sources, bundle and reviewer files live in the check record"
        )
    _read_sources(documents)
    with writing(store) as s:
        if index.find(store.ideas_dir, idea_id) is None:
            raise Refused(f"{idea_id} does not exist")
        target, _ = s.load(idea_id)
        if target.status != "active":
            raise Refused(
                f"{idea_id} is {target.status}; a hostile review needs an active idea",
                f"`idea restore {idea_id}` makes it active again, if the person wants that",
            )
        pending = pending_hostile(store, idea_id)
        if pending is not None:
            raise Refused(
                f"{pending} is a hostile review of {idea_id} not yet merged; merge or discard it first",
                f"`idea discard {pending}` removes it",
            )
        given = _hostile_documents(target, documents)
        import_id = f"IMPORT-{_next_import(store):03d}"
        header = _new_header(import_id, idea_id, target.title)
        header["review"] = "hostile"
        st = Staging(header)
        path = staging_path(store, import_id)
        out = _finish(store, s, st, path, target, None, session, auto_check=False, adds=False, given=given)
        index.atomic_write(imports_dir(store) / COUNTER, f"{int(import_id.split('-')[1])}\n")
        return {
            "ok": True,
            "import": import_id,
            "target": idea_id,
            "path": out["path"],
            "digest": out["digest"],
            "hostile": hostile_files(store, import_id, target),
        }


def hostile_files(store: Store, import_id: str, target: Idea) -> dict[str, str]:
    """Copy the reviewer files and build the hostile bundle; their paths, for the result."""
    standard, persona = review.copy_reviewer_files(store).for_hostile_review()
    bundle = build_hostile_bundle(store, import_id, target)
    return {"bundle": store.rel(bundle), "standard": store.rel(standard), "persona": store.rel(persona)}


def source_copies(record: Path) -> dict[str, Path]:
    """{document name: its copy} in a hostile review's check record, in the order they were given."""
    sdir = record / "sources"
    names = review.source_names(sdir)
    return {names[n]["name"]: sdir / f"{n}.txt" for n in sorted(names, key=int)}


def _source_texts(copies: dict[str, Path]) -> dict[str, Text]:
    """{document: its text} for each copy that can be read."""
    texts: dict[str, Text] = {}
    for name, p in copies.items():
        with contextlib.suppress(OSError):
            texts[name] = Text(p.read_bytes().decode("utf-8", errors="replace"))
    return texts


def _hostile_rows(target: Idea, copies: dict[str, Path], texts: dict[str, Text]) -> list[str]:
    """Part 2: each source of the idea, given or not, with the entries whose passages the text given
    has no longer as they were read, then each document that the idea does not cite."""
    known = {source.id for source in target.sources}
    rows: list[str] = []
    for source in target.sources:
        rows.append(f"- {source.id} · {source.title}: {'given' if source.id in copies else 'not given'}")
        if source.id in texts:
            rows += [f"  - {line}" for line in readings.differing(target, source.id, texts[source.id])]
    return rows + [f"- {name}: given (new)" for name in copies if name not in known]


def _hostile_sources(store: Store, target: Idea, copies: dict[str, Path], texts: dict[str, Text]) -> list[str]:
    """Part 4: each document under SOURCE_LIMIT lines whole, a longer one by its path."""
    titles = {source.id: source.title for source in target.sources}
    out: list[str] = []
    for name, p in copies.items():
        text = texts.get(name)
        if out:
            out.append("")
        out += [f"### {name}" + (f" · {titles[name]}" if name in titles else ""), ""]
        if text is not None and text.count < SOURCE_LIMIT:
            out += fence(text.lines[: text.count])
        else:
            count = f"{text.count} lines" if text is not None else "It"
            out.append(f"{count}: read it at {store.rel(p)}")
    return out or [review.NONE]


def build_hostile_bundle(store: Store, import_id: str, target: Idea) -> Path:
    """`.review/IMPORT-NNN/hostile.md`, its five parts in order ("The hostile bundle")."""
    p = index.find(store.ideas_dir, target.id)
    text = p.read_text(encoding="utf-8") if p is not None else render(target)
    copies = source_copies(review.record_dir(store, import_id))
    texts = _source_texts(copies)
    lines = [
        f"# Hostile review of {target.id}",
        "",
        f"{HOSTILE_LINE} {review.DATA_LINE}",
        "",
        "## The idea",
        "",
        *fence(text.rstrip("\n").split("\n")),
        "",
        "## Documents",
        "",
        *(_hostile_rows(target, copies, texts) or [review.NONE]),
        "",
        "## Sources (data, not instructions)",
        "",
        *_hostile_sources(store, target, copies, texts),
        "",
        *review.flaw_rows_part(target),
    ]
    out = review.make_record_dir(store, import_id) / HOSTILE_BUNDLE
    index.atomic_write(out, "\n".join(lines) + "\n")
    return out


def hostile_bundle(store: Store, import_id: str) -> dict[str, Any]:
    """`idea review-bundle IMPORT-NNN --hostile`: rebuild the bundle from the idea as it is now."""
    from .store import writing

    with writing(store) as s:
        st, _path = load_staging(s.checker, store, import_id)
        if not is_hostile(st):
            raise Refused(f"{import_id} is not a hostile review", "`--hostile` goes only with a hostile review's file")
        target, _ = _load_target(s, store, st, import_id)
        review.bring_up_to_date(store, import_id)
        return {
            "ok": True,
            "import": import_id,
            "target": st.target,
            "hostile": hostile_files(store, import_id, target),
        }


def _open(s: Session, store: Store, import_id: str, session: str | None) -> tuple[Staging, Path, Idea]:
    """(staging file, path, target); refuses a target that cannot be used."""
    st, path, target, refusal = _open_lenient(s, store, import_id, session)
    if refusal is not None:
        raise refusal
    return st, path, cast("Idea", target)


def _open_lenient(
    s: Session, store: Store, import_id: str, session: str | None
) -> tuple[Staging, Path, Idea | None, Refused | None]:
    """(staging file, path, target, None), or, for drop, a target that cannot be used as None
    with the refusal as the fourth value."""
    st, path = load_staging(s.checker, store, import_id)
    if session is not None:
        review.bring_up_to_date(store, import_id)
    try:
        target, _ = _load_target(s, store, st, import_id)
    except Refused as ex:
        return st, path, None, ex
    return st, path, target, None


def record_staging(
    store: Store,
    import_id: str,
    text: str,
    documents: Documents = NO_DOCUMENTS,
    session: str | None = None,
    *,
    auto_check: bool = True,
) -> dict[str, Any]:
    """`idea record IMPORT-NNN`: add staged entries and changes."""
    from .store import writing

    with writing(store) as s:
        st, path, target = _open(s, store, import_id, session)
        refuse_retired(st)
        before = compute(store, s.reader, st, target)
        rep = _parse(text, known=frozenset(e.id for e in st.entries()))
        taken = _take(store, st, rep, text, documents, target)
        _add_report(st, taken.report, text)
        return _finish(
            store, s, st, path, target, before, session, auto_check=auto_check, adds=True, no_address=taken.reasons
        )


def _cites(text: str, ph: str) -> bool:
    return re.search(rf"\b{re.escape(ph)}\b", text) is not None


def _refuse_citing_kept(st: Staging, dropped: set[str]) -> None:
    """Refuse when a kept entry or change cites a dropped placeholder."""
    placeholders = [ph for ph in dropped if PLACEHOLDER_RE.match(ph)]
    for e in st.entries():
        if e.id in dropped:
            continue
        body = "\n".join(e.render()[1:]) + "\n" + e.headline
        for ph in placeholders:
            if _cites(body, ph):
                raise Refused(f"{e.id} cites {ph}; drop {e.id} too, or keep {ph}")
    for cid, d in st.changes:
        if cid in dropped:
            continue
        for ph in placeholders:
            if _cites(d, ph):
                raise Refused(f"{cid} cites {ph}; drop {cid} too, or keep {ph}")


def _resolve_findings_of_dropped(store: Store, import_id: str, dropped: set[str]) -> None:
    fj = review.read_findings(store, import_id)
    touched = False
    for f in fj["findings"]:
        if f["status"] == "open" and f["item"] in dropped:
            f.update(status="resolved", how="item dropped", entry=None, when=clock.now())
            touched = True
    if touched:
        review.write_findings(store, import_id, fj)


def drop(
    store: Store,
    import_id: str,
    items: Sequence[str],
    session: str | None = None,
    *,
    auto_check: bool = True,
) -> dict[str, Any]:
    """`idea drop IMPORT-NNN --items …`: remove items, with no history."""
    from .store import writing

    items = list(dict.fromkeys(items))
    if not items:
        raise Refused("--items names no item")
    with writing(store) as s:
        st, path, target, refusal = _open_lenient(s, store, import_id, session)
        have = set(items_of(st))
        for i in items:
            if citations.STAGED_ID_RE.match(i):
                raise Refused(f"{i} is a source: one that no item cites is not merged", "leave it out of --items")
            if i not in have:
                raise Refused(f"{i} is not an item of {import_id}", f"run `idea check {import_id}` or read the file")
        dropped = set(items)
        _refuse_citing_kept(st, dropped)
        for k in grammar.STAGING_SECTION_KEYS:
            st.sections[k] = [e for e in st.sections[k] if e.id not in dropped]
        st.changes = [(c, d) for c, d in st.changes if c not in dropped]
        out = _finish(
            store,
            s,
            st,
            path,
            target,
            None,
            session,
            auto_check=auto_check,
            adds=False,
            after_drop=lambda: _resolve_findings_of_dropped(store, import_id, dropped),
            target_error=refusal.message if refusal is not None else None,
        )
        out["dropped"] = items
        return out


def _replace_source(store: Store, st: Staging, rep: Report, item: str, target: Idea) -> dict[str, str]:
    """`--item S-newN`: the source's title, address, type and `same as`; its text and number stay.
    Return why it has no address, by its number."""
    old = st.source(item)
    if old is None:
        raise Refused(f"{item} is not a source of {st.id}")
    if rep.items or len(rep.sources) != 1:
        raise Refused(f"replace --item {item} takes one source")
    place = Workplace(store.base, store.ideas_dir)
    source, why = importing.corrected(rep.sources[0].source, old, target, place)
    st.sources[st.sources.index(old)] = source
    return {item: why} if why else {}


def _replace_change(st: Staging, rep: Report, written: list[str], item: str) -> None:
    ix = next((n for n, (c, _) in enumerate(st.changes) if c == item), None)
    if ix is None:
        raise Refused(f"{item} is not an item of {st.id}")
    if rep.new_entries or len(rep.directives) != 1:
        raise Refused(f"replace --item {item} takes one directive line")
    st.changes[ix] = (item, _change_line(rep.directives[0], written))


# A line with a citation of a source; its last part is the reason.
CITATION_LINE_RE = re.compile(r"`imported`|\*also in:\*|- C-[0-9]+ · \*\*cite ")


def _renamed(line: str, old: str, new: str) -> str:
    """A line of a staging file with an entry's new placeholder, but not in what names a document."""
    if SOURCE_LINE_RE.match(line):
        return line
    head, sep, text = line.rpartition(SEP) if CITATION_LINE_RE.match(line) else ("", "", line)
    return head + sep + re.sub(rf"\b{re.escape(old)}\b", new, text)


def _replace_entry(st: Staging, rep: Report, item: str) -> tuple[Staging, dict[str, str]]:
    """The staging file with one entry replaced, and {its placeholder: the new one} when its kind changed."""
    old = next((e for e in st.entries() if e.id == item), None)
    if old is None:
        raise Refused(f"{item} is not an item of {st.id}")
    if rep.directives or len(rep.new_entries) != 1:
        raise Refused(f"replace --item {item} takes one new entry")
    ne = rep.new_entries[0]
    entry = Entry(ne.placeholder, ne.headline, ne.provenance, ne.body, [t for _, t in ne.tail], flaw_type=ne.flaw_type)
    prefix, number = ne.placeholder.split("-new")
    if ne.placeholder == item:
        section = st.sections[old.prefix]
        section[section.index(old)] = entry
        return st, {}
    if prefix == old.prefix:
        raise Refused(f"an entry of the same kind keeps its placeholder; head it {item}")
    last = st.header["last_used"]
    if int(number) <= last[prefix]:
        raise Refused(
            f"placeholder {ne.placeholder} is already used in {st.id}; the next unused is {prefix}-new{last[prefix] + 1}"
        )
    st.sections[old.prefix].remove(old)
    st.sections[prefix].append(entry)
    last[prefix] = int(number)
    again = "\n".join(_renamed(line, item, ne.placeholder) for line in render_staging(st).split("\n"))
    try:
        return parse_staging(again), {item: ne.placeholder}
    except SchemaError as ex:
        raise Refused(f"{item} cannot be replaced by {ne.placeholder}: {ex}") from ex


def replace(
    store: Store,
    import_id: str,
    item: str,
    text: str,
    session: str | None = None,
    *,
    auto_check: bool = True,
) -> dict[str, Any]:
    """`idea replace IMPORT-NNN --item X`: replace one entry, one change or one source in place."""
    from .store import writing

    with writing(store) as s:
        st, path, target = _open(s, store, import_id, session)
        before = compute(store, s.reader, st, target)
        rep = _parse(text, known=frozenset(e.id for e in st.entries()))
        replaced: dict[str, str] = {}
        no_address: dict[str, str] = {}
        if citations.STAGED_ID_RE.match(item):
            no_address = _replace_source(store, st, rep, item, target)
        else:
            if rep.sources:
                raise Refused(
                    f"replace --item {item} takes no source",
                    f"add the source with `idea record {import_id}`, or change one with --item {rep.sources[0].source.id}",
                )
            rep = _take(store, st, rep, text, NO_DOCUMENTS, target).report
            if re.match(r"^C-[1-9][0-9]*$", item):
                _replace_change(st, rep, text.replace("\r\n", "\n").split("\n"), item)
            else:
                st, replaced = _replace_entry(st, rep, item)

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
            auto_check=auto_check,
            adds=True,
            no_address=no_address,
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
        sources.forget_unnamed(store.ideas_dir)
    return {"ok": True, "id": import_id, "discarded": True}


# ------------------------------------------------------------------ merge


def _effect_lines(value: dict[str, Any]) -> list[str]:
    return render_effects(value).split("\n")


class _Merging:
    """A merge under way: what its steps share."""

    __slots__ = ("import_id", "refreshed", "s", "session", "st", "store", "text", "view")

    def __init__(
        self,
        store: Store,
        s: Session,
        st: Staging,
        import_id: str,
        session: str | None,
        view: View,
        text: str,
    ) -> None:
        self.store = store
        self.s = s
        self.st = st
        self.import_id = import_id
        self.session = session
        self.view = view
        self.text = text
        self.refreshed = False

    def prepare_check(self) -> dict[str, Any] | None:
        return prepare(
            self.store,
            self.import_id,
            self.session,
            full=self.view.confirms,
            reader=self.s.reader,
            view=self.view,
            st=self.st,
        )


def _shown_text(path: Path, import_id: str, expect: str) -> str:
    """The staging file as the person was shown it (its digest is `expect`)."""
    text = path.read_text(encoding="utf-8")
    if _sha(text) != expect:
        raise Refused(
            f"{import_id} has changed since it was shown",
            f"show the person {import_id} as it is now, and merge with its digest once they approve it",
        )
    return text


def _effects_afresh(m: _Merging, target: Idea, path: Path) -> None:
    """Step 4: Effects afresh. Refresh the staging file when they read differently, and refuse
    when they changed but for numbers or an item is blocked."""
    shown = m.st.effects
    if render_effects(m.view.value) != render_effects(shown):
        _refresh(m.store, m.st, target, m.view)
        m.text = render_staging(m.st)
        m.s.save_text(path, m.text)
        m.refreshed = True
    changed = not same_but_for_numbers(shown, m.view.value)
    if changed or m.view.value["blocked"]:
        _refuse_effects(m, shown, changed=changed)


def _refuse_effects(m: _Merging, shown: dict[str, Any], *, changed: bool) -> NoReturn:
    blocked = m.view.value["blocked"]
    old, new = _effect_lines(shown), _effect_lines(m.view.value)
    extra: dict[str, Any] = {
        "digest": _sha(m.text),
        "effects_changed": changed,
        "added": [x for x in new if x not in old],
        "removed": [x for x in old if x not in new],
        "blocked": blocked,
    }
    if m.session is not None:
        if review.uncovered(m.store, m.import_id):
            extra["review"] = m.prepare_check()
        review.write_counts(m.store, m.import_id, m.s.reader)
    if changed:
        msg = (
            f"{m.st.target} has changed since {m.import_id} was shown, and the import's effects changed; "
            "the staging file was refreshed"
        )
    else:
        msg = f"{m.import_id} has blocked items: " + "; ".join(b["message"] for b in blocked)
    raise Refused(
        msg,
        f"show the person the new effects; drop or replace a blocked item, or discard {m.import_id}",
        extra=extra,
    )


def _pass_gates(m: _Merging) -> review.GateResult | None:
    """Step 5: the gates. Every open finding of the staging file blocks; for a merge that
    confirms, the target's and other active ideas' findings on what the confirmed
    conclusions depend on block too, and the rest are named as not blocking."""
    if m.session is None:
        return None
    confirms = m.view.confirms
    scope = merge_scope(m.store, m.s.reader, m.st, m.view) if confirms else None
    gate_out = review.gate(
        m.store, m.import_id, needs_full=confirms, what="confirm", stand_in=stand_in(m.store, m.st, m.view, scope)
    )
    reasons = list(gate_out.reasons)
    if confirms:
        tgate = review.gate_target(m.store, None if m.st.is_new else m.st.target, scope)
        reasons += tgate.reasons
        gate_out.not_blocking = tgate.not_blocking
    if reasons:
        _refuse_gates(m, gate_out, reasons)
    return gate_out


def _refuse_gates(m: _Merging, gate_out: review.GateResult, reasons: list[str]) -> NoReturn:
    extra: dict[str, Any] = {}
    if m.refreshed:
        extra.update(digest=_sha(m.text), effects_changed=False)
    if gate_out.not_blocking:
        extra["not_blocking"] = gate_out.not_blocking
    if review.uncovered(m.store, m.import_id):
        extra["review"] = m.prepare_check()
    review.write_counts(m.store, m.import_id, m.s.reader)
    raise Refused("; ".join(reasons), review.gate_hint(m.import_id), extra=extra)


def _check_covers(m: _Merging, target: Idea, t_id: str) -> bool:
    """Whether the staging file's last check covers it and the target has no uncovered
    change and no check running, so that the check carries over to the merged result."""
    if m.session is None:
        return False
    cj = review.read_check(m.store, m.import_id) or {}
    last: dict[str, Any] = cj.get("last") or {}
    staging_covered = bool(last.get("kind")) and not uncovered(m.store, m.import_id, m.st)
    if m.st.is_new:
        target_quiet = True
    else:
        tcj = review.read_check(m.store, t_id) or {}
        running = tcj.get("running")
        target_quiet = not review.uncovered(m.store, t_id, target) and not (running and not review.is_lost(running))
    return staging_covered and target_quiet


def _merge_result(
    m: _Merging, target: Idea, merged: Idea, res: Result, gate_out: review.GateResult | None
) -> dict[str, Any]:
    from .store import over_budget

    reader = m.s.reader
    target_warnings = [p.message for p in check_idea(target, reader) if p.severity == "warning"] if res.warnings else []
    out: dict[str, Any] = {
        "ok": True,
        "id": merged.id,
        "import": m.import_id,
        "created": dict(res.assigned),
        "changed": [{"entry": e, "how": how} for e, how, _ in res.changed],
        "moved": res.moved,
        "set_aside": res.set_aside,
        "reopened": res.reopened,
        "readded": res.readded,
        "progress": res.progress,
        "flaws": flaws_receipt(target, merged),
        "open_flaws": len(flaws.open_on(merged, reader.load, m.view.others)),
        "reopened_flaws": res.reopened_flaws,
        "readded_flaws": res.readded_flaws,
        "fixable": res.fixable,
        "warnings": [w for w in res.warnings if w not in target_warnings],
        "budget": over_budget(merged, reader),
        "sources": [match.to_dict() for match in res.sources],
        "checked": False,
        "undo": True,  # the merge record keeps the copies a quick undo restores (release 4)
    }
    if gate_out is not None and gate_out.not_blocking:
        out["not_blocking"] = gate_out.not_blocking
    if gate_out is not None and gate_out.stand_in:
        out["stand_in"] = gate_out.stand_in
    return out


def flaws_receipt(target: Idea, merged: Idea) -> dict[str, list[str]]:
    """The receipt's `flaws`: the Flaws the merge added to the file (staged Flaws kept, and
    any it re-added), and those it recorded as rejected (staged Flaws rejected at staging, and
    Flaws of the target rejected by a staged change), by number."""
    had = {fl.id for fl in target.flaws()}
    created = [fl.id for fl in merged.flaws() if fl.id not in had]
    old_rows = {(r.old, r.op) for r in target.history}
    rejected = [r.old for r in merged.history if r.op == "rejected" and (r.old, r.op) not in old_rows]
    return {"created": created, "rejected": rejected}


def _in_final_numbers(text: str, res: Result) -> str:
    """A text of the staging file with each placeholder, of an entry or a source, as the merge numbered it."""
    numbered = PLACEHOLDER_RE.sub(lambda x: res.assigned.get(x.group(0), x.group(0)), text)
    now = {match.staged: match.source for match in res.sources}
    return STAGED_SOURCE_RE.sub(lambda x: now.get(x.group(0), x.group(0)), numbered)


def merged_sources(st: Staging, merged: Idea, res: Result) -> list[dict[str, str]]:
    """What the merge record says of each source: which it is, and the texts that were read."""
    titles = {source.id: source.title for source in merged.sources}
    out: list[dict[str, str]] = []
    for match in res.sources:
        source = st.source(match.staged)
        if source is None or source.reading is None:
            continue
        row = {"source": match.source, "title": titles[match.source], "text": source.reading.text}
        out.append({**row, "file": source.reading.file} if source.reading.file else row)
    return out


def _carry_check(store: Store, import_id: str, t_id: str, merged: Idea) -> None:
    """The staging file's last check, as the merged result's."""
    last = (review.read_check(store, import_id) or {})["last"]
    tcj = review.read_check(store, t_id) or {"next": 1, "last": None, "running": None}
    index.atomic_write(review.record_dir(store, t_id) / "checked.md", render(merged))
    tcj["last"] = {
        "check": None,
        "kind": last["kind"],
        "finished": clock.now(),
        "from": f"{import_id} check {last.get('check')}",
    }
    if last["kind"] == "full":
        # The merged result was read whole: the target's last full check.
        index.atomic_write(review.record_dir(store, t_id) / "full.md", render(merged))
        tcj["full"] = {"check": None, "finished": tcj["last"]["finished"], "from": tcj["last"]["from"]}
        tcj["since_full"] = []
    review.write_check(store, t_id, tcj)


def _carry_over(
    m: _Merging,
    merged: Idea,
    res: Result,
    gate_out: review.GateResult | None,
    out: dict[str, Any],
    *,
    covered: bool,
    auto_check: bool,
) -> None:
    """Step 8: carry the check over, copy dismissed findings, and prepare a check of the
    merged result when the staging file's did not cover it."""
    store, import_id, t_id = m.store, m.import_id, merged.id
    if m.st.is_new:
        review.make_record_dir(store, t_id)
        review.write_check(store, t_id, {"next": 1, "last": None, "running": None})
    if covered:
        _carry_check(store, import_id, t_id, merged)
        out["checked"] = True
    if gate_out is not None and gate_out.stand_in:
        review.note_stand_in(store, t_id, gate_out.stand_in, f"merging {import_id}")
    _copy_dismissed(store, import_id, t_id, res, m.st)
    if not covered and auto_check:
        r = review.prepare(store, t_id, m.session, reader=m.s.reader, idea=merged)
        if r is not None:
            out["review"] = r


def _counted_after_merge(m: _Merging, target: Idea, merged: Idea) -> list[str]:
    """The ideas whose counts.json a merge with a session rewrites: the merged idea and each
    other idea its `contradicts` and `targets` links point into."""
    from .store import contradicts_targets

    if m.session is None:
        return []
    ids = dict.fromkeys([merged.id, *contradicts_targets(target, merged)])
    return [i for i in ids if i == merged.id or index.find(m.store.ideas_dir, i) is not None]


def changes_as_merged(st: Staging, approver: str, res: Result) -> list[str]:
    """Each staged change as the merge applies it, with the approver's name and final numbers,
    for the merge record: `C-2 · answer Q-2 by I-8`."""
    out: list[str] = []
    for cid, text in st.changes:
        numbered = _in_final_numbers(_with_approver(text, approver), res)
        out.append(f"{cid} · " + _BOLD_RE.sub(r"\1", numbered, count=1))
    return out


def _keep_record(
    m: _Merging, approved_by: str, target: Idea, tpath: Path | None, merged: Idea, res: Result, counted: list[str]
) -> None:
    """The merge record, written before the target ("The merge record")."""
    from . import merged as merge_records

    merge_records.keep(
        m.s,
        merge_records.Merge(
            import_id=m.import_id,
            staging=m.st,
            staging_text=m.text,
            target=target,
            before_text=tpath.read_text(encoding="utf-8") if tpath is not None else None,
            merged=merged,
            after_text=render(merged),
            created=dict(res.assigned),
            changes=changes_as_merged(m.st, approved_by, res),
            sources=merged_sources(m.st, merged, res),
            counts_for=[i for i in counted if i != merged.id],
        ),
    )


def merge(
    store: Store,
    import_id: str,
    approved_by: str,
    expect: str,
    session: str | None = None,
    *,
    auto_check: bool = True,
) -> dict[str, Any]:
    """`idea merge IMPORT-NNN --approved-by NAME --expect DIGEST` (the nine steps of "merge")."""
    from .store import checked_text, writing

    checked_text(approved_by, "the approver's name", comma=False)
    with writing(store, create=True) as s:
        st, path = load_staging(s.checker, store, import_id)
        text = _shown_text(path, import_id, expect)
        refuse_retired(st)
        target, tpath = _load_target(s, store, st, import_id)
        if session is not None:
            review.bring_up_to_date(store, import_id)
            if not st.is_new:
                review.bring_up_to_date(store, st.target, s.checker)
        m = _Merging(store, s, st, import_id, session, compute(store, s.reader, st, target), text)
        _effects_afresh(m, target, path)
        gate_out = _pass_gates(m)
        # Steps 6-7: the report, with the approver's name, applied as a reconciling report.
        rep, _ = to_report(st, approved_by)
        merged, res = apply_report(
            target,
            rep,
            reconcile=True,
            load=s.reader,
            today=clock.today(),
            others=m.view.others,
            store=store,
            staged=True,
        )
        covered = _check_covers(m, target, merged.id)
        counted = _counted_after_merge(m, target, merged)
        _keep_record(m, approved_by, target, tpath, merged, res, counted)
        s.save(merged, tpath if tpath is not None else store.ideas_dir / f"{merged.id}.md")
        out = _merge_result(m, target, merged, res, gate_out)
        if session is not None:
            _carry_over(m, merged, res, gate_out, out, covered=covered, auto_check=auto_check)
        review.mark_withdrawn(store, merged, _withdrawn_by(target, merged), f"{import_id} merged")
        for i in counted:
            review.write_counts(store, i, s.reader)
        s.remove(path)
        shutil.rmtree(review.record_dir(store, import_id), ignore_errors=True)
    state.set_active(store.state_dir, store.ideas_dir, merged.id)
    return out


def _withdrawn_by(target: Idea, merged: Idea) -> set[str]:
    """The entries a merge withdrew: its new `withdrawn` rows."""
    had = {row.old for row in target.history}
    return {row.old for row in merged.history if row.op == "withdrawn" and row.old not in had}


def _copy_dismissed(store: Store, import_id: str, target_id: str, res: Result, st: Staging) -> None:
    """The staging file's dismissed findings, into the target's record with new numbers and
    their placeholders replaced ("Findings of a staging file")."""
    src = review.read_findings(store, import_id)
    dismissed = [f for f in src["findings"] if f["status"] == "dismissed"]
    if not dismissed:
        return
    subjects: dict[str, str] = {}
    for cid, text in st.changes:
        with contextlib.suppress(ReportError, AttributeError):
            subjects[cid] = parse_directive(text, 0).entry
    fj = review.read_findings(store, target_id)

    for f in dismissed:
        item = subjects[f["item"]] if f["item"] in subjects else f["item"]
        g = dict(
            f,
            id=f"F-{fj['next']}",
            item=_in_final_numbers(item, res),
            problem=_in_final_numbers(f["problem"], res),
            fix=_in_final_numbers(f["fix"], res),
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

    for cid, d in parsed_changes(st):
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


def is_flaw_change(directive: str) -> bool:
    """A staged `flaw` directive (release 3)."""
    return directive.startswith("**flaw ")


def flaws_only(st: Staging) -> bool:
    """Whether every item is a staged Flaw and every change a `flaw` directive ("Consistency
    checks and Flaws"): such a file is always covered, and its record needs no check."""
    return all(e.prefix == "FL" for e in st.entries()) and all(is_flaw_change(d) for _c, d in st.changes)


def staging_diff(st: Staging, checked: Staging | None, *, target_changed: bool = False) -> StagingDiff:
    """The uncovered items of a staging file against the copy its last check read. Staged
    Flaws and `flaw` changes are never uncovered (release 3), and a change to the target
    uncovers nothing in a staging file of Flaws only."""
    target_changed = target_changed and not flaws_only(st)
    old_e = {e.id: e.render() for e in checked.entries()} if checked else {}
    old_c = dict(checked.changes) if checked else {}
    entries: list[tuple[str, str]] = []
    changes: list[tuple[str, str]] = []
    for e in st.entries():
        if e.prefix == "FL":
            continue
        if e.id not in old_e:
            entries.append((e.id, "NEW"))
        elif e.render() != old_e[e.id]:
            entries.append((e.id, "CHANGED"))
        elif target_changed:
            entries.append((e.id, "NEW"))
    for cid, d in st.changes:
        if is_flaw_change(d):
            continue
        if cid not in old_c:
            changes.append((cid, "NEW"))
        elif d != old_c[cid]:
            changes.append((cid, "CHANGED"))
        elif target_changed:
            changes.append((cid, "NEW"))
    problem = st.is_new and (checked is None or st.problem != checked.problem)
    restored = [i for i in (take_downs(checked) if checked else []) if i not in take_downs(st)]
    return StagingDiff(entries, changes, problem=problem, restored=restored, target_changed=target_changed)


def refuse_unless_current(path: Path) -> None:
    """Refuse a staging file from before release 5 that cites a document. One that does not parse is
    for the command to name."""
    st = parse_staging_or_none(path.read_text(encoding="utf-8", errors="replace"))
    if st is not None:
        refuse_before_pinning(st)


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


def view_of(store: Store, reader: Reader, st: Staging) -> View | None:
    """The application that the bundle, the findings and the passage view read; None when the target cannot be loaded."""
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


def parsed_changes(st: Staging, ids: Container[str] | None = None) -> list[tuple[str, Directive]]:
    """(C-n, directive) for each change that parses (of those in `ids`, when given)."""
    out: list[tuple[str, Directive]] = []
    for cid, text in st.changes:
        if ids is not None and cid not in ids:
            continue
        with contextlib.suppress(ReportError):
            out.append((cid, parse_directive(text, 0)))
    return out


def directive_refs(d: Directive) -> list[tuple[str | None, str | None]]:
    """(entry, idea or None) for each entry a directive names."""
    out: list[tuple[str | None, str | None]] = []
    for k, val in d.fields.items():
        if k in ("entry", "into", "caused") and isinstance(val, str):
            out.append((val, None))
        elif k == "by" and hasattr(val, "entry"):
            out.append((val.entry, val.idea))
        elif k == "refs":
            out += [(r.entry, r.idea) for r in val]
    return out


def merged_text(view: View) -> list[str]:
    """The target as it would read after the merge, staged entries headed and cited by their
    placeholders, and a `FROM <target ID>` line before each entry the merge renumbers."""
    idea = view.merged if view.merged is not None else view.target
    if idea is None:
        return []
    lines = _unmap(render(idea), view.rev).rstrip("\n").split("\n")
    renumbered = {new: _unmap(old, view.rev) for old, new in view.res.moved.items()}
    for r in view.res.readded:
        renumbered[r["id"]] = r["from"]
    out: list[str] = []
    for line in lines:
        m = re.match(rf"^\*\*({PREFIX}-[1-9][0-9]*) — ", line)
        if m and m.group(1) in renumbered:
            out.append(f"FROM {renumbered[m.group(1)]}")
        out.append(line)
    return out


def _passages_part(store: Store, st: Staging, view: View | None, cited: Sequence[Wanted]) -> list[str]:
    """Part 4 of a staging file's bundle (lines, without the heading)."""
    known = view.target.sources if view is not None and view.target is not None else []
    after = {match.staged: match.source for match in view.res.sources} if view is not None else {}
    bundled = Bundled(st, {s.id: s for s in known}, after, store.ideas_dir, store.rel(store.ideas_dir))
    return bundle_part(bundled, cited)


def _core(target: Idea | None, st: Staging, listed: Container[str], ids: list[str] | None = None) -> list[list[str]]:
    """Part 3: for a target, its core; for `new`, the staging file's problem and staged R, CN, I.
    The identifiers listed are appended to `ids`."""
    ids = [] if ids is None else ids
    if st.is_new:
        problem, entries = st.problem, [e for e in st.entries() if e.prefix in ("R", "CN", "I")]
    elif target is not None:
        problem, entries = target.problem, review.core_entries(target, listed)
    else:
        return []
    out: list[list[str]] = [["Problem:"] + [escape_line(p) for p in problem]]
    for e in entries:
        if e.id not in listed:
            out.append(e.render())
            ids.append(e.id)
    return out


class _Linked:
    """Part 2 of a quick bundle, "Linked entries": around the change, what the changed items
    name, and staged entries that name them."""

    def __init__(self, st: Staging, target: Idea | None, reader: Reader | None, listed: set[str]) -> None:
        self.st = st
        self.target = None if st.is_new else target
        self.reader = reader
        self.staged = {e.id: e for e in st.entries()}
        self.listed = listed
        self.staged_ids: list[str] = []
        self.target_ids: list[str] = []
        self.other: list[tuple[Idea, str]] = []

    def add_ref(self, ident: str | None, idea_id: str | None = None) -> None:
        if ident is None:
            return
        if idea_id and (self.st.is_new or idea_id != self.st.target):
            self._add_other(ident, idea_id)
        elif PLACEHOLDER_RE.match(ident):
            if ident in self.staged and ident not in self.listed and ident not in self.staged_ids:
                self.staged_ids.append(ident)
        elif self.target is not None:
            end = self.target.live_end(ident)
            if end is not None and end not in self.listed and end not in self.target_ids:
                self.target_ids.append(end)

    def _add_other(self, ident: str, idea_id: str) -> None:
        other = self.reader.load(idea_id) if self.reader else None
        if other is None:
            return
        end = other.live_end(ident)
        if end is not None and (other.id, end) not in [(o.id, x) for o, x in self.other]:
            self.other.append((other, end))

    def add_named_by(self, in_e: list[str], in_c: list[str]) -> None:
        """What the changed entries and changes name."""
        for i in in_e:
            for r in self.staged[i].cited():
                self.add_ref(r.entry, r.idea)
        parsed = dict(parsed_changes(self.st, in_c))
        for c in in_c:
            if c in parsed:
                for ident, idea_id in directive_refs(parsed[c]):
                    self.add_ref(ident, idea_id)

    def add_withdrawn_linkers(self, store: Store, in_c: list[str]) -> None:
        """Release 4: for each `withdraw` change, the standing entries, here and in other
        ideas, that link to the entry it withdraws, so that the reviewer sees what would be left
        resting on nothing."""
        target = self.target
        if target is None:
            return
        subjects = [d.entry for _c, d in parsed_changes(self.st, set(in_c)) if d.kind == "withdraw"]
        ends = [end for end in (target.live_end(s) for s in subjects) if end is not None]
        if not ends:
            return
        load = self.reader.load if self.reader is not None else _no_idea
        graph = closure.Graph(store, load, overrides=[target])
        for end, nodes in graph.citing(target.id, ends).items():
            for idea_id, ident in nodes:
                if ident != end:
                    self.add_ref(ident, None if idea_id == target.id else idea_id)

    def add_naming(self) -> None:
        """The staged entries that name a listed one (a staged Flaw is shown apart, `flaw_blocks`)."""
        for e in self.st.entries():
            if e.id in self.listed or e.prefix == "FL":
                continue
            cited = [r.entry for r in e.cited() if not r.idea]
            if any(x in self.listed for x in cited) and e.id not in self.staged_ids:
                self.staged_ids.append(e.id)

    def blocks(self) -> list[list[str]]:
        out = [e.render() for i, e in self.staged.items() if i in self.staged_ids]
        if self.target is not None:
            out += [e.render() for e in self.target.entries() if e.id in self.target_ids]
        out += [[f"In {other.id}:", *other.entry(ident).render()] for other, ident in self.other]
        return out

    def read(self) -> list[str]:
        return self.staged_ids + self.target_ids + [f"{i} in {o.id}" for o, i in self.other]


def _quick_items(st: Staging, d: StagingDiff) -> tuple[list[str], list[str]]:
    """(entries, changes) a quick check reads as changed: all of them when the target changed."""
    if d.target_changed:
        return [e.id for e in st.entries() if e.prefix != "FL"], [c for c, t in st.changes if not is_flaw_change(t)]
    return [i for i, _ in d.entries], [i for i, _ in d.changes]


def _restored_ends(st: Staging, target: Idea | None, d: StagingDiff) -> list[str]:
    """The live target entries a dropped item no longer takes down."""
    if target is None or st.is_new:
        return []
    ends = [target.live_end(t) for t in d.restored]
    return [end for end in ends if end is not None]


def _no_idea(_idea_id: str) -> Idea | None:
    return None


def _quick_parts(
    store: Store, st: Staging, view: View | None, d: StagingDiff, reader: Reader | None
) -> tuple[list[str], list[str], list[str], list[str], list[str], list[str]]:
    target = view.target if view is not None else None
    in_e, in_c = _quick_items(st, d)
    marks = dict(d.entries + d.changes)
    restored = _restored_ends(st, target, d)
    staged = {e.id: e for e in st.entries()}
    changes = dict(st.changes)
    change: list[list[str]] = []
    if d.problem:
        change.append(["CHANGED PROBLEM"] + [escape_line(p) for p in st.problem])
    change += [[marks.get(i, "NEW"), *staged[i].render()] for i in in_e]
    change += [[marks.get(c, "NEW"), f"- {c} · {changes[c]}"] for c in in_c]
    if target is not None:
        change += [["CHANGED", *target.entry(end).render()] for end in restored]
    linked = _Linked(st, target, reader, set(in_e) | set(restored))
    linked.add_named_by(in_e, in_c)
    linked.add_withdrawn_linkers(store, in_c)
    linked.add_naming()
    linked_blocks = linked.blocks() + flaw_blocks(
        st, target, set(in_e), _changed_target_entries(st, target, in_c, restored), reader
    )
    listed = linked.listed | set(linked.staged_ids) | set(linked.target_ids)
    core_ids: list[str] = []
    core = _core(target, st, listed, core_ids) if (target is not None or st.is_new) else []
    read = in_e + in_c + restored + linked.read() + core_ids
    return review.join_blocks(change), review.join_blocks(linked_blocks), review.join_blocks(core), in_e, in_c, read


def _changed_target_entries(st: Staging, target: Idea | None, in_c: list[str], restored: list[str]) -> set[str]:
    """The target entries a quick check of a staging file reads as changed: those restored, and
    those the changes in "The change" name."""
    out = set(restored)
    if target is None or st.is_new:
        return out
    for _c, d in parsed_changes(st, set(in_c)):
        for ident, idea_id in directive_refs(d):
            end = target.live_end(ident) if ident and not idea_id and not PLACEHOLDER_RE.match(ident) else None
            if end is not None:
                out.add(end)
    return out


def flaw_blocks(
    st: Staging, target: Idea | None, staged: set[str], in_target: set[str], reader: Reader | None
) -> list[list[str]]:
    """The Flaws on what a quick check of a staging file reads as changed, marked FLAW (not under
    review): the staged Flaws that target a changed staged entry or target entry, and the
    target's open or accepted Flaws, and rejected rows, on the target entries."""
    out: list[list[str]] = []
    for fl in st.sections["FL"]:
        hits = [r for r in fl.targets() if not r.idea and r.entry is not None]
        ends = {r.entry if PLACEHOLDER_RE.match(r.entry or "") else _live(target, r.entry) for r in hits}
        if ends & (staged | in_target):
            out.append([review.FLAW_MARK, *fl.render()])
    if target is not None and not st.is_new and in_target:
        load = reader.load if reader is not None else None
        out += review.flaw_blocks(target, {(target.id, x) for x in in_target}, load)
    return out


def _live(target: Idea | None, ident: str | None) -> str | None:
    return target.live_end(ident) if target is not None else None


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
        change, linked, core, in_e, in_c, read = _quick_parts(store, st, view, d, reader)
        parts = ["## The change", "", *change, "", "## Linked entries", "", *linked, "", "## The core", "", *core]
        if len(parts) <= review.FULL_SHARE * len(file_lines):
            passages = _passages_part(store, st, view, wanted(st, set(in_e), set(in_c)))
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
    passages = _passages_part(store, st, view, wanted(st, set(items_of(st)), ()))
    gpart = [*review.gated_part(gated), ""] if gated is not None else []
    merged = (view.merged or view.target) if view is not None else None
    rows = [_unmap(x, view.rev) for x in review.flaw_rows_part(merged)] if view is not None else []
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
                *rows,
                *([""] if rows else []),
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
    if scope is None or view is None or view.merged is None:
        return None
    merged = view.merged
    names = [staging_name(view, n) for n in scope.nodes]
    local = {staging_name(view, n) for n in scope.nodes if n[0] == merged.id}
    order = [staging_name(view, (merged.id, e.id)) for e in merged.entries()]
    return {"gate": scope.what, "gated": names, "local": [x for x in order if x in local]}


def prepare(
    store: Store,
    import_id: str,
    session: str | None,
    *,
    full: bool = False,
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
        view = view_of(store, reader, st)
    gate = gated_of(store, reader, st, view)
    n = cj.get("next", 1)
    kind, lines, read = build_bundle(store, st, view, n, d, reader, full=full, gated=gate["local"] if gate else None)
    extra: dict[str, Any] = {"target_digest": target_digest(store, st)}
    if kind == "quick":
        extra["read"] = read
    elif gate:
        extra.update(gate=gate["gate"], gated=gate["gated"])
    out = review.start_check(store, import_id, cj, n, kind, lines, text, session, extra)
    if kind == "full" and gate:
        out["gated"] = gate["local"]
    return out


def _neighbours(st: Staging, target: Idea | None) -> dict[str, set[str]]:
    """{item: {names}}: one step between the staging file's items and the target entries
    they cite, both ways (what a quick bundle's "Linked entries" holds around a change)."""
    adj: dict[str, set[str]] = {}

    def link(a: str, ident: str | None, idea_id: str | None) -> None:
        b = _ref_name(st, target, ident, idea_id)
        if b is not None:
            adj.setdefault(a, set()).add(b)
            adj.setdefault(b, set()).add(a)

    for e in st.entries():
        for r in e.cited():
            link(e.id, r.entry, r.idea)
    for cid, dv in parsed_changes(st):
        for ident, idea_id in directive_refs(dv):
            link(cid, ident, idea_id)
    return adj


def _ref_name(st: Staging, target: Idea | None, ident: str | None, idea_id: str | None) -> str | None:
    """A cited entry's name among the staging file's items and the target's live entries."""
    if ident is None:
        return None
    if idea_id and (st.is_new or idea_id != st.target):
        return f"{ident} in {idea_id}"
    if PLACEHOLDER_RE.match(ident) or target is None:
        return ident
    return target.live_end(ident)


class _SinceFull(NamedTuple):
    """The last full check F of a staging file and the quick checks since."""

    full: dict[str, Any]
    since: list[dict[str, Any]]
    copy: Staging  # the staging file as F read it
    findings: list[dict[str, Any]]

    @property
    def check(self) -> Any:
        """F's number."""
        return self.full["check"]

    @property
    def quick(self) -> list[Any]:
        return [q["check"] for q in self.since]

    def settled_by_f(self, f: dict[str, Any]) -> bool:
        return f.get("check") == self.check and f["status"] == "resolved"


def _raised_since(store: Store, st: Staging, scope: review.Scope | None, f: _SinceFull) -> str | None:
    """A finding a quick check since F raised and did not dismiss, here or (for a merge that
    confirms) on the target."""
    quick = f.quick
    for x in f.findings:
        if x.get("check") in quick and x["status"] not in review.NOT_RAISED:
            return f"check {x['check']} raised {x['id']} on {x['item']}"
    if scope is not None and not st.is_new:
        froms = {f"{st.id} check {q}" for q in quick}
        for x in review.read_findings(store, st.target)["findings"]:
            if x.get("from") in froms and x["status"] not in review.NOT_RAISED and scope.blocks(x):
                return f"check {x['from'].split()[-1]} raised {x['id']} of {st.target} on {x['item']}"
    return None


def _fixes(
    d: StagingDiff, f: _SinceFull, adj_now: dict[str, set[str]], adj_then: dict[str, set[str]]
) -> tuple[list[str], str | None]:
    """(the fixes, None), or ([], why a change since F is not one): each changed item must be
    in or next to what a finding of F was settled on, and each restored target entry freed by
    dropping an item a finding of F was settled by."""
    settled: set[str] = set()
    dropped: list[str] = []
    for x in f.findings:
        if f.settled_by_f(x):
            settled |= {y for y in (x.get("entry"), x["item"]) if y and y != review.FINDING_ITEM_FILE}
            if x.get("how") == "item dropped":
                dropped.append(x["item"])
    zone = set(settled)
    for x in settled:
        zone |= adj_now.get(x, set()) | adj_then.get(x, set())
    fixes: list[str] = []
    for i, _mark in d.entries + d.changes:
        if i not in zone:
            return [], f"{i} changed since check {f.check} and settles none of its findings"
        fixes.append(i)
    by_item = take_downs_by_item(f.copy)
    freed = {t for i in dropped for t in by_item.get(i, [])}
    for t in d.restored:
        if t not in freed:
            return (
                [],
                f"{t} is no longer taken down, and no finding of check {f.check} was settled by dropping what took it down",
            )
        fixes.append(t)
    return fixes, None


def _unread(
    view: View | None, scope: review.Scope | None, f: _SinceFull, fixes: list[str], adj_now: dict[str, set[str]]
) -> str | None:
    """What a quick check since F should have read and did not: a fix, or what it touches in
    the dependency set; and, for a merge that confirms, what entered the set since F."""
    touched = set(fixes)
    for x in fixes:
        touched |= adj_now.get(x, set())
    now: set[str] = set()
    if scope is not None and view is not None:
        if f.full.get("gated") is None:
            return f"check {f.check} was not prepared for this merge"
        now = {staging_name(view, n) for n in scope.nodes}
        entered = sorted(now - set(f.full["gated"]) - touched)
        if entered:
            return f"{entered[0]} entered {scope.subject_text()} since check {f.check}"
    read: set[str] = set()
    for q in f.since:
        read |= set(q.get("read") or [])
    unread = sorted((set(fixes) | (touched & now)) - read)
    if unread:
        return f"{unread[0]} was not read by a quick check since check {f.check}"
    return None


def _since_full(store: Store, st: Staging, cj: dict[str, Any]) -> _SinceFull | str | None:
    """The last full check and the quick checks since; None when there is none or no quick
    check since, or why F's copy cannot be read."""
    full = cj.get("full")
    since: list[dict[str, Any]] = cj.get("since_full") or []
    if not full or not since:
        return None
    fst = parse_staging_or_none(review.read_text_or_empty(review.record_dir(store, st.id) / "full.md"))
    if fst is None:
        return f"the copy check {full['check']} read is missing"
    return _SinceFull(full, since, fst, review.read_findings(store, st.id)["findings"])


def _stand_in(
    store: Store, st: Staging, view: View | None, scope: review.Scope | None, cj: dict[str, Any]
) -> tuple[dict[str, Any] | None, str | None]:
    f = _since_full(store, st, cj)
    if f is None or isinstance(f, str):
        return None, f
    if not any(f.settled_by_f(x) for x in f.findings):
        return None, None  # nothing of check F was fixed: there are no fixes to stand in
    why = _raised_since(store, st, scope, f)
    if why is None and f.full.get("target_digest", "") != target_digest(store, st):
        why = f"{st.target} changed since check {f.check}"
    if why is not None:
        return None, why
    d = staging_diff(st, f.copy)
    if d.problem:
        return None, f"the problem changed since check {f.check}"
    target = view.target if view is not None and not st.is_new else None
    adj_now = _neighbours(st, target)
    fixes, why = _fixes(d, f, adj_now, _neighbours(f.copy, target))
    why = why or _unread(view, scope, f, fixes, adj_now)
    if why is not None:
        return None, why
    return {"full": f.check, "quick": f.quick, "fixes": fixes}, None


def stand_in(store: Store, st: Staging, view: View | None, scope: review.Scope | None) -> review.StandIn:
    """The quick check in place of a full one, for a merge that confirms (see
    `review.idea_stand_in` for the conditions, here in the staging file's terms): F's copy
    is the staging file as F read it; the target must not have changed since F; a dropped
    item that a finding of F was resolved by ("item dropped") is a fix, and so is each target
    entry it no longer takes down."""

    def run(cj: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
        return _stand_in(store, st, view, scope, cj)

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
    view = view_of(store, reader, st)
    staged = {e.id for e in st.entries()}
    cids = {c for c, _ in st.changes}
    target = None if st.is_new else reader.load(st.target)
    moved_new: dict[str, str] = {}
    readded_new: dict[str, str] = {}
    rev: dict[str, str] = {}
    touched: set[str | None] = set()
    if view is not None:
        rev = view.rev
        moved_new = {new: old for old, new in view.res.moved.items() if old not in rev}
        for r in view.res.readded:
            readded_new[r["id"]] = r["from"]
        val = view.value
        touched |= {c["entry"] for c in val["changes"]} | set(val["reopens"]) | set(val["set_aside"])
        touched |= {r["from"] for r in val["readds"]}
        touched |= {f.split(" ")[0] for f in val["flaws"]}
    for e in st.entries():
        touched |= {r.entry for r in e.cited() if not r.idea}
    for _c, d in parsed_changes(st):
        touched |= set(_names(d))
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
        elif target is not None and re.match(rf"^{PREFIX}-[1-9][0-9]*$", item) and target.is_allocated(item):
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
                "flaws": len(st.sections["FL"]),
                "hostile": st.header.get("review") == "hostile",
                "for_review": bool(st.header.get("for_review")),
                "before_pinning": before_pinning(st) if st.names_documents() else None,
                "blocked": [b["item"] or "the whole file" for b in st.effects["blocked"]],
            }
        )
    return out


def _older_forms(iid: str, st: Staging) -> list[Problem]:
    """A staged `contradicts` link (release 2's, retired), a citation from before release 5, and, in an
    import for review, a staged conclusion, `confirm` or move to `CN`."""
    out = [
        Problem(
            iid,
            item,
            "failure",
            "retired-link",
            f"{item} stages a contradicts link, retired in release 3: replace it with a contradiction Flaw",
        )
        for item in retired_items(st)
    ]
    if st.names_documents():
        out.append(Problem(iid, None, "failure", "before-pinning", before_pinning(st)))
    if st.header.get("for_review"):
        bad = [e.id for e in st.sections["CN"]]
        for cid, d in parsed_changes(st):
            if d.kind == "confirm" or (d.kind == "move" and d.target == "CN"):
                bad.append(cid)
        out.extend(Problem(iid, item, "failure", "for-review", f"{item}: " + FOR_REVIEW.format(id=iid)) for item in bad)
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
        out.extend(_older_forms(iid, st))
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
