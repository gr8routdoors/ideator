"""Measure the reviewer as a real subagent (Agent tool, egm:egm-comprehension), as the skill runs it.

One nested `claude -p` session starts six reviewers at once, in the foreground, and returns.
Each Agent tool result carries the subagent's usage (total_tokens, duration_ms), which leaves out
the `claude -p` main-session overhead that run_reviewer.py's numbers include.
Usage: subagent_tokens.py <out jsonl> [model]
With a model (the Sonnet rerun, 2026-12-16), the jobs are all eight quick bundles and both full
bundles, each once with that model.
"""
import json
import subprocess
import sys
from pathlib import Path

P0 = Path(__file__).resolve().parent.parent
B = P0 / "p2" / "bundles"
STD = P0 / "standard-draft.md"
JOBS = [("IDEA-001-quick-contra-insight.md", "opus"), ("IDEA-001-quick-contra-insight.md", "haiku"),
        ("IDEA-002-quick-contra-insight.md", "opus"), ("IDEA-002-quick-contra-insight.md", "haiku"),
        ("IDEA-001-full.md", "opus"), ("IDEA-002-full.md", "opus")]
if len(sys.argv) > 2:
    JOBS = [(f"{i}-quick-{k}.md", sys.argv[2]) for i in ("IDEA-001", "IDEA-002")
            for k in ("clean", "contra-insight", "recorded-contra", "imported-overreach")]
    JOBS += [("IDEA-001-full.md", sys.argv[2]), ("IDEA-002-full.md", sys.argv[2])]
WORDS = {6: "six", 10: "ten"}
parts = []
for i, (b, m) in enumerate(JOBS, 1):
    sec = "Quick consistency check" if "-quick-" in b else "For the reviewer"
    parts.append(f"{i}. model \"{m}\", description \"review {i}\", prompt:\n"
                 f"Mode: REVIEW. Review the bundle against the standard. Follow the standard's section \"{sec}\".\n"
                 f"Bundle: {B / b}\nStandard: {STD}\n")
prompt = (f"Start these {WORDS[len(JOBS)]} reviewers now, all in one message, each with the Agent tool, subagent_type "
          "\"egm:egm-comprehension\", in the foreground (not in the background), with exactly the model and prompt given. "
          "Do nothing else, and when they have all returned reply only \"done\".\n\n" + "\n".join(parts))
cmd = ["claude", "-p", prompt, "--output-format", "stream-json", "--verbose",
       "--plugin-dir", "/home/user/ideator/.claude/skills/egm", "--allowedTools", "Read", "Agent"]
with open(sys.argv[1], "w") as f:
    subprocess.run(cmd, cwd="/tmp/claude-0/s/580851114619/scratchpad/rv", stdin=subprocess.DEVNULL, stdout=f, text=True)
rows = []
ids = {}
for line in open(sys.argv[1]):
    ev = json.loads(line)
    if ev.get("type") == "assistant" and ev.get("parent_tool_use_id") is None:
        for c in ev["message"]["content"]:
            if c["type"] == "tool_use" and c["name"] == "Agent":
                ids[c["id"]] = (c["input"].get("description"), c["input"].get("model"))
    if ev.get("type") == "user" and ev.get("parent_tool_use_id") is None:
        r = ev.get("tool_use_result")
        for x in ev["message"]["content"] if isinstance(ev["message"]["content"], list) else []:
            if x.get("type") == "tool_result" and x["tool_use_id"] in ids:
                rows.append({"job": ids[x["tool_use_id"]], "result": r if isinstance(r, dict) else None})
for r in rows:
    res = r["result"] or {}
    print(r["job"], {k: res.get(k) for k in ("totalTokens", "totalDurationMs", "totalToolUseCount", "usage")})
