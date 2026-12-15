"""Every date the writer writes comes from here."""

import datetime
import os


def today() -> str:
    """The local date as YYYY-MM-DD, or IDEA_TODAY when it is set (tests)."""
    forced = os.environ.get("IDEA_TODAY")
    if forced:
        return forced
    return datetime.date.today().isoformat()
