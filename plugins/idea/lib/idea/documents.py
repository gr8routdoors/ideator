"""Reading a document (idea-sources.md, "Reading a source"): what the writer opens itself, and what
the agent gives with `--source` and `--file`."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import NamedTuple

from . import addresses, gitutil, index, sources
from .citations import Source


class CannotRead(ValueError):
    """Why a document cannot be read, or not from what was given."""


class CannotOpen(CannotRead):
    """The file is there, or was, and the system does not let the writer read it."""


class Documents(NamedTuple):
    """What the agent gives, as (source, path): texts with `--source`, documents with `--file`."""

    texts: Sequence[tuple[str, str]] = ()
    files: Sequence[tuple[str, str]] = ()

    def names(self) -> set[str]:
        return {name for name, _path in (*self.texts, *self.files)}


class Workplace(NamedTuple):
    """Where the writer works."""

    root: Path  # what a path in an address starts from
    ideas: Path

    def is_scratch(self, file: Path) -> bool:
        return _holds(self.ideas / index.SCRATCH, file)

    def is_ideas(self, file: Path) -> bool:
        return _holds(self.ideas, file)


def _holds(folder: Path, file: Path) -> bool:
    return gitutil.real_path(folder) in gitutil.real_path(file).parents


class Document(NamedTuple):
    """What was read of a document."""

    text: str | None  # None when all there is of it is a file that is not text
    given: bool  # by the agent, and the writer cannot tell where it is from
    digits: str | None = None  # the 64 digits of the file, when the writer had it
    is_file_text: bool = True

    @property
    def file(self) -> str | None:
        """The 64 digits of a file that is not text."""
        return None if self.is_file_text else self.digits


def read(source: Source, file: Path | None, documents: Documents, place: Workplace) -> Document | None:
    """Read a source: `file` when the writer can open it, else what the agent gives of it. None when
    there is neither."""
    text, document = dict(documents.texts).get(source.id), dict(documents.files).get(source.id)
    if file is not None:
        return _opened(file, text, document)
    if document is not None:
        return _given(source, Path(document), text, place)
    return Document(_text_of(text), given=True) if text is not None else None


def _opened(file: Path, text: str | None, document: str | None) -> Document:
    data = read_bytes(file)
    own = decoded(data)
    if own is not None:
        if text is not None or document is not None:
            raise CannotRead("the writer reads this file itself: leave --source and --file out")
        return Document(own, given=False, digits=sources.digest_of_file(data))
    if document is not None:
        raise CannotRead("the writer opens this file itself: leave --file out, and give its text with --source")
    return _not_text(data, text, given=text is not None)


def _given(source: Source, file: Path, text: str | None, place: Workplace) -> Document:
    if source.address.startswith(addresses.NONE):
        raise CannotRead("a text with no address has no file: give it with --source alone")
    data = read_bytes(file)
    own = decoded(data)
    is_scratch = place.is_scratch(file)
    if own is None:
        return _not_text(data, text, given=text is not None or is_scratch)
    if text is not None:
        raise CannotRead("--file gives a text file, which is its text: leave --source out")
    return Document(not_empty(own), given=is_scratch, digits=sources.digest_of_file(data))


def _not_text(data: bytes, text: str | None, *, given: bool) -> Document:
    read = _text_of(text) if text is not None else None
    return Document(read, given=given, digits=sources.digest_of_file(data), is_file_text=False)


def _text_of(path: str) -> str:
    text = decoded(read_bytes(Path(path)))
    if text is None:
        raise CannotRead("the file that --source gives is not text in UTF-8")
    return not_empty(text)


def read_bytes(file: Path) -> bytes:
    try:
        return file.read_bytes()
    except (OSError, ValueError):
        raise CannotOpen(f"the file {file} cannot be read") from None


def holds(data: bytes, text: str, file: str | None) -> bool:
    """Whether a file with these bytes is what was read, by the digests noted then: of its text, and of
    the file when it was not text."""
    if file is not None:
        return sources.digest_of_file(data) == file
    own = decoded(data)
    return own is not None and sources.digest(own) == text


def decoded(data: bytes) -> str | None:
    """The text that a file holds, each line ending in a line feed alone, or None when it holds none."""
    try:
        return data.decode("utf-8").replace("\r\n", "\n")
    except UnicodeDecodeError:
        return None


def not_empty(text: str) -> str:
    if not text.strip():
        raise CannotRead("its text is empty")
    return text
