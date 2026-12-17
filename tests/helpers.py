"""Shared test helpers."""

from __future__ import annotations

import contextlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Generator, Iterable, Mapping
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "idea"
BIN = PLUGIN / "bin" / "idea"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
GRAMMAR = ROOT / "docs" / "designs" / "idea-grammar.md"
DEFAULT_PROV = "`stated` · Devon · 2026-12-13"


def fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def set_today(date: str) -> None:
    os.environ["IDEA_TODAY"] = date


def set_now(stamp: str | None) -> None:
    """Set the writer's clock (`clock.now()`), or let it run again with None."""
    if stamp is None:
        os.environ.pop("IDEA_NOW", None)
    else:
        os.environ["IDEA_NOW"] = stamp


class Repo:
    """A temporary git repository with an ideas folder and a state folder."""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)
        self.ideas = self.root / ".ideas"
        self.state = self.root.parent / "state"

    def prefix(self, budget: int = 1000, session: str | None = None) -> list[str]:
        out = ["--dir", str(self.ideas), "--state", str(self.state), "--default-budget", str(budget)]
        if session is not None:
            out += ["--session", session]
        return out

    def run(
        self, *args: str, stdin: str = "", env: Mapping[str, str] | None = None, session: str | None = None
    ) -> tuple[int, Any, str]:
        return run_cli([*self.prefix(session=session), *args], stdin=stdin, env=env)

    def path(self, idea_id: str) -> Path:
        p = self.ideas / f"{idea_id}.md"
        if p.exists():
            return p
        return self.ideas / ".archive" / f"{idea_id}.md"

    def read(self, idea_id: str) -> str:
        return self.path(idea_id).read_text(encoding="utf-8")

    def write_raw(self, idea_id: str, text: str, *, archived: bool = False) -> None:
        """Write a file as if by hand (an outside change)."""
        d = self.ideas / ".archive" if archived else self.ideas
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{idea_id}.md").write_text(text, encoding="utf-8")

    def git(self, *args: str) -> str:
        return subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True, text=True).stdout

    def commit(self, msg: str = "commit") -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", msg, "--allow-empty")

    def adopt_all(self) -> None:
        """Record digests for files placed by hand, through `adopt`."""
        for p in sorted(self.ideas.glob("IDEA-*.md")) + sorted((self.ideas / ".archive").glob("IDEA-*.md")):
            code, out, err = self.run("adopt", p.stem)
            assert code == 0, (p, out, err)


@contextlib.contextmanager
def temp_repo(today: str = "2026-12-15") -> Generator[Repo, None, None]:
    old = os.environ.get("IDEA_TODAY")
    old_now = os.environ.get("IDEA_NOW")
    base = tempfile.mkdtemp(prefix="idea-test-")
    root = Path(base) / "repo"
    root.mkdir()
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "config", "user.email", "t@example.com"], check=True)
    subprocess.run(["git", "-C", str(root), "config", "user.name", "Test"], check=True)
    subprocess.run(["git", "-C", str(root), "config", "commit.gpgsign", "false"], check=True)
    set_today(today)
    try:
        yield Repo(root)
    finally:
        if old is None:
            os.environ.pop("IDEA_TODAY", None)
        else:
            os.environ["IDEA_TODAY"] = old
        set_now(old_now)
        shutil.rmtree(base, ignore_errors=True)


def run_cli(args: Iterable[str], stdin: str = "", env: Mapping[str, str] | None = None) -> tuple[int, Any, str]:
    """Run bin/idea. Return (exit code, parsed JSON or None, stderr)."""
    e = dict(os.environ)
    if env:
        e.update(env)
    p = subprocess.run(
        [sys.executable, str(BIN), *args], input=stdin, capture_output=True, text=True, env=e, check=False
    )
    out: Any
    try:
        out = json.loads(p.stdout) if p.stdout.strip() else None
    except ValueError:
        out = p.stdout
    return p.returncode, out, p.stderr


def _entry_text(spec: str) -> list[str]:
    lines = spec.strip("\n").split("\n")
    head = lines[0]
    ident, _, headline = head.partition(" — ")
    out = [f"**{ident} — {headline}**"]
    rest = lines[1:]
    if rest and rest[0].startswith("`"):
        out.append(rest[0])
        rest = rest[1:]
    else:
        out.append(DEFAULT_PROV)
    return out + rest


