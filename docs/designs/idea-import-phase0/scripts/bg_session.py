"""Prototype 2, background version: one real nested Claude Code session, three reports within 60 s.

Drives `claude -p --input-format stream-json --output-format stream-json` and sends three user
messages at t = 0, 20 and 40 s, keeping the session open until every check has been recorded
(or a timeout). Every event is logged with its arrival time to the output file.

Usage: bg_session.py <scratch repo> <plugin copy> <out jsonl> [--no-read]
"""
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

repo, plugin, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
allowed = ["Bash(python3:*)", "Glob", "Grep", "Agent"] + ([] if "--no-read" in sys.argv else ["Read"])

MESSAGES = [
    (0, "We're in IDEA-001. Record this: Sam says we should wrap the vendor client in a subclass that "
        "catches its retries, because its built-in retries can't be switched off."),
    (20, "Also record that Priya wants the data platform on-call paged when the job fails at 02:30, "
         "with SRE copied."),
    (40, "And Marco heard from the vendor today: the per-endpoint limits start in March 2027, and the "
         "lookup endpoint will get 400 requests a minute. Record that as what Marco said."),
]
TIMEOUT = 900

cmd = ["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
       "--include-hook-events", "--replay-user-messages",
       "--plugin-dir", str(plugin), "--plugin-dir", "/home/user/ideator/.claude/skills/egm",
       "--permission-mode", "acceptEdits", "--allowedTools", *allowed]
t0 = time.time()
p = subprocess.Popen(cmd, cwd=repo, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                     text=True, bufsize=1)
log = open(out, "w")
state = {"results": 0}


def reader():
    for line in p.stdout:
        t = round(time.time() - t0, 2)
        try:
            ev = json.loads(line)
        except Exception:
            ev = {"raw": line}
        if ev.get("type") == "stream_event":
            continue  # token deltas: not needed
        log.write(json.dumps({"t": t, "ev": ev}) + "\n")
        log.flush()
        if ev.get("type") == "result":
            state["results"] += 1


th = threading.Thread(target=reader, daemon=True)
th.start()
for at, text in MESSAGES:
    while time.time() - t0 < at:
        time.sleep(0.2)
    msg = {"type": "user", "message": {"role": "user", "content": text}}
    p.stdin.write(json.dumps(msg) + "\n")
    p.stdin.flush()
    log.write(json.dumps({"t": round(time.time() - t0, 2), "sent": text}) + "\n")
    log.flush()

emu = repo / ".ideas" / ".review" / "emu-log.jsonl"


def checks_done():
    if not emu.exists():
        return False
    evs = [json.loads(l) for l in emu.read_text().splitlines()]
    prepared = {e["check"] for e in evs if e["event"] == "prepared"}
    ended = {e["check"] for e in evs if e["event"] in ("recorded", "incomplete")}
    return prepared and prepared <= ended


# Wait for all checks to be recorded, then for the turn after it to finish, then close stdin.
while time.time() - t0 < TIMEOUT:
    if checks_done():
        n = state["results"]
        end = time.time() + 120
        while time.time() < end and state["results"] == n and p.poll() is None:
            time.sleep(0.5)
        time.sleep(5)
        if checks_done():
            break
    time.sleep(1)
log.write(json.dumps({"t": round(time.time() - t0, 2), "closing_stdin": True}) + "\n")
p.stdin.close()
try:
    p.wait(timeout=300)
except subprocess.TimeoutExpired:
    p.kill()
th.join(timeout=10)
log.write(json.dumps({"t": round(time.time() - t0, 2), "exit": p.returncode, "stderr": p.stderr.read()[-3000:]}) + "\n")
log.close()
print("done", round(time.time() - t0, 1))
