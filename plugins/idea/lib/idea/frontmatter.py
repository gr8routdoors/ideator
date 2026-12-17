"""The header of an idea file: eleven `key: <JSON value>` lines (G§9)."""

from __future__ import annotations

import json
import re
from typing import Any, Callable, cast

DATE_RE = re.compile(r"^\d{4}-\d\d-\d\d$")


class SchemaError(ValueError):
    """The file does not match the grammar (invariant 1)."""


def _is_date(v: object) -> bool:
    return isinstance(v, str) and bool(DATE_RE.match(v))


def _is_int(v: object) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and v >= 0


def _is_str_list(v: object) -> bool:
    return isinstance(v, list) and all(isinstance(x, str) for x in cast("list[Any]", v))


# A header field: its name, a test of its JSON value, and what the test wants (for the error).
Field = tuple[str, Callable[[Any], bool], str]

HEADER_FIELDS: list[Field] = [
    ("id", lambda v: isinstance(v, str) and bool(re.match(r"^IDEA-\d{3,}$", v)), "an idea ID"),
    ("title", lambda v: isinstance(v, str) and v != "", "a string"),
    ("status", lambda v: v in ("active", "resolved", "abandoned", "superseded"), "a status"),
    ("opened", _is_date, "a date"),
    ("updated", _is_date, "a date"),
    ("last_progress", _is_date, "a date"),
    ("update_count", _is_int, "a whole number"),
    ("reports_since_progress", _is_int, "a whole number"),
    ("movements", _is_int, "a whole number"),
    ("resolves_into", _is_str_list, "a list of strings"),
    ("budget_lines", _is_int, "a whole number"),
]
FIELD_NAMES = [f[0] for f in HEADER_FIELDS]

LAST_USED_KEYS = ["R", "A", "Q", "O", "I", "CN", "RK", "FL", "C"]
# Release 2 wrote `last_used` without `FL`, which then reads as 0 (G§13).
RELEASE_2_LAST_USED_KEYS = [k for k in LAST_USED_KEYS if k != "FL"]


def _is_last_used(v: object) -> bool:
    if not isinstance(v, dict):
        return False
    d = cast("dict[Any, Any]", v)
    keys = sorted(d)
    return keys in (sorted(LAST_USED_KEYS), sorted(RELEASE_2_LAST_USED_KEYS)) and all(_is_int(x) for x in d.values())


# The header of an import staging file (G§13).
STAGING_HEADER_FIELDS: list[Field] = [
    ("id", lambda v: isinstance(v, str) and bool(re.match(r"^IMPORT-\d{3,}$", v)), "a staging file ID"),
    (
        "target",
        lambda v: v == "new" or (isinstance(v, str) and bool(re.match(r"^IDEA-\d{3,}$", v))),
        'an idea ID or "new"',
    ),
    ("title", lambda v: isinstance(v, str) and v != "", "a non-empty string"),
    ("created", _is_date, "a date"),
    ("updated", _is_date, "a date"),
    ("sources", _is_str_list, "a list of strings"),
    (
        "target_digest",
        lambda v: isinstance(v, str) and bool(re.match(r"^(?:[0-9a-f]{64})?$", v)),
        '64 lowercase hexadecimal characters, or ""',
    ),
    ("last_used", _is_last_used, "an object of whole numbers with the keys " + ", ".join(LAST_USED_KEYS)),
]
STAGING_NEW_HEADER_FIELDS: list[Field] = [
    *STAGING_HEADER_FIELDS,
    ("resolves_into", _is_str_list, "a list of strings"),
    ("budget_lines", _is_int, "a whole number"),
]
# Release 3's optional keys of a staging file, last and in this order, each present only when set.
STAGING_OPTIONAL_FIELDS: list[Field] = [
    ("for_review", lambda v: v is True, "true"),
    ("review", lambda v: v == "hostile", '"hostile"'),
]


def _header_keys(lines: list[str]) -> list[str]:
    keys: list[str] = []
    i = 1
    while i < len(lines) and lines[i] != "---":
        key, sep, _raw = lines[i].partition(": ")
        if not sep:
            raise SchemaError(f"header line {i + 1} is not 'key: <JSON value>'")
        keys.append(key)
        i += 1
    return keys


def read_header(
    text: str, fields: list[Field] = HEADER_FIELDS, optional: list[Field] | None = None
) -> tuple[dict[str, Any], str]:
    """Return (header dict, body text). Raise SchemaError on any deviation. `optional` fields
    may follow `fields`, each present or absent, in their order."""
    lines = text.split("\n")
    if not lines or lines[0] != "---":
        raise SchemaError("the file must start with a '---' header line")
    keys = _header_keys(lines)
    fields = fields + [f for f in optional or [] if f[0] in keys]
    names = [f[0] for f in fields]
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
    header: dict[str, Any] = {}
    for i, (name, ok, what) in enumerate(fields, start=1):
        raw = lines[i].partition(": ")[2]
        try:
            value = json.loads(raw)
        except ValueError:
            raise SchemaError(f"header field '{name}' is not valid JSON") from None
        if not ok(value):
            raise SchemaError(f"header field '{name}' must be {what}")
        header[name] = value
    end = len(fields) + 1
    if end >= len(lines) or lines[end] != "---":
        raise SchemaError("the header must end with a '---' line")
    return header, "\n".join(lines[end + 1 :])


def write_header(header: dict[str, Any], fields: list[Field] = HEADER_FIELDS) -> str:
    out = ["---"]
    for name, _ok, _what in fields:
        out.append(f"{name}: {json.dumps(header[name], ensure_ascii=False)}")
    out.append("---")
    return "\n".join(out) + "\n"


def _staging_fields(*, is_new: bool) -> list[Field]:
    return STAGING_NEW_HEADER_FIELDS if is_new else STAGING_HEADER_FIELDS


def read_staging_header(text: str) -> tuple[dict[str, Any], str]:
    """The header of a staging file: with `budget_lines` when its second line is `target: "new"`."""
    lines = text.split("\n", 3)
    is_new = len(lines) > 2 and lines[2] == 'target: "new"'
    return read_header(text, _staging_fields(is_new=is_new), STAGING_OPTIONAL_FIELDS)


def write_staging_header(header: dict[str, Any]) -> str:
    optional = [f for f in STAGING_OPTIONAL_FIELDS if f[0] in header]
    return write_header(header, _staging_fields(is_new=header.get("target") == "new") + optional)
