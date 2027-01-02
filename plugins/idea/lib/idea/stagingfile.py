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

from . import citations, grammar
from .citations import MARK, Citation, StagedSource
from .document import (
    NEW_PREFIX_ALT,
    NONE_YET,
    PLACEHOLDER_RE,
    PREFIX_ALT,
    Entry,
    SchemaError,
    escape_line,
    parse_entries,
    parse_one_source,
    render_section,
    source_chunks,
    split_sections,
    trim_blank_lines,
    unescape_line,
)
from .freetext import NUM, SEP
from .frontmatter import STAGING_HEADER_FIELDS, read_staging_header, write_staging_header
from .matching import SourceMatch
from .report import DIRECTIVE_START_RE, Directive, ReportError, parse_directive

CHANGE_RE = re.compile(r"^- (C-[1-9][0-9]*) · (\*\*.*)$")
_PH = rf"(?:{NEW_PREFIX_ALT})-new[1-9][0-9]*"
_EID = rf"(?:{PREFIX_ALT})-[1-9][0-9]*"
_ID = rf"(?:{_PH}|{_EID})"
_REF = rf"{_ID}(?: in IDEA-\d{{3,}})?"
_ITEM = rf"(?:{_PH}|C-[1-9][0-9]*)"
# Release 2 could stage a `contradicts` link by a change; release 3 reads such a file and refuses
# to stage on or merge it until the item is dropped or replaced (G§4, item 5).
RETIRED_LINK_RE = re.compile(r"^\*\*link \S+\*\* · contradicts · ")
_READDED_RE = re.compile(r" → (FL-[1-9][0-9]*) \(re-added\)$")
_MOVE_HOW_RE = re.compile(rf"^(?:promoted|demoted|invalidated|killed|reframed) to ({_EID})$")
EFFECT_LABELS = [
    "New entries",
    "Changes",
    "Reopens",
    "Re-adds",
    "Set aside",
    "Flaws reopened",
    "Open conflicts added",
    "Blocked",
]
# `fix now -` (release 4): the fix was withdrawn.
_FLAW_EFFECT = rf"(?:FL-[1-9][0-9]*) \(fix now (?:-|{_ID}(?: in IDEA-\d{{3,}})?)\)|(?:FL-[1-9][0-9]*|{_PH}) → FL-[1-9][0-9]* \(re-added\)"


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
        self.sources: list[StagedSource] = []  # the documents the import read (release 5), in number order
        self.texts: dict[str, str] = {}  # {digest: text} of those read just now, which are not kept yet
        # written with `## Flaws` (release 3); False when read from a release 2 staging file
        self.has_flaws_section = True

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

    def directives(self) -> Iterator[tuple[str, Directive]]:
        """(C-n, the change) for each change of this release's form."""
        for change_id, text in self.changes:
            if not RETIRED_LINK_RE.match(text):
                yield change_id, parse_directive(text, 0)

    def names_documents(self) -> bool:
        """Whether it was staged before release 5: a citation names a document, not a source."""
        return any(c.names_document for _item, c in self.citations())

    def citations(self) -> Iterator[tuple[str, Citation]]:
        """(item, citation) for each citation of a source, in the file's order."""
        for e in self.entries():
            yield from ((e.id, c) for c in e.passages())
        yield from ((item, d.citation) for item, d in self.directives() if d.kind == "cite")

    def source(self, ident: str) -> StagedSource | None:
        return next((s for s in self.sources if s.id == ident), None)

    def cited_sources(self) -> list[StagedSource]:
        """The staged sources that an item cites, in number order: the others are not merged."""
        cited = {c.cited.source for _item, c in self.citations()}
        return [s for s in self.sources if s.id in cited]


_MATCH_RE = re.compile(
    rf"^- Source: (S-new{NUM}) → (S-{NUM}) \((?:(known)(?: as (.+?))?|new(?:, (same (?:file name|title) as S-{NUM}))?)\)"
    rf" · (.+?)((?: · {MARK})*)$"
)


