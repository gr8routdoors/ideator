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

LAST_USED_KEYS = ["R", "A", "Q", "O", "I", "CN", "RK", "C"]


def _is_last_used(v):
    return isinstance(v, dict) and sorted(v) == sorted(LAST_USED_KEYS) and all(_is_int(x) for x in v.values())


# The header of an import staging file (G§13).
STAGING_HEADER_FIELDS = [
    ("id", lambda v: isinstance(v, str) and bool(re.match(r"^IMPORT-\d{3,}$", v)), "a staging file ID"),
    (
        "target",
        lambda v: v == "new" or (isinstance(v, str) and bool(re.match(r"^IDEA-\d{3,}$", v))),
        'an idea ID or "new"',
    ),
    ("title", lambda v: isinstance(v, str) and v != "", "a non-empty string"),
    ("created", _is_date, "a date"),
    ("updated", _is_date, "a date"),
    ("sources", lambda v: isinstance(v, list) and all(isinstance(x, str) for x in v), "a list of strings"),
    (
        "target_digest",
        lambda v: isinstance(v, str) and bool(re.match(r"^(?:[0-9a-f]{64})?$", v)),
        '64 lowercase hexadecimal characters, or ""',
    ),
    ("last_used", _is_last_used, "an object of whole numbers with the keys " + ", ".join(LAST_USED_KEYS)),
]
STAGING_NEW_HEADER_FIELDS = [
    *STAGING_HEADER_FIELDS,
    ("resolves_into", lambda v: isinstance(v, list) and all(isinstance(x, str) for x in v), "a list of strings"),
    ("budget_lines", _is_int, "a whole number"),
]


def read_header(text, fields=HEADER_FIELDS):
    """Return (header dict, body text). Raise SchemaError on any deviation."""
    names = [f[0] for f in fields]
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
        if key not in names:
            raise SchemaError(f"unknown header field '{key}'")
    for name in names:
        if name not in keys:
            raise SchemaError(f"header field '{name}' is missing")
    if len(keys) != len(set(keys)):
        raise SchemaError("a header field appears twice")
    if keys != names:
        bad = next(k for k, want in zip(keys, names) if k != want)
        raise SchemaError(f"header field '{bad}' is out of order")
    header = {}
    for i, (name, ok, what) in enumerate(fields, start=1):
        raw = lines[i].partition(": ")[2]
        try:
            value = json.loads(raw)
        except ValueError:
            raise SchemaError(f"header field '{name}' is not valid JSON")
        if not ok(value):
            raise SchemaError(f"header field '{name}' must be {what}")
        header[name] = value
    end = len(fields) + 1
    if end >= len(lines) or lines[end] != "---":
        raise SchemaError("the header must end with a '---' line")
    return header, "\n".join(lines[end + 1 :])


def write_header(header, fields=HEADER_FIELDS) -> str:
    out = ["---"]
    for name, _ok, _what in fields:
        out.append(f"{name}: {json.dumps(header[name], ensure_ascii=False)}")
    out.append("---")
    return "\n".join(out) + "\n"


def _staging_fields(is_new):
    return STAGING_NEW_HEADER_FIELDS if is_new else STAGING_HEADER_FIELDS


def read_staging_header(text):
    """The header of a staging file: with `budget_lines` when its second line is `target: "new"`."""
    lines = text.split("\n", 3)
    return read_header(text, _staging_fields(len(lines) > 2 and lines[2] == 'target: "new"'))


def write_staging_header(header):
    return write_header(header, _staging_fields(header.get("target") == "new"))
