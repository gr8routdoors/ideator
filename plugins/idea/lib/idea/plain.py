"""A line of someone else's text, so printed that nothing in it is hidden and nothing in it can pass for
something else (idea-sources.md, "The passage view")."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence

MOST_MARKS = 4  # on one character: no writing needs more
MOST_BLANKS = 40  # together, which still shows how code is indented
MOST_TABS = 8
BLANKS_RE = re.compile(r"[^\S\n]{2,}")

# Characters that show nothing, or a blank, though Unicode does not count them as such.
BLANK_LETTERS = frozenset("\u034f\u115f\u1160\u17b4\u17b5\u2800\u3164\uffa0")
VARIATIONS_RE = re.compile("[\u180b-\u180d\u180f\ufe00-\ufe0f\U000e0100-\U000e01ef]")
JOINERS = frozenset("\u200c\u200d")
AS_PICTURE = "\ufe0f"
PICTURE_MARKS = frozenset("\u203c\u2049\u2139\u3030\u303d")  # that are no symbols to Unicode
WIDE = ("W", "F", "H")
KEYCAP = "\u20e3"
# Categories of characters that end a line, control what is around them, or stand for nothing.
HIDDEN = frozenset(["Cc", "Cf", "Cn", "Cs", "Zl", "Zp"])
MARKS = frozenset(["Mn", "Me"])


def shown(line: str) -> str:
    """The line with each hidden character as its code, `\\u202e`, and a long run of blanks as their number."""
    plain = line.replace("\t", " ")
    if not (plain.isascii() and plain.isprintable()):
        line = "".join(_visible(line))
    return BLANKS_RE.sub(_blanks, line.rstrip())


def look_alike(one: Sequence[str], other: Sequence[str]) -> bool:
    """Whether two texts differ, line by line, in nothing that a reader can see."""
    return [_looks(line) for line in one] == [_looks(line) for line in other]


def _looks(line: str) -> str:
    return " ".join(unicodedata.normalize("NFC", shown(line)).split())


def _blanks(run: re.Match[str]) -> str:
    blanks = run[0]
    is_long = len(blanks) > MOST_BLANKS or blanks.count("\t") > MOST_TABS
    return f" [{len(blanks)} blanks] " if is_long else blanks


def _visible(line: str) -> list[str]:
    out: list[str] = []
    marks = 0
    for i, character in enumerate(line):
        marks = marks + 1 if unicodedata.category(character) in MARKS else 0
        is_hidden = marks > MOST_MARKS or _is_hidden(character, line[i - 1] if i else "", line[i + 1 : i + 2])
        out.append(_code(character) if is_hidden else character)
    return out


def _is_hidden(character: str, before: str, after: str) -> bool:
    if character == "\t":
        return False
    if character in JOINERS:
        return not _joins(before, after)
    if character == AS_PICTURE:
        return after != KEYCAP and _category(before) not in ("So", "Sm") and before not in PICTURE_MARKS
    return (
        unicodedata.category(character) in HIDDEN
        or character in BLANK_LETTERS
        or VARIATIONS_RE.match(character) is not None
    )


def _joins(before: str, after: str) -> bool:
    """Whether a joiner is one that writing needs: in a script without capitals, such as Persian or Hindi but
    not Chinese or Korean, whose characters are wide, or between the pictures of an emoji."""
    is_letters = _category(before) in ("Lo", "Mn", "Mc") and _category(after) == "Lo"
    is_in_word = is_letters and unicodedata.east_asian_width(after) not in WIDE
    is_in_emoji = (_category(before) in ("So", "Sk") or before == AS_PICTURE) and _category(after) in ("So", "Sm")
    return is_in_word or is_in_emoji


def _category(character: str) -> str:
    return unicodedata.category(character) if character else ""


def _code(character: str) -> str:
    number = ord(character)
    return f"\\u{number:04x}" if number < 0x10000 else f"\\U{number:08x}"
