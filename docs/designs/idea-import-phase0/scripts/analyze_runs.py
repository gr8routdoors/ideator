"""Summarize Prototype 2 reviewer runs: findings lines, form, tokens, time.

Usage: analyze_runs.py  -> writes p2/runs-summary.json and prints a table.
Classification of each finding line is in p2/classification.json (written by hand after
reading the lines; missing lines are printed as UNCLASSIFIED).
"""
import json
import re
import sys
from pathlib import Path

P0 = Path(__file__).resolve().parent.parent
RUNS = P0 / "p2" / "runs"
CLS = P0 / "p2" / "classification.json"
FORM = re.compile(r"^`?([^|`]+?) \| ([^|]+) \| ([^|]+?)`?$")


def finding_lines(text):
    out = []
    for raw in text.splitlines():
        l = raw.strip()
        if l.startswith("```") or not l:
            continue
        l2 = re.sub(r"^[-*]\s+", "", l)
        if l2.count(" | ") >= 2 or l2.count("|") >= 2:
            out.append(l2)
    return out


def form_check(text):
    """kept: the findings can be taken out unchanged as lines of exactly three parts, or the output
    says exactly `No findings.` ("The reviewer": the persona may answer in its own shape; the agent
    passes only lines in the findings form). strict: also nothing else but at most one verdict line,
    as the standard's output rule asks."""
    lines = [l.strip() for l in text.strip().splitlines() if l.strip()]
    fl = finding_lines(text)
    bad = [l for l in fl if not (FORM.match(l) and l.count(" | ") == 2)]
    nofind = any(l.strip("`*") == "No findings." for l in lines)
    kept = (not bad) and (bool(fl) or nofind)
    other = [l for l in lines if not l.startswith("```") and re.sub(r"^[-*]\s+", "", l) not in fl
             and l.strip("`*") != "No findings."]
    fences = any(l.startswith("```") for l in lines)
    return {"kept": kept, "strict": kept and len(other) <= 1 and not fences,
            "no_findings": nofind and not fl, "other_lines": len(other), "bad_lines": len(bad)}


def tokens(d):
    mu = d.get("modelUsage", {})
    tin = sum(v["inputTokens"] + v["cacheReadInputTokens"] + v["cacheCreationInputTokens"] for v in mu.values())
    tout = sum(v["outputTokens"] for v in mu.values())
    return tin, tout, sorted(mu)


def main():
    cls = json.loads(CLS.read_text()) if CLS.exists() else {}
    rows = []
    for f in sorted(RUNS.glob("*.json")):
        d = json.loads(f.read_text())
        j = d["_job"]
        text = d.get("result", "")
        tin, tout, models = tokens(d)
        fl = finding_lines(text)
        labels = [cls.get(f.stem, {}).get(str(i), "UNCLASSIFIED") for i in range(len(fl))]
        rows.append({"run": f.stem, "bundle": j["bundle"], "model": j["model"], "n": j["run"],
                     "wall_s": j["wall_s"], "duration_ms": d.get("duration_ms"), "turns": d.get("num_turns"),
                     "in": tin, "out": tout, "models": models, "denials": len(d.get("permission_denials", [])),
                     "form": form_check(text), "lines": fl, "labels": labels,
                     "is_error": d.get("is_error")})
    (P0 / "p2" / "runs-summary.json").write_text(json.dumps(rows, indent=1))
    for r in rows:
        print(f"{r['run']:50} {r['wall_s']:6} in={r['in']:7} out={r['out']:6} kept={r['form']['kept']!s:5} "
              f"strict={r['form']['strict']!s:5} n={len(r['lines'])} {r['labels']}")
    if "-v" in sys.argv:
        for r in rows:
            print("\n##", r["run"])
            for i, l in enumerate(r["lines"]):
                print(f"  [{i}] {l}")


if __name__ == "__main__":
    main()
