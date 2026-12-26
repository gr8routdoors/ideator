"""The idea file as a model: parse, render and the queries of G§3–G§6.

The text form is G§9. `render(parse(text)) == text` for every file the writer
produces.
"""

from __future__ import annotations

import re
from collections.abc import Container, Iterable, Iterator, Sequence
from typing import Any, Callable, NamedTuple, NoReturn, Optional, TypeVar, Union

from . import citations, grammar
from .citations import BadSource, Citation, Source
from .freetext import DATE, NUM, SEP, free_text_error, valid_date
from .frontmatter import SchemaError, read_header, write_header


def prefix_pattern(prefixes: list[str]) -> str:
    """A regex alternation of the prefixes, the two-letter ones first (`CN` before `C`…)."""
    return "|".join(sorted(prefixes, key=len, reverse=True))


PREFIX_ALT = prefix_pattern(grammar.PREFIXES)
NEW_PREFIX_ALT = prefix_pattern(grammar.NEW_PREFIXES)
PREFIX = rf"(?:{PREFIX_ALT})"
ENTRY_ID = rf"{PREFIX}-{NUM}"
IDEA_ID = r"IDEA-\d{3,}"
ENTRY_REF = rf"{ENTRY_ID}(?: in {IDEA_ID})?"

HEADING_RE = re.compile(rf"^\*\*({PREFIX})-({NUM}) — (.*[^*])\*\*$")
PLACEHOLDER_RE = re.compile(rf"\b({PREFIX_ALT})-new([1-9][0-9]*)\b")
# A staged entry's heading (G§13): a placeholder of a kind a new entry can have.
PLACEHOLDER_HEADING_RE = re.compile(rf"^\*\*({NEW_PREFIX_ALT})-new([1-9][0-9]*) — (.*[^*])\*\*$")
# A Flaw's headline starts with its type (G§9, release 3).
FLAW_HEADLINE_RE = re.compile(rf"^({'|'.join(grammar.FLAW_TYPES)}): (.+)$")
FAKE_BASE = 900000000
ENTRY_ID_RE = re.compile(rf"^({PREFIX})-({NUM})$")
IDEA_ID_RE = re.compile(rf"^{IDEA_ID}$")
REF_RE = re.compile(rf"^({ENTRY_ID})(?: in ({IDEA_ID}))?$")
TITLE_RE = re.compile(rf"^# ({IDEA_ID}) — (.+)$")
FORKED_FROM_RE = re.compile(rf"^\*forked from:\* ({ENTRY_ID}) in ({IDEA_ID})$")
TAIL_RE = re.compile(r"^\*([a-z ]+):\* (.*)$")
HISTORY_RE = re.compile(rf"^\| ({ENTRY_ID}) \| ({ENTRY_ID}|-) \| ([a-z]+) \| ({DATE}) \| (.*) \|$")
HISTORY_HEAD = ["| Old | New | Operation | Date | Note |", "|---|---|---|---|---|"]
NONE_YET = "*(none yet)*"
CITATION_FORM = "'<source>, <passage> · <date> · <reason>' (the writer adds the hash)"
RESOLUTION_RES = [
    re.compile(rf"^- ({DATE}) · resolved · (.+)$"),
    re.compile(
        rf"^- ({DATE}) · left open · ({ENTRY_ID}(?: \(forked to {IDEA_ID}\))?)(, {ENTRY_ID}(?: \(forked to {IDEA_ID}\))?)*$"
    ),
    re.compile(
        rf"^- ({DATE}) · risks not closed · {ENTRY_REF} \((?:open|mitigated|accepted)\)(, {ENTRY_REF} \((?:open|mitigated|accepted)\))*$"
    ),
    re.compile(rf"^- ({DATE}) · fails a must · {ENTRY_ID} fails {ENTRY_REF}(, {ENTRY_ID} fails {ENTRY_REF})*$"),
    re.compile(rf"^- ({DATE}) · flaws accepted · FL-{NUM}(, FL-{NUM})*$"),
    re.compile(rf"^- ({DATE}) · abandoned · (.+)$"),
    re.compile(rf"^- ({DATE}) · superseded by ({IDEA_ID}) · (.+)$"),
    re.compile(rf"^- ({DATE}) · restored$"),
    re.compile(rf"^- ({DATE}) · (invalidated|killed|closed) · ({ENTRY_ID}) by ({ENTRY_ID}) in ({IDEA_ID}) · (.+)$"),
]


def prefix_of(ident: str) -> str:
    return ident.rsplit("-", 1)[0]


def number_of(ident: str) -> int:
    return int(ident.rsplit("-", 1)[1])


def idea_number(idea_id: str) -> int:
    return int(idea_id.split("-", 1)[1])


# ---------------------------------------------------------------- lines of prose


def escape_line(line: str) -> str:
    if line and line[0] in "\\*#|":
        return "\\" + line
    return line


def unescape_line(line: str) -> str:
    if line.startswith("\\"):
        return line[1:]
    return line


def escape_note(text: str) -> str:
    return text.replace("|", "\\|")


def unescape_note(text: str) -> str:
    return text.replace("\\|", "|")


# ---------------------------------------------------------------- model


class Ref:
    """An entry in this idea (`Q-1`), in another (`Q-1 in IDEA-002`), or an idea (`IDEA-002`)."""

    __slots__ = ("entry", "idea")

    def __init__(self, entry: str | None = None, idea: str | None = None) -> None:
        self.entry = entry
        self.idea = idea

    @classmethod
    def parse(cls, text: str) -> Ref:
        text = text.strip()
        if IDEA_ID_RE.match(text):
            return cls(None, text)
        m = REF_RE.match(text)
        if not m:
            raise SchemaError(f"'{text}' is not an entry reference")
        return cls(m.group(1), m.group(2))

    def __str__(self) -> str:
        if self.entry is None:
            return str(self.idea)
        return self.entry + (f" in {self.idea}" if self.idea else "")

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Ref) and (self.entry, self.idea) == (other.entry, other.idea)

    def __hash__(self) -> int:
        return hash((self.entry, self.idea))

    def __repr__(self) -> str:
        return f"Ref({str(self)!r})"


class Link:
    def __init__(self, name: str, refs: Iterable[Ref]) -> None:
        self.name = name
        self.refs = list(refs)

    def render(self) -> str:
        return f"*{self.name}:* " + ", ".join(str(r) for r in self.refs)


class Note:
    """A dated note. Fields used depend on kind (G§9 note-line)."""

    def __init__(
        self,
        kind: str,
        date: str,
        person: str | None = None,
        value: str | None = None,
        reason: str | None = None,
        ref: Ref | None = None,
        by_op: str | None = None,
        by: str | None = None,
        by_idea: str | None = None,
        citation: Citation | None = None,
    ) -> None:
        self.kind = kind
        self.date = date
        self.person = person
        self.value = value  # priority or state; for `reopened`, "answer" or "fix" (what is now)
        self.reason = reason
        self.ref = ref  # reopened: answer or fix now; invalidated by: the entry, with its idea; fixed by: the fix
        self.by_op = by_op  # set aside: "killed" | "superseded"
        self.by = by  # set aside: entry id
        self.by_idea = by_idea  # set aside: the idea of `by`, when another idea (a take-down)
        self.citation = citation  # also in

    @classmethod
    def also_in(cls, citation: Citation) -> Note:
        return cls("also in", citation.date, citation=citation)

    def render(self) -> str:
        k = self.kind
        if k == "confirmed by":
            return f"*confirmed by:* {self.person} · {self.date}"
        if k == "priority":
            return f"*priority:* {self.value} · {self.date} · {self.reason}"
        if k == "reopened":
            # `-`: the answer or fix was withdrawn (release 4)
            return f"*reopened:* {self.date} · {self.value or 'answer'} now {self.ref or '-'}"
        if k == "fixed by":
            return f"*fixed by:* {self.date} · {self.ref} · {self.person} · {self.reason}"
        if k == "set aside":
            return f"*set aside:* {self.date} · {self.by_op} by {self.by}" + (
                f" in {self.by_idea}" if self.by_idea else ""
            )
        if k == "also in" and self.citation is not None:
            return f"*also in:* {self.citation.render()}"
        if k == "invalidated by":
            return f"*invalidated by:* {self.date} · {self.ref}"
        if k == "state":
            if self.person is not None:  # an accepted risk, or any state of a Flaw
                return f"*state:* {self.value} · {self.date} · {self.person} · {self.reason}"
            return f"*state:* {self.value} · {self.date} · {self.reason}"
        raise ValueError(k)


