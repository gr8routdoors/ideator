"""Taking a report's sources and citations into a staging file (idea-sources.md, "Reading a source"):
each document is read once, its address is put in the stored form, and each citation gets the hash of
its passage and the day of the reading."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from copy import deepcopy
from pathlib import Path
from typing import NamedTuple
from urllib.parse import unquote

from . import addresses, citations, clock, matching, report, sources
from .apply import Refused
from .citations import Citation, Cited, Reading, StagedSource
from .document import PLACEHOLDER_RE, Idea, Note, Provenance
from .report import Directive, NewEntry, Report, ReportedCitation, ReportedSource, ReportItem
from .sources import CannotCite, Text
from .stagingfile import Staging

SCRATCH = ".scratch"


class Documents(NamedTuple):
    """What the agent gives with a report, as (source, path): the text of a source (`--source`) or
    the document itself (`--file`)."""

    texts: Sequence[tuple[str, str]] = ()
    files: Sequence[tuple[str, str]] = ()


class Taken(NamedTuple):
    """A report whose sources were read."""

    report: Report
    texts: list[str]  # to keep, once nothing else refuses the report
    reasons: dict[str, str]  # {staged source: why it has no address that a teammate could use}


class Place(NamedTuple):
    """Where the writer reads and compares: the repository, or the folder around the ideas folder,
    and the ideas folder."""

    root: Path
    ideas: Path

    def is_scratch(self, file: Path) -> bool:
        return self._holds(self.ideas / SCRATCH, file)

    def is_ideas(self, file: Path) -> bool:
        return self._holds(self.ideas, file)

    @staticmethod
    def _holds(folder: Path, file: Path) -> bool:
        return folder.resolve() in file.resolve().parents


class _Problem(Exception):
    """Why one source or one citation cannot be taken."""


class _Document(NamedTuple):
    """What was read of a document."""

    text: str
    given: bool  # by the agent, and the writer cannot tell where it is from
    file: str | None = None  # the 64 digits of the file, when it is not text


def take(rep: Report, written: str, documents: Documents, target: Idea, st: Staging, place: Place) -> Taken:
    """Read the sources of `rep`, whose text is `written`, and pin its citations. Raise Refused with
    every problem there is."""
    taking = _Taking(documents, target, st, place)
    taking.problems += report.stray_source_names(written)
    taking.check_options({s.source.id for s in rep.sources})
    for reported in rep.sources:
        taking.source(reported)
    items = [taking.item(item, cited) for item, cited in _with_citations(rep)]
    if taking.problems:
        problems = sorted(set(taking.problems))
        raise Refused(
            "\n".join(f"report line {line}: {message}" for line, message in problems),
            "nothing was written, and no source was kept",
        )
    return Taken(Report(items, rep.placeholders, rep.sources), taking.kept, taking.reasons)


def _with_citations(rep: Report) -> list[tuple[ReportItem, list[ReportedCitation]]]:
    return [(item, list(Report([item], []).citations())) for item in rep.items]


class _Taking:
    def __init__(self, documents: Documents, target: Idea, st: Staging, place: Place) -> None:
        self.target = target
        self.st = st
        self.place = place
        self.texts_given = dict(documents.texts)
        self.files_given = dict(documents.files)
        self.problems: list[tuple[int, str]] = []
        self.kept: list[str] = []
        self.reasons: dict[str, str] = {}
        self.staged = {s.id: s for s in st.sources}
        self.unread: set[str] = set()  # sources of this report that have a problem of their own
        self.texts: dict[str, Text | None] = {}

    def check_options(self, reported: set[str]) -> None:
        for name in sorted({*self.texts_given, *self.files_given} - reported):
            why = f"the report has no source {name}, for which a file is given"
            if name in self.staged:
                why = (
                    f"{name} was read when it was staged, and its entries were compared with that text: "
                    "stage a newer text as another source with the same address"
                )
            self.problems.append((1, why))

    # -------------------------------------------------------------- sources

    def source(self, reported: ReportedSource) -> None:
        source = reported.source
        last = max((s.number for s in self.staged.values()), default=0)
        if source.number <= last:
            self.problems.append((reported.line, f"{source.id} is taken; the next unused is S-new{last + 1}"))
            return
        self.staged[source.id] = source
        try:
            text = self._read(source)
            matching.match_sources(deepcopy(self.target.sources), [source])
        except (_Problem, addresses.BadAddress, matching.BadMatch) as ex:
            self.unread.add(source.id)
            message = str(ex) if str(ex).startswith(source.id) else f"{source.id}: {ex}"
            self.problems.append((reported.line, message))
            return
        self.kept.append(text)
        self.texts[source.id] = Text(text)

    def _read(self, source: StagedSource) -> str:
        """Read a source, give it its stored address and what is noted of the reading, and return its text."""
        named = source.address
        stored = addresses.store(named, self.place.root)
        file = addresses.file_named(named, self.place.root)
        document = self._file_here(source.id, file) if file is not None else self._given(source, named)
        path = addresses.path_here(stored.address, self.place.root)
        if path is not None:
            document = self._as_here(document, path)
            stored = addresses.store(f"`{path}`", self.place.root)
        source.address = stored.address
        if stored.reason:
            self.reasons[source.id] = stored.reason
        if source.same_as is None:
            source.same_as = _known_by(self.target, named, stored.address)
        text = document.text.replace("\r\n", "\n")
        source.reading = Reading(clock.today(), sources.digest(text), document.file, document.given, stored.marks)
        return text

    def _file_here(self, name: str, file: Path) -> _Document:
        """A document that the writer opens itself."""
        if self.place.is_ideas(file):
            raise _Problem("a file in the ideas folder is not imported: link to an idea, and give a text with --source")
        data = _bytes(file)
        text = _decoded(data)
        if text is not None and (name in self.texts_given or name in self.files_given):
            raise _Problem("the writer reads this file itself: leave --source and --file out")
        if name in self.files_given:
            raise _Problem("the writer opens this file itself: leave --file out, and give its text with --source")
        if text is not None:
            return _Document(_not_empty(text), given=False)
        return _Document(self._text_given(name, "it is not a text file"), given=True, file=sources.digest_of_file(data))

    def _given(self, source: StagedSource, named: str) -> _Document:
        """A document that the writer cannot open: what the agent gives of it."""
        name = source.id
        if name not in self.files_given:
            return _Document(self._text_given(name, "the writer cannot open it"), given=True)
        if named.startswith(addresses.NONE):
            raise _Problem("a text with no address has no file: give it with --source alone")
        file = Path(self.files_given[name])
        data = _bytes(file)
        text = _decoded(data)
        if text is None:
            return _Document(
                self._text_given(name, "it is not a text file"), given=True, file=sources.digest_of_file(data)
            )
        if name in self.texts_given:
            raise _Problem("--file gives a text file, which is its text: leave --source out")
        return _Document(_not_empty(text), given=self.place.is_scratch(file))

    def _text_given(self, name: str, why: str) -> str:
        if name not in self.texts_given:
            raise _Problem(f"{why}: give its text, --source {name} PATH")
        text = _decoded(_bytes(Path(self.texts_given[name])))
        if text is None:
            raise _Problem("the file that --source gives is not text in UTF-8")
        return _not_empty(text)

    def _as_here(self, document: _Document, path: str) -> _Document:
        """A file of this repository that was named by the repository's URL: what was read has to be
        what the file here holds."""
        file = self.place.root / path
        data = _bytes(file) if file.is_file() else None
        if data is not None and self.place.is_ideas(file):
            raise _Problem("a file in the ideas folder is not imported: link to the idea")
        text = _decoded(data) if data is not None else None
        same = (
            sources.digest(text) == sources.digest(document.text)
            if text is not None
            else data is not None and document.file == sources.digest_of_file(data)
        )
        if not same:
            raise _Problem(
                f"it is `{path}` of this repository, and what was read is not what the file here holds: "
                "import it from a checkout that has that text"
            )
        return document._replace(given=text is None)

    # -------------------------------------------------------------- citations

    def item(self, item: ReportItem, cited: Sequence[ReportedCitation]) -> ReportItem:
        """The item with its citations as the staging file has them."""
        done: dict[int, Citation] = {}
        for reported in cited:
            try:
                done[reported.line] = self._citation(reported)
            except _Problem as ex:
                self.problems.append((reported.line, str(ex)))
        return _with(item, done)

    def _citation(self, reported: ReportedCitation) -> Citation:
        citation = reported.citation
        name = citation.cited.source
        if citation.names_document:
            raise _Problem(
                f"{reported.entry} cites '{name}': give the document as a source, **S-new1 — <title>** with its "
                "*address:* and *type:*, and cite that"
            )
        if reported.is_cite and PLACEHOLDER_RE.match(reported.entry):
            raise _Problem(f"add an *also in:* line to {reported.entry}")
        if not citations.is_staged(name):
            return self._repeated(reported)
        if name not in self.staged:
            raise _Problem(f"{reported.entry} cites {name}, which is not staged")
        self._check_replacement(reported)
        if not citation.reason:
            raise _Problem(f"{reported.entry} cites {name} with no reason: say why it rests on this passage")
        source = self.staged[name]
        if name in self.unread or source.reading is None:
            return citation
        pin = self._pin(source, citation.cited.passage, reported.entry)
        return citation._replace(cited=Cited(name, citation.cited.passage, pin), date=source.reading.date)

    def _check_replacement(self, reported: ReportedCitation) -> None:
        if reported.citation.in_place_of is None:
            return
        if not reported.is_cite:
            raise _Problem(f"{reported.entry} is staged, so its citation takes the place of none: use **cite**")
        entry = self.target.get(reported.entry)
        err = citations.replacement_error(reported.citation, entry.passages()) if entry is not None else None
        if err:
            raise _Problem(f"{reported.entry}: {err}")

    def _repeated(self, reported: ReportedCitation) -> Citation:
        """A staged entry that corrects one of the idea's can have that one's citations."""
        citation = reported.citation
        if reported.is_cite:
            raise _Problem(f"a cite names a staged source: read {citation.cited.source} again, and cite what was read")
        there = [c for e in self.target.entries() for c in citations.carried(e.passages())]
        if citation not in there:
            raise _Problem(
                f"{reported.entry}: no entry has the citation '{citation.render()}', word for word but for its "
                "'in place of': read the document, and cite the staged source"
            )
        return citation

    def _pin(self, source: StagedSource, passage: str, entry: str) -> str:
        reading = source.reading
        text = self._text(source)
        if reading is None or text is None:
            raise _Problem(f"{entry}: the text of {source.id} is no longer in this checkout: stage the source again")
        try:
            pin = text.cite(passage, source.id)
        except CannotCite as ex:
            raise _Problem(f"{entry}: {ex}{self._changed_since(source, reading)}") from ex
        return sources.pin_of_file(reading.file) if reading.file else pin

    def _text(self, source: StagedSource) -> Text | None:
        if source.id not in self.texts:
            reading = source.reading
            text = sources.find(self.place.ideas, reading.text) if reading is not None else None
            self.texts[source.id] = Text(text) if text is not None else None
        return self.texts[source.id]

    def _changed_since(self, source: StagedSource, reading: Reading) -> str:
        file = addresses.file_named(source.address, self.place.root)
        text = _decoded(_bytes(file)) if file is not None and reading.file is None else None
        if text is None or sources.digest(text) == reading.text:
            return ""
        return (
            f". {source.address} has changed since it was read: to cite it as it is now, "
            "stage it as another source with the same address"
        )


def _known_by(target: Idea, named: str, address: str) -> str | None:
    """The source from before the upgrade whose name was the `file://` URI that the report gives, unless
    the address worked out from it is another source's."""
    if not named.lower().startswith("file:"):
        return None
    uri = unquote(named.partition(" · ")[0])
    known = next((s for s in target.sources if uri in map(unquote, (s.address, *s.also_at))), None)
    return known.id if known is not None and matching.at(target.sources, address) in (None, known) else None


