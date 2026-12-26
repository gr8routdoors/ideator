"""Citations from before release 5, which have a document's name where a source belongs
(idea-sources.md, "Migrating existing ideas"): the source that each name is, and the citations
rewritten to it. What is given here is changed in memory; saving it is the caller's.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Optional

from . import citations
from .citations import Citation, Source
from .document import Idea
from .freetext import headline_error

AddressOf = Callable[[str], Optional[str]]


def give_sources(idea: Idea, address_of: AddressOf) -> int:
    """Turn every old citation into one of a source of the idea, and return how many sources that
    added. A name that is no source yet becomes one, titled with the name, with the address that
    `address_of` finds for it (`addresses.of_name`)."""
    names: dict[str, str] = {}
    before = len(idea.sources)
    for citation in idea.old_citations():
        name = citation.cited.source
        if name not in names:
            names[name] = (_known(idea.sources, name, address_of) or _added(idea.sources, name, address_of)).id
    _rewrite(idea, names)
    return len(idea.sources) - before


def read_with(idea: Idea, sources: Sequence[Source], address_of: AddressOf) -> None:
    """Read a copy from before the upgrade as the migrated idea has it. A name that `sources` does
    not have stays: it belongs to an entry that has changed since."""
    names: dict[str, str] = {}
    for name in {citation.cited.source for citation in idea.old_citations()}:
        if source := _known(sources, name, address_of):
            names[name] = source.id
    _rewrite(idea, names)


def _known(sources: Sequence[Source], name: str, address_of: AddressOf) -> Source | None:
    """The source that a document's name is. The name may look like a source's number, and is none."""
    title = _title(name)
    for source in sources:
        if source.title == title or citations.has_address(source, name):
            return source
    address = address_of(name)
    return next((s for s in sources if citations.has_address(s, address)), None) if address else None


def _added(sources: list[Source], name: str, address_of: AddressOf) -> Source:
    address = address_of(name) or citations.NOT_RECORDED
    sources.append(Source(f"S-{citations.next_number(sources)}", _title(name), address))
    return sources[-1]


def _title(name: str) -> str:
    """The name, in backticks when a title cannot be written so: one does not end in an asterisk."""
    return f"`{name}`" if headline_error(name) else name


def _rewrite(idea: Idea, names: dict[str, str]) -> None:
    def renamed(citation: Citation) -> Citation:
        return citation.with_sources(names) if citation.cited.pin is None else citation

    for entry in idea.entries():
        entry.cite_with(renamed)
