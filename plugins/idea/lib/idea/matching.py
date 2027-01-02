"""Which source of an idea each document that an import read is, or becomes (idea-sources.md,
"Matching a staged source at the merge")."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from types import MappingProxyType
from typing import Any, NamedTuple
from urllib.parse import unquote, urlsplit

from . import addresses
from .citations import GENERATED, NOT_RECORDED, UNKNOWN_TYPE, Source, StagedSource, is_generated
from .citations import next_number as next_source_number
from .freetext import SEP

FILE_NAME_RE = re.compile(r"^[^/\s](?:[^/]*[^/\s])?\.[A-Za-z0-9]{1,10}$")


class BadMatch(ValueError):
    """A staged source that cannot be the source its `same as` names."""

    def __init__(self, staged: StagedSource, message: str) -> None:
        super().__init__(message)
        self.staged = staged.id
        self.message = message


class SourceMatch(NamedTuple):
    """The source of the target that a staged source is, or becomes."""

    staged: str
    source: str
    known: bool
    # What a new one shares with an earlier source, `same file name as S-1`, and the title of a known
    # one that had another address until now. Nothing for the rest.
    like: str
    address: str
    marks: tuple[str, ...]

    def render(self) -> str:
        shown = " as " if self.known else ", "
        how = ("known" if self.known else "new") + (f"{shown}{self.like}" if self.like else "")
        return SEP.join([f"{self.staged} → {self.source} ({how})", self.address, *self.marks])

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "staged": self.staged,
            "source": self.source,
            "how": "known" if self.known else "new",
            "address": self.address,
        }
        if self.like:
            out["title" if self.known else "like"] = self.like
        if self.marks:
            out["marks"] = list(self.marks)
        return out

    def shown(self) -> tuple[str, ...]:
        """What the person saw of it, without what may differ when only a number has changed."""
        return (self.staged, *((self.source, self.like) if self.known else ("new",)), self.address)


def match_sources(
    sources: list[Source], staged: Sequence[StagedSource], last_read: Mapping[str, str] = MappingProxyType({})
) -> list[SourceMatch]:
    """Match each staged source with one of `sources`, those already matched included, and update
    `sources` with it: a known one with where it was read last, a new one added. `last_read` is the
    day that each source of the idea was last read."""
    return [_match(sources, s, last_read) for s in staged]


def _match(sources: list[Source], staged: StagedSource, last_read: Mapping[str, str]) -> SourceMatch:
    marks = staged.reading.marks if staged.reading else ()
    known = _known(sources, staged)
    if known is None:
        like = _like(sources, staged)
        source = Source(f"S-{next_source_number(sources)}", staged.title, staged.address, staged.kind)
        sources.append(source)
        return SourceMatch(staged.id, source.id, known=False, like=like, address=staged.address, marks=marks)
    title = "" if at([known], staged.address) else known.title
    is_later = staged.reading is None or staged.reading.date >= last_read.get(known.id, "")
    _read_again(known, staged, is_later=is_later)
    return SourceMatch(staged.id, known.id, known=True, like=title, address=staged.address, marks=marks)


def at(sources: Sequence[Source], address: str) -> Source | None:
    """The source that is, or was, at this address. An address that starts with `none` or `file:` is no
    source's, because two documents can have it."""
    return next((s for s in sources if any(addresses.same(a, address) for a in (s.address, *s.also_at))), None)


def _known(sources: Sequence[Source], staged: StagedSource) -> Source | None:
    at_address = at(sources, staged.address)
    if staged.same_as is None:
        return at_address
    named = next((s for s in sources if s.id == staged.same_as), None)
    if named is None:
        raise BadMatch(staged, f"{staged.id} is said to be the same as {staged.same_as}, which the idea does not have")
    if at_address is not None and at_address is not named:
        raise BadMatch(
            staged, f"{staged.id} is said to be the same as {named.id}, but its address is that of {at_address}"
        )
    return named


def _read_again(source: Source, staged: StagedSource, *, is_later: bool) -> None:
    """What the source becomes when a document that was read turns out to be it. Its address is where
    it was read last, so that of a reading from before is only one that it also had."""
    if _type_name(source) == UNKNOWN_TYPE:
        source.kind = staged.kind + (GENERATED if is_generated(source.kind) and not is_generated(staged.kind) else "")
    elif is_generated(staged.kind) and not is_generated(source.kind):
        source.kind += GENERATED
    if staged.address.startswith(addresses.NONE) and source.address != NOT_RECORDED:
        return
    if not is_later and source.address != NOT_RECORDED:
        if at([source], staged.address) is None:
            source.also_at.append(staged.address)
        return
    earlier = [source.address, *source.also_at]
    source.address = staged.address
    source.also_at = [a for a in earlier if a != NOT_RECORDED and not _one_address(a, staged.address)]


def _type_name(source: Source) -> str:
    return source.kind.partition(SEP)[0]


def _one_address(one: str, other: str) -> bool:
    return one == other or addresses.same(one, other)


def _like(sources: Sequence[Source], staged: StagedSource) -> str:
    """What a new source shares with an earlier one, so that the agent looks whether it is that one."""
    names = _file_names(staged)
    for source in sources:
        if names & _file_names(source):
            return f"same file name as {source.id}"
    for source in sources:
        if source.title == staged.title:
            return f"same title as {source.id}"
    return ""


def _file_names(source: Source) -> set[str]:
    """The names of the file that it is, or was: from its addresses, and its title when that is one."""
    named = [source.title.rpartition("/")[2], *(_last_part(a) for a in (source.address, *source.also_at))]
    return {name for name in named if FILE_NAME_RE.match(name)}


def _last_part(address: str) -> str:
    if address.startswith(addresses.NONE):
        return address[len(addresses.NONE) :].rpartition("/")[2]
    if path := addresses.PATH_NAME_RE.match(address):
        return path[1].rpartition("/")[2]
    if file := addresses.read(address):
        return file.path.rpartition("/")[2]
    return unquote(urlsplit(address).path.rpartition("/")[2])
