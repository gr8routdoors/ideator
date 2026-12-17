"""Release 3, Phase 2: migrating release 2's contradictions (idea-hostile-review.md,
"Migrating release 2's contradictions"), through bin/idea."""

from __future__ import annotations

import unittest
from typing import Any

from tests.helpers import Repo, make_idea, temp_repo

TODAY = "2026-12-15"
REVIEWED = f"`reviewed` · release 2 contradicts link · {TODAY}"


def contradiction(n: int, first: str, second: str, *, both: bool = False) -> str:
    carriers = f"links on {first} and {second}" if both else f"link on {first}"
    return (
        f"FL-{n} — contradiction: {first} and {second} cannot both hold\n{REVIEWED}\n"
        f"Recorded in release 2 by the contradicts {carriers}.\n*targets:* {first}, {second}"
    )


def release2(**kw: Any) -> str:
    return make_idea(migrated=False, **kw)


def committed(r: Repo, *ideas: tuple[str, str]) -> None:
    """Place release 2 files as a `git pull` would: committed, so not changed outside."""
    for idea_id, text in ideas:
        r.write_raw(idea_id, text, archived='status: "abandoned"' in text or 'status: "superseded"' in text)
    r.commit()


def migrate(r: Repo) -> dict[str, Any]:
    code, out, err = r.run("migrate")
    assert code == 0, (out, err)
    return out


class WithinOneIdeaTest(unittest.TestCase):
    def test_a_pair_within_one_idea(self):
        with temp_repo(TODAY) as r:
            committed(r, ("IDEA-001", release2(I=["I-1 — no\n*contradicts:* CN-1"], CN=["CN-1 — c"])))
            out = migrate(r)
            self.assertEqual(
                out,
                {
                    "ok": True,
                    "migrated": [{"id": "IDEA-001", "flaws": [{"flaw": "FL-1", "pair": "I-1 contradicts CN-1"}]}],
                },
            )
            expected = make_idea(
                I=["I-1 — no\n*contradicts:* CN-1"],
                CN=["CN-1 — c"],
                FL=[contradiction(1, "I-1", "CN-1")],
                updated=TODAY,
            )
            self.assertEqual(r.read("IDEA-001"), expected)
            self.assertEqual(migrate(r), {"ok": True, "migrated": []})  # idempotent
            problems = r.run("check", "IDEA-001")[1]["problems"]
            self.assertEqual(
                [(p["severity"], p["code"]) for p in problems if p["severity"] != "info"],
                [("warning", "flawed-conclusion")],
            )

    def test_both_sides_linked_and_the_order_of_pairs(self):
        with temp_repo(TODAY) as r:
            text = release2(
                I=["I-1 — a\n*contradicts:* CN-2", "I-2 — b\n*contradicts:* CN-1"],
                CN=["CN-1 — c\n*contradicts:* I-2", "CN-2 — d"],
            )
            committed(r, ("IDEA-001", text))
            out = migrate(r)
            self.assertEqual(
                out["migrated"][0]["flaws"],
                [{"flaw": "FL-1", "pair": "I-1 contradicts CN-2"}, {"flaw": "FL-2", "pair": "I-2 contradicts CN-1"}],
            )
            self.assertIn("\n".join(contradiction(2, "I-2", "CN-1", both=True).split("\n")[2:]), r.read("IDEA-001"))

    def test_targets_are_the_sides_followed_forward(self):
        with temp_repo(TODAY) as r:
            text = release2(
                I=["I-1 — a\n*contradicts:* O-1", "I-5 — the option, promoted"],
                history=[("O-1", "I-5", "promoted", "x")],
            )
            committed(r, ("IDEA-001", text))
            self.assertEqual(migrate(r)["migrated"][0]["flaws"][0]["pair"], "I-1 contradicts I-5")


