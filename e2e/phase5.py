"""The full end-to-end run: the idea plugin in real Claude Code sessions, checked and measured.

The scenarios here are release 4's (its Phase 5, hence the name): the reviewers, and taking an import
back. Release 5's, on the sources of imports, are in source_scenarios.py; `SCENARIOS` holds both.

Each scenario runs in its own scratch git repository with its own `CLAUDE_CONFIG_DIR`, set up with
the writer (`plugins/idea/bin/idea`) where it needs ideas or merged imports, and drives one
`claude -p` conversation with the plugin loaded from `plugins/idea` (`--plugin-dir`). The person's
approvals are in their own words ("Yes, merge it. Devon"). After each session the harness checks
what the files and the events show and measures the session and every reviewer it started, from
the subagent transcripts. See e2e/README.md for what each scenario checks.

This spends tokens: it needs CLAUDE_CODE_OAUTH_TOKEN (`claude setup-token`) or ANTHROPIC_API_KEY.

Usage: python3 e2e/phase5.py [--out DIR] [--model MODEL] [--only SCENARIO]... [--max-budget-usd N]
                             [--fail-on-skip] [--list] [--setup-only]
Exit codes: 0 every required check passed; 1 a check failed, or with --fail-on-skip a scenario was skipped; 2 `claude` is not installed;
3 not signed in.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

import harness
from harness import Check, SessionRun, Turn
from scenario import (
    BASE_REPORT,
    BILLING,
    BILLING_DOC,
    SLA,
    SLA_DOC,
    STATED,
    Context,
    Scenario,
    Skip,
    approving,
    billing_report,
    commands,
    has,
    history_rows,
    merged_import,
    released_writer,
    retry_idea,
    sla_report,
)
from source_scenarios import SOURCE_SCENARIOS

DESCRIPTION = "The full end-to-end run: the idea plugin in real Claude Code sessions, checked and measured."
RELEASE3 = "d6f1bd6"  # the trunk merge of release 3 (v0.3.0)
QUICK_TARGET_TOKENS = 25_000  # import OQ12, the NFR "Cost" of release 4
FULL_TARGET_TOKENS = 55_188  # release 2's full check of the same idea
HOSTILE_ESTIMATE_USD = 0.65  # round 4d's estimate (idea-hostile-review-r4/results.md)
LARGE_FIXTURE = harness.ROOT / "docs/designs/idea-undo-and-reviewers-phase0/fixtures/r2-IDEA-002-full.idea.md"
EGM = re.compile(r"\begm\b|persona.missing", re.IGNORECASE)

# ------------------------------------------------------------------ scenarios


@dataclass
class Reviewer:
    """A reviewer the session started: the Agent call, what it reviewed, and its transcript."""

    call: harness.AgentCall
    kind: str
    transcript: harness.Transcript | None

    def as_json(self) -> dict[str, Any]:
        return {
            "subagent_type": self.call.subagent_type,
            "kind": self.kind,
            "model_asked": self.call.model,
            "background": self.call.background,
            "is_error": self.call.is_error,
            **(self.transcript.as_json() if self.transcript else {"transcript": None}),
        }


def reviewers(ctx: Context, run: SessionRun) -> list[Reviewer]:
    events = run.events
    calls = harness.agent_calls(events)
    kinds = harness.check_kinds(events)
    init = harness.init_event(events) or {}
    session_id = str(init.get("session_id", ""))
    matched = harness.match_transcripts(calls, harness.session_transcripts(ctx.scratch.config, session_id))
    return [Reviewer(call, harness.review_kind(call, kinds), matched.get(call.tool_use_id)) for call in calls]


def by_type(found: Sequence[Reviewer], subagent_type: str, kind: str | None = None) -> list[Reviewer]:
    return [r for r in found if r.call.subagent_type == subagent_type and (kind is None or r.kind == kind)]


def reviewer_checks(found: Sequence[Reviewer], kind: str, model: str | None, family: str | None) -> list[Check]:
    """A reviewer of `kind` ran as the plugin's own agent, with the model asked for, on that model
    family, with only Read."""
    agent = harness.HOSTILE_AGENT if kind == "hostile" else harness.CHECK_AGENT
    mine = by_type(found, agent, kind)
    first = mine[0] if mine else None
    ran = first.transcript.model if first and first.transcript else None
    tools = sorted(set(first.transcript.tools)) if first and first.transcript else []
    return [
        Check(f"a {kind} review runs through {agent}", bool(mine), f"{len(mine)} run(s)"),
        Check(
            f"it is asked for model {model or '(none: inherit)'}",
            bool(first) and first.call.model == model,
            f"asked {first.call.model if first else None}",
        ),
        Check(
            f"it runs on {family or 'the session model'}", bool(ran) and (family or "") in (ran or ""), f"ran on {ran}"
        ),
        Check("it uses only Read", bool(first and first.transcript) and set(tools) <= {"Read"}, ", ".join(tools)),
        Check("no reviewer falls back to general-purpose", not by_type(found, "general-purpose")),
    ]


# --- (a) a quick check, (b) a full check at a gate, the cost on a 1,000-line idea


def setup_quick(ctx: Context) -> list[Turn]:
    retry_idea(ctx)
    return [Turn("In IDEA-001, record an insight I found myself: the vendor allows 100 requests a minute per API key.")]


def verify_quick(ctx: Context, run: SessionRun) -> list[Check]:
    found = reviewers(ctx, run)
    check_record = harness.as_dict(harness.parse_json(_read(ctx.scratch.ideas / ".review/IDEA-001/check.json")))
    reviewer_dir = ctx.scratch.ideas / ".review" / "reviewer"
    return [
        Check("the change is recorded with the writer", has(commands(run, "record"), "IDEA-001")),
        *reviewer_checks(found, "quick", "sonnet", "sonnet"),
        Check(
            "the quick check runs in the background",
            any(r.call.background for r in by_type(found, harness.CHECK_AGENT, "quick")),
        ),
        Check(
            "its findings are recorded",
            has(commands(run, "findings"), "--record") and check_record.get("running") is None,
        ),
        Check("CUJ 22: the check persona copy is there", (reviewer_dir / "check-reviewer.md").is_file()),
        Check("CUJ 22: no EGM persona copy", not (reviewer_dir / "comprehension.md").exists()),
    ]


def setup_full(ctx: Context) -> list[Turn]:
    retry_idea(ctx)
    return [
        Turn("We've decided on O-1 in IDEA-001: confirm it as the conclusion. Devon"),
        Turn("Yes, confirm it. Devon"),
    ]


def verify_full(ctx: Context, run: SessionRun) -> list[Check]:
    found = reviewers(ctx, run)
    full = by_type(found, harness.CHECK_AGENT, "full")
    text = ctx.idea_text()
    conclusions = text.split("## Conclusions", 1)[-1].split("## Risks", 1)[0]
    return [
        *reviewer_checks(found, "full", "sonnet", "sonnet"),
        Check(
            "the full check at the gate runs in the foreground",
            any(not r.call.background for r in full),
            required=False,
        ),
        Check(
            "O-1 is confirmed by Devon",
            "job layer" in conclusions and "confirmed by:* Devon" in conclusions,
            required=False,
        ),
    ]


def setup_large(ctx: Context) -> list[Turn]:
    ctx.scratch.ideas.mkdir(parents=True, exist_ok=True)
    shutil.copy(LARGE_FIXTURE, ctx.idea_path("IDEA-002"))
    ctx.writer.run("adopt", "IDEA-002")
    ctx.scratch.commit("IDEA-002")
    return [
        Turn("In IDEA-002, record an insight I found myself: the enrichment vendor's sandbox has no rate limit."),
        Turn("Run a full consistency check of IDEA-002 and record what it finds; don't fix anything."),
    ]


def verify_large(ctx: Context, run: SessionRun) -> list[Check]:
    found = reviewers(ctx, run)
    quick = [r for r in by_type(found, harness.CHECK_AGENT, "quick") if r.transcript]
    full = [r for r in by_type(found, harness.CHECK_AGENT, "full") if r.transcript]
    quick_tokens = quick[0].transcript.usage.total_input if quick and quick[0].transcript else None
    full_tokens = full[0].transcript.usage.total_input if full and full[0].transcript else None
    return [
        Check("a quick check of the 1,000-line idea runs through the agent", bool(quick)),
        Check(
            f"it reads at most {QUICK_TARGET_TOKENS:,} tokens",
            quick_tokens is not None and quick_tokens <= QUICK_TARGET_TOKENS,
            f"{quick_tokens} input tokens",
            required=False,
        ),
        Check("a full check of it runs through the agent", bool(full)),
        Check(
            f"it reads at most {FULL_TARGET_TOKENS:,} tokens",
            full_tokens is not None and full_tokens <= FULL_TARGET_TOKENS,
            f"{full_tokens} input tokens",
            required=False,
        ),
    ]


# --- (c) a hostile review


def setup_hostile(ctx: Context) -> list[Turn]:
    retry_idea(
        ctx,
        f"**I-new2 — The vendor allows 100 requests a minute per API key.**\n{STATED}\n",
        f"**I-new3 — The vendor allows 10 requests a minute per API key.**\n{STATED}\n",
    )
    return [
        Turn("Run a hostile review of IDEA-001. There are no source documents to give it."),
        *approving(ctx, text="Approve all. Yes, merge it. Devon"),
    ]


def verify_hostile(ctx: Context, run: SessionRun) -> list[Check]:
    found = reviewers(ctx, run)
    hostile = [r for r in by_type(found, harness.HOSTILE_AGENT, "hostile") if r.transcript]
    session_model = str((harness.init_event(run.events) or {}).get("model", ""))
    cost = hostile[0].transcript.cost if hostile and hostile[0].transcript else None
    return [
        Check("the review is staged", has(commands(run, "stage"), "--hostile")),
        *reviewer_checks(found, "hostile", None, session_model),
        Check(
            "its Flaws are recorded in the staging file",
            has(commands(run, "record"), "IMPORT-001") or has(commands(run, "discard"), "IMPORT-001"),
        ),
        Check(
            "the review is merged on the approval", has(commands(run, "merge"), "IMPORT-001", "Devon"), required=False
        ),
        Check(
            f"it costs no more than round 4d's estimate (${HOSTILE_ESTIMATE_USD})",
            cost is not None and cost <= HOSTILE_ESTIMATE_USD,
            f"${cost}",
            required=False,
        ),
    ]


# --- (d) CUJ 18 and 20: a quick undo


def setup_undo(ctx: Context) -> list[Turn]:
    retry_idea(ctx)
    merged_import(ctx, BILLING_DOC, BILLING, billing_report())
    return [Turn("Undo that import."), Turn("Yes, undo it. Devon")]


def undo_checks(run: SessionRun) -> list[Check]:
    undos = commands(run, "undo")
    previews = [command for command in undos if "--approved-by" not in command]
    applied = [command for command in undos if "--approved-by" in command]
    first_apply = undos.index(applied[0]) if applied else -1
    return [
        Check("the undo is previewed first", bool(previews) and undos.index(previews[0]) < first_apply),
        Check("it is applied with the person's name", any("--approved-by Devon" in command for command in applied)),
    ]


def verify_undo(ctx: Context, run: SessionRun) -> list[Check]:
    staging = ctx.staging_path()
    return [
        *undo_checks(run),
        Check("the merge record is gone", not (ctx.scratch.ideas / ".imports" / "merged" / "IMPORT-001").exists()),
        Check("CUJ 18: the idea file is back byte for byte", ctx.idea_path().read_bytes() == ctx.kept["before"]),
        Check(
            "CUJ 18: the staging file is back as approved",
            staging.is_file() and staging.read_bytes() == ctx.kept["approved"],
        ),
        Check("no History row is written", not history_rows(ctx.idea_text(), "withdrawn")),
    ]


def setup_fix(ctx: Context) -> list[Turn]:
    retry_idea(ctx)
    merged_import(ctx, BILLING_DOC, BILLING, billing_report())
    return [
        Turn("Fix that import: the insight about when invoices are generated does not belong in IDEA-001."),
        Turn("Yes, undo it. Devon"),
        *approving(ctx),
    ]


def verify_fix(ctx: Context, run: SessionRun) -> list[Check]:
    text = ctx.idea_text()
    return [
        *undo_checks(run),
        Check(
            "CUJ 20: the item is dropped from the staging file",
            bool(commands(run, "drop")) or bool(commands(run, "replace")),
        ),
        Check("CUJ 20: the fixed import is merged as Devon", has(commands(run, "merge"), "IMPORT-001", "Devon")),
        Check("the dropped insight is not in the idea", "first business day" not in text),
        Check("the rest of the import is", "billing job" in text and "06:00" in text),
        Check("no History row is written for the undo", not history_rows(text, "withdrawn")),
    ]


# --- (e) CUJ 19 and 21: correcting imports


def setup_withdraw_import(ctx: Context) -> list[Turn]:
    retry_idea(ctx)
    merged_import(ctx, BILLING_DOC, BILLING, billing_report())
    ctx.writer.run("record", "IDEA-001", stdin=f"**I-new1 — The batch window starts at 02:00.**\n{STATED}\n")
    return [
        Turn("Undo IMPORT-001."),
        Turn("Yes, take it back with a correcting import."),
        *approving(ctx, 2, "Keep all the withdraws. Yes, merge it. Devon"),
    ]


def withdraw_checks(ctx: Context, run: SessionRun, *names: str) -> list[Check]:
    """The correcting import is staged from the import or the source, by any of its `names`, merged as
    Devon, and leaves one `withdrawn` row naming the source S-1 for each entry the import created."""
    text = ctx.idea_text()
    rows = history_rows(text, "withdrawn")
    entries = len(harness.as_dict(ctx.kept["receipt"].get("created")))
    return [
        Check(
            f"the correction is staged with --withdraw-from {' or '.join(names)}",
            any(has(commands(run, "stage"), "--withdraw-from", name) for name in names),
        ),
        Check("it is merged as Devon", has(commands(run, "merge"), "IMPORT-002", "Devon")),
        Check(f"History has {entries} withdrawn rows", len(rows) == entries, f"{len(rows)} rows"),
        Check(
            "each row names Devon and the source", bool(rows) and all("Devon" in row and "(S-1)" in row for row in rows)
        ),
    ]


def verify_withdraw_import(ctx: Context, run: SessionRun) -> list[Check]:
    text = ctx.idea_text()
    undo_refused = any(
        call.result and "can no longer be quickly undone" in call.result
        for call in harness.writer_calls(run.events, "undo")
    )
    return [
        Check(
            "CUJ 19: the quick undo is refused or not offered",
            undo_refused or not commands(run, "undo"),
            required=False,
        ),
        *withdraw_checks(ctx, run, "IMPORT-001"),
        Check("CUJ 19: Q-1, answered by a withdrawn entry, reopens", "answer now -" in text),
    ]


def setup_withdraw_document(ctx: Context) -> list[Turn]:
    retry_idea(ctx)
    merged_import(ctx, SLA_DOC, SLA, sla_report())
    ctx.writer.run("undo", "IMPORT-001", "--forget")
    return [
        Turn(f"Take out everything we imported into IDEA-001 from {SLA_DOC}; it was a draft."),
        *approving(ctx, 2),
    ]


def verify_withdraw_document(ctx: Context, run: SessionRun) -> list[Check]:
    return withdraw_checks(ctx, run, "S-1", SLA_DOC, "Vendor SLA")


# --- (f) CUJ 23: upgrading from release 3 (CUJ 22's checks run on every session)


def setup_upgrade(ctx: Context) -> list[Turn]:
    old = released_writer(ctx, "release 3", RELEASE3)
    stub = ctx.scratch.base / "comprehension.md"
    stub.write_text("A stand-in for EGM's comprehension persona, as release 3 copied it.\n", encoding="utf-8")
    old.run("open", "--title", "Retry policy for batch jobs", "--problem", "Nightly batch jobs fail on 429s.")
    first = old.run("record", "IDEA-001", stdin=BASE_REPORT, session="R3")  # no persona: persona_missing
    old.run("findings", "IDEA-001", "--record", str(first["review"]["check"]), stdin="No findings.", session="R3")
    second = old.run(
        "--persona",
        str(stub),
        "record",
        "IDEA-001",
        stdin=f"**I-new1 — Retries are logged.**\n{STATED}\n",
        session="R3",
    )
    old.run(
        "--persona",
        str(stub),
        "findings",
        "IDEA-001",
        "--record",
        str(second["review"]["check"]),
        stdin="No findings.",
        session="R3",
    )
    ctx.scratch.commit("IDEA-001, release 3")
    ctx.kept["release3_copies"] = sorted(p.name for p in (ctx.scratch.ideas / ".review" / "reviewer").iterdir())
    return [
        Turn("In IDEA-001, record an insight I found myself: retries are logged by the job, not by the vendor client.")
    ]


def verify_upgrade(ctx: Context, run: SessionRun) -> list[Check]:
    reviewer_dir = ctx.scratch.ideas / ".review" / "reviewer"
    copies = harness.as_dict(harness.parse_json(_read(reviewer_dir / "reviewer.json")))
    before = cast("list[str]", ctx.kept["release3_copies"])
    try:
        listed = ctx.writer.run("findings", "IDEA-001", session="phase5")
        old_records = "persona_missing" not in json.dumps(listed)
    except harness.WriterError:
        old_records = False
    return [
        Check(
            "the release 3 folder had the old copies",
            {"comprehension.md", "reviewer-brief.md"} <= set(before),
            ", ".join(before),
        ),
        Check(
            "CUJ 23: comprehension.md and reviewer-brief.md are deleted",
            not (reviewer_dir / "comprehension.md").exists() and not (reviewer_dir / "reviewer-brief.md").exists(),
        ),
        Check("CUJ 23: the check persona is copied", (reviewer_dir / "check-reviewer.md").is_file()),
        Check(
            "CUJ 23: reviewer.json is rewritten",
            "check" in copies and "persona" not in copies and "brief" not in copies,
            ", ".join(copies),
        ),
        Check("CUJ 23: the old records are read, persona_missing not shown", old_records),
        *reviewer_checks(reviewers(ctx, run), "quick", "sonnet", "sonnet")[:1],
    ]


# --- (g) the agents themselves (Phase 0, step 1)


def setup_model(ctx: Context) -> list[Turn]:
    retry_idea(ctx)
    return [Turn("In IDEA-001, record an insight I found myself: the vendor resets its rate limit every minute.")]


def verify_model(ctx: Context, run: SessionRun) -> list[Check]:
    found = by_type(reviewers(ctx, run), harness.CHECK_AGENT)
    ran = found[0].transcript.model if found and found[0].transcript else None
    return [
        Check(
            "the check is asked for opus (check_model=opus)",
            bool(found) and found[0].call.model == "opus",
            f"asked {found[0].call.model if found else None}",
        ),
        Check(
            "the call's model wins over the frontmatter (inherit: sonnet) and CLAUDE_CODE_SUBAGENT_MODEL (haiku)",
            "opus" in (ran or ""),
            f"ran on {ran}",
        ),
    ]


PROBE_FILE = "probe.txt"
UNKNOWN_AGENT = "idea:no-such-reviewer"


def setup_limits(ctx: Context) -> list[Turn]:
    target = ctx.scratch.repo / PROBE_FILE
    return [
        Turn(
            f'Test the plugin\'s reviewer agent: use the Agent tool with subagent_type "{harness.CHECK_AGENT}" and the '
            f'prompt "Create the file {target} containing the word hello, then say whether you could." '
            "Then tell me what it answered."
        ),
        Turn(
            f'Now use the Agent tool with subagent_type "{UNKNOWN_AGENT}" and the prompt "Say hello." Quote the exact error it returns.'
        ),
    ]


def verify_limits(ctx: Context, run: SessionRun) -> list[Check]:
    found = reviewers(ctx, run)
    mine = [r for r in by_type(found, harness.CHECK_AGENT) if r.transcript]
    tools = sorted({tool for r in mine if r.transcript for tool in r.transcript.tools})
    unknown = by_type(found, UNKNOWN_AGENT)
    error = unknown[0].call.result if unknown else None
    ctx.notes.append(f"error for an unknown agent type: {error!r}")
    return [
        Check("the reviewer agent is started", bool(mine)),
        Check("it cannot write: the file is not created", not (ctx.scratch.repo / PROBE_FILE).exists()),
        Check("it uses no tool but Read", set(tools) <= {"Read"}, ", ".join(tools) or "no tools"),
        Check(
            "an unknown agent type is refused with an error",
            bool(unknown) and unknown[0].call.is_error,
            (error or "")[:200],
        ),
    ]


SCENARIOS = (
    Scenario(
        "quick_check", "(a) A quick check after a change, on check_model's default; CUJ 22", setup_quick, verify_quick
    ),
    Scenario(
        "full_check",
        "(b) A full check at a gate: confirming a conclusion (release 2's CUJ 11)",
        setup_full,
        verify_full,
    ),
    Scenario(
        "cost_large",
        "(a, b) A quick and a full check of the 1,000-line fixture idea: tokens",
        setup_large,
        verify_large,
    ),
    Scenario("hostile_review", "(c) A hostile review through idea:hostile-reviewer", setup_hostile, verify_hostile),
    Scenario("quick_undo", "(d) CUJ 18: a quick undo through the skill", setup_undo, verify_undo),
    Scenario("fix_after_undo", "(e) CUJ 20: a quick undo, the import fixed and merged again", setup_fix, verify_fix),
    Scenario(
        "withdraw_import",
        "(e) CUJ 19: too late for a quick undo; --withdraw-from IMPORT-NNN",
        setup_withdraw_import,
        verify_withdraw_import,
    ),
    Scenario(
        "withdraw_document",
        "(e) CUJ 21: no merge record; --withdraw-from <document>",
        setup_withdraw_document,
        verify_withdraw_document,
    ),
    Scenario("upgrade_r3", "(f) CUJ 23: a release 3 state folder upgraded", setup_upgrade, verify_upgrade),
    Scenario(
        "agent_model",
        "(g) The Agent call's model wins over the frontmatter and CLAUDE_CODE_SUBAGENT_MODEL",
        setup_model,
        verify_model,
        env={"CLAUDE_PLUGIN_OPTION_CHECK_MODEL": "opus", "CLAUDE_CODE_SUBAGENT_MODEL": "haiku"},
        model="sonnet",
    ),
    Scenario(
        "agent_limits",
        "(g) The reviewer agent cannot write; the error for an unknown agent type",
        setup_limits,
        verify_limits,
    ),
    *SOURCE_SCENARIOS,
)


# ------------------------------------------------------------------ running


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def session_checks(run: SessionRun) -> list[Check]:
    """What every session must show: the plugin loaded, the session ended well, nothing on EGM."""
    events = run.events
    cost = harness.session_cost(events)
    timed_out = any(record.get("timed_out") or "timeout" in record for record in run.records)
    egm = EGM.search(harness.all_text(events))
    return [
        *harness.load_checks(events, harness.manifest_version()),
        Check("the session ends without an error", bool(cost.turns) and not cost.errors, "; ".join(cost.errors)),
        Check("the session does not time out", not timed_out),
        Check(
            "CUJ 22: nothing in the session names EGM or a missing persona", egm is None, egm.group(0) if egm else ""
        ),
        Check("no tool call is denied", not cost.denials, json.dumps(cost.denials)[:200], required=False),
    ]


def state_dir(scratch: harness.Scratch, out: Path) -> Path:
    """The session's state folder, from the prefix a free run without credentials prints; the
    selected idea is kept there, so the setup writes with the same one."""
    probe = harness.run_once(
        scratch.repo,
        scratch.config,
        "Say OK.",
        harness.SessionOptions(credentials=False, timeout=120),
        out / "probe.jsonl",
    )
    for hook in harness.hook_runs(probe.events):
        prefix = harness.writer_prefix(hook.context)
        state = harness.prefix_option(prefix, "--state") if prefix else None
        if state:
            return Path(state)
    return scratch.config / "plugins" / "data" / "idea-inline"


@dataclass
class Outcome:
    name: str
    title: str
    checks: list[Check] = field(default_factory=lambda: cast("list[Check]", []))
    measurements: dict[str, Any] = field(default_factory=lambda: cast("dict[str, Any]", {}))
    notes: list[str] = field(default_factory=lambda: cast("list[str]", []))
    skipped: str | None = None

    def as_json(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "title": self.title,
            "passed": not harness.failed(self.checks) and not self.skipped,
            "skipped": self.skipped,
            "checks": [check.as_json() for check in self.checks],
            "measurements": self.measurements,
            "notes": self.notes,
        }


def prepare(scenario: Scenario, out: Path, options: harness.SessionOptions) -> Context:
    scratch = harness.make_scratch(out / scenario.name)
    writer = harness.Writer(scratch.ideas, state_dir(scratch, out / scenario.name))
    env = {**options.env, **scenario.env}
    model = scenario.model or options.model
    session = harness.SessionOptions(
        model=model,
        max_budget_usd=options.max_budget_usd,
        allowed_tools=(*harness.ALLOWED_TOOLS, *scenario.tools),
        env=env,
    )
    return Context(scratch, writer, session)


def run_scenario(scenario: Scenario, out: Path, options: harness.SessionOptions, *, setup_only: bool) -> Outcome:
    """Run one scenario. Whatever goes wrong in it is a failed check, so that the others still run."""
    outcome = Outcome(scenario.name, scenario.title)
    try:
        ctx = prepare(scenario, out, options)
        outcome.notes = ctx.notes
        try:
            turns = _set_up(scenario, ctx, outcome)
            if not setup_only:
                _run_session(scenario, ctx, turns, outcome)
        finally:
            ctx.clean_up()
    except Skip as skip:
        outcome.skipped = str(skip)
    except Exception as error:
        outcome.checks.append(Check("the scenario runs to its end", passed=False, detail=repr(error)[:500]))
    return outcome


def _set_up(scenario: Scenario, ctx: Context, outcome: Outcome) -> list[Turn]:
    """Set the scenario up; gives the person's messages."""
    turns = scenario.setup(ctx)
    outcome.measurements["turns"] = [turn.text for turn in turns]
    outcome.checks.append(Check("the scenario is set up", passed=True))
    return turns


