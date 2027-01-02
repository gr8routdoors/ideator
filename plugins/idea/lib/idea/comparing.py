"""What the sources of an idea say now, and what became of each citation of them (idea-sources.md,
"Has a source changed?"). Nothing is written here but by `forget`, which deletes copies."""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from functools import partial
from pathlib import Path
from typing import Any, NamedTuple

from . import addresses, citations, documents, index, oldform, sources
from .apply import Refused
from .citations import Citation, Source
from .document import Idea, parse
from .documents import CannotOpen, CannotRead, Documents, Workplace
from .frontmatter import SchemaError
from .kept import Kept
from .sources import State, Text
from .store import Store

READ = "read"
NOT_READ = "not read here"
NO_FILE = "gone"

# What is raised unasked, with the words for it.
RAISED = {
    NO_FILE: "is in a file that is no longer there",
    sources.CHANGED: "has changed",
    sources.GONE: "is no longer there",
}


class Now(NamedTuple):
    """A source as it is now."""

    state: str
    text: Text | None = None
    file: str | None = None  # the 64 digits of the file, when the writer had it
    given: bool = False
    own: Path | None = None  # the file of the repository that the writer read the text from itself


class Compared(NamedTuple):
    """A citation, and its source as it is now."""

    citation: Citation
    now: Now
    state: State | None  # None when there is nothing to compare it with, or not what its hash needs

    @property
    def outcome(self) -> str:
        if self.now.state != READ:
            return self.now.state
        return self.state.name if self.state is not None else NOT_READ

    @property
    def is_raised(self) -> bool:
        return self.outcome in RAISED

    def pins(self) -> list[str]:
        """The hash of what the citation points at now: of each place that has its name."""
        cited = self.citation.cited
        if cited.pin is not None and cited.pin.startswith(sources.FILE_PIN):
            return [sources.pin_of_file(self.now.file)] if self.now.file else []
        text = self.now.text
        return [text.pin(place) for place in text.places(cited.passage)] if text is not None else []


class Rests(NamedTuple):
    """What a standing entry rests on."""

    entry: str
    on: Compared


class SourcesNow:
    """The sources of an idea, each read once, when it is first asked for."""

    def __init__(self, idea: Idea, place: Workplace, given: Documents | None = None, limit: int | None = None) -> None:
        self.idea = idea
        self.limit = limit  # a file with more bytes is not read
        self.place = place
        self.given = given or Documents()
        self._read: dict[str, Now] = {}
        for name in sorted(self.given.names()):
            if idea.source(name) is None:
                raise Refused(
                    f"{idea.id} has no source {name}", f"name one by its number: `idea sources {idea.id}` lists them"
                )

    def now(self, name: str) -> Now:
        if name not in self._read:
            source = self.idea.source(name)
            try:
                self._read[name] = self._now(source) if source is not None else Now(NOT_READ)
            except CannotRead as ex:
                raise Refused(f"{name}: {ex}") from None
        return self._read[name]

    def _now(self, source: Source) -> Now:
        file = addresses.file_at(source.address, self.place.root)
        is_given = source.id in self.given.names()
        if file is not None and not addresses.is_there(file):
            if is_given:
                raise CannotRead(f"the writer reads {source.address} itself, and there is no such file")
            return Now(NO_FILE)
        if file is not None and self.limit is not None and _size(file) > self.limit:
            return Now(NOT_READ)
        try:
            document = documents.read(source, file, self.given, self.place)
        except CannotOpen:
            if is_given:
                raise
            return Now(NOT_READ)
        if document is None:
            return Now(NOT_READ)
        text = Text(document.text) if document.text is not None else None
        return Now(READ, text, document.digits, document.given, file if document.file is None else None)

    def look(self, citation: Citation) -> Compared:
        now = self.now(citation.cited.source)
        return Compared(citation, now, _state(citation, now))

    def standing(self) -> Iterator[Rests]:
        """Each citation of a standing entry that no other has taken the place of."""
        for entry in self.idea.entries():
            if self.idea.is_standing(entry.id):
                yield from (Rests(entry.id, self.look(c)) for c in citations.compared(entry.passages()))


def _state(citation: Citation, now: Now) -> State | None:
    cited = citation.cited
    return sources.state(cited.passage, cited.pin, now.text, now.file) if now.state == READ else None


