"""Run EGM's comprehension persona on review bundles with `claude -p`, in parallel.

Usage: run_reviewer.py <parallel> <job> [<job> ...]
A job is <bundle file name>:<model>:<run number>. Raw JSON results go to p2/runs/.
The reviewer runs in an empty scratch git repository, so no project CLAUDE.md is loaded;
it may only Read (the bundle, the standard draft and the persona are absolute paths).
"""
import concurrent.futures as cf
import json
import subprocess
import sys
import time
from pathlib import Path

P0 = Path(__file__).resolve().parent.parent
BUNDLES = P0 / "p2" / "bundles"
RUNS = P0 / "p2" / "runs"
STANDARD = P0 / "standard-draft.md"
PERSONA = Path("/home/user/ideator/.claude/skills/egm/agents/comprehension.md")
CWD = Path("/tmp/claude-0/s/580851114619/scratchpad/rv")

PROMPT = """Read {persona} and act as the reviewer it describes, in Mode: REVIEW.
Bundle: {bundle}
Standard: {standard}
Follow the standard's section "{section}"."""


def run(job):
    name, model, n = job.split(":")
    bundle = BUNDLES / name
    section = "Quick consistency check" if "-quick-" in name else "For the reviewer"
    prompt = PROMPT.format(persona=PERSONA, bundle=bundle, standard=STANDARD, section=section)
    out = RUNS / f"{bundle.stem}.{model}.{n}.json"
    if out.exists():
        return job, "skipped"
    cmd = ["claude", "-p", prompt, "--model", model, "--allowedTools", "Read", "--output-format", "json"]
    t0 = time.time()
    r = subprocess.run(cmd, cwd=CWD, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=1500)
    wall = time.time() - t0
    try:
        d = json.loads(r.stdout)
    except Exception:
        d = {"raw_stdout": r.stdout[-4000:], "stderr": r.stderr[-4000:]}
    d["_job"] = {"bundle": name, "model": model, "run": int(n), "wall_s": round(wall, 1), "prompt": prompt}
    out.write_text(json.dumps(d, indent=1))
    return job, round(wall, 1)


if __name__ == "__main__":
    RUNS.mkdir(parents=True, exist_ok=True)
    CWD.mkdir(parents=True, exist_ok=True)
    par = int(sys.argv[1])
    with cf.ThreadPoolExecutor(par) as ex:
        for job, res in ex.map(run, sys.argv[2:]):
            print(job, res, flush=True)
