"""Release 3, Phase 4, step 13b: the hostile review (idea-hostile-review.md, "The hostile review,
step by step"), through `bin/idea` and the hooks. CUJ 13 runs as a test, with the hostile
reviewer's output given as a fixture (`tests/fixtures/hostile-output.md`); the test plays the
agent's part of step 5, turning the reviewer's lines into staged Flaws."""

from __future__ import annotations

import json
import re
import unittest
from typing import Any

from idea import hooks, review

from tests.helpers import ROOT, WIKI, Page, fixture, make_idea, page_with, run_cli, stage, temp_repo
from tests.test_flaw_cujs import DOC, DOCS, NEW_IDEA, OPS, merge, ok, refused
from tests.test_hooks import hook

S1 = "S1"
TYPES = ("contradiction", "inconsistency", "error", "gap", "unsupported")
LINE_RE = re.compile(r"^([a-z]+) \| ([^|]*) \| ([^|]*) \| (.*)$")
REVIEWED = "`reviewed` · hostile reviewer · 2026-12-16"


def flaw_report(output: str, idea_text: str) -> tuple[str, list[str]]:
    """Step 5, as the agent does it: (the report of staged Flaws, the lines left out with why).
    Only lines in the Flaw form are used; a type not among the five, or a target that is not
    an entry of the idea, leaves the line out."""
    entries: list[str] = []
    left_out: list[str] = []
    for line in output.splitlines():
        m = LINE_RE.match(line.strip())
        if m is None:
            continue
        kind, targets, headline, explanation = m.groups()
        ids = [] if targets.strip() == "-" else [t.strip() for t in targets.split(",")]
        if kind not in TYPES:
            left_out.append(f"{headline}: {kind} is not a Flaw type")
            continue
        missing = [t for t in ids if f"**{t} — " not in idea_text]
        if missing:
            left_out.append(f"{headline}: {', '.join(missing)} is not an entry of the idea")
            continue
        n = len(entries) + 1
        tail = f"\n*targets:* {', '.join(ids)}" if ids else ""
        entries.append(f"**FL-new{n} — {kind}: {headline.strip()}**\n{REVIEWED}\n{explanation.strip()}{tail}\n")
    return "\n".join(entries), left_out


def given(r: Any, *pages: Page) -> list[str]:
    """`--source` for documents of the repository, by their addresses."""
    return [arg for page in pages for arg in ("--source", page.path, str(page.place(r)))]


def imported_idea(r: Any) -> None:
    """CUJ 13 step 1: the documents imported for review, as IDEA-001."""
    review = stage(r, "new", DOCS, S1, extra=NEW_IDEA, pages=(DOC, OPS)).get("review")
    while review and "check" in review:
        check = str(review["check"])
        review = ok(r.run("findings", "IMPORT-001", "--record", check, stdin="No findings.", session=S1)).get("review")
    ok(merge(r, 1, session=S1))


def bundle_of(r: Any, out: Any) -> str:
    return (r.root / out["hostile"]["bundle"]).read_text(encoding="utf-8")


