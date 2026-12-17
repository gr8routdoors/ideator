"""The idea file as a model: parse, render and the queries of G§3–G§6.

The text form is G§9. `render(parse(text)) == text` for every file the writer
produces.
"""

from __future__ import annotations

import datetime
import re
from collections.abc import Container, Iterable, Iterator
from typing import Any, Callable, NoReturn, Optional, Union

from . import grammar
from .frontmatter import SchemaError, read_header, write_header

DATE = r"\d{4}-\d\d-\d\d"
NUM = r"[1-9][0-9]*"
PREFIX = r"(?:CN|RK|R|A|Q|O|I|D)"
ENTRY_ID = rf"{PREFIX}-{NUM}"
IDEA_ID = r"IDEA-\d{3,}"
ENTRY_REF = rf"{ENTRY_ID}(?: in {IDEA_ID})?"
SEP = " · "

HEADING_RE = re.compile(rf"^\*\*({PREFIX})-({NUM}) — (.*[^*])\*\*$")
PLACEHOLDER_RE = re.compile(r"\b(CN|RK|R|A|Q|O|I|D)-new([1-9][0-9]*)\b")
# A staged entry's heading (G§13): a placeholder of a kind a new entry can have.
PLACEHOLDER_HEADING_RE = re.compile(r"^\*\*(CN|RK|R|A|Q|O|I)-new([1-9][0-9]*) — (.*[^*])\*\*$")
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
RESOLUTION_RES = [
    re.compile(rf"^- ({DATE}) · resolved · (.+)$"),
    re.compile(
        rf"^- ({DATE}) · left open · ({ENTRY_ID}(?: \(forked to {IDEA_ID}\))?)(, {ENTRY_ID}(?: \(forked to {IDEA_ID}\))?)*$"
    ),
    re.compile(
        rf"^- ({DATE}) · risks not closed · {ENTRY_REF} \((?:open|mitigated|accepted)\)(, {ENTRY_REF} \((?:open|mitigated|accepted)\))*$"
    ),
    re.compile(rf"^- ({DATE}) · fails a must · {ENTRY_ID} fails {ENTRY_REF}(, {ENTRY_ID} fails {ENTRY_REF})*$"),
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


def valid_date(s: str) -> bool:
    try:
        datetime.date.fromisoformat(s)
        return bool(re.match(rf"^{DATE}$", s))
    except ValueError:
        return False


# ---------------------------------------------------------------- free text


def free_text_error(text: str | None, what: str, *, comma: bool = True, empty_ok: bool = False) -> str | None:
    """G§9 free text: one line, no ' · '; person and document no ', '."""
    if text is None or (text.strip() == "" and not empty_ok):
        return f"{what} must not be empty"
    if "\n" in text or "\r" in text:
        return f"{what} must be one line"
    if SEP in text:
        return f"{what} must not contain ' · '"
    if not comma and ", " in text:
        return f"{what} must not contain ', '"
    if text != text.strip():
        return f"{what} must not start or end with spaces"
    return None


def headline_error(text: str) -> str | None:
    err = free_text_error(text, "a headline")
    if err:
        return err
    if text.endswith("*"):
        return "a headline must not end in '*'"
    return None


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
        document: str | None = None,
        passage: str | None = None,
        by_idea: str | None = None,
    ) -> None:
        self.kind = kind
        self.date = date
        self.person = person
        self.value = value  # priority or state
        self.reason = reason
        self.ref = ref  # reopened: answer now; invalidated by: the entry, with its idea
        self.by_op = by_op  # set aside: "killed" | "superseded"
        self.by = by  # set aside: entry id
        self.document = document  # also in
        self.passage = passage  # also in
        self.by_idea = by_idea  # set aside: the idea of `by`, when another idea (a take-down)

    def render(self) -> str:
        k = self.kind
        if k == "confirmed by":
            return f"*confirmed by:* {self.person} · {self.date}"
        if k == "priority":
            return f"*priority:* {self.value} · {self.date} · {self.reason}"
        if k == "reopened":
            return f"*reopened:* {self.date} · answer now {self.ref}"
        if k == "set aside":
            return f"*set aside:* {self.date} · {self.by_op} by {self.by}" + (
                f" in {self.by_idea}" if self.by_idea else ""
            )
        if k == "also in":
            return f"*also in:* {self.document}, {self.passage} · {self.date}"
        if k == "invalidated by":
            return f"*invalidated by:* {self.date} · {self.ref}"
        if k == "state":
            if self.value == "accepted":
                return f"*state:* accepted · {self.date} · {self.person} · {self.reason}"
            return f"*state:* {self.value} · {self.date} · {self.reason}"
        raise ValueError(k)


