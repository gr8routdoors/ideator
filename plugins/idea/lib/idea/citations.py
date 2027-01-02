"""Sources and citations, as an idea file, a report and a staging file write them (G§3, G§9, G§10,
G§13): what each line holds, read and written again.

A **source** says what a document is and where it was last read. A **citation** says which passage
of a source an entry rests on, with the passage's hash, the day it was read, and the reason.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Mapping, Sequence
from typing import NamedTuple

from . import addresses
from .freetext import DATE, NUM, SEP, free_text_error, headline_error, valid_date

SOURCE_ID_RE = re.compile(rf"^S-{NUM}$")
STAGED_ID_RE = re.compile(rf"^S-new{NUM}$")
SOURCE_HEADING_RE = re.compile(rf"^\*\*(S-(?:new)?{NUM}) — (.*)\*\*$")
FIELD_RE = re.compile(r"^\*(address|also at|type|same as|read):\* (.*)$")
TYPE_RE = re.compile(r"^(?P<name>[a-z][a-z0-9_]*)(?: · (?P<media>[^\s/]+/[^\s/]+))?(?P<generated> · generated)?$")
UNKNOWN_TYPE = "unknown"
GENERATED = " · generated"
NOT_RECORDED = "none · not recorded"

PIN = r"(?:file )?sha256:[0-9a-f]{16}"
PIN_RE = re.compile(rf"^{PIN}$")
IN_PLACE_OF = "in place of "
# What a reason may not start with, because it would be read as the part before it.
NOT_A_REASON_RE = re.compile(rf"^(?:(?:file )?sha256:|{IN_PLACE_OF}S-)")

COPY_NAME = r"[0-9a-f]{64}"
MARK = rf"(?:{addresses.NOT_ON_REMOTE}|{addresses.DEFAULT_UNKNOWN}|default branch taken to be {addresses.NAME})"
READ_RE = re.compile(
    rf"^(?P<date>{DATE}) · text sha256:(?P<text>{COPY_NAME})(?: · file sha256:(?P<file>{COPY_NAME}))?"
    rf"(?P<given> · given)?(?P<marks>(?: · {MARK})*)$"
)


class BadSource(ValueError):
    """A source or a citation that is not as the grammar has it; `line` is where, from 0."""

    def __init__(self, message: str, line: int = 0) -> None:
        super().__init__(message)
        self.message = message
        self.line = line


# ------------------------------------------------------------------ citations


class Cited(NamedTuple):
    """What a citation points at."""

    source: str  # S-n, S-newN in a staged one, or a document's name from before release 5
    passage: str
    pin: str | None  # None for one from before release 5, and in a report

    def __str__(self) -> str:
        return f"{self.source}, {self.passage}" + (f"{SEP}{self.pin}" if self.pin else "")


class Citation(NamedTuple):
    cited: Cited
    date: str = ""  # when the source was read
    reason: str = ""
    in_place_of: Cited | None = None

    @property
    def names_document(self) -> bool:
        """Whether it is in the form of before release 5, with a document's name for the source."""
        return not is_source(self.cited.source)

    def with_sources(self, names: Mapping[str, str]) -> Citation:
        """With each source that `names` has under its new name."""
        cited = self.cited._replace(source=names.get(self.cited.source, self.cited.source))
        old = self.in_place_of
        return self._replace(cited=cited, in_place_of=old and old._replace(source=names.get(old.source, old.source)))

    def render(self) -> str:
        replaced = f"{IN_PLACE_OF}{self.in_place_of}" if self.in_place_of else ""
        return SEP.join(part for part in (str(self.cited), self.date, replaced, self.reason) if part)


def is_source(name: str) -> bool:
    return bool(SOURCE_ID_RE.match(name) or STAGED_ID_RE.match(name))


def is_staged(name: str) -> bool:
    return bool(STAGED_ID_RE.match(name))


def compared(citations: Sequence[Citation]) -> list[Citation]:
    """An entry's citations that no later one has taken the place of, in their order."""
    out: list[Citation] = []
    for citation in citations:
        if citation.in_place_of is not None:
            out = [c for c in out if c.cited != citation.in_place_of]
        out.append(citation)
    return out


def carried(citations: Sequence[Citation]) -> list[Citation]:
    """What goes along when an entry's citations go to another entry: those still compared, and they
    take the place of none there."""
    return [c._replace(in_place_of=None) for c in compared(citations)]


def origins(citations: Sequence[Citation]) -> list[str]:
    """The sources that an entry's first citation, its provenance, names now: its own, or those of the
    citations that took its place."""
    line = {citations[0].cited}
    for citation in citations[1:]:
        if citation.in_place_of in line:
            line.add(citation.cited)
    return list(dict.fromkeys(c.cited.source for c in compared(citations) if c.cited in line))


