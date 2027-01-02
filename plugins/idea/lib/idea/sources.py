"""The texts behind an idea (idea-sources.md, Part A): finding a passage in a text, the pin of a
passage or a file, what became of a citation, and the copies of the texts in `.sources/`.

A passage is named in words (`lines 10–20`, a timestamp, a heading, an HTML ID, `whole document`,
or a place in a file that is not text), and one function finds it, for everything that needs one.
A pin is `sha256:` and the first 16 digits of the hash of the passage exactly as read, or
`file sha256:` and those of the bytes of a file that is not text.
"""

from __future__ import annotations

import hashlib
import html
import json
import os
import re
from bisect import bisect_right
from collections.abc import Iterable, Iterator
from functools import cached_property
from html.parser import HTMLParser
from itertools import accumulate
from pathlib import Path
from typing import NamedTuple

from . import gitutil, index

FOLDER = ".sources"
WHOLE = "whole document"
TEXT_PIN = "sha256:"
FILE_PIN = "file sha256:"
PIN_DIGITS = 16

LINES_RE = re.compile(r"^lines? (\d{1,9})(?:[–-](\d{1,9}))?$")
TIMESTAMP = r"\d{1,3}(?::\d{2}){1,2}"
TIME_RE = re.compile(rf"^({TIMESTAMP})(?: (.+))?$")
LEADING_MARKS = r"[^\w\n]*"  # what may stand before a timestamp in its line: "- ", "[", "**"
# The line the agent writes above the text it extracts from a page, a range of cells or a region.
NUMBER = r"\d+(?:\.\d+)?"
PLACE_RE = re.compile(rf"^(?:page \d+|cells (?:.+!)?[A-Z]+\d+(?::[A-Z]+\d+)?|region {NUMBER}(?:,{NUMBER}){{3}} %)$")
# A text is one HTML file when it starts as one. Then `#` begins no heading, and ``` no code block.
HTML_FILE_RE = re.compile(r"\s*(?:<!--.*?-->\s*)?<(?:!doctype html|html)\b", re.IGNORECASE | re.DOTALL)
# What can hide a heading, a timestamp or an ID: a fenced code block, also in a list or a quote; a
# comment; and what HTML takes as it is. Inline code is looked for to pass over what is in it.
FENCE = r"^(?:[ \t>]|[-*+][ \t]|\d{1,9}[.)][ \t])*(?P<fence>`{3,}(?=[^`\n]*$)|~{3,})"
RAW = r"<!--|<(?P<raw>pre|script|style)\b[^<>]*>"
HIDING_RE = re.compile(rf"{FENCE}|(?P<code>(?<!`)`[^`\n]+`)|{RAW}", re.IGNORECASE | re.MULTILINE)
HIDING_IN_HTML_RE = re.compile(rf"(?P<fence>(?!))|(?P<code>(?!))|{RAW}", re.IGNORECASE)
MARK_RE = re.compile(r"[`~<]")
# The byte order mark that some editors put first in a file can stand before a heading.
MARKDOWN_HEADING_RE = re.compile(r"[\n\ufeff](#{1,6})(?![^ \t\n])([^\n]*)")
# It ends at the next heading's tag, whatever that is, so that one left open takes no other with it.
HTML_HEADING_RE = re.compile(r"<h([1-6])\b[^<>]*>((?:(?!</?h[1-6]\b).)*)</h[1-6]\s*>", re.IGNORECASE | re.DOTALL)
TAG_RE = re.compile(r"<[^<>]+>")
EMPTY_ELEMENT_RE = re.compile(r"<(\w+)\b[^<>]*>\s*</\1\s*>")
# Elements that never have an end tag.
VOID = frozenset(["area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"])
COPY_RE = re.compile(r"\b[0-9a-f]{64}\b")


class CannotCite(ValueError):
    """A new citation of this passage is refused; the message says why and what to cite instead."""


class Place(NamedTuple):
    """Where a passage is: the index of its first line, and of the line after its last."""

    start: int
    end: int
    unusable: str = ""  # why nothing can be cited there, or ""

    def __str__(self) -> str:
        if self.end - self.start == 1:
            return f"line {self.end}"
        return f"lines {self.start + 1}–{self.end}"


