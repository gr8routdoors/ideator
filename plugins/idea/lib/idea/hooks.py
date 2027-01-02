"""Hook entry points: session-start, prompt and pre-tool (idea-plugin.md, "Hooks").

Every hook exits 0, so a failure never stops the user's session.
"""

from __future__ import annotations

import hashlib
import json
import os
import shlex
import sys
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any, NamedTuple

from . import gitutil, state
from .index import SCRATCH

if TYPE_CHECKING:
    from .noticed import News
    from .store import Store

BIN = Path(__file__).resolve().parents[2] / "bin" / "idea"
CONTEXT_CAP = 2000
MAX_ACTIVE = 10
MAX_STALLED = 5
DEFAULTS: dict[str, Any] = {"ideas_dir": ".ideas", "creation": "suggest", "summaries": True, "budget_lines": 1000}
CHECK_DEFAULTS: dict[str, Any] = {"check_model": "sonnet", "auto_check": True}
CHECK_MODELS = ("sonnet", "opus", "haiku", "inherit")
HOSTILE_MODELS = ("inherit", "opus", "sonnet", "haiku")  # release 3, OQ4: the default stays inherit
GUARD_REASON = (
    "Idea files are written only by the idea writer. Use `idea record` (or another idea "
    "subcommand) with the command prefix from the session-start context instead. Temporary "
    "files (a long report, a pasted source) go in the ideas folder's .scratch/ folder."
)


class Answer(NamedTuple):
    """What a hook writes, and what is left to do once it is written."""

    output: dict[str, Any]
    then: Callable[[], None] | None = None


def settings(env: Mapping[str, str] | None = None) -> dict[str, Any]:
    """Plugin settings. Claude Code exports only the ones the user has set (Phase 0), so default the rest."""
    env = os.environ if env is None else env
    out = dict(DEFAULTS)
    v = env.get("CLAUDE_PLUGIN_OPTION_IDEAS_DIR", "").strip()
    if v:
        out["ideas_dir"] = v
    v = env.get("CLAUDE_PLUGIN_OPTION_CREATION", "").strip()
    if v in ("off", "suggest", "auto"):
        out["creation"] = v
    v = env.get("CLAUDE_PLUGIN_OPTION_SUMMARIES", "").strip().lower()
    if v in ("true", "false"):
        out["summaries"] = v == "true"
    v = env.get("CLAUDE_PLUGIN_OPTION_BUDGET_LINES", "").strip()
    try:
        n = int(float(v))
        if n >= 100:
            out["budget_lines"] = n
    except ValueError:
        pass
    return out


def check_settings(env: Mapping[str, str] | None = None) -> dict[str, Any]:
    """Release 2's two settings (idea-import.md, "Settings"), defaulted the same way."""
    env = os.environ if env is None else env
    out = dict(CHECK_DEFAULTS)
    v = env.get("CLAUDE_PLUGIN_OPTION_CHECK_MODEL", "").strip()
    if v in CHECK_MODELS:
        out["check_model"] = v
    v = env.get("CLAUDE_PLUGIN_OPTION_AUTO_CHECK", "").strip().lower()
    if v in ("true", "false"):
        out["auto_check"] = v == "true"
    return out


def hostile_model(env: Mapping[str, str] | None = None) -> str:
    """Release 3's setting `hostile_model`: the model the hostile reviewer runs on."""
    env = os.environ if env is None else env
    v = env.get("CLAUDE_PLUGIN_OPTION_HOSTILE_MODEL", "").strip()
    return v if v in HOSTILE_MODELS else HOSTILE_MODELS[0]


def locate(
    hook_input: Mapping[str, Any], env: Mapping[str, str] | None = None
) -> tuple[Path, Path, Path, dict[str, Any]]:
    """(repository root, ideas folder, state folder, settings) for a hook's input."""
    env = os.environ if env is None else env
    cfg = settings(env)
    cwd = Path(hook_input.get("cwd") or os.getcwd())
    root = gitutil.toplevel(cwd) or cwd.resolve()
    d = Path(cfg["ideas_dir"]).expanduser()
    ideas = (d if d.is_absolute() else root / d).resolve()
    data = env.get("CLAUDE_PLUGIN_DATA") or str(Path.home() / ".claude" / "plugins" / "data" / "idea-local")
    return root, ideas, Path(data).resolve(), cfg


