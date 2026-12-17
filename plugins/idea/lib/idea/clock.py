"""Every date the writer writes comes from here."""

from __future__ import annotations

import datetime
import os


def today() -> str:
    """The local date as YYYY-MM-DD, or IDEA_TODAY when it is set (tests)."""
    forced = os.environ.get("IDEA_TODAY")
    if forced:
        return forced
    return datetime.date.today().isoformat()


def now() -> str:
    """The current UTC time in ISO 8601 to the second ("2026-12-15T10:42:07Z"), or IDEA_NOW
    when it is set (tests)."""
    forced = os.environ.get("IDEA_NOW")
    if forced:
        return forced
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_time(stamp: object) -> datetime.datetime | None:
    """A datetime (UTC) for a time `now()` gave, or None when it cannot be read."""
    if not isinstance(stamp, str):
        return None
    try:
        return datetime.datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
    except ValueError:
        return None
