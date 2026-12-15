"""Active ideas and the stalled ranking (idea-plugin.md, "Stalled ranking")."""

from pathlib import Path

from . import clock, digests, gitutil, index, state
from .check import check_idea


def _summary(store, idea, path, reader):
    problems = check_idea(idea, reader)
    return {
        "id": idea.id,
        "title": idea.title,
        "path": store.rel(path),
        "last_progress": idea.header["last_progress"],
        "open_questions": sum(1 for q in idea.sections["Q"] if idea.is_standing(q.id)),
        "open_risks": sum(1 for rk in idea.sections["RK"]
                          if idea.is_standing(rk.id) and idea.risk_state(rk) == "open"),
        "warnings": sum(1 for p in problems if p.severity == "warning"),
        "movements": idea.header["movements"],
        "thrash": idea.thrash(),
    }


def signals(store, idea, mentioned, today=None):
    """The stalled signals an active idea trips."""
    today = today or clock.today()
    h = idea.header
    out = []
    if store.root is not None and mentioned is not None and h["update_count"] >= 3:
        landed = idea.id in mentioned
        for v in h["resolves_into"]:
            if "/" in v or v.endswith(".md"):
                if (store.root / v).exists():
                    landed = True
        if not landed:
            out.append("nothing landed")
    if h["update_count"] == 0 and h["opened"] < today:
        out.append("never recorded")
    if h["reports_since_progress"] >= 3:
        out.append("questions frozen")
    return out


def mentioned_ids(store):
    if store.root is None:
        return None
    try:
        rel = str(Path(store.ideas_dir).resolve().relative_to(store.root))
    except ValueError:
        rel = None
    return gitutil.grep_idea_ids(store.root, rel)


def status(store):
    reader = store.reader()
    checker = digests.OutsideChecker(store.state_dir, store.root, store.ideas_dir)
    ideas, stalled, outside = [], [], []
    mentioned = None
    files = index.idea_files(store.ideas_dir)
    for idea_id, path in files:
        if checker.changed(path):
            outside.append(idea_id)
        idea = reader.load(idea_id)
        if idea is None or idea.status != "active":
            continue
        s = _summary(store, idea, path, reader)
        ideas.append(s)
        if idea.header["update_count"] >= 3 and mentioned is None:
            mentioned = mentioned_ids(store)
        sig = signals(store, idea, mentioned)
        if sig:
            stalled.append(dict(s, signals=sig, reports_since_progress=idea.header["reports_since_progress"]))
    stalled.sort(key=lambda x: (-len(x["signals"]), -x["reports_since_progress"]))
    sel = state.get_active(store.state_dir, store.ideas_dir)
    return {"ok": True, "ideas": ideas, "stalled": stalled, "outside": outside,
            "selected": sel[0] if sel else None,
            "index_differs": bool(files) and index.differs(store.ideas_dir)}
