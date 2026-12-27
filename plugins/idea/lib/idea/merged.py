"""Merge records and the quick undo (idea-undo-and-reviewers.md, "The merge record" and
"Quick undo").

Every successful merge keeps `.imports/merged/IMPORT-NNN/`: `record.json`, what the merge did,
and `undo/`, the copies a quick undo restores: the idea file just before the merge, the staging
file as the merge read it, and the two check records. The copies go at the next write to the
idea; `record.json` stays until a quick undo of it or `idea undo --forget`.

The merge writes the record folder before the idea, and every writing session starts by
finishing a merge or a quick undo cut short (`recover`), so that neither can leave a staging
file that merges twice or an idea half restored.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import TYPE_CHECKING, Any, NamedTuple, cast

from . import clock, digests, gitutil, index, review, sources, state
from .apply import Refused
from .document import Entry, Idea, Ref, SchemaError, parse
from .staging import (
    directive_refs,
    imports_dir,
    parse_staging_or_none,
    parsed_changes,
    staging_files,
    staging_path,
)

if TYPE_CHECKING:
    from .stagingfile import Staging
    from .store import Session, Store

RECORD = "record.json"
UNDO = "undo"
BEFORE = "before.md"
STAGING = "staging.md"
STAGING_RECORD = "staging-record"
TARGET_RECORD = "target-record"
GOING = ".going-"  # a record folder being deleted is renamed to this first, then removed
FOLDER_RE = re.compile(r"^IMPORT-\d{3,}$")
NO_COPIES = "{import_id} can no longer be quickly undone here"
COMMITTED = (
    "{id} as merged is committed; if it was pushed, teammates may have its new numbers, "
    "and a correcting import is safer"
)
# How a citation names what it cites, for a refusal ("IDEA-006 cites I-8 in IDEA-004 (Q-1 is answered by it)").
CITING = {
    "answered by": "{entry} is answered by it",
    "derived from": "{entry} is derived from it",
    "reopened": "{entry} was reopened by it",
    "set aside": "{entry} was set aside by it",
    "invalidated by": "{entry} was invalidated by it",
    "fixed by": "{entry} is fixed by it",
    "forked to": "{entry} is forked to it",
}

Record = dict[str, Any]


# ------------------------------------------------------------------ the record folders


def merged_dir(store: Store) -> Path:
    return imports_dir(store) / "merged"


def record_folder(store: Store, import_id: str) -> Path:
    return merged_dir(store) / import_id


def folders(store: Store) -> list[tuple[str, Path]]:
    """[(IMPORT-NNN, record folder)] by number."""
    d = merged_dir(store)
    out: list[tuple[str, Path]] = []
    if d.is_dir():
        out = [(p.name, p) for p in d.iterdir() if FOLDER_RE.match(p.name) and p.is_dir()]
    out.sort(key=lambda x: int(x[0].split("-")[1]))
    return out


def record_numbers(store: Store) -> list[int]:
    """The import numbers the record folders hold (for `_next_import`)."""
    return [int(i.split("-")[1]) for i, _ in folders(store)]


def _read(folder: Path) -> Record | None:
    """The record, or None when there is none or it is not as the writer wrote it."""
    value: Any = review.read_json(folder / RECORD)
    return cast("Record", value) if _is_record(value) else None


def _is_record(value: Any) -> bool:
    record = cast("Record", value) if isinstance(value, dict) else {}
    if not {"target", "new", "merged", "sources", "after_sha256"} <= record.keys():
        return False
    rows = record["sources"]
    return isinstance(rows, list) and all(_is_source_row(row) for row in cast("list[Any]", rows))


def _is_source_row(row: Any) -> bool:
    """Release 4's rows name no text."""
    if not isinstance(row, dict):
        return False
    said = cast("Record", row)
    if "text" not in said:
        return True
    # The text's name is that of a file, which `--forget` deletes.
    is_named = all(isinstance(said.get(key), str) for key in ("source", "title", "text"))
    return is_named and sources.COPY_RE.fullmatch(said["text"]) is not None


def unreadable(store: Store) -> list[str]:
    """The imports whose record is there and cannot be read."""
    return [import_id for import_id, folder in folders(store) if (folder / RECORD).exists() and _read(folder) is None]


def read_record(store: Store, import_id: str) -> Record | None:
    """record.json of an import, or None when this checkout keeps none."""
    return _read(record_folder(store, import_id))