class AcrossIdeasTest(unittest.TestCase):
    def test_both_active_goes_to_the_carrier(self):
        with temp_repo(TODAY) as r:
            one = release2(CN=["CN-1 — c", "CN-2 — d"])
            two = release2(id="IDEA-002", I=["I-2 — no\n*contradicts:* CN-1 in IDEA-001"])
            committed(r, ("IDEA-001", one), ("IDEA-002", two))
            out = migrate(r)
            self.assertEqual(
                out["migrated"],
                [{"id": "IDEA-002", "flaws": [{"flaw": "FL-1", "pair": "I-2 contradicts CN-1 in IDEA-001"}]}],
            )
            self.assertIn("## Flaws\n\n*(none yet)*", r.read("IDEA-001"))
            code, out, _ = r.run("record", "IDEA-001", "--reconcile", stdin="**confirm CN-1** · Devon")
            self.assertEqual(code, 1)
            self.assertEqual(
                out["error"],
                "IDEA-001 cannot confirm CN-1 as a conclusion: it is targeted by an open Flaw: FL-1 in IDEA-002 "
                "(contradiction); settle it there",
            )
            code, out, _ = r.run("record", "IDEA-001", "--reconcile", stdin="**confirm CN-2** · Devon")
            self.assertEqual(code, 0, out)  # OQ1: only its targets
            code, out, _ = r.run("resolve", "IDEA-001", "--summary", "done")
            self.assertIn("IDEA-001 is targeted by an open Flaw: FL-1 in IDEA-002 (contradiction)", out["error"])

    def test_both_carry_goes_to_the_lower_number(self):
        with temp_repo(TODAY) as r:
            one = release2(CN=["CN-1 — c\n*contradicts:* I-2 in IDEA-002"])
            two = release2(id="IDEA-002", I=["I-2 — no\n*contradicts:* CN-1 in IDEA-001"])
            committed(r, ("IDEA-001", one), ("IDEA-002", two))
            out = migrate(r)
            self.assertEqual(out["migrated"][0]["id"], "IDEA-001")
            self.assertIn(contradiction(1, "CN-1", "I-2 in IDEA-002", both=True).split("\n")[2], r.read("IDEA-001"))

    def test_a_resolved_side(self):
        with temp_repo(TODAY) as r:
            one = release2(I=["I-1 — no"])
            done = release2(
                id="IDEA-002",
                status="resolved",
                resolution=["2026-12-01 · resolved · x"],
                CN=["CN-1 — c\n*contradicts:* I-1 in IDEA-001"],
            )
            committed(r, ("IDEA-001", one), ("IDEA-002", done))
            out = migrate(r)
            self.assertEqual(
                out["migrated"],
                [{"id": "IDEA-001", "flaws": [{"flaw": "FL-1", "pair": "CN-1 in IDEA-002 contradicts I-1"}]}],
            )
            self.assertIn("## Flaws\n\n*(none yet)*", r.read("IDEA-002"))  # every status gains the section

    def test_pairs_not_migrated(self):
        cases = {
            "two resolved": ("resolved", "resolved"),
            "an archived side": ("active", "abandoned"),
        }
        for name, (s1, s2) in cases.items():
            with self.subTest(name), temp_repo(TODAY) as r:
                res = ["2026-12-01 · resolved · x"]
                one = release2(
                    status=s1,
                    resolution=res if s1 == "resolved" else [],
                    I=["I-1 — no\n*contradicts:* CN-1 in IDEA-002"],
                )
                two = release2(
                    id="IDEA-002",
                    status=s2,
                    resolution=["2026-12-01 · abandoned · x"] if s2 == "abandoned" else res,
                    CN=["CN-1 — c"],
                )
                committed(r, ("IDEA-001", one), ("IDEA-002", two))
                self.assertEqual(migrate(r), {"ok": True, "migrated": []})


