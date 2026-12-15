"""Reports (G§10): what the agent sends the writer for one turn."""

import re

from . import grammar as G
from .document import (IDEA_ID, Link, Note, Provenance, Ref, SchemaError, free_text_error,
                       headline_error, parse_tail, unescape_line)

NUM = r"[1-9][0-9]*"
PREFIX = r"(?:CN|RK|R|A|Q|O|I|D)"
RID = rf"{PREFIX}-(?:new)?{NUM}"
RREF = rf"{RID}(?: in {IDEA_ID})?"
ARROW = r" (?:→|->) "
PLACEHOLDER_RE = re.compile(r"\b(CN|RK|R|A|Q|O|I|D)-new([1-9][0-9]*)\b")
NEW_HEADING_RE = re.compile(r"^\*\*(CN|RK|R|A|Q|O|I|D)-new([1-9][0-9]*) — (.*)\*\*$")
REAL_HEADING_RE = re.compile(rf"^\*\*{PREFIX}-{NUM} — ")
DIRECTIVE_START_RE = re.compile(r"^\*\*(move|merge|answer|link|confirm|prioritize|risk) ")
FAKE_BASE = 900000000


class ReportError(ValueError):
    def __init__(self, line, message):
        super().__init__(f"report line {line}: {message}")
        self.line = line
        self.message = message


class NewEntry:
    def __init__(self, line, placeholder, headline, provenance, body, tail):
        self.line = line
        self.placeholder = placeholder
        self.headline = headline
        self.provenance = provenance
        self.body = body
        self.tail = tail          # list of (line number, Link | Note)

    @property
    def prefix(self):
        return self.placeholder.split("-")[0]


class Directive:
    def __init__(self, line, kind, **fields):
        self.line = line
        self.kind = kind
        self.fields = fields

    def __getattr__(self, name):
        try:
            return self.__dict__["fields"][name]
        except KeyError:
            raise AttributeError(name)


class Report:
    def __init__(self, items, placeholders):
        self.items = items
        self.placeholders = placeholders  # in order of first appearance

    @property
    def new_entries(self):
        return [i for i in self.items if isinstance(i, NewEntry)]

    @property
    def directives(self):
        return [i for i in self.items if isinstance(i, Directive)]

    def reconciling(self):
        """[(line, what)] for everything G§10 accepts only in a reconciling report."""
        out = []
        for item in self.items:
            if isinstance(item, NewEntry):
                for ln, t in item.tail:
                    if isinstance(t, Link) and t.name in G.RECONCILING["links"]:
                        out.append((ln, f"a '{t.name}' link"))
                    if isinstance(t, Note) and t.kind in G.RECONCILING["new_entry_notes"]:
                        out.append((ln, f"a '{t.kind}' note on a new entry"))
            else:
                if item.kind in G.RECONCILING["directives"]:
                    out.append((item.line, f"'{item.kind}'"))
                elif item.kind == "risk" and item.state in G.RECONCILING["risk_states"]:
                    out.append((item.line, f"'risk → {item.state}'"))
                elif item.kind == "link" and item.name in G.RECONCILING["links"]:
                    out.append((item.line, f"a '{item.name}' link"))
        return out

    def renumber(self, mapping):
        """Replace every placeholder, prose included, using mapping {placeholder: real id}."""
        def s(text):
            if text is None:
                return None
            return PLACEHOLDER_RE.sub(lambda m: mapping.get(m.group(0), m.group(0)), text)

        def r(ref):
            return Ref(s(ref.entry), ref.idea)

        def t(item):
            if isinstance(item, Link):
                return Link(item.name, [r(x) for x in item.refs])
            n = Note(item.kind, item.date, s(item.person), item.value, s(item.reason),
                     r(item.ref) if item.ref else None, item.by_op, s(item.by))
            return n

        items = []
        for it in self.items:
            if isinstance(it, NewEntry):
                p = it.provenance
                prov = Provenance(p.kind, s(p.source), [r(x) for x in p.from_refs], p.date)
                ne = NewEntry(it.line, mapping[it.placeholder], s(it.headline), prov,
                              [s(b) for b in it.body], [(ln, t(x)) for ln, x in it.tail])
                items.append(ne)
            else:
                f = {}
                for k, v in it.fields.items():
                    if isinstance(v, Ref):
                        f[k] = r(v)
                    elif isinstance(v, list):
                        f[k] = [r(x) if isinstance(x, Ref) else s(x) for x in v]
                    elif isinstance(v, str):
                        f[k] = s(v)
                    else:
                        f[k] = v
                items.append(Directive(it.line, it.kind, **f))
        return Report(items, [])


# ------------------------------------------------------------------ parsing

