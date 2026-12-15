"""Fixtures for the timing tests: 100 ideas and a repository of 100,000 tracked files."""

import subprocess

from tests.helpers import make_idea


def populate(repo, ideas=100, files=100_000):
    src = repo.root / "src"
    for d in range(files // 1000):
        sub = src / f"d{d:03d}"
        sub.mkdir(parents=True)
        for f in range(1000):
            (sub / f"f{f:04d}.txt").write_text(f"file {d}-{f}\n" + ("mentions IDEA-007\n" if f == 7 else ""))
    for n in range(1, ideas + 1):
        repo.write_raw(f"IDEA-{n:03d}", make_idea(
            id=f"IDEA-{n:03d}", title=f"Idea number {n}", update_count=4, reports_since_progress=n % 5,
            Q=[f"Q-{i} — Question {i}?" for i in range(1, 6)],
            I=[f"I-{i} — Insight {i}\n`discovered` · src/x.py · 2026-12-13\n*narrows:* Q-1" for i in range(1, 6)],
            RK=["RK-1 — A risk\n*threatens:* I-1"]))
    subprocess.run(["git", "-C", str(repo.root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(repo.root), "commit", "-q", "-m", "perf"], check=True)
    code, out, _ = repo.run("select", "IDEA-050")
    assert code == 0, out
