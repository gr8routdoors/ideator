"""Gather reviewer outputs per bundle into blind scoring sheets (Phase 0, release 4).

usage: collect.py <out-dir> <sheet-dir> <bundle>...
Writes <sheet-dir>/<bundle>.sheet.md (findings of every run, shuffled, labelled F1..Fn,
reviewer and run hidden) and <sheet-dir>/blind-map.json (label -> file, reviewer, run).
"""
import json, pathlib, random, re, sys

out, sheets = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
sheets.mkdir(parents=True, exist_ok=True)
mp = json.loads((sheets / "blind-map.json").read_text()) if (sheets / "blind-map.json").exists() else {}
FIND = re.compile(r"^\s*(?:[-*]\s*)?(\S.*?)\s\|\s(.+?)\s\|\s(.+)$")
for bundle in sys.argv[3:]:
    rows = []
    for f in sorted(out.glob(f"{bundle}.*.md")):
        _, reviewer, run, _ = f.name[len(bundle):].split(".")
        for line in f.read_text().splitlines():
            m = FIND.match(line)
            if m and not line.lstrip().startswith("|"):
                rows.append((reviewer, run, line.strip().lstrip("-* ")))
    rnd = random.Random(bundle)
    runs = sorted({(r, n) for r, n, _ in rows})
    rnd.shuffle(runs)
    labels = {rn: f"R{i+1}" for i, rn in enumerate(runs)}
    body, mp[bundle] = [], {}
    k = 0
    for rn in runs:
        body.append(f"\n## Run {labels[rn]}\n")
        for r, n, line in rows:
            if (r, n) == rn:
                k += 1
                body.append(f"F{k}. {line}")
                mp[bundle][f"F{k}"] = {"reviewer": r, "run": n, "label": labels[rn]}
    (sheets / f"{bundle}.sheet.md").write_text(f"# Findings to score: {bundle}\n" + "\n".join(body) + "\n")
(sheets / "blind-map.json").write_text(json.dumps(mp, indent=1))
