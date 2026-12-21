"""Rebuild every Phase 0 check bundle and its key, then bundles.json and build-info.json.

Usage: python3 build_all.py
Scratch repositories go under /tmp/p0build/; nothing outside this folder of the repository
is written. Runs the current writer (plugins/idea/bin/idea) only.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p0lib as L  # noqa: E402
import build_r2  # noqa: E402
import build_tuning  # noqa: E402
import build_heldout  # noqa: E402
import verify  # noqa: E402


def main() -> None:
    for d in (L.BUNDLES, L.KEYS):
        d.mkdir(parents=True, exist_ok=True)
    for p in list(L.BUNDLES.glob("*.md")) + list(L.KEYS.glob("*.key.json")):
        p.unlink()
    rows = []
    for mod in (build_r2, build_tuning, build_heldout):
        r = mod.main()
        mod.keys(r)
        rows += r
    order = {"r2": 0, "tuning": 1, "heldout": 2}
    rows.sort(key=lambda r: (order[r["set"]], r["name"]))
    listing = [{"name": r["name"], "set": r["set"], "kind": r["kind"], "path": r["path"], "lines": r["lines"],
                "bytes": r["bytes"]} for r in rows]
    (L.P0 / "bundles.json").write_text(json.dumps(listing, indent=1) + "\n", encoding="utf-8")
    info = {"bundles": [{k: r[k] for k in ("name", "writer_check", "writer_bundle", "idea_lines", "new")
                         if k in r} | ({"staging": r["staging"]} if "staging" in r else {}) for r in rows],
            "idea_check": L.CHECKS,
            "writer_calls": len(L.LOG), "refused_calls": [c for c in L.LOG if not c["ok"]]}
    (L.P0 / "build-info.json").write_text(json.dumps(info, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    problems = verify.main()
    for r in listing:
        print(f"{r['name']:40} {r['set']:8} {r['kind']:5} {r['lines']:5} {r['bytes']:6}")
    if problems:
        sys.exit("\n".join(problems))


if __name__ == "__main__":
    main()