def replacement_error(citation: Citation, earlier: Sequence[Citation]) -> str | None:
    """Why a citation cannot take the place of the one it names, when `earlier` are those that its
    entry had before this import (idea-sources.md, "Citing again")."""
    replaced = citation.in_place_of
    if replaced is None:
        return None
    if replaced == citation.cited:
        return f"{replaced} is as it was: leave out 'in place of', and the citation is one more reason"
    if all(c.cited != replaced for c in compared(earlier)):
        return f"the entry has no citation '{replaced}' that still counts, so nothing takes its place"
    return None


def parse_citation(text: str, *, dated: bool = True) -> Citation:
    """A citation as any of the files has it. A `cite` in a report has no date."""
    parts = text.split(SEP)
    cited = _cited(parts)
    date = parts.pop(0) if dated and parts else ""
    if dated and not valid_date(date):
        raise BadSource("a citation must have the date it was read after its passage")
    replaced = None
    if parts and parts[0].startswith(f"{IN_PLACE_OF}S-"):
        parts[0] = parts[0][len(IN_PLACE_OF) :]
        replaced = _cited(parts)
    reason = parts.pop(0) if parts else ""
    if parts:
        raise BadSource("a reason must not contain ' · '")
    if reason and (err := reason_error(reason)):
        raise BadSource(err)
    return Citation(cited, date, reason, replaced)


def _cited(parts: list[str]) -> Cited:
    """`<source>, <passage>` and the hash when one follows, taken from the front of `parts`."""
    source, comma, passage = parts.pop(0).partition(", ")
    if not comma or free_text_error(source, "a source") or free_text_error(passage, "a passage"):
        raise BadSource("a citation starts with '<source>, <passage>'")
    return Cited(source, passage, parts.pop(0) if parts and PIN_RE.match(parts[0]) else None)


def reason_error(reason: str) -> str | None:
    if NOT_A_REASON_RE.match(reason):
        return f"a reason must not start with a hash or '{IN_PLACE_OF}S-'"
    return free_text_error(reason, "a reason")


def filed_error(citation: Citation) -> str | None:
    """What is wrong with a citation in an idea file: the hash and the reason come together, and
    neither is there in one from before release 5."""
    if citation.cited.pin is None:
        return "a citation with a reason must have a hash" if citation.reason or citation.in_place_of else None
    if citation.names_document:
        return f"a citation with a hash must name a source, S-n, not '{citation.cited.source}'"
    return None if citation.reason else "a citation with a hash must have a reason"


# ------------------------------------------------------------------ sources


class Source:
    """A document that entries cite, and where it was last read."""

    def __init__(
        self, ident: str, title: str, address: str, kind: str = UNKNOWN_TYPE, also_at: Collection[str] = ()
    ) -> None:
        self.id = ident
        self.title = title
        self.address = address
        self.kind = kind  # its type, then its media type, then `generated`
        self.also_at = list(also_at)

    @property
    def number(self) -> int:
        return int(self.id.rsplit("-", 1)[1])

    def __str__(self) -> str:
        return f"{self.title} ({self.id})"

    def fields(self) -> list[tuple[str, str]]:
        return [("address", self.address), *(("also at", a) for a in self.also_at), ("type", self.kind)]

    def render(self) -> list[str]:
        return [f"**{self.id} — {self.title}**", *(f"*{name}:* {value}" for name, value in self.fields())]


class Reading(NamedTuple):
    """What the writer notes when it reads a staged source."""

    date: str
    text: str  # the 64 digits of its text, which name the copy
    file: str | None = None  # those of the file, when it is not text
    given: bool = False  # the agent gave the text, and the writer cannot tell where it is from
    marks: tuple[str, ...] = ()  # what Effects say after its address

    def render(self) -> str:
        parts = [self.date, f"text sha256:{self.text}", f"file sha256:{self.file}" if self.file else ""]
        return SEP.join(part for part in (*parts, "given" if self.given else "", *self.marks) if part)


class StagedSource(Source):
    """A document that an import read. In a report its address is as it was given; in a staging file
    it is in the stored form, and `reading` is there."""

    def __init__(self, ident: str, title: str, address: str, kind: str, same_as: str | None = None) -> None:
        super().__init__(ident, title, address, kind)
        self.same_as = same_as
        self.reading: Reading | None = None

    @property
    def number(self) -> int:
        return int(self.id[len("S-new") :])

    def fields(self) -> list[tuple[str, str]]:
        out = super().fields()
        if self.same_as:
            out.append(("same as", self.same_as))
        if self.reading:
            out.append(("read", self.reading.render()))
        return out