# A line of an entry's tail.
TailItem = Union[Link, Note]
SomeSource = TypeVar("SomeSource", bound=Source)


def _parse_link(name: str, rest: str) -> Link:
    refs = [Ref.parse(p) for p in rest.split(", ")]
    for r in refs:
        if r.entry is None and name != "addresses":
            raise SchemaError(f"'{name}' must point to entries, not '{r}'")
    return Link(name, refs)


def _parse_answered_by(rest: str) -> Link:
    r = Ref.parse(rest)
    if r.entry is None:
        raise SchemaError("'answered by' must point to an entry")
    return Link("answered by", [r])


def _parse_forked_to(rest: str) -> Link:
    if not IDEA_ID_RE.match(rest):
        raise SchemaError("'forked to' must name one idea ID")
    return Link("forked to", [Ref(None, rest)])


def _parse_invalidates(rest: str) -> Link:
    m = REF_RE.match(rest)
    if not m or not m.group(2):
        raise SchemaError("'invalidates' must be '<entry> in <idea>'")
    return Link("invalidates", [Ref(m.group(1), m.group(2))])


def _parse_also_in(rest: str) -> Note:
    try:
        return Note.also_in(citations.parse_citation(rest))
    except BadSource as ex:
        raise SchemaError(f"'also in' must be {CITATION_FORM}: {ex}") from ex


def _parse_invalidated_by(rest: str) -> Note:
    parts = rest.split(SEP)
    m = REF_RE.match(parts[1]) if len(parts) == 2 else None
    if not m or not m.group(2) or not valid_date(parts[0]):
        raise SchemaError("'invalidated by' must be '<date> · <entry> in <idea>'")
    return Note("invalidated by", parts[0], ref=Ref(m.group(1), m.group(2)))


def _parse_confirmed_by(rest: str) -> Note:
    parts = rest.split(SEP)
    if len(parts) != 2 or not valid_date(parts[1]) or free_text_error(parts[0], "a person", comma=False):
        raise SchemaError("'confirmed by' must be '<person> · <date>'")
    return Note("confirmed by", parts[1], person=parts[0])


def _parse_priority(rest: str) -> Note:
    parts = rest.split(SEP)
    if (
        len(parts) != 3
        or parts[0] not in grammar.PRIORITIES
        or not valid_date(parts[1])
        or free_text_error(parts[2], "a reason")
    ):
        raise SchemaError("'priority' must be '<must|should|could|won't> · <date> · <reason>'")
    return Note("priority", parts[1], value=parts[0], reason=parts[2])


def _parse_reopened(rest: str) -> Note:
    parts = rest.split(SEP)
    if len(parts) != 2 or not valid_date(parts[0]) or not parts[1].startswith("answer now "):
        raise SchemaError("'reopened' must be '<date> · answer now <entry>'")
    if parts[1] == "answer now -":  # the answer was withdrawn (release 4)
        return Note("reopened", parts[0])
    r = Ref.parse(parts[1][len("answer now ") :])
    if r.entry is None:
        raise SchemaError("'reopened' must name an entry")
    return Note("reopened", parts[0], ref=r)


def _parse_set_aside(rest: str) -> Note:
    parts = rest.split(SEP)
    m = re.match(rf"^(killed|superseded) by ({ENTRY_ID})(?: in ({IDEA_ID}))?$", parts[1]) if len(parts) == 2 else None
    if not m or not valid_date(parts[0]):
        raise SchemaError("'set aside' must be '<date> · killed by <entry>' or '<date> · superseded by <entry>'")
    return Note("set aside", parts[0], by_op=m.group(1), by=m.group(2), by_idea=m.group(3))


def _parse_state(rest: str) -> Note:
    parts = rest.split(SEP)
    if parts and parts[0] == "accepted":
        return _parse_accepted_state(parts)
    if (
        len(parts) != 3
        or parts[0] not in ("open", "mitigated")
        or not valid_date(parts[1])
        or free_text_error(parts[2], "a reason")
    ):
        raise SchemaError("'state' must be '<open|mitigated> · <date> · <reason>'")
    return Note("state", parts[1], value=parts[0], reason=parts[2])


def _parse_accepted_state(parts: list[str]) -> Note:
    if (
        len(parts) != 4
        or not valid_date(parts[1])
        or free_text_error(parts[2], "a person", comma=False)
        or free_text_error(parts[3], "a reason")
    ):
        raise SchemaError("'state: accepted' must be 'accepted · <date> · <person> · <reason>'")
    return Note("state", parts[1], value="accepted", person=parts[2], reason=parts[3])


def _parse_fixed_by(rest: str) -> Note:
    parts = rest.split(SEP)
    m = REF_RE.match(parts[1]) if len(parts) == 4 else None
    if (
        not m
        or not valid_date(parts[0])
        or free_text_error(parts[2], "a person", comma=False)
        or free_text_error(parts[3], "a reason")
    ):
        raise SchemaError("'fixed by' must be '<date> · <entry> · <person> · <reason>'")
    return Note("fixed by", parts[0], person=parts[2], reason=parts[3], ref=Ref(m.group(1), m.group(2)))


def _parse_flaw_state(rest: str) -> Note:
    parts = rest.split(SEP)
    if (
        len(parts) != 4
        or parts[0] not in grammar.FLAW_STATES
        or not valid_date(parts[1])
        or free_text_error(parts[2], "a person", comma=False)
        or free_text_error(parts[3], "a reason")
    ):
        raise SchemaError("a Flaw's 'state' must be '<open|accepted> · <date> · <person> · <reason>'")
    return Note("state", parts[1], value=parts[0], person=parts[2], reason=parts[3])


def _parse_fix_reopened(rest: str) -> Note:
    parts = rest.split(SEP)
    if len(parts) == 2 and parts[1] == "fix now -" and valid_date(parts[0]):  # the fix was withdrawn (release 4)
        return Note("reopened", parts[0], value="fix")
    m = REF_RE.match(parts[1][len("fix now ") :]) if len(parts) == 2 and parts[1].startswith("fix now ") else None
    if not m or not valid_date(parts[0]):
        raise SchemaError("a Flaw's 'reopened' must be '<date> · fix now <entry>'")
    return Note("reopened", parts[0], value="fix", ref=Ref(m.group(1), m.group(2)))


# The links and notes with a grammar of their own; every other link is a list of references.
_TAIL_PARSERS: dict[str, Callable[[str], TailItem]] = {
    "answered by": _parse_answered_by,
    "forked to": _parse_forked_to,
    "invalidates": _parse_invalidates,
    "also in": _parse_also_in,
    "invalidated by": _parse_invalidated_by,
    "confirmed by": _parse_confirmed_by,
    "priority": _parse_priority,
    "reopened": _parse_reopened,
    "set aside": _parse_set_aside,
    "state": _parse_state,
    "fixed by": _parse_fixed_by,
}
# On a Flaw, `state` and `reopened` have forms of their own (G§9, release 3).
_FLAW_TAIL_PARSERS: dict[str, Callable[[str], TailItem]] = {
    "state": _parse_flaw_state,
    "reopened": _parse_fix_reopened,
}


def parse_tail(line: str, allow_names: Container[str] | None = None, *, kind: str | None = None) -> TailItem:
    """Parse one tail line (a link or a note) of an entry of `kind` (None: read as release 2
    does). Raise SchemaError with the rule."""
    m = TAIL_RE.match(line)
    if not m:
        raise SchemaError(f"'{line}' is not a link or note line")
    name, rest = m.group(1), m.group(2)
    if allow_names is not None and name not in allow_names:
        raise SchemaError(f"'{name}' is not allowed here")
    if name in grammar.LINK_NAMES or name == "addresses":
        return _parse_link(name, rest)
    parser = (_FLAW_TAIL_PARSERS.get(name) if kind == "FL" else None) or _TAIL_PARSERS.get(name)
    if parser is None:
        raise SchemaError(f"unknown link or note '{name}'")
    return parser(rest)


def _source_error(kind: str, source: str) -> str | None:
    """A `stated` person, a `reviewed` reviewer (also without '; '), or a `discovered` location."""
    if kind == "reviewed":
        if "; " in source:
            return "a reviewer must not contain '; '"
        return free_text_error(source, "a reviewer", comma=False)
    return free_text_error(source, "a person" if kind == "stated" else "a location", comma=(kind != "stated"))


