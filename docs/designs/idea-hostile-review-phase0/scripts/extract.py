"""Extract Flaw lines from hostile reviewer runs, as the agent would (hostile step 5).

Usage: extract.py <doc>   (e.g. notify) -> runs/<doc>.lines.json
Each run gets: lines in the form (type | targets | headline | explanation), lines left out and why,
tokens and wall time. Targets are checked against the live entry IDs of the fixture idea.
"""
import json
import os
import re
import sys
from pathlib import Path

P0 = Path(__file__).resolve().parent.parent
TYPES = ("contradiction", "inconsistency", "error", "gap", "unsupported")
HEAD = re.compile(r"^\*\*([A-Z]+-\d+) — ", re.M)


def live_ids(idea_text):
    return set(HEAD.findall(idea_text))


def parse(text, ids):
    kept, left = [], []
    for raw in text.splitlines():
        l = re.sub(r"^[-*]\s+|^\d+\.\s+", "", raw.strip()).strip("`")
        if l.count("|") < 3:
            continue
        parts = [p.strip() for p in l.split("|")]
        if parts and parts[0] == "" :
            parts = parts[1:]
        if parts and parts[-1] == "":
            parts = parts[:-1]
        typ = parts[0].lower()
        if typ in ("type", "---", ":---") or set(typ) <= set("-: "):
            continue
        if len(parts) < 4:
            left.append({"line": l, "why": "not four fields"}); continue
        tg = [t.strip() for t in parts[1].split(",")] if parts[1] not in ("-", "") else []
        why = None
        if typ not in TYPES:
            why = f"type {typ!r}"
        elif any(t not in ids for t in tg):
            why = "target not an entry: " + ", ".join(t for t in tg if t not in ids)
        elif typ == "contradiction" and len(tg) != 2:
            why = "contradiction without two targets"
        elif typ in ("inconsistency", "error", "unsupported") and not tg:
            why = f"{typ} without a target"
        rec = {"type": typ, "targets": tg, "headline": parts[2], "explanation": " | ".join(parts[3:])}
        (left.append({**rec, "why": why}) if why else kept.append(rec))
    return kept, left


def tokens(d):
    mu = d.get("modelUsage", {})
    tin = sum(v.get("inputTokens", 0) + v.get("cacheReadInputTokens", 0) + v.get("cacheCreationInputTokens", 0) for v in mu.values())
    tout = sum(v.get("outputTokens", 0) for v in mu.values())
    return tin, tout


def main(doc):
    ids = live_ids((P0 / "ideas" / doc / "IDEA-001.md").read_text())
    out = {}
    for f in sorted((P0 / os.environ.get("RUNS_DIR", "runs")).glob(f"{doc}-*.json")):
        d = json.loads(f.read_text())
        text = d.get("result", "")
        kept, left = parse(text, ids)
        tin, tout = tokens(d)
        out[f.stem] = {"model": d["_job"]["model"], "bundle": d["_job"]["bundle"], "wall_s": d["_job"]["wall_s"],
                       "tokens_in": tin, "tokens_out": tout, "cost_usd": d.get("total_cost_usd"),
                       "no_flaws": "No flaws." in text, "error": d.get("is_error") or "raw_stdout" in d,
                       "flaws": kept, "left_out": left}
        print(f"{f.stem}: {len(kept)} Flaws, {len(left)} left out, {tin}+{tout} tokens, {d['_job']['wall_s']}s")
    (P0 / os.environ.get("RUNS_DIR", "runs") / f"{doc}.lines.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
