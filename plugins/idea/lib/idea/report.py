"""Reports (G§10): what the agent sends the writer for one turn."""

from __future__ import annotations

import re
from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from typing import Any, NamedTuple, Union, cast, overload

from . import citations, grammar
from .citations import BadSource, Citation, StagedSource
from .document import (
    IDEA_ID,
    PLACEHOLDER_RE,
    PREFIX,
    PREFIX_ALT,
    Fakes,
    Link,
    Note,
    Provenance,
    Ref,
    SchemaError,
    TailItem,
    parse_tail,
    split_flaw_headline,
    unescape_line,
)
from .freetext import NUM, free_text_error, headline_error

RID = rf"{PREFIX}-(?:new)?{NUM}"
RREF = rf"{RID}(?: in {IDEA_ID})?"
ARROW = r" (?:→|->) "
NEW_HEADING_RE = re.compile(rf"^\*\*({PREFIX_ALT})-new([1-9][0-9]*) — (.*)\*\*$")
REAL_HEADING_RE = re.compile(rf"^\*\*{PREFIX}-{NUM} — ")
SOURCE_START_RE = re.compile(rf"^\*\*S-new{NUM} — ")
STAGED_NAME_RE = re.compile(rf"\bS-new{NUM}\b")
# The places where S-newN may stand: a staged source's heading, and what a citation points at.
STAGED_NAME_PLACE_RE = re.compile(rf"^(?:\*\*|`imported` · |\*also in:\* |\*\*cite {RID}\*\* · )S-new{NUM}\b")
DIRECTIVE_START_RE = re.compile(
    r"^\*\*(move|merge|answer|link|confirm|prioritize|risk|cite|invalidate|kill|close|flaw|withdraw) "
)


class ReportError(ValueError):
    def __init__(self, line: int, message: str) -> None:
        super().__init__(f"report line {line}: {message}")
        self.line = line
        self.message = message


class NewEntry:
    def __init__(
        self,
        line: int,
        placeholder: str,
        headline: str,
        provenance: Provenance,
        body: list[str],
        tail: list[tuple[int, TailItem]],
        *,
        flaw_type: str | None = None,
    ) -> None:
        self.line = line
        self.placeholder = placeholder
        self.headline = headline
        self.provenance = provenance
        self.body = body
        self.tail = tail  # list of (line number, Link | Note)
        self.flaw_type = flaw_type  # a new Flaw's type (release 3)

    @property
    def prefix(self) -> str:
        return self.placeholder.split("-")[0]


# G§4 (release 3): no report writes a `contradicts` link.
CONTRADICTS_RETIRED = "'contradicts' is retired; record a contradiction Flaw instead: **FL-new1 — contradiction: …**"


class Directive:
    def __init__(self, line: int, kind: str, **fields: Any) -> None:
        self.line = line
        self.kind = kind
        self.fields = fields

    def __getattr__(self, name: str) -> Any:
        try:
            return self.__dict__["fields"][name]
        except KeyError:
            raise AttributeError(name) from None


ReportItem = Union[NewEntry, Directive]


class ReportedSource(NamedTuple):
    line: int
    source: StagedSource


class ReportedCitation(NamedTuple):
    """A citation of a source, with the staged entry that has it or the entry that a `cite` names."""

    line: int
    entry: str
    citation: Citation
    is_cite: bool