class Provenance:
    def __init__(
        self,
        kind: str,
        source: str | None = None,
        from_refs: list[Ref] | None = None,
        date: str | None = None,
        citation: Citation | None = None,
    ) -> None:
        self.kind = kind
        self.source = source  # person or location
        self.from_refs = from_refs or []
        self.date = date
        self.citation = citation  # imported: the passage it rests on first

    @classmethod
    def imported(cls, citation: Citation) -> Provenance:
        return cls("imported", date=citation.date, citation=citation)

    @classmethod
    def parse(cls, line: str) -> Provenance:
        m = re.match(r"^`(stated|discovered|derived|assumed|imported|reviewed)` · (.*)$", line)
        if not m:
            raise SchemaError(f"'{line}' is not a provenance line")
        kind, rest = m.group(1), m.group(2)
        if kind == "imported":
            try:
                return cls.imported(citations.parse_citation(rest))
            except BadSource as ex:
                raise SchemaError(f"an imported provenance must be '`imported` · ' and {CITATION_FORM}: {ex}") from ex
        parts = rest.split(SEP)
        if len(parts) != 2 or not valid_date(parts[1]):
            raise SchemaError(f"provenance must be '`{kind}` · <source> · <date>'")
        mid, date = parts
        if kind == "derived":
            if not mid.startswith("from "):
                raise SchemaError("a derived provenance must be '`derived` · from <entries> · <date>'")
            refs = [Ref.parse(p) for p in mid[5:].split(", ")]
            if any(r.entry is None for r in refs):
                raise SchemaError("a derived provenance must name entries")
            return cls(kind, None, refs, date)
        if kind == "assumed":
            if mid != "-":
                raise SchemaError("an assumed provenance must be '`assumed` · - · <date>'")
            return cls(kind, None, None, date)
        err = _source_error(kind, mid)
        if err:
            raise SchemaError(err)
        return cls(kind, mid, None, date)

    def render(self) -> str:
        if self.citation is not None:
            return f"`{self.kind}` · {self.citation.render()}"
        if self.kind == "derived":
            mid = "from " + ", ".join(str(r) for r in self.from_refs)
        elif self.kind == "assumed":
            mid = "-"
        else:
            mid = self.source
        return f"`{self.kind}` · {mid} · {self.date}"


class Entry:
    def __init__(
        self,
        ident: str,
        headline: str,
        provenance: Provenance,
        body: Iterable[str] | None = None,
        tail: Iterable[TailItem] | None = None,
        *,
        flaw_type: str | None = None,
    ) -> None:
        self.id = ident
        self.headline = headline
        self.provenance = provenance
        self.body = list(body or [])
        self.tail = list(tail or [])
        self.flaw_type = flaw_type  # Flaws only: written in the heading before the headline
        self.resolved = False  # questions only: in Resolved
        self.fixed = False  # Flaws only: in Fixed

    @property
    def prefix(self) -> str:
        return prefix_of(self.id)

    @property
    def number(self) -> int:
        return number_of(self.id)

    def links(self, name: str | None = None) -> list[Link]:
        return [t for t in self.tail if isinstance(t, Link) and (name is None or t.name == name)]

    def notes(self, kind: str | None = None) -> list[Note]:
        return [t for t in self.tail if isinstance(t, Note) and (kind is None or t.kind == kind)]

    def latest_note(self, kind: str) -> Note | None:
        ns = self.notes(kind)
        return ns[-1] if ns else None

    def targets(self) -> list[Ref]:
        """A Flaw's targets, as cited, from every `targets` link in order."""
        return [r for link in self.links("targets") for r in link.refs]

    def heading_text(self) -> str:
        """What the heading says after the identifier: the headline, after a Flaw's type."""
        return f"{self.flaw_type}: {self.headline}" if self.flaw_type else self.headline

    def cited(self) -> list[Ref]:
        """What the entry cites: its provenance's `from` refs, then its links' refs."""
        return list(self.provenance.from_refs) + [r for link in self.links() for r in link.refs]

    def citations(self) -> Iterator[tuple[Ref, str]]:
        """Yield (Ref, place) for every entry the entry cites: its `derived` from-list, its
        links, and the entries its `reopened`, `set aside`, `invalidated by` and `fixed by`
        notes name (G§4)."""
        for r in self.provenance.from_refs:
            yield r, "derived from"
        for t in self.tail:
            if isinstance(t, Link):
                for r in t.refs:
                    if r.entry is not None:
                        yield r, t.name
            elif t.kind == "reopened" and t.ref is not None:
                yield t.ref, "reopened"
            elif t.kind == "set aside":
                yield Ref(t.by, t.by_idea), "set aside"
            elif t.kind in ("invalidated by", "fixed by") and t.ref is not None:
                yield t.ref, t.kind

    def passages(self) -> list[Citation]:
        """The citations of sources that it rests on, as written: its provenance's, then its
        `also in` notes'. `citations.compared` leaves out those that another took the place of."""
        first = self.provenance.citation
        return ([first] if first else []) + [n.citation for n in self.notes("also in") if n.citation]

    def cite_with(self, change: Callable[[Citation], Citation]) -> None:
        """Rewrite every citation of a source in place."""
        if self.provenance.citation is not None:
            self.provenance = Provenance.imported(change(self.provenance.citation))
        self.tail = [
            Note.also_in(change(t.citation)) if isinstance(t, Note) and t.citation is not None else t for t in self.tail
        ]

    def dependency_refs(self, *, answers: bool = True) -> Iterator[Ref]:
        """What the entry rests on, as the entries left resting on a withdrawn one are found
        (release 4): its `derived` from-list and its links, and, with `answers`, a resolved
        question's latest answer (an earlier one no longer counts). A fixed Flaw rests on
        nothing: it is settled."""
        if self.fixed:
            return
        yield from (r for r in self.provenance.from_refs if r.entry is not None)
        for link in self.links():
            if link.name not in ("answered by", "forked to"):
                yield from (r for r in link.refs if r.entry is not None)
        latest = self.links("answered by")[-1:]
        if answers and self.resolved and latest:
            yield latest[0].refs[0]

    def render(self) -> list[str]:
        out = [f"**{self.id} — {self.heading_text()}**", self.provenance.render()]
        out += [escape_line(b) for b in self.body]
        out += [t.render() for t in self.tail]
        return out


class HistoryRow:
    def __init__(self, old: str, new: str, op: str, date: str, note: str) -> None:
        self.old = old
        self.new = new
        self.op = op
        self.date = date
        self.note = note  # unescaped text

    def render(self) -> str:
        return f"| {self.old} | {self.new} | {self.op} | {self.date} | {escape_note(self.note)} |"


