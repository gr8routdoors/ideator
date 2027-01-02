"""Release 3, Phase 2: migrating release 2's contradictions (idea-hostile-review.md,
"Migrating release 2's contradictions"), through bin/idea."""

from __future__ import annotations

import hashlib
import os
import re
import time
import unittest
from typing import Any

from idea import digests

from tests.helpers import Repo, make_idea, stage, temp_repo

TODAY = "2026-12-15"
REVIEWED = f"`reviewed` · release 2 contradicts link · {TODAY}"


def contradiction(n: int, first: str, second: str, *, both: bool = False) -> str:
    carriers = f"links on {first} and {second}" if both else f"link on {first}"
    return (
        f"FL-{n} — contradiction: {first} and {second} cannot both hold\n{REVIEWED}\n"
        f"Recorded in release 2 by the contradicts {carriers}.\n*targets:* {first}, {second}"
    )


def release2(**kw: Any) -> str:
    return make_idea(release=2, **kw)


def committed(r: Repo, *ideas: tuple[str, str]) -> None:
    """Place release 2 files as a `git pull` would: committed, so not changed outside."""
    for idea_id, text in ideas:
        r.write_raw(idea_id, text, archived='status: "abandoned"' in text or 'status: "superseded"' in text)
    r.commit()


def row(idea_id: str, *pairs: str, sources: int = 0) -> dict[str, Any]:
    """What the migration says of one idea: a Flaw for each pair, and the sources it was given."""
    flaws = [{"flaw": f"FL-{n}", "pair": pair} for n, pair in enumerate(pairs, start=1)]
    return {"id": idea_id, "flaws": flaws, "sources": sources}


def migrate(r: Repo) -> dict[str, Any]:
    code, out, err = r.run("migrate")
    assert code == 0, (out, err)
    return out


def check_problems(r: Repo) -> list[Any]:
    return r.run("check", "IDEA-001")[1]["problems"]


