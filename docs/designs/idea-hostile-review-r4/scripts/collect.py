"""Collect reviewer outputs into lines files for blind scoring.

Usage: collect.py <doc> <batch>   reads /home/user/rv/out/<doc>.<reviewer>.<n>.md not yet collected,
gives each run a neutral id (<doc>-<batch>-<k>), writes runs/<doc>.<batch>.lines.json (what scorers see)
and appends the id -> run map to runs/blind-map.json (what scorers do not see).
Flaw lines are parsed with release 3 Phase 0's extract.parse (same rules, same live entry ids).
"""
import json, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
P0 = HERE.parent / "idea-hostile-review-phase0"
sys.path.insert(0, str(P0 / "scripts"))
from extract import parse, live_ids  # noqa: E402
OUT = Path("/home/user/rv/out")
RUNS = HERE / "runs"
RUNS.mkdir(exist_ok=True)
USAGE = {l.split("\t")[0]: (int(l.split("\t")[1]), float(l.split("\t")[2])) for l in Path("/home/user/rv/usage.tsv").read_text().splitlines() if l.strip()}

doc, batch = sys.argv[1], sys.argv[2]
mp = RUNS / "blind-map.json"
m = json.loads(mp.read_text()) if mp.exists() else {}
done = set(m.values())
ids = live_ids((P0 / "ideas" / doc / "IDEA-001.md").read_text())
files = [f for f in sorted(OUT.glob(f"{doc}.*.md")) if f.stem not in done]
random.Random(f"{doc}{batch}").shuffle(files)
lines = {}
for k, f in enumerate(files, 1):
    rid = f"{doc}-{batch}-{k}"
    kept, left = parse(f.read_text(), ids)
    lines[rid] = {"flaws": kept, "left_out": left}
    m[rid] = f.stem
    tok, wall = USAGE.get(f.stem, (None, None))
    (RUNS / f"{f.stem}.json").write_text(json.dumps({"run": f.stem, "blind_id": rid, "subagent_tokens": tok, "wall_s": wall, "result": f.read_text()}, indent=1) + "\n")
    print(rid, f.stem, len(kept), "kept", len(left), "left out")
(RUNS / f"{doc}.{batch}.lines.json").write_text(json.dumps(lines, indent=1) + "\n")
mp.write_text(json.dumps(m, indent=1) + "\n")