def _write_record(folder: Path, record: Record) -> None:
    index.atomic_write(folder / RECORD, json.dumps(record, indent=1, ensure_ascii=False) + "\n")


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _digest_of(store: Store, idea_id: str) -> str | None:
    p = index.find(store.ideas_dir, idea_id)
    return hashlib.sha256(p.read_bytes()).hexdigest() if p is not None else None


def _delete(folder: Path) -> None:
    """Remove a record folder: renamed first, so that one cut short leaves no record behind."""
    going = folder.with_name(f"{GOING}{folder.name}")
    if going.exists():
        shutil.rmtree(going)
    os.replace(folder, going)
    shutil.rmtree(going, ignore_errors=True)


def _copy(source: Path, copy: Path) -> None:
    if source.is_dir():
        shutil.copytree(source, copy)


def _put_back(copy: Path, live: Path) -> None:
    """Make `live` what `copy` holds, or remove it when there is no copy."""
    if live.exists():
        shutil.rmtree(live)
    if copy.is_dir():
        live.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(copy, live)


# ------------------------------------------------------------------ keeping the record at a merge


class Merge(NamedTuple):
    """What a merge is about to write, for its record."""

    import_id: str
    staging: Staging
    staging_text: str  # the staging file as the merge read it
    target: Idea  # as loaded (for a new idea, the empty idea it opens)
    before_text: str | None  # the target file's text as loaded; None for a new idea
    merged: Idea
    after_text: str  # the text the merge is about to write
    created: dict[str, str]  # placeholder: identifier
    changes: list[str]  # each staged change as merged, with final numbers
    sources: list[dict[str, str]]  # each source that was read, with the digests of what was read
    counts_for: list[str]  # the other ideas whose counts.json the merge rewrites


def keep(s: Session, m: Merge) -> None:
    """Write the record folder, copies first and record.json last, just before the merge
    writes the target; the session then knows the record as its own."""
    store = s.store
    folder = record_folder(store, m.import_id)
    if folder.exists():
        _delete(folder)
    undo = folder / UNDO
    undo.mkdir(parents=True)
    if m.before_text is not None:
        index.atomic_write(undo / BEFORE, m.before_text)
    index.atomic_write(undo / STAGING, m.staging_text)
    if not m.staging.is_new:
        _copy(review.record_dir(store, m.merged.id), undo / TARGET_RECORD)
    _copy(review.record_dir(store, m.import_id), undo / STAGING_RECORD)
    _write_record(folder, _record(m))
    s.merge_record = m.import_id


def _record(m: Merge) -> Record:
    return {
        "import": m.import_id,
        "target": m.merged.id,
        "new": m.staging.is_new,
        "merged": clock.now(),
        "sources": m.sources,
        "created": [m.created[e.id] for e in m.staging.entries() if e.id in m.created],
        "changes": m.changes,
        "before_sha256": _sha(m.before_text) if m.before_text is not None else None,
        "after_sha256": _sha(m.after_text),
        "counts_for": m.counts_for,
        "closed_contradictions": closed_contradictions(m.target, m.merged),
    }


def closed_contradictions(target: Idea, merged: Idea) -> list[dict[str, str]]:
    """The contradiction Flaws of the target, naming an entry of another idea, that the merge
    fixed or rejected."""
    rejected_before = {r.old for r in target.history if r.op == "rejected"}
    rejected = {r.old for r in merged.history if r.op == "rejected"} - rejected_before
    out: list[dict[str, str]] = []
    for fl in target.sections["FL"]:
        elsewhere = [r for r in fl.targets() if r.idea and r.idea != target.id]
        if fl.flaw_type != "contradiction" or not elsewhere:
            continue
        now = merged.get(fl.id)
        how = "fixed" if now is not None and now.fixed else "rejected" if fl.id in rejected else None
        if how is not None:
            out.append({"flaw": fl.id, "how": how, "names": str(elsewhere[0])})
    return out


# ------------------------------------------------------------------ writing sessions


def recover(s: Session) -> None:
    """At the start of every writing session: finish a quick undo cut short from its copies,
    finish a merge cut short after it wrote the idea, and drop the record of one cut short
    before."""
    store = s.store
    d = merged_dir(store)
    if not d.is_dir():
        return
    for p in d.iterdir():
        if p.name.startswith(GOING):
            shutil.rmtree(p, ignore_errors=True)
    for import_id, folder in folders(store):
        _recover_one(s, import_id, folder)
    if s.written or s.removed:
        index.write(store.ideas_dir)
        digests.record(store.state_dir, s.written, s.removed)
        s.checker = digests.OutsideChecker(store.state_dir, store.root, store.ideas_dir)