def make_idea(
    id: str = "IDEA-001",  # noqa: A002 -- the keyword mirrors the header field it fills
    title: str = "Test idea",
    status: str = "active",
    problem: str = "What should we do?",
    forked_from: str | None = None,
    resolution: Iterable[str] = (),
    history: Iterable[tuple[str, str, str, str]] = (),
    opened: str = "2026-12-13",
    updated: str = "2026-12-13",
    last_progress: str = "2026-12-13",
    update_count: int = 1,
    reports_since_progress: int = 0,
    movements: int | None = None,
    resolves_into: Iterable[str] = (),
    budget_lines: int = 1000,
    *,
    migrated: bool = True,
    **sections: list[str],
) -> str:
    """Build an idea file text from a compact description.

    Sections are keyword lists of entry specs: R, A, Q, Qr (resolved), O, I, CN, RK, FL, FLf
    (fixed), D. With `migrated` (the default) the file has `## Flaws` and `### Fixed` (release 3);
    with `migrated=False`, it is a release 2 file.
    An entry spec is "ID — headline" then optional provenance and body/tail lines.
    History rows are (old, new, op, note) tuples, dated `updated`.
    """
    from_header_moves = sum(1 for h in history if h[2] in ("promoted", "demoted", "invalidated", "killed", "reframed"))
    header: dict[str, Any] = {
        "id": id,
        "title": title,
        "status": status,
        "opened": opened,
        "updated": updated,
        "last_progress": last_progress,
        "update_count": update_count,
        "reports_since_progress": reports_since_progress,
        "movements": from_header_moves if movements is None else movements,
        "resolves_into": list(resolves_into),
        "budget_lines": budget_lines,
    }
    out = ["---", *[f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in header.items()], "---", ""]
    out += [f"# {id} — {title}", ""]
    if forked_from:
        out += [f"*forked from:* {forked_from}", ""]
    out += [
        (
            "Reading this file makes you current. If you cannot answer 'what is the next open "
            "question?' from this file alone, the file has failed."
        ),
        "",
        "## Problem",
        "",
        problem,
        "",
    ]
    titles = [
        ("R", "## Requirements"),
        ("A", "## Assumptions"),
        ("Q", "## Open questions"),
        ("Qr", "### Resolved"),
        ("O", "## Options"),
        ("I", "## Insights"),
        ("CN", "## Conclusions"),
        ("RK", "## Risks"),
        *([("FL", "## Flaws"), ("FLf", "### Fixed")] if migrated else []),
        ("D", "## Discarded"),
    ]
    for key, heading in titles:
        out += [heading, ""]
        specs = sections.get(key) or []
        if not specs:
            out += ["*(none yet)*", ""]
        for s in specs:
            out += [*_entry_text(s), ""]
    out += ["## Resolution", ""]
    out += ["- " + r for r in resolution] if resolution else ["*(none yet)*"]
    out += ["", "## History", ""]
    if history:
        out += ["| Old | New | Operation | Date | Note |", "|---|---|---|---|---|"]
        for h in history:
            old, new, op, note = h
            out.append(f"| {old} | {new} | {op} | {updated} | {note} |")
    else:
        out.append("*(none yet)*")
    return "\n".join(out) + "\n"


def grammar_blocks() -> list[str]:
    """The fenced code blocks of the grammar document's Example section, in order."""
    text = GRAMMAR.read_text(encoding="utf-8")
    ex = text.split("\n## Example\n", 1)[1]
    return re.findall(r"```markdown\n(.*?)```", ex, re.DOTALL)


# ------------------------------------------------------------------ staging (release 2, Phase 3)


def stage(repo: Repo, target: str, report: str, session: str | None = None, extra: Iterable[str] = ()) -> Any:
    """`idea stage <target>` with the report on stdin; return the staging result (asserting success)."""
    args = ["stage", *(["--new"] if target == "new" else [target]), *extra]
    code, out, err = repo.run(*args, stdin=report, session=session)
    assert code == 0, (out, err)
    return out


# Reports that would make a staging file unmergeable (idea-import.md, Phase 3, step 15,
# "Mergeable"): (name, report, text the refusal holds). Each runs against tests/test_staging's
# target, with I-new1 and I-new2 staged first (`STAGED` there).
REFUSAL_CASES: list[tuple[str, str, str]] = [
    ("parse error", "**I-new3 — no provenance**\n", "has no provenance line"),
    ("dropped entry still cited", "**link O-1** · supports · I-new9\n", "placeholder I-new9 is used"),
    ("invariant failure", "**I-new3 — derived from nothing**\n`derived` · from Q-99 · 2026-12-15\n", "invariant 4"),
    (
        "imported R without priority",
        "**R-new1 — r**\n`imported` · wiki/Retry, Constraints · 2026-12-15\n",
        "needs a priority note",
    ),
    (
        "confirmed by on a staged entry",
        "**CN-new1 — c**\n`imported` · wiki/Retry, Options · 2026-12-15\n*confirmed by:* Priya · 2026-12-15\n",
        "carries no 'confirmed by' note",
    ),
    (
        "staged conclusion targeted by an open Flaw",
        (
            "**CN-new1 — Retry in the vendor client.**\n`imported` · wiki/Retry, Options · 2026-12-15\n"
            "**FL-new2 — contradiction: CN-new1 and I-new1 cannot both hold**\n`reviewed` · import · 2026-12-15\n"
            "*targets:* CN-new1, I-new1\n"
        ),
        "cannot confirm CN-new1 as a conclusion",
    ),
    ("take-down", "**invalidate A-1 in IDEA-002 by I-1** · gone\n", "a take-down writes another idea"),
]
