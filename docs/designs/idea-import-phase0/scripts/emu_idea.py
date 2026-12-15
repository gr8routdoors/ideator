#!/usr/bin/env python3
"""Phase 0 emulation of release 2's check pattern on top of the release 1 writer.

Installed as bin/idea in a scratch copy of the plugin, with the release 1 writer renamed to
bin/idea-r1. It emulates only what Prototype 2's background run needs:

* `record` behaves as release 1's, and then, as if run with `--session`, prepares a quick
  check ("One pattern", step 2): `"review": {"check": N, "kind": "quick", "bundle": …}`, or
  `{"running": N}` while a check is running.
* `findings ID --record N` (lines on stdin, or `--incomplete REASON`), `findings ID`
  (list) and `findings ID --resolve F-n --how TEXT [--entry E]`.
* `review-bundle ID [--full]`.

Records live in <ideas>/.review/<ID>/ as in "What the writer keeps" (checked.md, check.json,
running.md, bundle-N.md, findings.json). Every call is logged with a timestamp to
<ideas>/.review/emu-log.jsonl. `--session ID` is accepted and ignored. Everything else is
passed to the release 1 writer unchanged.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
R1 = HERE / "idea-r1"
sys.path.insert(0, str(HERE.parent / "lib"))
sys.path.insert(0, os.environ.get("EMU_BUNDLELIB", "/home/user/ideator/docs/designs/idea-import-phase0/scripts"))
import bundlelib as B  # noqa: E402

FORM = re.compile(r"^[^|]+ \| [^|]+ \| [^|]+$")


def r1(args, stdin=None):
    r = subprocess.run([sys.executable, str(R1)] + args, input=stdin, capture_output=True, text=True)
    out = r.stdout.replace(str(R1), str(HERE / "idea"))
    return r.returncode, out, r.stderr


def split_global(argv):
    g, rest, i = [], [], 0
    while i < len(argv):
        a = argv[i]
        if a in ("--dir", "--state", "--default-budget"):
            g += [a, argv[i + 1]]
            i += 2
        elif a == "--session":
            i += 2
        elif a.startswith("--session="):
            i += 1
        else:
            rest.append(a)
            i += 1
    return g, rest


def opt(rest, name, default=None):
    if name in rest:
        return rest[rest.index(name) + 1]
    return default


def entries_text(idea):
    return {e.id: "\n".join(e.render()) for e in idea.entries()}


def uncovered(cur, checked):
    a, b = entries_text(cur), entries_text(checked)
    changes = [("NEW" if i not in b else "CHANGED", i) for i in a if b.get(i) != a[i]]
    problem = cur.problem != checked.problem
    return changes, problem


def log(rec_dir, what):
    rec_dir.parent.mkdir(parents=True, exist_ok=True)
    with open(rec_dir.parent / "emu-log.jsonl", "a") as f:
        f.write(json.dumps(dict(what, t=round(time.time(), 2))) + "\n")


def prepare(ideas, idea_id, full=False):
    """Prepare a check if none is running and something is uncovered. Return the review field."""
    rec = ideas / ".review" / idea_id
    rec.mkdir(parents=True, exist_ok=True)
    cj = rec / "check.json"
    state = json.loads(cj.read_text()) if cj.exists() else {"last": None, "running": None, "next": 1}
    if state["running"] and time.time() - state["running"]["started"] < 1800:
        return {"running": state["running"]["check"]}
    f = ideas / f"{idea_id}.md"
    cur = B.load(f)
    checked = B.load(rec / "checked.md")
    changes, problem = uncovered(cur, checked)
    if not changes and not problem and not full:
        return None
    n = state["next"]
    findings = json.loads((rec / "findings.json").read_text()) if (rec / "findings.json").exists() else []
    dismissed = [f"{x['id']} · {x['item']} | {x['what']} | dismissed: {x['how']}" for x in findings
                 if x["status"] == "dismissed"]
    text, _ = B.quick_bundle(cur, n, idea_id, changes, dismissed=dismissed)
    kind = "quick"
    if full or text.split("## Source passages")[0].count("\n") > 0.6 * f.read_text().count("\n"):
        text, kind = B.full_bundle(f.read_text(), n, idea_id, dismissed=dismissed), "full"
    (rec / f"bundle-{n}.md").write_text(text)
    shutil.copy(f, rec / "running.md")
    state["running"] = {"check": n, "kind": kind, "started": time.time()}
    state["next"] = n + 1
    cj.write_text(json.dumps(state))
    log(rec, {"event": "prepared", "check": n, "kind": kind, "changes": [i for _, i in changes]})
    return {"check": n, "kind": kind, "bundle": str(rec / f"bundle-{n}.md"), "lines": text.count("\n")}


def baseline(ideas, idea_id):
    rec = ideas / ".review" / idea_id
    if not (rec / "checked.md").exists():
        rec.mkdir(parents=True, exist_ok=True)
        shutil.copy(ideas / f"{idea_id}.md", rec / "checked.md")
        log(rec, {"event": "baseline"})


def main():
    g, rest = split_global(sys.argv[1:])
    if not rest or rest[0] not in ("record", "findings", "review-bundle"):
        code, out, err = r1(g + rest, sys.stdin.read() if rest and rest[0] == "hook" else None)
        sys.stdout.write(out)
        sys.stderr.write(err)
        sys.exit(code)
    ideas = Path(opt(g, "--dir"))
    cmd, idea_id = rest[0], rest[1]
    rec = ideas / ".review" / idea_id
    if cmd == "record":
        baseline(ideas, idea_id)
        code, out, err = r1(g + rest, sys.stdin.read())
        res = json.loads(out)
        log(rec, {"event": "record", "ok": res.get("ok"), "assigned": res.get("assigned")})
        if res.get("ok"):
            review = prepare(ideas, idea_id)
            if review:
                res["review"] = review
        print(json.dumps(res))
        sys.exit(code)
    if cmd == "review-bundle":
        baseline(ideas, idea_id)
        review = prepare(ideas, idea_id, full="--full" in rest)
        print(json.dumps({"ok": True, "review": review} if review else {"ok": True, "nothing_to_check": True}))
        return
    # findings
    fj = rec / "findings.json"
    findings = json.loads(fj.read_text()) if fj.exists() else []
    if "--record" in rest:
        n = int(opt(rest, "--record"))
        state = json.loads((rec / "check.json").read_text())
        if not state["running"] or state["running"]["check"] != n:
            print(json.dumps({"ok": False, "error": f"check {n} is not running"}))
            sys.exit(1)
        if "--incomplete" in rest:
            state["last"], state["running"] = None, None
            (rec / "check.json").write_text(json.dumps(state))
            log(rec, {"event": "incomplete", "check": n, "reason": opt(rest, "--incomplete")})
            print(json.dumps({"ok": True, "incomplete": n}))
            return
        text = sys.stdin.read().strip()
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        if lines != ["No findings."] and not all(FORM.match(l) for l in lines):
            bad = [l for l in lines if not FORM.match(l)]
            print(json.dumps({"ok": False, "error": "each line must be '<item> | <what is wrong> | <what would fix it>', "
                              "or the input must be exactly 'No findings.'", "bad": bad[:3]}))
            sys.exit(1)
        new = []
        if lines != ["No findings."]:
            for l in lines:
                item, what, fix = [p.strip() for p in l.split(" | ")]
                fid = f"F-{len(findings) + 1}"
                findings.append({"id": fid, "item": item, "what": what, "fix": fix, "check": n, "status": "open"})
                new.append({"id": fid, "item": item, "what": what, "fix": fix})
        fj.write_text(json.dumps(findings, indent=1))
        shutil.move(str(rec / "running.md"), str(rec / "checked.md"))
        state["last"] = {"check": n, "kind": state["running"]["kind"], "finished": time.time()}
        state["running"] = None
        (rec / "check.json").write_text(json.dumps(state))
        log(rec, {"event": "recorded", "check": n, "new": len(new)})
        res = {"ok": True, "new": new, "open": sum(1 for x in findings if x["status"] == "open")}
        review = prepare(ideas, idea_id)
        if review:
            res["review"] = review
        print(json.dumps(res))
        return
    if "--resolve" in rest:
        fid = opt(rest, "--resolve")
        for x in findings:
            if x["id"] == fid:
                x["status"] = "resolved" if "--entry" in rest else "dismissed"
                x["how"] = opt(rest, "--how")
                x["entry"] = opt(rest, "--entry")
        fj.write_text(json.dumps(findings, indent=1))
        log(rec, {"event": "resolve", "finding": fid})
        print(json.dumps({"ok": True, "open": sum(1 for x in findings if x["status"] == "open")}))
        return
    print(json.dumps({"ok": True, "findings": findings}))


if __name__ == "__main__":
    main()
