"""The passages that entries rest on, printed for the person to read (idea-sources.md, "The passage
view"): each item of an import beside its passage, and those of entries already in an idea."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Iterator, Sequence
from functools import cached_property, partial
from itertools import zip_longest
from pathlib import Path
from typing import NamedTuple

from . import addresses, citations, comparing, digests, documents, gitutil, plain, readings, sources, staging
from .apply import Refused
from .citations import Citation, Cited, Source, StagedSource
from .comparing import Compared
from .document import Entry, Idea
from .documents import CannotRead, Documents
from .freetext import SEP
from .kept import Kept
from .readings import Reread
from .sources import LINES_RE, Place, Text
from .stagingfile import Staging
from .store import Store

PAGE = 10
MAX_LINES = 20
MAX_WIDTH = 1000
LINES_BEFORE = 3  # that a changed passage which is cut shows before the first line that differs
WIDTH_BEFORE = 100  # that a line which is cut shows before the first character that differs
BAR = "│"  # before each line of a source, so that none passes for a line of the writer's

NO_COPY = "text not in this checkout"
NOT_THERE = "not there now"
NOT_GIVEN = "its text was not given"
NOT_TRACKED = "not tracked by git"
MAY_HAVE_MOVED = "what is at these lines now; the passage may have moved"
EMPTY = "an empty document"
LOOKS_THE_SAME = "that differs from the text as read only in what cannot be seen, such as blanks"
IS_THE_SAME = "that is the text as read; the file has changed elsewhere"

GIVEN = "text given by the agent"
CHANGE_RE = re.compile(r"^\*\*(.*?)\*\*(?: · (.*))?$")


class Extract(NamedTuple):
    """Lines of a source, with what they are."""

    label: str
    lines: Sequence[str] = ()
    differs: tuple[int, int] = (0, 0)  # the first line, and the character in it, that the other text has not


class Group(NamedTuple):
    """What an item cites of one passage, and the passage."""

    head: list[str]
    extracts: list[Extract]


class Item(NamedTuple):
    name: str
    heading: str
    groups: Callable[[], list[Group]]  # only a page of them is worked out


# ------------------------------------------------------------------ the two forms


def of_import(store: Store, import_id: str, names: Sequence[str], start: int) -> str:
    """`idea passages IMPORT-NNN [ITEM ...] [--from N]`."""
    checker = digests.OutsideChecker(store.state_dir, store.root, store.ideas_dir)
    st, _path = staging.load_staging(checker, store, import_id)
    waiting = _Import(store, st)
    items = waiting.items()
    into = "a new idea" if st.is_new else st.target
    if names:
        shown = _named(f"{import_id} has no item", items, names)
        lines = [f"{import_id} into {into} · {len(shown)} of {_count(len(items), 'item')}", *waiting.notes()]
        return _joined([lines, *(_printed(item) for item in shown)])
    if not items:
        return _joined([[f"{import_id} into {into} · no items", *waiting.notes()]])
    if start > len(items):
        raise Refused(f"{import_id} has {_count(len(items), 'item')}, so none is number {start}")
    page = items[start - 1 : start - 1 + PAGE]
    end = start - 1 + len(page)
    lines = [f"{import_id} into {into} · items {start}–{end} of {len(items)}", *waiting.notes()]
    more = [[f"{len(items) - end} more: idea passages {import_id} --from {end + 1}"]] if end < len(items) else []
    return _joined([lines, *(_printed(item, f"idea passages {import_id} {item.name}") for item in page), *more])


def of_idea(store: Store, idea_id: str, names: Sequence[str], given: Documents) -> str:
    """`idea passages IDEA-NNN ENTRY ...`."""
    idea = comparing.load(store, idea_id)
    in_idea = _InIdea(store, idea, given)
    items = [Item(e.id, f"{e.id} · {_title(idea, e)}", partial(in_idea.groups, e)) for e in idea.entries()]
    return _joined([_printed(item) for item in _named(f"{idea_id} has no entry", items, names)])


def _named(has_none: str, items: Sequence[Item], names: Sequence[str]) -> list[Item]:
    by_name = {item.name: item for item in items}
    if unknown := [name for name in names if name not in by_name]:
        raise Refused(f"{has_none} {', '.join(unknown)}")
    return [by_name[name] for name in dict.fromkeys(names)]


def _title(idea: Idea, entry: Entry) -> str:
    return entry.heading_text() + (f" ({idea.priority(entry)})" if entry.prefix == "R" else "")


# ------------------------------------------------------------------ the entries of an idea


class _InIdea:
    """The passages behind the entries of an idea: as they were read, and as they are now."""

    def __init__(self, store: Store, idea: Idea, given: Documents | None = None) -> None:
        self.store = store
        self.idea = idea
        self.now = comparing.of(store, idea, given)

    @cached_property
    def kept(self) -> Kept:
        return Kept(self.store, self.idea)

    def groups(self, entry: Entry) -> list[Group]:
        cited = citations.compared(entry.passages())
        return [self.group(same) for same in _by_passage(cited)] or [_no_source(entry)]

    def group(self, cited: Sequence[Citation]) -> Group:
        """Citations of one passage that the idea has, on one entry or repeated by it."""
        one = self.now.look(cited[0])
        return self.compared(cited, one, [one.outcome])

    def compared(self, cited: Sequence[Citation], one: Compared, marks: Sequence[str]) -> Group:
        """The passage once when it is as it was, and otherwise as it was read and as it is now."""
        source = self.idea.source(one.citation.cited.source)
        then, text = self._as_read(one.citation), one.now.text
        shows_now = text is not None
        if one.outcome in (sources.AS_READ, sources.MOVED):
            place = _place_now(one)
            # The hash of a file says nothing of a text given for it, which can be another's.
            shows_now = place is not None and not (then and _is_pinned_by_file(one.citation))
            if text is not None and place is not None and shows_now:
                extracts = [Extract("", _lines(text, place))]
            else:
                extracts = [Extract("", then) if then else Extract(NO_COPY)]
        else:
            is_hidden = _is_hidden(self.store.base, one)
            shows_now = shows_now and not is_hidden
            now = [Extract(f"now: {NOT_TRACKED}")] if is_hidden else _now(one)
            extracts = now if one.outcome == sources.NOT_PINNED else _both(one.citation.date, then, now)
        given = [GIVEN] if one.now.given and shows_now else []
        return Group(_head(cited, source, _where(one) if shows_now else "", [*given, *marks]), extracts)

    def _as_read(self, citation: Citation) -> Sequence[str]:
        source = self.idea.source(citation.cited.source)
        found = self.kept.as_read(source, citation.cited) if source is not None else None
        return _lines(found.text, found.places[0]) if found is not None else ()


def _is_pinned_by_file(citation: Citation) -> bool:
    return (citation.cited.pin or "").startswith(sources.FILE_PIN)


def _is_hidden(root: Path, one: Compared) -> bool:
    """Whether the passage is of a file that git does not track. Anyone who can commit can write an address,
    and the file may be one of secrets, so nothing of it is printed that has not the citation's hash."""
    own = one.now.own
    return (
        own is not None and one.outcome in (sources.CHANGED, sources.NOT_PINNED) and not gitutil.is_tracked(root, own)
    )