class Idea:
    def __init__(
        self,
        header: dict[str, Any],
        forked_from: Ref | None = None,
        problem: Iterable[str] | None = None,
        *,
        has_flaws_section: bool = False,
        has_sources_section: bool = False,
    ) -> None:
        self.header = header
        self.forked_from = forked_from  # Ref(entry, idea) or None
        self.problem = list(problem or [])
        self.has_flaws_section = has_flaws_section  # not before release 3
        self.has_sources_section = has_sources_section  # not before release 5
        self.sections: dict[str, list[Entry]] = {k: [] for k in grammar.SECTION_KEYS}
        self.sources: list[Source] = []
        self.resolution: list[str] = []  # lines without the leading "- "
        self.history: list[HistoryRow] = []

    # ---- basic access
    @property
    def id(self) -> str:
        return self.header["id"]

    @property
    def title(self) -> str:
        return self.header["title"]

    @property
    def status(self) -> str:
        return self.header["status"]

    @property
    def migrated(self) -> bool:
        """Whether the file is in this release's form: both later sections, and no citation that has
        a document's name for its source. Merging a branch from before the upgrade can bring one."""
        return self.has_flaws_section and self.has_sources_section and not any(self.old_citations())

    def old_citations(self) -> Iterator[Citation]:
        """The citations in the form of before release 5, in file order."""
        for e in self.entries():
            for c in e.passages():
                if c.names_document or (c.cited.pin is None and not self.has_sources_section):
                    yield c

    def source(self, ident: str) -> Source | None:
        return next((s for s in self.sources if s.id == ident), None)

    def entries(self) -> Iterator[Entry]:
        for k in grammar.SECTION_KEYS:
            yield from self.sections[k]

    def get(self, ident: str | None) -> Entry | None:
        for e in self.entries():
            if e.id == ident:
                return e
        return None

    def entry(self, ident: str | None) -> Entry:
        """The live entry `ident`, which the caller knows is there (KeyError if it is not)."""
        e = self.get(ident)
        if e is None:
            raise KeyError(ident)
        return e

    def section_key(self, entry: Entry) -> str:
        if entry.prefix == "Q":
            return "Qr" if entry.resolved else "Q"
        if entry.prefix == "FL":
            return "FLf" if entry.fixed else "FL"
        return entry.prefix

    def add_entry(self, entry: Entry) -> None:
        """File at its number's place in its section (normally the end)."""
        lst = self.sections[self.section_key(entry)]
        i = len(lst)
        while i > 0 and lst[i - 1].number > entry.number:
            i -= 1
        lst.insert(i, entry)

    def remove_entry(self, entry: Entry) -> None:
        self.sections[self.section_key(entry)].remove(entry)

    def set_resolved(self, q: Entry, *, resolved: bool) -> None:
        self.remove_entry(q)
        q.resolved = resolved
        self.add_entry(q)

    def set_fixed(self, fl: Entry, *, fixed: bool) -> None:
        self.remove_entry(fl)
        fl.fixed = fixed
        self.add_entry(fl)

    # ---- identity (G§6)
    def live(self) -> set[str]:
        return {e.id for e in self.entries()}

    def allocated(self) -> set[str]:
        return self.live() | {r.old for r in self.history}

    def is_allocated(self, ident: str) -> bool:
        return self.get(ident) is not None or any(r.old == ident for r in self.history)

    def next_number(self, prefix: str) -> int:
        nums = [number_of(i) for i in self.allocated() if prefix_of(i) == prefix]
        return max(nums, default=0) + 1

    def row_for(self, old: str | None) -> HistoryRow | None:
        for r in self.history:
            if r.old == old:
                return r
        return None

    def follow(self, ident: str | None) -> tuple[str | None, list[str]]:
        """Follow History forward. Return (end, path): end is a live ID, '-' or None (dead end)."""
        path: list[str] = []
        seen: set[str | None] = set()
        cur = ident
        while True:
            if self.get(cur) is not None:
                return cur, path
            if cur in seen:
                return None, path
            seen.add(cur)
            row = self.row_for(cur)
            if row is None:
                return None, path
            path.append(row.op)
            if row.new == "-":
                return "-", path
            cur = row.new

    def withdrawn_as(self, ident: str | None) -> str | None:
        """The identifier `ident`, followed forward, was withdrawn as (the Old of the
        `withdrawn` row its chain ends at), or None (release 4)."""
        cur = ident
        seen: set[str] = set()
        while cur is not None and cur not in seen and self.get(cur) is None:
            seen.add(cur)
            row = self.row_for(cur)
            if row is None:
                return None
            if row.new == "-":
                return cur if row.op == "withdrawn" else None
            cur = row.new
        return None

    def withdrawn(self, ident: str | None) -> bool:
        """Followed forward, `ident` ends at a `withdrawn` row (release 4)."""
        return self.withdrawn_as(ident) is not None

    def ref_withdrawn(self, ref: Ref, load: Load | None) -> bool:
        """`ref`, followed forward (into another idea too), ends at a `withdrawn` row."""
        idea = self if not ref.idea or ref.idea == self.id else (load(ref.idea) if load else None)
        return idea is not None and idea.withdrawn(ref.entry)

    def live_end(self, ident: str | None) -> str | None:
        """Where `ident` ends up when followed, or None when it ends nowhere live."""
        end, _ = self.follow(ident)
        return None if end in (None, "-") else end

    def live_entry(self, ident: str | None) -> Entry | None:
        """The live entry `ident` ends up at when followed, or None."""
        end = self.live_end(ident)
        return None if end is None else self.get(end)

    def is_standing(self, ident: str | None) -> bool:
        e = self.get(ident)
        return e is not None and e.prefix != "D" and not e.notes("set aside") and not e.notes("invalidated by")

    def taken_down(self, entry: str | Entry | None) -> bool:
        """Taken down from another idea (G§3): an `invalidated by` note, or a `set aside`
        note naming an entry of another idea."""
        e = self.get(entry) if isinstance(entry, str) else entry
        if e is None:
            return False
        return bool(e.notes("invalidated by")) or any(n.by_idea and n.by_idea != self.id for n in e.notes("set aside"))

    def is_open_question(self, ident: str | None) -> bool:
        e = self.get(ident)
        return e is not None and e.prefix == "Q" and not e.resolved and self.is_standing(ident)

    def priority(self, r: str | Entry) -> str:
        n = self.entry(r).latest_note("priority") if isinstance(r, str) else r.latest_note("priority")
        return n.value if n and n.value is not None else "must"

    def risk_state(self, rk: str | Entry) -> str:
        e = self.entry(rk) if isinstance(rk, str) else rk
        n = e.latest_note("state")
        return n.value if n and n.value is not None else "open"

    def lineage(self, ident: str) -> list[HistoryRow]:
        """History rows (move operations) leading back to the entry's first identifier, oldest first."""
        rows: list[HistoryRow] = []
        cur = ident
        seen: set[str] = set()
        while cur not in seen:
            seen.add(cur)
            row = next((r for r in self.history if r.new == cur and r.op in grammar.MOVE_OPERATIONS), None)
            if row is None:
                break
            rows.append(row)
            cur = row.old
        return list(reversed(rows))

    def lineage_kinds(self, ident: str) -> set[str]:
        rows = self.lineage(ident)
        kinds = {prefix_of(ident)}
        for r in rows:
            kinds.add(prefix_of(r.old))
        return kinds

    def thrash(self) -> int:
        """Moves that reverse an earlier move in the same lineage (G§6)."""
        count = 0
        for row in self.history:
            if row.op not in grammar.MOVE_OPERATIONS:
                continue
            earlier = [r.op for r in self.lineage(row.old)]
            if (row.op in ("demoted", "invalidated") and "promoted" in earlier) or (
                row.op == "promoted" and "demoted" in earlier
            ):
                count += 1
        return count

    # ---- following refs possibly into other ideas
    def resolve_ref(self, ref: Ref, load: Load | None) -> tuple[Idea | None, str | None]:
        """(idea, end) for a ref: end is a live ID, '-' or None; idea None if missing."""
        if ref.idea and ref.idea != self.id:
            other = load(ref.idea) if load else None
            if other is None:
                return None, None
            end, _ = other.follow(ref.entry)
            return other, end
        end, _ = self.follow(ref.entry)
        return self, end

    def answer_entity_stands(self, ref: Ref, load: Load | None, depth: int = 0) -> bool:
        """An answer stands if it ends at a standing I or CN, or one set aside by a
        `supersedes` whose superseding entry stands (G§5)."""
        if depth > 50:
            return False
        idea, end = self.resolve_ref(ref, load)
        if idea is None or end in (None, "-"):
            return False
        e = idea.entry(end)
        if e.prefix not in ("I", "CN") or e.notes("invalidated by"):
            return False
        aside = e.latest_note("set aside")
        if aside is None:
            return True
        if aside.by_op != "superseded":
            return False
        return idea.answer_entity_stands(Ref(aside.by, None), load, depth + 1)

    def answer_taken_down(self, ref: Ref, load: Load | None, depth: int = 0) -> bool:
        """The answer does not stand because an entry on its chain (followed forward, and
        through the superseder of a superseded answer) is taken down from another idea (G§5)."""
        if depth > 50:
            return False
        idea, end = self.resolve_ref(ref, load)
        if idea is None or end in (None, "-"):
            return False
        e = idea.entry(end)
        if idea.taken_down(e):
            return True
        aside = e.latest_note("set aside")
        if aside is not None and aside.by_op == "superseded" and not aside.by_idea:
            return idea.answer_taken_down(Ref(aside.by, None), load, depth + 1)
        return False

    def latest_answer(self, q: Entry) -> Ref | None:
        links = q.links("answered by")
        return links[-1].refs[0] if links else None

    def answer_stands(self, q: str | Entry, load: Load | None = None) -> bool:
        ref = self.latest_answer(self.entry(q) if isinstance(q, str) else q)
        return ref is not None and self.answer_entity_stands(ref, load)

    def answer_now(self, ref: Ref, load: Load | None) -> Ref | None:
        """The 'answer now' (or 'fix now') identifier for a reopened note: None when the chain
        ends at a `withdrawn` row, written `-` (release 4)."""
        idea, end = self.resolve_ref(ref, load)
        if idea is not None and end == "-" and idea.withdrawn(ref.entry):
            return None
        if idea is None or end in (None, "-"):
            return ref
        if idea is not self:
            return Ref(end, idea.id)
        return Ref(end, None)

    # ---- Flaws (release 3: G§3, G§4, G§5)
    def flaws(self) -> list[Entry]:
        """Every Flaw in the file: open and accepted ones, then fixed ones."""
        return self.sections["FL"] + self.sections["FLf"]

    def flaw_state(self, fl: Entry) -> str:
        """`open` or `accepted`: the latest `state` note, or `open` without one."""
        n = fl.latest_note("state")
        return n.value if n and n.value is not None else "open"

    def open_flaws(self) -> list[Entry]:
        """The Flaws under `## Flaws` whose state is not `accepted`."""
        return [fl for fl in self.sections["FL"] if self.flaw_state(fl) == "open"]

    def latest_fix(self, fl: Entry) -> Ref | None:
        """The entry the latest `fixed by` note names, or None."""
        n = fl.latest_note("fixed by")
        return n.ref if n else None

    def traced(self, ref: Ref, load: Load | None) -> Traced | None:
        """Where a citation ends when followed forward as a target is: through History, stopping
        at a `pruned` row (a pruned target is gone). None when it ends nowhere."""
        idea = self if not ref.idea or ref.idea == self.id else (load(ref.idea) if load else None)
        if idea is None:
            return None
        seen: set[str] = set()
        cur = ref.entry
        while cur is not None and cur not in seen:
            if idea.get(cur) is not None:
                return Traced(idea, cur, live=True)
            seen.add(cur)
            row = idea.row_for(cur)
            if row is None:
                return None
            if row.new == "-" or row.op == "pruned":
                return Traced(idea, cur, live=False)
            cur = row.new
        return None

    def target_ends(self, refs: Iterable[Ref], load: Load | None) -> set[tuple[str, str]]:
        """The (idea, entry) each target ends at, followed forward."""
        return {t.node for t in (self.traced(r, load) for r in refs) if t is not None}

    def fix_kind(self, fl: Entry, load: Load | None) -> str | None:
        """`b` when the fix, followed forward, ends where a target ends and that entry no longer
        stands (a target taken down); `a` for any other fix; None for a Flaw never fixed."""
        fix = self.latest_fix(fl)
        if fix is None:
            return None
        return fix_kind_of(self, fix, fl.targets(), load)

    def fix_stands(self, fl: Entry, load: Load | None) -> bool:
        """Whether the latest fix still settles the Flaw ("Fixing a Flaw", "A fix stands")."""
        fix = self.latest_fix(fl)
        return fix is not None and fix_stands_for(self, fix, fl.targets(), load)

    def fix_taken_down(self, fl: Entry, load: Load | None) -> bool:
        """The fix does not stand because an entry on its chain was taken down from another idea."""
        fix = self.latest_fix(fl)
        return fix is not None and self.answer_taken_down(fix, load)

    def reviewer(self, fl: Entry) -> str:
        """Who raised a Flaw: its `reviewed` source, or, for a re-added Flaw, the reviewer in
        its predecessor's `pruned` note (G§5)."""
        if fl.provenance.kind == "reviewed":
            return fl.provenance.source or ""
        for r in fl.provenance.from_refs:
            row = self.row_for(r.entry)
            pruned = PrunedFlaw.read(row.note) if row is not None and row.op == "pruned" else None
            if pruned is not None:
                return pruned.reviewer
        return ""

    def entity_stands(self, ref: Ref, load: Load | None, depth: int = 0) -> bool:
        """`ref`, followed forward, stands, or is set aside by `supersedes` and its superseder,
        followed forward, stands."""
        if depth > 50:
            return False
        idea, end = self.resolve_ref(ref, load)
        if idea is None or end in (None, "-"):
            return False
        if idea.is_standing(end):
            return True
        e = idea.entry(end)
        aside = e.latest_note("set aside")
        if e.prefix == "D" or e.notes("invalidated by") or aside is None or aside.by_op != "superseded":
            return False
        return not aside.by_idea and idea.entity_stands(Ref(aside.by, None), load, depth + 1)

    # ---- citations (G§4)
    def citations(self) -> Iterator[tuple[Entry | None, Ref, str]]:
        """Yield (entry or None, Ref, place) for every citation of entries."""
        if self.forked_from:
            yield None, self.forked_from, "forked from"
        for e in self.entries():
            for r, place in e.citations():
                yield e, r, place
        for row in self.history:
            yield None, Ref(row.old, None), "History Old"
            if row.new != "-":
                yield None, Ref(row.new, None), "History New"

    # ---- G§4 queries
    def fails_must(self, load: Load | None = None) -> list[tuple[str, Ref]]:
        """[(conclusion id, requirement ref)] for standing conclusions failing standing must requirements."""
        out: list[tuple[str, Ref]] = []
        for e in self.sections["CN"]:
            if not self.is_standing(e.id):
                continue
            for link in e.links("fails"):
                for r in link.refs:
                    idea, end = self.resolve_ref(r, load)
                    if idea is None or end in (None, "-"):
                        continue
                    req = idea.entry(end)
                    if req.prefix == "R" and idea.is_standing(end) and idea.priority(req) == "must":
                        out.append((e.id, Ref(end, None if idea is self else idea.id)))
        return out

    def ref_gone(self, ref: Ref, load: Load | None) -> bool:
        """Followed forward, ends at a discarded entry or a closed risk, or passes a pruned row."""
        if ref.idea and ref.idea != self.id:
            idea = load(ref.idea) if load else None
            if idea is None:
                return True
        else:
            idea = self
        end, path = idea.follow(ref.entry)
        if end in (None, "-") or "pruned" in path:
            return True
        return idea.entry(end).prefix == "D"

    def gone_risks(self, load: Load | None = None) -> list[str]:
        out: list[str] = []
        for e in self.sections["RK"]:
            refs = [r for link in e.links("threatens") for r in link.refs]
            if refs and all(self.ref_gone(r, load) for r in refs):
                out.append(e.id)
        return out

    def resting_on_discarded(self, load: Load | None = None) -> list[tuple[str, Ref, Ref]]:
        out: list[tuple[str, Ref, Ref]] = []
        for e in self.entries():
            if e.prefix == "D":
                continue
            for link in e.links("rests on"):
                for r in link.refs:
                    idea, end = self.resolve_ref(r, load)
                    if idea is not None and end not in (None, "-") and idea.entry(end).prefix == "D":
                        out.append((e.id, r, Ref(end, None if idea is self else idea.id)))
        return out

    def contradicting_pairs(self, load: Load | None = None) -> list[tuple[str, Ref]]:
        out: list[tuple[str, Ref]] = []
        seen: set[frozenset[str]] = set()
        for e in self.entries():
            if not self.is_standing(e.id):
                continue
            for link in e.links("contradicts"):
                for r in link.refs:
                    idea, end = self.resolve_ref(r, load)
                    if idea is None or end in (None, "-") or not idea.is_standing(end):
                        continue
                    other = Ref(end, None if idea is self else idea.id)
                    key = frozenset([e.id, str(other)])
                    if key not in seen:
                        seen.add(key)
                        out.append((e.id, other))
        return out

    def contradicted_answers(self, load: Load | None = None) -> list[tuple[str, str, str]]:
        """[(question, answer, contradicting entry)] for each resolved question here whose
        answer, followed forward, a standing entry contradicts: in this idea, in the answer's
        idea, or by a `contradicts` link on the answer itself (G§4)."""
        out: list[tuple[str, str, str]] = []
        for q in self.sections["Qr"]:
            ref = self.latest_answer(q)
            if ref is None:
                continue
            aidea, aend = self.resolve_ref(ref, load)
            if aidea is None or aend in (None, "-"):
                continue
            answer = Ref(aend, None if aidea is self else aidea.id)
            out += [(q.id, str(answer), f) for f in self._contradictions_of(aidea, aend, load)]
        return out

    def _contradictions_of(self, aidea: Idea, aend: str, load: Load | None) -> list[str]:
        """The entries contradicting `aend` of `aidea`, named as seen from here, once each: the
        other target of each open contradiction Flaw, here or in the answer's idea, that targets
        it (release 3); and, for an idea not yet migrated, the standing entries a `contradicts`
        link joins to it (release 2)."""

        def name(idea: Idea, ident: str) -> str:
            return ident if idea is self else f"{ident} in {idea.id}"

        holders = [self] if aidea is self else [self, aidea]
        found = [self.name(node) for holder in holders for node in holder.contradicting(aidea.id, aend, load)]
        if not self.has_flaws_section:
            found += [
                name(idea, ident)
                for idea in holders
                for ident in _standing_entries_contradicting(idea, aidea.id, aend, load)
            ]
            found += [name(tidea, tend) for tidea, tend in _standing_entries_contradicted_by(aidea, aend, load)]
        return list(dict.fromkeys(found))

    def contradicting(self, idea_id: str, ident: str, load: Load | None) -> list[Node]:
        """The other target of each open contradiction Flaw of this idea one of whose targets,
        followed forward, is `ident` of `idea_id`."""
        out: list[Node] = []
        for fl in self.open_flaws():
            if fl.flaw_type != "contradiction":
                continue
            ends = [t.node for t in (self.traced(r, load) for r in fl.targets()) if t is not None]
            if (idea_id, ident) in ends:
                out += [n for n in ends if n != (idea_id, ident)]
        return out

    def legacy_pairs(self, load: Load | None = None, others: Iterable[str] = ()) -> list[tuple[Node, Node]]:
        """Release 2's open conflicts of an idea not yet migrated (G§4): pairs of standing entries
        joined by a `contradicts` link, followed forward, each (idea, entry) with the side carrying
        the link first, once each; none once the idea is migrated. `others` names the active and
        resolved ideas whose links into this idea count; each is read through `load`."""
        if self.has_flaws_section:
            return []
        pairs = [
            ((self.id, a), (other.idea or self.id, str(other.entry)))
            for a, other in self.contradicting_pairs(load)
            if not other.idea or _followed(load, other.idea)
        ]
        for oid in others:
            oidea = _followed(load, oid) if oid != self.id else None
            if oidea is not None:
                pairs += [((oid, a), (self.id, b)) for a, b in _standing_contradicts_into(oidea, self)]
        unique = {frozenset(p): p for p in reversed(pairs)}
        return [p for p in pairs if unique[frozenset(p)] is p]

    def legacy_conflicts(self, load: Load | None = None, others: Iterable[str] = ()) -> list[str]:
        """`legacy_pairs` as "<a> contradicts <b>", a side in another idea with " in IDEA-NNN"."""
        return [f"{self.name(a)} contradicts {self.name(b)}" for a, b in self.legacy_pairs(load, others)]

    def name(self, node: Node) -> str:
        """An entry as this idea cites it: `CN-2`, or `R-3 in IDEA-004` in another idea."""
        idea_id, ident = node
        return ident if idea_id == self.id else f"{ident} in {idea_id}"

    def set_aside_by_non_standing(self, load: Load | None = None) -> list[tuple[str, str]]:
        out: list[tuple[str, str]] = []
        for e in self.entries():
            for n in e.notes("set aside"):
                idea: Idea | None = self
                if n.by_idea and n.by_idea != self.id:
                    idea = load(n.by_idea) if load else None
                    if idea is None:
                        continue
                end, _ = idea.follow(n.by)
                if end in (None, "-") or not idea.is_standing(end):
                    out.append((e.id, f"{n.by}" + (f" in {n.by_idea}" if idea is not self else "")))
        return out

    def threatened_here(self, other: Idea) -> list[tuple[str, str, Ref]]:
        """Risks in `other` (not closed, standing) that threaten live entries of this idea."""
        out: list[tuple[str, str, Ref]] = []
        for rk in other.sections["RK"]:
            if not other.is_standing(rk.id):
                continue
            for link in rk.links("threatens"):
                for r in link.refs:
                    if r.idea == self.id:
                        end, _ = self.follow(r.entry)
                        if end not in (None, "-"):
                            out.append((rk.id, other.risk_state(rk), r))
        return out

    # ---- size
    def line_count(self) -> int:
        return render(self).count("\n")