def corrected(new: StagedSource, old: StagedSource, target: Idea, place: Place) -> tuple[StagedSource, str]:
    """A staged source with another title, address, type or `same as`, and why it has no address that a
    teammate could use. Its text and number stay (idea-sources.md, "Changing a staged source")."""
    if new.id != old.id:
        raise Refused(f"a source keeps its number; head it {old.id}")
    reading = old.reading
    if reading is None:
        raise Refused(f"{old.id} has no text that was read; stage the document again")
    why = ""
    try:
        if new.address != old.address:
            named = new.address
            stored = addresses.store(named, place.root)
            why = stored.reason
            file = addresses.file_named(named, place.root)
            path = addresses.path_here(stored.address, place.root)
            if path is not None:
                file, stored = place.root / path, addresses.store(f"`{path}`", place.root)
            if file is not None:
                reading = reading._replace(given=_still_read(file, reading, place))
            new.address = stored.address
            reading = reading._replace(marks=stored.marks)
            if new.same_as is None:
                new.same_as = _known_by(target, named, new.address)
        new.reading = reading
        matching.match_sources(deepcopy(target.sources), [new])
    except (_Problem, addresses.BadAddress, matching.BadMatch) as ex:
        message = str(ex)
        raise Refused(message if message.startswith(new.id) else f"{new.id}: {message}") from ex
    return new, why


