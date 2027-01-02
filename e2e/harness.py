"""The end-to-end harness: real `claude -p` sessions with the idea plugin, and what they did.

The suite drives Claude Code in scratch repositories and measures its reviewer agents (README.md).
This module holds what `load_check.py`, `phase5.py` and the scenarios share, written after release
3's scripts (docs/designs/idea-hostile-review-phase5/scripts/):

*   scratch repositories, each with its own `CLAUDE_CONFIG_DIR`, and the writer run directly to set
    them up;
*   one `claude -p` run, or a conversation of several turns over `--input-format stream-json`, with
    every event logged with its arrival time (`drive.py`);
*   reading the events: the `init` event, the SessionStart hook, Agent calls and their results,
    the writer's results, the `result` events;
*   tokens, time and cost of each subagent from its transcript (`subagents.py`), and of the session
    from its `result` events.

Everything here but the runs themselves works on event lists and transcript lines, so the unit
tests (tests/test_e2e.py) cover it without Claude Code.
"""

from __future__ import annotations

import contextlib
import itertools
import json
import os
import re
import shlex
import shutil
import subprocess
import threading
import time
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import IO, Any, cast

ROOT = Path(__file__).resolve().parent.parent
PLUGIN_DIR = ROOT / "plugins" / "idea"
WRITER = PLUGIN_DIR / "bin" / "idea"
MANIFEST = PLUGIN_DIR / ".claude-plugin" / "plugin.json"

PLUGIN_NAME = "idea"
SKILL = "idea:idea"
CHECK_AGENT = "idea:check-reviewer"
HOSTILE_AGENT = "idea:hostile-reviewer"
AGENT_TOOLS = ("Agent", "Task")  # the subagent tool's name, before and after Claude Code renamed it
PREFIX_INTRO = "Run every idea command with this prefix"

# The tools a session may use without a prompt, which no one can answer in `claude -p`.
ALLOWED_TOOLS = ("Bash(python3:*)", "Bash(git status:*)", "Read", "Glob", "Grep", "Write", "Skill", *AGENT_TOOLS)

# Credentials Claude Code reads from the environment; a session without them is not signed in.
CREDENTIAL_VARS = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_OAUTH_TOKEN")
# Variables of the Claude Code that runs this harness (when it runs inside one) are not passed on,
# so that each session sees only its own configuration; these few are the user's own choices.
HOST_PREFIXES = ("CLAUDE", "CCR_")
KEPT_HOST_VARS = ("CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX")

# List prices per million tokens: input, cache write (5 minutes), cache write (1 hour), cache read,
# output. Release 3's Phase 5 found that these reproduce the cost Claude Code reports (subagents.py).
PRICES: dict[str, tuple[float, float, float, float, float]] = {
    "opus": (4, 5, 8, 0.2, 20),
    "sonnet": (2, 2.5, 4, 0.1, 10),
    "haiku": (0.1, 0.125, 0.2, 0.01, 0.5),
}

Event = dict[str, Any]


# ------------------------------------------------------------------ small JSON helpers


def as_dict(value: Any) -> dict[str, Any]:
    """`value` when it is a JSON object, else an empty one."""
    return cast("dict[str, Any]", value) if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    """`value` when it is a JSON array, else an empty one."""
    return cast("list[Any]", value) if isinstance(value, list) else []


def as_text(value: Any) -> str:
    """The text of a message or tool result: a string, or the text blocks of a content list."""
    if isinstance(value, str):
        return value
    parts = [str(as_dict(block).get("text", "")) for block in as_list(value)]
    return "\n".join(part for part in parts if part)


def parse_json(text: str) -> Any:
    """`text` parsed as JSON, or None."""
    try:
        return json.loads(text)
    except ValueError:
        return None


def manifest_version(manifest: Path = MANIFEST) -> str:
    return str(as_dict(json.loads(manifest.read_text(encoding="utf-8"))).get("version", ""))


# ------------------------------------------------------------------ checks


@dataclass
class Check:
    """One pass/fail check of a run. A check that is not `required` is a target: it is reported
    but does not fail the run."""

    name: str
    passed: bool
    detail: str = ""
    required: bool = True

    def line(self) -> str:
        mark = "PASS" if self.passed else ("FAIL" if self.required else "MISS")
        return f"{mark}  {self.name}" + (f": {self.detail}" if self.detail else "")

    def as_json(self) -> dict[str, Any]:
        return {"name": self.name, "passed": self.passed, "detail": self.detail, "required": self.required}