class Heading(NamedTuple):
    line: int
    level: int
    title: str
    start: int  # the characters it takes in the text, from here
    end: int


class Element(NamedTuple):
    """An HTML element with an ID, by the characters it takes."""

    start: int
    end: int  # of its start tag, until its end tag is found
    empty: bool  # no text and no picture is in it
    closed: bool


# ------------------------------------------------------------------ pins


def digest(text: str) -> str:
    """The SHA-256 of a text, all 64 digits: the name of its copy."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def pin_of_text(passage: str) -> str:
    return TEXT_PIN + digest(passage)[:PIN_DIGITS]


def digest_of_file(data: bytes) -> str:
    """The SHA-256 of a file that is not text, all 64 digits."""
    return hashlib.sha256(data).hexdigest()


def pin_of_file(digits: str) -> str:
    return FILE_PIN + digits[:PIN_DIGITS]


# ------------------------------------------------------------------ a text and its passages


class Text:
    """The text of a source, by its lines. Only the carriage return of a Windows line end is left
    out, because git writes one file with either kind of line end."""

    def __init__(self, text: str) -> None:
        self.text = text.replace("\r\n", "\n")
        self.lines = self.text.split("\n")
        self.count = len(self.lines) - (self.lines[-1] == "")  # a last line end begins no line

    def passage(self, place: Place) -> str:
        return "\n".join(self.lines[place.start : place.end])

    def pin(self, place: Place) -> str:
        return pin_of_text(self.passage(place))

    def cite(self, passage: str, source: str) -> str:
        """The pin of a new citation; `source` names this text in a refusal ("S-new1")."""
        found = self.places(passage)
        if not found:
            raise CannotCite(f'{source} has no "{passage}". Cite a heading by its text, or lines')
        if len(found) > 1:
            where = " and ".join(str(p.start + 1) for p in found)
            raise CannotCite(f'{source} has "{passage}" on lines {where}. Cite lines')
        place = found[0]
        if place.unusable:
            raise CannotCite(f'"{passage}" in {source} is on {place.unusable}. Cite lines')
        pin = self.pin(place)
        if LINES_RE.match(passage):
            again = next((p for p in self.runs(pin, place.end - place.start) if p.start != place.start), None)
            if again is not None:
                raise CannotCite(f"{passage} of {source} is there again on {again}. Cite more lines, or the heading")
        return pin

    def places(self, passage: str) -> list[Place]:
        """Every place that has this name now, in order."""
        if passage == WHOLE:
            return [Place(0, len(self.lines))]
        if m := LINES_RE.match(passage):
            return self._numbered(int(m[1]), int(m[2] or m[1]))
        if titled := [h for h in self.headings if h.title == passage]:
            return [self._section(h) for h in titled]
        if m := TIME_RE.match(passage):
            return self._said_at(m[1], m[2])
        if passage.startswith("#"):
            return [self._element_place(e) for e in _Ids(self._tags, passage[1:]).found]
        return self._marked(passage) if PLACE_RE.match(passage) else []

    def runs(self, pin: str, size: int) -> Iterator[Place]:
        """Each run of `size` lines that has this pin."""
        wanted = bytes.fromhex(pin[len(TEXT_PIN) :])
        data, starts = self._encoded
        for i in range(self.count - size + 1 if size > 0 else 0):
            run = data[starts[i] : starts[i + size] - 1]
            if hashlib.sha256(run).digest().startswith(wanted):
                yield Place(i, i + size)

    @cached_property
    def headings(self) -> list[Heading]:
        """The Markdown and HTML headings, in order."""
        out: list[Heading] = []
        if not self._is_html:
            # With a line feed put before the text, the `#` is where the match starts.
            found = MARKDOWN_HEADING_RE.finditer("\n" + self._seen)
            out += [Heading(self._line_at(m.start()), len(m[1]), _title(m[2]), m.start(), m.end() - 1) for m in found]
        for m in HTML_HEADING_RE.finditer(self._tags):
            title = " ".join(html.unescape(TAG_RE.sub("", self.text[m.start(2) : m.end(2)])).split())
            out.append(Heading(self._line_at(m.start()), int(m[1]), title, m.start(), m.end()))
        return sorted(out, key=lambda h: h.start)

    # -------------------------------------------------------------- each kind of passage

    def _numbered(self, first: int, last: int) -> list[Place]:
        return [Place(first - 1, last)] if 1 <= first <= last <= self.count else []

    def _said_at(self, time: str, speaker: str | None) -> list[Place]:
        """From a line with this timestamp to the next one that has a timestamp after the same marks,
        with as many parts or more ("59:40" ends at "1:00:05"), or to the next heading. When the line
        is a heading itself, its section."""
        who = LEADING_MARKS + re.escape(speaker) + r"(?!\w)" if speaker else r"(?!:?\d)"
        wanted = re.compile(rf"^({LEADING_MARKS}){re.escape(time)}{who}")
        parts = time.count(":")
        headings = {h.line: h for h in self.headings}
        lines = self._seen.split("\n")
        out: list[Place] = []
        for i, line in enumerate(lines):
            if not (m := wanted.match(line)):
                continue
            if i in headings:
                out.append(self._section(headings[i]))
                continue
            later = re.compile(rf"^{re.escape(m[1])}\d{{1,3}}(?::\d{{2}}){{{parts},2}}(?!:?\d)")
            ends = (j for j in range(i + 1, len(lines)) if j in headings or later.match(lines[j]))
            out.append(self._trimmed(i, next(ends, len(lines))))
        return out

    def _marked(self, passage: str) -> list[Place]:
        """From the agent's line above a page, cells or a region to its next such line."""
        marks = [i for i, line in enumerate(self.lines) if PLACE_RE.match(line)]
        ends = [*marks[1:], len(self.lines)]
        return [self._trimmed(i, end) for i, end in zip(marks, ends) if self.lines[i] == passage]

    def _section(self, heading: Heading, start: int | None = None) -> Place:
        """From a heading, or a line above it, to the next heading of the same or a higher level."""
        ends = (h.line for h in self.headings if h.start > heading.start and h.level <= heading.level)
        return self._trimmed(heading.line if start is None else start, next(ends, len(self.lines)))

    def _element_place(self, element: Element) -> Place:
        """The section of a heading that has the ID, or that an empty element with it stands above;
        otherwise the element's own lines."""
        line = self._line_at(element.start)
        around = next((h for h in self.headings if h.start <= element.start < h.end), None)
        if around is not None:
            return self._section(around)
        if element.empty:
            below = next((h for h in self.headings if h.start >= element.end), None)
            if below is not None and not EMPTY_ELEMENT_RE.sub("", self.text[element.end : below.start]).strip():
                return self._section(below, line)
            return Place(line, line + 1, "an empty element")
        if not element.closed:
            return Place(line, line + 1, "an element with no end tag")
        return Place(line, self._line_at(element.end - 1) + 1)

    def _trimmed(self, start: int, end: int) -> Place:
        """Without the blank lines at its end, and one line at least."""
        end = max(end, start + 1)
        while end > start + 1 and not self.lines[end - 1].strip():
            end -= 1
        return Place(start, end)

    # -------------------------------------------------------------- the text, seen other ways

    @cached_property
    def _is_html(self) -> bool:
        return HTML_FILE_RE.match(self.text.lstrip("\ufeff")) is not None

    @cached_property
    def _seen(self) -> str:
        """The text with whatever is in a code block or a comment covered, so that nothing is found in
        it, and everything else stays where it is."""
        return self._covered[0]

    @cached_property
    def _tags(self) -> str:
        """The same, without the tags in inline code."""
        return self._covered[1]

    @cached_property
    def _covered(self) -> tuple[str, str]:
        out, tags = _Pieces(self.text), _Pieces(self.text)
        openings = HIDING_IN_HTML_RE if self._is_html else HIDING_RE
        never_closed: set[str] = set()
        at = 0
        while m := openings.search(self.text, self._line_with_a_mark(at)):
            at = m.end()
            if m["code"]:
                tags.put(m.start(), at, m[0].replace("<", "_"))
                continue
            kind = m["fence"] or m["raw"] or "comment"
            end = None if kind in never_closed else _closing(m).search(self.text, at)
            if end is None and not m["fence"]:
                never_closed.add(kind)  # it hides nothing, nor does another like it
                continue
            until = end.start() if end else len(self.text)
            for pieces in (out, tags):
                pieces.put(at, until, _cover(self.text[at:until], " " if kind == "comment" else "_"))
            at = end.end() if end else until
        return out.joined(), tags.joined()

    def _line_with_a_mark(self, at: int) -> int:
        """Where to look on from for what hides a part: every one has a mark in its first line, and the
        lines before have none. Looking for the mark alone is much faster in a long text."""
        mark = MARK_RE.search(self.text, at)
        return max(at, self.text.rfind("\n", 0, mark.start()) + 1) if mark else len(self.text)

    @cached_property
    def _starts(self) -> list[int]:
        """The character each line starts at, and one after the last line."""
        return [0, *accumulate(len(line) + 1 for line in self.lines)]

    @cached_property
    def _encoded(self) -> tuple[memoryview, list[int]]:
        """The text's bytes, and where each line starts in them."""
        rows = [line.encode("utf-8") for line in self.lines]
        return memoryview(b"\n".join(rows)), [0, *accumulate(len(row) + 1 for row in rows)]

    def _line_at(self, character: int) -> int:
        return bisect_right(self._starts, character) - 1


