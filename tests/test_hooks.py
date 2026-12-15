import json
import os
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from idea import hooks
from tests.helpers import PLUGIN, make_idea, temp_repo

RUN = PLUGIN / "hooks" / "run.sh"


def hook(name, payload, env=None, path=None):
    e = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE_PLUGIN_OPTION_")}
    e.update(env or {})
    if path is not None:
        e["PATH"] = path
    p = subprocess.run(["/bin/sh", str(RUN), name], input=payload if isinstance(payload, str) else json.dumps(payload),
                       capture_output=True, text=True, env=e)
    assert p.returncode == 0, p
    return json.loads(p.stdout) if p.stdout.strip() else None


class SettingsTest(unittest.TestCase):
    def test_defaults_when_unset_or_unusable(self):
        self.assertEqual(hooks.settings({}), {"ideas_dir": ".ideas", "creation": "suggest", "summaries": True, "budget_lines": 1000})
        self.assertEqual(hooks.settings({"CLAUDE_PLUGIN_OPTION_CREATION": "bogus", "CLAUDE_PLUGIN_OPTION_BUDGET_LINES": "50",
                                         "CLAUDE_PLUGIN_OPTION_SUMMARIES": "maybe"}),
                         {"ideas_dir": ".ideas", "creation": "suggest", "summaries": True, "budget_lines": 1000})
        self.assertEqual(hooks.settings({"CLAUDE_PLUGIN_OPTION_IDEAS_DIR": "notes/ideas", "CLAUDE_PLUGIN_OPTION_CREATION": "auto",
                                         "CLAUDE_PLUGIN_OPTION_SUMMARIES": "false", "CLAUDE_PLUGIN_OPTION_BUDGET_LINES": "500"}),
                         {"ideas_dir": "notes/ideas", "creation": "auto", "summaries": False, "budget_lines": 500})


