"""The end-to-end harness (e2e/harness.py): reading events and transcripts, summing tokens and
cost, following a conversation's turns, and the load checks, on synthetic events. No test here
runs Claude Code; e2e/load_check.py does, in its own CI job."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from e2e import harness
from tests.helpers import PLUGIN

PREFIX = (
    f"python3 {PLUGIN.resolve() / 'bin' / 'idea'} --dir /work/repo/.ideas --state /work/config/plugins/data/idea-inline "
    "--default-budget 1000 --session 0f26eeb3"
)
CONTEXT = (
    "The idea plugin keeps the reasoning behind decisions in idea files (use the idea skill).\n"
    "Run every idea command with this prefix, and never edit an idea file directly:\n"
    f"{PREFIX}\n"
    "Settings: creation=suggest, summaries=true. Checks: check_model=sonnet, auto_check=true."
)


def hook_event(context: str = CONTEXT, *, outcome: str = "success", message: str | None = None) -> dict[str, Any]:
    output: dict[str, Any] = {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": context}}
    if message:
        output["systemMessage"] = message
    return {
        "type": "system",
        "subtype": "hook_response",
        "hook_name": "SessionStart:startup",
        "hook_event": "SessionStart",
        "stdout": json.dumps(output) + "\n",
        "exit_code": 0,
        "outcome": outcome,
    }


def init_event(
    version: str = "0.4.0", agents: tuple[str, ...] = (harness.CHECK_AGENT, harness.HOSTILE_AGENT)
) -> dict[str, Any]:
    return {
        "type": "system",
        "subtype": "init",
        "session_id": "0f26eeb3",
        "model": "claude-opus-5-6",
        "agents": ["general-purpose", *agents],
        "skills": ["dataviz", harness.SKILL],
        "plugins": [
            {"name": "idea", "path": str(PLUGIN), "source": "idea@inline", "version": version},
            {"name": "cc-plugin-telemetry", "path": "builtin"},
        ],
    }


NOT_LOGGED_IN = {
    "type": "result",
    "is_error": True,
    "api_error": "no_credential",
    "result": "Not logged in · Please run /login",
    "total_cost_usd": 0,
    "usage": {"input_tokens": 0, "output_tokens": 0},
    "duration_ms": 138,
}


def tool_use(call_id: str, name: str, tool_input: dict[str, Any], parent: str | None = None) -> dict[str, Any]:
    return {
        "type": "assistant",
        "parent_tool_use_id": parent,
        "message": {"content": [{"type": "tool_use", "id": call_id, "name": name, "input": tool_input}]},
    }


def tool_result(call_id: str, content: Any, *, is_error: bool = False) -> dict[str, Any]:
    block = {"type": "tool_result", "tool_use_id": call_id, "content": content, "is_error": is_error}
    return {"type": "user", "message": {"content": [block]}}


def bash(call_id: str, command: str, result: Any) -> list[dict[str, Any]]:
    return [tool_use(call_id, "Bash", {"command": command}), tool_result(call_id, json.dumps(result))]


QUICK_PROMPT = (
    "You are a fresh reviewer. Read only the files named here.\n"
    "1. Read the persona file first and follow it: /work/repo/.ideas/.review/reviewer/check-reviewer.md.\n"
    "3. Review the bundle: /work/repo/.ideas/.review/IDEA-001/bundle-3.md."
)
HOSTILE_PROMPT = "You are a fresh hostile reviewer.\n1. Read the persona file first: /work/repo/.ideas/.review/reviewer/hostile-reviewer.md."

SESSION: list[dict[str, Any]] = [
    hook_event(),
    init_event(),
    *bash(
        "b1",
        f"{PREFIX} record IDEA-001 <<'EOF'\n**I-new1 — x**\nEOF",
        {"ok": True, "review": {"check": 3, "kind": "quick", "bundle": ".ideas/.review/IDEA-001/bundle-3.md"}},
    ),
    tool_use(
        "a1",
        "Agent",
        {"subagent_type": harness.CHECK_AGENT, "model": "sonnet", "run_in_background": True, "prompt": QUICK_PROMPT},
    ),
    tool_use("r1", "Read", {"file_path": "/work/repo/.ideas/.review/IDEA-001/bundle-3.md"}, parent="a1"),
    tool_result("a1", [{"type": "text", "text": "Async agent launched."}]),
    tool_use("a2", "Task", {"subagent_type": harness.HOSTILE_AGENT, "prompt": HOSTILE_PROMPT}),
    tool_result("a2", "No flaws."),
    tool_use("a3", "Agent", {"subagent_type": "idea:nope", "prompt": "Say hello."}),
    tool_result("a3", "Agent type 'idea:nope' not found.", is_error=True),
    *bash("b2", f"{PREFIX} undo IMPORT-001", {"ok": True}),
    *bash("b3", f"{PREFIX} undo IMPORT-001 --approved-by Devon", {"ok": True, "applied": True}),
    {
        "type": "result",
        "is_error": False,
        "result": "Done.",
        "total_cost_usd": 0.12,
        "duration_ms": 4000,
        "usage": {"input_tokens": 10, "cache_read_input_tokens": 100, "output_tokens": 5},
        "permission_denials": [],
    },
    {
        "type": "result",
        "is_error": False,
        "total_cost_usd": 0.30,
        "duration_ms": 2500,
        "usage": {"input_tokens": 1, "cache_creation_input_tokens": 50, "output_tokens": 7},
        "permission_denials": [{"tool_name": "Bash", "tool_input": {"command": "ls"}}],
    },
]


class EventTest(unittest.TestCase):
    def test_text(self):
        self.assertEqual(harness.as_text("plain"), "plain")
        self.assertEqual(harness.as_text([{"type": "text", "text": "a"}, {"type": "image"}, {"text": "b"}]), "a\nb")
        self.assertEqual(harness.as_text(None), "")
        self.assertIsNone(harness.parse_json("not json"))

    def test_decode_line(self):
        self.assertIsNone(harness.decode_line('{"type": "stream_event", "event": {}}'))
        self.assertEqual(harness.decode_line('{"type": "result"}\n'), {"type": "result"})
        self.assertEqual(harness.decode_line("Warning: x\n"), {"raw": "Warning: x"})

    def test_prefix(self):
        self.assertEqual(harness.writer_prefix(CONTEXT), PREFIX)
        self.assertIsNone(harness.writer_prefix("No ideas yet."))
        self.assertEqual(harness.prefix_option(PREFIX, "--state"), "/work/config/plugins/data/idea-inline")
        self.assertEqual(harness.prefix_option(PREFIX, "--session"), "0f26eeb3")
        self.assertIsNone(harness.prefix_option(PREFIX, "--persona"))

    def test_hook_runs(self):
        (run,) = harness.hook_runs([hook_event(message="careful"), {"type": "system", "subtype": "init"}])
        self.assertEqual((run.name, run.outcome, run.exit_code), ("SessionStart:startup", "success", 0))
        self.assertEqual(run.context, CONTEXT)
        self.assertEqual(run.system_message, "careful")
        self.assertEqual(harness.hook_runs([hook_event()], "UserPromptSubmit"), [])

    def test_tool_calls(self):
        calls = harness.tool_calls(SESSION)
        self.assertEqual([c.tool_use_id for c in calls], ["b1", "a1", "r1", "a2", "a3", "b2", "b3"])
        read = next(c for c in calls if c.name == "Read")
        self.assertEqual(read.parent, "a1")
        self.assertIsNone(read.result)

    def test_agent_calls(self):
        quick, hostile, unknown = harness.agent_calls(SESSION)
        self.assertEqual((quick.subagent_type, quick.model, quick.background), (harness.CHECK_AGENT, "sonnet", True))
        self.assertEqual(quick.result, "Async agent launched.")
        self.assertEqual(
            (hostile.subagent_type, hostile.model, hostile.background), (harness.HOSTILE_AGENT, None, False)
        )
        self.assertTrue(unknown.is_error)
        self.assertEqual(unknown.result, "Agent type 'idea:nope' not found.")

    def test_writer_calls(self):
        undos = harness.writer_calls(SESSION, "undo")
        self.assertEqual([c.tool_use_id for c in undos], ["b2", "b3"])
        self.assertEqual([c.tool_use_id for c in harness.writer_calls(SESSION, "record")], ["b1"])
        self.assertEqual(harness.writer_calls(SESSION, "merge"), [])

    def test_a_command_on_several_lines(self):
        command = "python3 /p/bin/idea --dir /r/.ideas \\\n  --state /s \\\n  merge IMPORT-001 --approved-by Devon"
        use = {"type": "tool_use", "id": "b9", "name": "Bash", "input": {"command": command}}
        calls = harness.writer_calls([{"type": "assistant", "message": {"content": [use]}}], "merge")
        self.assertEqual(
            [" ".join(call.command.split()).split(" --state /s ")[1] for call in calls],
            ["merge IMPORT-001 --approved-by Devon"],
        )

    def test_review_kinds(self):
        kinds = harness.check_kinds(SESSION)
        self.assertEqual(kinds, {("IDEA-001", 3): "quick"})
        quick, hostile, unknown = harness.agent_calls(SESSION)
        self.assertEqual(harness.review_kind(quick, kinds), "quick")
        self.assertEqual(harness.review_kind(hostile, kinds), "hostile")
        self.assertEqual(harness.review_kind(unknown, kinds), "other")
        self.assertEqual(harness.review_kind(quick, {}), "check")

    def test_session_cost(self):
        cost = harness.session_cost(SESSION)
        self.assertEqual(cost.turns, 2)
        self.assertEqual(cost.cost_usd, 0.30)  # the largest: Claude Code keeps the session's total
        self.assertEqual(cost.duration_ms, 6500)
        self.assertEqual(cost.usage.total_input, 161)
        self.assertEqual(cost.usage.output_tokens, 12)
        self.assertEqual(cost.errors, [])
        self.assertEqual(cost.denials, [{"tool_name": "Bash", "tool_input": {"command": "ls"}}])
        self.assertEqual(harness.session_cost([NOT_LOGGED_IN]).errors, ["Not logged in · Please run /login"])


def transcript_lines() -> list[str]:
    """A subagent transcript: its prompt, one response written as two lines (one per content
    block, the second with the final output count), and a second response."""
    usage = {
        "input_tokens": 3,
        "cache_read_input_tokens": 0,
        "cache_creation_input_tokens": 10_000,
        "cache_creation": {"ephemeral_1h_input_tokens": 4_000},
        "output_tokens": 1,
    }
    records: list[dict[str, Any]] = [
        {"type": "user", "timestamp": "2026-12-21T10:00:00.000Z", "message": {"role": "user", "content": QUICK_PROMPT}},
        {
            "type": "assistant",
            "timestamp": "2026-12-21T10:00:02.000Z",
            "message": {
                "id": "msg_1",
                "model": "claude-sonnet-5-5",
                "usage": usage,
                "content": [{"type": "text", "text": "Reading."}],
            },
        },
        {
            "type": "assistant",
            "timestamp": "2026-12-21T10:00:03.000Z",
            "message": {
                "id": "msg_1",
                "model": "claude-sonnet-5-5",
                "usage": {**usage, "output_tokens": 200},
                "content": [{"type": "tool_use", "name": "Read", "input": {}}],
            },
        },
        {"type": "user", "timestamp": "2026-12-21T10:00:04.000Z", "message": {"content": [{"type": "tool_result"}]}},
        {
            "type": "assistant",
            "timestamp": "2026-12-21T10:00:12.500Z",
            "message": {
                "id": "msg_2",
                "model": "claude-sonnet-5-5",
                "usage": {"input_tokens": 2, "cache_read_input_tokens": 10_000, "output_tokens": 300},
                "content": [{"type": "text", "text": "No findings."}],
            },
        },
    ]
    return [json.dumps(record) for record in records]


class TranscriptTest(unittest.TestCase):
    def test_read(self):
        transcript = harness.read_transcript(transcript_lines())
        self.assertEqual(transcript.prompt, QUICK_PROMPT)
        self.assertEqual(transcript.model, "claude-sonnet-5-5")
        self.assertEqual(transcript.requests, 2)
        self.assertEqual(transcript.tools, ["Read"])
        usage = transcript.usage
        self.assertEqual(
            (usage.input_tokens, usage.cache_read, usage.cache_write_5m, usage.cache_write_1h),
            (5, 10_000, 6_000, 4_000),
        )
        self.assertEqual(usage.output_tokens, 500)
        self.assertEqual(usage.total_input, 20_005)
        self.assertEqual(transcript.seconds, 12.5)
        # Sonnet: 5 x $2 + 6,000 x $2.50 + 4,000 x $4 + 10,000 x $0.10 + 500 x $10, per million
        self.assertAlmostEqual(
            transcript.cost, (5 * 2 + 6_000 * 2.5 + 4_000 * 4 + 10_000 * 0.1 + 500 * 10) / 1e6, places=4
        )
        self.assertEqual(transcript.as_json()["input_tokens"], 20_005)

    def test_prices_by_family(self):
        usage = harness.Usage(input_tokens=1_000_000, output_tokens=1_000_000)
        self.assertEqual(usage.cost("claude-opus-5-5"), 24)
        self.assertEqual(usage.cost("claude-sonnet-5-5"), 12)
        self.assertEqual(usage.cost("claude-haiku-5-5"), 0.6)
        self.assertEqual(usage.cost(None), 24)  # unknown: priced as Opus, the dearest

    def test_empty(self):
        transcript = harness.read_transcript([])
        self.assertEqual(
            (transcript.requests, transcript.seconds, transcript.cost, transcript.model), (0, 0.0, 0, None)
        )

    def test_session_transcripts_and_matching(self):
        config = Path(tempfile.mkdtemp(prefix="idea-e2e-test-"))
        self.addCleanup(shutil.rmtree, config, True)
        folder = config / "projects" / "-work-repo" / "0f26eeb3" / "subagents"
        folder.mkdir(parents=True)
        (folder / "agent-a.jsonl").write_text("\n".join(transcript_lines()) + "\n", encoding="utf-8")
        other = json.dumps({"type": "user", "message": {"content": [{"type": "text", "text": HOSTILE_PROMPT}]}})
        (folder / "agent-b.jsonl").write_text(other + "\n", encoding="utf-8")
        (config / "projects" / "-work-repo" / "another" / "subagents").mkdir(parents=True)
        found = harness.session_transcripts(config, "0f26eeb3")
        self.assertEqual([t.path.name if t.path else None for t in found], ["agent-a.jsonl", "agent-b.jsonl"])
        quick, hostile, unknown = harness.agent_calls(SESSION)
        matched = harness.match_transcripts([quick, hostile, unknown], found)
        self.assertEqual(set(matched), {"a1", "a2"})
        self.assertEqual(matched["a1"].model, "claude-sonnet-5-5")
        self.assertEqual(matched["a2"].prompt, HOSTILE_PROMPT)


class LoadChecksTest(unittest.TestCase):
    def failing(self, events: list[dict[str, Any]], version: str = "0.4.0") -> list[str]:
        return [check.name for check in harness.failed(harness.load_checks(events, version, PLUGIN))]

    def test_passes(self):
        checks = harness.load_checks([hook_event(), init_event(), NOT_LOGGED_IN], "0.4.0", PLUGIN)
        self.assertEqual(harness.failed(checks), [])
        self.assertGreaterEqual(len(checks), 12)

    def test_no_init(self):
        self.assertEqual(self.failing([hook_event()]), ["Claude Code reports an init event"])

    def test_wrong_version_and_missing_agent(self):
        failing = self.failing([hook_event(), init_event("0.3.0", agents=(harness.CHECK_AGENT,))])
        self.assertEqual(failing, ["its version is 0.4.0", f"the agent {harness.HOSTILE_AGENT} is loaded"])

    def test_hook(self):
        with_persona = CONTEXT.replace("--default-budget", "--persona /x/comprehension.md --default-budget")
        self.assertEqual(self.failing([hook_event(with_persona), init_event()]), ["the prefix has no --persona"])
        self.assertEqual(
            self.failing([hook_event(outcome="error", message="idea plugin inactive"), init_event()]),
            ["the SessionStart hook succeeds", "the hook reports no problem with the plugin"],
        )
        self.assertIn(
            "its context gives the writer's command prefix", self.failing([hook_event("No ideas."), init_event()])
        )
        self.assertIn("the SessionStart hook succeeds", self.failing([init_event()]))
        status = "idea: 1 active, 0 stalled, 0 changed outside the writer"
        self.assertEqual(self.failing([hook_event(message=status), init_event()]), [])

    def test_not_signed_in(self):
        self.assertTrue(harness.not_signed_in(NOT_LOGGED_IN))
        container = {
            "type": "result",
            "is_error": True,
            "result": "Claude Code is not signed in inside this container.",
        }
        self.assertTrue(harness.not_signed_in(container))
        self.assertFalse(harness.not_signed_in({"type": "result", "is_error": False, "result": "OK"}))
        self.assertFalse(harness.not_signed_in({"type": "result", "is_error": True, "result": "Overloaded"}))
        self.assertTrue(harness.is_signed_in({"loggedIn": True}))
        self.assertFalse(harness.is_signed_in({"loggedIn": False}))
        self.assertFalse(harness.is_signed_in({}))

    def test_check_line(self):
        self.assertEqual(harness.Check("a", passed=True).line(), "PASS  a")
        self.assertEqual(harness.Check("b", passed=False, detail="why").line(), "FAIL  b: why")
        target = harness.Check("c", passed=False, required=False)
        self.assertEqual(target.line(), "MISS  c")
        self.assertEqual(harness.failed([target]), [])


class TurnTrackerTest(unittest.TestCase):
    def test_a_turn(self):
        tracker = harness.TurnTracker()
        tracker.sent("Undo that import.")
        tracker.see({"type": "user", "message": {"content": "an earlier message"}})
        self.assertFalse(tracker.began)
        tracker.see({"type": "user", "message": {"role": "user", "content": "Undo that import."}})
        self.assertTrue(tracker.began)
        tracker.see({"type": "assistant", "message": {"content": []}})
        self.assertTrue(tracker.busy)
        tracker.see({"type": "system", "subtype": "task_started", "tool_use_id": "a1"})
        tracker.see({"type": "result"})
        self.assertTrue(tracker.replied)
        self.assertFalse(tracker.busy)
        self.assertEqual(tracker.running_tasks(), 1)
        self.assertFalse(tracker.settled(0))
        tracker.see({"type": "system", "subtype": "task_notification", "tool_use_id": "a1", "status": "completed"})
        tracker.last_event -= 1
        self.assertTrue(tracker.settled(0))
        self.assertFalse(tracker.settled(60))

    def test_result_before_the_turn_began(self):
        tracker = harness.TurnTracker()
        tracker.sent("Yes, merge it. Devon")
        tracker.see({"type": "result"})  # the end of a turn a finished check started
        self.assertFalse(tracker.replied)

    def test_background_tasks_changed(self):
        tracker = harness.TurnTracker()
        tracker.see({"type": "system", "subtype": "task_started", "tool_use_id": "a1"})
        tracker.see({"type": "system", "subtype": "background_tasks_changed", "tasks": []})
        self.assertEqual(tracker.running_tasks(), 0)

    def test_a_turn_that_a_finished_task_starts(self):
        """A task's end starts a turn of its own, with an `init` event; until its result the session is busy."""
        tracker = harness.TurnTracker()
        tracker.sent("Import it.")
        tracker.see({"type": "user", "message": {"content": "Import it."}})
        tracker.see({"type": "result"})
        tracker.see({"type": "system", "subtype": "init"})
        tracker.last_event -= 100
        self.assertFalse(tracker.settled(0))
        tracker.see({"type": "result"})
        tracker.last_event -= 100
        self.assertTrue(tracker.settled(0))