def _recover_one(s: Session, import_id: str, folder: Path) -> None:
    store = s.store
    record = _read(folder)
    if record is None:
        if not (folder / RECORD).exists():
            _delete(folder)  # cut short while the merge wrote its copies: the idea was never written
        return
    if record.get("undoing"):
        restore(s, import_id, record)
        return
    path = staging_path(store, import_id)
    if not path.is_file():
        return
    if _digest_of(store, record["target"]) == record["after_sha256"]:
        # The merge wrote the idea and stopped before its cleanup: it cannot be merged twice.
        s.remove(path)
        shutil.rmtree(review.record_dir(store, import_id), ignore_errors=True)
    else:
        _delete(folder)  # the merge never wrote the idea; the staging file is as it was


def _idea_ids(store: Store, paths: Iterable[Path]) -> set[str]:
    base = Path(store.ideas_dir).resolve()
    return {p.stem for p in paths if index.FILE_RE.match(p.name) and p.resolve().parent in (base, base / ".archive")}


def drop_copies(s: Session) -> None:
    """As a writing session ends: delete the copies of every record whose idea the session
    wrote or removed, except the record it wrote itself."""
    store = s.store
    ids = _idea_ids(store, [*s.written, *s.removed])
    if not ids:
        return
    dropped = False
    for import_id, folder in folders(store):
        if import_id == s.merge_record or not (folder / UNDO).is_dir():
            continue
        record = _read(folder)
        if record is not None and record.get("target") in ids and not record.get("undoing"):
            shutil.rmtree(folder / UNDO, ignore_errors=True)
            dropped = True
    if dropped:
        sources.forget_unnamed(store.ideas_dir)


# ------------------------------------------------------------------ the quick undo


class _Undo(NamedTuple):
    """A quick undo that passed its refusals."""

    import_id: str
    record: Record
    path: Path  # the idea file as the merge wrote it
    now: Idea
    before: Idea | None  # None for a new idea


def undo(store: Store, import_id: str, approved_by: str | None = None) -> dict[str, Any]:
    """`idea undo IMPORT-NNN`: the preview; with `approved_by`, apply it."""
    from .store import checked_text, writing

    if approved_by is not None:
        checked_text(approved_by, "the approver's name", comma=False)
    with writing(store) as s:
        u = _undoable(s, import_id)
        out = _preview(s, u)
        if approved_by is None:
            return out
        record = dict(u.record, undoing=True)
        _write_record(record_folder(store, import_id), record)
        restore(s, import_id, record)
    return dict(out, applied=True, approved_by=approved_by)


def forget(store: Store, import_id: str) -> dict[str, Any]:
    """`idea undo IMPORT-NNN --forget`: delete the merge record, its copies, and the texts only it named."""
    from .store import writing

    with writing(store):
        folder = record_folder(store, import_id)
        if not folder.is_dir():
            raise Refused(f"there is no record of {import_id} in this checkout", "there is nothing to forget")
        _delete(folder)
        sources.forget_unnamed(store.ideas_dir)
    return {"ok": True, "import": import_id, "forgotten": True}


def _correcting(target: str, import_id: str) -> str:
    return f"stage a correcting import instead: `idea stage {target} --withdraw-from {import_id}`"


def _no_copies(import_id: str, target: str | None) -> Refused:
    if target is None:
        return Refused(
            NO_COPIES.format(import_id=import_id) + ": there is no record of it in this checkout "
            "(merged in another checkout, before release 4, or forgotten)",
            "stage a correcting import instead: `idea stage IDEA-NNN --withdraw-from S-n`, "
            "with a source the import came from",
        )
    return Refused(
        NO_COPIES.format(import_id=import_id) + f": {target} was written after it", _correcting(target, import_id)
    )