# A line of an entry's tail.
TailItem = Union[Link, Note]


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
    src, sep, date = rest.rpartition(SEP)
    doc, sep2, passage = src.partition(", ")
    if (
        not sep
        or not sep2
        or not valid_date(date)
        or free_text_error(doc, "a document", comma=False)
        or free_text_error(passage, "a passage")
    ):
        raise SchemaError("'also in' must be '<document>, <passage> · <date>'")
    return Note("also in", date, document=doc, passage=passage)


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
}


def parse_tail(line: str, allow_names: Container[str] | None = None) -> TailItem:
    """Parse one tail line (a link or a note). Raise SchemaError with the rule."""
    m = TAIL_RE.match(line)
    if not m:
        raise SchemaError(f"'{line}' is not a link or note line")
    name, rest = m.group(1), m.group(2)
    if allow_names is not None and name not in allow_names:
        raise SchemaError(f"'{name}' is not allowed here")
    if name in grammar.LINK_NAMES or name == "addresses":
        return _parse_link(name, rest)
    parser = _TAIL_PARSERS.get(name)
    if parser is None:
        raise SchemaError(f"unknown link or note '{name}'")
    return parser(rest)


class Provenance:
    def __init__(
        self, kind: str, source: str | None = None, from_refs: list[Ref] | None = None, date: str | None = None
    ) -> None:
        self.kind = kind
        self.source = source  # person, location or "document, passage"
        self.from_refs = from_refs or []
        self.date = date

    @classmethod
    def parse(cls, line: str) -> Provenance:
        m = re.match(r"^`(stated|discovered|derived|assumed|imported)` · (.*)$", line)
        if not m:
            raise SchemaError(f"'{line}' is not a provenance line")
        kind, rest = m.group(1), m.group(2)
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
        if kind == "imported":
            doc, sep, passage = mid.partition(", ")
            if not sep or free_text_error(doc, "a document") or free_text_error(passage, "a passage"):
                raise SchemaError("an imported provenance must be '`imported` · <document>, <passage> · <date>'")
            return cls(kind, mid, None, date)
        err = free_text_error(mid, "a person" if kind == "stated" else "a location", comma=(kind != "stated"))
        if err:
            raise SchemaError(err)
        return cls(kind, mid, None, date)

    def render(self) -> str:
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
    ) -> None:
        self.id = ident
        self.headline = headline
        self.provenance = provenance
        self.body = list(body or [])
        self.tail = list(tail or [])
        self.resolved = False  # questions only: in Resolved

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

    def cited(self) -> list[Ref]:
        """What the entry cites: its provenance's `from` refs, then its links' refs."""
        return list(self.provenance.from_refs) + [r for link in self.links() for r in link.refs]

    def render(self) -> list[str]:
        out = [f"**{self.id} — {self.headline}**", self.provenance.render()]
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
        migrated: bool = False,
    ) -> None:
        self.header = header
        self.forked_from = forked_from  # Ref(entry, idea) or None
        self.problem = list(problem or [])
        self.migrated = migrated  # the file has `## Flaws` (release 3)
        self.sections: dict[str, list[Entry]] = {k: [] for k in grammar.SECTION_KEYS}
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

    def answer_now(self, ref: Ref, load: Load | None) -> Ref:
        """The 'answer now' identifier for a reopened note."""
        idea, end = self.resolve_ref(ref, load)
        if idea is None or end in (None, "-"):
            return ref
        if idea is not self:
            return Ref(end, idea.id)
        return Ref(end, None)

    # ---- citations (G§4)
    def citations(self) -> Iterator[tuple[Entry | None, Ref, str]]:
        """Yield (entry or None, Ref, place) for every citation of entries."""
        if self.forked_from:
            yield None, self.forked_from, "forked from"
        for e in self.entries():
            for r in e.provenance.from_refs:
                yield e, r, "derived from"
            for t in e.tail:
                if isinstance(t, Link):
                    for r in t.refs:
                        if r.entry is not None:
                            yield e, r, t.name
                elif t.kind == "reopened" and t.ref is not None:
                    yield e, t.ref, "reopened"
                elif t.kind == "set aside":
                    yield e, Ref(t.by, t.by_idea), "set aside"
                elif t.kind == "invalidated by" and t.ref is not None:
                    yield e, t.ref, "invalidated by"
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
        """The standing entries contradicting `aend` of `aidea`, named as seen from here, once each."""

        def name(idea: Idea, ident: str) -> str:
            return ident if idea is self else f"{ident} in {idea.id}"

        found = [
            name(idea, ident)
            for idea in ([self] if aidea is self else [self, aidea])
            for ident in _standing_entries_contradicting(idea, aidea.id, aend, load)
        ]
        found += [name(tidea, tend) for tidea, tend in _standing_entries_contradicted_by(aidea, aend, load)]
        return list(dict.fromkeys(found))

    def open_conflicts(self, load: Load | None = None, others: Iterable[str] = ()) -> list[str]:
        """This idea's open conflicts (G§4), as "<a> contradicts <b>", where a carries the link
        and a side in another idea has " in IDEA-NNN". `others` names the active and resolved
        ideas whose links into this idea count; each is read through `load`."""
        out: list[str] = []
        seen: set[frozenset[tuple[str | None, str]]] = set()

        def add(a: str | None, a_idea: str, b: str | None, b_idea: str) -> None:
            key = frozenset([(a, a_idea), (b, b_idea)])
            if key in seen:
                return
            seen.add(key)
            out.append(
                f"{a if a_idea == self.id else f'{a} in {a_idea}'} contradicts "
                f"{b if b_idea == self.id else f'{b} in {b_idea}'}"
            )

        for a, other in self.contradicting_pairs(load):
            if other.idea and other.idea != self.id:
                oidea = load(other.idea) if load else None
                if oidea is None or oidea.status not in ("active", "resolved"):
                    continue
            add(a, self.id, other.entry, other.idea or self.id)
        for oid in others:
            if oid == self.id:
                continue
            oidea = load(oid) if load else None
            if oidea is None or oidea.status not in ("active", "resolved"):
                continue
            for e in oidea.entries():
                if not oidea.is_standing(e.id):
                    continue
                for link in e.links("contradicts"):
                    for r in link.refs:
                        if r.idea != self.id:
                            continue
                        end, _ = self.follow(r.entry)
                        if end in (None, "-") or not self.is_standing(end):
                            continue
                        add(e.id, oid, end, self.id)
        return out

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
        return re.sub(r"\b(?:CN|RK|R|A|Q|O|I|D)-\d+\b", lambda m: self.from_fake.get(m.group(0), m.group(0)), text)

    def show(self, item: TailItem) -> TailItem:
        if isinstance(item, Link):
            return Link(item.name, [self.show_ref(r) for r in item.refs])
        if item.ref is not None:
            item.ref = self.show_ref(item.ref)
        if item.by is not None:
            item.by = self.from_fake.get(item.by, item.by)
        for f in ("person", "reason", "document", "passage"):
            setattr(item, f, self.show_text(getattr(item, f)))
        return item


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
    if prefix != ("Q" if key == "Qr" else key):
        raise SchemaError(f"line {ln}: {ident} is filed under '{grammar.SECTION_TITLES[key]}'")
    if len(chunk) < 2:
        raise SchemaError(f"line {ln}: {ident} has no provenance line")
    prov = _parse_entry_provenance(ln + 1, chunk[1], fakes)
    body, tail = _parse_body_and_tail(ident, ln + 2, chunk[2:], fakes)
    e = Entry(ident, headline, prov, body, tail)
    e.resolved = key == "Qr"
    return e