class WhenTest(unittest.TestCase):
    def test_a_refused_command_still_migrates(self):
        with temp_repo(TODAY) as r:
            committed(r, ("IDEA-001", release2(I=["I-1 — no\n*contradicts:* CN-1"], CN=["CN-1 — c"])))
            code, out, _ = r.run("record", "IDEA-001", "--reconcile", stdin="**confirm CN-1** · Devon")
            self.assertEqual(code, 1)
            self.assertIn("FL-1 (contradiction); fix or reject it first", out["error"])
            self.assertEqual(
                out["migrated"], [{"id": "IDEA-001", "flaws": [{"flaw": "FL-1", "pair": "I-1 contradicts CN-1"}]}]
            )
            self.assertIn("**FL-1 — contradiction: I-1 and CN-1 cannot both hold**", r.read("IDEA-001"))
            code, out, _ = r.run("resolve", "IDEA-001", "--summary", "done")
            self.assertEqual(out["error"], "IDEA-001 has an open Flaw: FL-1 (contradiction); fix or reject it first")
            self.assertNotIn("migrated", out)

    def test_a_file_changed_outside_waits_for_adopt(self):
        with temp_repo(TODAY) as r:
            committed(r, ("IDEA-001", release2(CN=["CN-1 — c"])))
            r.write_raw("IDEA-002", release2(id="IDEA-002", I=["I-2 — no\n*contradicts:* CN-1 in IDEA-001"]))
            out = migrate(r)
            self.assertEqual(out["not_migrated"], [{"id": "IDEA-002", "reason": "changed outside the writer"}])
            self.assertEqual(out["migrated"], [])
            code, out, _ = r.run("adopt", "IDEA-002")
            self.assertEqual(code, 0, out)
            self.assertEqual(
                out["migrated"],
                [{"id": "IDEA-002", "flaws": [{"flaw": "FL-1", "pair": "I-2 contradicts CN-1 in IDEA-001"}]}],
            )
            self.assertNotIn("not_migrated", out)
            self.assertEqual(migrate(r), {"ok": True, "migrated": []})

    def test_same_text_from_two_checkouts(self):
        texts: list[str] = []
        for _ in range(2):
            with temp_repo(TODAY) as r:
                committed(
                    r,
                    (
                        "IDEA-001",
                        release2(I=["I-1 — no\n*contradicts:* CN-1", "I-2 — x\n*contradicts:* I-1"], CN=["CN-1 — c"]),
                    ),
                )
                migrate(r)
                texts.append(r.read("IDEA-001"))
        self.assertEqual(texts[0], texts[1])

    def test_new_ideas_are_migrated(self):
        with temp_repo(TODAY) as r:
            code, out, _ = r.run("open", "--title", "T", "--problem", "P?")
            self.assertEqual(code, 0, out)
            self.assertIn("## Flaws\n\n*(none yet)*\n\n### Fixed\n\n*(none yet)*", r.read("IDEA-001"))
            self.assertNotIn("migrated", out)


class ResolveTest(unittest.TestCase):
    def test_accepted_flaws_are_listed(self):
        with temp_repo(TODAY) as r:
            flaw = "FL-1 — gap: g\n`reviewed` · Priya · 2026-12-14\n*state:* accepted · 2026-12-14 · Priya · later"
            r.write_raw("IDEA-001", make_idea(FL=[flaw, "FL-2 — gap: h\n`reviewed` · Priya · 2026-12-14"]))
            r.adopt_all()
            code, out, _ = r.run("resolve", "IDEA-001", "--summary", "done")
            self.assertEqual(out["error"], "IDEA-001 has an open Flaw: FL-2 (gap); fix, accept or reject it first")
            code, out, _ = r.run("record", "IDEA-001", "--reconcile", stdin="**flaw FL-2 → rejected** · Priya · no")
            self.assertEqual(code, 0, out)
            code, out, _ = r.run("resolve", "IDEA-001", "--summary", "done")
            self.assertEqual(code, 0, out)
            self.assertIn(f"- {TODAY} · flaws accepted · FL-1", r.read("IDEA-001"))

    def test_several_open_flaws_cuj14_step7(self):
        with temp_repo(TODAY) as r:
            flaws = [
                "FL-3 — inconsistency: names\n`reviewed` · hostile reviewer · 2026-12-14\n*targets:* I-1",
                "FL-7 — gap: g\n`reviewed` · hostile reviewer · 2026-12-14",
            ]
            r.write_raw("IDEA-001", make_idea(I=["I-1 — i"], FL=flaws))
            r.adopt_all()
            code, out, _ = r.run("resolve", "IDEA-001", "--summary", "done")
            self.assertEqual(code, 1)
            self.assertEqual(
                out["error"],
                "IDEA-001 has open Flaws: FL-3 (inconsistency), FL-7 (gap); fix, accept or reject each first",
            )
            report = (
                "**flaw FL-3 → accepted** · Priya · I will tidy the names later\n"
                "**R-new1 — r**\n`stated` · Priya · 2026-12-15\n"
                "**flaw FL-7 → fixed by R-new1** · Priya · R-1 covers it"
            )
            code, out, _ = r.run("record", "IDEA-001", "--reconcile", stdin=report)
            self.assertEqual(code, 0, out)
            code, out, _ = r.run("resolve", "IDEA-001", "--summary", "done")
            self.assertEqual(code, 0, out)
            self.assertIn(f"- {TODAY} · flaws accepted · FL-3", r.read("IDEA-001"))


