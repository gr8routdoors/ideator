"""What a session start says of the sources of the selected idea, once for each change (idea-sources.md,
"Has a source changed?")."""

from __future__ import annotations

from collections.abc import Iterable
from typing import NamedTuple

from . import comparing, plain, sources, state
from .document import Idea
from .store import Store

MAX_NAMED = 5
MAX_NAME = 80
MAX_BYTES = 2_000_000  # of a file, so that no session waits for a large one


class RestsOn(NamedTuple):
    """What an entry rests on."""

    entry: str
    source: str
    name: str

    def __str__(self) -> str:
        return f"{self.entry}, {self.source}, {self.name}"


class News(NamedTuple):
    """What the person has not been told yet."""

    line: str = ""
    told: dict[str, list[str]] | None = None  # what to note once they have been, when it is not what is noted


def news(store: Store, idea: Idea) -> News:
    now = _raised(store, idea)
    told = state.told(store.state_dir, store.ideas_dir, idea.id)
    new = [passage for passage, as_it_is in now.items() if told.get(str(passage)) != as_it_is]
    telling = {str(passage): as_it_is for passage, as_it_is in now.items()}
    return News(_line(idea.id, new) if new else "", telling if telling != told else None)


def _raised(store: Store, idea: Idea) -> dict[RestsOn, list[str]]:
    """Each passage that is not as a citation has it: the hash that each place of that name has now, or that
    it is gone."""
    found: dict[RestsOn, set[str]] = {}
    for entry, one in comparing.of(store, idea, limit=MAX_BYTES).standing():
        if one.is_raised:
            cited = one.citation.cited
            found.setdefault(RestsOn(entry, cited.source, cited.passage), set()).update(one.pins() or [sources.GONE])
    return {passage: sorted(as_it_is) for passage, as_it_is in found.items()}


def _line(idea_id: str, new: Iterable[RestsOn]) -> str:
    entries: dict[tuple[str, str], list[str]] = {}
    for passage in new:
        entries.setdefault((passage.source, passage.name), []).append(passage.entry)
    named = [f"what {_rests(those)} on in {source} ({_shown(name)})" for (source, name), those in entries.items()]
    more = len(named) - MAX_NAMED
    rest = f"; and {more} more: `idea sources {idea_id}` lists them" if more > 0 else "."
    return f"Sources of {idea_id} changed: {'; '.join(named[:MAX_NAMED])}{rest}"


def _shown(name: str) -> str:
    """The name that a citation gives, which anyone who can commit can write."""
    shown = plain.shown(name)
    return shown if len(shown) <= MAX_NAME else shown[:MAX_NAME] + "…"


def _rests(entries: list[str]) -> str:
    if len(entries) == 1:
        return f"{entries[0]} rests"
    return f"{', '.join(entries[:-1])} and {entries[-1]} rest"
