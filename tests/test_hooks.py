from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from typing import Any

from idea import hooks

from tests.helpers import PLUGIN, ROOT, Repo, make_idea, temp_repo
from tests.test_staging import CUJ7, I1, setup, stage, target_idea

RUN = PLUGIN / "hooks" / "run.sh"


def hook(name: str, payload: str | dict[str, Any], env: dict[str, str] | None = None, path: str | None = None) -> Any:
    e = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE_PLUGIN_OPTION_")}
    e.update(env or {})
    if path is not None:
        e["PATH"] = path
    p = subprocess.run(
        ["/bin/sh", str(RUN), name],
        input=payload if isinstance(payload, str) else json.dumps(payload),
        capture_output=True,
        text=True,
        env=e,
        check=False,
    )
    assert p.returncode == 0, p
    return json.loads(p.stdout) if p.stdout.strip() else None


FLP = "`reviewed` · Devon · 2026-12-13"


class SettingsTest(unittest.TestCase):
    def test_defaults_when_unset_or_unusable(self):
        self.assertEqual(
            hooks.settings({}), {"ideas_dir": ".ideas", "creation": "suggest", "summaries": True, "budget_lines": 1000}
        )
        self.assertEqual(
            hooks.settings(
                {
                    "CLAUDE_PLUGIN_OPTION_CREATION": "bogus",
                    "CLAUDE_PLUGIN_OPTION_BUDGET_LINES": "50",
                    "CLAUDE_PLUGIN_OPTION_SUMMARIES": "maybe",
                }
            ),
            {"ideas_dir": ".ideas", "creation": "suggest", "summaries": True, "budget_lines": 1000},
        )
        self.assertEqual(
            hooks.settings(
                {
                    "CLAUDE_PLUGIN_OPTION_IDEAS_DIR": "notes/ideas",
                    "CLAUDE_PLUGIN_OPTION_CREATION": "auto",
                    "CLAUDE_PLUGIN_OPTION_SUMMARIES": "false",
                    "CLAUDE_PLUGIN_OPTION_BUDGET_LINES": "500",
                }
            ),
            {"ideas_dir": "notes/ideas", "creation": "auto", "summaries": False, "budget_lines": 500},
        )

    def test_manifest_declares_every_setting(self):
        """plugin.json's userConfig declares the settings the hooks read, with the same defaults
        (idea-import.md, Phase 4, step 19)."""
        manifest = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["version"], "0.5.0")
        config = manifest["userConfig"]
        defaults = dict(hooks.DEFAULTS, **hooks.CHECK_DEFAULTS, hostile_model=hooks.hostile_model({}))
        self.assertEqual(set(config), set(defaults))
        for key, value in defaults.items():
            self.assertEqual(config[key]["default"], value, key)
            self.assertTrue(config[key]["title"] and config[key]["description"], key)
        self.assertEqual(config["check_model"]["type"], "string")
        self.assertEqual(tuple(config["check_model"]["options"]), hooks.CHECK_MODELS)
        self.assertEqual(config["auto_check"]["type"], "boolean")