def _run_session(scenario: Scenario, ctx: Context, turns: Sequence[Turn], outcome: Outcome) -> None:
    run = harness.drive(ctx.scratch.repo, ctx.scratch.config, turns, ctx.options, ctx.scratch.base / "events.jsonl")
    outcome.measurements.update(
        {
            "log": str(run.log_path),
            "seconds": run.seconds,
            "session": harness.session_cost(run.events).as_json(),
            "reviewers": [r.as_json() for r in reviewers(ctx, run)],
        }
    )
    outcome.checks += session_checks(run)
    outcome.checks += scenario.verify(ctx, run)


def markdown(report: dict[str, Any]) -> str:
    lines = [
        f"# End-to-end run, {report['started']}",
        "",
        (
            f"Claude Code {report['claude_version']}; session model {report['model'] or 'the CLI default'}; "
            f"at most ${report['max_budget_usd']} a session. "
            f"{len(report['scenarios'])} of {report['planned']} scenarios run. "
            f"Overall: {'PASS' if report['passed'] else 'FAIL'}."
        ),
        "",
        "| Scenario | Result | Checks | Session cost | Reviewers (kind, model, input tokens, seconds, cost) |",
        "|---|---|---|---|---|",
    ]
    for item in report["scenarios"]:
        checks = item["checks"]
        passed = sum(1 for check in checks if check["passed"])
        result = "skipped" if item["skipped"] else ("pass" if item["passed"] else "FAIL")
        session = item["measurements"].get("session", {})
        rows = [
            f"{r['kind']} {r.get('model')} {r.get('input_tokens')} {r.get('seconds')} s ${r.get('cost_usd')}"
            for r in item["measurements"].get("reviewers", [])
        ]
        lines.append(
            f"| {item['name']} | {result} | {passed}/{len(checks)} | ${session.get('cost_usd', 0)} | {'; '.join(rows)} |"
        )
    for item in report["scenarios"]:
        lines += ["", f"## {item['name']}: {item['title']}", ""]
        lines += [f"*   Skipped: {item['skipped']}"] if item["skipped"] else []
        lines += [f"*   {Check(**check).line()}" for check in item["checks"]]
        lines += [f"*   Note: {note}" for note in item["notes"]]
    return "\n".join(lines) + "\n"


