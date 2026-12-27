"""What the texts that an import read say now of the entries the idea has (idea-sources.md, "What a
new reading changes")."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence
from pathlib import Path
from typing import NamedTuple

from . import citations, sources
from .citations import Citation, Reading, StagedSource
from .document import Entry, Idea
from .matching import SourceMatch
from .sources import State, Text
from .stagingfile import Staging

DIFFERS = {sources.CHANGED: "has changed", sources.GONE: "is no longer there"}


class Reread(NamedTuple):
    """A citation of a source that an import read again, by what was read."""

    entry: Entry
    citation: Citation
    staged: StagedSource
    state: State


def text_of(ideas: Path, st: Staging, source: StagedSource) -> Text | None:
    """The text of a staged source as it was read, or None when this checkout does not have it."""
    if source.reading is None:
        return None
    name = source.reading.text
    text = st.texts[name] if name in st.texts else sources.find(ideas, name)
    return Text(text) if text is not None else None


def read_again(st: Staging, matches: Iterable[SourceMatch]) -> dict[str, StagedSource]:
    """{source of the idea: the staged source that read it last}, for each that was there before."""
    last = {match.source: st.source(match.staged) for match in matches if match.known}
    return {ident: staged for ident, staged in last.items() if staged is not None}


def reread(idea: Idea, st: Staging, matches: Iterable[SourceMatch], ideas: Path) -> Iterator[Reread]:
    """Each citation of a standing entry of `idea`, the target as it would be after the merge, whose
    source the import read again."""
    last = read_again(st, matches)
    texts = {ident: text_of(ideas, st, staged) for ident, staged in last.items()}
    for entry in idea.entries():
        if not idea.is_standing(entry.id):
            continue
        for citation in citations.compared(entry.passages()):
            staged = last.get(citation.cited.source)
            if staged is None or staged.reading is None:
                continue
            text = texts[citation.cited.source]
            state = sources.state(citation.cited.passage, citation.cited.pin, text, _file_of(staged.reading))
            if state is not None:
                yield Reread(entry, citation, staged, state)


def _file_of(reading: Reading) -> str | None:
    """The digits of the file that was read: none that a hash of a file has when the file was text, and None
    when the agent gave a text and there was no file to look at."""
    return reading.file or (None if reading.given else "")


def differing(idea: Idea, source: str, text: Text) -> list[str]:
    """What the standing entries that cite a source rest on and this text of it has no longer as it was."""
    out: list[str] = []
    for entry in idea.entries():
        if not idea.is_standing(entry.id):
            continue
        for citation in citations.compared(entry.passages()):
            if citation.cited.source == source:
                state = sources.state(citation.cited.passage, citation.cited.pin, text, None)
                if state is not None and state.name in DIFFERS:
                    out.append(_differs(entry, citation, state))
    return out


def _differs(entry: Entry, citation: Citation, state: State) -> str:
    return f"what {entry.id} rests on ({citation.cited.passage}) {DIFFERS[state.name]} · {citation.reason}"


def warnings(idea: Idea, st: Staging, matches: Sequence[SourceMatch], ideas: Path) -> list[str]:
    """The Effects' warnings: each passage that the import read differently, with the reason it was cited
    for, and the entries of which nobody can tell."""
    out: list[str] = []
    not_pinned: dict[str, list[str]] = {}
    for entry, citation, staged, state in reread(idea, st, matches, ideas):
        read = f"{staged.id}, {_read(idea, staged, citation.cited.source)}"
        if state.name == sources.NOT_PINNED:
            not_pinned.setdefault(read, []).append(entry.id)
        elif state.name in DIFFERS:
            out.append(f"{read}: {_differs(entry, citation, state)}")
    for read, entries in not_pinned.items():
        named = ", ".join(dict.fromkeys(entries))
        out.append(f"{read}: {named} cite it from before sources were pinned, so nobody can tell if that has changed")
    out += [
        f"{staged.id}: its text is no longer in this checkout, so what it changes cannot be told"
        for staged in read_again(st, matches).values()
        if text_of(ideas, st, staged) is None
    ]
    return out


def _read(idea: Idea, staged: StagedSource, source: str) -> str:
    """The day the text was read, and that of a later reading when the idea has one."""
    day = staged.reading.date if staged.reading else ""
    cited = (c.date for e in idea.entries() for c in e.passages() if c.cited.source == source)
    latest = max(cited, default=day)
    return f"read {day}" + (f" (the idea cites it as read {latest})" if latest > day else "")
