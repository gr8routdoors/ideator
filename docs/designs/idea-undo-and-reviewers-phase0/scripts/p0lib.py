"""Shared helpers for release 4's Phase 0 check bundles.

Every idea and every bundle is made by the current writer (`plugins/idea/bin/idea`), run in a
scratch git repository under /tmp/p0build/. A bundle is the file the writer prepared under
`.ideas/.review/<ID>/bundle-N.md`, copied unchanged into `bundles/`.

Reports may use two kinds of substitution, filled in from the writer's own results:
  <<key:X-newN>>  the identifier the writer assigned to placeholder X-newN of report `key`;
  <<moved:X-N>>   the identifier entry X-N got when a report moved it.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]                      # the ideator repository
WRITER = REPO / "plugins/idea/bin/idea"
P0 = Path(__file__).resolve().parents[1]                         # idea-undo-and-reviewers-phase0
BUNDLES = P0 / "bundles"
KEYS = P0 / "keys"
FIXTURES = P0 / "fixtures"
SCRATCH = Path("/tmp/p0build")
SESSION = "p0build-session"
LOG: list[dict] = []                                              # every writer call, for notes
CHECKS: dict[str, list[str]] = {}                                 # idea check's warnings and information


def load_module(path: Path):
    spec = importlib.util.spec_from_file_location(path.stem + "_p0", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class Scratch:
    """A scratch git repository with an ideas folder and a plugin data folder."""

    def __init__(self, name: str, today: str, budget: int = 1500):
        self.work = SCRATCH / name
        shutil.rmtree(self.work, ignore_errors=True)
        self.repo = self.work / "repo"
        self.state = self.work / "state"
        self.repo.mkdir(parents=True)
        self.state.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=self.repo, check=True)
        self.today = today
        self.budget = budget
        self.assigned: dict[str, dict[str, str]] = {}
        self.moved: dict[str, str] = {}

    def run(self, args: list[str], stdin: str | None = None, *, session: bool = False,
            today: str | None = None, ok: bool = True) -> dict:
        base = ["python3", str(WRITER), "--dir", str(self.repo / ".ideas"), "--state", str(self.state),
                "--default-budget", str(self.budget)]
        if session:
            base += ["--session", SESSION]
        env = dict(os.environ, IDEA_TODAY=today or self.today, IDEA_NOW=f"{today or self.today}T12:00:00Z")
        r = subprocess.run(base + args, input=stdin, capture_output=True, text=True, cwd=self.repo, env=env)
        try:
            res = json.loads(r.stdout)
        except json.JSONDecodeError:
            sys.exit(f"no JSON from {args}: {r.stdout}\n{r.stderr}")
        LOG.append({"scratch": self.work.name, "args": args, "session": session, "ok": res.get("ok")})
        if ok and not res.get("ok"):
            sys.exit(f"refused in {self.work.name}: {args}:\n{json.dumps(res, indent=1)[:4000]}\n--- report:\n{stdin}")
        return res

    def subst(self, text: str) -> str:
        def one(mm):
            key, ph = mm.group(1), mm.group(2)
            if key == "moved":
                return self.moved[ph]
            return self.assigned[key][ph]
        return re.sub(r"<<(\w+):([A-Z]+-(?:new)?\d+)>>", one, text)

    def record(self, idea: str, report: str, *, key: str | None = None, reconcile: bool = False,
               session: bool = False, today: str | None = None) -> dict:
        res = self.run(["record", idea] + (["--reconcile"] if reconcile else []), self.subst(report),
                       session=session, today=today)
        self.assigned[key or str(len(self.assigned))] = res.get("assigned", {})
        for old, new in (res.get("moved") or {}).items():
            self.moved[old] = new
        return res

    def open_as(self, idea_id: str, title: str, problem: str) -> None:
        """Open an idea so that it gets `idea_id`: earlier numbers are opened and archived."""
        n = int(idea_id.split("-")[1])
        for k in range(1, n):
            self.run(["open", "--title", f"Placeholder {k}", "--problem", "Opened only to take a number."])
            self.run(["archive", f"IDEA-{k:03d}", "--status", "abandoned", "--reason", "placeholder"])
        res = self.run(["open", "--title", title, "--problem", problem])
        assert res["id"] == idea_id, res

    def add_source(self, doc_name: str, src: Path) -> Path:
        dest = self.repo / doc_name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(src, dest)
        return dest

    def idea_text(self, idea_id: str) -> str:
        return (self.repo / ".ideas" / f"{idea_id}.md").read_text(encoding="utf-8")

    def check_clean(self, idea_id: str) -> dict:
        """`idea check`: exit on a failure; keep warnings and information for the notes."""
        res = self.run(["check", idea_id])
        bad = [p for p in res.get("problems", []) if p.get("severity") not in ("info", "warning")]
        if bad:
            sys.exit(f"{self.work.name}: idea check fails: {json.dumps(bad, indent=1)}")
        CHECKS[self.work.name] = [f"{p['severity']}: {p['message']}" for p in res.get("problems", [])]
        return res

    def take_bundle(self, res: dict, name: str, expect_kind: str) -> dict:
        review = res.get("review")
        if not review or "bundle" not in review:
            sys.exit(f"{name}: the writer prepared no check: {json.dumps(res)[:2000]}")
        if review["kind"] != expect_kind:
            sys.exit(f"{name}: expected a {expect_kind} check, the writer prepared {review['kind']}")
        src = self.repo / review["bundle"]
        BUNDLES.mkdir(parents=True, exist_ok=True)
        dest = BUNDLES / f"{name}.md"
        shutil.copy(src, dest)
        data = dest.read_bytes()
        return {"name": name, "kind": review["kind"], "path": str(dest.relative_to(REPO)),
                "lines": data.decode("utf-8").count("\n"), "bytes": len(data),
                "writer_check": review["check"], "writer_bundle": review["bundle"]}


def write_key(name: str, set_name: str, kind: str, planted: list[dict], must_not: list[dict],
              notes: str) -> None:
    KEYS.mkdir(parents=True, exist_ok=True)
    for i, p in enumerate(planted, 1):
        p.setdefault("also_ok_items", [])
        assert set(p) <= {"id", "item", "problem", "also_ok_items", "kind"}, p
    key = {"bundle": name, "set": set_name, "kind": kind,
           "planted": [{"id": p["id"], "item": p["item"], "problem": p["problem"],
                        "also_ok_items": p["also_ok_items"]} for p in planted],
           "must_not_report": must_not, "notes": notes}
    (KEYS / f"{name}.key.json").write_text(json.dumps(key, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def entry_ids(text: str) -> list[str]:
    return re.findall(r"^\*\*([A-Z]+-\d+) — ", text, re.MULTILINE)


def assert_in_bundle(bundle_path: str, *ids: str) -> None:
    text = (REPO / bundle_path).read_text(encoding="utf-8")
    for i in ids:
        if not re.search(rf"\b{re.escape(i)}\b", text):
            sys.exit(f"{bundle_path}: {i} is not in the bundle")
