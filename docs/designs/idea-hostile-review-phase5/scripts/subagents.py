"""Phase 5 (release 3): tokens, time and cost of each subagent (checks and hostile reviews).

Reads Claude Code's own transcripts of a session's subagents
(<config>/projects/<project>/<session>/subagents/agent-*.jsonl) and prints, for each: the
description its prompt starts with (the first line), the model, the requests made, input tokens
(uncached + cache reads + cache writes), output tokens, wall time from the first to the last
event, and the cost at list prices per million tokens (input, cache write 5 min, cache write 1 h, cache read, output):
Opus 5.5 $4 / $5 / $8 / $0.20 / $20; Sonnet 5.5 $2 / $2.50 / $4 / $0.10 / $10, which reproduce the
costUSD Claude Code reports for a session's own requests.

Usage: subagents.py SESSION_DIR
"""
import json
import sys
from datetime import datetime
from pathlib import Path

PRICE = {"opus": (4, 5, 8, 0.2, 20), "sonnet": (2, 2.5, 4, 0.1, 10), "haiku": (0.1, 0.125, 0.2, 0.01, 0.5)}


def when(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


rows = []
for f in sorted(Path(sys.argv[1], "subagents").glob("agent-*.jsonl")):
    first = last = None
    model, kind = None, "?"
    inp = cr = cw = cw5 = cw1 = out = reqs = 0
    seen = set()
    for line in open(f):
        d = json.loads(line)
        ts = d.get("timestamp")
        if ts:
            first = first or ts
            last = ts
        m = d.get("message") or {}
        if d.get("type") == "user" and kind == "?" and isinstance(m.get("content"), str):
            kind = "hostile" if "hostile reviewer" in m["content"] else (
                "quick" if "Quick consistency check" in m["content"] else "full")
        if d.get("type") == "assistant" and m.get("usage"):
            mid = m.get("id")
            if mid in seen:
                continue
            seen.add(mid)
            u = m["usage"]
            model = m.get("model")
            reqs += 1
            inp += u.get("input_tokens", 0)
            cr += u.get("cache_read_input_tokens", 0)
            cw += u.get("cache_creation_input_tokens", 0)
            cc = u.get("cache_creation") or {}
            one_h = cc.get("ephemeral_1h_input_tokens", 0)
            cw1 += one_h
            cw5 += u.get("cache_creation_input_tokens", 0) - one_h
            out += u.get("output_tokens", 0)
    fam = next((k for k in PRICE if model and k in model), "opus")
    p = PRICE[fam]
    cost = (inp * p[0] + cw5 * p[1] + cw1 * p[2] + cr * p[3] + out * p[4]) / 1e6
    secs = (when(last) - when(first)).total_seconds() if first else 0
    rows.append((first, kind, model, reqs, inp + cr + cw, out, round(secs, 1), round(cost, 3)))
print("started | kind | model | requests | input tokens | output tokens | seconds | cost $")
for r in sorted(rows):
    print(" | ".join(str(x) for x in r))