class _Fakes:
    """Swap placeholders for parseable identifiers while checking tail lines."""

    def __init__(self):
        self.to_fake = {}
        self.from_fake = {}

    def hide(self, text):
        def rep(m):
            ph = m.group(0)
            if ph not in self.to_fake:
                fake = f"{m.group(1)}-{FAKE_BASE + len(self.to_fake) + 1}"
                self.to_fake[ph] = fake
                self.from_fake[fake] = ph
            return self.to_fake[ph]
        return PLACEHOLDER_RE.sub(rep, text)

    def show_ref(self, ref):
        return Ref(self.from_fake.get(ref.entry, ref.entry), ref.idea)

    def show(self, item):
        if isinstance(item, Link):
            return Link(item.name, [self.show_ref(r) for r in item.refs])
        if item.ref is not None:
            item.ref = self.show_ref(item.ref)
        return item


def _ref(text, line):
    m = re.match(rf"^({RID})(?: in ({IDEA_ID}))?$", text.strip())
    if not m:
        raise ReportError(line, f"'{text}' is not an entry reference")
    if m.group(2) and PLACEHOLDER_RE.match(m.group(1)):
        raise ReportError(line, "a placeholder names a new entry in this idea, not in another idea")
    return Ref(m.group(1), m.group(2))


def _free(text, what, line, comma=True):
    err = free_text_error(text, what, comma=comma)
    if err:
        raise ReportError(line, err)
    return text


def _parse_directive(line, n):
    kind = DIRECTIVE_START_RE.match(line).group(1)
    if kind == "move":
        m = re.match(rf'^\*\*move ({RID}){ARROW}(\S+?)(?: as "(.*)")?\*\* · ([^ ]+) · (.*)$', line)
        if not m:
            raise ReportError(n, 'a move must be \'**move <entry> → <kind> [as "<headline>"]** · <operation> · <reason>\'')
        target, headline, op, reason = m.group(2), m.group(3), m.group(4), m.group(5)
        if target not in G.MOVE_TARGETS:
            raise ReportError(n, f"'{target}' is not a kind an entry can move to ({', '.join(G.MOVE_TARGETS)})")
        if op not in G.MOVE_OPERATIONS:
            raise ReportError(n, f"unknown operation '{op}' (promoted, demoted, invalidated, killed or reframed)")
        if headline is not None:
            err = headline_error(headline)
            if err:
                raise ReportError(n, err)
        return Directive(n, "move", entry=m.group(1), target=target, headline=headline, op=op,
                         reason=_free(reason, "a reason", n))
    if kind == "merge":
        m = re.match(rf"^\*\*merge ({RID}){ARROW}({RID})\*\* · (.*)$", line)
        if not m:
            raise ReportError(n, "a merge must be '**merge <entry> → <entry>** · <reason>'")
        return Directive(n, "merge", entry=m.group(1), into=m.group(2), reason=_free(m.group(3), "a reason", n))
    if kind == "answer":
        m = re.match(rf"^\*\*answer ({RID}) by ({RREF})\*\*$", line)
        if not m:
            raise ReportError(n, "an answer must be '**answer <question> by <entry>**'")
        return Directive(n, "answer", entry=m.group(1), by=_ref(m.group(2), n))
    if kind == "link":
        m = re.match(rf"^\*\*link ({RID})\*\* · ([a-z ]+) · (.*)$", line)
        if not m:
            raise ReportError(n, "a link must be '**link <entry>** · <link> · <entries>'")
        name = m.group(2)
        if name not in G.REPORT_LINKS:
            raise ReportError(n, f"unknown link '{name}'")
        refs = []
        for part in m.group(3).split(", "):
            part = part.strip()
            if name == "addresses" and re.match(rf"^{IDEA_ID}$", part):
                refs.append(Ref(None, part))
            else:
                refs.append(_ref(part, n))
        return Directive(n, "link", entry=m.group(1), name=name, refs=refs)
    if kind == "confirm":
        m = re.match(rf"^\*\*confirm ({RID})\*\* · (.*)$", line)
        if not m:
            raise ReportError(n, "a confirm must be '**confirm <conclusion>** · <person>'")
        return Directive(n, "confirm", entry=m.group(1), person=_free(m.group(2), "a person", n, comma=False))
    if kind == "prioritize":
        m = re.match(rf"^\*\*prioritize ({RID})\*\* · ([^ ]+) · (.*)$", line)
        if not m:
            raise ReportError(n, "a prioritize must be '**prioritize <requirement>** · <priority> · <reason>'")
        if m.group(2) not in G.PRIORITIES:
            raise ReportError(n, f"unknown priority '{m.group(2)}' (must, should, could or won't)")
        return Directive(n, "prioritize", entry=m.group(1), priority=m.group(2), reason=_free(m.group(3), "a reason", n))
    # risk
    m = re.match(rf"^\*\*risk ({RID}){ARROW}(open|mitigated|closed)\*\* · (.*)$", line)
    if m:
        return Directive(n, "risk", entry=m.group(1), state=m.group(2), reason=_free(m.group(3), "a reason", n))
    m = re.match(rf"^\*\*risk ({RID}){ARROW}accepted\*\* · (.*)$", line)
    if m:
        parts = m.group(2).split(" · ")
        if len(parts) != 2:
            raise ReportError(n, "an accepted risk must be '**risk <risk> → accepted** · <person> · <reason>'")
        return Directive(n, "risk", entry=m.group(1), state="accepted",
                         person=_free(parts[0], "a person", n, comma=False), reason=_free(parts[1], "a reason", n))
    m = re.match(rf"^\*\*risk ({RID}){ARROW}happened as ({RID})\*\* · (.*)$", line)
    if m:
        return Directive(n, "risk", entry=m.group(1), state="happened", caused=m.group(2),
                         reason=_free(m.group(3), "a reason", n))
    m = re.match(rf"^\*\*risk ({RID}){ARROW}(\S+?)\*\*", line)
    if m:
        raise ReportError(n, f"unknown risk state '{m.group(2)}' (open, mitigated, accepted, closed or happened as <entry>)")
    raise ReportError(n, "a risk directive must be '**risk <risk> → <state>** · <reason>'")