def failed(checks: Iterable[Check]) -> list[Check]:
    return [check for check in checks if check.required and not check.passed]


# ------------------------------------------------------------------ environment and scratch repositories


def claude_executable() -> str | None:
    return shutil.which("claude")


def session_env(
    config_dir: Path, extra: Mapping[str, str] | None = None, *, credentials: bool = True
) -> dict[str, str]:
    """The environment of a session: this one's, without a host Claude Code's variables, with its
    own configuration folder, and without credentials when `credentials` is false."""
    env = {
        name: value
        for name, value in os.environ.items()
        if name in KEPT_HOST_VARS or not name.startswith(HOST_PREFIXES)
    }
    if not credentials:
        for name in CREDENTIAL_VARS:
            env.pop(name, None)
    env["CLAUDE_CONFIG_DIR"] = str(config_dir)
    env.update(extra or {})
    return env


@dataclass(frozen=True)
class Scratch:
    """A scratch git repository and the configuration folder of the sessions run in it."""

    base: Path

    @property
    def repo(self) -> Path:
        return self.base / "repo"

    @property
    def config(self) -> Path:
        return self.base / "config"

    @property
    def ideas(self) -> Path:
        return self.repo / ".ideas"

    def git(self, *args: str) -> str:
        done = subprocess.run(["git", "-C", str(self.repo), *args], check=True, capture_output=True, text=True)
        return done.stdout

    def commit(self, message: str) -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", message)

    def write(self, relative: str, text: str) -> Path:
        path = self.repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path


def make_scratch(base: Path, *, user: str = "Devon") -> Scratch:
    """A new git repository at `base`/repo with one commit, and an empty `base`/config."""
    if base.exists():
        shutil.rmtree(base)
    scratch = Scratch(base)
    scratch.repo.mkdir(parents=True)
    scratch.config.mkdir()
    scratch.git("init", "-q")
    scratch.git("symbolic-ref", "HEAD", "refs/heads/main")
    scratch.git("config", "user.name", user)
    scratch.git("config", "user.email", f"{user.lower()}@example.com")
    scratch.git("config", "commit.gpgsign", "false")
    scratch.write("README.md", "# Batch services\n\nDesign notes live in docs/.\n")
    scratch.commit("Start")
    return scratch


class WriterError(RuntimeError):
    """The writer refused a setup command."""


@dataclass(frozen=True)
class Writer:
    """The idea writer, run directly to set a scratch repository up."""

    ideas: Path
    state: Path
    executable: Path = WRITER

    def run(self, *args: str, stdin: str = "", session: str | None = None) -> dict[str, Any]:
        command = ["python3", str(self.executable), "--dir", str(self.ideas), "--state", str(self.state)]
        command += ["--default-budget", "1000", *(["--session", session] if session else []), *args]
        done = subprocess.run(command, input=stdin, capture_output=True, text=True, check=False)
        out = as_dict(parse_json(done.stdout))
        if done.returncode != 0 or not out.get("ok"):
            raise WriterError(f"idea {' '.join(args)}: {done.stdout.strip() or done.stderr.strip()}")
        return out


# ------------------------------------------------------------------ running sessions


@dataclass(frozen=True)
class SessionOptions:
    """How a session is started. `credentials` false removes them, so that the session is not
    signed in and costs nothing (the load check)."""

    plugin_dir: Path = PLUGIN_DIR
    model: str | None = None
    max_budget_usd: float | None = None
    allowed_tools: tuple[str, ...] = ALLOWED_TOOLS
    permission_mode: str = "acceptEdits"
    env: Mapping[str, str] = field(default_factory=lambda: cast("dict[str, str]", {}))
    credentials: bool = True
    timeout: float = 1800.0
    idle: float = 45.0