def _place_now(one: Compared) -> Place | None:
    """Where a passage that is as it was stands now."""
    if one.state is not None and one.state.place is not None:
        return one.state.place
    return next(iter(one.now.text.places(one.citation.cited.passage)), None) if one.now.text is not None else None


def _where(one: Compared) -> str:
    """The lines of the passage now, when its name does not say them and it is in one place."""
    if one.outcome == sources.MOVED and one.state is not None:
        return f"now {one.state.place}"
    text, passage = one.now.text, one.citation.cited.passage
    if text is None or LINES_RE.match(passage):
        return ""
    if one.outcome == sources.AS_READ:
        place = _place_now(one)
        return _named_lines(text, place) if place is not None else ""
    places = text.places(passage)
    return _named_lines(text, places[0]) if len(places) == 1 else ""


def _named_lines(text: Text, place: Place) -> str:
    """The lines of a passage; what follows the last line end is not one."""
    end = min(place.end, text.count)
    return str(place._replace(end=end)) if end > place.start else ""


def _now(one: Compared) -> list[Extract]:
    """The passage as it is now, at each place that has its name."""
    now, passage = one.now, one.citation.cited.passage
    if now.state == comparing.NO_FILE:
        return [Extract(f"now: {NOT_THERE}")]
    if now.state == comparing.NOT_READ:
        return []
    text = now.text
    if text is None:
        return [Extract(f"now: {NOT_GIVEN}")]
    places = text.places(passage)
    if not places:
        return [Extract(f"now: {NOT_THERE}")]
    if LINES_RE.match(passage) and one.outcome == sources.CHANGED:
        return [Extract(f"now ({MAY_HAVE_MOVED}):", _lines(text, places[0]))]
    if len(places) == 1:
        lines = _lines(text, places[0])
        return [Extract("now:", lines) if lines else Extract(f"now: {EMPTY}")]
    return [Extract(f"now, {place}:", _lines(text, place)) for place in places]