class Cuj16Test(unittest.TestCase):
    def test_upgrading_a_folder_with_an_open_conflict(self):
        with temp_repo(TODAY) as r:
            committed(
                r,
                ("IDEA-001", release2(I=["I-3 — no\n*contradicts:* CN-1"], CN=["CN-1 — c"])),
                ("IDEA-002", release2(id="IDEA-002", I=["I-1 — x"])),
                ("IDEA-003", release2(id="IDEA-003", I=["I-1 — y"])),
            )
            out = migrate(r)  # step 2
            self.assertEqual([m["id"] for m in out["migrated"]], ["IDEA-001"])  # the ideas given Flaws
            expected = make_idea(
                I=["I-3 — no\n*contradicts:* CN-1"],
                CN=["CN-1 — c"],
                FL=[contradiction(1, "I-3", "CN-1")],
                updated=TODAY,
            )
            self.assertEqual(r.read("IDEA-001"), expected)
            self.assertIn("## Flaws", r.read("IDEA-002"))
            self.assertIn("## Flaws", r.read("IDEA-003"))
            code, out, _ = r.run("record", "IDEA-001", "--reconcile", stdin="**confirm CN-1** · Devon")  # step 3
            self.assertEqual(code, 1)
            self.assertEqual(
                out["error"],
                "IDEA-001 cannot confirm CN-1 as a conclusion: it is targeted by an open Flaw: "
                "FL-1 (contradiction); fix or reject it first",
            )
            report = (
                "**move I-3 → D** · invalidated · the measurements were wrong\n"
                "**flaw FL-1 → fixed by I-3** · Devon · I-3 was wrong\n"
                "**confirm CN-1** · Devon"
            )
            code, out, _ = r.run("record", "IDEA-001", "--reconcile", stdin=report)
            self.assertEqual(code, 0, out)
            text = r.read("IDEA-001")
            self.assertIn(f"*fixed by:* {TODAY} · D-1 · Devon · I-3 was wrong", text)
            self.assertIn("*confirmed by:* Devon", text)


if __name__ == "__main__":
    unittest.main()


class StagingDigestTest(unittest.TestCase):
    """A pending staging file's check read its target before the migration: the recorded
    target digest is carried over, so a migration alone makes no item new."""

    def test_digests_carried_over(self):
        from idea import migrate as m
        from idea import review
        from idea.store import Store

        with temp_repo(TODAY) as r:
            r.write_raw("IDEA-001", make_idea())
            r.adopt_all()
            code, out, _ = r.run("stage", "IDEA-001", stdin=f"**I-new1 — i**\n`stated` · Devon · {TODAY}\n")
            self.assertEqual(code, 0, out)
            store = Store(r.ideas, r.state)
            review.record_dir(store, "IMPORT-001").mkdir(parents=True, exist_ok=True)
            review.write_check(
                store,
                "IMPORT-001",
                {"last": {"check": 1, "target_digest": "old"}, "full": {"check": 1, "target_digest": "old"}},
            )
            m.carry_digests(store, {"IDEA-001": ("old", "new"), "IDEA-002": ("x", "y")})
            cj = review.read_check(store, "IMPORT-001")
            assert cj is not None
            self.assertEqual(cj["last"]["target_digest"], "new")
            self.assertEqual(cj["full"]["target_digest"], "new")
            m.carry_digests(store, {"IDEA-001": ("other", "newer")})
            cj = review.read_check(store, "IMPORT-001")
            assert cj is not None
            self.assertEqual(cj["last"]["target_digest"], "new")

    def test_adopted_idea_without_flaws_is_not_reported_unmigrated(self):
        with temp_repo(TODAY) as r:
            committed(r, ("IDEA-001", release2(CN=["CN-1 — c"])))
            r.write_raw("IDEA-002", release2(id="IDEA-002", I=["I-2 — plain"]))
            code, out, _ = r.run("adopt", "IDEA-002")
            self.assertEqual(code, 0, out)
            self.assertNotIn("not_migrated", out)
            self.assertIn("## Flaws", r.read("IDEA-002"))
