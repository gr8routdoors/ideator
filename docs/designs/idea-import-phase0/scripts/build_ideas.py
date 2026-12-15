"""Build an idea through the release 1 writer from a reports module.

Usage: build_ideas.py <reports module> <work dir> <idea id> <out dir>
Writes <out>/<id>.quick-base.md (before PLANT) and <out>/<id>.md (after PLANT).

As a module: build(mod_path, work, idea_id, extra=[...], plant=False) returns
(path of the idea file, assigned map), with extra reports applied after REPORTS.
"""
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

WRITER = "/home/user/ideator/plugins/idea/bin/idea"


def load_module(mod_path):
    spec = importlib.util.spec_from_file_location(Path(mod_path).stem, mod_path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def build(mod_path, work, idea_id, extra=(), plant=False, verbose=False):
    m = load_module(mod_path)
    work = Path(work)
    shutil.rmtree(work, ignore_errors=True)
    (work / "repo").mkdir(parents=True)
    (work / "state").mkdir()
    subprocess.run(["git", "init", "-q"], cwd=work / "repo", check=True)
    base = ["python3", WRITER, "--dir", str(work / "repo/.ideas"), "--state", str(work / "state"),
            "--default-budget", "1500"]

    def run(args, stdin=None):
        r = subprocess.run(base + args, input=stdin, capture_output=True, text=True)
        res = json.loads(r.stdout)
        if not res.get("ok"):
            sys.exit(f"refused: {args}: {res}")
        return res

    n = int(idea_id.split("-")[1])
    for k in range(1, n):  # earlier ideas, so the new one gets the wanted number
        run(["open", "--title", f"Placeholder {k}", "--problem", "Opened only to take a number."])
        run(["archive", f"IDEA-{k:03d}", "--status", "abandoned", "--reason", "placeholder"])
    res = run(["open", "--title", m.TITLE, "--problem", m.PROBLEM])
    assert res["id"] == idea_id, res
    assigned = {}

    def subst(text):
        return re.sub(r"<<(\w+):([A-Z]+-new\d+)>>", lambda mm: assigned[mm.group(1)][mm.group(2)], text)

    def norm(item):
        return item if len(item) == 3 else (str(len(assigned)), item[0], item[1])

    items = list(m.REPORTS) + ([m.PLANT] if plant else []) + list(extra)
    for item in items:
        key, rec, rep = norm(item)
        r = run(["record", idea_id] + (["--reconcile"] if rec else []), subst(rep))
        assigned[key] = r["assigned"]
        if verbose:
            print("report", key, json.dumps(r)[:300])
    check = run(["check", idea_id])
    if verbose:
        print(json.dumps(check)[:1500])
    return work / "repo/.ideas" / f"{idea_id}.md", assigned


if __name__ == "__main__":
    mod_path, work, idea_id, out = sys.argv[1:5]
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    f, _ = build(mod_path, work, idea_id, verbose=True)
    shutil.copy(f, out / f"{idea_id}.quick-base.md")
    f, assigned = build(mod_path, work, idea_id, plant=True, verbose=True)
    shutil.copy(f, out / f"{idea_id}.md")
    json.dump(assigned, open(out / f"{idea_id}.assigned.json", "w"), indent=1)
    for n in ("quick-base.md", "md"):
        print(n, sum(1 for _ in open(out / f"{idea_id}.{n}")))
