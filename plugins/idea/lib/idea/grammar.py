"""The rule tables of the grammar (idea-grammar.md), as data."""

from __future__ import annotations

PREFIXES = ["R", "A", "Q", "O", "I", "CN", "RK", "FL", "D"]
KIND_NAMES = {
    "R": "requirement",
    "A": "assumption",
    "Q": "question",
    "O": "option",
    "I": "insight",
    "CN": "conclusion",
    "RK": "risk",
    "FL": "Flaw",
    "D": "discarded entry",
}
# Section keys in file order; "Qr" is the Resolved subsection of Open questions, and "FLf"
# the Fixed subsection of Flaws, which a file not yet migrated lacks (release 3).
SECTION_KEYS = ["R", "A", "Q", "Qr", "O", "I", "CN", "RK", "FL", "FLf", "D"]
FLAW_SECTION_KEYS = ["FL", "FLf"]
SECTION_TITLES = {
    "R": "## Requirements",
    "A": "## Assumptions",
    "Q": "## Open questions",
    "Qr": "### Resolved",
    "O": "## Options",
    "I": "## Insights",
    "CN": "## Conclusions",
    "RK": "## Risks",
    "FL": "## Flaws",
    "FLf": "### Fixed",
    "D": "## Discarded",
}
# Between the sections of entries and what follows them; a file release 5 has not written lacks it.
SOURCES_TITLE = "## Sources"
NEW_PREFIXES = ["R", "A", "Q", "O", "I", "CN", "RK", "FL"]  # no D: discarding is a move
# G§3: the kinds a new entry with `imported` provenance may have (every new kind).
IMPORTED_KINDS = {"R", "A", "Q", "O", "I", "CN", "RK"}
# G§13: the entry sections of an import staging file, in order (no Resolved, no Discarded).
STAGING_SECTION_KEYS = ["R", "A", "Q", "O", "I", "CN", "RK", "FL"]
STAGING_INTRO = {
    "target": "Nothing in this file is in {target} yet. It is merged when the person approves it.",
    "new": "Nothing in this file is an idea yet. It becomes one when the person approves it.",
}
MOVE_TARGETS = ["A", "Q", "O", "I", "CN", "D"]

# G§5 legal moves: operation -> set of (from, to).
LEGAL_MOVES = {
    "promoted": {("A", "I"), ("I", "CN"), ("O", "CN")},
    "demoted": {("CN", "I"), ("CN", "Q"), ("CN", "O"), ("I", "Q"), ("I", "A")},
    "invalidated": {("R", "D"), ("A", "D"), ("I", "D"), ("CN", "D")},
    "killed": {("Q", "D"), ("O", "D"), ("I", "D")},
    "reframed": {("A", "Q"), ("Q", "O")},
}
MOVE_OPERATIONS = frozenset(LEGAL_MOVES)
HISTORY_OPERATIONS = MOVE_OPERATIONS | {"merged", "pruned", "closed", "happened", "rejected", "withdrawn"}
DISCARD_LINE = {"invalidated": "Invalidated", "killed": "Killed"}

# G§3 (release 3): the types of a Flaw, written in its heading before the headline.
FLAW_TYPES = ["contradiction", "inconsistency", "error", "gap", "unsupported"]
# The kinds a Flaw may target: every kind but Flaws and discarded entries.
TARGETABLE = {"R", "A", "Q", "O", "I", "CN", "RK"}

ANY: set[str] | None = None  # "any kind"


class LinkRule:
    def __init__(
        self,
        on: set[str] | None,
        to: set[str] | None,
        *,
        cross: bool,
        sets_aside: bool = False,
        same_kind: bool = False,
        idea_ok: bool = False,
    ) -> None:
        self.on = on  # kinds it is allowed on, or ANY
        self.to = to  # kinds it may point to, or ANY
        self.cross = cross  # may point into another idea
        self.sets_aside = sets_aside
        self.same_kind = same_kind
        self.idea_ok = idea_ok  # may name this idea's own ID