def _title(written: str) -> str:
    """A Markdown heading's text: without the `#` that can close it, but `C#` keeps its own."""
    text = written.strip()
    bare = text.rstrip("#")
    return bare.rstrip() if bare != text and (not bare or bare[-1] in " \t") else text


def _closing(opening: re.Match[str]) -> re.Pattern[str]:
    if fence := opening["fence"]:
        return re.compile(rf"^[ \t>]*{fence}{fence[0]}*[ \t]*$", re.MULTILINE)
    return re.compile(rf"</{opening['raw']}\s*>" if opening["raw"] else "-->", re.IGNORECASE)


def _cover(text: str, by: str) -> str:
    return re.sub(r"[^\n]", by, text)


class _Pieces:
    """A text with some of it written over."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.done = 0
        self.pieces: list[str] = []

    def put(self, start: int, end: int, instead: str) -> None:
        self.pieces += [self.text[self.done : start], instead]
        self.done = end

    def joined(self) -> str:
        return "".join([*self.pieces, self.text[self.done :]]) if self.pieces else self.text


class _Ids(HTMLParser):
    """Finds the elements with one ID."""

    def __init__(self, text: str, wanted: str) -> None:
        super().__init__(convert_charrefs=True)
        self.wanted = wanted
        self.found: list[Element] = []
        self._open: list[tuple[str, int | None]] = []  # each open tag, with its place in `found`
        self._empty: list[int] = []  # the open ones of `found` with nothing in them so far
        text = text.replace("<![", "<__")  # Word writes such tags, and some versions of the parser fail on them
        self._text = text
        self._starts = [0, *accumulate(len(line) + 1 for line in text.split("\n"))]
        self.feed(text)
        self.close()

    def _here(self) -> int:
        line, column = self.getpos()
        return self._starts[line - 1] + column

    def _fill(self) -> None:
        for i in self._empty:
            self.found[i] = self.found[i]._replace(empty=False)
        self._empty.clear()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in VOID:
            self._fill()
        found: int | None = None
        if dict(attrs).get("id") == self.wanted:
            found = len(self.found)
            start = self._here()
            self.found.append(Element(start, start + len(self.get_starttag_text() or ""), empty=True, closed=False))
        if tag not in VOID:
            self._open.append((tag, found))
            if found is not None:
                self._empty.append(found)

    def handle_data(self, data: str) -> None:
        if data.strip():
            self._fill()

    def handle_endtag(self, tag: str) -> None:
        for depth in range(len(self._open) - 1, -1, -1):
            opened, found = self._open[depth]
            if opened == tag:
                if found is not None:
                    end = self._text.find(">", self._here()) + 1
                    self.found[found] = self.found[found]._replace(end=end, closed=True)
                    self._empty = [i for i in self._empty if i != found]
                del self._open[depth:]
                return


# ------------------------------------------------------------------ what became of a citation


class State(NamedTuple):
    """What became of a citation, and for one that is not gone, where its passage is now."""

    name: str
    place: Place | None = None


EFFECTS = "\n## Effects\n"
NOT_PINNED = "not pinned"
AS_READ = "as read"
MOVED = "moved"
CHANGED = "changed"
GONE = "passage gone"


def text_state(passage: str, pin: str, now: Text) -> State:
    """The state of a citation pinned by its passage, in the text as it is now."""
    found = now.places(passage)
    for place in found:
        if now.pin(place) == pin:
            return State(AS_READ, place)
    if m := LINES_RE.match(passage):
        elsewhere = list(now.runs(pin, int(m[2] or m[1]) - int(m[1]) + 1))
        if len(elsewhere) == 1:
            return State(MOVED, elsewhere[0])
    return State(CHANGED, found[0]) if found else State(GONE)


def state(passage: str, pin: str | None, text: Text | None, file: str | None) -> State | None:
    """The state of a citation by what is there to compare: the text now, the 64 digits of the file now, or both.
    None when it lacks what the pin needs."""
    if pin is None:
        return State(NOT_PINNED)
    if pin.startswith(FILE_PIN):
        return None if file is None else State(AS_READ if pin_of_file(file) == pin else CHANGED)
    return None if text is None else text_state(passage, pin, text)


# ------------------------------------------------------------------ the copies of the texts


def copy_path(ideas_dir: index.PathLike, name: str) -> Path:
    return Path(ideas_dir) / FOLDER / f"{name}.txt"


def keep(ideas_dir: index.PathLike, text: str) -> str:
    """Keep a source's text as it was read, and return the copy's name, its 64 digits."""
    name = digest(text)
    gitutil.ensure_ignored(ideas_dir, f"{FOLDER}/")  # each time: another branch's .gitignore may lack it
    if find(ideas_dir, name) is None:
        copy = copy_path(ideas_dir, name)
        copy.parent.mkdir(parents=True, exist_ok=True)
        index.atomic_write(copy, text)
    return name


def find(ideas_dir: index.PathLike, name: str) -> str | None:
    """The text of a copy, or None when this checkout does not have it whole."""
    try:
        text = copy_path(ideas_dir, name).read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    return text if digest(text) == name else None


def forget(ideas_dir: index.PathLike, names: Iterable[str]) -> int:
    """Delete these copies, and return how many there were."""
    copies = [c for c in (copy_path(ideas_dir, name) for name in set(names)) if c.exists()]
    for copy in copies:
        copy.unlink()
    return len(copies)


def forget_unnamed(ideas_dir: index.PathLike) -> int:
    """The one rule: a copy goes when no staging file, merge record or undo copy of a staging file
    names it any more. If one of those cannot be read, nothing goes."""
    copies = {c.stem for c in (Path(ideas_dir) / FOLDER).glob("*.txt") if COPY_RE.fullmatch(c.stem)}
    try:
        named = {name for text in _naming(Path(ideas_dir) / ".imports") for name in COPY_RE.findall(text)}
    except (OSError, ValueError):
        return 0
    return forget(ideas_dir, copies - named)


def _naming(imports: Path) -> Iterator[str]:
    """The text of each file that can name a copy. One that was cut short raises, as one that cannot
    be read does."""
    files = [p for p in _in(imports) if p.suffix == ".md"]
    for record in _in(imports / "merged"):
        files += [f for f in (record / "record.json", record / "undo" / "staging.md") if os.path.lexists(f)]
    for file in files:
        text = file.read_text(encoding="utf-8")
        if file.suffix == ".json":
            json.loads(text)
        elif EFFECTS not in text:  # they come last, after everything that names a copy
            raise ValueError(f"{file} was cut short")
        yield text


def _in(folder: Path) -> list[Path]:
    return list(folder.iterdir()) if folder.is_dir() else []
