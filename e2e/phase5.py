"""Release 4's Phase 5: the idea plugin in real Claude Code sessions, checked and measured.

Each scenario runs in its own scratch git repository with its own `CLAUDE_CONFIG_DIR`, set up with
the writer (`plugins/idea/bin/idea`) where it needs ideas or merged imports, and drives one
`claude -p` conversation with the plugin loaded from `plugins/idea` (`--plugin-dir`). The person's
approvals are in their own words ("Yes, merge it. Devon"). After each session the harness checks
what the files and the events show and measures the session and every reviewer it started, from
the subagent transcripts. See e2e/README.md for what each scenario checks.

This spends tokens: it needs CLAUDE_CODE_OAUTH_TOKEN (`claude setup-token`) or ANTHROPIC_API_KEY.

Usage: python3 e2e/phase5.py [--out DIR] [--model MODEL] [--only SCENARIO]... [--max-budget-usd N]
                             [--list] [--setup-only]
Exit codes: 0 every required check passed; 1 a check failed; 2 `claude` is not installed;
3 not signed in.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, cast

import harness
from harness import Check, SessionRun, Turn

DESCRIPTION = "Release 4's Phase 5: the idea plugin in real Claude Code sessions, checked and measured."
TODAY = date.today().isoformat()
STATED = f"`stated` · Devon · {TODAY}"
RELEASE3 = "d6f1bd6"  # the trunk merge of release 3 (v0.3.0)
QUICK_TARGET_TOKENS = 25_000  # import OQ12, the NFR "Cost" of release 4
FULL_TARGET_TOKENS = 55_188  # release 2's full check of the same idea
HOSTILE_ESTIMATE_USD = 0.65  # round 4d's estimate (idea-hostile-review-r4/results.md)
LARGE_FIXTURE = harness.ROOT / "docs/designs/idea-undo-and-reviewers-phase0/fixtures/r2-IDEA-002-full.idea.md"
EGM = re.compile(r"\begm\b|persona.missing", re.IGNORECASE)

BASE_REPORT = f"""**R-new1 — A batch run must finish within its 30-minute window.**
{STATED}

**Q-new1 — Which layer retries vendor 429 responses?**
{STATED}

**O-new1 — Retry in the job layer, with a backoff that knows the deadline.**
{STATED}
*addresses:* Q-new1

**O-new2 — Retry in the vendor client.**
{STATED}
*addresses:* Q-new1

**I-new1 — The vendor client retries 429 responses three times, with a fixed one-second wait.**
`discovered` · vendor/client.py · {TODAY}
"""
CLIENT = "class VendorClient:\n    max_retries = 3  # each 429 is retried three times\n    retry_wait = 1.0  # a fixed one-second wait\n"
BILLING_DOC = "docs/meetings/2026-12-18-billing.md"
BILLING = """# Billing call, 2026-12-18

## Invoicing
Invoices are generated on the first business day of each month.

## Retries
Late invoices are retried by the billing job, not by the vendor client.

## Deadlines
The billing export must reach finance by 06:00.
"""
SLA_DOC = "docs/vendor-sla.md"
SLA = """# Vendor SLA (draft)

## Limits
The vendor allows 600 requests a minute per API key.

## Support
Rate-limit increases are granted within one business day.
"""


def billing_report() -> str:
    def imp(passage: str) -> str:
        return f"`imported` · {BILLING_DOC}, {passage} · {TODAY}"

    return (
        f"**I-new1 — Invoices are generated on the first business day of each month.**\n{imp('Invoicing')}\n\n"
        f"**I-new2 — Late invoices are retried by the billing job, not by the vendor client.**\n{imp('Retries')}\n\n"
        f"**R-new1 — The billing export must reach finance by 06:00.**\n{imp('Deadlines')}\n"
        f"*priority:* must · {TODAY} · stated in the call\n\n"
        "**answer Q-1 by I-new2**\n"
    )


def sla_report() -> str:
    def imp(passage: str) -> str:
        return f"`imported` · {SLA_DOC}, {passage} · {TODAY}"

    return (
        f"**I-new1 — The vendor allows 600 requests a minute per API key.**\n{imp('Limits')}\n\n"
        f"**I-new2 — The vendor grants rate-limit increases within one business day.**\n{imp('Support')}\n"
    )


# ------------------------------------------------------------------ scenarios


@dataclass
class Context:
    """One scenario's scratch repository, writer and session options, and what its setup kept."""

    scratch: harness.Scratch
    writer: harness.Writer
    options: harness.SessionOptions
    kept: dict[str, Any] = field(default_factory=lambda: cast("dict[str, Any]", {}))
    notes: list[str] = field(default_factory=lambda: cast("list[str]", []))

    def idea_path(self, idea_id: str = "IDEA-001") -> Path:
        return self.scratch.ideas / f"{idea_id}.md"

    def idea_text(self, idea_id: str = "IDEA-001") -> str:
        path = self.idea_path(idea_id)
        return path.read_text(encoding="utf-8") if path.exists() else ""

    def staging_path(self, number: int = 1) -> Path:
        return self.scratch.ideas / ".imports" / f"IMPORT-{number:03d}.md"