def address_error(address: str) -> str | None:
    """What is wrong with an address in a file. Whether it is as the writer would store it is `check`'s."""
    if addresses.PATH_NAME_RE.match(address):
        return None
    if address.startswith(addresses.NONE):
        return free_text_error(address[len(addresses.NONE) :], f"what follows '{addresses.NONE}'")
    if addresses.URL_RE.match(address):
        return None
    return "an address must be a path in backticks, a URL with no space, or 'none · ' and where the text came from"


def type_error(kind: str) -> str | None:
    if TYPE_RE.match(kind):
        return None
    return "a type must be a lowercase word, then a media type when it is known: 'wiki_page · text/html'"


def is_generated(kind: str) -> bool:
    return kind.endswith(GENERATED)


def _fields(chunk: Sequence[str], order: str, expected: str) -> dict[str, list[str]]:
    """The values of a source's lines by name; `order` is a pattern for the names in their order."""
    found: dict[str, list[str]] = {}
    names: list[str] = []
    for at, line in enumerate(chunk, start=1):
        m = FIELD_RE.match(line)
        if m is None or not m[2]:
            raise BadSource(f"'{line}' is not a line of a source: {expected}", at)
        names.append(m[1])
        found.setdefault(m[1], []).append(m[2])
    if not re.match(rf"^{order}$", ",".join(names)):
        raise BadSource(f"a source has these lines, in this order: {expected}")
    return found


def _heading(line: str, *, staged: bool) -> tuple[str, str]:
    m = SOURCE_HEADING_RE.match(line)
    if m is None:
        raise BadSource("a source starts with '**S-n — <title>**'")
    if is_staged(m[1]) != staged:
        raise BadSource("a staged source is headed by S-newN" if staged else "a source is headed by S-n, not S-newN")
    if err := headline_error(m[2], "a source's title"):
        raise BadSource(err)
    return m[1], m[2]


def parse_source(chunk: Sequence[str]) -> Source:
    """A source of an idea file: its heading and its lines."""
    ident, title = _heading(chunk[0], staged=False)
    found = _fields(chunk[1:], "address(,also at)*,type", "*address:*, any number of *also at:*, *type:*")
    for at, address in enumerate((*found["address"], *found.get("also at", ())), start=1):
        if err := address_error(address):
            raise BadSource(err, at)
    kind = _kind(found, chunk)
    return Source(ident, title, found["address"][0], kind, found.get("also at", ()))


def parse_reported_source(chunk: Sequence[str]) -> StagedSource:
    """A staged source of a report, its address as it was given."""
    return _staged(chunk, _fields(chunk[1:], "address,type(,same as)?", "*address:*, *type:*, then *same as:* if any"))


def parse_staged_source(chunk: Sequence[str]) -> StagedSource:
    """A staged source of a staging file, with what the writer noted."""
    expected = "*address:*, *type:*, *same as:* if any, then *read:*"
    found = _fields(chunk[1:], "address,type(,same as)?,read", expected)
    source = _staged(chunk, found)
    if err := address_error(source.address):
        raise BadSource(err, 1)
    m = READ_RE.match(found["read"][0])
    if m is None or not valid_date(m["date"]):
        raise BadSource(
            "*read:* must be '<date> · text sha256:<64 digits>', then what else the writer notes", len(chunk) - 1
        )
    marks = tuple(m["marks"].split(SEP)[1:])
    source.reading = Reading(m["date"], m["text"], m["file"], bool(m["given"]), marks)
    return source


def _staged(chunk: Sequence[str], found: Mapping[str, list[str]]) -> StagedSource:
    ident, title = _heading(chunk[0], staged=True)
    same_as = found.get("same as", [None])[0]
    if same_as is not None and not SOURCE_ID_RE.match(same_as):
        raise BadSource(f"*same as:* names a source of the idea, S-n, not '{same_as}'", 3)
    return StagedSource(ident, title, found["address"][0], _kind(found, chunk), same_as)


def _kind(found: Mapping[str, list[str]], chunk: Sequence[str]) -> str:
    kind = found["type"][0]
    if err := type_error(kind):
        raise BadSource(err, next(at for at, line in enumerate(chunk) if line.startswith("*type:*")))
    return kind


# ------------------------------------------------------------------ the sources of an idea


def by_name(sources: Sequence[Source], name: str) -> list[Source]:
    """The sources that a number, a title or an address names."""
    numbered = [s for s in sources if s.id == name]
    if numbered:
        return numbered
    return [s for s in sources if name == s.title or has_address(s, name)]


def has_address(source: Source, address: str) -> bool:
    """Whether it is the source's, or was. A path is also known without its backticks."""
    known = (source.address, *source.also_at)
    return any(a in (address, f"`{address}`") or addresses.same(a, address) for a in known)


def next_number(sources: Sequence[Source]) -> int:
    return max((s.number for s in sources), default=0) + 1
