"""Phase 0 statistics and the decision rule (idea-hostile-review.md, "Phase 0: Prototypes").

Usage: stats.py  -> runs/stats.json and runs/stats.md, from runs/<doc>.lines.json and
runs/<doc>.classification.json for each document scored.
Synthetic documents (notify, ledger): planted problems caught (distinct P), false Flaws per run,
targets right among caught. Real document (import-draft): reviewable recorded issues caught.
"""
import json
import os
import re
from collections import defaultdict
from pathlib import Path

P0 = Path(__file__).resolve().parent.parent
SYN = {"notify": 15, "ledger": 15}
REAL = "import-draft"


def load(doc):
    lp, cp = P0 / os.environ.get("RUNS_DIR", "runs") / f"{doc}.lines.json", P0 / os.environ.get("RUNS_DIR", "runs") / f"{doc}.classification.json"
    if not (lp.exists() and cp.exists()):
        return None, None
    return json.loads(lp.read_text()), json.loads(cp.read_text())


def run_stats(lines, cls):
    out = {}
    for run, rec in lines.items():
        c = cls.get(run, [])
        caught, tright, typeright = set(), 0, 0
        false = real = dup = 0
        for x in c:
            if x.get("duplicate"):
                dup += 1
                continue
            if x.get("match"):
                for p in [x["match"]] + ([x["also"]] if x.get("also") else []):
                    if p not in caught:
                        caught.add(p)
                tright += bool(x.get("targets_right"))
                typeright += bool(x.get("type_right"))
            elif x.get("verdict") == "false":
                false += 1
            else:
                real += 1
        matched = sum(1 for x in c if x.get("match") and not x.get("duplicate"))
        out[run] = {"model": rec["model"], "sources": "nosrc" not in rec["bundle"], "flaws": len(rec["flaws"]),
                    "left_out": len(rec["left_out"]), "caught": sorted(caught), "n_caught": len(caught),
                    "false": false, "real_unplanted": real, "duplicates": dup,
                    "targets_right_pct": round(100 * tright / matched) if matched else None,
                    "type_right_pct": round(100 * typeright / matched) if matched else None,
                    "tokens_in": rec["tokens_in"], "tokens_out": rec["tokens_out"],
                    "cost_usd": rec["cost_usd"], "wall_s": rec["wall_s"]}
    return out


def main():
    all_runs = {}
    for doc in list(SYN) + [REAL]:
        lines, cls = load(doc)
        if lines:
            all_runs[doc] = run_stats(lines, cls)
    verdict = {}
    for model in ("opus", "sonnet", "haiku"):
        syn = [r for d in SYN if d in all_runs for r in all_runs[d].values() if r["model"] == model and r["sources"]]
        if not syn:
            continue
        caught_pct = sum(r["n_caught"] / 15 for r in syn) / len(syn) * 100
        false_avg = sum(r["false"] for r in syn) / len(syn)
        tr = [r["targets_right_pct"] for r in syn if r["targets_right_pct"] is not None]
        tr_avg = sum(tr) / len(tr) if tr else 0
        real = [r for r in all_runs.get(REAL, {}).values() if r["model"] == model and r["sources"]]
        key = (P0 / "keys" / f"{REAL}.key.md").read_text() if real else ""
        need = None
        if real:
            n_review = len(set(re.findall(r"^\|\s*(R\d+)\s*\|", key, re.M)) & {f"R{i}" for i in range(1, 21)}) or 20
            need = n_review / 2
            real_avg = sum(r["n_caught"] for r in real) / len(real)
        v = {"runs": len(syn), "caught_pct": round(caught_pct, 1), "false_per_run": round(false_avg, 2),
             "targets_right_pct": round(tr_avg, 1),
             "real_caught_avg": round(real_avg, 1) if real else None, "real_needed": need}
        v["pass"] = (caught_pct >= 80 and false_avg <= 3 and tr_avg >= 90 and (real_avg >= need if real else False))
        verdict[model] = v
    (P0 / os.environ.get("RUNS_DIR", "runs") / "stats.json").write_text(json.dumps({"runs": all_runs, "verdict": verdict}, indent=1) + "\n")
    md = ["| Run | Flaws | Caught | False | Real, unplanted | Targets right | Tokens in+out | Time (s) |", "|---|---|---|---|---|---|---|---|"]
    for doc, rs in all_runs.items():
        for run, r in sorted(rs.items()):
            md.append(f"| {run} | {r['flaws']} | {r['n_caught']} | {r['false']} | {r['real_unplanted']} | "
                      f"{r['targets_right_pct']}% | {r['tokens_in']:,}+{r['tokens_out']:,} | {r['wall_s']} |")
    md += ["", "| Model | Runs (synthetic, with sources) | Planted caught | False per run | Targets right | Real draft: caught (needed) | Pass |", "|---|---|---|---|---|---|---|"]
    for m, v in verdict.items():
        md.append(f"| {m} | {v['runs']} | {v['caught_pct']}% | {v['false_per_run']} | {v['targets_right_pct']}% | "
                  f"{v['real_caught_avg']} ({v['real_needed']}) | {'yes' if v['pass'] else 'no'} |")
    (P0 / os.environ.get("RUNS_DIR", "runs") / "stats.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
