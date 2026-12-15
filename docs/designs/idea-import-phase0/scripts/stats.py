"""Aggregate p2/runs-summary.json per bundle and model (run analyze_runs.py first)."""
import json
import statistics as st
from collections import defaultdict
from pathlib import Path

P0 = Path(__file__).resolve().parent.parent
rows = json.loads((P0 / "p2" / "runs-summary.json").read_text())
PLANTED = {"contra-insight", "imported-overreach", "full"}
g = defaultdict(list)
for r in rows:
    g[(r["bundle"].replace(".md", ""), r["model"])].append(r)
print("| Bundle | Model | Runs | Planted caught | False findings | Recorded contradiction reported | Other valid | Form kept (extractable / strict) | Tokens in, mean | Tokens out, mean | Wall s, mean (min–max) |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for (b, m), rs in sorted(g.items()):
    kind = b.split("-", 3)[-1] if "-quick-" in b else "full"
    labels = [l for r in rs for l in r["labels"]]
    caught = sum(1 for r in rs if any(l.startswith("P") for l in r["labels"]))
    caught_s = f"{caught}/{len(rs)}" if kind in PLANTED else "n/a"
    rc = sum(1 for l in labels if l.startswith("RC"))
    f = sum(1 for l in labels if l.startswith("F"))
    v = sum(1 for l in labels if l.startswith(("V", "D")))
    kept = sum(r["form"]["kept"] for r in rs)
    strict = sum(r["form"]["strict"] for r in rs)
    w = [r["wall_s"] for r in rs]
    print(f"| {b} | {m} | {len(rs)} | {caught_s} | {f} | {rc if kind == 'recorded-contra' else 'n/a'} | {v} | {kept}/{len(rs)} / {strict}/{len(rs)} "
          f"| {round(st.mean(r['in'] for r in rs)):,} | {round(st.mean(r['out'] for r in rs)):,} | {st.mean(w):.1f} ({min(w)}–{max(w)}) |")
