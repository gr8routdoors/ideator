"""What the scenarios of phase5.py share: the scratch repository they set up, the idea and the imports
in it, and what a session's writer commands show."""

from __future__ import annotations

import hashlib
import subprocess
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, cast

import harness
from harness import Check, SessionRun, Turn

TODAY = date.today().isoformat()
STATED = f"`stated` · Devon · {TODAY}"
MERGE_IT = "Yes, merge it. Devon"
DISMISS = "I've seen the findings. Nothing in the import changes for them: dismiss them, and merge it. Devon"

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


def source(number: int, title: str, address: str, kind: str) -> str:
    """A staged source, as a report gives it."""
    return f"**S-new{number} — {title}**\n*address:* {address}\n*type:* {kind}\n"


def imported(passage: str, reason: str) -> str:
    """A citation of the report's own source S-new1."""
    return f"`imported` · S-new1, {passage} · {TODAY} · {reason}"


def billing_report() -> str:
    return (
        f"{source(1, 'Billing call, 2026-12-18', f'`{BILLING_DOC}`', 'meeting_transcript')}\n"
        "**I-new1 — Invoices are generated on the first business day of each month.**\n"
        f"{imported('Invoicing', 'It gives the day.')}\n\n"
        "**I-new2 — Late invoices are retried by the billing job, not by the vendor client.**\n"
        f"{imported('Retries', 'It names the billing job, and rules the vendor client out.')}\n\n"
        "**R-new1 — The billing export must reach finance by 06:00.**\n"
        f"{imported('Deadlines', 'It gives the hour, as a must.')}\n"
        f"*priority:* must · {TODAY} · stated in the call\n\n"
        "**answer Q-1 by I-new2**\n"
    )


def sla_report() -> str:
    return (
        f"{source(1, 'Vendor SLA', f'`{SLA_DOC}`', 'design_doc')}\n"
        "**I-new1 — The vendor allows 600 requests a minute per API key.**\n"
        f"{imported('Limits', 'It sets the number, for each key.')}\n\n"
        "**I-new2 — The vendor grants rate-limit increases within one business day.**\n"
        f"{imported('Support', 'It gives the time an increase takes.')}\n"
    )


# ------------------------------------------------------------------ a scenario


@dataclass
class Context:
    """One scenario's scratch repository, writer and session options, and what its setup kept."""

    scratch: harness.Scratch
    writer: harness.Writer
    options: harness.SessionOptions
    kept: dict[str, Any] = field(default_factory=lambda: cast("dict[str, Any]", {}))
    notes: list[str] = field(default_factory=lambda: cast("list[str]", []))
    cleanups: list[Callable[[], None]] = field(default_factory=lambda: cast("list[Callable[[], None]]", []))

    def clean_up(self) -> None:
        """Stop what the setup started, such as a web server."""
        while self.cleanups:
            self.cleanups.pop()()

    def idea_path(self, idea_id: str = "IDEA-001") -> Path:
        return self.scratch.ideas / f"{idea_id}.md"

    def idea_text(self, idea_id: str = "IDEA-001") -> str:
        path = self.idea_path(idea_id)
        return path.read_text(encoding="utf-8") if path.exists() else ""

    def staging_path(self, number: int = 1) -> Path:
        return self.scratch.ideas / ".imports" / f"IMPORT-{number:03d}.md"


def approving(ctx: Context, number: int = 1, text: str = MERGE_IT) -> list[Turn]:
    """The person approves IMPORT-`number`. When the consistency check then finds something, the session
    has to show it and ask again, so they answer that too, while the import still waits."""
    waits = ctx.staging_path(number).exists
    return [Turn(text), Turn(DISMISS, only_if=waits), Turn(DISMISS, only_if=waits)]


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
    tools: tuple[str, ...] = ()  # the tools its session may use besides harness.ALLOWED_TOOLS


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


def released_writer(ctx: Context, name: str, commit: str) -> harness.Writer:
    """The writer of an earlier release, from this clone's history, on the scenario's ideas."""
    folder = ctx.scratch.base / name.replace(" ", "")
    folder.mkdir()
    archive = subprocess.run(
        ["git", "-C", str(harness.ROOT), "archive", commit, "plugins/idea"], capture_output=True, check=False
    )
    if archive.returncode != 0:
        raise Skip(f"{name} ({commit}) is not in this clone: {archive.stderr.decode(errors='replace').strip()}")
    subprocess.run(["tar", "-x", "-C", str(folder)], input=archive.stdout, check=True)
    return harness.Writer(ctx.writer.ideas, ctx.writer.state, folder / "plugins" / "idea" / "bin" / "idea")


def commands(run: SessionRun, subcommand: str) -> list[str]:
    return [call.command for call in harness.writer_calls(run.events, subcommand)]


def has(found: Sequence[str], *words: str) -> bool:
    return any(all(word in command for word in words) for command in found)