class Report:
    def __init__(
        self, items: list[ReportItem], placeholders: list[str], sources: Sequence[ReportedSource] = ()
    ) -> None:
        self.items = items
        self.sources = list(sources)  # the documents that an import read (release 5)
        self.placeholders = placeholders  # in order of first appearance

    @property
    def new_entries(self) -> list[NewEntry]:
        return [i for i in self.items if isinstance(i, NewEntry)]

    @property
    def directives(self) -> list[Directive]:
        return [i for i in self.items if isinstance(i, Directive)]

    def imports(self) -> bool:
        """True when it cites a document: in a new entry or by a `cite`, or has one to cite."""
        return bool(self.sources) or any(True for _ in self.citations())

    def citations(self) -> Iterator[ReportedCitation]:
        """Every citation of a source, in report order."""
        for item in self.items:
            if isinstance(item, NewEntry):
                if item.provenance.citation is not None:
                    yield ReportedCitation(item.line + 1, item.placeholder, item.provenance.citation, is_cite=False)
                for line, t in item.tail:
                    if isinstance(t, Note) and t.citation is not None:
                        yield ReportedCitation(line, item.placeholder, t.citation, is_cite=False)
            elif item.kind == "cite":
                yield ReportedCitation(item.line, item.entry, item.citation, is_cite=True)

    def confirms(self) -> list[tuple[int, str]]:
        """[(line, entry)] for each conclusion the report confirms: a `confirm`, a move to CN,
        or a new conclusion, with or without `confirmed by` (idea-import.md, Terms)."""
        out: list[tuple[int, str]] = []
        for item in self.items:
            if isinstance(item, NewEntry):
                if item.prefix == "CN":
                    out.append((item.line, item.placeholder))
            elif item.kind == "confirm" or (item.kind == "move" and item.target == "CN"):
                out.append((item.line, item.entry))
        return out

    def flaw_directives(self) -> list[Directive]:
        """The `flaw` directives, in report order (release 3)."""
        return [d for d in self.directives if d.kind == "flaw"]

    def take_downs(self) -> list[Directive]:
        return [d for d in self.directives if d.kind in grammar.TAKE_DOWNS]

    def reconciling(self) -> list[tuple[int, str]]:
        """[(line, what)] for everything G§10 accepts only in a reconciling report."""
        out: list[tuple[int, str]] = []
        for item in self.items:
            if isinstance(item, NewEntry):
                for ln, t in item.tail:
                    if isinstance(t, Link) and t.name in grammar.RECONCILING["links"]:
                        out.append((ln, f"a '{t.name}' link"))
                    if isinstance(t, Note) and t.kind in grammar.RECONCILING["new_entry_notes"]:
                        out.append((ln, f"a '{t.kind}' note on a new entry"))
            else:
                if item.kind in grammar.RECONCILING["directives"]:
                    out.append((item.line, f"'{item.kind}'"))
                elif item.kind == "risk" and item.state in grammar.RECONCILING["risk_states"]:
                    out.append((item.line, f"'risk → {item.state}'"))
                elif item.kind == "link" and item.name in grammar.RECONCILING["links"]:
                    out.append((item.line, f"a '{item.name}' link"))
        return out

    def renumber(self, mapping: Mapping[str, str]) -> Report:
        """Replace every placeholder, those of sources too, using mapping {placeholder: real id}."""
        numbers = _Numbers(mapping)
        return Report([numbers.item(i) for i in self.items], [])


class _Numbers:
    """Puts the real numbers in the place of the placeholders, prose included."""

    def __init__(self, mapping: Mapping[str, str]) -> None:
        self.mapping = mapping

    def item(self, item: ReportItem) -> ReportItem:
        if isinstance(item, Directive):
            return Directive(item.line, item.kind, **{name: self.field(v) for name, v in item.fields.items()})
        return NewEntry(
            item.line,
            self.mapping[item.placeholder],
            self.text(item.headline),
            self.provenance(item.provenance),
            [self.text(line) for line in item.body],
            [(line, self.tail_item(t)) for line, t in item.tail],
            flaw_type=item.flaw_type,
        )

    def field(self, value: Any) -> Any:
        if isinstance(value, Ref):
            return self.ref(value)
        if isinstance(value, Citation):
            return self.citation(value)
        if isinstance(value, list):
            return [self.field(v) for v in cast("list[Any]", value)]
        return self.text(value) if isinstance(value, str) else value

    @overload
    def text(self, text: str) -> str: ...
    @overload
    def text(self, text: None) -> None: ...
    def text(self, text: str | None) -> str | None:
        if text is None:
            return None
        return PLACEHOLDER_RE.sub(lambda m: self.mapping.get(m[0], m[0]), text)

    def ref(self, ref: Ref) -> Ref:
        return Ref(self.text(ref.entry), ref.idea)

    def citation(self, citation: Citation) -> Citation:
        return citation.with_sources(self.mapping)._replace(reason=self.text(citation.reason))

    def provenance(self, p: Provenance) -> Provenance:
        if p.citation is not None:
            return Provenance.imported(self.citation(p.citation))
        return Provenance(p.kind, self.text(p.source), [self.ref(r) for r in p.from_refs], p.date)

    def tail_item(self, t: TailItem) -> TailItem:
        if isinstance(t, Link):
            return Link(t.name, [self.ref(r) for r in t.refs])
        if t.citation is not None:
            return Note.also_in(self.citation(t.citation))
        ref = t.ref and self.ref(t.ref)
        return Note(
            t.kind, t.date, self.text(t.person), t.value, self.text(t.reason), ref, t.by_op, self.text(t.by), t.by_idea
        )


