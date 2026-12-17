"""Phase 5: measure one logged session (a drive.py log).

Prints: the session-start hook output; every turn (what started it, how long it ran, the main
session's tokens); every writer command with its result; every check (agent type, model,
background, time to findings, tokens); every Read, Glob and Grep with whether its path is inside
the repository; permission denials; and how long each message the person sent waited before
its turn began.

Usage: analyze.py LOG.jsonl REPO [--texts]
"""
import json
import re
import sys

log, repo = sys.argv[1], sys.argv[2].rstrip("/")
texts = "--texts" in sys.argv
evs = [json.loads(l) for l in open(log)]


def usage_in(u):
    return (u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0)
            + u.get("cache_creation_input_tokens", 0))


print("== session start")
for d in evs:
    ev = d.get("ev", {})
    if ev.get("subtype") == "hook_response" and ev.get("hook_event") == "SessionStart":
        try:
            o = json.loads(ev.get("output") or "{}")
        except ValueError:
            o = {"raw": ev.get("output")}
        print(" systemMessage:", o.get("systemMessage"))
        ctx = (o.get("hookSpecificOutput") or {}).get("additionalContext", "")
        for line in ctx.splitlines():
            print("  |", line[:300])

print("== turns, messages and tool calls")
tools = {}          # tool_use_id -> (t, name, input, sub)
reads = []
agents = {}
sent = []
turn_start = None
for d in evs:
    t, ev = d["t"], d.get("ev", {})
    if "sent" in d:
        sent.append({"t": t, "text": d["sent"]})
        print(f"{t:8.1f} PERSON  {d['sent'][:150]}")
        continue
    typ, sub = ev.get("type"), ev.get("subtype")
    if typ == "user" and not ev.get("parent_tool_use_id") and isinstance(ev.get("message", {}).get("content"), str):
        # replayed user message: the turn for it begins now
        for s in sent:
            if "began" not in s and s["text"] == ev["message"]["content"]:
                s["began"] = t
                print(f"{t:8.1f} TURN-BEGINS for message sent at {s['t']} (waited {t - s['t']:.1f} s)")
                break
    if sub == "hook_response" and ev.get("hook_event") == "UserPromptSubmit":
        print(f"{t:8.1f} NOTICE {(ev.get('output') or '').strip()[:200]}")
    if sub == "task_started":
        agents.setdefault(ev["tool_use_id"], {})["started"] = t
    if sub == "task_notification":
        a = agents.setdefault(ev["tool_use_id"], {})
        a["ended"], a["usage"], a["status"] = t, ev.get("usage"), ev.get("status")
        print(f"{t:8.1f} CHECK-ENDED {ev.get('status')} {ev.get('usage')}")
    if typ == "assistant":
        for c in ev["message"]["content"]:
            if c["type"] == "tool_use":
                tools[c["id"]] = (t, c["name"], c["input"], ev.get("parent_tool_use_id"))
                if c["name"] in ("Read", "Glob", "Grep"):
                    path = c["input"].get("file_path") or c["input"].get("path") or ""
                    reads.append((t, c["name"], path, bool(ev.get("parent_tool_use_id")),
                                  path.startswith(repo + "/") or path == repo or (path and not path.startswith("/"))))
                if c["name"] == "Agent":
                    i = c["input"]
                    agents.setdefault(c["id"], {}).update(
                        launched=t, type=i.get("subagent_type"), model=i.get("model"),
                        bg=i.get("run_in_background"), desc=i.get("description"), prompt=i.get("prompt"))
                    print(f"{t:8.1f} CHECK-LAUNCH {i.get('subagent_type')} model={i.get('model')} "
                          f"bg={i.get('run_in_background')} {i.get('description')}")
                elif c["name"] == "Bash" and not ev.get("parent_tool_use_id"):
                    cmd = c["input"]["command"]
                    m = re.search(r"bin/idea (?:--\S+ \S+ )*(\w[\w-]*)( \S+)?", cmd)
                    print(f"{t:8.1f} BASH  {(m.group(1) + (m.group(2) or '')) if m else cmd[:120]}")
                elif not ev.get("parent_tool_use_id"):
                    print(f"{t:8.1f} TOOL  {c['name']} {json.dumps(c['input'])[:120]}")
            elif c["type"] == "text" and not ev.get("parent_tool_use_id") and texts:
                print(f"{t:8.1f} SAYS  " + c["text"].replace("\n", "\n          "))
    if typ == "user" and isinstance(ev.get("message", {}).get("content"), list):
        for c in ev["message"]["content"]:
            if c.get("type") == "tool_result" and c.get("tool_use_id") in tools:
                _, name, inp, subp = tools[c["tool_use_id"]]
                body = c.get("content")
                body = body if isinstance(body, str) else json.dumps(body)
                if name == "Bash" and not subp and "bin/idea" in inp.get("command", ""):
                    print(f"{t:8.1f}   -> {'ERR ' if c.get('is_error') else ''}{body[:300]}")
                elif c.get("is_error"):
                    print(f"{t:8.1f}   -> ERROR ({name}) {body[:200]}")
    if typ == "result":
        u = ev.get("usage", {})
        print(f"{t:8.1f} TURN-END {ev.get('duration_ms')} ms; main tokens in {usage_in(u)} out "
              f"{u.get('output_tokens')}; cost ${ev.get('total_cost_usd')}; denials {len(ev.get('permission_denials') or [])}")
        for pd in ev.get("permission_denials") or []:
            print("          denied:", pd.get("tool_name"), json.dumps(pd.get("tool_input"))[:200])

print("== turns no message started (a finished check's turn)")
last_result, began_since = None, False
for d in evs:
    ev = d.get("ev", {})
    if ev.get("type") == "user" and not ev.get("parent_tool_use_id") and isinstance(ev.get("message", {}).get("content"), str):
        began_since = True
    if ev.get("type") == "result":
        if not began_since:
            u = ev.get("usage", {})
            print(f"  ended {d['t']}: {ev.get('duration_ms')} ms, main tokens in {usage_in(u)} out {u.get('output_tokens')}")
        began_since = False
print("== checks")
for k, a in agents.items():
    if "launched" not in a:
        continue
    dur = (a["ended"] - a["launched"]) if "ended" in a else None
    print(f" {a.get('desc')}: type={a.get('type')} model={a.get('model')} bg={a.get('bg')} "
          f"launched {a['launched']} ended {a.get('ended')} ({dur and round(dur, 1)} s) usage {a.get('usage')}")
print("== reads (time, tool, path, by subagent, inside repo)")
outside = 0
for r in reads:
    print("  ", r)
    if not r[4]:
        outside += 1
print(f"reads outside the repository: {outside} (by reviewers: {sum(1 for r in reads if r[3] and not r[4])})")
print("== messages")
for s in sent:
    print(f"  sent {s['t']} began {s.get('began')} : {s['text'][:60]}")