def _both(date: str, then: Sequence[str], now: Sequence[Extract]) -> list[Extract]:
    """A passage as it was read, and at each place where it is now, each with where the texts differ."""
    if not then:
        return [Extract(f"as read on {date}: {NO_COPY}"), *now]
    differ = [extract._replace(differs=_first_difference(then, extract.lines)) for extract in now]
    first = min((extract.differs for extract in differ if extract.lines), default=(0, 0))
    out = [Extract(f"as read on {date}:", then, first)]
    for extract in differ:
        out.append(extract)
        if list(extract.lines) == list(then):
            out.append(Extract(IS_THE_SAME))
        elif plain.look_alike(extract.lines, then):
            out.append(Extract(LOOKS_THE_SAME))
    return out


def _first_difference(one: Sequence[str], other: Sequence[str]) -> tuple[int, int]:
    """The first line, and the first character in it, in which two texts differ."""
    line = next((i for i, (a, b) in enumerate(zip_longest(one, other)) if a != b), 0)
    if line >= min(len(one), len(other)):
        return line, 0
    return line, next((i for i, (a, b) in enumerate(zip_longest(one[line], other[line])) if a != b), 0)


# ------------------------------------------------------------------ the items of an import


class _Import:
    """A waiting import, with what its merge would make of each item."""

    def __init__(self, store: Store, st: Staging) -> None:
        self.store = store
        self.st = st
        view = staging.view_of(store, store.reader(), st)
        if view is None or view.target is None:
            is_target = not st.is_new and store.reader().load(st.target) is None
            raise Refused(
                f"what {st.id} does to {st.target} cannot be worked out",
                f"`idea check {st.target if is_target else st.id}` says why",
            )
        self.view = view
        self.target = view.target
        self.in_idea = _InIdea(store, view.target)
        self.blocked = {blocked["item"] for blocked in view.value["blocked"]}
        self.cited: dict[str, list[Citation]] = {}
        for item, citation in st.citations():
            self.cited.setdefault(item, []).append(citation)
        self.directives = dict(st.directives())
        self._texts: dict[str, Text | None] = {}

    def notes(self) -> list[str]:
        """What is so of the whole import."""
        why = next((one["message"] for one in self.view.value["blocked"] if one["item"] is None), None)
        gone = [
            f"{staged.id} reads {ident} again, and its text is not in this checkout, so what that changes cannot be told"
            for ident, staged in readings.read_again(self.st, self.view.res.sources).items()
            if self._text(staged) is None
        ]
        return [
            plain.shown(note) for note in [*([f"The whole import is blocked: {why}"] if why is not None else []), *gone]
        ]

    def items(self) -> list[Item]:
        return [
            *(self._entry(entry) for entry in self.st.entries()),
            *(self._change(ident, text) for ident, text in self.st.changes),
            *self._read_differently(),
        ]

    def _entry(self, entry: Entry) -> Item:
        number = self.view.res.assigned.get(entry.id)
        name = f"{entry.id} → {number}" if number and entry.id not in self.blocked else entry.id
        heading = f"{name} · {_title(self.target, entry)}{self._mark(entry.id)}"
        return Item(entry.id, heading, lambda: self._groups(entry, entry.id) or [_no_source(entry)])

    def _change(self, ident: str, text: str) -> Item:
        said = text.replace(staging.APPROVER, "whoever approves the import")
        change = CHANGE_RE.match(said)
        what, rest = (change[1], change[2] or "") if change else (said, "")
        entry = self._changed(ident)
        if ident in self.cited:
            named = f"{entry.id} ({entry.headline})" if entry is not None else self._about(ident)
            return Item(ident, f"{ident} · cite {named}{self._mark(ident)}", lambda: self._groups(entry, ident))
        about = f" ({entry.headline})" if entry is not None else ""
        comes = f"a change, not in a source: {rest}" if rest else "a change, not in a source"
        return Item(ident, f"{ident} · {what}{about}{self._mark(ident)}", lambda: [Group([comes], [])])

    def _changed(self, ident: str) -> Entry | None:
        """The entry of the target, or the staged one, that a change is about."""
        name = self._about(ident)
        return self.target.get(name) or next((e for e in self.st.entries() if e.id == name), None)

    def _about(self, ident: str) -> str:
        """The entry that a change names, or nothing when it names none."""
        change = self.directives.get(ident)
        name = change.fields.get("entry") if change is not None else None
        return name if isinstance(name, str) else ""

    def _mark(self, item: str) -> str:
        return f"{SEP}blocked" if item in self.blocked else ""

    def _groups(self, entry: Entry | None, item: str) -> list[Group]:
        """The passages of a staged entry, or of a change to `entry`."""
        out: list[Group] = []
        had = citations.compared(entry.passages()) if entry is not None else []
        for same in _by_passage(self.cited.get(item, [])):
            staged = self.st.source(same[0].cited.source)
            group = self._staged(same, staged) if staged is not None else self.in_idea.group(same)
            replaced = [c for c in had if c.cited == same[0].in_place_of]
            group.head.extend(_in_place_of(citation) for citation in replaced)
            out.append(group)
        return out

    def _staged(self, cited: Sequence[Citation], source: StagedSource) -> Group:
        text, passage = self._text(source), cited[0].cited.passage
        marks = [GIVEN] if source.reading is not None and source.reading.given else []
        marks += self._changed_since(source)
        # One place: nothing is staged that cites a name which is there twice.
        place = next(iter(text.places(passage)), None) if text is not None else None
        if text is None or place is None:
            return Group(_head(cited, source, "", marks), [Extract(NO_COPY)])
        where = "" if LINES_RE.match(passage) else _named_lines(text, place)
        return Group(_head(cited, source, where, marks), [Extract("", _lines(text, place))])

    def _text(self, source: StagedSource) -> Text | None:
        if source.id not in self._texts:
            self._texts[source.id] = readings.text_of(self.store.ideas_dir, self.st, source)
        return self._texts[source.id]

    def _changed_since(self, source: StagedSource) -> list[str]:
        file, reading = addresses.file_at(source.address, self.store.base), source.reading
        if file is None or reading is None:
            return []
        if not addresses.is_file(file):
            return ["the file is no longer there"]
        try:
            is_same = documents.holds(documents.read_bytes(file), reading.text, reading.file)
        except CannotRead:
            return []
        return [] if is_same else ["the file has changed since"]

    def _read_differently(self) -> list[Item]:
        """The entries that rest, in the idea as it is, on what this import read otherwise."""
        by_entry: dict[str, list[Compared]] = {}
        for one in self._reread():
            reading = one.staged.reading
            if one.state.name in readings.DIFFERS and reading is not None and self._had(one):
                now = comparing.Now(comparing.READ, self._text(one.staged), reading.file, reading.given)
                by_entry.setdefault(one.entry.id, []).append(Compared(one.citation, now, one.state))
        entries = {name: self.target.entry(name) for name in by_entry}
        return [
            Item(name, f"{name} · {_title(self.target, entries[name])}", partial(self._differing, those))
            for name, those in by_entry.items()
        ]

    def _reread(self) -> Iterable[Reread]:
        merged = self.view.merged
        return readings.reread(merged, self.st, self.view.res.sources, self.store.ideas_dir) if merged else ()

    def _had(self, one: Reread) -> bool:
        """Whether the idea has the citation already: those that this import adds are shown with its items."""
        entry = self.target.get(one.entry.id)
        return entry is not None and one.citation in citations.compared(entry.passages())

    def _differing(self, those: Sequence[Compared]) -> list[Group]:
        by_citation = {one.citation: one for one in those}
        return [
            self.in_idea.compared(same, by_citation[same[0]], ["read again", by_citation[same[0]].outcome])
            for same in _by_passage(by_citation)
        ]