# ------------------------------------------------------------------ parsing


class _RawEntry(NamedTuple):
    """A new entry as first read: its heading, then its raw lines with their numbers."""

    line: int
    placeholder: str
    headline: str
    lines: list[tuple[int, str]]
    flaw_type: str | None

    @property
    def prefix(self) -> str:
        return self.placeholder.split("-")[0]


class _RawSource(NamedTuple):
    line: int
    lines: list[str]  # its heading first


def _ref(text: str, line: int) -> Ref:
    m = re.match(rf"^({RID})(?: in ({IDEA_ID}))?$", text.strip())
    if not m:
        raise ReportError(line, f"'{text}' is not an entry reference")
    if m.group(2) and PLACEHOLDER_RE.match(m.group(1)):
        raise ReportError(line, "a placeholder names a new entry in this idea, not in another idea")
    return Ref(m.group(1), m.group(2))


def _free(text: str, what: str, line: int, *, comma: bool = True) -> str:
    err = free_text_error(text, what, comma=comma)
    if err:
        raise ReportError(line, err)
    return text


# ------------------------------------------------------------------ directives


def parse_directive(line: str, n: int) -> Directive:
    start = DIRECTIVE_START_RE.match(line)
    if start is None:  # the caller matched DIRECTIVE_START_RE already
        raise ReportError(n, "not a directive")
    return _DIRECTIVE_PARSERS[start.group(1)](line, n)


def _parse_move(line: str, n: int) -> Directive:
    m = re.match(rf'^\*\*move ({RID}){ARROW}(\S+?)(?: as "(.*)")?\*\* · ([^ ]+) · (.*)$', line)
    if not m:
        raise ReportError(n, "a move must be '**move <entry> → <kind> [as \"<headline>\"]** · <operation> · <reason>'")
    target, headline, op, reason = m.group(2), m.group(3), m.group(4), m.group(5)
    if target not in grammar.MOVE_TARGETS:
        raise ReportError(n, f"'{target}' is not a kind an entry can move to ({', '.join(grammar.MOVE_TARGETS)})")
    if op not in grammar.MOVE_OPERATIONS:
        raise ReportError(n, f"unknown operation '{op}' (promoted, demoted, invalidated, killed or reframed)")
    if headline is not None:
        err = headline_error(headline)
        if err:
            raise ReportError(n, err)
    return Directive(
        n, "move", entry=m.group(1), target=target, headline=headline, op=op, reason=_free(reason, "a reason", n)
    )


def _parse_merge(line: str, n: int) -> Directive:
    m = re.match(rf"^\*\*merge ({RID}){ARROW}({RID})\*\* · (.*)$", line)
    if not m:
        raise ReportError(n, "a merge must be '**merge <entry> → <entry>** · <reason>'")
    return Directive(n, "merge", entry=m.group(1), into=m.group(2), reason=_free(m.group(3), "a reason", n))


def _parse_answer(line: str, n: int) -> Directive:
    m = re.match(rf"^\*\*answer ({RID}) by ({RREF})\*\*$", line)
    if not m:
        raise ReportError(n, "an answer must be '**answer <question> by <entry>**'")
    return Directive(n, "answer", entry=m.group(1), by=_ref(m.group(2), n))