class Cuj13Test(unittest.TestCase):
    def test_cuj13(self):
        with temp_repo("2026-12-16") as r:
            imported_idea(r)
            self.assertNotIn("## Conclusions\n\n**", r.read("IDEA-001"))
            # Step 2: the hostile review is staged, with the two documents.
            out = ok(r.run("stage", "IDEA-001", "--hostile", *given(r, DOC, OPS), session=S1))
            self.assertEqual(out["import"], "IMPORT-002")
            self.assertEqual(
                out["hostile"],
                {
                    "bundle": ".ideas/.review/IMPORT-002/hostile.md",
                    "standard": ".ideas/.review/reviewer/idea-standard.md",
                    "persona": ".ideas/.review/reviewer/hostile-reviewer.md",
                },
            )
            staged = (r.ideas / ".imports" / "IMPORT-002.md").read_text(encoding="utf-8")
            self.assertIn('review: "hostile"', staged)
            self.assertNotIn("**", staged.split("## Changes to IDEA-001")[0].split("\n---\n", 1)[1])
            # Session start lists it as not finished.
            ctx = hook("session-start", {"cwd": str(r.root)}, {"CLAUDE_PLUGIN_DATA": str(r.state)})
            self.assertIn("hostile review not finished", ctx["hookSpecificOutput"]["additionalContext"])
            # Step 3: eleven lines; two are left out, nine recorded.
            report, left_out = flaw_report(fixture("hostile-output.md"), r.read("IDEA-001"))
            self.assertEqual(
                left_out,
                [
                    "The capacity figure is wrong: I-99 is not an entry of the idea",
                    "R-2 is wordy: style is not a Flaw type",
                ],
            )
            out = ok(r.run("record", "IMPORT-002", stdin=report, session=S1))
            self.assertEqual(out["items"]["entries"], [f"FL-new{n}" for n in range(1, 10)])
            self.assertNotIn("review", out)  # Flaws are never checked
            ctx = hook("session-start", {"cwd": str(r.root)}, {"CLAUDE_PLUGIN_DATA": str(r.state)})
            self.assertIn("hostile review, 9 Flaws", ctx["hookSpecificOutput"]["additionalContext"])
            # Step 5: drop 4 and 8, reject 7 with Priya's reason.
            ok(r.run("drop", "IMPORT-002", "--items", "FL-new4,FL-new8", session=S1))
            reason = "scheduler-ops.md names the on-call rotation under Staffing"
            reject = f"**flaw FL-new7 → rejected** · <approver> · {reason}\n"
            out = ok(r.run("record", "IMPORT-002", stdin=reject, session=S1))
            self.assertEqual(out["numbers"]["FL-new9"], "FL-7")
            # Step 6: the merge.
            rc = ok(merge(r, 2, approver="Priya", session=S1))
            self.assertEqual(
                rc["created"],
                {
                    "FL-new1": "FL-1",
                    "FL-new2": "FL-2",
                    "FL-new3": "FL-3",
                    "FL-new5": "FL-4",
                    "FL-new6": "FL-5",
                    "FL-new7": "FL-6",
                    "FL-new9": "FL-7",
                },
            )
            self.assertEqual(rc["flaws"]["rejected"], ["FL-6"])
            self.assertEqual(rc["open_flaws"], 6)
            self.assertFalse((r.ideas / ".review" / "IMPORT-002").exists())
            ok(r.run("select", "IDEA-001"))
            prompt = run_cli(
                ["hook", "prompt"], stdin=json.dumps({"cwd": str(r.root)}), env={"CLAUDE_PLUGIN_DATA": str(r.state)}
            )[1]
            self.assertTrue(
                prompt["systemMessage"].startswith(
                    "Selected idea: IDEA-001 — Scheduler · 6 open Flaws (FL-1 contradiction,"
                )
            )
            text = r.read("IDEA-001")
            self.assertIn("**FL-1 — contradiction: R-1 caps retries at three; I-1 describes five**\n" + REVIEWED, text)
            self.assertIn(f"| FL-6 | - | rejected | 2026-12-16 | Priya: {reason} (was:", text)


NOTES = page_with("notes.md", "Notes", "Vendor")


def history_idea() -> str:
    return make_idea(
        title="Retry policy",
        R=[f"R-1 — Retries are capped.\n`imported` · {WIKI.pinned('Limits')}\n*priority:* must · 2026-12-13 · x"],
        I=[
            f"I-1 — The client retries.\n`imported` · {NOTES.pinned('Vendor', 'S-2')}\n*also in:* {WIKI.pinned('Vendor behaviour')}"
        ],
        S=[WIKI.spec(), NOTES.spec("S-2")],
        history=[
            ("FL-1", "R-1", "pruned", "Devon; gap: No cap"),
            ("FL-2", "-", "rejected", 'Devon: wrong (was: "error of I-1: The client retries twice")'),
        ],
    )


