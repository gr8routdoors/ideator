"""Check the bundles against their keys: every bundle has a key and the reverse, every entry a
key names (item, also_ok_items, must_not_report items) is in its bundle, a quick bundle holds
each planted item under "The change", and every bundle is the kind its key says.

Usage: python3 verify.py   (prints problems; exit status 1 when there are any)
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p0lib as L  # noqa: E402


def main() -> list[str]:
    problems = []
    bundles = {p.stem: p for p in L.BUNDLES.glob("*.md")}
    keys = {p.name[: -len(".key.json")]: p for p in L.KEYS.glob("*.key.json")}
    for n in sorted(set(bundles) ^ set(keys)):
        problems.append(f"{n}: bundle without key, or key without bundle")
    for n in sorted(set(bundles) & set(keys)):
        text = bundles[n].read_text(encoding="utf-8")
        key = json.loads(keys[n].read_text(encoding="utf-8"))
        kind = re.match(r"# Check \d+ of [A-Z]+-\d+: (quick|full)\n", text)
        if not kind or kind.group(1) != key["kind"]:
            problems.append(f"{n}: the bundle's kind is not the key's {key['kind']}")
        change = text.split("## Linked entries")[0] if key["kind"] == "quick" else text
        for p in key["planted"]:
            for ident in [p["item"]] + p["also_ok_items"]:
                if ident != "file" and not re.search(rf"^\*\*{re.escape(ident)} — ", text, re.MULTILINE):
                    problems.append(f"{n}: {p['id']} names {ident}, which no entry of the bundle heads")
            if not re.search(rf"^\*\*{re.escape(p['item'])} — ", change, re.MULTILINE):
                problems.append(f"{n}: {p['id']}'s item {p['item']} is not under The change")
        for m in key["must_not_report"]:
            if m["item"] != "file" and not re.search(rf"\b{re.escape(m['item'])}\b", text):
                problems.append(f"{n}: {m['id']} names {m['item']}, which is not in the bundle")
        if key["kind"] == "quick" and len(key["planted"]) > 1:
            problems.append(f"{n}: a quick bundle with more than one planted problem")
    for p in problems:
        print(p)
    return problems


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