def empty_effects() -> dict[str, Any]:
    return {
        "numbers": {},
        "sources": [],
        "changes": [],
        "reopens": [],
        "readds": [],
        "set_aside": [],
        "flaws": [],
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


class _EffectsLines:
    """The Effects lines read one by one; `first` is the file line number of lines[0]."""

    def __init__(self, lines: list[str], first: int) -> None:
        self.lines = lines
        self.first = first
        self.n = 0

    def fail(self, msg: str) -> NoReturn:
        raise SchemaError(f"line {self.first + self.n}: {msg}")

    def at_end(self) -> bool:
        return self.n >= len(self.lines)

    def take(self, label: str) -> str:
        prefix = f"- {label}: "
        if self.at_end() or not self.lines[self.n].startswith(prefix):
            self.fail(f"expected the Effects line '{prefix}…'")
        rest = self.lines[self.n][len(prefix) :]
        if rest == "":
            self.fail(f"the Effects line '{label}' is empty; write 'none'")
        return rest

    def each(self, parts: list[str], pattern: str, what: str) -> list[re.Match[str]]:
        out: list[re.Match[str]] = []
        for p in parts:
            m = re.match(rf"^{pattern}$", p)
            if not m:
                self.fail(f"'{p}' is not {what}")
            out.append(m)
        return out

    def labelled(self, label: str) -> bool:
        return not self.at_end() and self.lines[self.n].startswith(f"- {label}: ")

    def listed(self, label: str, sep: str, pattern: str, what: str) -> list[re.Match[str]]:
        """The parts of the line `label`, each matching `pattern`; then the next line."""
        out = self.each(_split(self.take(label), sep), pattern, what)
        self.n += 1
        return out


def _source_matches(lines: _EffectsLines) -> list[SourceMatch]:
    out: list[SourceMatch] = []
    while lines.labelled("Source"):
        m = _MATCH_RE.match(lines.lines[lines.n])
        if m is None or citations.address_error(m[6]):
            lines.fail("a source line must be '- Source: S-newN → S-n (known or new) · <address>'")
        out.append(SourceMatch(m[1], m[2], bool(m[3]), m[4] or m[5] or "", m[6], tuple(m[7].split(SEP)[1:])))
        lines.n += 1
    return out


def _blocked(lines: _EffectsLines) -> list[dict[str, Any]]:
    rest = lines.take("Blocked")
    if rest == "the whole file":
        out: list[dict[str, Any]] = [{"item": None, "message": None}]
    else:
        out = [
            {"item": m.group(0), "message": None} for m in lines.each(_split(rest, ", "), _ITEM, "a placeholder or C-n")
        ]
    lines.n += 1
    return out


def _warnings(lines: _EffectsLines) -> list[str]:
    out: list[str] = []
    while not lines.at_end() and lines.lines[lines.n].startswith("- Warning: "):
        text = lines.lines[lines.n][len("- Warning: ") :]
        if not text.strip():
            lines.fail("a warning line must have text")
        out.append(text)
        lines.n += 1
    return out


def _size(lines: _EffectsLines) -> dict[str, int]:
    if lines.at_end():
        lines.fail("expected the Effects line '- Size after merge: …'")
    m = re.match(r"^- Size after merge: (0|[1-9][0-9]*) of (0|[1-9][0-9]*) lines$", lines.lines[lines.n])
    if not m:
        lines.fail("expected '- Size after merge: <lines> of <budget> lines'")
    lines.n += 1
    if not lines.at_end():
        lines.fail(f"'{lines.lines[lines.n]}' after the size line")
    return {"lines": int(m.group(1)), "limit": int(m.group(2))}


def _parse_effects(lines: list[str], first: int) -> dict[str, Any]:
    """Parse the Effects lines (G§13 EBNF). `first` is the file line number of lines[0]."""
    at = _EffectsLines(lines, first)
    value = empty_effects()
    numbers = at.listed("New entries", ", ", rf"({_PH}) → ({_EID})", "'<placeholder> → <entry>'")
    value["numbers"] = {m.group(1): m.group(2) for m in numbers}
    value["sources"] = _source_matches(at)
    changes = at.listed("Changes", "; ", rf"({_ID}): (.+) \((C-[1-9][0-9]*)\)", "'<entry>: <how> (C-n)'")
    value["changes"] = [{"entry": m.group(1), "how": m.group(2), "item": m.group(3)} for m in changes]
    value["reopens"] = [m.group(0) for m in at.listed("Reopens", ", ", _ID, "an entry")]
    readds = at.listed("Re-adds", ", ", rf"({_ID}) \(from ({_ID})\)", "'<entry> (from <entry>)'")
    value["readds"] = [{"id": m.group(1), "from": m.group(2)} for m in readds]
    value["set_aside"] = [m.group(0) for m in at.listed("Set aside", ", ", _ID, "an entry")]
    if at.labelled("Flaws reopened"):  # release 3's line
        value["flaws"] = [m.group(0) for m in at.listed("Flaws reopened", ", ", _FLAW_EFFECT, "a Flaw reopened")]
    else:  # release 2's line, still read
        conflicts = at.listed(
            "Open conflicts added", "; ", rf"{_REF} contradicts {_REF}", "'<entry> contradicts <entry>'"
        )
        value["conflicts"] = [m.group(0) for m in conflicts]
        del value["flaws"]
    value["blocked"] = _blocked(at)
    value["warnings"] = _warnings(at)
    value["size"] = _size(at)
    return value


def _or_none(parts: list[str], sep: str) -> str:
    return sep.join(parts) if parts else "none"


def _flaws_or_conflicts_line(value: dict[str, Any]) -> str:
    """Release 3's `Flaws reopened` line when the value has one; release 2's line otherwise."""
    if "flaws" in value:
        return "- Flaws reopened: " + _or_none(value["flaws"], ", ")
    return "- Open conflicts added: " + _or_none(value["conflicts"], "; ")


def render_effects(value: dict[str, Any]) -> str:
    """The Effects lines of a staging file (no trailing line break)."""
    blocked = value["blocked"]
    if any(b["item"] is None for b in blocked):
        blocked_text = "the whole file"
    else:
        blocked_text = _or_none([b["item"] for b in blocked], ", ")
    out = [
        "- New entries: " + _or_none([f"{p} → {i}" for p, i in value["numbers"].items()], ", "),
        *(f"- Source: {match.render()}" for match in value["sources"]),
        "- Changes: " + _or_none([f"{c['entry']}: {c['how']} ({c['item']})" for c in value["changes"]], "; "),
        "- Reopens: " + _or_none(value["reopens"], ", "),
        "- Re-adds: " + _or_none([f"{r['id']} (from {r['from']})" for r in value["readds"]], ", "),
        "- Set aside: " + _or_none(value["set_aside"], ", "),
        _flaws_or_conflicts_line(value),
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
    reopened: list[str] = value.get("flaws") or []
    for f in reopened:
        m = _READDED_RE.search(f)
        if m:
            allocated.add(m.group(1))

    def hide(text: str) -> str:
        if not allocated:
            return text
        return re.sub(rf"\b{_EID}\b", lambda m: "#" if m.group(0) in allocated else m.group(0), text)

    return {
        "sources": [match.shown() for match in value["sources"]],
        "changes": [(hide(c["entry"]), hide(c["how"]), c["item"]) for c in value["changes"]],
        "reopens": [hide(x) for x in value["reopens"]],
        "readds": [(hide(r["id"]), hide(r["from"])) for r in value["readds"]],
        "set_aside": [hide(x) for x in value["set_aside"]],
        # release 3's line, or release 2's: a file read in one form and computed in the other differs
        "flaws": [hide(x) for x in value["flaws"]] if "flaws" in value else None,
        "conflicts": [hide(x) for x in value["conflicts"]] if "conflicts" in value else None,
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


def _parse_change(text: str, lineno: int, header: dict[str, Any]) -> None:
    if not DIRECTIVE_START_RE.match(text):
        raise SchemaError(f"line {lineno}: '{text}' is not a report directive")
    if RETIRED_LINK_RE.match(text):
        return  # release 2's staged `contradicts` link: read, refused when staged on or merged
    try:
        d = parse_directive(text, lineno)
    except ReportError as ex:
        raise SchemaError(f"line {lineno}: {ex.message}") from ex
    if d.kind in grammar.TAKE_DOWNS:
        raise SchemaError(
            f"line {lineno}: a take-down from another idea is not staged; record it in the target after the merge"
        )
    if d.kind == "withdraw" and header.get("review") == "hostile":
        raise SchemaError(f"line {lineno}: a hostile review holds only Flaws; a withdraw is not staged in it")


def _check_preamble(lines: list[str], header: dict[str, Any], head_lines: int) -> int:
    """Check the blank, title, blank and intro lines after the header; return how many there are."""
    preamble = [
        ("", "expected a blank line after the header"),
        (title_line(header), f"expected the title line '{title_line(header)}'"),
        ("", "expected a blank line after the title"),
        (intro_line(header), f"expected the intro line '{intro_line(header)}'"),
    ]
    for i, (want, msg) in enumerate(preamble):
        if i >= len(lines) or lines[i] != want:
            raise SchemaError(f"line {head_lines + i + 1}: {msg}")
    return len(preamble)


def _check_section_order(
    segs: list[tuple[str, list[str], int]], header: dict[str, Any], head_lines: int, end: int
) -> None:
    """The sections of G§13, each once and in order; `end` is the file's last body line."""
    keys = [k for k in grammar.STAGING_SECTION_KEYS if k != "FL" or _has_flaws_section(segs)]
    expected = (
        (["## Problem"] if header["target"] == "new" else [])
        + [grammar.SECTION_TITLES[k] for k in keys]
        + [grammar.SOURCES_TITLE for seg in segs[:-2] if seg[0] == grammar.SOURCES_TITLE][:1]
        + [changes_title(header), "## Effects"]
    )
    for n, want in enumerate(expected):
        if n >= len(segs):
            raise SchemaError(f"line {head_lines + end + 1}: expected section '{want}', found the end of the file")
        if segs[n][0] != want:
            raise SchemaError(f"line {head_lines + segs[n][2]}: expected section '{want}', found '{segs[n][0]}'")
    if len(segs) > len(expected):
        extra = segs[len(expected)]
        raise SchemaError(f"line {head_lines + extra[2]}: unexpected section '{extra[0]}' after '## Effects'")


def _has_flaws_section(segs: list[tuple[str, list[str], int]]) -> bool:
    return any(seg[0] == grammar.SECTION_TITLES["FL"] for seg in segs)


def _parse_problem(content: list[str], ln: int) -> list[str]:
    if not content:
        raise SchemaError(f"line {ln}: the Problem section is empty")
    return [unescape_line(c) for c in content]


def _parse_effects_section(content: list[str], ln: int) -> dict[str, Any]:
    if not content:
        raise SchemaError(f"line {ln}: the Effects section is empty")
    return _parse_effects(content, ln + 2)


def _parse_changes(content: list[str], ln: int, header: dict[str, Any]) -> list[tuple[str, str]]:
    if content == [NONE_YET]:
        return []
    changes: list[tuple[str, str]] = []
    for off, c in enumerate(content):
        m = CHANGE_RE.match(c)
        if not m:
            raise SchemaError(f"line {ln + off + 2}: '{c}' is not a change line '- C-n · <directive>'")
        _parse_change(m.group(2), ln + off + 2, header)
        changes.append((m.group(1), m.group(2)))
    nums = [int(c[0][2:]) for c in changes]
    if nums != sorted(set(nums)):
        raise SchemaError(f"line {ln + 2}: changes must be in C-n order, each once")
    return changes


def _fill_section(st: Staging, heading: str, content: list[str], ln: int) -> None:
    if heading == "## Problem":
        st.problem = _parse_problem(content, ln)
    elif heading == "## Effects":
        st.effects = _parse_effects_section(content, ln)
    elif heading == changes_title(st.header):
        st.changes = _parse_changes(content, ln, st.header)
    elif heading == grammar.SOURCES_TITLE:
        st.sources = [
            parse_one_source(chunk, at, citations.parse_staged_source) for at, chunk in source_chunks(content, ln)
        ]
        numbers = [s.number for s in st.sources]
        if numbers != sorted(set(numbers)):
            raise SchemaError(f"line {ln}: staged sources must be in number order, each once")
    else:
        key = next(k for k in grammar.STAGING_SECTION_KEYS if grammar.SECTION_TITLES[k] == heading)
        st.sections[key] = parse_entries(key, content, ln, placeholders=True)


def _check_exact_form(text: str, st: Staging) -> None:
    """The exact form: blank lines and everything else as render_staging writes them."""
    again = render_staging(st)
    if again == text:
        return
    a, b = text.split("\n"), again.split("\n")
    for n, (x, y) in enumerate(zip(a, b), start=1):
        if x != y:
            raise SchemaError(f"line {n}: expected '{y}', found '{x}'")
    n = min(len(a), len(b))
    raise SchemaError(f"line {n}: the file does not end as a staging file ends")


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
    segs = split_sections(lines, _check_preamble(lines, header, head_lines))
    _check_section_order(segs, header, head_lines, len(lines))
    st = Staging(header)
    st.has_flaws_section = _has_flaws_section(segs)
    for heading, raw, start in segs:
        _fill_section(st, heading, trim_blank_lines(raw), start + head_lines)
    _check_exact_form(text, st)
    return st


def render_staging(st: Staging) -> str:
    out = [write_staging_header(st.header).rstrip("\n"), "", title_line(st.header), "", intro_line(st.header), ""]
    if st.is_new:
        out += ["## Problem", ""] + [escape_line(p) for p in st.problem] + [""]
    for key in grammar.STAGING_SECTION_KEYS:
        entries = st.sections[key]
        if key == "FL" and not (entries or st.has_flaws_section):
            continue
        out += render_section(grammar.SECTION_TITLES[key], entries)
    if st.sources:
        out += render_section(grammar.SOURCES_TITLE, st.sources)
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