STAND_IN = """#!/usr/bin/env python3
# A stand-in for Claude Code: it answers each message, and the first also with a task that ends later.
import json, sys, time

def event(**fields):
    print(json.dumps(fields), flush=True)

for count, line in enumerate(sys.stdin):
    text = json.loads(line)["message"]["content"]
    event(type="system", subtype="init")
    event(type="user", message={"content": text})
    if count == 0:
        event(type="system", subtype="task_started", tool_use_id="check")
    event(type="result")
    if count == 0:
        time.sleep(1.2)
        event(type="system", subtype="task_notification", tool_use_id="check")
        event(type="system", subtype="init")
        event(type="result", result="the check ended")
    if text == "Stop.":
        sys.exit(0)
"""


class DriveTest(unittest.TestCase):
    """A conversation, with a stand-in for Claude Code."""

    def drive(self, *turns: harness.Turn) -> harness.SessionRun:
        base = Path(tempfile.mkdtemp(prefix="idea-e2e-test-"))
        self.addCleanup(shutil.rmtree, base, True)
        stand_in = base / "claude"
        stand_in.write_text(STAND_IN, encoding="utf-8")
        stand_in.chmod(0o755)
        options = harness.SessionOptions(timeout=30, idle=0.1)
        with mock.patch.dict("os.environ", {"PATH": f"{base}:{os.environ['PATH']}"}):
            return harness.drive(base, base / "config", turns, options, base / "events.jsonl")

    def test_a_message_waits_for_the_background_tasks(self):
        run = self.drive(harness.Turn("Import it."), harness.Turn("Merge it.", after_reply=0.1))
        before = harness.events_before(run.records, "Merge it.")
        self.assertEqual([event.get("result") for event in harness.result_events(before)], [None, "the check ended"])
        self.assertEqual(run.exit_code, 0)

    def test_a_message_that_is_sent_only_if_needed(self):
        turns = [harness.Turn(f"Turn {n}", after_reply=0.1, only_if=lambda n=n: n == 2) for n in (1, 2, 3)]
        run = self.drive(harness.Turn("Import it."), *turns)
        self.assertEqual([record["sent"] for record in run.records if "sent" in record], ["Import it.", "Turn 2"])
        self.assertEqual([r["not_needed"] for r in run.records if "not_needed" in r], ["Turn 1", "Turn 3"])

    def test_a_session_that_ends_early(self):
        run = self.drive(harness.Turn("Stop."), harness.Turn("Merge it.", after_reply=0.1))
        self.assertEqual([record["unsent"] for record in run.records if "unsent" in record], ["Merge it."])