# G§4 links.
LINKS = {
    "rests on": LinkRule(ANY, ANY, cross=True),
    "supports": LinkRule(ANY, ANY, cross=True),
    "narrows": LinkRule(ANY, ANY, cross=True),
    "kills": LinkRule(ANY, {"Q", "O", "I"}, cross=False, sets_aside=True),
    "supersedes": LinkRule(ANY, ANY, cross=False, sets_aside=True, same_kind=True),
    "contradicts": LinkRule(ANY, ANY, cross=True),
    "targets": LinkRule({"FL"}, TARGETABLE, cross=True),
    "addresses": LinkRule({"O"}, {"Q"}, cross=False, idea_ok=True),
    "meets": LinkRule({"O", "CN"}, {"R"}, cross=True),
    "fails": LinkRule({"O", "CN"}, {"R"}, cross=True),
    "threatens": LinkRule({"RK"}, ANY, cross=True),
    "mitigates": LinkRule(ANY, {"RK"}, cross=True),
    "answered by": LinkRule({"Q"}, {"I", "CN"}, cross=True),
    "forked to": LinkRule({"Q"}, ANY, cross=False),
    # Written only by a take-down from another idea (G§5), never by a report link.
    "invalidates": LinkRule({"I", "A"}, {"R", "A", "I", "CN"}, cross=True),
}
# Links a report may write (on new entries or by a `link` directive); `contradicts` is retired.
REPORT_LINKS = [
    "rests on",
    "supports",
    "narrows",
    "kills",
    "supersedes",
    "targets",
    "addresses",
    "meets",
    "fails",
    "threatens",
    "mitigates",
]
LINK_NAMES = [
    "rests on",
    "supports",
    "narrows",
    "kills",
    "supersedes",
    "contradicts",
    "targets",
    "meets",
    "fails",
    "threatens",
    "mitigates",
]

# G§3 notes: note -> the kinds it belongs on (None: any kind).
NOTES: dict[str, set[str] | None] = {
    "confirmed by": {"CN"},
    "priority": {"R"},
    "reopened": {"Q", "FL"},
    "state": {"RK", "FL"},
    "fixed by": {"FL"},
    "set aside": None,
    "also in": None,
    "invalidated by": None,
}
# Notes where every one counts, not only the latest (G§3); `merge` carries them over.
CUMULATIVE_NOTES = {"also in"}
PRIORITIES = ["must", "should", "could", "won't"]
RISK_STATES = ["open", "mitigated", "accepted"]
FLAW_STATES = ["open", "accepted"]

# G§10 "Who may send what": accepted only in a reconciling report.
RECONCILING = {
    "directives": {
        "move",
        "merge",
        "answer",
        "confirm",
        "prioritize",
        "invalidate",
        "kill",
        "close",
        "flaw",
        "withdraw",
    },
    "risk_states": {"closed", "happened", "accepted"},
    "links": {"kills", "supersedes"},
    "new_entry_notes": {"confirmed by", "priority"},
}

# Release 4: accepted only in a reconciling report made from a staging file at its merge (G§10).
STAGED_ONLY_DIRECTIVES = {"withdraw"}

# Invariant 7: kind-specific links and notes, and the kinds whose lineage allows them.
KIND_SPECIFIC = {
    "addresses": {"O"},
    "meets": {"O", "CN"},
    "fails": {"O", "CN"},
    "threatens": {"RK"},
    "targets": {"FL"},
    "state": {"RK", "FL"},
    "fixed by": {"FL"},
    "priority": {"R"},
    "confirmed by": {"CN"},
    "answered by": {"Q"},
    "forked to": {"Q"},
    "reopened": {"Q", "FL"},
    "invalidates": {"I", "A"},
}

# G§5 take-downs from another idea: verb -> the kinds of entry it takes down.
TAKE_DOWNS = {"invalidate": {"R", "A", "I", "CN"}, "kill": {"Q", "O", "I"}, "close": {"RK"}}

CONTRACT = (
    "Reading this file makes you current. If you cannot answer "
    "'what is the next open question?' from this file alone, the file has failed."
)