# ------------------------------------------------------------------ what both forms print


def _by_passage(cited: Iterable[Citation]) -> list[list[Citation]]:
    """The citations of one passage together, each with its own reason."""
    out: dict[Cited, list[Citation]] = {}
    for citation in cited:
        out.setdefault(citation.cited, []).append(citation)
    return list(out.values())


def _lines(text: Text, place: Place) -> Sequence[str]:
    return text.lines[place.start : min(place.end, text.count)]


def _head(cited: Sequence[Citation], source: Source | None, where: str, marks: Sequence[str]) -> list[str]:
    name, passage, _pin = cited[0].cited
    title = source.title if source is not None else "no such source"
    generated = ["generated"] if source is not None and citations.is_generated(source.kind) else []
    line = SEP.join([name, title, passage, *([where] if where else []), *generated, *marks])
    return [line, *(f"why: {citation.reason}" for citation in cited if citation.reason)]


def _in_place_of(citation: Citation) -> str:
    source, passage, _pin = citation.cited
    reason = f": {citation.reason}" if citation.reason else ""
    return f"in place of {source}, {passage}, read {citation.date}{reason}"


def _no_source(entry: Entry) -> Group:
    """What an entry that no source is behind comes from."""
    provenance = entry.provenance
    if provenance.kind == "derived":
        comes = f"derived from {', '.join(str(ref) for ref in provenance.from_refs)}"
    elif provenance.kind == "stated":
        comes = f"stated by {provenance.source} on {provenance.date}"
    elif provenance.kind == "reviewed":
        comes = f"found by {provenance.source}, on {', '.join(str(ref) for ref in entry.targets())}"
    elif provenance.kind == "discovered":
        comes = f"discovered in {provenance.source} on {provenance.date}"
    else:
        comes = f"assumed on {provenance.date}"
    return Group([f"{comes}: not in a source."], [])