class Skip(Exception):
    """The scenario cannot be set up here; the message says why."""


@dataclass(frozen=True)
class Scenario:
    name: str
    title: str
    setup: Callable[[Context], list[Turn]]
    verify: Callable[[Context, SessionRun], list[Check]]
    env: dict[str, str] = field(default_factory=lambda: cast("dict[str, str]", {}))
    model: str | None = None  # the session's model, when the scenario needs its own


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


def history_rows(text: str, operation: str) -> list[str]:
    return [line for line in text.splitlines() if line.startswith("|") and f"| {operation} |" in line]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def retry_idea(ctx: Context, *extra: str) -> None:
    """IDEA-001 on the retry policy, written by the writer and committed."""
    ctx.scratch.write("vendor/client.py", CLIENT)
    ctx.writer.run(
        "open",
        "--title",
        "Retry policy for batch jobs",
        "--problem",
        "Nightly batch jobs fail when the vendor rate-limits them with 429 responses.",
    )
    ctx.writer.run("record", "IDEA-001", stdin=BASE_REPORT + "".join("\n" + entry for entry in extra))
    ctx.scratch.commit("IDEA-001")


def merged_import(ctx: Context, document: str, text: str, report: str) -> dict[str, Any]:
    """Stage `report` against IDEA-001 and merge it as Devon, keeping the files as they were."""
    ctx.scratch.write(document, text)
    ctx.scratch.commit(f"Add {document}")
    ctx.kept["before"] = ctx.idea_path().read_bytes()
    ctx.writer.run("stage", "IDEA-001", stdin=report)
    ctx.kept["approved"] = ctx.staging_path().read_bytes()
    receipt = ctx.writer.run("merge", "IMPORT-001", "--approved-by", "Devon", "--expect", sha(ctx.staging_path()))
    ctx.kept["receipt"] = receipt
    return receipt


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


def commands(run: SessionRun, subcommand: str) -> list[str]:
    return [call.command for call in harness.writer_calls(run.events, subcommand)]


def has(found: Sequence[str], *words: str) -> bool:
    return any(all(word in command for word in words) for command in found)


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
        Turn("Approve all. Yes, merge it. Devon"),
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
        Turn("Yes, merge it. Devon"),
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
        Turn("Keep all the withdraws. Yes, merge it. Devon"),
    ]