def _undoable(s: Session, import_id: str) -> _Undo:
    """The quick undo's refusals, in the order of "Quick undo"."""
    store = s.store
    folder = record_folder(store, import_id)
    record = _read(folder)
    if record is None:
        raise _no_copies(import_id, None)
    target: str = record["target"]
    if not (folder / UNDO).is_dir():
        raise _no_copies(import_id, target)
    path = index.find(store.ideas_dir, target)
    if path is None or _digest_of(store, target) != record["after_sha256"]:
        raise Refused(
            f"{target} was changed outside the writer since the merge",
            f"run `idea check {target}`; to take the import back, " + _correcting(target, import_id),
        )
    before = folder / UNDO / BEFORE
    u = _Undo(
        import_id,
        record,
        path,
        parse(path.read_text(encoding="utf-8")),
        parse(before.read_text(encoding="utf-8")) if before.is_file() else None,
    )
    _refuse_citations(s, u)
    _refuse_staged(store, u)
    closed: list[dict[str, str]] = record.get("closed_contradictions") or []
    if closed:
        raise Refused(
            "; ".join(f"{import_id} {c['how']} {c['flaw']}, which names {c['names']}" for c in closed),
            _correcting(target, import_id),
        )
    if staging_path(store, import_id).is_file():
        raise Refused(
            f"{import_id} is back as a staging file already",
            f"merge or discard {import_id} (`idea discard {import_id}`) before undoing its merge",
        )
    return u


def _refuse_staged(store: Store, u: _Undo) -> None:
    target = u.record["target"]
    for other, p in staging_files(store):
        st = parse_staging_or_none(p.read_text(encoding="utf-8"))
        if st is not None and st.target == target:
            raise Refused(
                f"{other} is staged against {target}; merge or discard it first",
                f"merge {other} or discard it (`idea discard {other}`), then undo {u.import_id}",
            )


# ------------------------------------------------------------------ refusal 3: citations of what the merge handed out


def _how(entry: str | None, place: str) -> str:
    if entry is None:
        return "the idea is forked from it"
    return CITING.get(place, "{entry} " + place + " it").format(entry=entry)


def _names(ref: Ref, target: str, handed: set[str] | None) -> bool:
    """Whether a citation names what the merge handed out (for a new idea, the idea at all)."""
    return ref.idea == target and (handed is None or ref.entry in handed)


def _entry_citations(e: Entry, target: str, handed: set[str] | None) -> Iterator[tuple[Ref, str]]:
    for ref, place in e.citations():
        if _names(ref, target, handed):
            yield ref, _how(e.id, place)
    if handed is None:
        for link in e.links("forked to"):
            for ref in link.refs:
                if ref.idea == target:
                    yield ref, _how(e.id, "forked to")


def _idea_citations(idea: Idea, target: str, handed: set[str] | None) -> Iterator[tuple[Ref, str]]:
    if idea.forked_from is not None and _names(idea.forked_from, target, handed):
        yield idea.forked_from, _how(None, "forked from")
    for e in idea.entries():
        yield from _entry_citations(e, target, handed)


def _staging_citations(st: Staging, target: str, handed: set[str] | None) -> Iterator[tuple[Ref, str]]:
    for e in st.entries():
        yield from _entry_citations(e, target, handed)
    for cid, d in parsed_changes(st):
        for ident, idea_id in directive_refs(d):
            ref = Ref(ident, idea_id)
            if _names(ref, target, handed):
                yield ref, f"{cid} names it"


def _text_naming(path: Path, target: str) -> str | None:
    """The file's text, when it names the target at all."""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    return text if target in text else None


def citations(store: Store, target: str, handed: set[str] | None) -> list[str]:
    """Every citation, in another idea file of any status or another staging file, of an
    identifier in `handed` of `target`, or, with None, of the idea at all."""
    out: list[str] = []
    for oid, p in index.idea_files(store.ideas_dir):
        text = _text_naming(p, target) if oid != target else None
        if text is None:
            continue
        try:
            other = parse(text)
        except SchemaError:
            continue
        out += [f"{oid} cites {ref} ({how})" for ref, how in _idea_citations(other, target, handed)]
    for sid, p in staging_files(store):
        text = _text_naming(p, target)
        st = parse_staging_or_none(text) if text is not None else None
        if st is not None and st.target != target:
            out += [f"{sid} cites {ref} ({how})" for ref, how in _staging_citations(st, target, handed)]
    return out


def _refuse_citations(s: Session, u: _Undo) -> None:
    target = u.record["target"]
    handed = None if u.before is None else u.now.allocated() - u.before.allocated()
    found = citations(s.store, target, handed)
    if found:
        raise Refused(
            "; ".join(found),
            "an undo would free those numbers for other entries; " + _correcting(target, u.import_id),
            extra={"citations": found},
        )


# ------------------------------------------------------------------ the preview


def _differs(before: Idea, e: Entry, now: Idea) -> bool:
    n = now.get(e.id)
    return n is None or n.render() != e.render() or now.section_key(n) != before.section_key(e)