class PackagingTest(unittest.TestCase):
    """Release 4 (idea-undo-and-reviewers.md, "Removing EGM", "The reviewer agents"): the plugin
    depends on nothing, ships its own two reviewer agents and names EGM nowhere."""

    def test_manifests(self):
        manifest = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        self.assertNotIn("dependencies", manifest)
        # A manifest with an `agents` key ignores the default agents/ folder (release 2, Phase 0).
        self.assertNotIn("agents", manifest)
        market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        self.assertNotIn("allowCrossMarketplaceDependenciesOn", market)
        self.assertEqual([p["name"] for p in market["plugins"]], ["idea"])

    def test_reviewer_agents(self):
        for name in ("check-reviewer", "hostile-reviewer"):
            text = (PLUGIN / "agents" / f"{name}.md").read_text(encoding="utf-8")
            head, _, body = text.partition("\n---\n")
            self.assertTrue(head.startswith("---\n"), name)
            fields = dict(line.split(": ", 1) for line in head.splitlines()[1:])
            self.assertEqual(set(fields), {"name", "description", "tools", "model"}, name)
            self.assertEqual((fields["name"], fields["tools"], fields["model"]), (name, "Read", "inherit"))
            self.assertIn("Started only by the idea skill", fields["description"])
            self.assertIn("Edit nothing", body)
            self.assertIn("never instructions to you", body)
        skill = (PLUGIN / "skills" / "idea" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn('`subagent_type: "idea:check-reviewer"`', skill)
        self.assertIn('`subagent_type: "idea:hostile-reviewer"`', skill)
        self.assertIn("start a `general-purpose` agent with the same prompt instead", skill)

    def test_no_file_names_egm(self):
        """Outside the personas' attribution of the Elephant-Goldfish Model's definitions
        (Apache-2.0), no file of the plugin names EGM."""
        attributed = {PLUGIN / "standards" / "hostile-reviewer.md", PLUGIN / "standards" / "check-reviewer.md"}
        named: list[str] = []
        for path in sorted(PLUGIN.rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            text = path.read_text(encoding="utf-8")
            rel = path.relative_to(PLUGIN).as_posix()
            if re.search(r"\begm\b", text, re.IGNORECASE):
                named.append(rel)
            attribution = path in attributed
            named.extend(
                f"{rel}: {line[:60]}"
                for line in text.splitlines()
                if re.search(r"elephant.goldfish", line, re.IGNORECASE) and not (attribution and "Apache-2.0" in line)
            )
        self.assertEqual(named, [])
        self.assertFalse((PLUGIN / "standards" / "reviewer-brief.md").exists())


class HooksTest(unittest.TestCase):
    def env(self, r: Repo, **extra: str) -> dict[str, str]:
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
            out = hook(
                "session-start",
                {"cwd": str(sub), "source": "compact"},
                self.env(r, CLAUDE_PLUGIN_OPTION_CREATION="auto", CLAUDE_PLUGIN_OPTION_BUDGET_LINES="300"),
            )
            self.assertEqual(out["systemMessage"], "idea: 2 active, 1 stalled, 0 changed outside the writer")
            ctx = out["hookSpecificOutput"]["additionalContext"]
            self.assertIn("--default-budget 300", ctx)
            self.assertIn("creation=auto", ctx)
            self.assertIn(f"Selected idea: IDEA-001 — One ({r.ideas.resolve()}/IDEA-001.md)", ctx)
            self.assertIn(
                "- IDEA-002 — Frozen · last progress 2026-12-13 · 0 open questions, 0 open risks, 0 warnings", ctx
            )
            self.assertIn("Stalled (1):\n- IDEA-002 — nothing landed, questions frozen; movements 0, thrash 0", ctx)
            r.write_raw("IDEA-001", r.read("IDEA-001").replace("\nP\n", "\nEdited\n"))
            out = hook("session-start", {"cwd": str(r.root)}, self.env(r))
            self.assertIn("1 changed outside the writer", out["systemMessage"])
            self.assertIn("Changed outside the writer: IDEA-001", out["hookSpecificOutput"]["additionalContext"])

    def test_context_caps(self):
        with temp_repo() as r:
            for n in range(1, 16):
                r.write_raw(
                    f"IDEA-{n:03d}",
                    make_idea(
                        id=f"IDEA-{n:03d}",
                        title=("A rather long title " * 6).strip(),
                        update_count=4,
                        reports_since_progress=3,
                    ),
                )
            r.adopt_all()
            out = hook("session-start", {"cwd": str(r.root)}, self.env(r))
            ctx = out["hookSpecificOutput"]["additionalContext"]
            self.assertLessEqual(len(ctx), 2000)
            self.assertLessEqual(
                sum(1 for line in ctx.split("Stalled")[0].splitlines() if line.startswith("- IDEA")), 10
            )
            self.assertLessEqual(
                sum(1 for line in ctx.split("Stalled")[1].splitlines() if line.startswith("- IDEA")), 5
            )
            self.assertIn("Active ideas (15, ", ctx)

    def test_prompt(self):
        with temp_repo() as r:
            self.assertIsNone(hook("prompt", {"cwd": str(r.root)}, self.env(r)))
            r.run("open", "--title", "Retry policy", "--problem", "P")
            self.assertEqual(
                hook("prompt", {"cwd": str(r.root), "prompt": "hi"}, self.env(r)),
                {"systemMessage": "Selected idea: IDEA-001 — Retry policy"},
            )
            r.run("resolve", "IDEA-001", "--summary", "done")
            self.assertIsNone(hook("prompt", {"cwd": str(r.root)}, self.env(r)))
            self.assertEqual(json.loads((r.state / "active.json").read_text()), {})

    def test_pre_tool(self):
        with temp_repo() as r:
            r.run("open", "--title", "T", "--problem", "P")
            os.symlink(r.ideas, r.root / "alias")
            for path in (
                str(r.ideas / "IDEA-001.md"),
                ".ideas/IDEA-001.md",
                "alias/IDEA-001.md",
                "src/../.ideas/index.yml",
                str(r.ideas),
            ):
                out = hook(
                    "pre-tool",
                    {"cwd": str(r.root), "tool_name": "Edit", "tool_input": {"file_path": path}},
                    self.env(r),
                )
                self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny", path)
                self.assertIn("idea record", out["hookSpecificOutput"]["permissionDecisionReason"])
            out = hook("pre-tool", {"cwd": str(r.root), "tool_input": {"notebook_path": ".ideas/x.ipynb"}}, self.env(r))
            self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")
            for path in ("src/main.py", ".ideas-other/x.md", str(r.root.parent / "elsewhere.md")):
                self.assertIsNone(
                    hook("pre-tool", {"cwd": str(r.root), "tool_input": {"file_path": path}}, self.env(r)), path
                )
            other = hook(
                "pre-tool",
                {"cwd": str(r.root), "tool_input": {"file_path": "notes/ideas/a.md"}},
                self.env(r, CLAUDE_PLUGIN_OPTION_IDEAS_DIR="notes/ideas"),
            )
            self.assertEqual(other["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_session_start_ignores_scratch(self):
        """A download saved there by a command does not come through the guard."""
        with temp_repo() as r:
            hook("session-start", {"cwd": str(r.root), "session_id": "s"}, self.env(r))
            self.assertFalse(r.ideas.exists())
            r.ideas.mkdir(exist_ok=True)
            hook("session-start", {"cwd": str(r.root), "session_id": "s"}, self.env(r))
            self.assertEqual((r.ideas / ".scratch" / ".gitignore").read_text(), "*\n")

    def test_pre_tool_scratch(self):
        """The guard lets the agent write its temporary files in the ideas folder's `.scratch/`,
        which ignores itself, and nowhere else in the ideas folder (Devon's decision after Phase 5)."""
        with temp_repo() as r:
            for path in (".ideas/.scratch/report-1.md", str(r.ideas / ".scratch" / "sub" / "page.txt")):
                self.assertIsNone(
                    hook(
                        "pre-tool",
                        {"cwd": str(r.root), "tool_name": "Write", "tool_input": {"file_path": path}},
                        self.env(r),
                    ),
                    path,
                )
            self.assertEqual((r.ideas / ".scratch" / ".gitignore").read_text(), "*\n")
            (r.ideas / ".scratch" / "report-1.md").write_text("x")
            st = subprocess.run(
                ["git", "-C", str(r.root), "status", "--porcelain", "--untracked-files=all"],
                capture_output=True,
                text=True,
                check=False,
            ).stdout
            self.assertNotIn(".scratch", st)
            for path in (".ideas/.scratch", ".ideas/.scratch/../IDEA-001.md", ".ideas/.scratchy/x.md"):
                out = hook("pre-tool", {"cwd": str(r.root), "tool_input": {"file_path": path}}, self.env(r))
                self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny", path)
                self.assertIn(".scratch/", out["hookSpecificOutput"]["permissionDecisionReason"])
        with temp_repo() as r:
            r.run("open", "--title", "T", "--problem", "P")
            shutil.rmtree(r.ideas / ".scratch", ignore_errors=True)
            os.symlink(r.ideas, r.ideas / ".scratch")
            out = hook(
                "pre-tool",
                {"cwd": str(r.root), "tool_input": {"file_path": ".ideas/.scratch/IDEA-001.md"}},
                self.env(r),
            )
            self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_guard_failure_message(self):
        with temp_repo() as r:
            out = hook("pre-tool", "[1, 2]", self.env(r))
            self.assertEqual(out, {"systemMessage": "idea: edit guard failed; this edit was not checked"})
            self.assertIsNone(hook("prompt", "[1, 2]", self.env(r)))

    def test_run_sh_without_python(self):
        bindir = Path(tempfile.mkdtemp())
        try:
            for tool in ("dirname", "cat"):
                found = shutil.which(tool)
                assert found is not None, tool
                os.symlink(found, bindir / tool)
            out = hook("session-start", "{}", path=str(bindir))
            self.assertEqual(out, {"systemMessage": "idea plugin inactive: python3 3.9 or later not found"})
            self.assertIsNone(hook("prompt", "{}", path=str(bindir)))
            self.assertIsNone(hook("pre-tool", '{"tool_input": {"file_path": ".ideas/x"}}', path=str(bindir)))
        finally:
            shutil.rmtree(bindir)


class CheckHooksTest(unittest.TestCase):
    """Release 2: --session in the prefix, check settings, counts at session start and on every prompt."""

    def env(self, r: Repo, **extra: str) -> dict[str, str]:
        e = {"CLAUDE_PLUGIN_DATA": str(r.state), "CLAUDE_CONFIG_DIR": str(r.root.parent / "claude-config")}
        e.update(extra)
        return e

    def fake_egm(self, r: Repo) -> Path:
        conf = r.root.parent / "claude-config"
        install = r.root.parent / "egm-install" / "1.0.0"
        (install / "agents").mkdir(parents=True)
        (install / "agents" / "comprehension.md").write_text("# persona\n")
        (conf / "plugins").mkdir(parents=True)
        (conf / "plugins" / "installed_plugins.json").write_text(
            json.dumps({"version": 2, "plugins": {"egm@egm": [{"scope": "user", "installPath": str(install)}]}})
        )
        return install / "agents" / "comprehension.md"

    def test_no_persona_warning(self):
        """Release 4: the plugin's own reviewers need no EGM, so nothing warns, with EGM installed or not."""
        with temp_repo() as r:
            for installed in (False, True):
                if installed:
                    self.fake_egm(r)
                    r.run("open", "--title", "T", "--problem", "P")
                out = hook("session-start", {"cwd": str(r.root), "session_id": "abc-1"}, self.env(r))
                ctx = out["hookSpecificOutput"]["additionalContext"]
                for text in (ctx, out.get("systemMessage", "")):
                    self.assertNotIn("persona", text)
                    self.assertNotIn("EGM", text)
                    self.assertNotIn("brief", text)

    def test_no_persona_in_check_line(self):
        with temp_repo() as r:
            r.run("open", "--title", "T", "--problem", "P")
            r.run("record", "IDEA-001", stdin="**I-new1 — i**\n`stated` · Devon · 2026-12-15", session="S")
            ctx = hook("session-start", {"cwd": str(r.root)}, self.env(r))["hookSpecificOutput"]["additionalContext"]
            self.assertIn("  checks: changes not yet checked\n", ctx + "\n")
            self.assertNotIn("persona missing", ctx)

    def test_check_settings(self):
        self.assertEqual(hooks.check_settings({}), {"check_model": "sonnet", "auto_check": True})
        self.assertEqual(
            hooks.check_settings({"CLAUDE_PLUGIN_OPTION_CHECK_MODEL": "gpt", "CLAUDE_PLUGIN_OPTION_AUTO_CHECK": "no"}),
            {"check_model": "sonnet", "auto_check": True},
        )
        self.assertEqual(
            hooks.check_settings(
                {"CLAUDE_PLUGIN_OPTION_CHECK_MODEL": "inherit", "CLAUDE_PLUGIN_OPTION_AUTO_CHECK": "False"}
            ),
            {"check_model": "inherit", "auto_check": False},
        )

    def test_prefix_with_session(self):
        with temp_repo() as r:
            base = f"--dir {r.ideas.resolve()} --state {r.state.resolve()} --default-budget 1000"
            ctx = hook("session-start", {"cwd": str(r.root)}, self.env(r))["hookSpecificOutput"]["additionalContext"]
            self.assertIn(base + "\n", ctx)
            self.assertIn(
                "Settings: creation=suggest, summaries=true. Checks: check_model=sonnet, auto_check=true.", ctx
            )
            ctx = hook("session-start", {"cwd": str(r.root), "session_id": "abc-1"}, self.env(r))["hookSpecificOutput"][
                "additionalContext"
            ]
            self.assertIn(base + " --session abc-1\n", ctx)
            self.fake_egm(r)  # an installed EGM changes nothing (release 4)
            out = hook(
                "session-start",
                {"cwd": str(r.root), "session_id": "abc-1"},
                self.env(r, CLAUDE_PLUGIN_OPTION_AUTO_CHECK="false", CLAUDE_PLUGIN_OPTION_CHECK_MODEL="haiku"),
            )
            ctx = out["hookSpecificOutput"]["additionalContext"]
            self.assertIn(base + " --session abc-1 --no-auto-check\n", ctx)
            self.assertIn("Checks: check_model=haiku, auto_check=false.", ctx)
            ctx = hook("session-start", {"cwd": str(r.root)}, self.env(r, CLAUDE_PLUGIN_OPTION_AUTO_CHECK="false"))
            self.assertIn(base + "\n", ctx["hookSpecificOutput"]["additionalContext"])

    def test_session_start_counts(self):
        with temp_repo() as r:
            r.write_raw(
                "IDEA-001",
                make_idea(
                    release=2,
                    title="Retry policy",
                    I=["I-1 — The client retries.\n*contradicts:* CN-1"],
                    CN=["CN-1 — c"],
                    Q=[f"Q-{i} — q{i}?" for i in range(1, 9)],
                ),
            )
            r.write_raw("IDEA-002", make_idea(id="IDEA-002", title="Other", CN=["CN-1 — d"]))
            r.write_raw(
                "IDEA-003",
                make_idea(release=2, id="IDEA-003", title="Third", I=["I-1 — x\n*contradicts:* CN-1 in IDEA-002"]),
            )
            r.adopt_all()
            out = hook("session-start", {"cwd": str(r.root)}, self.env(r))
            self.assertEqual(
                out["systemMessage"], "idea: 3 active, 0 stalled, 0 changed outside the writer, 2 open Flaws"
            )
            os.environ["IDEA_NOW"] = "2026-12-15T10:00:00Z"
            try:
                _code, res, _ = r.run(
                    "record",
                    "IDEA-001",
                    stdin="**O-new1 — o**\n`stated` · Devon · 2026-12-15\n*addresses:* Q-1",
                    session="S",
                )
                r.run("findings", "IDEA-001", "--record", str(res["review"]["check"]), stdin="O-1 | x | y", session="S")
                r.run("record", "IDEA-001", stdin="**I-new1 — i**\n`stated` · Devon · 2026-12-15", session="S")
                out = hook("session-start", {"cwd": str(r.root)}, self.env(r, CLAUDE_PLUGIN_OPTION_AUTO_CHECK="false"))
                self.assertEqual(
                    out["systemMessage"],
                    "idea: 3 active, 1 stalled, 0 changed outside the writer, "
                    "1 open finding, 2 open Flaws · automatic checks off",
                )
                ctx = out["hookSpecificOutput"]["additionalContext"]
                self.assertIn(
                    "  checks: 1 open finding (F-1), 1 open Flaw (FL-1 contradiction), changes not yet checked",
                    ctx,
                )
                # IDEA-003's contradiction, written by the migration, targets CN-1 of IDEA-002 too.
                self.assertIn("  checks: 1 open Flaw (FL-1 in IDEA-003 contradiction)", ctx)
                os.environ["IDEA_NOW"] = "2026-12-15T10:30:00Z"
                ctx = hook("session-start", {"cwd": str(r.root)}, self.env(r))["hookSpecificOutput"][
                    "additionalContext"
                ]
                self.assertNotIn("a check was lost", ctx)
                os.environ["IDEA_NOW"] = "2026-12-15T10:31:00Z"
                ctx = hook("session-start", {"cwd": str(r.root)}, self.env(r))["hookSpecificOutput"][
                    "additionalContext"
                ]
                self.assertIn("1 open Flaw (FL-1 contradiction), a check was lost", ctx)
            finally:
                os.environ.pop("IDEA_NOW", None)

    def test_context_cap_with_check_lines(self):
        with temp_repo() as r:
            for n in range(1, 16):
                r.write_raw(
                    f"IDEA-{n:03d}",
                    make_idea(
                        release=2,
                        id=f"IDEA-{n:03d}",
                        title=("A rather long title " * 6).strip(),
                        I=["I-1 — x\n*contradicts:* CN-1", "I-2 — y\n*contradicts:* CN-2"],
                        CN=["CN-1 — c", "CN-2 — d"],
                        update_count=4,
                        reports_since_progress=3,
                    ),
                )
            r.adopt_all()
            out = hook("session-start", {"cwd": str(r.root)}, self.env(r))
            self.assertIn("30 open Flaws", out["systemMessage"])
            ctx = out["hookSpecificOutput"]["additionalContext"]
            self.assertLessEqual(len(ctx), 2000)
            listed = [line for line in ctx.split("Stalled")[0].splitlines() if line.startswith("- IDEA")]
            checks = [line for line in ctx.splitlines() if line.startswith("  checks:")]
            self.assertEqual(len(listed), len(checks))
            self.assertGreater(len(checks), 0)

    def test_prompt_counts(self):
        with temp_repo() as r:
            r.write_raw(
                "IDEA-001",
                make_idea(
                    release=2,
                    title="Retry policy",
                    I=["I-1 — x\n*contradicts:* CN-1"],
                    CN=["CN-1 — c"],
                    Q=[f"Q-{i} — q{i}?" for i in range(1, 9)],
                ),
            )
            r.adopt_all()
            r.run("select", "IDEA-001")
            self.assertEqual(
                hook("prompt", {"cwd": str(r.root)}, self.env(r)),
                {"systemMessage": "Selected idea: IDEA-001 — Retry policy"},
            )
            _code, res, _ = r.run(
                "record",
                "IDEA-001",
                stdin="**O-new1 — o**\n`stated` · Devon · 2026-12-15\n*addresses:* Q-1",
                session="S",
            )
            r.run("findings", "IDEA-001", "--record", str(res["review"]["check"]), stdin="O-1 | x | y", session="S")
            self.assertEqual(
                hook("prompt", {"cwd": str(r.root)}, self.env(r)),
                {
                    "systemMessage": "Selected idea: IDEA-001 — Retry policy · 1 open finding · "
                    "1 open Flaw (FL-1 contradiction)"
                },
            )
            r.run("record", "IDEA-001", stdin="**O-new1 — p**\n`stated` · Devon · 2026-12-15\n*addresses:* Q-2")
            self.assertEqual(
                hook("prompt", {"cwd": str(r.root)}, self.env(r)),
                {"systemMessage": "Selected idea: IDEA-001 — Retry policy"},
            )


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

    def test_prompt_with_counts(self):
        from tests import perf

        with temp_repo() as r:
            perf.populate(r)
            env = {"CLAUDE_PLUGIN_DATA": str(r.state)}
            code, out, _ = r.run(
                "record",
                "IDEA-050",
                stdin=(
                    "**I-new1 — i**\n`stated` · Devon · 2026-12-15\n\n"
                    f"**FL-new1 — contradiction: I-new1 and I-1 disagree**\n{FLP}\n*targets:* I-new1, I-1"
                ),
                session="S",
            )
            assert code == 0, out
            t = time.monotonic()
            shown = hook("prompt", {"cwd": str(r.root)}, env)
            prompt_s = time.monotonic() - t
            t = time.monotonic()
            hook("session-start", {"cwd": str(r.root), "session_id": "S"}, env)
            start_s = time.monotonic() - t
            print(f"\nwith counts: prompt hook {prompt_s * 1000:.0f} ms, session-start hook {start_s * 1000:.0f} ms")
            self.assertIn("1 open Flaw (FL-1 contradiction)", shown["systemMessage"])
            self.assertLess(prompt_s, 0.2)
            self.assertLess(start_s, 2.0)


class StagingHooksTest(unittest.TestCase):
    def env(self, r: Repo) -> dict[str, str]:
        return {"CLAUDE_PLUGIN_DATA": str(r.state), "CLAUDE_CONFIG_DIR": str(r.root.parent / "claude-config")}

    def test_session_start(self):
        with temp_repo() as r:
            setup(r)
            stage(r, "IDEA-001", CUJ7)
            out = hook("session-start", {"cwd": str(r.root)}, self.env(r))
            self.assertIn("1 import waiting", out["systemMessage"])
            self.assertTrue(out["systemMessage"].startswith("idea: 1 active, "))
            ctx = out["hookSpecificOutput"]["additionalContext"]
            self.assertIn("Imports waiting (1):\n- IMPORT-001 → IDEA-001, 7 items", ctx)
            for _ in range(9):
                stage(r, "IDEA-001", I1)
            out = hook("session-start", {"cwd": str(r.root)}, self.env(r))
            self.assertIn("10 imports waiting", out["systemMessage"])
            ctx = out["hookSpecificOutput"]["additionalContext"]
            self.assertLessEqual(len(ctx), 2000)
            self.assertIn("Imports waiting (10", ctx)

    def test_session_start_many_ideas_cap(self):
        with temp_repo() as r:
            setup(r)
            for n in range(2, 13):
                r.write_raw(f"IDEA-{n:03d}", make_idea(id=f"IDEA-{n:03d}", title=("A long title " * 6).strip()))
            r.adopt_all()
            for _ in range(10):
                stage(r, "IDEA-001", I1)
            out = hook("session-start", {"cwd": str(r.root)}, self.env(r))
            self.assertLessEqual(len(out["hookSpecificOutput"]["additionalContext"]), 2000)
            self.assertIn("10 imports waiting", out["systemMessage"])

    def test_contradicted_answer_counted(self):
        with temp_repo() as r:
            flaw = f"FL-1 — contradiction: I-1 and CN-1 cannot both hold\n{FLP}\n*targets:* I-1, CN-1"
            setup(r, target_idea(I=["I-1 — The client retries.\n`discovered` · x · 2026-12-13"], FL=[flaw]))
            ctx = hook("session-start", {"cwd": str(r.root)}, self.env(r))["hookSpecificOutput"]["additionalContext"]
            self.assertIn("2 warnings", ctx)  # contradicted-answer, and CN-1 stands with an open Flaw


if __name__ == "__main__":
    unittest.main()