def _size(file: Path) -> int:
    try:
        return file.stat().st_size
    except OSError:
        return 0


def of(store: Store, idea: Idea, given: Documents | None = None, *, limit: int | None = None) -> SourcesNow:
    return SourcesNow(idea, Workplace(store.base, store.ideas_dir), given, limit)


def load(store: Store, idea_id: str) -> Idea:
    """An idea to look at: one from before release 5 with its sources, as its upgrade would give them."""
    path = index.find(store.ideas_dir, idea_id)
    if path is None:
        raise Refused(f"{idea_id} does not exist")
    try:
        idea = parse(path.read_text(encoding="utf-8"))
    except (SchemaError, OSError, UnicodeDecodeError) as ex:
        raise Refused(f"{idea_id} cannot be read: {ex}", f"`idea check {idea_id}` says what is wrong") from None
    oldform.give_sources(idea, partial(addresses.of_name, root=store.base))
    return idea


# ------------------------------------------------------------------ `idea sources`


def report(store: Store, idea_id: str, given: Documents) -> tuple[dict[str, Any], set[str]]:
    """`idea sources IDEA-NNN`, and the sources whose given files are still needed: what changed in them
    can be imported next."""
    idea = load(store, idea_id)
    now = of(store, idea, given)
    kept = Kept(store, idea)
    by_source: dict[str, list[Rests]] = {source.id: [] for source in idea.sources}
    for rests in now.standing():
        by_source.setdefault(rests.on.citation.cited.source, []).append(rests)
    rows = [_row(source, now.now(source.id), by_source[source.id]) for source in idea.sources]
    for row, source in zip(rows, idea.sources):
        if copy := kept.newest(source):
            row["copy"] = store.rel(copy)
    needed = {name for name in given.names() if not _is_as_it_was(by_source[name])}
    return {"ok": True, "idea": idea.id, "sources": rows}, needed


def _is_as_it_was(cited: Sequence[Rests]) -> bool:
    return all(rests.on.outcome in (sources.AS_READ, sources.MOVED) for rests in cited)


def _row(source: Source, now: Now, cited: Sequence[Rests]) -> dict[str, Any]:
    row: dict[str, Any] = {
        "source": source.id,
        "title": source.title,
        "address": source.address,
        "type": source.kind,
        "state": now.state,
    }
    if now.given:
        row["given"] = True
    if now.state != READ:
        row["citations"] = [{**_named(rests), **_with_reason(rests.on)} for rests in cited]
        return row
    row["citations"] = [_compared_row(rests, rests.on.state) for rests in cited if rests.on.state is not None]
    left_out = [
        {**_named(rests), "needs": _needs(rests.on), **_with_reason(rests.on)}
        for rests in cited
        if rests.on.state is None
    ]
    if left_out:
        row["left_out"] = left_out
    return row


def _compared_row(rests: Rests, state: State) -> dict[str, Any]:
    row: dict[str, Any] = {**_named(rests), "state": state.name}
    if state.name == sources.MOVED:
        row["place"] = str(state.place)
    return row if state.name == sources.AS_READ else {**row, **_with_reason(rests.on)}


def _with_reason(one: Compared) -> dict[str, str]:
    return {"reason": one.citation.reason} if one.citation.reason else {}


def _named(rests: Rests) -> dict[str, str]:
    citation = rests.on.citation
    return {"entry": rests.entry, "passage": citation.cited.passage, "read_on": citation.date}


def _needs(one: Compared) -> str:
    pin = one.citation.cited.pin
    return "its file" if pin is not None and pin.startswith(sources.FILE_PIN) else "its text"


# ------------------------------------------------------------------ `idea check`


def changed(store: Store, idea: Idea) -> list[tuple[str, str]]:
    """(entry, what became of the passage it rests on) for each citation of a file of the repository that is
    raised unasked."""
    return [
        (entry, f"what it rests on in {_place(one)} {RAISED[one.outcome]}{_reason(one)}")
        for entry, one in of(store, idea).standing()
        if one.is_raised
    ]


def _place(one: Compared) -> str:
    return f"{one.citation.cited.source} ({one.citation.cited.passage})"


def _reason(one: Compared) -> str:
    return f" · {one.citation.reason}" if one.citation.reason else ""