def _printed(item: Item, whole: str = "") -> list[str]:
    """An item's lines. `whole` is the command that shows it whole, when a long passage is to be cut."""
    out = [plain.shown(item.heading)]
    for i, group in enumerate(item.groups()):
        if i and out[-1]:
            out.append("")
        out += [f"  {plain.shown(line)}" for line in group.head]
        for extract in group.extracts:
            lines = _cut(extract, whole) if whole else (_of_source(line) for line in extract.lines)
            out += [
                "",
                *([f"  {plain.shown(extract.label)}"] if extract.label else []),
                *(f"  {line}" for line in lines),
            ]
    return out


def _cut(extract: Extract, whole: str) -> Iterator[str]:
    """The lines of a page, where one item is to leave room for the others."""
    lines, (line, character) = extract.lines, extract.differs
    start = min(max(0, line - LINES_BEFORE), len(lines)) if len(lines) > MAX_LINES else 0
    shown = lines[start : start + MAX_LINES]
    if start:
        yield f"… {_count(start, 'line')} above"
    for i, text in enumerate(shown, start):
        yield from _cut_line(text, character if i == line else 0, whole)
    more = len(lines) - start - len(shown)
    if more > 0:
        yield f"… {_count(more, 'more line')}: {whole} shows {'it' if more == 1 else 'them'}"


def _cut_line(line: str, differs: int, whole: str) -> Iterator[str]:
    """A line, and what is left out of it when it is long."""
    start = max(0, differs - WIDTH_BEFORE) if len(line) > MAX_WIDTH else 0
    yield _of_source(line[start : start + MAX_WIDTH])
    if len(line) > MAX_WIDTH:
        more = len(line) - start - MAX_WIDTH
        left_out = [f"{start:,} before"] * (start > 0) + [f"{more:,} after"] * (more > 0)
        yield f"… of a line of {len(line):,} characters, without {' and '.join(left_out)}: {whole} shows it whole"


def _of_source(line: str) -> str:
    return f"{BAR} {plain.shown(line)}".rstrip()


def _count(number: int, what: str) -> str:
    return f"{number} {what}" + ("" if number == 1 else "s")


def _joined(blocks: Iterable[Sequence[str]]) -> str:
    return "\n\n".join("\n".join(block) for block in blocks) + "\n"