def _preview(s: Session, u: _Undo) -> dict[str, Any]:
    store, record = s.store, u.record
    target = record["target"]
    if u.before is None:
        goes, back = [target], []
    else:
        had = u.before.live()
        goes = [e.id for e in u.now.entries() if e.id not in had]
        back = [e.id for e in u.before.entries() if _differs(u.before, e, u.now)]
    return {
        "ok": True,
        "import": u.import_id,
        "id": target,
        "digest": record["after_sha256"],
        "goes": goes,
        "back": back,
        "staging": store.rel(staging_path(store, u.import_id)),
        "warnings": _warnings(s, u),
    }


def _warnings(s: Session, u: _Undo) -> list[str]:
    """The one warning: the merged file is committed, so it may have been pushed."""
    root = s.store.root
    if root is None:
        return []
    try:
        rel = str(u.path.resolve().relative_to(root))
    except ValueError:
        return []
    if s.checker.head().get(rel) == gitutil.blob_sha(u.path.read_bytes()):
        return [COMMITTED.format(id=u.record["target"])]
    return []


# ------------------------------------------------------------------ applying (steps 2 to 7)


def restore(s: Session, import_id: str, record: Record) -> None:
    """Steps 2 to 7 of applying a quick undo, from the copies; each writes the same result
    again when a session cut short is finished."""
    store = s.store
    folder = record_folder(store, import_id)
    undo_dir = folder / UNDO
    target: str = record["target"]
    # 2. The staging file and its check record.
    s.save_text(staging_path(store, import_id), (undo_dir / STAGING).read_text(encoding="utf-8"))
    _put_back(undo_dir / STAGING_RECORD, review.record_dir(store, import_id))
    # 3. The target's check record, its counters carried forward.
    _put_back_target_record(store, target, undo_dir / TARGET_RECORD)
    # 4. The idea file (removed, for a new idea).
    _put_back_idea(s, target, undo_dir / BEFORE)
    # 5. counts.json.
    for i in dict.fromkeys([target, *record.get("counts_for", [])]):
        if review.record_dir(store, i).is_dir() and index.find(store.ideas_dir, i) is not None:
            review.write_counts(store, i, s.reader)
    # 6. The record: as far as the files say, the merge never happened.
    _delete(folder)
    # 7. A removed new idea is no longer selected.
    if record["new"]:
        state.clear_if(store.state_dir, store.ideas_dir, target)


def _put_back_idea(s: Session, target: str, before: Path) -> None:
    store = s.store
    path = index.find(store.ideas_dir, target) or Path(store.ideas_dir) / f"{target}.md"
    if before.is_file():
        text = before.read_text(encoding="utf-8")
        s.save_text(path, text)
        s.reader.overrides[target] = parse(text)
    else:
        s.remove(path)
        s.reader.overrides[target] = None


def _put_back_target_record(store: Store, target: str, copy: Path) -> None:
    """The record as it was before the merge, with `next` of check.json and findings.json the
    larger of the restored and the current values, and no running check, so that a check of
    the merged file is refused when recorded."""
    live = review.record_dir(store, target)
    next_check: int = (review.read_check(store, target) or {}).get("next", 1)
    next_finding: int = review.read_findings(store, target)["next"]
    _put_back(copy, live)
    cj = review.read_check(store, target)
    if cj is not None:
        carried = dict(cj, next=max(cj.get("next", 1), next_check), running=None)
        if cj.get("running"):
            for f in [*live.glob("bundle-*.md"), live / "running.md"]:
                if f.exists():
                    f.unlink()
        if carried != cj:
            review.write_check(store, target, carried)
    if live.is_dir() and next_finding > review.read_findings(store, target)["next"]:
        review.write_findings(store, target, dict(review.read_findings(store, target), next=next_finding))


# ------------------------------------------------------------------ status


def undoable(store: Store) -> list[dict[str, Any]]:
    """`idea status`'s `undo`: for each idea whose latest merge can be quickly undone (its
    copies are kept and the idea reads as the merge wrote it), the import."""
    out: list[dict[str, Any]] = []
    for import_id, folder in folders(store):
        record = _read(folder) if (folder / UNDO).is_dir() else None
        if record is None or record.get("undoing") or staging_path(store, import_id).is_file():
            continue
        if _digest_of(store, record["target"]) == record["after_sha256"]:
            out.append(
                {
                    "id": record["target"],
                    "import": import_id,
                    "merged": record["merged"],
                    "sources": record["sources"],
                }
            )
    return out