def _parse_link(line: str, n: int) -> Directive:
    m = re.match(rf"^\*\*link ({RID})\*\* · ([a-z ]+) · (.*)$", line)
    if not m:
        raise ReportError(n, "a link must be '**link <entry>** · <link> · <entries>'")
    name = m.group(2)
    if name == "invalidates":
        raise ReportError(n, "invalidates is written by **invalidate**")
    if name == "contradicts":
        raise ReportError(n, CONTRADICTS_RETIRED)
    if name not in grammar.REPORT_LINKS:
        raise ReportError(n, f"unknown link '{name}'")
    refs = [_link_target(name, part.strip(), n) for part in m.group(3).split(", ")]
    return Directive(n, "link", entry=m.group(1), name=name, refs=refs)


def _link_target(name: str, part: str, n: int) -> Ref:
    if name == "addresses" and re.match(rf"^{IDEA_ID}$", part):
        return Ref(None, part)
    return _ref(part, n)


def _parse_confirm(line: str, n: int) -> Directive:
    m = re.match(rf"^\*\*confirm ({RID})\*\* · (.*)$", line)
    if not m:
        raise ReportError(n, "a confirm must be '**confirm <conclusion>** · <person>'")
    return Directive(n, "confirm", entry=m.group(1), person=_free(m.group(2), "a person", n, comma=False))


def _parse_prioritize(line: str, n: int) -> Directive:
    m = re.match(rf"^\*\*prioritize ({RID})\*\* · ([^ ]+) · (.*)$", line)
    if not m:
        raise ReportError(n, "a prioritize must be '**prioritize <requirement>** · <priority> · <reason>'")
    if m.group(2) not in grammar.PRIORITIES:
        raise ReportError(n, f"unknown priority '{m.group(2)}' (must, should, could or won't)")
    return Directive(n, "prioritize", entry=m.group(1), priority=m.group(2), reason=_free(m.group(3), "a reason", n))


def _parse_cite(line: str, n: int) -> Directive:
    m = re.match(rf"^\*\*cite ({RID})\*\* · (.*)$", line)
    if not m:
        raise ReportError(n, "a cite must be '**cite <entry>** · S-newN, <passage> · <reason>'")
    try:
        citation = citations.parse_citation(m.group(2), dated=False)
    except BadSource as ex:
        raise ReportError(n, str(ex)) from ex
    return Directive(n, "cite", entry=m.group(1), citation=citation)


def _take_down_parser(kind: str) -> Callable[[str, int], Directive]:
    def parse(line: str, n: int) -> Directive:
        m = re.match(rf"^\*\*{kind} ({RID}) in ({IDEA_ID}) by ({RID})\*\* · (.*)$", line)
        if not m:
            raise ReportError(n, f"a take-down must be '**{kind} <entry> in <idea> by <entry>** · <reason>'")
        if PLACEHOLDER_RE.match(m.group(1)):
            raise ReportError(n, "a placeholder names a new entry in this idea, not in another idea")
        if PLACEHOLDER_RE.match(m.group(3)):
            raise ReportError(n, "the entry that takes down must already be in the idea; record it first")
        return Directive(
            n, kind, entry=m.group(1), idea=m.group(2), by=m.group(3), reason=_free(m.group(4), "a reason", n)
        )

    return parse


def _parse_risk(line: str, n: int) -> Directive:
    m = re.match(rf"^\*\*risk ({RID}){ARROW}(open|mitigated|closed)\*\* · (.*)$", line)
    if m:
        return Directive(n, "risk", entry=m.group(1), state=m.group(2), reason=_free(m.group(3), "a reason", n))
    m = re.match(rf"^\*\*risk ({RID}){ARROW}accepted\*\* · (.*)$", line)
    if m:
        return _accepted_risk(m.group(1), m.group(2), n)
    m = re.match(rf"^\*\*risk ({RID}){ARROW}happened as ({RID})\*\* · (.*)$", line)
    if m:
        return Directive(
            n, "risk", entry=m.group(1), state="happened", caused=m.group(2), reason=_free(m.group(3), "a reason", n)
        )
    m = re.match(rf"^\*\*risk ({RID}){ARROW}(\S+?)\*\*", line)
    if m:
        raise ReportError(
            n, f"unknown risk state '{m.group(2)}' (open, mitigated, accepted, closed or happened as <entry>)"
        )
    raise ReportError(n, "a risk directive must be '**risk <risk> → <state>** · <reason>'")


