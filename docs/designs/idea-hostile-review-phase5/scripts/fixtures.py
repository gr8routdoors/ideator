"""Phase 5 (release 3): build a scratch repository a journey starts from.

Usage: fixtures.py REPO {cuj13|cuj16|ledger} [RELEASE2_PLUGIN_ROOT]

cuj13   docs/designs/notify.md (Phase 0's synthetic rushed design, 15 planted problems) and
        nothing else: the session imports it for review, then reviews it (CUJs 13-15).
cuj16   a release 2 ideas folder, written by the v0.2.0 writer (RELEASE2_PLUGIN_ROOT, from
        `git archive v0.2.0 plugins/idea`): IDEA-001 with an open conflict (I-3 contradicts
        CN-1, an unconfirmed conclusion), IDEA-002 and IDEA-003 without one (CUJs 16 and 17).
ledger  Phase 0's ledger.md fixture idea, built by Phase 0's build script with this writer,
        and the document at ledger.md, the document name the idea uses (the headless review).

Ideas are written without --session (no check record) and committed, so the session's writer
accepts them as files that arrived from git.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve()
IDEATOR = HERE.parents[4]
P0 = IDEATOR / "docs" / "designs" / "idea-hostile-review-phase0"
repo, which = Path(sys.argv[1]), sys.argv[2]
state = Path(tempfile.mkdtemp(prefix="p5-state-"))


def git(*a):
    subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True, text=True)


def idea(writer, *args, stdin=None, today="2026-12-13"):
    env = dict(os.environ, IDEA_TODAY=today)
    p = subprocess.run(["python3", str(writer), "--dir", str(repo / ".ideas"), "--state", str(state),
                        "--default-budget", "1000", *args], input=stdin, capture_output=True, text=True, env=env)
    out = json.loads(p.stdout)
    assert out.get("ok"), (args, out)
    return out


if repo.exists():
    shutil.rmtree(repo)
if which == "ledger":
    work = Path(tempfile.mkdtemp(prefix="p5-ledger-"))
    subprocess.run(["python3", str(P0 / "scripts" / "build_ledger.py"), str(work / "w"), str(work / "out")],
                   check=True)
    shutil.copytree(work / "w" / "repo", repo)
    shutil.rmtree(repo / ".git")
    shutil.rmtree(work)
repo.mkdir(parents=True, exist_ok=True)
git("init", "-q", "-b", "main")
git("config", "user.name", "Priya")
git("config", "user.email", "priya@example.com")
(repo / "README.md").write_text("# Platform services\n\nDesign documents live in docs/designs/.\n")

if which == "cuj13":
    (repo / "docs" / "designs").mkdir(parents=True)
    shutil.copy(P0 / "documents" / "notify.md", repo / "docs" / "designs" / "notify.md")
elif which == "ledger":
    shutil.copy(P0 / "documents" / "ledger.md", repo / "ledger.md")
elif which == "cuj16":
    w2 = Path(sys.argv[3]) / "bin" / "idea"
    (repo / "vendor").mkdir()
    (repo / "vendor" / "client.py").write_text(
        "class VendorClient:\n    max_retries = 3      # retries each 429 three times\n"
        "    retry_wait = 1.0     # fixed one-second wait\n")
    S = "`stated` · Devon · 2026-12-13"
    idea(w2, "open", "--title", "Retry policy for batch jobs", "--problem",
         "Nightly batch jobs fail when the vendor rate-limits them with 429 responses, and finance "
         "does not get the enriched data by 02:30.")
    idea(w2, "record", "IDEA-001", stdin=f"""**R-new1 — A batch run must finish within its 30-minute window.**
{S}

**Q-new1 — Which layer retries vendor 429 responses?**
{S}

**I-new1 — The vendor client retries 429 responses three times, with a fixed one-second wait.**
`discovered` · vendor/client.py · 2026-12-13

**O-new1 — Retry in the job, with jittered backoff capped by the time left in the window.**
{S}
*addresses:* Q-new1
*meets:* R-new1
""")
    idea(w2, "record", "IDEA-001", "--reconcile", stdin=f"""**CN-new1 — Retry 429 responses in the job after 1 to 5 seconds of jittered backoff.**
`derived` · from O-1, I-1 · 2026-12-13
*rests on:* O-1
""")
    idea(w2, "record", "IDEA-001", stdin=f"""**I-new1 — The vendor's terms forbid retrying a 429 response sooner than 60 seconds after it.**
{S}
*contradicts:* CN-1
""")
    idea(w2, "open", "--title", "Alerting for failed batch runs", "--problem",
         "Nobody notices a failed nightly run until finance complains in the morning.")
    idea(w2, "record", "IDEA-002", stdin=f"""**R-new1 — The on-call engineer hears of a failed run within 10 minutes.**
{S}

**O-new1 — Page the on-call engineer from the job's exit handler.**
{S}
*addresses:* IDEA-002
""")
    idea(w2, "open", "--title", "Archiving old enrichment results", "--problem",
         "Enrichment results older than a year fill the database.")
    idea(w2, "record", "IDEA-003", stdin=f"""**Q-new1 — May results older than a year be deleted, or must they be kept?**
{S}
""")
    idea(w2, "select", "--none")
git("add", "-A")
git("commit", "-q", "-m", f"fixtures for {which}")
shutil.rmtree(state)
print(repo, "ready:", sorted(p.name for p in (repo / ".ideas").glob("*.md")) if (repo / ".ideas").exists() else [])
