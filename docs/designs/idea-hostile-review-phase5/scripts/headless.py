"""Phase 5 (release 3): one headless `claude -p` run, logged like drive.py (time-stamped events).

Usage: headless.py REPO CONFIG_DIR OUT.jsonl PROMPT [--plugin-dir DIR]...
"""
import json
import os
import subprocess
import sys
import time

repo, cfg, out, prompt = sys.argv[1:5]
dirs = sys.argv[5:]
cmd = ["claude", "-p", prompt, "--output-format", "stream-json", "--verbose", "--include-hook-events",
       "--permission-mode", "acceptEdits", *dirs,
       "--allowedTools", "Bash(python3:*)", "Glob", "Grep", "Agent", "Write", "Read"]
env = dict(os.environ, CLAUDE_CONFIG_DIR=cfg)
t0 = time.time()
p = subprocess.Popen(cmd, cwd=repo, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                     text=True, env=env)
with open(out, "w") as log:
    log.write(json.dumps({"t": 0.0, "sent": prompt}) + "\n")
    for line in p.stdout:
        try:
            ev = json.loads(line)
        except ValueError:
            ev = {"raw": line}
        if ev.get("type") == "stream_event":
            continue
        log.write(json.dumps({"t": round(time.time() - t0, 2), "ev": ev}) + "\n")
        log.flush()
    p.wait()
    log.write(json.dumps({"t": round(time.time() - t0, 2), "exit": p.returncode, "stderr": p.stderr.read()[-3000:]}) + "\n")
print("done", round(time.time() - t0, 1))