def _accepted_risk(entry: str, rest: str, n: int) -> Directive:
    parts = rest.split(" · ")
    if len(parts) != 2:
        raise ReportError(n, "an accepted risk must be '**risk <risk> → accepted** · <person> · <reason>'")
    return Directive(
        n,
        "risk",
        entry=entry,
        state="accepted",
        person=_free(parts[0], "a person", n, comma=False),
        reason=_free(parts[1], "a reason", n),
    )


def _parse_flaw(line: str, n: int) -> Directive:
    """`**flaw FL-n → fixed by E** · person · reason`, or `→ accepted`, `→ open`, `→ rejected`."""
    m = re.match(rf"^\*\*flaw ({RID}){ARROW}(fixed by ({RREF})|accepted|open|rejected)\*\* · (.*)$", line)
    parts = m.group(4).split(" · ") if m else []
    if m is None or len(parts) != 2:
        raise ReportError(
            n,
            "a flaw directive must be '**flaw <Flaw> → fixed by <entry>|accepted|open|rejected** · <person> · <reason>'",
        )
    if not m.group(1).startswith("FL-"):
        raise ReportError(n, f"{m.group(1)} is not a Flaw; a flaw directive names a Flaw (FL-n)")
    fix = m.group(3)
    return Directive(
        n,
        "flaw",
        entry=m.group(1),
        state="fixed" if fix else m.group(2),
        by=_ref(fix, n) if fix else None,
        person=_free(parts[0], "a person", n, comma=False),
        reason=_free(parts[1], "a reason", n),
    )


def _parse_withdraw(line: str, n: int) -> Directive:
    """`**withdraw E** · person · reason` (release 4): only from a staging file, at its merge."""
    m = re.match(rf"^\*\*withdraw ({RID})\*\* · (.*)$", line)
    parts = m.group(2).split(" · ") if m else []
    if m is None or len(parts) != 2:
        raise ReportError(n, "a withdraw must be '**withdraw <entry>** · <person> · <reason>'")
    if PLACEHOLDER_RE.match(m.group(1)):
        raise ReportError(n, "a staged entry is never withdrawn; drop it from the staging file instead")
    return Directive(
        n,
        "withdraw",
        entry=m.group(1),
        person=_free(parts[0], "a person", n, comma=False),
        reason=_free(parts[1], "a reason", n),
    )


_DIRECTIVE_PARSERS: dict[str, Callable[[str, int], Directive]] = {
    "move": _parse_move,
    "merge": _parse_merge,
    "answer": _parse_answer,
    "link": _parse_link,
    "confirm": _parse_confirm,
    "prioritize": _parse_prioritize,
    "cite": _parse_cite,
    "risk": _parse_risk,
    "flaw": _parse_flaw,
    "withdraw": _parse_withdraw,
    **{kind: _take_down_parser(kind) for kind in grammar.TAKE_DOWNS},
}


# ------------------------------------------------------------------ reports


def parse_report(text: str, known: Collection[str] = frozenset()) -> Report:
    """Parse and check a report's form (G§10 step 1). Raise ReportError naming the line and rule.

    A placeholder in `known` (already staged) may be cited without being defined here.
    """
    lines = text.replace("\r\n", "\n").split("\n")
    items = _read_items(lines)
    _check_placeholders(lines, [i for i in items if isinstance(i, _RawEntry)], known)
    fakes = Fakes()
    out = [_new_entry(i, fakes) if isinstance(i, _RawEntry) else i for i in items if not isinstance(i, _RawSource)]
    sources = [_reported_source(i) for i in items if isinstance(i, _RawSource)]
    if not out and not sources:
        raise ReportError(1, "the report is empty")
    return Report(out, _placeholder_order(text), sources)


