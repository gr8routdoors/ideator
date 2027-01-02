"""Phase 0 prototype: find a passage by the rules of "A citation", hash it, and give its state.

A throwaway, not the plugin's code. A source is a plain label here: nothing in it is an address.
Not covered: files that are not text, and their `page`, `cells` and `region` passages.
"""
from __future__ import annotations

import hashlib
import re
from html.parser import HTMLParser

LINES = re.compile(r"^lines? (\d+)(?:\s*[–-]\s*(\d+))?$")
TIME = re.compile(r"^(\d{1,2}:\d{2}(?::\d{2})?)(?:\s+(.+))?$")
MARKS = r"[^\w\n]*"
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class Refused(Exception):
    """The passage cannot be used. `kind` is absent, twice or unusable."""

    def __init__(self, kind: str, message: str):
        super().__init__(message)
        self.kind = kind


def split(text: str) -> list[str]:
    return text.replace("\r\n", "\n").split("\n")


def headings(lines: list[str]) -> list[tuple[int, int, str]]:
    """(line index, level, text) of each heading outside a fenced code block."""
    found, fence = [], None
    for i, line in enumerate(lines):
        mark = re.match(r"^\s*(`{3,}|~{3,})", line)
        if mark:
            if fence is None:
                fence = mark[1]
            elif mark[1].startswith(fence) and not line.strip().strip(fence[0]):
                fence = None
            continue
        if fence is not None:
            continue
        md = re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", line)
        html = re.search(r"<h([1-6])\b[^>]*>(.*?)</h\1>", line, re.I)
        if md:
            found.append((i, len(md[1]), md[2]))
        elif html:
            found.append((i, int(html[1]), re.sub(r"<[^>]+>", "", html[2]).strip()))
    return found


def section(lines: list[str], start: int, level: int, first: int | None = None) -> tuple[int, int]:
    end = next((i for i, lv, _ in headings(lines) if i > start and lv <= level), len(lines))
    return trim(lines, start if first is None else first, end)


def trim(lines: list[str], start: int, end: int) -> tuple[int, int]:
    while end > start and not lines[end - 1].strip():
        end -= 1
    while start < end and not lines[start].strip():
        start += 1
    return start, end


class Ids(HTMLParser):
    def __init__(self, wanted: str):
        super().__init__(convert_charrefs=True)
        self.wanted, self.open, self.found = wanted, [], []

    def handle_starttag(self, tag, attrs):
        hit = dict(attrs).get("id") == self.wanted
        rec = {"tag": tag, "start": self.getpos()[0] - 1, "end": None, "content": False} if hit else None
        for _, r in self.open:
            if r:
                r["content"] = True
        if hit:
            self.found.append(rec)
        if tag not in VOID:
            self.open.append((tag, rec))

    def handle_data(self, data):
        if data.strip():
            for _, r in self.open:
                if r:
                    r["content"] = True

    def handle_endtag(self, tag):
        for k in range(len(self.open) - 1, -1, -1):
            if self.open[k][0] == tag:
                if self.open[k][1]:
                    self.open[k][1]["end"] = self.getpos()[0] - 1
                del self.open[k:]
                return


def places(text: str, passage: str) -> list[tuple[int, int]]:
    """Every place with this name, as [start, end) line indexes."""
    lines = split(text)
    if passage == "whole document":
        return [(0, len(lines))]
    if m := LINES.match(passage):
        a, b = int(m[1]), int(m[2] or m[1])
        last = len(lines) - (lines[-1] == "")
        return [(a - 1, b)] if 1 <= a <= b <= last else []
    if m := TIME.match(passage):
        form = re.sub(r"\d", r"\\d", re.escape(m[1]))
        speaker = MARKS + re.escape(m[2]) + r"(?!\w)" if m[2] else r"(?!\d)"
        out = []
        for i, line in enumerate(lines):
            if hit := re.match(rf"^({MARKS}){re.escape(m[1])}{speaker}", line):
                nxt = re.compile(rf"^{re.escape(hit[1])}{form}(?!\d)")
                heads = {h[0] for h in headings(lines)}
                end = next((j for j in range(i + 1, len(lines)) if nxt.match(lines[j]) or j in heads), len(lines))
                out.append(trim(lines, i, end))
        return out
    if passage.startswith("#"):
        parser = Ids(passage[1:])
        parser.feed(text.replace("\r\n", "\n"))
        out, heads = [], headings(lines)
        for r in parser.found:
            on = next((h for h in heads if h[0] == r["start"]), None)
            if on:
                out.append(section(lines, on[0], on[1]))
                continue
            nxt = next((h for h in heads if h[0] > r["start"]), None)
            if not r["content"]:
                stop = r["end"] if r["end"] is not None else r["start"]
                if nxt and not any(x.strip() for x in lines[stop + 1:nxt[0]]):
                    out.append(section(lines, nxt[0], nxt[1], r["start"]))
                    continue
                raise Refused("unusable", f"{passage} is on an empty element: cite lines")
            if r["end"] is None:
                raise Refused("unusable", f"{passage} is on an element with no end tag: cite lines")
            out.append((r["start"], r["end"] + 1))
        return out
    return [section(lines, i, lv) for i, lv, t in headings(lines) if t == passage]