def prefix(
    ideas: str | Path,
    data: str | Path,
    cfg: Mapping[str, Any],
    session_id: str | None = None,
) -> str:
    """The writer's command prefix. With a session ID, the agent's commands keep check records:
    `--session`, then `--no-auto-check` when `auto_check` is off (idea-import.md, "The hooks")."""
    parts = [
        "python3",
        shlex.quote(str(BIN)),
        "--dir",
        shlex.quote(str(ideas)),
        "--state",
        shlex.quote(str(data)),
        "--default-budget",
        str(cfg["budget_lines"]),
    ]
    if session_id:
        parts += ["--session", shlex.quote(str(session_id))]
        if not cfg.get("auto_check", True):
            parts.append("--no-auto-check")
    return " ".join(parts)


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" + ("" if n == 1 else "s")


def _short(text: str, n: int) -> str:
    return text if len(text) <= n else text[: n - 1] + "…"


def _check_line(i: Mapping[str, Any]) -> str | None:
    """The context line of an active idea's checks, or None when there is nothing to say."""
    parts: list[str] = []
    if i.get("finding_ids"):
        parts.append(f"{_plural(len(i['finding_ids']), 'open finding')} ({', '.join(i['finding_ids'])})")
    if i.get("flaws"):
        parts.append(f"{_plural(len(i['flaws']), 'open Flaw')} ({named_flaws(i['flaws'])})")
    if i.get("lost_check"):
        parts.append("a check was lost")
    elif i.get("uncovered"):
        parts.append("changes not yet checked")
    return ("  checks: " + ", ".join(parts)) if parts else None


def _import_line(m: Mapping[str, Any]) -> str:
    """`- IMPORT-002 → IDEA-001, 7 items (1 Flaw), 1 blocked` (idea-import.md, "The hooks"), or
    `- IMPORT-016 → IDEA-014, hostile review, 7 Flaws`."""
    if m.get("invalid"):
        return f"- {m['id']} is not a valid staging file: run `idea check {m['id']}`"
    if m.get("before_pinning"):
        return f"- {m['before_pinning']}"
    if m.get("hostile"):
        # "1 staged import: IMPORT-016, hostile review of IDEA-014, 7 Flaws" (release 3)
        if not m["items"]:
            return f"- {m['id']} → {m['target']}, hostile review not finished"
        line = f"- {m['id']} → {m['target']}, hostile review, {_plural(m.get('flaws', 0), 'Flaw')}"
    else:
        line = f"- {m['id']} → {m['target']}, {_plural(m['items'], 'item')}"
        if m.get("flaws"):
            line += f" ({_plural(m['flaws'], 'Flaw')})"
        if m.get("for_review"):
            line += ", for review"
    if m["blocked"]:
        line += ", " + (
            "the whole file blocked" if "the whole file" in m["blocked"] else f"{len(m['blocked'])} blocked"
        )
    return line


NAMED_FLAWS = 5  # "Hooks and status": at most five Flaws named, then "and N more"


def named_flaws(items: Iterable[Mapping[str, Any]]) -> str:
    """`FL-1 contradiction, FL-4 gap, and 2 more`: at most five named. A release 2 conflict
    not yet migrated reads `I-3 contradicts CN-1 (release 2)`."""
    names = [f"{f['id']} (release 2)" if f.get("legacy") else f"{f['id']} {f['type']}" for f in items]
    more = len(names) - NAMED_FLAWS
    return ", ".join(names[:NAMED_FLAWS]) + (f", and {more} more" if more > 0 else "")