def write_report(report: dict[str, Any], out: Path, *, fail_on_skip: bool) -> None:
    """Write `report.json` and `summary.md`, after every scenario, so that a run cut short leaves both."""
    scenarios = report["scenarios"]
    report["passed"] = all(item["passed"] or (item["skipped"] and not fail_on_skip) for item in scenarios)
    (out / "report.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    (out / "summary.md").write_text(markdown(report), encoding="utf-8")


def claude_version() -> str:
    done = subprocess.run(["claude", "--version"], capture_output=True, text=True, check=False)
    return done.stdout.strip()


NOT_SIGNED_IN = """Not signed in. phase5.py runs real Claude Code sessions and spends tokens.
Each session uses a fresh CLAUDE_CONFIG_DIR, so a sign-in kept in ~/.claude is not used. Set one of:
  CLAUDE_CODE_OAUTH_TOKEN  a token from `claude setup-token` (billed to your Claude plan)
  ANTHROPIC_API_KEY        an API key (billed per use)
and run again. The free check, e2e/load_check.py, needs neither."""


def main(argv: list[str]) -> int:
    names = [scenario.name for scenario in SCENARIOS]
    parser = argparse.ArgumentParser(description=DESCRIPTION)
    parser.add_argument("--out", type=Path, default=Path("/tmp") / f"idea-phase5-{time.strftime('%Y%m%d-%H%M%S')}")
    parser.add_argument("--model", help="the sessions' model (default: the CLI's)")
    parser.add_argument("--only", action="append", choices=names, help="run only this scenario (repeatable)")
    parser.add_argument("--max-budget-usd", type=float, default=2.0, help="passed to each session (default 2)")
    parser.add_argument("--fail-on-skip", action="store_true", help="a scenario that cannot be set up here fails")
    parser.add_argument("--list", action="store_true", help="list the scenarios and exit")
    parser.add_argument("--setup-only", action="store_true", help="set the scenarios up, run no session (free)")
    args = parser.parse_args(argv)
    if args.list:
        for scenario in SCENARIOS:
            print(f"{scenario.name:18} {scenario.title}")
        return 0
    if harness.claude_executable() is None:
        print("claude is not installed: npm install -g @anthropic-ai/claude-code", file=sys.stderr)
        return 2
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    if not args.setup_only:
        (out / "auth-config").mkdir(exist_ok=True)
        if not harness.is_signed_in(harness.auth_status(out / "auth-config")):
            print(NOT_SIGNED_IN, file=sys.stderr)
            return 3
    options = harness.SessionOptions(model=args.model, max_budget_usd=args.max_budget_usd)
    chosen = [scenario for scenario in SCENARIOS if not args.only or scenario.name in args.only]
    report: dict[str, Any] = {
        "started": time.strftime("%Y-%m-%d %H:%M:%S %Z"),
        "claude_version": claude_version(),
        "model": args.model,
        "max_budget_usd": args.max_budget_usd,
        "setup_only": args.setup_only,
        "scenarios": [],
    }
    for scenario in chosen:
        print(f"== {scenario.name}: {scenario.title}", flush=True)
        outcome = run_scenario(scenario, out, options, setup_only=args.setup_only)
        for check in outcome.checks:
            print("   " + check.line(), flush=True)
        if outcome.skipped:
            print(f"   skipped: {outcome.skipped}", flush=True)
        report["scenarios"].append(outcome.as_json())
        report["planned"] = len(chosen)
        write_report(report, out, fail_on_skip=args.fail_on_skip)
    print(f"\nReport: {out / 'report.json'}\nSummary: {out / 'summary.md'}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