def claude_command(options: SessionOptions, prompt: str | None) -> list[str]:
    """`claude -p` with the plugin. With no prompt, the session reads the person's messages as
    stream-json on standard input and replays each, so that its turn can be timed."""
    command = ["claude", "-p"]
    if prompt is None:
        command += ["--input-format", "stream-json", "--replay-user-messages"]
    else:
        command.append(prompt)
    command += ["--output-format", "stream-json", "--verbose", "--include-hook-events"]
    command += ["--plugin-dir", str(options.plugin_dir), "--permission-mode", options.permission_mode]
    if options.model:
        command += ["--model", options.model]
    if options.max_budget_usd is not None:
        command += ["--max-budget-usd", f"{options.max_budget_usd:g}"]
    return [*command, "--allowedTools", *options.allowed_tools]


class EventLog:
    """Every event of a session but token deltas, and what the harness did, as time-stamped JSONL:
    `{"t": seconds, "ev": event}`, `{"t": ..., "sent": text}`, `{"t": ..., "exit": code}`."""

    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.records: list[dict[str, Any]] = []
        self.started = time.monotonic()
        self._lock = threading.Lock()
        self._file: IO[str] = path.open("w", encoding="utf-8")

    def elapsed(self) -> float:
        return round(time.monotonic() - self.started, 2)

    def write(self, record: Mapping[str, Any]) -> None:
        entry = {"t": self.elapsed(), **record}
        with self._lock:
            self.records.append(entry)
            self._file.write(json.dumps(entry) + "\n")
            self._file.flush()

    def close(self) -> None:
        self._file.close()


@dataclass
class SessionRun:
    """One session: its log records, how it ended, and how long it took."""

    records: list[dict[str, Any]]
    exit_code: int | None
    stderr: str
    seconds: float
    log_path: Path | None = None

    @property
    def events(self) -> list[Event]:
        return events_of(self.records)


def events_of(records: Iterable[Mapping[str, Any]]) -> list[Event]:
    return [as_dict(record["ev"]) for record in records if "ev" in record]


def events_before(records: Iterable[Mapping[str, Any]], message: str) -> list[Event]:
    """The events before the person's `message` was first sent; all of them when it never was."""
    return events_of(itertools.takewhile(lambda record: record.get("sent") != message, records))


def decode_line(line: str) -> Event | None:
    """A stdout line as an event, None for a token delta (`stream_event`)."""
    event = parse_json(line)
    if not isinstance(event, dict):
        return {"raw": line.rstrip("\n")}
    decoded = cast("Event", event)
    return None if decoded.get("type") == "stream_event" else decoded


def _start(options: SessionOptions, cwd: Path, prompt: str | None, config_dir: Path) -> subprocess.Popen[str]:
    return subprocess.Popen(
        claude_command(options, prompt),
        cwd=cwd,
        stdin=subprocess.DEVNULL if prompt is not None else subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
        env=session_env(config_dir, options.env, credentials=options.credentials),
    )


def _finish(process: subprocess.Popen[str], log: EventLog, reader: threading.Thread) -> SessionRun:
    try:
        process.wait(timeout=600)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
    reader.join(timeout=10)
    stderr = process.stderr.read()[-4000:] if process.stderr else ""
    for stream in (process.stdout, process.stderr):
        if stream is not None and not reader.is_alive():
            stream.close()
    log.write({"exit": process.returncode, "stderr": stderr})
    log.close()
    return SessionRun(log.records, process.returncode, stderr, log.elapsed(), log.path)


def run_once(cwd: Path, config_dir: Path, prompt: str, options: SessionOptions, log_path: Path) -> SessionRun:
    """One `claude -p PROMPT` (release 3's headless.py), killed after `options.timeout` seconds."""
    log = EventLog(log_path)
    log.write({"sent": prompt, "command": claude_command(options, prompt)})
    process = _start(options, cwd, prompt, config_dir)

    def read() -> None:
        assert process.stdout is not None
        for line in process.stdout:
            event = decode_line(line)
            if event is not None:
                log.write({"ev": event})

    reader = threading.Thread(target=read, daemon=True)
    reader.start()
    reader.join(timeout=options.timeout)
    if reader.is_alive():
        log.write({"timeout": options.timeout})
        process.kill()
    return _finish(process, log, reader)


@dataclass(frozen=True)
class Turn:
    """A message from the person, sent once the session has answered the one before, its background
    tasks have ended and it has been quiet for `after_reply` seconds. `before` runs first: something that
    happens outside the conversation. With `only_if`, it is sent only when that holds by then."""

    text: str
    after_reply: float = 3.0
    before: Callable[[], None] | None = None
    only_if: Callable[[], bool] | None = None