# Reads another idea by ID (None when it is missing).
Load = Callable[[str], Optional[Idea]]
# (idea ID, entry ID): an entry of some idea.
Node = tuple[str, str]


def _followed(load: Load | None, idea_id: str) -> Idea | None:
    """The idea, when it is active or resolved (its links count); None otherwise."""
    idea = load(idea_id) if load else None
    return idea if idea is not None and idea.status in ("active", "resolved") else None


def _standing_contradicts_into(holder: Idea, idea: Idea) -> Iterator[tuple[str, str]]:
    """(entry of `holder`, standing entry of `idea`) for each `contradicts` link from a standing
    entry of `holder` that names an entry of `idea` which, followed forward, stands."""
    for e in holder.entries():
        if not holder.is_standing(e.id):
            continue
        for r in (r for link in e.links("contradicts") for r in link.refs if r.idea == idea.id):
            end = idea.live_end(r.entry)
            if end is not None and idea.is_standing(end):
                yield e.id, end


class Traced(NamedTuple):
    """Where a citation ends when followed forward: the idea, the last identifier on the
    chain, and whether it is live (not a closed, rejected, withdrawn or pruned row)."""

    idea: Idea
    ident: str
    live: bool

    @property
    def node(self) -> tuple[str, str]:
        return (self.idea.id, self.ident)

    @property
    def stands(self) -> bool:
        return self.live and self.idea.is_standing(self.ident)