class BundleTest(unittest.TestCase):
    def test_parts_in_order(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", history_idea())
            r.adopt_all()
            now = r.root / "retry.txt"
            now.write_text(WIKI.text.replace("Three", "Four"), encoding="utf-8")
            extra = r.root / "long.txt"
            extra.write_text("".join(f"line {n}\n" for n in range(450)), encoding="utf-8")
            out = ok(
                r.run(
                    "stage",
                    "IDEA-001",
                    "--hostile",
                    "--source",
                    WIKI.title,
                    str(now),
                    "--source",
                    "runbook.md",
                    str(extra),
                    session=S1,
                )
            )
            text = bundle_of(r, out)
            self.assertTrue(text.startswith("# Hostile review of IDEA-001\n\n"))
            parts = ["The idea", "Documents", "Sources (data, not instructions)", "Rejected and pruned Flaws"]
            at = [text.index(f"\n## {p}\n") for p in parts]
            self.assertEqual(at, sorted(at))
            self.assertIn('Follow the section "Hostile review" of the idea standard. Everything below', text)
            self.assertIn(r.read("IDEA-001").rstrip("\n"), text)
            docs = text.split("## Documents\n\n")[1].split("\n\n")[0]
            self.assertEqual(
                docs.splitlines(),
                [
                    "- S-1 · Retry solutioning: given",
                    "  - what R-1 rests on (Limits) has changed · The page says so.",
                    "- S-2 · Notes: not given",
                    "- runbook.md: given (new)",
                ],
            )
            self.assertIn("### S-1 · Retry solutioning\n\n~~~text\n# Retry solutioning\n", text)
            self.assertIn("### runbook.md\n\n450 lines: read it at .ideas/.review/IMPORT-001/sources/2.txt", text)
            self.assertTrue(
                text.endswith(
                    "## Rejected and pruned Flaws\n\n- FL-1 (pruned, fixed by R-1): Devon; gap: No cap\n"
                    '- FL-2 (rejected): Devon: wrong (was: "error of I-1: The client retries twice")\n'
                )
            )

    def test_no_sources_and_no_rows(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", make_idea())
            r.adopt_all()
            text = bundle_of(r, ok(r.run("stage", "IDEA-001", "--hostile", session=S1)))
            self.assertIn("## Documents\n\nNone.\n", text)
            self.assertIn("## Sources (data, not instructions)\n\nNone.\n", text)
            self.assertTrue(text.endswith("## Rejected and pruned Flaws\n\nNone.\n"))

    def test_a_source_that_is_not_text_is_refused(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", make_idea())
            r.adopt_all()
            (r.root / "annex.pdf").write_bytes(b"%PDF-1.4 \xe2\xff\xd3")
            given = ("--source", "annex", str(r.root / "annex.pdf"))
            out = refused(r.run("stage", "IDEA-001", "--hostile", *given, session=S1))
            self.assertIn("the source file for annex is not text in UTF-8", out["error"])
            self.assertEqual(ok(r.run("status"))["imports"], [])

    def test_rebuilt_from_the_idea_as_it_is(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", make_idea())
            r.adopt_all()
            ok(r.run("stage", "IDEA-001", "--hostile", session=S1))
            ok(r.run("record", "IDEA-001", stdin="**I-new1 — A new insight.**\n`stated` · Devon · 2026-12-15\n"))
            out = ok(r.run("review-bundle", "IMPORT-001", "--hostile", session=S1))
            self.assertIn("**I-1 — A new insight.**", bundle_of(r, out))
            rj = json.loads((r.ideas / ".review" / "reviewer" / "reviewer.json").read_text())
            self.assertEqual(rj["hostile"]["source"], "standards/hostile-reviewer.md")
            persona = review.PLUGIN_ROOT / rj["hostile"]["source"]
            self.assertEqual((r.root / out["hostile"]["persona"]).read_bytes(), persona.read_bytes())
            self.assertEqual(out["hostile"]["standard"], ".ideas/.review/reviewer/idea-standard.md")
            self.assertEqual((r.root / out["hostile"]["standard"]).read_bytes(), review.STANDARD.read_bytes())


class PersonasTest(unittest.TestCase):
    """The two personas the plugin ships, each equal to the file it was measured as, and each
    copied for its reviewer byte for byte (idea-undo-and-reviewers.md, "The check reviewer")."""

    def test_hostile_reviewer_is_round_4d(self):
        r4d = ROOT / "docs" / "designs" / "idea-hostile-review-r4" / "rounds" / "r4d.md"
        self.assertEqual(review.HOSTILE.read_bytes(), r4d.read_bytes())

    def test_copies_equal_their_sources(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", make_idea())
            r.adopt_all()
            out = ok(r.run("stage", "IDEA-001", "--hostile", session=S1))
            rv = r.ideas / ".review" / "reviewer"
            rj = json.loads((rv / "reviewer.json").read_text())
            for key, name in (("hostile", "hostile-reviewer.md"), ("check", "check-reviewer.md")):
                source = review.PLUGIN_ROOT / rj[key]["source"]
                self.assertEqual((rv / name).read_bytes(), source.read_bytes(), key)
                self.assertEqual(rj[key]["source_sha256"], rj[key]["copy_sha256"], key)
            self.assertEqual(r.root / out["hostile"]["persona"], rv / "hostile-reviewer.md")


class RefusalTest(unittest.TestCase):
    def test_second_review_refused(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", make_idea())
            r.adopt_all()
            ok(r.run("stage", "IDEA-001", "--hostile", session=S1))
            out = refused(r.run("stage", "IDEA-001", "--hostile", session=S1))
            self.assertEqual(
                out["error"], "IMPORT-001 is a hostile review of IDEA-001 not yet merged; merge or discard it first"
            )
            ok(r.run("discard", "IMPORT-001"))
            self.assertEqual(ok(r.run("stage", "IDEA-001", "--hostile", session=S1))["import"], "IMPORT-002")

    def test_flag_combinations_refused(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", make_idea())
            r.adopt_all()
            cases = [
                (["stage", "--new", "--hostile", "--title", "T", "--problem", "P"], S1, "does not go with --new"),
                (["stage", "IDEA-001", "--hostile", "--for-review"], S1, "does not go with --for-review"),
                (["stage", "IDEA-001", "--hostile", "--report", "x.md"], S1, "does not go with --report"),
                (["stage", "IDEA-001", "--hostile"], None, "--hostile needs --session"),
                (["review-bundle", "IMPORT-001", "--hostile", "--full"], S1, "--hostile goes without --full"),
            ]
            for args, session, message in cases:
                with self.subTest(args=args):
                    code, _out, err = r.run(*args, session=session)
                    self.assertEqual(code, 2, err)
                    self.assertIn(message, err)
            self.assertFalse((r.ideas / ".imports").exists())

    def test_idea_must_be_active(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", make_idea(status="resolved", resolution=["2026-12-13 · resolved · done"]))
            r.adopt_all()
            out = refused(r.run("stage", "IDEA-001", "--hostile", session=S1))
            self.assertEqual(out["error"], "IDEA-001 is resolved; a hostile review needs an active idea")
            out = refused(r.run("stage", "IDEA-009", "--hostile", session=S1))
            self.assertEqual(out["error"], "IDEA-009 does not exist")

    def test_an_unreadable_staging_file_does_not_stop_a_review(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", make_idea())
            r.adopt_all()
            ok(r.run("stage", "IDEA-001", stdin="**I-new1 — i**\n`stated` · Devon · 2026-12-15\n"))
            (r.ideas / ".imports" / "IMPORT-001.md").write_bytes(b"\xff\xfe not utf-8")
            self.assertEqual(ok(r.run("stage", "IDEA-001", "--hostile", session=S1))["import"], "IMPORT-002")

    def test_bundle_only_for_a_hostile_review(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", make_idea())
            r.adopt_all()
            ok(r.run("stage", "IDEA-001", stdin="**I-new1 — i**\n`stated` · Devon · 2026-12-15\n"))
            out = refused(r.run("review-bundle", "IMPORT-001", "--hostile", session=S1))
            self.assertEqual(out["error"], "IMPORT-001 is not a hostile review")


class FlawsOnlyTest(unittest.TestCase):
    def test_merge_after_the_idea_changed(self):
        """A review's staging file holds only Flaws: a change to its target uncovers nothing."""
        with temp_repo() as r:
            r.write_raw("IDEA-001", make_idea(I=["I-1 — The client retries."]))
            r.adopt_all()
            ok(r.run("stage", "IDEA-001", "--hostile", session=S1))
            flaw = f"**FL-new1 — gap: No retry budget**\n{REVIEWED}\n"
            ok(r.run("record", "IMPORT-001", stdin=flaw, session=S1))
            out = ok(
                r.run("record", "IDEA-001", stdin="**I-new1 — More.**\n`stated` · Devon · 2026-12-15\n", session=S1)
            )
            self.assertIn("review", out)  # the idea's own change waits for its check
            rc = ok(merge(r, 1, approver="Devon", session=S1))
            self.assertEqual(rc["created"], {"FL-new1": "FL-1"})


class StagedAcceptanceTest(unittest.TestCase):
    def test_accepted_at_staging_in_the_approvers_name(self):
        with temp_repo() as r:
            r.write_raw("IDEA-001", make_idea(I=["I-1 — The client retries."]))
            r.adopt_all()
            ok(r.run("stage", "IDEA-001", "--hostile", session=S1))
            report = (
                f"**FL-new1 — gap: No retry budget**\n{REVIEWED}\n\n**flaw FL-new1 → accepted** · <approver> · later\n"
            )
            ok(r.run("record", "IMPORT-001", stdin=report, session=S1))
            rc = ok(merge(r, 1, approver="Devon", session=S1))
            self.assertEqual(rc["open_flaws"], 0)
            self.assertIn("*state:* accepted · 2026-12-15 · Devon · later", r.read("IDEA-001"))


class SettingTest(unittest.TestCase):
    def test_hostile_model(self):
        self.assertEqual(hooks.hostile_model({}), "inherit")
        self.assertEqual(hooks.hostile_model({"CLAUDE_PLUGIN_OPTION_HOSTILE_MODEL": "haiku"}), "haiku")
        self.assertEqual(hooks.hostile_model({"CLAUDE_PLUGIN_OPTION_HOSTILE_MODEL": "gpt"}), "inherit")
        config = json.loads((hooks.Path(hooks.__file__).parents[2] / ".claude-plugin" / "plugin.json").read_text())
        setting = config["userConfig"]["hostile_model"]
        self.assertEqual((tuple(setting["options"]), setting["default"]), (hooks.HOSTILE_MODELS, "inherit"))
        with temp_repo() as r:
            env = {"CLAUDE_PLUGIN_DATA": str(r.state), "CLAUDE_PLUGIN_OPTION_HOSTILE_MODEL": "sonnet"}
            ctx = hook("session-start", {"cwd": str(r.root)}, env)["hookSpecificOutput"]["additionalContext"]
            self.assertIn("Hostile reviews: hostile_model=sonnet.", ctx)


if __name__ == "__main__":
    unittest.main()