class TurnTracker:
    """Follows a conversation's events: whether the turn of the last message sent has begun and
    been answered, whether the session is busy, and how many background tasks run."""

    def __init__(self) -> None:
        self.waiting_for: str | None = None
        self.began = False
        self.replied = False
        self.busy = False
        self.background: set[str] = set()
        self.background_count: int | None = None
        self.last_event = time.monotonic()

    def sent(self, text: str) -> None:
        self.waiting_for, self.began, self.replied = text, False, False

    def running_tasks(self) -> int:
        return self.background_count if self.background_count is not None else len(self.background)

    def see(self, event: Event) -> None:
        self.last_event = time.monotonic()
        kind, subtype = event.get("type"), event.get("subtype")
        if kind == "result":
            self.busy = False
            if self.began:
                self.replied = True
        elif kind == "user" and self._is_replay(event):
            self.began = True
        elif kind in ("assistant", "user") or subtype == "init":  # every turn begins with an init event
            self.busy = True
        if subtype == "task_started":
            self.background.add(str(event.get("tool_use_id") or event.get("task_id")))
        elif subtype == "task_notification":
            self.background.discard(str(event.get("tool_use_id") or event.get("task_id")))
        elif subtype == "background_tasks_changed":
            self.background_count = len(as_list(event.get("tasks")))

    def _is_replay(self, event: Event) -> bool:
        content = as_dict(event.get("message")).get("content")
        return self.waiting_for is not None and as_text(content) == self.waiting_for

    def settled(self, idle: float) -> bool:
        """Answered, not busy, no background task, and quiet for `idle` seconds."""
        quiet = time.monotonic() - self.last_event > idle
        return self.replied and not self.busy and self.running_tasks() == 0 and quiet


TASKS_END = 600.0  # seconds to wait for background tasks before the person's next message is sent anyway


def _wait(condition: Callable[[], bool], process: subprocess.Popen[str], deadline: float) -> None:
    while not condition() and process.poll() is None and time.monotonic() < deadline:
        time.sleep(0.5)


def _settle_before(turn: Turn, tracker: TurnTracker, process: subprocess.Popen[str], deadline: float) -> None:
    _wait(lambda: tracker.replied, process, deadline)
    _wait(lambda: tracker.settled(turn.after_reply), process, min(deadline, time.monotonic() + TASKS_END))


def _send(text: str, process: subprocess.Popen[str]) -> bool:
    """Send the person's message; false when the session has ended."""
    message = {"type": "user", "message": {"role": "user", "content": text}}
    if process.stdin is None or process.poll() is not None:
        return False
    try:
        process.stdin.write(json.dumps(message) + "\n")
        process.stdin.flush()
    except OSError:
        return False
    return True


def drive(cwd: Path, config_dir: Path, turns: Sequence[Turn], options: SessionOptions, log_path: Path) -> SessionRun:
    """A conversation (release 3's drive.py): each turn is sent once the session has settled after the
    one before, and the session is closed once the last is answered and it has been idle."""
    log = EventLog(log_path)
    log.write({"command": claude_command(options, None)})
    process = _start(options, cwd, None, config_dir)
    tracker = TurnTracker()
    lock = threading.Lock()

    def read() -> None:
        assert process.stdout is not None
        for line in process.stdout:
            event = decode_line(line)
            if event is not None:
                log.write({"ev": event})
                with lock:
                    tracker.see(event)

    reader = threading.Thread(target=read, daemon=True)
    reader.start()
    deadline = time.monotonic() + options.timeout
    for index, turn in enumerate(turns):
        if index:
            _settle_before(turn, tracker, process, deadline)
        if turn.only_if is not None and not turn.only_if():
            log.write({"not_needed": turn.text})
            continue
        if turn.before is not None:
            log.write({"before": turn.text})
            turn.before()
        with lock:
            tracker.sent(turn.text)
        if not _send(turn.text, process):
            log.write({"ended_early": True, "unsent": turn.text})
            break
        log.write({"sent": turn.text})
    _wait(lambda: tracker.settled(options.idle), process, deadline)
    log.write({"closing_stdin": True, "timed_out": time.monotonic() >= deadline})
    if process.stdin is not None:
        with contextlib.suppress(OSError):
            process.stdin.close()
    return _finish(process, log, reader)