class PrunedFlaw(NamedTuple):
    """What the History note of a pruned Flaw keeps: `<reviewer>; <type> of <targets>: <headline>`,
    or `<reviewer>; <type>: <headline>` with no target (G§5)."""

    reviewer: str
    flaw_type: str
    targets: list[Ref]
    headline: str

    @classmethod
    def of(cls, reviewer: str, fl: Entry) -> PrunedFlaw:
        return cls(reviewer, fl.flaw_type or "", fl.targets(), fl.headline)

    @classmethod
    def read(cls, note: str) -> PrunedFlaw | None:
        """The note as the writer wrote it: the reviewer up to the first `; `, the type up to
        ` of ` or `: `, the targets up to the next `: `, the headline after it."""
        reviewer, sep, rest = note.partition("; ")
        m = re.match(r"^([a-z]+)(?: of (.+?))?: (.+)$", rest)
        if not sep or m is None:
            return None
        try:
            targets = [Ref.parse(t) for t in m.group(2).split(", ")] if m.group(2) else []
        except SchemaError:
            return None
        return cls(reviewer, m.group(1), targets, m.group(3))

    @property
    def summary(self) -> str:
        """`<type> of <targets>: <headline>`, the targets as cited; `<type>: <headline>` without."""
        about = f" of {', '.join(str(r) for r in self.targets)}" if self.targets else ""
        return f"{self.flaw_type}{about}: {self.headline}"

    def note(self) -> str:
        return f"{self.reviewer}; {self.summary}"


def fix_kind_of(idea: Idea, fix: Ref, targets: list[Ref], load: Load | None) -> str:
    """`b` when `fix`, followed forward, ends where one of `targets` ends and that entry no
    longer stands; `a` otherwise ("Fixing a Flaw")."""
    end = idea.traced(fix, load)
    if end is not None and not end.stands and end.node in idea.target_ends(targets, load):
        return "b"
    return "a"


def fix_stands_for(idea: Idea, fix: Ref, targets: list[Ref], load: Load | None) -> bool:
    """A fix of kind (b) always stands. One of kind (a) stands while it, followed forward,
    stands (or its superseder does), and, when it is where a move of a target led, it is not a
    conclusion ("A fix stands")."""
    if fix_kind_of(idea, fix, targets, load) == "b":
        return True
    if not idea.entity_stands(fix, load):
        return False
    end = idea.traced(fix, load)
    moved_target = end is not None and end.node in idea.target_ends(targets, load)
    return not (moved_target and end is not None and prefix_of(end.ident) == "CN")


def _standing_entries_contradicting(idea: Idea, target_idea: str, target: str, load: Load | None) -> Iterator[str]:
    """The standing entries of `idea` with a `contradicts` link to `target` in `target_idea`."""
    for e in idea.entries():
        if not idea.is_standing(e.id):
            continue
        for link in e.links("contradicts"):
            for r in link.refs:
                tidea, tend = idea.resolve_ref(r, load)
                if tidea is not None and tidea.id == target_idea and tend == target:
                    yield e.id


def _standing_entries_contradicted_by(idea: Idea, ident: str, load: Load | None) -> Iterator[tuple[Idea, str]]:
    """The standing entries, with their ideas, that `ident`'s `contradicts` links point to."""
    for link in idea.entry(ident).links("contradicts"):
        for r in link.refs:
            tidea, tend = idea.resolve_ref(r, load)
            if tidea is None or tend in (None, "-") or not tidea.is_standing(tend):
                continue
            yield tidea, tend