def _distinct_flaws(ideas: Iterable[Mapping[str, Any]]) -> int:
    """Open Flaws across the active ideas, a contradiction between two of them counted once:
    a Flaw by the idea that holds it, a release 2 conflict by its pair."""
    seen: set[Any] = set()
    for i in ideas:
        f: Mapping[str, Any]
        for f in i.get("flaws", []):
            if f.get("legacy"):
                sides: list[tuple[str, str]] = []
                for side in str(f["id"]).split(" contradicts "):
                    entry, _, other = side.partition(" in ")
                    sides.append((entry, other or i["id"]))
                seen.add(frozenset(sides))
            else:
                flaw, _, holder = str(f["id"]).partition(" in ")
                seen.add((holder or i["id"], flaw))
    return len(seen)


def _unmigrated_line(st: Mapping[str, Any]) -> list[str]:
    """ "3 ideas not yet migrated (1 contradiction from release 2, in IDEA-001); the next change
    migrates the folder, or run idea migrate" ("Hooks and status")."""
    um: Mapping[str, Any] = st.get("unmigrated") or {}
    ideas: list[str] = list(um.get("ideas") or [])
    if not ideas:
        return []
    line = f"{_plural(len(ideas), 'idea')} not yet migrated"
    if um.get("contradictions"):
        line += f" ({_plural(um['contradictions'], 'contradiction')} from release 2, in {', '.join(um['in'])})"
    return [line + "; the next change migrates the folder, or run idea migrate"]