# ------------------------------------------------------------------ reading the events


def init_event(events: Iterable[Event]) -> Event | None:
    return next((event for event in events if event.get("type") == "system" and event.get("subtype") == "init"), None)


def plugin_entry(init: Mapping[str, Any], name: str = PLUGIN_NAME) -> dict[str, Any] | None:
    return next((as_dict(entry) for entry in as_list(init.get("plugins")) if as_dict(entry).get("name") == name), None)


@dataclass(frozen=True)
class HookRun:
    """A hook's `hook_response` event: how it ended and what it printed."""

    name: str
    outcome: str
    exit_code: int | None
    output: dict[str, Any]

    @property
    def context(self) -> str:
        return str(as_dict(self.output.get("hookSpecificOutput")).get("additionalContext", ""))

    @property
    def system_message(self) -> str:
        return str(self.output.get("systemMessage", ""))


def hook_runs(events: Iterable[Event], hook_event: str = "SessionStart") -> list[HookRun]:
    runs: list[HookRun] = []
    for event in events:
        if event.get("subtype") != "hook_response" or event.get("hook_event") != hook_event:
            continue
        output = as_dict(parse_json(str(event.get("stdout") or event.get("output") or "")))
        code = event.get("exit_code")
        runs.append(
            HookRun(
                str(event.get("hook_name", hook_event)),
                str(event.get("outcome", "")),
                code if isinstance(code, int) else None,
                output,
            )
        )
    return runs


def writer_prefix(context: str) -> str | None:
    """The writer's command prefix: the line after the one that introduces it."""
    lines = context.splitlines()
    for index, line in enumerate(lines[:-1]):
        if line.startswith(PREFIX_INTRO):
            return lines[index + 1].strip()
    return None


def prefix_option(prefix: str, option: str) -> str | None:
    """The value of `option` (`--state`) in a command prefix."""
    words = shlex.split(prefix)
    for index, word in enumerate(words[:-1]):
        if word == option:
            return words[index + 1]
    return None


def result_events(events: Iterable[Event]) -> list[Event]:
    return [event for event in events if event.get("type") == "result"]


@dataclass
class ToolCall:
    """A tool call of the main session (or, with `parent`, of a subagent) and its result."""

    tool_use_id: str
    name: str
    input: dict[str, Any]
    parent: str | None = None
    result: str | None = None
    is_error: bool = False

    @property
    def command(self) -> str:
        """A shell command, with one broken over several lines by a backslash put back on one."""
        return re.sub(r"\\\n\s*", " ", str(self.input.get("command", "")))


def tool_calls(events: Iterable[Event]) -> list[ToolCall]:
    """Every tool call, in order, with its result where one arrived."""
    calls: dict[str, ToolCall] = {}
    for event in events:
        content = as_dict(event.get("message")).get("content")
        for block in map(as_dict, as_list(content)):
            if event.get("type") == "assistant" and block.get("type") == "tool_use":
                call_id = str(block.get("id"))
                parent = event.get("parent_tool_use_id")
                calls[call_id] = ToolCall(
                    call_id, str(block.get("name")), as_dict(block.get("input")), str(parent) if parent else None
                )
            elif event.get("type") == "user" and block.get("type") == "tool_result":
                call = calls.get(str(block.get("tool_use_id")))
                if call is not None:
                    call.result = as_text(block.get("content"))
                    call.is_error = bool(block.get("is_error"))
    return list(calls.values())


@dataclass
class AgentCall:
    """A subagent started by the main session."""

    tool_use_id: str
    subagent_type: str
    model: str | None
    background: bool
    description: str
    prompt: str
    result: str | None
    is_error: bool


def agent_calls(events: Iterable[Event]) -> list[AgentCall]:
    out: list[AgentCall] = []
    for call in tool_calls(events):
        if call.name not in AGENT_TOOLS or call.parent:
            continue
        model = call.input.get("model")
        out.append(
            AgentCall(
                call.tool_use_id,
                str(call.input.get("subagent_type", "general-purpose")),
                str(model) if model else None,
                bool(call.input.get("run_in_background")),
                str(call.input.get("description", "")),
                str(call.input.get("prompt", "")),
                call.result,
                call.is_error,
            )
        )
    return out


