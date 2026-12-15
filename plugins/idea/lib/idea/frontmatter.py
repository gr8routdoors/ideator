"""The header of an idea file: eleven `key: <JSON value>` lines (G§9)."""

import json
import re

DATE_RE = re.compile(r"^\d{4}-\d\d-\d\d$")


class SchemaError(ValueError):
    """The file does not match the grammar (invariant 1)."""


def _is_date(v):
    return isinstance(v, str) and bool(DATE_RE.match(v))


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool) and v >= 0


HEADER_FIELDS = [
    ("id", lambda v: isinstance(v, str) and bool(re.match(r"^IDEA-\d{3,}$", v)), "an idea ID"),
    ("title", lambda v: isinstance(v, str) and v != "", "a string"),
    ("status", lambda v: v in ("active", "resolved", "abandoned", "superseded"), "a status"),
    ("opened", _is_date, "a date"),
    ("updated", _is_date, "a date"),
    ("last_progress", _is_date, "a date"),
    ("update_count", _is_int, "a whole number"),
    ("reports_since_progress", _is_int, "a whole number"),
    ("movements", _is_int, "a whole number"),
    ("resolves_into", lambda v: isinstance(v, list) and all(isinstance(x, str) for x in v), "a list of strings"),
    ("budget_lines", _is_int, "a whole number"),
]
FIELD_NAMES = [f[0] for f in HEADER_FIELDS]


def read_header(text):
    """Return (header dict, body text). Raise SchemaError on any deviation."""
    lines = text.split("\n")
    if not lines or lines[0] != "---":
        raise SchemaError("the file must start with a '---' header line")
    keys = []
    i = 1
    while i < len(lines) and lines[i] != "---":
        key, sep, _raw = lines[i].partition(": ")
        if not sep:
            raise SchemaError(f"header line {i + 1} is not 'key: <JSON value>'")
        keys.append(key)
        i += 1
    for key in keys:
        if key not in FIELD_NAMES:
            raise SchemaError(f"unknown header field '{key}'")
    for name in FIELD_NAMES:
        if name not in keys:
            raise SchemaError(f"header field '{name}' is missing")
    if len(keys) != len(set(keys)):
        raise SchemaError("a header field appears twice")
    if keys != FIELD_NAMES:
        bad = next(k for k, want in zip(keys, FIELD_NAMES) if k != want)
        raise SchemaError(f"header field '{bad}' is out of order")
    header = {}
    for i, (name, ok, what) in enumerate(HEADER_FIELDS, start=1):
        raw = lines[i].partition(": ")[2]
        try:
            value = json.loads(raw)
        except ValueError:
            raise SchemaError(f"header field '{name}' is not valid JSON")
        if not ok(value):
            raise SchemaError(f"header field '{name}' must be {what}")
        header[name] = value
    end = len(HEADER_FIELDS) + 1
    if end >= len(lines) or lines[end] != "---":
        raise SchemaError("the header must end with a '---' line")
    return header, "\n".join(lines[end + 1:])


def write_header(header) -> str:
    out = ["---"]
    for name, _ok, _what in HEADER_FIELDS:
        out.append(f"{name}: {json.dumps(header[name], ensure_ascii=False)}")
    out.append("---")
    return "\n".join(out) + "\n"