def session_start(hook_input: Mapping[str, Any], env: Mapping[str, str] | None = None) -> Answer:
    root, ideas, data, cfg = locate(hook_input, env)
    cfg = dict(cfg, **check_settings(env))
    session_id = hook_input.get("session_id")
    head = [
        "The idea plugin keeps the reasoning behind decisions in idea files (use the idea skill).",
        "Run every idea command with this prefix, and never edit an idea file directly:",
        prefix(ideas, data, cfg, session_id),
        (
            f"Settings: creation={cfg['creation']}, summaries={'true' if cfg['summaries'] else 'false'}. "
            f"Checks: check_model={cfg['check_model']}, auto_check={'true' if cfg['auto_check'] else 'false'}. "
            f"Hostile reviews: hostile_model={hostile_model(env)}."
        ),
    ]
    if not ideas.is_dir():
        ctx = "\n".join([*head, "No ideas yet."])
        return Answer({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": ctx}})
    if not (ideas / SCRATCH).is_symlink():
        ignore_scratch(ideas / SCRATCH)

    from .status import status
    from .store import Store

    store = Store(ideas, data)
    st = status(store)
    news = _source_news(store, st["selected"])
    selection = _selection_lines(root, st)
    ctx = _fitted_context([*head, *selection], st, _unmigrated_line(st) + _status_tail(st), news.line)
    msg = _session_message(st, auto_check=cfg["auto_check"]) + (f"\n{news.line}" if news.line else "")
    output = {"systemMessage": msg, "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": ctx}}
    telling = news.told
    if telling is None:
        return Answer(output)
    return Answer(output, lambda: state.set_told(data, ideas, st["selected"], telling))


def _source_news(store: Store, selected: str | None) -> News:
    """What changed in the sources of the selected idea. Whatever goes wrong here, the session still
    gets the rest: how to run the writer at all."""
    from .noticed import News, news

    try:
        idea = store.reader().load(selected) if selected else None
        return news(store, idea) if idea is not None and idea.migrated else News()
    except Exception:
        return News()


def _selection_lines(root: Path, st: dict[str, Any]) -> list[str]:
    """The selected idea and its file, or a prompt to offer the active ideas."""
    sel = st["selected"]
    if sel:
        p = next((i["path"] for i in st["ideas"] if i["id"] == sel), None)
        title = next((i["title"] for i in st["ideas"] if i["id"] == sel), "")
        full = str((root / p).resolve()) if p and not os.path.isabs(p) else p
        return [f"Selected idea: {sel} — {_short(title, 60)} ({full}). Read that file before working on it."]
    if st["ideas"]:
        return ["No idea is selected: if the work concerns one, offer the active ideas with AskUserQuestion."]
    return []


def _status_tail(st: dict[str, Any]) -> list[str]:
    """What needs repair: files changed outside the writer, a stale index."""
    tail: list[str] = []
    if st["outside"]:
        tail.append(
            "Changed outside the writer: "
            + ", ".join(st["outside"])
            + ". Show the person `idea check`, then `idea adopt` if they want the change, otherwise undo it."
        )
    if st["index_differs"]:
        tail.append("index.yml differs from a rebuild: run `idea reindex`.")
    return tail


# (title length, active ideas and imports shown, stalled ideas shown), from fullest to tersest.
_CONTEXT_SIZES = [
    (80, MAX_ACTIVE, MAX_STALLED),
    (40, MAX_ACTIVE, MAX_STALLED),
    (30, 6, 3),
    (24, 3, 2),
    (20, 1, 1),
    (16, 0, 0),
]


def _fitted_context(lines: list[str], st: dict[str, Any], tail: list[str], news: str) -> str:
    """The fullest status block that fits CONTEXT_CAP, cut to it if none does. `news` of the sources is
    in it only where every idea and import that can be shown is."""
    all_shown = [size for size in _CONTEXT_SIZES if size[1:] == (MAX_ACTIVE, MAX_STALLED)] if news else []
    ctx = ""
    for sizes, more in ((all_shown, [news]), (_CONTEXT_SIZES, [])):
        for title_len, n_active, n_stalled in sizes:
            shown = _active_block(st, title_len, n_active) + _imports_block(st, n_active)
            ctx = "\n".join([*lines, *more, *shown, *_stalled_block(st, n_stalled), *tail])
            if len(ctx) <= CONTEXT_CAP:
                return ctx
    return ctx[:CONTEXT_CAP]


def _active_block(st: dict[str, Any], title_len: int, n_active: int) -> list[str]:
    out: list[str] = []
    act = st["ideas"][:n_active]
    if st["ideas"]:
        more = len(st["ideas"]) - len(act)
        out.append(f"Active ideas ({len(st['ideas'])}" + (f", {more} not shown" if more else "") + "):")
        for i in act:
            out.append(
                f"- {i['id']} — {_short(i['title'], title_len)} · last progress {i['last_progress']} · "
                f"{_plural(i['open_questions'], 'open question')}, {_plural(i['open_risks'], 'open risk')}, "
                f"{_plural(i['warnings'], 'warning')}"
            )
            cl = _check_line(i)
            if cl:
                out.append(cl)
    return out


def _imports_block(st: dict[str, Any], n_shown: int) -> list[str]:
    imps = st.get("imports", [])[:n_shown]
    if not imps:
        return []
    more = len(st["imports"]) - len(imps)
    head = f"Imports waiting ({len(st['imports'])}" + (f", {more} not shown" if more else "") + "):"
    return [head, *(_import_line(m) for m in imps)]


def _stalled_block(st: dict[str, Any], n_shown: int) -> list[str]:
    stl = st["stalled"][:n_shown]
    if not stl:
        return []
    return [
        f"Stalled ({len(st['stalled'])}):",
        *(f"- {s['id']} — {', '.join(s['signals'])}; movements {s['movements']}, thrash {s['thrash']}" for s in stl),
    ]


def _session_message(st: dict[str, Any], *, auto_check: bool) -> str:
    """The one-line summary shown to the person at session start."""
    msg = (
        f"idea: {len(st['ideas'])} active, {len(st['stalled'])} stalled, "
        f"{len(st['outside'])} changed outside the writer"
    )
    n_imports = len(st.get("imports", []))
    if n_imports:
        msg += f", {n_imports} import" + (" waiting" if n_imports == 1 else "s waiting")
    n_findings = sum(i["open_findings"] for i in st["ideas"])
    n_flaws = _distinct_flaws(st["ideas"])
    if n_findings:
        msg += ", " + _plural(n_findings, "open finding")
    if n_flaws:
        msg += ", " + _plural(n_flaws, "open Flaw")
    um: Mapping[str, Any] = st.get("unmigrated") or {}
    n_unmigrated = len(um.get("ideas") or [])
    if n_unmigrated:
        msg += ", " + _plural(n_unmigrated, "idea") + " not yet migrated"
    if not auto_check:
        msg += " · automatic checks off"
    return msg


def prompt(hook_input: Mapping[str, Any], env: Mapping[str, str] | None = None) -> Answer | None:
    _root, ideas, data, _cfg = locate(hook_input, env)
    sel = state.get_active(data, ideas)
    if not sel:
        return None
    msg = f"Selected idea: {sel[0]} — {sel[1]}"
    # Counts from counts.json, shown only when they were made from the file as it is.
    try:
        counts: Any = json.loads((ideas / ".review" / sel[0] / "counts.json").read_text(encoding="utf-8"))
        if counts.get("digest") == hashlib.sha256(Path(sel[2]).read_bytes()).hexdigest():
            msg += _counts_text(counts)
    except (OSError, ValueError, AttributeError, TypeError, KeyError):
        pass
    return Answer({"systemMessage": msg})


def _counts_text(counts: Mapping[str, Any]) -> str:
    """` · 1 open finding · 3 open Flaws (FL-1 contradiction, FL-4 gap, FL-6 error)`. A
    `counts.json` from release 2 counts `open_conflicts`, read as open Flaws until the next write."""
    out = ""
    if counts.get("open_findings"):
        out += " · " + _plural(counts["open_findings"], "open finding")
    n = counts["open_flaws"] if "open_flaws" in counts else counts.get("open_conflicts", 0)
    if n:
        out += " · " + _plural(n, "open Flaw")
        if counts.get("flaws"):
            out += f" ({named_flaws(counts['flaws'])})"
    return out


def pre_tool(hook_input: Mapping[str, Any], env: Mapping[str, str] | None = None) -> Answer | None:
    _root, ideas, _data, _cfg = locate(hook_input, env)
    ti: Any = hook_input.get("tool_input") or {}
    raw = ti.get("file_path") or ti.get("notebook_path")
    if not raw:
        return None
    p = Path(raw).expanduser()
    if not p.is_absolute():
        p = Path(hook_input.get("cwd") or os.getcwd()) / p
    p = Path(os.path.realpath(p))
    if p == ideas or ideas in p.parents:
        scratch = ideas / SCRATCH
        if scratch in p.parents and Path(os.path.realpath(scratch)) == scratch:
            ignore_scratch(scratch)
            return None
        return Answer(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": GUARD_REASON,
                }
            }
        )
    return None


def ignore_scratch(scratch: Path) -> None:
    """The scratch folder ignores itself, so the agent's temporary files are never committed
    (idea-import.md, "Data"). Done at session start, because a file that a command saves there does
    not come through the guard, and before the agent's first write there."""
    try:
        scratch.mkdir(parents=True, exist_ok=True)
        gi = scratch / ".gitignore"
        if not gi.exists():
            gi.write_text("*\n", encoding="utf-8")
    except OSError:
        pass


HANDLERS: dict[str, Callable[[Mapping[str, Any]], Answer | None]] = {
    "session-start": session_start,
    "prompt": prompt,
    "pre-tool": pre_tool,
}


def main(name: str) -> None:
    try:
        raw = sys.stdin.read()
        hook_input: Any = json.loads(raw) if raw.strip() else {}
        answer = HANDLERS[name](hook_input)
        if answer is not None:
            sys.stdout.write(json.dumps(answer.output, ensure_ascii=False) + "\n")
            sys.stdout.flush()
            if answer.then is not None:
                answer.then()
    except Exception:
        if name == "pre-tool":
            sys.stdout.write(json.dumps({"systemMessage": "idea: edit guard failed; this edit was not checked"}) + "\n")
    sys.exit(0)