def bash_commands(events: Iterable[Event]) -> list[ToolCall]:
    """The main session's Bash calls."""
    return [call for call in tool_calls(events) if call.name == "Bash" and not call.parent]


def writer_calls(events: Iterable[Event], subcommand: str) -> list[ToolCall]:
    """The main session's writer calls of one subcommand (`undo`, `stage`, `merge`)."""
    pattern = re.compile(r"bin/idea\b.*?\s" + re.escape(subcommand) + r"(\s|$)")
    return [call for call in bash_commands(events) if pattern.search(call.command)]


def assistant_text(events: Iterable[Event]) -> str:
    """What the main session wrote to the person."""
    written: list[str] = []
    for event in events:
        if event.get("type") != "assistant" or event.get("parent_tool_use_id"):
            continue
        blocks = map(as_dict, as_list(as_dict(event.get("message")).get("content")))
        written += [str(block.get("text", "")) for block in blocks if block.get("type") == "text"]
    return "\n".join(written)


BUNDLE = re.compile(r"\.review/([A-Z]+-\d+)/bundle-(\d+)\.md")


def _reviews_in(value: Any) -> Iterator[dict[str, Any]]:
    """Every object with a `bundle` and a `kind` in a writer result, however deep."""
    if isinstance(value, dict):
        item = cast("dict[str, Any]", value)
        if "bundle" in item and "kind" in item:
            yield item
        for inner in item.values():
            yield from _reviews_in(inner)
    elif isinstance(value, list):
        for inner in cast("list[Any]", value):
            yield from _reviews_in(inner)


def check_kinds(events: Iterable[Event]) -> dict[tuple[str, int], str]:
    """(file, check number) → kind (`quick`, `full`) of every check a writer result prepared."""
    kinds: dict[tuple[str, int], str] = {}
    for call in bash_commands(events):
        for review in _reviews_in(parse_json(call.result or "")):
            found = BUNDLE.search(str(review["bundle"]))
            if found:
                kinds[(found.group(1), int(found.group(2)))] = str(review["kind"])
    return kinds


def review_kind(call: AgentCall, kinds: Mapping[tuple[str, int], str]) -> str:
    """What a reviewer was asked to do: `hostile`, `quick`, `full`, or `other`."""
    if "hostile-reviewer.md" in call.prompt or "/hostile.md" in call.prompt:
        return "hostile"
    found = BUNDLE.search(call.prompt)
    if found:
        return kinds.get((found.group(1), int(found.group(2))), "check")
    return "other"


def all_text(events: Iterable[Event]) -> str:
    return "\n".join(json.dumps(event, ensure_ascii=False) for event in events)


# ------------------------------------------------------------------ cost


@dataclass
class Usage:
    """Tokens of one or more requests."""

    input_tokens: int = 0
    cache_read: int = 0
    cache_write_5m: int = 0
    cache_write_1h: int = 0
    output_tokens: int = 0

    @property
    def total_input(self) -> int:
        return self.input_tokens + self.cache_read + self.cache_write_5m + self.cache_write_1h

    def add(self, usage: Mapping[str, Any]) -> None:
        written = int(usage.get("cache_creation_input_tokens") or 0)
        one_hour = int(as_dict(usage.get("cache_creation")).get("ephemeral_1h_input_tokens") or 0)
        self.input_tokens += int(usage.get("input_tokens") or 0)
        self.cache_read += int(usage.get("cache_read_input_tokens") or 0)
        self.cache_write_1h += one_hour
        self.cache_write_5m += written - one_hour
        self.output_tokens += int(usage.get("output_tokens") or 0)

    def cost(self, model: str | None) -> float:
        family = next((name for name in PRICES if model and name in model), "opus")
        price = PRICES[family]
        tokens = (self.input_tokens, self.cache_write_5m, self.cache_write_1h, self.cache_read, self.output_tokens)
        return sum(count * rate for count, rate in zip(tokens, price)) / 1e6

    def as_json(self) -> dict[str, int]:
        return {
            "input_tokens": self.total_input,
            "uncached_input": self.input_tokens,
            "cache_read": self.cache_read,
            "cache_write": self.cache_write_5m + self.cache_write_1h,
            "output_tokens": self.output_tokens,
        }


def _when(stamp: str) -> datetime:
    return datetime.fromisoformat(stamp.replace("Z", "+00:00"))