def withdraw_checks(ctx: Context, run: SessionRun, staged_from: str, source: str) -> list[Check]:
    """The correcting import is staged from `staged_from` (an import or a document), merged as
    Devon, and leaves one `withdrawn` row naming `source` for each entry the import created."""
    text = ctx.idea_text()
    rows = history_rows(text, "withdrawn")
    entries = len(harness.as_dict(ctx.kept["receipt"].get("created")))
    return [
        Check(
            f"the correction is staged with --withdraw-from {staged_from}",
            has(commands(run, "stage"), "--withdraw-from", staged_from),
        ),
        Check("it is merged as Devon", has(commands(run, "merge"), "IMPORT-002", "Devon")),
        Check(f"History has {entries} withdrawn rows", len(rows) == entries, f"{len(rows)} rows"),
        Check(
            "each row names Devon and the source", bool(rows) and all("Devon" in row and source in row for row in rows)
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
        *withdraw_checks(ctx, run, "IMPORT-001", BILLING_DOC),
        Check("CUJ 19: Q-1, answered by a withdrawn entry, reopens", "answer now -" in text),
    ]


def setup_withdraw_document(ctx: Context) -> list[Turn]:
    retry_idea(ctx)
    merged_import(ctx, SLA_DOC, SLA, sla_report())
    ctx.writer.run("undo", "IMPORT-001", "--forget")
    return [
        Turn(f"Take out everything we imported into IDEA-001 from {SLA_DOC}; it was a draft."),
        Turn("Yes, merge it. Devon"),
    ]


def verify_withdraw_document(ctx: Context, run: SessionRun) -> list[Check]:
    return withdraw_checks(ctx, run, SLA_DOC, SLA_DOC)


# --- (f) CUJ 23: upgrading from release 3 (CUJ 22's checks run on every session)


def setup_upgrade(ctx: Context) -> list[Turn]:
    release3 = ctx.scratch.base / "release3"
    release3.mkdir()
    archive = subprocess.run(
        ["git", "-C", str(harness.ROOT), "archive", RELEASE3, "plugins/idea"], capture_output=True, check=False
    )
    if archive.returncode != 0:
        raise Skip(f"release 3 ({RELEASE3}) is not in this clone: {archive.stderr.decode(errors='replace').strip()}")
    subprocess.run(["tar", "-x", "-C", str(release3)], input=archive.stdout, check=True)
    old = harness.Writer(ctx.writer.ideas, ctx.writer.state, release3 / "plugins" / "idea" / "bin" / "idea")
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
    ctx.kept["persona_ignored"] = _accepts_persona(ctx, stub)
    return [
        Turn("In IDEA-001, record an insight I found myself: retries are logged by the job, not by the vendor client.")
    ]


def _accepts_persona(ctx: Context, stub: Path) -> bool:
    try:
        ctx.writer.run("--persona", str(stub), "status")
    except harness.WriterError:
        return False
    return True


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
        Check("CUJ 23: the writer ignores --persona", bool(ctx.kept["persona_ignored"])),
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


def prepare(scenario: Scenario, out: Path, options: harness.SessionOptions) -> tuple[Context, list[Turn]]:
    scratch = harness.make_scratch(out / scenario.name)
    writer = harness.Writer(scratch.ideas, state_dir(scratch, out / scenario.name))
    env = {**options.env, **scenario.env}
    model = scenario.model or options.model
    ctx = Context(scratch, writer, harness.SessionOptions(model=model, max_budget_usd=options.max_budget_usd, env=env))
    return ctx, scenario.setup(ctx)


def run_scenario(scenario: Scenario, out: Path, options: harness.SessionOptions, *, setup_only: bool) -> Outcome:
    outcome = Outcome(scenario.name, scenario.title)
    try:
        ctx, turns = prepare(scenario, out, options)
    except Skip as skip:
        outcome.skipped = str(skip)
        return outcome
    except (harness.WriterError, subprocess.CalledProcessError, OSError) as error:
        outcome.checks.append(Check("the scenario is set up", passed=False, detail=str(error)[:500]))
        return outcome
    outcome.notes = ctx.notes
    outcome.measurements["turns"] = [turn.text for turn in turns]
    if setup_only:
        outcome.checks.append(Check("the scenario is set up", passed=True))
        return outcome
    run = harness.drive(ctx.scratch.repo, ctx.scratch.config, turns, ctx.options, out / scenario.name / "events.jsonl")
    outcome.measurements.update(
        {
            "log": str(run.log_path),
            "seconds": run.seconds,
            "session": harness.session_cost(run.events).as_json(),
            "reviewers": [r.as_json() for r in reviewers(ctx, run)],
        }
    )
    outcome.checks += session_checks(run)
    try:
        outcome.checks += scenario.verify(ctx, run)
    except (KeyError, IndexError, ValueError, OSError) as error:
        outcome.checks.append(Check("the scenario's checks run", passed=False, detail=repr(error)))
    return outcome


def markdown(report: dict[str, Any]) -> str:
    lines = [
        f"# Phase 5 run, {report['started']}",
        "",
        (
            f"Claude Code {report['claude_version']}; session model {report['model'] or 'the CLI default'}; "
            f"at most ${report['max_budget_usd']} a session. Overall: {'PASS' if report['passed'] else 'FAIL'}."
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
        report["scenarios"].append(outcome.as_json())
    report["passed"] = all(item["passed"] or item["skipped"] for item in report["scenarios"])
    (out / "report.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    (out / "summary.md").write_text(markdown(report), encoding="utf-8")
    print(f"\nReport: {out / 'report.json'}\nSummary: {out / 'summary.md'}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
