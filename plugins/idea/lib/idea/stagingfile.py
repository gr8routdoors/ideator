"""The import staging file's format (G§13): parse, render and compare Effects.

A staging file is written in an idea file's notation, but is not an idea file: its
header, title line, intro line and last two sections differ, and its headings and
citations use placeholders. `render_staging(parse_staging(text)) == text` for every
file in the exact form.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from typing import Any, NoReturn

from . import grammar
from .document import (
    NONE_YET,
    PLACEHOLDER_RE,
    Entry,
    SchemaError,
    escape_line,
    parse_entries,
    split_sections,
    trim_blank_lines,
    unescape_line,
)
from .frontmatter import STAGING_HEADER_FIELDS, read_staging_header, write_staging_header
from .report import DIRECTIVE_START_RE, ReportError, parse_directive

CHANGE_RE = re.compile(r"^- (C-[1-9][0-9]*) · (\*\*.*)$")
_PH = r"(?:CN|RK|R|A|Q|O|I)-new[1-9][0-9]*"
_EID = r"(?:CN|RK|R|A|Q|O|I|D)-[1-9][0-9]*"
_ID = rf"(?:{_PH}|{_EID})"
_REF = rf"{_ID}(?: in IDEA-\d{{3,}})?"
_ITEM = rf"(?:{_PH}|C-[1-9][0-9]*)"
_MOVE_HOW_RE = re.compile(rf"^(?:promoted|demoted|invalidated|killed|reframed) to ({_EID})$")
EFFECT_LABELS = ["New entries", "Changes", "Reopens", "Re-adds", "Set aside", "Open conflicts added", "Blocked"]


class Staging:
    def __init__(
        self,
        header: dict[str, Any],
        problem: list[str] | None = None,
        sections: dict[str, list[Entry]] | None = None,
        changes: list[tuple[str, str]] | None = None,
        effects: dict[str, Any] | None = None,
    ) -> None:
        self.header = header
        self.problem = list(problem or [])  # for `new` only
        self.sections: dict[str, list[Entry]] = sections or {k: [] for k in grammar.STAGING_SECTION_KEYS}
        self.changes = list(changes or [])  # [(C-n, directive text)]
        self.effects = effects if effects is not None else empty_effects()

    @property
    def id(self) -> str:
        return self.header["id"]

    @property
    def target(self) -> str:
        return self.header["target"]

    @property
    def is_new(self) -> bool:
        return self.target == "new"

    def entries(self) -> Iterator[Entry]:
        """Staged entries in staging-file order (G§13)."""
        for k in grammar.STAGING_SECTION_KEYS:
            yield from self.sections[k]


def empty_effects() -> dict[str, Any]:
    return {
        "numbers": {},
        "changes": [],
        "reopens": [],
        "readds": [],
        "set_aside": [],
        "conflicts": [],
        "blocked": [],
        "warnings": [],
        "size": {"lines": 0, "limit": 0},
    }


def title_line(header: dict[str, Any]) -> str:
    if header["target"] == "new":
        return f"# {header['id']} — New idea: {header['title']}"
    return f"# {header['id']} — Import into {header['target']}: {header['title']}"


def intro_line(header: dict[str, Any]) -> str:
    if header["target"] == "new":
        return grammar.STAGING_INTRO["new"]
    return grammar.STAGING_INTRO["target"].format(target=header["target"])


def changes_title(header: dict[str, Any]) -> str:
    return "## Changes" if header["target"] == "new" else f"## Changes to {header['target']}"


# ---------------------------------------------------------------- Effects


def _split(text: str, sep: str) -> list[str]:
    return [] if text == "none" else text.split(sep)


def _parse_effects(lines: list[str], first: int) -> dict[str, Any]:
    """Parse the Effects lines (G§13 EBNF). `first` is the file line number of lines[0]."""
    value = empty_effects()
    n = 0

    def fail(msg: str) -> NoReturn:
        raise SchemaError(f"line {first + n}: {msg}")

    def take(label: str) -> str:
        nonlocal n
        prefix = f"- {label}: "
        if n >= len(lines) or not lines[n].startswith(prefix):
            fail(f"expected the Effects line '{prefix}…'")
        rest = lines[n][len(prefix) :]
        if rest == "":
            fail(f"the Effects line '{label}' is empty; write 'none'")
        return rest

    def each(parts: list[str], pattern: str, what: str) -> list[re.Match[str]]:
        out: list[re.Match[str]] = []
        for p in parts:
            m = re.match(rf"^{pattern}$", p)
            if not m:
                fail(f"'{p}' is not {what}")
            out.append(m)
        return out

    rest = take("New entries")
    for m in each(_split(rest, ", "), rf"({_PH}) → ({_EID})", "'<placeholder> → <entry>'"):
        value["numbers"][m.group(1)] = m.group(2)
    n += 1
    rest = take("Changes")
    for m in each(_split(rest, "; "), rf"({_ID}): (.+) \((C-[1-9][0-9]*)\)", "'<entry>: <how> (C-n)'"):
        value["changes"].append({"entry": m.group(1), "how": m.group(2), "item": m.group(3)})
    n += 1
    rest = take("Reopens")
    value["reopens"] = [m.group(0) for m in each(_split(rest, ", "), _ID, "an entry")]
    n += 1
    rest = take("Re-adds")
    for m in each(_split(rest, ", "), rf"({_ID}) \(from ({_ID})\)", "'<entry> (from <entry>)'"):
        value["readds"].append({"id": m.group(1), "from": m.group(2)})
    n += 1
    rest = take("Set aside")
    value["set_aside"] = [m.group(0) for m in each(_split(rest, ", "), _ID, "an entry")]
    n += 1
    rest = take("Open conflicts added")
    value["conflicts"] = [
        m.group(0) for m in each(_split(rest, "; "), rf"{_REF} contradicts {_REF}", "'<entry> contradicts <entry>'")
    ]
    n += 1
    rest = take("Blocked")
    if rest == "the whole file":
        value["blocked"] = [{"item": None, "message": None}]
    else:
        value["blocked"] = [
            {"item": m.group(0), "message": None} for m in each(_split(rest, ", "), _ITEM, "a placeholder or C-n")
        ]
    n += 1
    while n < len(lines) and lines[n].startswith("- Warning: "):
        text = lines[n][len("- Warning: ") :]
        if not text.strip():
            fail("a warning line must have text")
        value["warnings"].append(text)
        n += 1
    if n >= len(lines):
        fail("expected the Effects line '- Size after merge: …'")
    m = re.match(r"^- Size after merge: (0|[1-9][0-9]*) of (0|[1-9][0-9]*) lines$", lines[n])
    if not m:
        fail("expected '- Size after merge: <lines> of <budget> lines'")
    value["size"] = {"lines": int(m.group(1)), "limit": int(m.group(2))}
    n += 1
    if n < len(lines):
        fail(f"'{lines[n]}' after the size line")
    return value


def _or_none(parts: list[str], sep: str) -> str:
    return sep.join(parts) if parts else "none"


def render_effects(value: dict[str, Any]) -> str:
    """The Effects lines of a staging file (no trailing line break)."""
    blocked = value["blocked"]
    if any(b["item"] is None for b in blocked):
        blocked_text = "the whole file"
    else:
        blocked_text = _or_none([b["item"] for b in blocked], ", ")
    out = [
        "- New entries: " + _or_none([f"{p} → {i}" for p, i in value["numbers"].items()], ", "),
        "- Changes: " + _or_none([f"{c['entry']}: {c['how']} ({c['item']})" for c in value["changes"]], "; "),
        "- Reopens: " + _or_none(value["reopens"], ", "),
        "- Re-adds: " + _or_none([f"{r['id']} (from {r['from']})" for r in value["readds"]], ", "),
        "- Set aside: " + _or_none(value["set_aside"], ", "),
        "- Open conflicts added: " + _or_none(value["conflicts"], "; "),
        "- Blocked: " + blocked_text,
    ]
    out += [f"- Warning: {w}" for w in value["warnings"]]
    out.append(f"- Size after merge: {value['size']['lines']} of {value['size']['limit']} lines")
    return "\n".join(out)


def _normalized(value: dict[str, Any]) -> dict[str, Any]:
    """An Effects value with what may differ "but for numbers" taken out (G§13; idea-import.md,
    "Same but for numbers")."""
    allocated: set[str] = set()
    for c in value["changes"]:
        m = _MOVE_HOW_RE.match(c["how"])
        if m:
            allocated.add(m.group(1))
    allocated |= {r["id"] for r in value["readds"]}

    def hide(text: str) -> str:
        if not allocated:
            return text
        return re.sub(rf"\b{_EID}\b", lambda m: "#" if m.group(0) in allocated else m.group(0), text)

    return {
        "changes": [(hide(c["entry"]), hide(c["how"]), c["item"]) for c in value["changes"]],
        "reopens": [hide(x) for x in value["reopens"]],
        "readds": [(hide(r["id"]), hide(r["from"])) for r in value["readds"]],
        "set_aside": [hide(x) for x in value["set_aside"]],
        "conflicts": [hide(x) for x in value["conflicts"]],
        "blocked": [b["item"] for b in value["blocked"]],
        "warnings": [hide(x) for x in value["warnings"]],
    }


def same_but_for_numbers(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """True when two Effects values are equal once the new-entries and size lines are left
    out, every other identifier the merge would allocate is replaced by '#', and blocked
    items are compared by item only."""
    return _normalized(a) == _normalized(b)


# ---------------------------------------------------------------- parse and render


def _header_error(text: str, ex: SchemaError) -> SchemaError:
    """A header SchemaError with the line number of the field it names, or line 1."""
    msg = str(ex)
    m = re.search(r"field '([^']+)'", msg)
    if m:
        for i, line in enumerate(text.split("\n")[: len(STAGING_HEADER_FIELDS) + 4], start=1):
            if line.startswith(m.group(1) + ": "):
                return SchemaError(f"line {i}: {msg}")
        m2 = re.search(r"header line (\d+)", msg)
        if m2:
            return SchemaError(f"line {m2.group(1)}: {msg}")
    return SchemaError(f"line 1: {msg}")


def _parse_change(text: str, lineno: int) -> None:
    if not DIRECTIVE_START_RE.match(text):
        raise SchemaError(f"line {lineno}: '{text}' is not a report directive")
    try:
        d = parse_directive(text, lineno)
    except ReportError as ex:
        raise SchemaError(f"line {lineno}: {ex.message}") from ex
    if d.kind in grammar.TAKE_DOWNS:
        raise SchemaError(
            f"line {lineno}: a take-down from another idea is not staged; record it in the target after the merge"
        )


def parse_staging(text: str) -> Staging:
    """Parse a whole staging file. Raise SchemaError with a line number."""
    if not text.endswith("\n"):
        raise SchemaError("the file must end with a line break")
    try:
        header, body = read_staging_header(text)
    except SchemaError as ex:
        raise _header_error(text, ex) from ex
    head_lines = len(header) + 2
    lines = body.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    i = 0

    def expect_line(want: str, msg: str) -> None:
        if i >= len(lines) or lines[i] != want:
            raise SchemaError(f"line {head_lines + i + 1}: {msg}")

    expect_line("", "expected a blank line after the header")
    i += 1
    expect_line(title_line(header), f"expected the title line '{title_line(header)}'")
    i += 1
    expect_line("", "expected a blank line after the title")
    i += 1
    expect_line(intro_line(header), f"expected the intro line '{intro_line(header)}'")
    i += 1
    segs = split_sections(lines, i)
    expected = (
        (["## Problem"] if header["target"] == "new" else [])
        + [grammar.SECTION_TITLES[k] for k in grammar.STAGING_SECTION_KEYS]
        + [changes_title(header), "## Effects"]
    )
    for n, want in enumerate(expected):
        if n >= len(segs):
            raise SchemaError(
                f"line {head_lines + len(lines) + 1}: expected section '{want}', found the end of the file"
            )
        if segs[n][0] != want:
            raise SchemaError(f"line {head_lines + segs[n][2]}: expected section '{want}', found '{segs[n][0]}'")
    if len(segs) > len(expected):
        extra = segs[len(expected)]
        raise SchemaError(f"line {head_lines + extra[2]}: unexpected section '{extra[0]}' after '## Effects'")
    st = Staging(header)
    for heading, raw, start in segs:
        ln = start + head_lines
        content = trim_blank_lines(raw)
        if heading == "## Problem":
            if not content:
                raise SchemaError(f"line {ln}: the Problem section is empty")
            st.problem = [unescape_line(c) for c in content]
        elif heading == "## Effects":
            if not content:
                raise SchemaError(f"line {ln}: the Effects section is empty")
            st.effects = _parse_effects(content, ln + 2)
        elif heading == changes_title(header):
            if content != [NONE_YET]:
                for off, c in enumerate(content):
                    m = CHANGE_RE.match(c)
                    if not m:
                        raise SchemaError(f"line {ln + off + 2}: '{c}' is not a change line '- C-n · <directive>'")
                    _parse_change(m.group(2), ln + off + 2)
                    st.changes.append((m.group(1), m.group(2)))
                nums = [int(c[0][2:]) for c in st.changes]
                if nums != sorted(set(nums)):
                    raise SchemaError(f"line {ln + 2}: changes must be in C-n order, each once")
        else:
            key = next(k for k in grammar.STAGING_SECTION_KEYS if grammar.SECTION_TITLES[k] == heading)
            st.sections[key] = parse_entries(key, content, ln, placeholders=True)
    # The exact form: blank lines and everything else as render_staging writes them.
    again = render_staging(st)
    if again != text:
        a, b = text.split("\n"), again.split("\n")
        for n, (x, y) in enumerate(zip(a, b), start=1):
            if x != y:
                raise SchemaError(f"line {n}: expected '{y}', found '{x}'")
        n = min(len(a), len(b))
        raise SchemaError(f"line {n}: the file does not end as a staging file ends")
    return st


def render_staging(st: Staging) -> str:
    out = [write_staging_header(st.header).rstrip("\n"), "", title_line(st.header), "", intro_line(st.header), ""]
    if st.is_new:
        out += ["## Problem", ""] + [escape_line(p) for p in st.problem] + [""]
    for key in grammar.STAGING_SECTION_KEYS:
        out += [grammar.SECTION_TITLES[key], ""]
        entries = st.sections[key]
        if not entries:
            out += [NONE_YET, ""]
        for e in entries:
            out += [*e.render(), ""]
    out += [changes_title(st.header), ""]
    out += [f"- {cid} · {d}" for cid, d in st.changes] if st.changes else [NONE_YET]
    out += ["", "## Effects", "", render_effects(st.effects)]
    return "\n".join(out) + "\n"


def placeholders(st: Staging) -> list[str]:
    """Every placeholder staged, in staging-file order."""
    return [e.id for e in st.entries()]


__all__ = [
    "PLACEHOLDER_RE",
    "Staging",
    "empty_effects",
    "parse_staging",
    "placeholders",
    "render_effects",
    "render_staging",
    "same_but_for_numbers",
]
