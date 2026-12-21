"""The eight bundle shapes of the tuning and held-out sets, each built in its own scratch.

base(name) builds the idea in a fresh scratch, without a session, and returns (Scratch, idea ID).
Every shape then makes its change with `--session`, so that the writer records the base as
checked and prepares a check of the change alone, or prepares a full check by hand.
"""
from __future__ import annotations

from typing import Callable

import p0lib as L

Base = Callable[[str], "tuple[L.Scratch, str]"]


def _row(s: L.Scratch, idea_id: str, row: dict, set_name: str, new: dict) -> dict:
    row["idea_lines"] = s.idea_text(idea_id).count("\n")
    row["set"] = set_name
    row["new"] = new
    return row


def quick_record(base: Base, name: str, set_name: str, report: str, *, reconcile: bool = False,
                 before: list[tuple[str, bool, str]] = (), today: str | None = None) -> dict:
    """`before`: (date, reconcile, report) recorded without a session, after the base."""
    s, idea_id = base(name)
    for n, (date, rec, rep) in enumerate(before):
        s.record(idea_id, rep, key=f"before{n}", reconcile=rec, today=date)
    res = s.record(idea_id, report, key="X", reconcile=reconcile, session=True, today=today)
    row = s.take_bundle(res, name, "quick")
    new = dict(res["assigned"])
    new.update({f"before{n}:{k}": v for n in range(len(before)) for k, v in s.assigned[f"before{n}"].items()})
    return _row(s, idea_id, row, set_name, new)


def quick_stage(base: Base, name: str, set_name: str, doc_name: str, source, report: str,
                today: str | None = None) -> dict:
    s, idea_id = base(name)
    path = s.add_source(doc_name, source)
    res = s.run(["stage", idea_id, "--source", doc_name, str(path)], report, session=True, today=today)
    row = s.take_bundle(res, name, "quick")
    row["staging"] = res["id"]
    return _row(s, idea_id, row, set_name, dict(res["numbers"]))


def full(base: Base, name: str, set_name: str, plant: str, *, reconcile: bool = False,
         today: str | None = None) -> tuple[dict, L.Scratch]:
    s, idea_id = base(name)
    s.record(idea_id, plant, key="PLANT", reconcile=reconcile, today=today)
    check = s.check_clean(idea_id)
    assert check.get("ok"), check
    res = s.run(["review-bundle", idea_id, "--full"], session=True, today=today)
    row = s.take_bundle(res, name, "full")
    return _row(s, idea_id, row, set_name, dict(s.assigned["PLANT"])), s
