"""Release 4 critic rounds: per-run and per-reviewer scores from runs/<doc>.<batch>.{lines,classification}.json.

Usage: stats.py -> runs/stats.json and prints a table. A run's reviewer comes from runs/blind-map.json.
Caught = distinct key rows (reviewable rows only for real drafts); false = Flaws judged false that are
not duplicates. Form rows (reason starting "form row") count as neither, as the key says.
"""
import json
from collections import defaultdict
from pathlib import Path

R4 = Path(__file__).resolve().parent.parent
ROWS = {"notify": {f"P{i}" for i in range(1, 16)}, "ledger": {f"P{i}" for i in range(1, 16)},
        "import-draft": {f"R{i}" for i in range(1, 21)}, "hostile-draft": {f"R{i}" for i in range(1, 28)}}


def main():
    bmap = json.loads((R4 / "runs" / "blind-map.json").read_text())
    runs = {}
    for cp in sorted((R4 / "runs").glob("*.classification.json")):
        doc, batch = cp.name.split(".")[:2]
        cls = json.loads(cp.read_text())
        for bid, recs in cls.items():
            real_run = bmap[bid]
            caught, false, real, form, dup = set(), 0, 0, 0, 0
            for x in recs:
                if x.get("duplicate"):
                    dup += 1
                    continue
                if x.get("match"):
                    caught |= {p for p in (x["match"], x.get("also")) if p and p in ROWS[doc]}
                elif x.get("verdict") == "false":
                    false += 1
                elif (x.get("reason") or "").lower().startswith("form row"):
                    form += 1
                else:
                    real += 1
            meta = json.loads((R4 / "runs" / f"{real_run}.json").read_text())
            runs[real_run] = {"doc": doc, "reviewer": real_run.split(".")[1], "blind_id": bid,
                              "flaws": len(recs), "caught": sorted(caught, key=lambda s: int(s[1:])),
                              "n_caught": len(caught), "false": false, "real_unkeyed": real,
                              "form_rows": form, "duplicates": dup,
                              "subagent_tokens": meta.get("subagent_tokens"), "wall_s": meta.get("wall_s")}
    agg = defaultdict(list)
    for r in runs.values():
        agg[(r["doc"], r["reviewer"])].append(r)
    summary = {}
    for (doc, rev), rs in sorted(agg.items()):
        n = len(rs)
        summary[f"{doc}/{rev}"] = {"runs": n, "caught_avg": round(sum(r["n_caught"] for r in rs) / n, 1),
                                   "caught": [r["n_caught"] for r in rs],
                                   "false_avg": round(sum(r["false"] for r in rs) / n, 1),
                                   "false": [r["false"] for r in rs],
                                   "tokens_avg": round(sum(r["subagent_tokens"] or 0 for r in rs) / n)}
    (R4 / "runs" / "stats.json").write_text(json.dumps({"runs": runs, "summary": summary}, indent=1))
    for k, v in summary.items():
        print(f"{k:28} n={v['runs']} caught {v['caught_avg']:5} {v['caught']}  false {v['false_avg']:5} {v['false']}  tokens {v['tokens_avg']}")
    print()
    for k, r in sorted(runs.items()):
        if r["doc"] in ("import-draft", "hostile-draft"):
            print(k, " ".join(r["caught"]))


if __name__ == "__main__":
    main()
