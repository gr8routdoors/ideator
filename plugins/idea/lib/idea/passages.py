"""The source passages of a staging file's bundle (idea-sources.md, "Hostile reviews, bundles and
withdrawing"): each source once, and each citation with its reason and the passage."""

from __future__ import annotations

import re
from collections.abc import Container, Mapping, Sequence
from pathlib import Path
from typing import NamedTuple

from . import sources
from .citations import Citation, Source
from .readings import text_of
from .sources import Place, Text
from .stagingfile import Staging

SOURCE_LIMIT = 400  # a source under 400 lines is held whole; the passages of a bundle are at most 400


class Wanted(NamedTuple):
    item: str
    citation: Citation


class _Block(NamedTuple):
    """A source with its citations: a heading, a line for each citation, and the texts under them."""

    heading: list[str]
    cited: list[str]
    texts: list[tuple[str, Sequence[str]]]  # (which lines they are, or nothing for the whole text, the lines)
    copy: str  # where its text can be read

    def lines(self) -> int:
        return sum(len(text) for _which, text in self.texts)


class Bundled(NamedTuple):
    """What the bundle of a staging file shows passages of."""

    st: Staging
    known: Mapping[str, Source]  # the target's sources, by number
    after: Mapping[str, str]  # {staged source: the number it has after the merge}
    ideas: Path
    folder: str  # the ideas folder, as the reviewer finds it


def wanted(st: Staging, entries: Container[str], changes: Container[str]) -> list[Wanted]:
    """Each citation of these staged entries and changes."""
    return [Wanted(item, c) for item, c in st.citations() if item in entries or item in changes]


def bundle_part(bundled: Bundled, cited: Sequence[Wanted]) -> list[str]:
    """Part 4 of a staging file's bundle (lines, without the heading)."""
    by_source: dict[str, list[Wanted]] = {}
    for one in cited:
        by_source.setdefault(one.citation.cited.source, []).append(one)
    blocks = [_block(bundled, name, those) for name, those in by_source.items()]
    whole = sum(block.lines() for block in blocks) <= SOURCE_LIMIT
    out: list[str] = [] if whole else ["The passages come to more than 400 lines. Read each in its copy.", ""]
    for block in blocks:
        out += _render(block, whole=whole)
    return out[:-1] if out else ["None."]


def _block(bundled: Bundled, name: str, cited: Sequence[Wanted]) -> _Block:
    source = bundled.st.source(name)
    if source is None or source.reading is None:
        known = bundled.known.get(name)
        heading = [f"### {name} · {known.title}", "", f"{known.address} · {known.kind}"] if known else [f"### {name}"]
        note = "(the idea has this citation; the import did not read the source again)"
        return _Block(heading, [f"{_line(one)} {note}" for one in cited], [], "")
    after = f", {bundled.after[name]} after the merge" if name in bundled.after else ""
    given = " · text given by the agent" if source.reading.given else ""
    heading = [f"### {name}{after} · {source.title}", "", f"{source.address} · {source.kind}{given}"]
    text = text_of(bundled.ideas, bundled.st, source)
    if text is None:
        return _Block(heading, [*(_line(one) for one in cited), "", "Its text is not in this checkout."], [], "")
    copy = f"{bundled.folder}/{sources.FOLDER}/{source.reading.text}.txt"
    places = {one.citation.cited.passage: _place(text, one.citation.cited.passage) for one in cited}
    lines = [_line(one, places[one.citation.cited.passage]) for one in cited]
    if text.count < SOURCE_LIMIT:
        return _Block(heading, lines, [("", text.lines[: text.count])], copy)
    found = dict.fromkeys(place for place in places.values() if place is not None)
    return _Block(heading, lines, [(str(place), text.lines[place.start : place.end]) for place in found], copy)


def _place(text: Text, passage: str) -> Place | None:
    return next(iter(text.places(passage)), None)


def _line(one: Wanted, place: Place | None = None) -> str:
    passage = one.citation.cited.passage
    at = f" ({place})" if place is not None and str(place) != passage else ""
    why = f" · why: {one.citation.reason}" if one.citation.reason else ""
    return f"- {one.item} · {passage}{at}{why}"


def _render(block: _Block, *, whole: bool) -> list[str]:
    out = [*block.heading, "", *block.cited, ""]
    if not whole and block.copy:
        return [*out, f"Its text: {block.copy}", ""]
    for which, text in block.texts:
        out += [*([f"{which}:", ""] if which else []), *fence(text), ""]
    return out


def fence(lines: Sequence[str]) -> list[str]:
    longest = max((len(run) for line in lines for run in re.findall(r"~+", line)), default=0)
    mark = "~" * max(3, longest + 1)
    return [mark + "text", *lines, mark]