def stray_source_names(text: str) -> list[tuple[int, str]]:
    """[(line, message)] for each S-newN that stands anywhere but in a source's heading and in what
    a citation points at: such a name is gone after the merge."""
    return [
        (n, f"{m[0]} stands only in its source's heading and in citations: write the document's name")
        for n, line in enumerate(text.split("\n"), start=1)
        for m in STAGED_NAME_RE.finditer(STAGED_NAME_PLACE_RE.sub("", line))
    ]


def _reported_source(raw: _RawSource) -> ReportedSource:
    chunk = [line for line in raw.lines if line.strip()]
    try:
        return ReportedSource(raw.line, citations.parse_reported_source(chunk))
    except BadSource as ex:
        raise ReportError(raw.line + ex.line, str(ex)) from ex


def _read_items(lines: list[str]) -> list[Directive | _RawEntry | _RawSource]:
    """Split the report into directives, new entries and staged sources, the last two with their raw lines."""
    items: list[Directive | _RawEntry | _RawSource] = []
    cur: _RawEntry | _RawSource | None = None
    for n, line in enumerate(lines, start=1):
        if DIRECTIVE_START_RE.match(line):
            items.append(parse_directive(line, n))
            cur = None
        elif m := NEW_HEADING_RE.match(line):
            cur = _new_heading(m, n)
            items.append(cur)
        elif SOURCE_START_RE.match(line):
            cur = _RawSource(n, [line])
            items.append(cur)
        elif REAL_HEADING_RE.match(line):
            raise ReportError(
                n,
                "a heading with a real number: a report cannot rewrite an existing entry; "
                "add a new entry that supersedes it, or move it",
            )
        elif isinstance(cur, _RawSource):
            cur.lines.append(line)
        elif cur is not None:
            cur.lines.append((n, line))
        elif line.strip():
            raise ReportError(n, f"'{line}' is outside any entry or directive")
    return items


def _new_heading(m: re.Match[str], n: int) -> _RawEntry:
    if m.group(1) == "D":
        raise ReportError(n, "a discarded entry cannot be added; discarding is a move")
    placeholder = f"{m.group(1)}-new{m.group(2)}"
    try:
        flaw_type, headline = split_flaw_headline(m.group(1), m.group(3), placeholder)
    except SchemaError as ex:
        raise ReportError(n, str(ex)) from ex
    err = headline_error(headline)
    if err:
        raise ReportError(n, err)
    return _RawEntry(n, placeholder, headline, [], flaw_type)


# A line of a source, whose title or address is the document's own and names no entry.
SOURCE_LINE_RE = re.compile(r"\*\*S-new|\*address:\*")


def _placeholder_order(text: str) -> list[str]:
    """Placeholders in order of first appearance."""
    lines = (line for line in text.split("\n") if not SOURCE_LINE_RE.match(line))
    return list(dict.fromkeys(m.group(0) for line in lines for m in PLACEHOLDER_RE.finditer(line)))


def _check_placeholders(lines: list[str], raw_entries: list[_RawEntry], known: Collection[str]) -> None:
    """Each placeholder is defined exactly once, here or (if `known`) in an earlier report."""
    defined: set[str] = set()
    for e in raw_entries:
        if e.placeholder in defined:
            raise ReportError(e.line, f"placeholder {e.placeholder} is defined twice")
        defined.add(e.placeholder)
    for n, line in enumerate(lines, start=1):
        for m in () if SOURCE_LINE_RE.match(line) else PLACEHOLDER_RE.finditer(line):
            if m.group(0) not in defined and m.group(0) not in known:
                raise ReportError(n, f"placeholder {m.group(0)} is used but no new entry defines it")


