"""The copies of source texts that merge records name for the sources of an idea (idea-sources.md,
"Keeping the text"): the text as an import read it, in the checkout that merged it."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any, NamedTuple

from . import matching, merged, review, sources, staging
from .apply import Refused
from .citations import Cited, Source
from .document import Idea
from .sources import Place, Text
from .stagingfile import Staging
from .store import Store, writing


class Copy(NamedTuple):
    """What a merge record says that an import read of a source."""

    record: Path
    source: str  # its number then, which can be another source's on another branch
    title: str
    text: str
    file: str | None


class CitedPassage(NamedTuple):
    text: Text
    places: list[Place]


class Kept:
    """The copies of an idea's sources, those of the last import first."""

    def __init__(self, store: Store, idea: Idea) -> None:
        self.ideas = store.ideas_dir
        self.idea = idea
        self.titles = [source.title for source in idea.sources]
        self.copies = list(_copies(store, idea.id))
        self._texts: dict[str, Text | None] = {}

    def of(self, source: Source) -> list[Copy]:
        """A source is found by its title, which never changes; by its number too when two have that title."""
        is_shared = self.is_shared(source)
        return [c for c in self.copies if c.title == source.title and (not is_shared or c.source == source.id)]

    def is_shared(self, source: Source) -> bool:
        """Whether another source of the idea has its title too."""
        return self.titles.count(source.title) > 1

    def newest(self, source: Source) -> Path | None:
        whole = (copy.text for copy in self.of(source) if self._text(copy.text) is not None)
        return next((sources.copy_path(self.ideas, text) for text in whole), None)

    def as_read(self, source: Source, cited: Cited) -> CitedPassage | None:
        """The text that a citation was made from, and where its passage is in it."""
        for copy in self.of(source):
            text = self._text(copy.text)
            if text is None or cited.pin is None:
                continue
            if cited.pin.startswith(sources.FILE_PIN):
                is_read = copy.file is not None and sources.pin_of_file(copy.file) == cited.pin
                places = text.places(cited.passage) if is_read else []
            else:
                places = [place for place in text.places(cited.passage) if text.pin(place) == cited.pin]
            if places:
                return CitedPassage(text, places)
        return None

    def _text(self, name: str) -> Text | None:
        if name not in self._texts:
            text = sources.find(self.ideas, name)
            self._texts[name] = Text(text) if text is not None else None
        return self._texts[name]


def _copies(store: Store, idea_id: str) -> Iterator[Copy]:
    """What each merge record of the idea names, the last import first. Release 4's records name no copy."""
    for import_id, folder in reversed(merged.folders(store)):
        record = merged.read_record(store, import_id) or {}
        if record.get("target") == idea_id:
            for row in record.get("sources", ()):
                if "text" in row:
                    yield Copy(folder, row["source"], row["title"], row["text"], row.get("file"))


def forget(store: Store, idea_id: str, name: str) -> dict[str, Any]:
    """`idea sources IDEA-NNN --forget S-n`: delete every copy that the imports merged into the idea have of
    the source, and the bundles of those imports, which can hold its text."""
    with writing(store) as session:
        idea, _path = session.load(idea_id)
        source = idea.source(name)
        if source is None:
            raise Refused(f"{idea_id} has no source {name}", f"`idea sources {idea_id}` lists them")
        if damaged := merged.unreadable(store):
            raise Refused(
                f"the record of {damaged[0]} cannot be read, so whether it names the text of {name} cannot be told",
                f"`idea undo {damaged[0]} --forget` deletes that record; then forget the text",
            )
        kept = Kept(store, idea)
        texts = _merged_texts(store, kept, source)
        _refuse_waiting(store, kept, source, {text for read in texts.values() for text in read})
        _refuse_reviewed(store, idea_id, name)
        for folder in texts:
            for bundle in (folder / merged.UNDO / merged.STAGING_RECORD).glob("bundle-*.md"):
                bundle.unlink()
        deleted = sources.forget(store.ideas_dir, {text for read in texts.values() for text in read})
    return {"ok": True, "idea": idea_id, "source": name, "deleted": deleted}


def _merged_texts(store: Store, kept: Kept, source: Source) -> dict[Path, set[str]]:
    """{the record of an import merged into the idea: the texts that it read of the source}, one that nothing
    cites included, which only the staging file kept for a quick undo names."""
    out: dict[Path, set[str]] = {}
    for copy in kept.of(source):
        out.setdefault(copy.record, set()).add(copy.text)
    for import_id, folder in merged.folders(store):
        staged = folder / merged.UNDO / merged.STAGING
        if (merged.read_record(store, import_id) or {}).get("target") == kept.idea.id and staged.is_file():
            st = staging.parse_staging_or_none(staged.read_text(encoding="utf-8", errors="replace"))
            if st is None:
                raise Refused(
                    f"the staging file kept with {import_id} cannot be read, so which texts it names cannot be told",
                    f"`idea undo {import_id} --forget` deletes it; then forget the text",
                )
            if texts := _texts_read(kept, source, st):
                out.setdefault(folder, set()).update(texts)
    return out


def _texts_read(kept: Kept, source: Source, st: Staging) -> set[str]:
    """The texts that an import into the idea read of the source, whether or not one of its items cites it."""
    return {
        staged.reading.text
        for staged in st.sources
        if staged.reading is not None
        and (
            staged.same_as == source.id
            or matching.at([source], staged.address) is not None
            or (staged.title == source.title and not kept.is_shared(source))
        )
    }


def _refuse_waiting(store: Store, kept: Kept, source: Source, copies: set[str]) -> None:
    """Refuse while a waiting import uses one of the copies or read the source itself, or while a waiting
    hostile review of the idea was given the source: it keeps the texts in its own record."""
    for import_id, path in staging.staging_files(store):
        text = path.read_text(encoding="utf-8", errors="replace")
        st = staging.parse_staging_or_none(text)
        if st is None:
            raise Refused(
                f"{import_id} cannot be read, so whether it uses the text of {source.id} cannot be told",
                f"`idea check {import_id}` says what is wrong; mend it or `idea discard {import_id}` first",
            )
        is_of_idea = st.target == kept.idea.id
        given = staging.source_copies(review.record_dir(store, import_id)) if is_of_idea else ()
        reads = is_of_idea and bool(_texts_read(kept, source, st))
        if reads or source.id in given or any(copy in text for copy in copies):
            raise Refused(
                f"{import_id} is waiting and uses the text of {source.id}",
                f"merge it or `idea discard {import_id}`, then forget the text",
            )


def _refuse_reviewed(store: Store, idea_id: str, name: str) -> None:
    """A hostile review's record keeps the texts it was given after the merge, for a quick undo."""
    for import_id, folder in merged.folders(store):
        record = merged.read_record(store, import_id) or {}
        if record.get("target") == idea_id and name in staging.source_copies(
            folder / merged.UNDO / merged.STAGING_RECORD
        ):
            raise Refused(
                f"the record of the hostile review {import_id} keeps the text of {name}",
                f"`idea undo {import_id} --forget` deletes that record; then forget the text",
            )