class HooksTest(unittest.TestCase):
    def env(self, r, **extra):
        e = {"CLAUDE_PLUGIN_DATA": str(r.state)}
        e.update(extra)
        return e

    def test_session_start_no_ideas(self):
        with temp_repo() as r:
            out = hook("session-start", {"cwd": str(r.root), "source": "startup"}, self.env(r))
            self.assertNotIn("systemMessage", out)
            ctx = out["hookSpecificOutput"]["additionalContext"]
            self.assertIn(f"--dir {r.ideas.resolve()} --state {r.state.resolve()} --default-budget 1000", ctx)
            self.assertIn("Settings: creation=suggest, summaries=true.", ctx)
            self.assertTrue(ctx.endswith("No ideas yet."))

    def test_session_start_lists_and_settings(self):
        with temp_repo() as r:
            r.run("open", "--title", "One", "--problem", "P")
            r.write_raw("IDEA-002", make_idea(id="IDEA-002", title="Frozen", update_count=4, reports_since_progress=3))
            r.adopt_all()
            sub = r.root / "src"
            sub.mkdir()
            out = hook("session-start", {"cwd": str(sub), "source": "compact"},
                       self.env(r, CLAUDE_PLUGIN_OPTION_CREATION="auto", CLAUDE_PLUGIN_OPTION_BUDGET_LINES="300"))
            self.assertEqual(out["systemMessage"], "idea: 2 active, 1 stalled, 0 changed outside the writer")
            ctx = out["hookSpecificOutput"]["additionalContext"]
            self.assertIn("--default-budget 300", ctx)
            self.assertIn("creation=auto", ctx)
            self.assertIn(f"Selected idea: IDEA-001 — One ({r.ideas.resolve()}/IDEA-001.md)", ctx)
            self.assertIn("- IDEA-002 — Frozen · last progress 2026-12-13 · 0 open questions, 0 open risks, 0 warnings", ctx)
            self.assertIn("Stalled (1):\n- IDEA-002 — nothing landed, questions frozen; movements 0, thrash 0", ctx)
            r.write_raw("IDEA-001", r.read("IDEA-001").replace("\nP\n", "\nEdited\n"))
            out = hook("session-start", {"cwd": str(r.root)}, self.env(r))
            self.assertIn("1 changed outside the writer", out["systemMessage"])
            self.assertIn("Changed outside the writer: IDEA-001", out["hookSpecificOutput"]["additionalContext"])

    def test_context_caps(self):
        with temp_repo() as r:
            for n in range(1, 16):
                r.write_raw(f"IDEA-{n:03d}", make_idea(id=f"IDEA-{n:03d}", title=("A rather long title " * 6).strip(),
                                                       update_count=4, reports_since_progress=3))
            r.adopt_all()
            out = hook("session-start", {"cwd": str(r.root)}, self.env(r))
            ctx = out["hookSpecificOutput"]["additionalContext"]
            self.assertLessEqual(len(ctx), 2000)
            self.assertLessEqual(sum(1 for l in ctx.split("Stalled")[0].splitlines() if l.startswith("- IDEA")), 10)
            self.assertLessEqual(sum(1 for l in ctx.split("Stalled")[1].splitlines() if l.startswith("- IDEA")), 5)
            self.assertIn("Active ideas (15, ", ctx)

    def test_prompt(self):
        with temp_repo() as r:
            self.assertIsNone(hook("prompt", {"cwd": str(r.root)}, self.env(r)))
            r.run("open", "--title", "Retry policy", "--problem", "P")
            self.assertEqual(hook("prompt", {"cwd": str(r.root), "prompt": "hi"}, self.env(r)),
                             {"systemMessage": "Active idea: IDEA-001 — Retry policy"})
            r.run("resolve", "IDEA-001", "--summary", "done")
            self.assertIsNone(hook("prompt", {"cwd": str(r.root)}, self.env(r)))
            self.assertEqual(json.loads((r.state / "active.json").read_text()), {})

    def test_pre_tool(self):
        with temp_repo() as r:
            r.run("open", "--title", "T", "--problem", "P")
            os.symlink(r.ideas, r.root / "alias")
            for path in (str(r.ideas / "IDEA-001.md"), ".ideas/IDEA-001.md", "alias/IDEA-001.md",
                         "src/../.ideas/index.yml", str(r.ideas)):
                out = hook("pre-tool", {"cwd": str(r.root), "tool_name": "Edit", "tool_input": {"file_path": path}}, self.env(r))
                self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny", path)
                self.assertIn("idea record", out["hookSpecificOutput"]["permissionDecisionReason"])
            out = hook("pre-tool", {"cwd": str(r.root), "tool_input": {"notebook_path": ".ideas/x.ipynb"}}, self.env(r))
            self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")
            for path in ("src/main.py", ".ideas-other/x.md", str(r.root.parent / "elsewhere.md")):
                self.assertIsNone(hook("pre-tool", {"cwd": str(r.root), "tool_input": {"file_path": path}}, self.env(r)), path)
            other = hook("pre-tool", {"cwd": str(r.root), "tool_input": {"file_path": "notes/ideas/a.md"}},
                         self.env(r, CLAUDE_PLUGIN_OPTION_IDEAS_DIR="notes/ideas"))
            self.assertEqual(other["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_guard_failure_message(self):
        with temp_repo() as r:
            out = hook("pre-tool", "[1, 2]", self.env(r))
            self.assertEqual(out, {"systemMessage": "idea: edit guard failed; this edit was not checked"})
            self.assertIsNone(hook("prompt", "[1, 2]", self.env(r)))

    def test_run_sh_without_python(self):
        bindir = Path(tempfile.mkdtemp())
        try:
            for tool in ("dirname", "cat"):
                os.symlink(shutil.which(tool), bindir / tool)
            out = hook("session-start", "{}", path=str(bindir))
            self.assertEqual(out, {"systemMessage": "idea plugin inactive: python3 3.9 or later not found"})
            self.assertIsNone(hook("prompt", "{}", path=str(bindir)))
            self.assertIsNone(hook("pre-tool", '{"tool_input": {"file_path": ".ideas/x"}}', path=str(bindir)))
        finally:
            shutil.rmtree(bindir)


@unittest.skipUnless(os.environ.get("IDEA_PERF") == "1", "set IDEA_PERF=1 to run the timing tests")
class TimingTest(unittest.TestCase):
    def test_timings(self):
        from tests import perf
        with temp_repo() as r:
            perf.populate(r)
            env = {"CLAUDE_PLUGIN_DATA": str(r.state)}
            t = time.monotonic()
            hook("prompt", {"cwd": str(r.root)}, env)
            prompt_s = time.monotonic() - t
            t = time.monotonic()
            hook("session-start", {"cwd": str(r.root)}, env)
            start_s = time.monotonic() - t
            print(f"\nprompt hook {prompt_s * 1000:.0f} ms, session-start hook {start_s * 1000:.0f} ms")
            self.assertLess(prompt_s, 0.2)
            self.assertLess(start_s, 2.0)


if __name__ == "__main__":
    unittest.main()