def parse_report(text):
    """Parse and check a report's form (G§10 step 1). Raise ReportError naming the line and rule."""
    lines = text.replace("\r\n", "\n").split("\n")
    items = []
    cur = None          # [line, placeholder, headline, raw lines]
    raw_entries = []

    def close():
        nonlocal cur
        if cur is not None:
            raw_entries.append(cur)
            items.append(cur)
        cur = None

    for n, line in enumerate(lines, start=1):
        if DIRECTIVE_START_RE.match(line):
            close()
            items.append(_parse_directive(line, n))
            continue
        m = NEW_HEADING_RE.match(line)
        if m:
            close()
            if m.group(1) == "D":
                raise ReportError(n, "a discarded entry cannot be added; discarding is a move")
            err = headline_error(m.group(3))
            if err:
                raise ReportError(n, err)
            cur = [n, f"{m.group(1)}-new{m.group(2)}", m.group(3), []]
            continue
        if REAL_HEADING_RE.match(line):
            raise ReportError(n, "a heading with a real number: a report cannot rewrite an existing entry; "
                                 "add a new entry that supersedes it, or move it")
        if cur is None:
            if line.strip():
                raise ReportError(n, f"'{line}' is outside any entry or directive")
            continue
        cur[3].append((n, line))
    close()

    # Placeholders: order of first appearance, defined exactly once.
    order = []
    for m in PLACEHOLDER_RE.finditer(text):
        if m.group(0) not in order:
            order.append(m.group(0))
    defined = {}
    for e in raw_entries:
        if e[1] in defined:
            raise ReportError(e[0], f"placeholder {e[1]} is defined twice")
        defined[e[1]] = e[0]
    for n, line in enumerate(lines, start=1):
        for m in PLACEHOLDER_RE.finditer(line):
            if m.group(0) not in defined:
                raise ReportError(n, f"placeholder {m.group(0)} is used but no new entry defines it")

    # Build new entries.
    fakes = _Fakes()
    out = []
    for it in items:
        if isinstance(it, Directive):
            out.append(it)
            continue
        n, ph, headline, raw = it
        while raw and raw[-1][1].strip() == "":
            raw.pop()
        prefix = ph.split("-")[0]
        if not raw:
            raise ReportError(n, f"{ph} has no provenance line")
        pn, pline = raw[0]
        try:
            prov = Provenance.parse(fakes.hide(pline))
        except SchemaError as ex:
            raise ReportError(pn, str(ex))
        prov.from_refs = [fakes.show_ref(r) for r in prov.from_refs]
        if prov.kind == "imported" and prefix not in ("I", "A"):
            raise ReportError(pn, "an imported claim enters as an insight or an assumption, never as "
                                  f"a {G.KIND_NAMES[prefix]}")
        body, tail = [], []
        in_tail = False
        for ln, line in raw[1:]:
            if not in_tail and line.startswith("*"):
                in_tail = True
            if in_tail:
                if not line.startswith("*"):
                    raise ReportError(ln, f"body text after the links and notes of {ph}")
                try:
                    t = fakes.show(parse_tail(fakes.hide(line)))
                except SchemaError as ex:
                    raise ReportError(ln, str(ex))
                if isinstance(t, Link):
                    if t.name not in G.REPORT_LINKS:
                        raise ReportError(ln, f"'{t.name}' is written by the writer, not in a report")
                    rule = G.LINKS[t.name]
                    if rule.on is not None and prefix not in rule.on:
                        raise ReportError(ln, f"'{t.name}' is not allowed on a {G.KIND_NAMES[prefix]}")
                    for r in t.refs:
                        if r.idea and PLACEHOLDER_RE.match(r.entry or ""):
                            raise ReportError(ln, "a placeholder names a new entry in this idea")
                else:
                    if t.kind not in G.RECONCILING["new_entry_notes"]:
                        raise ReportError(ln, f"a '{t.kind}' note is written by the writer, not in a report")
                    if G.NOTES[t.kind] != prefix:
                        raise ReportError(ln, f"a '{t.kind}' note is not allowed on a {G.KIND_NAMES[prefix]}")
                tail.append((ln, t))
            else:
                body.append(unescape_line(line))
        out.append(NewEntry(n, ph, headline, prov, body, tail))
    if not out:
        raise ReportError(1, "the report is empty")
    return Report(out, order)