# ---------------------------------------------------------------- placeholders


class Fakes:
    """Swap placeholders for parseable identifiers while checking provenance and tail lines."""

    def __init__(self) -> None:
        self.to_fake: dict[str, str] = {}
        self.from_fake: dict[str, str] = {}

    def hide(self, text: str) -> str:
        def rep(m: re.Match[str]) -> str:
            ph = m.group(0)
            if ph not in self.to_fake:
                fake = f"{m.group(1)}-{FAKE_BASE + len(self.to_fake) + 1}"
                self.to_fake[ph] = fake
                self.from_fake[fake] = ph
            return self.to_fake[ph]

        return PLACEHOLDER_RE.sub(rep, text)

    def show_ref(self, ref: Ref) -> Ref:
        return Ref(self.from_fake.get(ref.entry, ref.entry) if ref.entry is not None else None, ref.idea)

    def show_text(self, text: str | None) -> str | None:
        if not text or not self.from_fake:
            return text
        return re.sub(rf"\b{PREFIX}-\d+\b", lambda m: self.from_fake.get(m.group(0), m.group(0)), text)

    def show(self, item: TailItem) -> TailItem:
        if isinstance(item, Link):
            return Link(item.name, [self.show_ref(r) for r in item.refs])
        if item.ref is not None:
            item.ref = self.show_ref(item.ref)
        if item.by is not None:
            item.by = self.from_fake.get(item.by, item.by)
        item.person = self.show_text(item.person)
        item.reason = self.show_text(item.reason)
        if item.citation is not None:
            item.citation = self.show_citation(item.citation)
        return item

    def show_citation(self, citation: Citation) -> Citation:
        passage, reason = self.show_text(citation.cited.passage), self.show_text(citation.reason)
        return citation._replace(cited=citation.cited._replace(passage=passage or ""), reason=reason or "")


# ---------------------------------------------------------------- parse


def split_sections(lines: list[str], start: int) -> list[tuple[str, list[str], int]]:
    """Split body lines from `start` into (heading, content lines, first line number)."""
    segs: list[tuple[str, list[str], int]] = []
    cur: tuple[str, list[str], int] | None = None
    for i in range(start, len(lines)):
        line = lines[i]
        if line.startswith(("## ", "### ")):
            cur = (line, [], i + 1)
            segs.append(cur)
        elif cur is None:
            if line.strip():
                raise SchemaError(f"line {i + 1}: unexpected text before '## Problem'")
        else:
            cur[1].append(line)
    return segs


def trim_blank_lines(content: list[str]) -> list[str]:
    while content and content[0] == "":
        content = content[1:]
    while content and content[-1] == "":
        content = content[:-1]
    return content


def parse_entries(key: str, content: list[str], lineno: int, *, placeholders: bool = False) -> list[Entry]:
    """Entries of one section. With `placeholders`, headings and citations use placeholders
    (a staging file, G§13) and a heading with a real number is refused."""
    if content == [NONE_YET]:
        return []
    if not content:
        raise SchemaError(f"line {lineno}: section '{grammar.SECTION_TITLES[key]}' is empty; write '{NONE_YET}'")
    fakes = Fakes() if placeholders else None
    return [
        _parse_entry(key, ln, trim_blank_lines(raw), fakes) for ln, raw in _entry_chunks(key, content, lineno, fakes)
    ]


def _heading_re(fakes: Fakes | None) -> re.Pattern[str]:
    return HEADING_RE if fakes is None else PLACEHOLDER_HEADING_RE


def _entry_chunks(key: str, content: list[str], lineno: int, fakes: Fakes | None) -> list[tuple[int, list[str]]]:
    """The section's lines cut at each entry heading, with the heading's line number."""
    heading_re = _heading_re(fakes)
    chunks: list[tuple[int, list[str]]] = []
    for off, line in enumerate(content):
        if fakes is not None and HEADING_RE.match(line):
            raise SchemaError(f"line {lineno + off + 1}: a staged entry is headed by a placeholder, not a real number")
        if heading_re.match(line):
            chunks.append((lineno + off + 1, [line]))
        elif not chunks:
            raise SchemaError(f"line {lineno + off + 1}: text outside an entry in '{grammar.SECTION_TITLES[key]}'")
        else:
            chunks[-1][1].append(line)
    return chunks


def _parse_entry(key: str, ln: int, chunk: list[str], fakes: Fakes | None) -> Entry:
    """One entry (G§9): heading, provenance line, body, then links and notes."""
    m = _heading_re(fakes).match(chunk[0])
    if m is None:  # every chunk starts at a line heading_re matched, and trim_blank_lines keeps it
        raise SchemaError(f"line {ln}: expected an entry heading")
    prefix, num, headline = m.group(1), m.group(2), m.group(3)
    ident = f"{prefix}-{num}" if fakes is None else f"{prefix}-new{num}"
    if prefix != _SUBSECTION_KIND.get(key, key):
        raise SchemaError(f"line {ln}: {ident} is filed under '{grammar.SECTION_TITLES[key]}'")
    if len(chunk) < 2:
        raise SchemaError(f"line {ln}: {ident} has no provenance line")
    flaw_type, headline = split_flaw_headline(prefix, headline, f"line {ln}: {ident}")
    prov = _parse_entry_provenance(ln + 1, chunk[1], fakes)
    body, tail = _parse_body_and_tail(ident, ln + 2, chunk[2:], fakes)
    e = Entry(ident, headline, prov, body, tail, flaw_type=flaw_type)
    e.resolved = key == "Qr"
    e.fixed = key == "FLf"
    return e


# The subsections, and the kind of entry filed under each.
_SUBSECTION_KIND = {"Qr": "Q", "FLf": "FL"}


def split_flaw_headline(prefix: str, text: str, where: str) -> tuple[str | None, str]:
    """(type, headline) of a heading's text: a Flaw's starts with its type (G§9); any other
    entry's is all headline. Raise SchemaError, after `where`, for a Flaw with no valid type."""
    if prefix != "FL":
        return None, text
    m = FLAW_HEADLINE_RE.match(text)
    if m is None:
        raise SchemaError(f"{where}'s heading must start with its type: one of {', '.join(grammar.FLAW_TYPES)}")
    return m.group(1), m.group(2)


def _parse_entry_provenance(ln: int, line: str, fakes: Fakes | None) -> Provenance:
    try:
        prov = Provenance.parse(fakes.hide(line) if fakes else line)
    except SchemaError as ex:
        raise SchemaError(f"line {ln}: {ex}") from ex
    if fakes:
        prov.from_refs = [fakes.show_ref(r) for r in prov.from_refs]
        prov.source = fakes.show_text(prov.source)
        prov.citation = prov.citation and fakes.show_citation(prov.citation)
    return prov


def _parse_body_and_tail(
    ident: str, ln: int, lines: list[str], fakes: Fakes | None
) -> tuple[list[str], list[TailItem]]:
    """The body lines, then from the first line starting with '*' on, the links and notes."""
    body: list[str] = []
    tail: list[TailItem] = []
    for j, line in enumerate(lines):
        if not tail and not line.startswith("*"):
            body.append(unescape_line(line))
            continue
        if not line.startswith("*"):
            raise SchemaError(f"line {ln + j}: body text after the links and notes of {ident}")
        try:
            kind = prefix_of(ident)
            tail.append(fakes.show(parse_tail(fakes.hide(line), kind=kind)) if fakes else parse_tail(line, kind=kind))
        except SchemaError as ex:
            raise SchemaError(f"line {ln + j}: {ex}") from ex
    return body, tail


_HEADER_LINES = 13  # the header is 13 lines
_FLAW_TITLES = [grammar.SECTION_TITLES[k] for k in grammar.FLAW_SECTION_KEYS]


def _section_order(got: list[str]) -> list[str]:
    """The sections of an idea file in order. `## Flaws` and `### Fixed` are there from release 3 on,
    and `## Sources` from release 5 on."""
    has_flaws, has_sources = _FLAW_TITLES[0] in got, grammar.SOURCES_TITLE in got
    keys = [k for k in grammar.SECTION_KEYS if has_flaws or k not in grammar.FLAW_SECTION_KEYS]
    sources = [grammar.SOURCES_TITLE] if has_sources else []
    return ["## Problem", *(grammar.SECTION_TITLES[k] for k in keys), *sources, "## Resolution", "## History"]