class WithinOneIdeaTest(unittest.TestCase):
    def test_a_pair_within_one_idea(self):
        with temp_repo(TODAY) as r:
            committed(r, ("IDEA-001", release2(I=["I-1 — no\n*contradicts:* CN-1"], CN=["CN-1 — c"])))
            out = migrate(r)
            self.assertEqual(
                out,
                {
                    "ok": True,
                    "migrated": [row("IDEA-001", "I-1 contradicts CN-1")],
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
                I=["I-1 — a\n*contradicts:* O-1"],
                CN=["CN-5 — the option, promoted"],
                history=[("O-1", "CN-5", "promoted", "x")],
            )
            committed(r, ("IDEA-001", text))
            self.assertEqual(migrate(r)["migrated"], [row("IDEA-001", "I-1 contradicts CN-5")])

    def test_an_idea_that_breaks_an_invariant_is_left(self):
        with temp_repo(TODAY) as r:
            text = release2(I=["I-5 — i"], history=[("O-1", "I-5", "promoted", "x")])
            committed(r, ("IDEA-001", text))
            reason = "invariant 6: O-1 → I-5 is not a legal 'promoted' move"
            self.assertEqual(migrate(r)["not_migrated"], [{"id": "IDEA-001", "reason": reason}])
            self.assertEqual(r.read("IDEA-001"), text)


class SourcesTest(unittest.TestCase):
    """Release 5 (idea-sources.md, "Migrating existing ideas"): each document name becomes a source."""

    LINK = "https://github.com/acme/docs/blob/main/retry.md"

    def old(self, *names: str, **kw: Any) -> str:
        lines = [f"I-{n} — i{n}\n`imported` · {name}, Limits · 2026-12-10" for n, name in enumerate(names, start=1)]
        return make_idea(release=4, I=lines, **kw)

    def test_names_become_sources(self):
        with temp_repo(TODAY) as r:
            page = r.root / "docs" / "retry.md"
            page.parent.mkdir()
            page.write_text("# Retry\n", encoding="utf-8")
            names = (
                "docs/retry.md",
                "wiki/Retry",
                "./docs/retry.md",
                page.as_uri(),
                "https://example.com/a",
                self.LINK,
            )
            committed(r, ("IDEA-001", self.old(*names, "wiki/Retry", "HTTPS://EXAMPLE.com/a")))
            self.assertEqual(migrate(r)["migrated"], [row("IDEA-001", sources=4)])
            text = r.read("IDEA-001")
            self.assertEqual(
                re.findall(r"^`imported` · (S-\d+), Limits · 2026-12-10$", text, re.MULTILINE),
                ["S-1", "S-2", "S-1", "S-1", "S-3", "S-4", "S-2", "S-3"],
            )
            self.assertEqual(
                text.split("## Sources\n\n")[1].split("\n\n## Resolution")[0].split("\n\n"),
                [
                    "**S-1 — docs/retry.md**\n*address:* `docs/retry.md`\n*type:* unknown",
                    "**S-2 — wiki/Retry**\n*address:* none · not recorded\n*type:* unknown",
                    "**S-3 — https://example.com/a**\n*address:* https://example.com/a\n*type:* unknown",
                    f"**S-4 — {self.LINK}**\n*address:* none · not recorded\n*type:* unknown",
                ],
            )
            self.assertEqual(migrate(r)["migrated"], [])
            self.assertEqual(check_problems(r), [])

    def test_a_citation_in_the_old_form_in_a_migrated_idea(self):
        """As when a branch from before the upgrade is merged into one."""
        with temp_repo(TODAY) as r:
            source = "S-1 — Retry\n*address:* `docs/retry.md`\n*type:* wiki_page"
            text = make_idea(
                I=[
                    "I-1 — i\n`imported` · docs/retry.md, Limits · 2026-12-10",
                    "I-2 — j\n`imported` · wiki/Other, Limits · 2026-12-10",
                    "I-3 — k\n`imported` · Retry, Options · 2026-12-10",
                ],
                S=[source],
            )
            committed(r, ("IDEA-001", text))
            self.assertEqual(migrate(r)["migrated"], [row("IDEA-001", sources=1)])
            cited = re.findall(r"^`imported` · (S-\d+), ", r.read("IDEA-001"), re.MULTILINE)
            self.assertEqual(cited, ["S-1", "S-2", "S-1"])

    def test_history_is_left_alone(self):
        with temp_repo(TODAY) as r:
            history = [("I-9", "-", "pruned", "taken back: docs/x.md")]
            committed(r, ("IDEA-001", self.old("docs/x.md", history=history)))
            migrate(r)
            self.assertIn("taken back: docs/x.md", r.read("IDEA-001"))

    def test_a_checked_entry_stays_checked(self):
        """The copy that the last check read is from before the upgrade, and is read as the idea is now."""
        with temp_repo(TODAY) as r:
            page = r.root / "docs" / "x.md"
            page.parent.mkdir()
            page.write_text("# Limits\n", encoding="utf-8")
            url = "https://example.com/a"
            old = self.old("docs/x.md", "./docs/x.md", url, f"{url}?utm_source=m#part", "Notes*")
            committed(r, ("IDEA-001", old))
            new = f"**I-new1 — new**\n`stated` · Devon · {TODAY}\n"
            code, out, _ = r.run("record", "IDEA-001", session="S1", stdin=new)
            self.assertEqual(code, 0, out)
            check = str(out["review"]["check"])
            r.run("findings", "IDEA-001", "--record", check, session="S1", stdin="No findings.")
            (r.ideas / ".review" / "IDEA-001" / "checked.md").write_text(old, encoding="utf-8")
            out = r.run("review-bundle", "IDEA-001", session="S1")[1]
            change = (r.root / out["review"]["bundle"]).read_text(encoding="utf-8").split("## The change")[1]
            self.assertIn("I-6 — new", change)
            self.assertNotIn("CHANGED", change)

    def test_names_of_all_sorts(self):
        names = (
            "Re: limits",
            "https://kim:secret@example.com/a",
            "https://example.com/b?access_token=abc",
            "https://example.com/c?utm_source=mail#part",
            "s3://bucket/a.mp3",
            "file:///home/kim/gone.md",
            "Meeting notes",
        )
        with temp_repo(TODAY) as r:
            committed(r, ("IDEA-001", self.old(*names, *["Meeting notes"] * 9)))
            self.assertEqual(migrate(r)["migrated"], [row("IDEA-001", sources=7)])
            text = r.read("IDEA-001")
            self.assertEqual(
                re.findall(r"^\*address:\* (.*)$", text, re.MULTILINE),
                [
                    "none · not recorded",
                    "none · not recorded",
                    "none · not recorded",
                    "https://example.com/c",
                    "s3://bucket/a.mp3",
                    "file:///home/kim/gone.md",
                    "none · not recorded",
                ],
            )
            self.assertEqual(text.count("`imported` · S-7, Limits · 2026-12-10"), 10)
            self.assertEqual([p for p in check_problems(r) if p["severity"] == "failure"], [])

    def test_names_that_look_like_something_else(self):
        """One that ends in an asterisk, which a title does not, and one like a source's number."""
        for names, titles in (
            (("Notes*", "s3://b/k*", "Notes"), ("`Notes*`", "`s3://b/k*`", "Notes")),
            (("S-1",), ("S-1",)),
            (("docs/d.md", "S-1", "S-7"), ("docs/d.md", "S-1", "S-7")),
        ):
            with self.subTest(names), temp_repo(TODAY) as r:
                committed(r, ("IDEA-001", self.old(*names)))
                self.assertEqual(migrate(r)["migrated"], [row("IDEA-001", sources=len(names))])
                text = r.read("IDEA-001")
                self.assertEqual(re.findall(r"^\*\*S-\d+ — (.*)\*\*$", text, re.MULTILINE), list(titles))
                cited = re.findall(r"^`imported` · (S-\d+), ", text, re.MULTILINE)
                self.assertEqual(cited, [f"S-{n}" for n in range(1, len(names) + 1)])
                self.assertEqual(check_problems(r), [])
                self.assertEqual(migrate(r)["migrated"], [])

    def test_a_name_that_only_an_also_in_has(self):
        with temp_repo(TODAY) as r:
            entry = "I-1 — i\n`stated` · Devon · 2026-12-10\n*also in:* Notes, Limits · 2026-12-11"
            committed(r, ("IDEA-001", make_idea(release=4, I=[entry])))
            self.assertEqual(migrate(r)["migrated"], [row("IDEA-001", sources=1)])
            self.assertIn("*also in:* S-1, Limits · 2026-12-11", r.read("IDEA-001"))

    def test_ideas_of_each_status(self):
        with temp_repo(TODAY) as r:
            closed: list[tuple[str, str]] = []
            for number, status in enumerate(("abandoned", "superseded"), start=2):
                text = self.old("docs/x.md", id=f"IDEA-00{number}").replace('status: "active"', f'status: "{status}"')
                closed.append((f"IDEA-00{number}", text))
            committed(r, ("IDEA-001", self.old("docs/x.md")), *closed)
            done = migrate(r)
            self.assertEqual(done["migrated"], [row(f"IDEA-00{n}", sources=1) for n in (1, 2, 3)], done)

    def test_an_idea_changed_outside_the_writer(self):
        """The migration leaves it; `adopt` migrates it, and lists the addresses that a person has to look at."""
        with temp_repo(TODAY) as r:
            committed(r, ("IDEA-001", self.old("docs/x.md")))
            r.adopt_all()
            text = r.read("IDEA-001")
            r.write_raw("IDEA-001", text.replace("I-1 — i1", "I-1 — by hand"))
            before = r.read("IDEA-001")
            self.assertEqual(migrate(r)["migrated"], [])
            self.assertEqual(r.read("IDEA-001"), before)
            code, out, _ = r.run("adopt", "IDEA-001")
            self.assertEqual(code, 0, out)
            self.assertIn("`imported` · S-1, Limits · 2026-12-10", r.read("IDEA-001"))
            page = "https://github.com/acme/docs/blob/feature/limits/a.md"
            r.write_raw("IDEA-001", r.read("IDEA-001").replace("*address:* none · not recorded", f"*address:* {page}"))
            code, out, _ = r.run("adopt", "IDEA-001")
            self.assertEqual(code, 0, out)
            self.assertIn("feature", str(out["addresses"]))
            self.assertIn("limits/a.md", str(out["addresses"]))

    def test_a_check_that_is_under_way(self):
        """It started before the upgrade, and ends after it: nothing it read counts as changed."""
        with temp_repo(TODAY) as r:
            committed(r, ("IDEA-001", self.old("docs/x.md")))
            r.run("record", "IDEA-001", session="S1", stdin=f"**I-new1 — new**\n`stated` · Devon · {TODAY}\n")
            running = r.ideas / ".review" / "IDEA-001" / "running.md"
            text = running.read_text(encoding="utf-8")
            before = text.partition("\n## Sources\n")[0] + "\n## Resolution\n" + text.partition("\n## Resolution\n")[2]
            running.write_text(before.replace("S-1, Limits", "docs/x.md, Limits"), encoding="utf-8")
            code, out, _ = r.run("findings", "IDEA-001", "--record", "1", session="S1", stdin="No findings.")
            self.assertEqual((code, out.get("review")), (0, None), out)
            code, out, _ = r.run("review-bundle", "IDEA-001", session="S1")
            self.assertNotIn("check", out.get("review") or {}, out)

    def test_cut_short(self):
        """Two of three ideas were rewritten, and nothing else was: the next command does the rest."""
        with temp_repo(TODAY) as r:
            ideas = [(f"IDEA-00{n}", self.old("docs/x.md", id=f"IDEA-00{n}")) for n in (1, 2, 3)]
            committed(r, *ideas)
            first = migrate(r)
            self.assertEqual(len(first["migrated"]), 3)
            done = r.read("IDEA-003")
            r.write_raw(*ideas[2])
            self.assertEqual([m["id"] for m in migrate(r)["migrated"]], ["IDEA-003"])
            self.assertEqual(r.read("IDEA-003"), done)


class WaitingImportsTest(unittest.TestCase):
    """What waits at the upgrade (idea-sources.md, "What the rewrite must not disturb")."""

    def test_an_import_in_the_old_form(self):
        with temp_repo(TODAY) as r:
            committed(r, ("IDEA-001", make_idea(release=4, I=["I-1 — i"])))
            stage(r, "IDEA-001", f"**I-new1 — i**\n`stated` · Devon · {TODAY}\n")
            path = r.ideas / ".imports" / "IMPORT-001.md"
            old = path.read_text(encoding="utf-8").replace("`stated` · Devon", "`imported` · docs/x.md, Limits")
            old = old.replace("sources: []", 'sources: ["docs/x.md"]')
            path.write_text(re.sub(r"\n## Sources\n.*?(?=\n## )", "", old, flags=re.DOTALL), encoding="utf-8")
            digests.record(r.state, [path])
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            for args in (
                ("merge", "IMPORT-001", "--approved-by", "Devon", "--expect", digest),
                ("record", "IMPORT-001"),
                ("drop", "IMPORT-001", "--items", "I-new1"),
                ("replace", "IMPORT-001", "--item", "I-new1"),
                ("review-bundle", "IMPORT-001"),
            ):
                code, out, _ = r.run(*args, session="S1", stdin=f"**I-new1 — i**\n`stated` · Devon · {TODAY}\n")
                self.assertEqual(code, 1, out)
                self.assertIn("IMPORT-001 was staged before sources were pinned. Import docs/x.md again", out["error"])
            self.assertEqual(r.run("discard", "IMPORT-001")[0], 0)
            self.assertFalse(path.exists())

    def test_a_hostile_review_from_release_4(self):
        with temp_repo(TODAY) as r:
            committed(r, ("IDEA-001", make_idea(I=["I-1 — i"])))
            code, out, _ = r.run("stage", "IDEA-001", "--hostile", session="S1")
            self.assertEqual(code, 0, out)
            path = r.ideas / ".imports" / "IMPORT-001.md"
            text = path.read_text(encoding="utf-8")
            path.write_text(re.sub(r"\n## Sources\n.*?(?=\n## )", "", text, flags=re.DOTALL), encoding="utf-8")
            digests.record(r.state, [path])
            r.write_raw("IDEA-001", make_idea(release=4, I=["I-1 — i"]))
            r.commit()
            flaw = f"**FL-new1 — unsupported: nobody measured it**\n`reviewed` · hostile · {TODAY}\n*targets:* I-1\n"
            code, out, _ = r.run("record", "IMPORT-001", session="S1", stdin=flaw)
            self.assertEqual(code, 0, out)
            self.assertIn("## Sources", r.read("IDEA-001"))


class AcrossIdeasTest(unittest.TestCase):
    def test_both_active_goes_to_the_carrier(self):
        with temp_repo(TODAY) as r:
            one = release2(CN=["CN-1 — c", "CN-2 — d"])
            two = release2(id="IDEA-002", I=["I-2 — no\n*contradicts:* CN-1 in IDEA-001"])
            committed(r, ("IDEA-001", one), ("IDEA-002", two))
            out = migrate(r)
            self.assertEqual(
                out["migrated"],
                [row("IDEA-001"), row("IDEA-002", "I-2 contradicts CN-1 in IDEA-001")],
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
                [row("IDEA-001", "CN-1 in IDEA-002 contradicts I-1"), row("IDEA-002")],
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
                self.assertEqual(migrate(r), {"ok": True, "migrated": [row("IDEA-001"), row("IDEA-002")]})


class WhenTest(unittest.TestCase):
    def test_a_refused_command_still_migrates(self):
        with temp_repo(TODAY) as r:
            committed(r, ("IDEA-001", release2(I=["I-1 — no\n*contradicts:* CN-1"], CN=["CN-1 — c"])))
            code, out, _ = r.run("record", "IDEA-001", "--reconcile", stdin="**confirm CN-1** · Devon")
            self.assertEqual(code, 1)
            self.assertIn("FL-1 (contradiction); fix or reject it first", out["error"])
            self.assertEqual(out["migrated"], [row("IDEA-001", "I-1 contradicts CN-1")])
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
            self.assertEqual(out["migrated"], [row("IDEA-001")])
            code, out, _ = r.run("adopt", "IDEA-002")
            self.assertEqual(code, 0, out)
            self.assertEqual(
                out["migrated"],
                [row("IDEA-002", "I-2 contradicts CN-1 in IDEA-001")],
            )
            self.assertNotIn("not_migrated", out)
            self.assertEqual(migrate(r), {"ok": True, "migrated": []})

    def test_an_idea_of_release_4_that_does_not_parse_is_named(self):
        with temp_repo(TODAY) as r:
            text = release2(CN=["CN-1 — c"]).replace("## History", "## Flaws\n\n## Hist")
            self.assertIn("## Flaws", text)
            committed(r, ("IDEA-001", text))
            self.assertEqual([n["id"] for n in migrate(r)["not_migrated"]], ["IDEA-001"])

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
            self.assertEqual([m["id"] for m in out["migrated"] if m["flaws"]], ["IDEA-001"])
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


@unittest.skipUnless(os.environ.get("IDEA_PERF"), "set IDEA_PERF=1 to run timing tests")
class PerfTest(unittest.TestCase):
    def test_fifty_ideas_with_sources(self):
        from tests.perf import release4_folder

        with temp_repo() as r:
            lines = release4_folder(r)
            t = time.perf_counter()
            code, out, _ = r.run("migrate")
            elapsed = time.perf_counter() - t
            self.assertEqual(code, 0, out)
            print(f"\nmigrate 50 ideas of {lines} lines: {elapsed * 1000:.0f} ms")
            self.assertLess(elapsed, 5.0)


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
