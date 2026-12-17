"""Fixtures for the timing tests: 100 ideas and a repository of 100,000 tracked files."""

from __future__ import annotations

import subprocess

from tests.helpers import Repo, make_idea


def populate(repo: Repo, ideas: int = 100, files: int = 100_000) -> None:
    src = repo.root / "src"
    for d in range(files // 1000):
        sub = src / f"d{d:03d}"
        sub.mkdir(parents=True)
        for f in range(1000):
            (sub / f"f{f:04d}.txt").write_text(f"file {d}-{f}\n" + ("mentions IDEA-007\n" if f == 7 else ""))
    for n in range(1, ideas + 1):
        repo.write_raw(
            f"IDEA-{n:03d}",
            make_idea(
                id=f"IDEA-{n:03d}",
                title=f"Idea number {n}",
                update_count=4,
                reports_since_progress=n % 5,
                Q=[f"Q-{i} — Question {i}?" for i in range(1, 6)],
                I=[f"I-{i} — Insight {i}\n`discovered` · src/x.py · 2026-12-13\n*narrows:* Q-1" for i in range(1, 6)],
                RK=["RK-1 — A risk\n*threatens:* I-1"],
            ),
        )
    subprocess.run(["git", "-C", str(repo.root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(repo.root), "commit", "-q", "-m", "perf"], check=True)
    code, out, _ = repo.run("select", "IDEA-050")
    assert code == 0, out


FLAW_TYPES = ("gap", "unsupported", "inconsistency", "error", "contradiction")


def flaws(n: int, count: int) -> list[str]:
    """`count` open Flaws of every type over a `big_idea` of `n` entries per kind (release 3)."""
    out: list[str] = []
    for i in range(1, count + 1):
        kind = FLAW_TYPES[i % len(FLAW_TYPES)]
        j = (i - 1) % n + 1
        targets = f"A-{j}, I-{j}" if kind == "contradiction" else f"O-{j}"
        out.append(
            f"FL-{i} — {kind}: Flaw {i} found in the review\n`reviewed` · hostile reviewer · 2026-12-13\n"
            f"The body says what is wrong and where.\n*targets:* {targets}"
        )
    return out


def big_idea(repo: Repo, lines: int = 1000, idea_id: str = "IDEA-001", flaw_count: int = 0) -> int:
    """One idea of about `lines` lines: questions, options, insights, requirements and risks,
    linked to each other, and `flaw_count` open Flaws, written by hand and adopted."""
    n = max(1, (lines - 5 * flaw_count) // 25)
    text = make_idea(
        id=idea_id,
        title="A large idea",
        update_count=4,
        R=[f"R-{i} — Requirement {i} says the jobs must finish within window {i}" for i in range(1, n + 1)],
        A=[f"A-{i} — Assumption {i} about the vendor\n`assumed` · - · 2026-12-13" for i in range(1, n + 1)],
        Q=[f"Q-{i} — Which layer handles case {i}?" for i in range(1, n + 1)],
        O=[f"O-{i} — Option {i} retries in the job layer\n*addresses:* Q-{i}\n*meets:* R-{i}" for i in range(1, n + 1)],
        I=[
            f"I-{i} — Insight {i} from the logs\n`discovered` · logs/{i}.txt · 2026-12-13\n"
            f"The body explains insight {i} in a sentence or two.\n*narrows:* A-{i}"
            for i in range(1, n + 1)
        ],
        CN=[f"CN-{i} — Conclusion {i}\n*rests on:* I-{i}" for i in range(1, n // 4 + 1)],
        RK=[f"RK-{i} — Risk {i}\n*threatens:* O-{i}" for i in range(1, n + 1)],
        FL=flaws(n, flaw_count),
    )
    repo.write_raw(idea_id, text)
    code, out, _ = repo.run("adopt", idea_id)
    assert code == 0, out
    return text.count("\n")


def big_staging(items: int = 50) -> str:
    """A report of `items` imported entries and changes for a target from `big_idea`:
    insights, options, questions and a few `cite` changes."""
    prov = "`imported` · docs/source.md, lines {a}-{b} · 2026-12-15"
    out: list[str] = []
    for i in range(1, items - 3):
        kind = ("I", "O", "Q")[i % 3]
        j = (i - 1) % 30 + 1
        tail = {"I": f"*supports:* A-{j}", "O": f"*addresses:* Q-{j}", "Q": f"*narrows:* R-{j}"}[kind]
        out.append(
            f"**{kind}-new{i} — Imported claim number {i} about the vendor and the jobs**\n"
            f"{prov.format(a=i * 3, b=i * 3 + 2)}\n{tail}\n"
        )
    out.extend(f"**cite R-{i}** · docs/source.md, lines {i}-{i + 1}\n" for i in range(1, 5))
    return "\n".join(out)


def release2_folder(repo: Repo, ideas: int = 100, conflicts: int = 10) -> None:
    """`ideas` release 2 idea files, committed, `conflicts` of them with an open conflict (a
    `contradicts` link between two standing entries), for timing the migration."""
    for n in range(1, ideas + 1):
        link = "\n*contradicts:* CN-1" if n <= conflicts else ""
        repo.write_raw(
            f"IDEA-{n:03d}",
            make_idea(
                id=f"IDEA-{n:03d}",
                title=f"Idea number {n}",
                migrated=False,
                Q=[f"Q-{i} — Question {i}?" for i in range(1, 6)],
                I=[f"I-1 — Insight 1{link}", *(f"I-{i} — Insight {i}" for i in range(2, 6))],
                CN=["CN-1 — Conclusion 1\n*rests on:* I-2"],
            ),
        )
    subprocess.run(["git", "-C", str(repo.root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(repo.root), "commit", "-q", "-m", "release 2"], check=True)
