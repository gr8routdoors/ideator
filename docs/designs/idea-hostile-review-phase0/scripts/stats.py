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
# Real documents: (reviewable key rows, catches needed). The second (hostile-draft) was added for
# the rerun with the plugin's own persona (OQ11); its bar is half its 27 reviewable rows, rounded up.
REALS = {"import-draft": ({f"R{i}" for i in range(1, 21)}, 10), "hostile-draft": ({f"R{i}" for i in range(1, 28)}, 14)}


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
    for doc in list(SYN) + list(REALS):
        lines, cls = load(doc)
        if lines:
            all_runs[doc] = run_stats(lines, cls)
    for doc, (rows, _) in REALS.items():
        for r in all_runs.get(doc, {}).values():
            r["caught"] = [c for c in r["caught"] if c in rows]
            r["n_caught"] = len(r["caught"])
    verdict = {}
    for model in ("opus", "sonnet", "haiku"):
        syn = [r for d in SYN if d in all_runs for r in all_runs[d].values() if r["model"] == model and r["sources"]]
        if not syn:
            continue
        caught_pct = sum(r["n_caught"] / 15 for r in syn) / len(syn) * 100
        false_avg = sum(r["false"] for r in syn) / len(syn)
        tr = [r["targets_right_pct"] for r in syn if r["targets_right_pct"] is not None]
        tr_avg = sum(tr) / len(tr) if tr else 0
        v = {"runs": len(syn), "caught_pct": round(caught_pct, 1), "false_per_run": round(false_avg, 2),
             "targets_right_pct": round(tr_avg, 1), "real": {}}
        ok = caught_pct >= 80 and false_avg <= 3 and tr_avg >= 90
        for doc, (_, need) in REALS.items():
            real = [r for r in all_runs.get(doc, {}).values() if r["model"] == model and r["sources"]]
            if not real:
                continue
            avg = sum(r["n_caught"] for r in real) / len(real)
            v["real"][doc] = {"caught_avg": round(avg, 1), "needed": need, "runs": [r["n_caught"] for r in sorted(real, key=lambda r: r["wall_s"] * 0)],
                              "false_per_run": round(sum(r["false"] for r in real) / len(real), 1)}
            ok = ok and avg >= need
        v["pass"] = ok and bool(v["real"])
        verdict[model] = v
    (P0 / os.environ.get("RUNS_DIR", "runs") / "stats.json").write_text(json.dumps({"runs": all_runs, "verdict": verdict}, indent=1) + "\n")
    md = ["| Run | Flaws | Caught | False | Real, unplanted | Targets right | Tokens in+out | Time (s) |", "|---|---|---|---|---|---|---|---|"]
    for doc, rs in all_runs.items():
        for run, r in sorted(rs.items()):
            md.append(f"| {run} | {r['flaws']} | {r['n_caught']} | {r['false']} | {r['real_unplanted']} | "
                      f"{r['targets_right_pct']}% | {r['tokens_in']:,}+{r['tokens_out']:,} | {r['wall_s']} |")
    md += ["", "| Model | Runs (synthetic, with sources) | Planted caught | False per run | Targets right | Real drafts: caught avg (needed), false per run | Pass |", "|---|---|---|---|---|---|---|"]
    for m, v in verdict.items():
        real = "; ".join(f"{d}: {x['caught_avg']} ({x['needed']}), {x['false_per_run']} false" for d, x in v["real"].items())
        md.append(f"| {m} | {v['runs']} | {v['caught_pct']}% | {v['false_per_run']} | {v['targets_right_pct']}% | "
                  f"{real} | {'yes' if v['pass'] else 'no'} |")
    (P0 / os.environ.get("RUNS_DIR", "runs") / "stats.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
