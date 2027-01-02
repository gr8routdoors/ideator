"""One line of free text, a date, and what stands between the parts of a line (G§9)."""

from __future__ import annotations

import datetime
import re

DATE = r"\d{4}-\d\d-\d\d"
NUM = r"[1-9][0-9]*"
SEP = " · "


def valid_date(s: str) -> bool:
    try:
        datetime.date.fromisoformat(s)
        return bool(re.match(rf"^{DATE}$", s))
    except ValueError:
        return False


def free_text_error(text: str | None, what: str, *, comma: bool = True, empty_ok: bool = False) -> str | None:
    """G§9 free text: one line, no ' · '; a person's name no ', '."""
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


def headline_error(text: str, what: str = "a headline") -> str | None:
    err = free_text_error(text, what)
    if err:
        return err
    if text.endswith("*"):
        return f"{what} must not end in '*'"
    return None