def body(text: str, place: tuple[int, int]) -> str:
    return "\n".join(split(text)[place[0]:place[1]])


def digest(passage_text: str) -> str:
    return hashlib.sha256(passage_text.encode("utf-8")).hexdigest()[:16]


def cite(text: str, passage: str) -> str:
    """The hash for a new citation, or Refused, as at staging."""
    found = places(text, passage)
    if not found:
        raise Refused("absent", f"no {passage!r} in the text")
    if len(found) > 1:
        raise Refused("twice", f"{passage!r} is on lines {', '.join(str(a + 1) for a, _ in found)}")
    if LINES.match(passage):
        again = runs(text, digest(body(text, found[0])), found[0][1] - found[0][0])
        if len(again) > 1:
            raise Refused("twice", f"{passage} is there again on line {[a + 1 for a in again if a != found[0][0]][0]}")
    return digest(body(text, found[0]))


def runs(text: str, wanted: str, size: int) -> list[int]:
    lines = split(text)
    return [i for i in range(len(lines) - size + 1) if digest("\n".join(lines[i:i + size])) == wanted]


def state(later: str, passage: str, pinned: str | None) -> str:
    """as read, moved to lines a–b, changed, passage gone or not pinned."""
    if pinned is None:
        return "not pinned"
    found = places(later, passage)
    if any(digest(body(later, p)) == pinned for p in found):
        return "as read"
    if m := LINES.match(passage):
        size = int(m[2] or m[1]) - int(m[1]) + 1
        at = runs(later, pinned, size)
        if len(at) == 1:
            return f"moved to lines {at[0] + 1}–{at[0] + size}"
    return "changed" if found else "passage gone"


def self_test() -> None:
    line = ("00:14:20 Priya: The vendor starts throttling us after that, so we never "
            "retry more than three times. If it still fails the job goes to the queue.")
    talk = f"# T\n00:14:02 Sam: a\n{line}\n00:14:51 Priya: at 00:14:20 Priya spoke\n"
    assert cite(talk, "00:14:20 Priya") == "8888630012b156cb" == cite(talk.replace("\n", "\r\n"), "line 3")
    doc = "# A\n\n## Limits\n\nThree.\n\n```\n## Limits\n```\n\n### Sub\n\nx\n\n## B\n\ny\n"
    pin = cite(doc, "Limits")
    assert body(doc, places(doc, "Limits")[0]).endswith("### Sub\n\nx")
    assert state(doc.replace("y", "z"), "Limits", pin) == "as read"
    assert state(doc.replace("Three", "Four"), "Limits", pin) == "changed"
    assert state(doc.replace("## Limits", "## Caps"), "Limits", pin) == "passage gone"
    assert state(doc + "\n## Limits\n\nother\n", "Limits", pin) == "as read"
    assert state("new\n" + doc, "line 5", cite(doc, "line 5")) == "moved to lines 6–6"
    assert state("new\n" + doc + "Three.\n", "line 5", cite(doc, "line 5")) == "changed"
    assert state("one\n", "line 5", cite(doc, "line 5")) == "passage gone"
    web = '<a id="top"></a>\n\n## H\n\nt\n\n<p id="p">one\ntwo</p>\n<a id="e"></a>\ntext\n<h2 id="q">Q</h2>\n<p>z</p>\n'
    assert places(web, "#top") == [(0, 10)] and places(web, "#p") == [(6, 8)] and places(web, "#q") == [(10, 12)]
    for text, passage, kind in ((doc + "## Limits\n", "Limits", "twice"), (doc, "limits", "absent"),
                                (web, "#e", "unusable"), (doc, "lines 9–99", "absent"), ("a\nb\na\n", "line 1", "twice")):
        try:
            cite(text, passage)
        except Refused as r:
            assert r.kind == kind, (passage, r.kind)
        else:
            raise AssertionError(passage)
    print("self-test passed")


if __name__ == "__main__":
    self_test()