class CommandTest(unittest.TestCase):
    def test_one_prompt(self):
        options = harness.SessionOptions(model="sonnet", max_budget_usd=2.0)
        command = harness.claude_command(options, "Say OK.")
        self.assertEqual(command[:3], ["claude", "-p", "Say OK."])
        self.assertNotIn("--input-format", command)
        for flag in ("--verbose", "--include-hook-events"):
            self.assertIn(flag, command)
        self.assertEqual(command[command.index("--plugin-dir") + 1], str(harness.PLUGIN_DIR))
        self.assertEqual(command[command.index("--model") + 1], "sonnet")
        self.assertEqual(command[command.index("--max-budget-usd") + 1], "2")
        self.assertEqual(command[command.index("--allowedTools") + 1 :], list(harness.ALLOWED_TOOLS))

    def test_conversation(self):
        command = harness.claude_command(harness.SessionOptions(), None)
        self.assertEqual(command[command.index("--input-format") + 1], "stream-json")
        self.assertIn("--replay-user-messages", command)
        self.assertNotIn("--model", command)
        self.assertNotIn("--max-budget-usd", command)

    def test_env(self):
        host = {
            "PATH": "/usr/bin",
            "CLAUDECODE": "1",
            "CLAUDE_CODE_ENTRYPOINT": "remote",
            "CLAUDE_PLUGIN_OPTION_CHECK_MODEL": "haiku",
            "CLAUDE_CODE_OAUTH_TOKEN": "token",
            "ANTHROPIC_API_KEY": "key",
        }
        with mock.patch.dict("os.environ", host, clear=True):
            env = harness.session_env(Path("/cfg"), {"CLAUDE_PLUGIN_OPTION_CHECK_MODEL": "opus"})
            bare = harness.session_env(Path("/cfg"), credentials=False)
        self.assertEqual(
            env,
            {
                "PATH": "/usr/bin",
                "CLAUDE_CODE_OAUTH_TOKEN": "token",
                "ANTHROPIC_API_KEY": "key",
                "CLAUDE_CONFIG_DIR": "/cfg",
                "CLAUDE_PLUGIN_OPTION_CHECK_MODEL": "opus",
            },
        )
        self.assertEqual(bare, {"PATH": "/usr/bin", "CLAUDE_CONFIG_DIR": "/cfg"})


class ScratchTest(unittest.TestCase):
    def test_scratch_and_writer(self):
        base = Path(tempfile.mkdtemp(prefix="idea-e2e-test-"))
        self.addCleanup(shutil.rmtree, base, True)
        scratch = harness.make_scratch(base / "s")
        self.assertTrue(scratch.config.is_dir())
        self.assertEqual(scratch.git("log", "--format=%s").split(), ["Start"])
        writer = harness.Writer(scratch.ideas, base / "state")
        self.assertEqual(writer.run("open", "--title", "T", "--problem", "P")["id"], "IDEA-001")
        with self.assertRaises(harness.WriterError):
            writer.run("undo", "IMPORT-001")
        scratch.commit("IDEA-001")
        self.assertIn(".ideas/IDEA-001.md", scratch.git("ls-files"))

    def test_events_of_and_version(self):
        records = [{"t": 0.0, "sent": "hi"}, {"t": 0.1, "ev": {"type": "result"}}, {"t": 0.2, "exit": 1}]
        self.assertEqual(harness.events_of(records), [{"type": "result"}])
        self.assertEqual(
            harness.manifest_version(), json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text())["version"]
        )


if __name__ == "__main__":
    unittest.main()
