"""Per reviewer and run: catches, recorded problems reported, valid outside the key, false (Phase 0)."""
import collections, json, pathlib, sys

sheets, scores, keys = map(pathlib.Path, sys.argv[1:4])
mp = json.loads((sheets / "blind-map.json").read_text())
tot = collections.defaultdict(lambda: collections.Counter())
for f in sorted(scores.glob("*.json")):
    d = json.loads(f.read_text()); b = d["bundle"]
    planted = len(json.loads((keys / f"{b}.key.json").read_text())["planted"])
    per = collections.defaultdict(lambda: {"K": set(), "N": 0, "V": 0, "F": 0, "D": 0})
    for fid, s in d["scores"].items():
        m = mp[b][fid]; c = per[(m["reviewer"], m["run"])]; v = s["s"]
        if v.startswith("K"): c["K"].add(v)
        else: c[v[0]] += 1
    print(f"\n{b} (planted {planted})")
    for (r, n), c in sorted(per.items()):
        print(f"  {r:9} run {n}: caught {len(c['K'])}/{planted} {sorted(c['K'])}  recorded {c['N']}  valid {c['V']}  false {c['F']}  dup {c['D']}")
        t = tot[r]; t["runs"] += 1; t["caught"] += len(c["K"]); t["planted"] += planted
        for k in "NVFD": t[k] += c[k]
print("\nTotals (sum over runs, and mean per bundle run)")
for r, t in tot.items():
    n = t["runs"]
    print(f"  {r:9} runs {n}: caught {t['caught']}/{t['planted']}  recorded {t['N']}  valid {t['V']} ({t['V']/n:.1f}/run)  false {t['F']} ({t['F']/n:.1f}/run)")
