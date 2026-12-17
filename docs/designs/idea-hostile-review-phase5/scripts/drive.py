"""Phase 5: drive one real Claude Code session with the idea plugin and EGM loaded.

Runs `claude -p --input-format stream-json --output-format stream-json` in a scratch repository
and sends the person's messages from a scenario file, each once the agent has answered the one
before (plus a delay), or at a fixed time. Every event except token deltas is logged with its
arrival time, so turn times, waits, background checks and tool calls can be measured.

Usage: drive.py SCENARIO.json OUT.jsonl
Scenario keys:
  repo        the scratch repository (cwd of the session)
  config_dir  CLAUDE_CONFIG_DIR for the session (an isolated configuration folder)
  plugin_dirs list of --plugin-dir paths (empty for a marketplace install)
  resume      optional session id to resume (a later part of the same conversation)
  allowed     --allowedTools list
  env         extra environment variables
  messages    [{"text": ..., "after_reply": seconds} or {"text": ..., "at": seconds}], each with an
              optional "before": a shell command run first, in the repository (another session)
  timeout     seconds before giving up (default 1800)
  idle        seconds of quiet with no background task before closing (default 45)
"""
import json
import os
import subprocess
import sys
import threading
import time

sc = json.load(open(sys.argv[1]))
out = sys.argv[2]
cmd = ["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
       "--include-hook-events", "--replay-user-messages", "--permission-mode", "acceptEdits"]
if sc.get("resume"):
    cmd += ["--resume", sc["resume"]]
for d in sc.get("plugin_dirs", []):
    cmd += ["--plugin-dir", d]
cmd += ["--allowedTools", *sc["allowed"]]
env = dict(os.environ)
env["CLAUDE_CONFIG_DIR"] = sc["config_dir"]
env.update(sc.get("env", {}))
t0 = time.time()
p = subprocess.Popen(cmd, cwd=sc["repo"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                     stderr=subprocess.PIPE, text=True, bufsize=1, env=env)
log = open(out, "w")
lock = threading.Lock()
st = {"results": 0, "last_event": time.time(), "tasks": 0, "busy": False}


def write(obj):
    with lock:
        log.write(json.dumps(obj) + "\n")
        log.flush()


def reader():
    for line in p.stdout:
        t = round(time.time() - t0, 2)
        try:
            ev = json.loads(line)
        except ValueError:
            ev = {"raw": line}
        if ev.get("type") == "stream_event":
            continue
        write({"t": t, "ev": ev})
        st["last_event"] = time.time()
        if ev.get("type") == "result":
            st["results"] += 1
            st["busy"] = False
            if st.get("began"):
                st["replied"] = True
        elif ev.get("type") == "user" and isinstance(ev.get("message", {}).get("content"), str) \
                and ev["message"]["content"] == st.get("last_text"):
            st["began"] = True       # the replayed message: its turn has begun
        elif ev.get("type") in ("assistant", "user"):
            st["busy"] = True
        if ev.get("subtype") == "background_tasks_changed":
            st["tasks"] = len(ev.get("tasks") or [])


th = threading.Thread(target=reader, daemon=True)
th.start()
timeout = sc.get("timeout", 1800)
for m in sc["messages"]:
    if "at" in m:
        while time.time() - t0 < m["at"]:
            time.sleep(0.2)
    else:
        # wait for the reply to the previous message: the first result after its turn began
        while st.get("sent") and not st.get("replied") and time.time() - t0 < timeout:
            time.sleep(0.5)
        time.sleep(m.get("after_reply", 3))
    if m.get("before"):
        # something that happens outside this conversation first (another session, an edit)
        write({"t": round(time.time() - t0, 2), "before": m["before"]})
        r = subprocess.run(m["before"], shell=True, cwd=sc["repo"], capture_output=True, text=True, env=env)
        write({"t": round(time.time() - t0, 2), "before_done": r.returncode, "out": r.stdout[-4000:],
               "err": r.stderr[-2000:]})
    msg = {"type": "user", "message": {"role": "user", "content": m["text"]}}
    p.stdin.write(json.dumps(msg) + "\n")
    p.stdin.flush()
    st["sent"] = True
    st["sent_results"] = st["results"]
    st["last_text"], st["began"], st["replied"] = m["text"], False, False
    write({"t": round(time.time() - t0, 2), "sent": m["text"]})

# Wait for the reply to the last message, then until no background task runs and nothing has
# happened for `idle` seconds.
idle = sc.get("idle", 45)
while time.time() - t0 < timeout:
    if st.get("replied") and st["tasks"] == 0 and not st["busy"] \
            and time.time() - st["last_event"] > idle:
        break
    time.sleep(1)
write({"t": round(time.time() - t0, 2), "closing_stdin": True})
p.stdin.close()
try:
    p.wait(timeout=600)
except subprocess.TimeoutExpired:
    p.kill()
th.join(timeout=10)
write({"t": round(time.time() - t0, 2), "exit": p.returncode, "stderr": p.stderr.read()[-3000:]})
log.close()
print("done", round(time.time() - t0, 1))