def _parse_entry_provenance(ln: int, line: str, fakes: Fakes | None) -> Provenance:
    try:
        prov = Provenance.parse(fakes.hide(line) if fakes else line)
    except SchemaError as ex:
        raise SchemaError(f"line {ln}: {ex}") from ex
    if fakes:
        prov.from_refs = [fakes.show_ref(r) for r in prov.from_refs]
        prov.source = fakes.show_text(prov.source)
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
            tail.append(fakes.show(parse_tail(fakes.hide(line))) if fakes else parse_tail(line))
        except SchemaError as ex:
            raise SchemaError(f"line {ln + j}: {ex}") from ex
    return body, tail


_HEADER_LINES = 13  # the header is 13 lines
_FLAW_TITLES = [grammar.SECTION_TITLES[k] for k in grammar.FLAW_SECTION_KEYS]


def _section_order(*, migrated: bool) -> list[str]:
    """The sections of an idea file in order; `## Flaws` and `### Fixed` only once migrated."""
    keys = [k for k in grammar.SECTION_KEYS if migrated or k not in grammar.FLAW_SECTION_KEYS]
    return ["## Problem", *(grammar.SECTION_TITLES[k] for k in keys), "## Resolution", "## History"]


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
    migrated = _FLAW_TITLES[0] in headings
    _check_section_order(headings, migrated=migrated)
    idea = Idea(header, forked_from, migrated=migrated)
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


def _check_section_order(got: list[str], *, migrated: bool) -> None:
    order = _section_order(migrated=migrated)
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
    "## Resolution": _parse_resolution,
    "## History": _parse_history,
}


# ---------------------------------------------------------------- render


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
        if key in grammar.FLAW_SECTION_KEYS and not idea.migrated:
            continue
        out.append(grammar.SECTION_TITLES[key])
        out.append("")
        entries = idea.sections[key]
        if not entries:
            out.append(NONE_YET)
            out.append("")
        for e in entries:
            out += e.render()
            out.append("")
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
    """A new idea from the body template (templates/idea.md)."""
    import string

    if template is None:
        return Idea(header, forked_from, problem)
    ff = f"*forked from:* {forked_from}\n\n" if forked_from else ""
    body = string.Template(template).substitute(
        id=header["id"], title=header["title"], forked_from=ff, problem="\n".join(escape_line(p) for p in problem)
    )
    return parse(write_header(header) + "\n" + body)
