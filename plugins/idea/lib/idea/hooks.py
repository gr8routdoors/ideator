"""Hook entry points: session-start, prompt and pre-tool (idea-plugin.md, "Hooks").

Every hook exits 0, so a failure never stops the user's session.
"""

import json
import os
import shlex
import sys
from pathlib import Path

from . import gitutil, state

BIN = Path(__file__).resolve().parents[2] / "bin" / "idea"
CONTEXT_CAP = 2000
MAX_ACTIVE = 10
MAX_STALLED = 5
DEFAULTS = {"ideas_dir": ".ideas", "creation": "suggest", "summaries": True, "budget_lines": 1000}
GUARD_REASON = ("Idea files are written only by the idea writer. Use `idea record` (or another idea "
                "subcommand) with the command prefix from the session-start context instead.")


def settings(env=None):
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


def locate(hook_input, env=None):
    """(repository root, ideas folder, state folder, settings) for a hook's input."""
    env = os.environ if env is None else env
    cfg = settings(env)
    cwd = Path(hook_input.get("cwd") or os.getcwd())
    root = gitutil.toplevel(cwd) or cwd.resolve()
    d = Path(cfg["ideas_dir"]).expanduser()
    ideas = (d if d.is_absolute() else root / d).resolve()
    data = env.get("CLAUDE_PLUGIN_DATA") or str(Path.home() / ".claude" / "plugins" / "data" / "idea-local")
    return root, ideas, Path(data).resolve(), cfg


def prefix(ideas, data, cfg):
    return " ".join(["python3", shlex.quote(str(BIN)), "--dir", shlex.quote(str(ideas)),
                     "--state", shlex.quote(str(data)), "--default-budget", str(cfg["budget_lines"])])


def _plural(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


def _short(text, n):
    return text if len(text) <= n else text[: n - 1] + "…"


def session_start(hook_input, env=None):
    root, ideas, data, cfg = locate(hook_input, env)
    head = [
        "The idea plugin keeps the reasoning behind decisions in idea files (use the idea skill).",
        "Run every idea command with this prefix, and never edit an idea file directly:",
        prefix(ideas, data, cfg),
        f"Settings: creation={cfg['creation']}, summaries={'true' if cfg['summaries'] else 'false'}.",
    ]
    if not ideas.is_dir():
        ctx = "\n".join(head + ["No ideas yet."])
        return {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": ctx}}

    from .status import status
    from .store import Store
    st = status(Store(ideas, data))
    lines = list(head)
    sel = st["selected"]
    if sel:
        p = next((i["path"] for i in st["ideas"] if i["id"] == sel), None)
        title = next((i["title"] for i in st["ideas"] if i["id"] == sel), "")
        full = str((root / p).resolve()) if p and not os.path.isabs(p) else p
        lines.append(f"Selected idea: {sel} — {_short(title, 60)} ({full}). Read that file before working on it.")
    elif st["ideas"]:
        lines.append("No idea is selected: if the work concerns one, offer the active ideas with AskUserQuestion.")
    tail = []
    if st["outside"]:
        tail.append("Changed outside the writer: " + ", ".join(st["outside"])
                    + ". Show the person `idea check`, then `idea adopt` if they want the change, otherwise undo it.")
    if st["index_differs"]:
        tail.append("index.yml differs from a rebuild: run `idea reindex`.")

    def block(title_len, n_active, n_stalled):
        out = []
        act = st["ideas"][:n_active]
        if st["ideas"]:
            more = len(st["ideas"]) - len(act)
            out.append(f"Active ideas ({len(st['ideas'])}" + (f", {more} not shown" if more else "") + "):")
            for i in act:
                out.append(f"- {i['id']} — {_short(i['title'], title_len)} · last progress {i['last_progress']} · "
                           f"{_plural(i['open_questions'], 'open question')}, {_plural(i['open_risks'], 'open risk')}, "
                           f"{_plural(i['warnings'], 'warning')}")
        stl = st["stalled"][:n_stalled]
        if stl:
            out.append(f"Stalled ({len(st['stalled'])}):")
            for s in stl:
                out.append(f"- {s['id']} — {', '.join(s['signals'])}; movements {s['movements']}, thrash {s['thrash']}")
        return out

    for title_len, n_active, n_stalled in [(80, MAX_ACTIVE, MAX_STALLED), (40, MAX_ACTIVE, MAX_STALLED),
                                           (30, 6, 3), (24, 3, 2), (20, 1, 1), (16, 0, 0)]:
        ctx = "\n".join(lines + block(title_len, n_active, n_stalled) + tail)
        if len(ctx) <= CONTEXT_CAP:
            break
    ctx = ctx[:CONTEXT_CAP]
    msg = (f"idea: {len(st['ideas'])} active, {len(st['stalled'])} stalled, "
           f"{len(st['outside'])} changed outside the writer")
    return {"systemMessage": msg,
            "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": ctx}}


def prompt(hook_input, env=None):
    _root, ideas, data, _cfg = locate(hook_input, env)
    sel = state.get_active(data, ideas)
    if not sel:
        return None
    return {"systemMessage": f"Active idea: {sel[0]} — {sel[1]}"}


def pre_tool(hook_input, env=None):
    _root, ideas, _data, _cfg = locate(hook_input, env)
    ti = hook_input.get("tool_input") or {}
    raw = ti.get("file_path") or ti.get("notebook_path")
    if not raw:
        return None
    p = Path(raw).expanduser()
    if not p.is_absolute():
        p = Path(hook_input.get("cwd") or os.getcwd()) / p
    p = Path(os.path.realpath(p))
    if p == ideas or ideas in p.parents:
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                       "permissionDecisionReason": GUARD_REASON}}
    return None


HANDLERS = {"session-start": session_start, "prompt": prompt, "pre-tool": pre_tool}


def main(name):
    try:
        raw = sys.stdin.read()
        hook_input = json.loads(raw) if raw.strip() else {}
        out = HANDLERS[name](hook_input)
        if out is not None:
            sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
    except Exception:
        if name == "pre-tool":
            sys.stdout.write(json.dumps({"systemMessage": "idea: edit guard failed; this edit was not checked"}) + "\n")
    sys.exit(0)