def _still_read(file: Path, reading: Reading, place: Place) -> bool:
    """Whether the text stays one that the agent gave, now that the source is this file. The file must be what was read."""
    if place.is_ideas(file):
        raise _Problem("a file in the ideas folder is not imported: link to the idea")
    data = _bytes(file)
    text = _decoded(data)
    is_same = (
        sources.digest_of_file(data) == reading.file
        if reading.file
        else text is not None and sources.digest(text) == reading.text
    )
    if not is_same:
        raise _Problem("the file at that address does not hold what was read: stage it as another source")
    return text is None


def _with(item: ReportItem, cited: Mapping[int, Citation]) -> ReportItem:
    if isinstance(item, Directive):
        return Directive(item.line, item.kind, **{**item.fields, **({"citation": cited[item.line]} if cited else {})})
    provenance = item.provenance
    if (first := cited.get(item.line + 1)) is not None and provenance.citation is not None:
        provenance = Provenance.imported(first)
    tail = [(line, Note.also_in(cited[line]) if line in cited else t) for line, t in item.tail]
    return NewEntry(item.line, item.placeholder, item.headline, provenance, item.body, tail, flaw_type=item.flaw_type)


def _bytes(file: Path) -> bytes:
    try:
        return file.read_bytes()
    except (OSError, ValueError):
        raise _Problem(f"the file {file} cannot be read") from None


def _decoded(data: bytes) -> str | None:
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def _not_empty(text: str) -> str:
    if not text.strip():
        raise _Problem("its text is empty")
    return text