@dataclass
class Transcript:
    """A subagent's transcript (`agent-*.jsonl`): its prompt, model, tools and tokens."""

    path: Path | None = None
    prompt: str = ""
    model: str | None = None
    requests: int = 0
    usage: Usage = field(default_factory=Usage)
    tools: list[str] = field(default_factory=lambda: cast("list[str]", []))
    first: str | None = None
    last: str | None = None

    @property
    def seconds(self) -> float:
        if not self.first or not self.last:
            return 0.0
        return round((_when(self.last) - _when(self.first)).total_seconds(), 1)

    @property
    def cost(self) -> float:
        return round(self.usage.cost(self.model), 4)

    def as_json(self) -> dict[str, Any]:
        return {
            "model": self.model,
            "requests": self.requests,
            **self.usage.as_json(),
            "seconds": self.seconds,
            "cost_usd": self.cost,
            "tools": self.tools,
        }


def read_transcript(lines: Iterable[str], path: Path | None = None) -> Transcript:
    """A transcript's totals. A response written as several lines (one per content block) is
    counted once, with the largest output count among them."""
    transcript = Transcript(path)
    responses: dict[str, Mapping[str, Any]] = {}
    for line in lines:
        record = as_dict(parse_json(line))
        stamp = record.get("timestamp")
        if isinstance(stamp, str):
            transcript.first = transcript.first or stamp
            transcript.last = stamp
        message = as_dict(record.get("message"))
        if record.get("type") == "user" and not transcript.prompt:
            transcript.prompt = as_text(message.get("content"))
        if record.get("type") != "assistant":
            continue
        transcript.model = str(message.get("model") or transcript.model or "") or None
        transcript.tools += [
            str(block.get("name"))
            for block in map(as_dict, as_list(message.get("content")))
            if block.get("type") == "tool_use"
        ]
        usage = as_dict(message.get("usage"))
        key = str(message.get("id") or len(responses))
        if usage and int(usage.get("output_tokens") or 0) >= int(responses.get(key, {}).get("output_tokens") or 0):
            responses[key] = usage
    for usage in responses.values():
        transcript.usage.add(usage)
    transcript.requests = len(responses)
    return transcript


def transcript_paths(config_dir: Path, session_id: str) -> list[Path]:
    """The subagent transcripts of a session: `<config>/projects/<project>/<session>/subagents/`."""
    return sorted((config_dir / "projects").glob(f"*/{session_id}/subagents/agent-*.jsonl"))


def session_transcripts(config_dir: Path, session_id: str) -> list[Transcript]:
    out: list[Transcript] = []
    for path in transcript_paths(config_dir, session_id):
        with path.open(encoding="utf-8") as lines:
            out.append(read_transcript(lines, path))
    return out


def match_transcripts(calls: Sequence[AgentCall], transcripts: Sequence[Transcript]) -> dict[str, Transcript]:
    """Agent call → its transcript, by the prompt the transcript starts with (or holds)."""
    left = list(transcripts)
    out: dict[str, Transcript] = {}
    for call in calls:
        prompt = call.prompt.strip()
        found = next((t for t in left if t.prompt.strip() == prompt), None)
        found = found or next((t for t in left if prompt and prompt in t.prompt), None)
        if found is not None:
            left.remove(found)
            out[call.tool_use_id] = found
    return out


@dataclass
class SessionCost:
    """The main session's totals over its `result` events (one per turn). `cost_usd` is the
    largest `total_cost_usd` reported, which Claude Code keeps for the whole session."""

    turns: int = 0
    cost_usd: float = 0.0
    duration_ms: int = 0
    usage: Usage = field(default_factory=Usage)
    errors: list[str] = field(default_factory=lambda: cast("list[str]", []))
    denials: list[dict[str, Any]] = field(default_factory=lambda: cast("list[dict[str, Any]]", []))

    def as_json(self) -> dict[str, Any]:
        return {
            "turns": self.turns,
            "cost_usd": round(self.cost_usd, 4),
            "duration_ms": self.duration_ms,
            **self.usage.as_json(),
            "errors": self.errors,
            "permission_denials": self.denials,
        }


