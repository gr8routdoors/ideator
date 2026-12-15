"""Build the Prototype 2 review bundles.

For each idea: four quick bundles (each change recorded through the release 1 writer on the
quick base, then bundled by hand in the layout of "The bundle"), and one full bundle of the
idea with the full check's planted problems.
"""
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bundlelib as B  # noqa: E402
from build_ideas import build  # noqa: E402

P0 = HERE.parent
OUT = P0 / "p2" / "bundles"
SCRATCH = Path("/tmp/claude-0/s/580851114619/scratchpad/bb")
TRANSCRIPT_DOC = "docs/meetings/2026-12-10-retries.md"
TRANSCRIPT = (P0 / "fixtures" / "2026-12-10-retries.md").read_text()

CHANGES = {
    "IDEA-001": {
        "mod": HERE / "idea1_reports.py",
        "clean": """**O-new1 — Page the data platform on-call when the job fails at 02:30, and copy SRE.**
`stated` · Priya · 2026-12-15
Data platform owns the job; SRE owns the vendor's network path.
*addresses:* Q-8
""",
        "contra-insight": """**O-new1 — Wrap the vendor client in a subclass that catches its retries, because its built-in retries cannot be switched off.**
`stated` · Sam · 2026-12-15
*addresses:* IDEA-001
""",
        "recorded-contra": """**I-new1 — The vendor client in use retries 429 responses with exponential backoff starting at 500 milliseconds.**
`discovered` · vendor/client.py at commit 7f3a2c1, after the 2026-12-14 upgrade · 2026-12-15
*contradicts:* I-2
""",
        "imported-overreach": """**I-new1 — Every version of the vendor client retries a 429 three times with a fixed one-second delay, and none can back off.**
`imported` · docs/meetings/2026-12-10-retries.md, 00:04:59 Sam · 2026-12-15
""",
    },
    "IDEA-002": {
        "mod": HERE / "idea2_reports.py",
        "clean": """**O-new1 — Data platform owns the stream out of hours, and the CRM team is the escalation in business hours.**
`stated` · Priya · 2026-12-15
*addresses:* Q-19
""",
        "contra-insight": """**O-new1 — Ask the CRM team to add a way to mark records not yet enriched, since the CRM cannot show that today.**
`stated` · Kenji · 2026-12-15
*addresses:* IDEA-002
""",
        "recorded-contra": """**I-new1 — The tracing backend's quota for this team is 200,000 spans a day since the December budget cut.**
`discovered` · observability team quota page, updated 2026-12-15 · 2026-12-15
*contradicts:* I-35
""",
        "imported-overreach": """**I-new1 — The vendor's 429 responses are caused by its other customers starting their nightly jobs at 02:00.**
`imported` · docs/meetings/2026-12-10-retries.md, 00:04:11 Lena · 2026-12-15
""",
    },
}

CHECK_NO = {"clean": 4, "contra-insight": 4, "recorded-contra": 4, "imported-overreach": 1}


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    sizes = {}
    for idea_id, spec in CHANGES.items():
        mod = str(spec["mod"])
        for kind in ("clean", "contra-insight", "recorded-contra", "imported-overreach"):
            path, assigned = build(mod, SCRATCH / f"{idea_id}-{kind}", idea_id,
                                   extra=[("X", False, spec[kind])])
            idea = B.load(path)
            new_id = list(assigned["X"].values())[0]
            if kind == "imported-overreach":
                # A staging file's bundle: the staged entry under its placeholder, target IDEA's core.
                ph = "I-new1"
                rename = lambda l, a=new_id, b=ph: re.sub(rf"\b{a}\b", b, l)  # noqa: E731
                text, parts = B.quick_bundle(
                    idea, CHECK_NO[kind], "IMPORT-001", [("NEW", new_id)],
                    sources=[(TRANSCRIPT_DOC, idea.get(new_id).provenance.source.split(", ", 1)[1],
                              ph, TRANSCRIPT)],
                    rename=rename)
            else:
                text, parts = B.quick_bundle(idea, CHECK_NO[kind], idea_id, [("NEW", new_id)])
            name = f"{idea_id}-quick-{kind}.md"
            (OUT / name).write_text(text)
            sizes[name] = {"lines": text.count("\n"), "bytes": len(text.encode()),
                           "new": new_id, "linked": parts["linked"], "core_entries": len(parts["core"]),
                           "idea_lines": path.read_text().count("\n")}
        full_path, _ = build(mod, SCRATCH / f"{idea_id}-full", idea_id, plant=True)
        text = B.full_bundle(full_path.read_text(), 6, idea_id)
        name = f"{idea_id}-full.md"
        (OUT / name).write_text(text)
        sizes[name] = {"lines": text.count("\n"), "bytes": len(text.encode()),
                       "idea_lines": full_path.read_text().count("\n")}
    # Parts 1-3 of each quick bundle against the full bundle's file (the 60% rule of "Bundle size").
    for name, s in sizes.items():
        if "-quick-" in name:
            t = (OUT / name).read_text()
            parts13 = t.split("## Source passages")[0].count("\n")
            s["parts_1_3_lines"] = parts13
            s["share_of_idea"] = round(parts13 / s["idea_lines"], 2)
    (OUT / "sizes.json").write_text(json.dumps(sizes, indent=1))
    for k, v in sizes.items():
        print(k, v)


if __name__ == "__main__":
    main()