def _new_entry(raw: _RawEntry, fakes: Fakes) -> NewEntry:
    while raw.lines and raw.lines[-1][1].strip() == "":
        raw.lines.pop()
    if not raw.lines:
        raise ReportError(raw.line, f"{raw.placeholder} has no provenance line")
    pn, pline = raw.lines[0]
    prov = _provenance(pline, pn, raw.prefix, fakes)
    body, tail = _body_and_tail(raw, fakes)
    if (
        prov.kind == "imported"
        and raw.prefix == "R"
        and not any(isinstance(t, Note) and t.kind == "priority" for _, t in tail)
    ):
        raise ReportError(
            pn,
            "an imported requirement needs a priority note; stage the source's priority for the person to approve",
        )
    return NewEntry(raw.line, raw.placeholder, raw.headline, prov, body, tail, flaw_type=raw.flaw_type)


def _provenance(line: str, n: int, prefix: str, fakes: Fakes) -> Provenance:
    try:
        prov = Provenance.parse(fakes.hide(line))
    except SchemaError as ex:
        raise ReportError(n, str(ex)) from ex
    prov.from_refs = [fakes.show_ref(r) for r in prov.from_refs]
    prov.source = fakes.show_text(prov.source)
    prov.citation = prov.citation and fakes.show_citation(prov.citation)
    if prov.kind == "imported" and prefix not in grammar.IMPORTED_KINDS:
        raise ReportError(n, f"an imported claim cannot enter as a {grammar.KIND_NAMES[prefix]}")
    return prov


def _body_and_tail(raw: _RawEntry, fakes: Fakes) -> tuple[list[str], list[tuple[int, TailItem]]]:
    """The body lines, then the links and notes: once a line starts with `*`, every later line must."""
    body: list[str] = []
    tail: list[tuple[int, TailItem]] = []
    for ln, line in raw.lines[1:]:
        if not tail and not line.startswith("*"):
            body.append(unescape_line(line))
        elif not line.startswith("*"):
            raise ReportError(ln, f"body text after the links and notes of {raw.placeholder}")
        else:
            tail.append((ln, _tail_item(line, ln, raw.prefix, fakes)))
    return body, tail


def _tail_item(line: str, ln: int, prefix: str, fakes: Fakes) -> TailItem:
    try:
        t = fakes.show(parse_tail(fakes.hide(line), kind=prefix))
    except SchemaError as ex:
        raise ReportError(ln, str(ex)) from ex
    if isinstance(t, Link):
        _check_new_entry_link(t, ln, prefix)
    else:
        _check_new_entry_note(t, ln, prefix)
    return t


def _check_new_entry_link(link: Link, ln: int, prefix: str) -> None:
    if link.name == "invalidates":
        raise ReportError(ln, "invalidates is written by **invalidate**")
    if link.name == "contradicts":
        raise ReportError(ln, CONTRADICTS_RETIRED)
    if prefix == "FL" and link.name != "targets":
        raise ReportError(ln, f"a Flaw carries only 'targets' links, not '{link.name}'")
    if link.name not in grammar.REPORT_LINKS:
        raise ReportError(ln, f"'{link.name}' is written by the writer, not in a report")
    rule = grammar.LINKS[link.name]
    if rule.on is not None and prefix not in rule.on:
        raise ReportError(ln, f"'{link.name}' is not allowed on a {grammar.KIND_NAMES[prefix]}")
    if any(r.idea and PLACEHOLDER_RE.match(r.entry or "") for r in link.refs):
        raise ReportError(ln, "a placeholder names a new entry in this idea")


def _check_new_entry_note(note: Note, ln: int, prefix: str) -> None:
    if note.kind == "also in":  # an entry that several passages say has all of its citations (release 5)
        if prefix not in grammar.IMPORTED_KINDS:
            raise ReportError(ln, f"a {grammar.KIND_NAMES[prefix]} cites no document")
        return
    if note.kind not in grammar.RECONCILING["new_entry_notes"]:
        raise ReportError(ln, f"a '{note.kind}' note is written by the writer, not in a report")
    kinds = grammar.NOTES[note.kind]
    if kinds is not None and prefix not in kinds:
        raise ReportError(ln, f"a '{note.kind}' note is not allowed on a {grammar.KIND_NAMES[prefix]}")