class _BodyLines:
    """The body's lines with a cursor; failures name the line in the whole file."""

    def __init__(self, lines: list[str]) -> None:
        self.lines = lines
        self.i = 0

    def fail(self, msg: str) -> NoReturn:
        raise SchemaError(f"line {_HEADER_LINES + self.i + 1}: {msg}")

    def current(self) -> str | None:
        return self.lines[self.i] if self.i < len(self.lines) else None

    def expect(self, want: str, msg: str) -> None:
        if self.current() != want:
            self.fail(msg)
        self.i += 1


def parse(text: str) -> Idea:
    """Parse a whole idea file. Raise SchemaError (invariant 1) with a line number."""
    if not text.endswith("\n"):
        raise SchemaError("the file must end with a line break")
    header, body = read_header(text)
    lines = body.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    cursor = _BodyLines(lines)
    forked_from = _parse_preamble(cursor, header)
    segs = split_sections(lines, cursor.i)
    headings = [s[0] for s in segs]
    _check_section_order(headings)
    idea = Idea(
        header,
        forked_from,
        has_flaws_section=_FLAW_TITLES[0] in headings,
        has_sources_section=grammar.SOURCES_TITLE in headings,
    )
    for heading, seg_content, seg_ln in segs:
        _parse_section(idea, heading, trim_blank_lines(seg_content), seg_ln + _HEADER_LINES)
    return idea


def _parse_preamble(cursor: _BodyLines, header: dict[str, Any]) -> Ref | None:
    """The lines between the header and '## Problem'; returns the forked-from reference."""
    cursor.expect("", "expected a blank line after the header")
    _parse_title_line(cursor, header)
    cursor.expect("", "expected a blank line after the title")
    forked_from = _parse_forked_from(cursor)
    cursor.expect(grammar.CONTRACT, "expected the re-entry contract")
    return forked_from


def _parse_title_line(cursor: _BodyLines, header: dict[str, Any]) -> None:
    line = cursor.current()
    if line is None:
        cursor.fail("the title line is missing")
    m = TITLE_RE.match(line)
    if m is None:
        cursor.fail("expected the title line '# IDEA-NNN — <title>'")
    if m.group(1) != header["id"]:
        cursor.fail("the title line's ID differs from the header's")
    if m.group(2) != header["title"]:
        cursor.fail("the title line differs from the header's title")
    cursor.i += 1


def _parse_forked_from(cursor: _BodyLines) -> Ref | None:
    line = cursor.current()
    if line is None or not line.startswith("*forked from:*"):
        return None
    m = FORKED_FROM_RE.match(line)
    if m is None:
        cursor.fail("expected '*forked from:* Q-n in IDEA-NNN'")
    cursor.i += 1
    cursor.expect("", "expected a blank line after the forked-from line")
    return Ref(m.group(1), m.group(2))


def _check_section_order(got: list[str]) -> None:
    order = _section_order(got)
    for want, have in zip(order, got + [None] * len(order)):
        if want != have:
            raise SchemaError(
                f"expected section '{want}', found {('`' + have + '`') if have else 'the end of the file'}"
            )


def _parse_section(idea: Idea, heading: str, content: list[str], ln: int) -> None:
    parse_special = _SPECIAL_SECTIONS.get(heading)
    if parse_special is not None:
        parse_special(idea, content, ln)
        return
    key = next(k for k in grammar.SECTION_KEYS if grammar.SECTION_TITLES[k] == heading)
    idea.sections[key] = parse_entries(key, content, ln)
    for e in idea.sections[key]:
        for citation in e.passages():
            if err := citations.filed_error(citation):
                raise SchemaError(f"section '{heading}': {e.id}: {err}")


def _parse_sources(idea: Idea, content: list[str], ln: int) -> None:
    if content != [NONE_YET]:
        idea.sources = [parse_one_source(chunk, at, citations.parse_source) for at, chunk in source_chunks(content, ln)]


def source_chunks(content: list[str], lineno: int) -> Iterator[tuple[int, list[str]]]:
    """The lines of `## Sources` cut at each source's heading, with the heading's line number."""
    if not content:
        raise SchemaError(f"line {lineno}: section '{grammar.SOURCES_TITLE}' is empty; write '{NONE_YET}'")
    starts = [i for i, line in enumerate(content) if line.startswith("**")]
    if not starts or starts[0] != 0:
        raise SchemaError(f"line {lineno + 1}: text outside a source in '{grammar.SOURCES_TITLE}'")
    for start, end in zip(starts, [*starts[1:], len(content)]):
        yield lineno + start + 1, trim_blank_lines(content[start:end])


def parse_one_source(chunk: list[str], lineno: int, parser: Callable[[list[str]], SomeSource]) -> SomeSource:
    try:
        return parser(chunk)
    except BadSource as ex:
        raise SchemaError(f"line {lineno + ex.line}: {ex}") from ex


def _parse_problem(idea: Idea, content: list[str], ln: int) -> None:
    if not content:
        raise SchemaError(f"line {ln}: the Problem section is empty")
    idea.problem = [unescape_line(c) for c in content]


def _parse_resolution(idea: Idea, content: list[str], ln: int) -> None:
    if content == [NONE_YET]:
        return
    for off, c in enumerate(content):
        if not any(r.match(c) for r in RESOLUTION_RES):
            raise SchemaError(f"line {ln + off + 2}: '{c}' is not a resolution line")
        idea.resolution.append(c[2:])


def _parse_history(idea: Idea, content: list[str], ln: int) -> None:
    if content == [NONE_YET]:
        return
    if content[:2] != HISTORY_HEAD:
        raise SchemaError(f"line {ln + 2}: expected the History table header")
    for off, c in enumerate(content[2:]):
        m = HISTORY_RE.match(c)
        if not m or m.group(3) not in grammar.HISTORY_OPERATIONS or not valid_date(m.group(4)):
            raise SchemaError(f"line {ln + off + 4}: '{c}' is not a History row")
        idea.history.append(HistoryRow(m.group(1), m.group(2), m.group(3), m.group(4), unescape_note(m.group(5))))


_SPECIAL_SECTIONS: dict[str, Callable[[Idea, list[str], int], None]] = {
    "## Problem": _parse_problem,
    grammar.SOURCES_TITLE: _parse_sources,
    "## Resolution": _parse_resolution,
    "## History": _parse_history,
}


# ---------------------------------------------------------------- render


def render_section(title: str, items: Sequence[Entry] | Sequence[Source]) -> list[str]:
    out = [title, ""]
    for item in items:
        out += [*item.render(), ""]
    return out if items else [*out, NONE_YET, ""]


def render(idea: Idea) -> str:
    out: list[str] = []
    out.append(write_header(idea.header).rstrip("\n"))
    out.append("")
    out.append(f"# {idea.id} — {idea.title}")
    out.append("")
    if idea.forked_from:
        out.append(f"*forked from:* {idea.forked_from}")
        out.append("")
    out.append(grammar.CONTRACT)
    out.append("")
    out.append("## Problem")
    out.append("")
    out += [escape_line(p) for p in idea.problem]
    out.append("")
    for key in grammar.SECTION_KEYS:
        if idea.has_flaws_section or key not in grammar.FLAW_SECTION_KEYS:
            out += render_section(grammar.SECTION_TITLES[key], idea.sections[key])
    if idea.has_sources_section or idea.sources:
        out += render_section(grammar.SOURCES_TITLE, idea.sources)
    out.append("## Resolution")
    out.append("")
    if idea.resolution:
        out += ["- " + r for r in idea.resolution]
    else:
        out.append(NONE_YET)
    out.append("")
    out.append("## History")
    out.append("")
    if idea.history:
        out += HISTORY_HEAD
        out += [r.render() for r in idea.history]
    else:
        out.append(NONE_YET)
    return "\n".join(out) + "\n"


def new_idea(
    header: dict[str, Any], problem: list[str], forked_from: Ref | None = None, template: str | None = None
) -> Idea:
    """A new idea from the body template (templates/idea.md); with every section."""
    import string

    if template is None:
        return Idea(header, forked_from, problem, has_flaws_section=True, has_sources_section=True)
    ff = f"*forked from:* {forked_from}\n\n" if forked_from else ""
    body = string.Template(template).substitute(
        id=header["id"], title=header["title"], forked_from=ff, problem="\n".join(escape_line(p) for p in problem)
    )
    return parse(write_header(header) + "\n" + body)