def session_cost(events: Iterable[Event]) -> SessionCost:
    cost = SessionCost()
    for result in result_events(events):
        cost.turns += 1
        cost.cost_usd = max(cost.cost_usd, float(result.get("total_cost_usd") or 0))
        cost.duration_ms += int(result.get("duration_ms") or 0)
        cost.usage.add(as_dict(result.get("usage")))
        if result.get("is_error"):
            cost.errors.append(str(result.get("result") or result.get("subtype")))
        cost.denials += [as_dict(denial) for denial in as_list(result.get("permission_denials"))]
    return cost


# ------------------------------------------------------------------ the plugin's own checks


HOOK_PROBLEMS = ("inactive", "persona", "not found")  # "idea plugin inactive: python3 3.9 or later not found"


def hook_problem(hook: HookRun) -> bool:
    """The hook's message reports a problem, not the usual status line ("idea: 1 active, ...")."""
    return any(word in hook.system_message.lower() for word in HOOK_PROBLEMS)


SIGN_IN_WORDS = ("logged in", "login", "signed in", "sign in", "log in")


def not_signed_in(result: Mapping[str, Any]) -> bool:
    """A result that says the session has no credentials."""
    if result.get("api_error") == "no_credential":
        return True
    text = str(result.get("result", "")).lower()
    return bool(result.get("is_error")) and any(word in text for word in SIGN_IN_WORDS)


def _plugin_checks(init: Mapping[str, Any], version: str, plugin_dir: Path) -> list[Check]:
    entry = plugin_entry(init) or {}
    agents = [str(agent) for agent in as_list(init.get("agents"))]
    skills = [str(skill) for skill in as_list(init.get("skills"))]
    loaded_from = Path(str(entry.get("path", ""))).resolve() if entry else None
    return [
        Check("the plugin `idea` loads", bool(entry), f"source {entry.get('source')}" if entry else "not in `plugins`"),
        Check(
            f"its version is {version}",
            entry.get("version") == version,
            f"init says {entry.get('version')}",
        ),
        Check("it loads from the plugin folder", loaded_from == plugin_dir.resolve(), str(loaded_from)),
        Check(f"the skill {SKILL} is loaded", SKILL in skills),
        Check(f"the agent {CHECK_AGENT} is loaded", CHECK_AGENT in agents),
        Check(f"the agent {HOSTILE_AGENT} is loaded", HOSTILE_AGENT in agents),
    ]


def _hook_checks(events: Sequence[Event], plugin_dir: Path) -> list[Check]:
    runs = hook_runs(events)
    hook = runs[0] if runs else None
    prefix = writer_prefix(hook.context) if hook else None
    writer = str(plugin_dir.resolve() / "bin" / "idea")
    return [
        Check(
            "the SessionStart hook succeeds",
            hook is not None and hook.outcome == "success" and hook.exit_code == 0,
            f"outcome {hook.outcome}, exit {hook.exit_code}" if hook else "no hook_response event",
        ),
        Check("its context gives the writer's command prefix", bool(prefix), prefix or ""),
        Check("the prefix runs this plugin's writer", bool(prefix) and writer in (prefix or "")),
        Check("the prefix has no --persona", bool(prefix) and "--persona" not in (prefix or "")),
        Check(
            "the hook reports no problem with the plugin",
            hook is not None and not hook_problem(hook),
            hook.system_message if hook else "",
        ),
    ]


def load_checks(events: Sequence[Event], version: str, plugin_dir: Path = PLUGIN_DIR) -> list[Check]:
    """What every session with the plugin shows before its first model call: the plugin, its
    version, skill and agents in the `init` event, and the SessionStart hook's prefix."""
    init = init_event(events)
    if init is None:
        return [Check("Claude Code reports an init event", passed=False, detail="no system/init event")]
    return [
        Check("Claude Code reports an init event", passed=True),
        *_plugin_checks(init, version, plugin_dir),
        *_hook_checks(events, plugin_dir),
    ]


# ------------------------------------------------------------------ signing in


def auth_status(config_dir: Path, env: Mapping[str, str] | None = None) -> dict[str, Any]:
    """`claude auth status` for a configuration folder, as JSON (empty when it cannot be read)."""
    done = subprocess.run(
        ["claude", "auth", "status"],
        capture_output=True,
        text=True,
        check=False,
        env=session_env(config_dir, env),
        timeout=120,
    )
    return as_dict(parse_json(done.stdout))


def is_signed_in(status: Mapping[str, Any]) -> bool:
    return status.get("loggedIn") is True
