"""Gates that wait on what they gate and all it depends on (OQ23, decided 2026-12-16;
idea-import.md, "Gates", "The dependency set", "The quick check in place of a full one").

The dependency set (`closure`) is tested on files read as they are; the gates, the bundles'
parts and the stand-in through the writer, with `--session`, as the agent runs it."""

from __future__ import annotations

import json
import os
import time
import unittest
from typing import Any

from tests.helpers import Repo, make_idea, temp_repo

S1 = "S1"
ST = "`stated` · Devon · 2026-12-15"


def ok(result: tuple[int, Any, str]) -> Any:
    code, out, err = result
    assert code == 0, (out, err)
    return out


def refused(result: tuple[int, Any, str]) -> Any:
    code, out, err = result
    assert code == 1, (code, out, err)
    return out


def rec(r: Repo, report: str, *, reconcile: bool = False, idea: str = "IDEA-001") -> tuple[int, Any, str]:
    return r.run("record", idea, *(["--reconcile"] if reconcile else []), stdin=report, session=S1)


def record_check(r: Repo, n: int, text: str = "No findings.", idea: str = "IDEA-001") -> Any:
    return ok(r.run("findings", idea, "--record", str(n), stdin=text, session=S1))


def settle(r: Repo, out: Any, idea: str = "IDEA-001") -> None:
    review = out.get("review")
    while review and "check" in review:
        review = record_check(r, review["check"], idea=idea).get("review")


def full_check(
    r: Repo, idea: str = "IDEA-001", text: str = "No findings.", confirming: str | None = None
) -> tuple[Any, Any]:
    args = ["review-bundle", idea, "--full"] + (["--confirming"] if confirming is not None else [])
    review = ok(r.run(*args, stdin=confirming or "", session=S1))["review"]
    assert review["kind"] == "full", review
    review["text"] = bundle(r, review)
    out = record_check(r, review["check"], text, idea)
    return review, out


def resolve_finding(r: Repo, fid: str, how: str, entry: str | None = None, idea: str = "IDEA-001") -> Any:
    args = ["findings", idea, "--resolve", fid, "--how", how] + (["--entry", entry] if entry else [])
    return ok(r.run(*args, session=S1))


def bundle(r: Repo, review: Any) -> str:
    return (r.root / review["bundle"]).read_text(encoding="utf-8")


def check_json(r: Repo, file_id: str = "IDEA-001") -> Any:
    return json.loads((r.ideas / ".review" / file_id / "check.json").read_text(encoding="utf-8"))


def write_findings(r: Repo, file_id: str, findings: list[str]) -> None:
    """A findings record written directly (for an idea whose record the writer would not
    otherwise hold open findings in: a resolved or an archived one)."""
    d = r.ideas / ".review" / file_id
    d.mkdir(parents=True, exist_ok=True)
    fs = [
        {
            "id": f"F-{n}",
            "item": item,
            "problem": "x",
            "fix": "y",
            "check": 1,
            "found": "2026-12-15T00:00:00Z",
            "status": "open",
            "how": None,
            "entry": None,
            "when": None,
            "from": None,
        }
        for n, item in enumerate(findings, 1)
    ]
    (d / "findings.json").write_text(json.dumps({"next": len(fs) + 1, "findings": fs}))
    (d / "check.json").write_text(json.dumps({"next": 2, "last": None, "running": None}))


# ------------------------------------------------------------------ the dependency set


def dep_set(r: Repo, start: list[str], idea: str = "IDEA-001") -> set[str]:
    from idea import closure
    from idea.store import Store

    st = Store(r.ideas, r.state)
    g = closure.Graph(st, st.reader())
    return {closure.name(n, idea) for n in g.closure([(idea, x) for x in start])}


LINKS_IDEA: dict[str, Any] = {
    "R": ["R-1 — Requirement one.", "R-2 — Requirement two."],
    "A": ["A-1 — Assumption one.", "A-2 — Assumption two.", "A-3 — Assumption three."],
    "Q": ["Q-2 — Question two?", "Q-3 — Question three?"],
    "Qr": ["Q-1 — Question one?\n*answered by:* CN-1"],
    "O": [
        "O-1 — Option one.\n*addresses:* Q-1\n*meets:* R-1\n*fails:* R-2",
        "O-2 — Option two, set aside.\n*addresses:* Q-2\n*rests on:* A-3\n*set aside:* 2026-12-14 · killed by I-6",
        "O-3 — Option three, a sibling.\n*addresses:* Q-1",
    ],
    "I": [
        "I-1 — Insight one.",
        "I-2 — Insight two.\n*supports:* CN-1",
        "I-3 — Insight three.\n*narrows:* CN-1",
        "I-4 — Insight four.\n*mitigates:* RK-1",
        "I-5 — Insight five.\n*contradicts:* CN-1",
        "I-6 — Insight six.\n*kills:* O-2",
        "I-7 — Insight seven.\n*rests on:* I-8",
        "I-8 — Insight eight.\n*rests on:* I-7",
        "I-9 — Insight nine, narrowed by CN-1.",
    ],
    "CN": [
        "CN-1 — Conclusion one.\n`derived` · from I-1 · 2026-12-13\n*rests on:* A-1\n*narrows:* I-9",
        "CN-2 — Conclusion two, the restatement.\n*rests on:* A-2\n*supersedes:* CN-3",
        "CN-3 — Conclusion three, superseded.\n*rests on:* A-3\n*set aside:* 2026-12-14 · superseded by CN-2",
    ],
    "RK": ["RK-1 — Risk one.\n*threatens:* CN-1"],
}


class DependencySetTest(unittest.TestCase):
    """Each link kind and its direction (idea-import.md, "The dependency set")."""

    def setUp(self):
        self._r = temp_repo()
        self.r = self._r.__enter__()
        self.r.write_raw("IDEA-001", make_idea(**LINKS_IDEA))

    def tearDown(self):
        self._r.__exit__(None, None, None)

    def test_forward_links(self):
        s = dep_set(self.r, ["CN-1"])
        self.assertIn("I-1", s)  # `derived` · from
        self.assertIn("A-1", s)  # rests on
        s = dep_set(self.r, ["O-1"])
        self.assertEqual(s, {"O-1", "Q-1", "R-1", "R-2"})  # addresses, meets, fails

    def test_backward_links(self):
        s = dep_set(self.r, ["CN-1"])
        self.assertIn("I-2", s)  # I-2 supports CN-1
        self.assertIn("I-3", s)  # I-3 narrows CN-1
        self.assertIn("RK-1", s)  # RK-1 threatens CN-1
        self.assertIn("I-4", s)  # I-4 mitigates RK-1, which CN-1 depends on
        self.assertEqual(dep_set(self.r, ["RK-1"]), {"RK-1", "I-4"})

    def test_no_link_counts_the_other_way(self):
        # Dependents never enter: what X supports, narrows, threatens, rests on it, …
        self.assertEqual(dep_set(self.r, ["I-1"]), {"I-1"})
        self.assertEqual(dep_set(self.r, ["I-2"]), {"I-2"})  # supports CN-1: not CN-1
        self.assertEqual(dep_set(self.r, ["I-9"]), {"I-9", "CN-1", "I-1", "A-1", "I-2", "I-3", "RK-1", "I-4"})
        self.assertEqual(dep_set(self.r, ["A-1"]), {"A-1"})
        self.assertEqual(dep_set(self.r, ["Q-1"]), {"Q-1"})  # answered by: not followed
        self.assertNotIn("O-3", dep_set(self.r, ["O-1"]))  # a sibling option
        self.assertEqual(dep_set(self.r, ["R-1"]), {"R-1"})

    def test_links_not_followed(self):
        s = dep_set(self.r, ["CN-1"])
        self.assertNotIn("I-5", s)  # contradicts
        self.assertNotIn("Q-1", s)  # Q-1 answered by CN-1
        self.assertEqual(dep_set(self.r, ["I-6"]), {"I-6"})  # kills O-2: not followed

    def test_entries_that_do_not_stand(self):
        # O-2 is set aside by a kill: it is in the set, its own links are not followed.
        self.assertEqual(dep_set(self.r, ["O-2"]), {"O-2"})
        # CN-3 is superseded: it is in the set with its superseder, and CN-2's dependencies.
        self.assertEqual(dep_set(self.r, ["CN-3"]), {"CN-3", "CN-2", "A-2"})

    def test_transitive_and_cycles(self):
        self.assertEqual(dep_set(self.r, ["I-7"]), {"I-7", "I-8"})
        self.assertEqual(dep_set(self.r, ["I-8"]), {"I-7", "I-8"})

    def test_each_entry_once(self):
        from idea import closure
        from idea.store import Store

        st = Store(self.r.ideas, self.r.state)
        g = closure.Graph(st, st.reader())
        nodes = g.closure([("IDEA-001", "CN-1"), ("IDEA-001", "I-9"), ("IDEA-001", "CN-1")])
        self.assertEqual(len(nodes), len(set(nodes)))


class HistoryForwardTest(unittest.TestCase):
    def test_history_rows(self):
        with temp_repo() as r:
            r.write_raw(
                "IDEA-001",
                make_idea(
                    A=["A-1 — Kept assumption."],
                    I=[
                        "I-2 — The answer of a pruned question.",
                        "I-3 — Caused by a risk that happened.",
                        (
                            "I-4 — Rests on a moved option, a merged insight, a pruned question, a closed and a happened risk.\n"
                            "*rests on:* O-1, I-1, Q-1, RK-1, RK-2"
                        ),
                    ],
                    CN=["CN-1 — The option promoted.\n*rests on:* A-1"],
                    D=[
                        "D-1 — Discarded, invalidated.\n`stated` · Devon · 2026-12-13\nInvalidated: wrong\n*rests on:* A-1"
                    ],
                    history=[
                        ("O-1", "CN-1", "promoted", "chosen"),
                        ("I-1", "A-1", "merged", "same"),
                        ("Q-1", "I-2", "pruned", "answered"),
                        ("RK-1", "-", "closed", "gone"),
                        ("RK-2", "I-3", "happened", "it did"),
                        ("I-5", "D-1", "invalidated", "wrong"),
                    ],
                ),
            )
            s = dep_set(r, ["I-4"])
            # a move leads to the entry it became; a merge to the kept one; `pruned` to the
            # answer; `happened` to the entry the risk caused; `closed` to nothing.
            self.assertEqual(s, {"I-4", "CN-1", "A-1", "I-2", "I-3"})
            # A discarded entry is in the set, its dependencies are not followed.
            self.assertEqual(dep_set(r, ["I-5"]), {"D-1"})


def cross_ideas(r: Repo) -> None:
    """IDEA-001 (active) → IDEA-002 (active) → IDEA-003 (resolved) → IDEA-004 (active), and
    IDEA-005 (abandoned)."""
    r.write_raw(
        "IDEA-001",
        make_idea(
            id="IDEA-001",
            I=["I-1 — Local insight."],
            CN=[
                "CN-1 — The conclusion.\n*rests on:* R-1 in IDEA-002, O-1 in IDEA-005, I-1",
                "CN-2 — Another conclusion.",
            ],
        ),
    )
    r.write_raw(
        "IDEA-002",
        make_idea(
            id="IDEA-002",
            R=["R-1 — Requirement two-one.\n`derived` · from I-1 in IDEA-003 · 2026-12-13", "R-2 — Unrelated."],
            I=["I-3 — Backs the conclusion from another idea.\n*supports:* CN-1 in IDEA-001"],
        ),
    )
    r.write_raw(
        "IDEA-003",
        make_idea(
            id="IDEA-003",
            status="resolved",
            I=["I-1 — Resolved idea's insight.\n*rests on:* A-1 in IDEA-004"],
            resolution=["2026-12-14 · resolved · done"],
        ),
    )
    r.write_raw("IDEA-004", make_idea(id="IDEA-004", A=["A-1 — Far assumption.", "A-2 — Unrelated."]))
    r.write_raw(
        "IDEA-005",
        make_idea(
            id="IDEA-005",
            status="abandoned",
            A=["A-1 — Archived assumption."],
            O=["O-1 — Archived option.\n*rests on:* A-1"],
            I=["I-1 — Archived support.\n*supports:* CN-1 in IDEA-001"],
            resolution=["2026-12-14 · abandoned · gave up"],
        ),
        archived=True,
    )


class AcrossIdeasTest(unittest.TestCase):
    def test_links_across_ideas(self):
        with temp_repo() as r:
            cross_ideas(r)
            s = dep_set(r, ["CN-1"])
            self.assertEqual(
                s,
                {
                    "CN-1",
                    "I-1",
                    "R-1 in IDEA-002",
                    "I-3 in IDEA-002",  # active; backward too
                    "I-1 in IDEA-003",  # resolved: followed
                    "A-1 in IDEA-004",  # on through the resolved idea
                    "O-1 in IDEA-005",
                },
            )  # archived: added, not followed
            self.assertNotIn("A-1 in IDEA-005", s)
            self.assertNotIn("I-1 in IDEA-005", s)  # links held in an archived idea are not read

    def test_findings_of_other_ideas(self):
        with temp_repo() as r:
            cross_ideas(r)
            r.adopt_all()
            write_findings(r, "IDEA-003", ["I-1"])  # a resolved idea's record is not read
            write_findings(r, "IDEA-005", ["O-1"])  # nor an archived one's
            full_check(r, "IDEA-002", "R-1 | a reader could not follow R-1 | say more\nR-2 | unclear | say more")
            full_check(r, "IDEA-004", "A-1 | unclear | say more")
            full_check(r, "IDEA-001", confirming="**confirm CN-1** · Devon")
            rf = refused(rec(r, "**confirm CN-1** · Devon", reconcile=True))
            self.assertEqual(
                rf["error"],
                "IDEA-002 has an open finding on what CN-1 depends on: F-1 (R-1 in IDEA-002); settle it there; "
                "IDEA-004 has an open finding on what CN-1 depends on: F-1 (A-1 in IDEA-004); settle it there",
            )
            # CN-2 depends on none of them.
            settle(r, ok(rec(r, "**confirm CN-2** · Devon", reconcile=True)))
            # Resolving: the other ideas' findings in the set of its standing conclusions block too.
            rf = refused(r.run("resolve", "IDEA-001", "--summary", "done", session=S1))
            self.assertIn(
                "IDEA-002 has an open finding on what IDEA-001's conclusions depend on: F-1 (R-1 in IDEA-002); "
                "settle it there",
                rf["error"],
            )
            self.assertIn(
                "IDEA-004 has an open finding on what IDEA-001's conclusions depend on: F-1 (A-1 in IDEA-004); "
                "settle it there",
                rf["error"],
            )
            self.assertNotIn("IDEA-003", rf["error"])
            self.assertNotIn("IDEA-005", rf["error"])
            resolve_finding(r, "F-1", "fine", idea="IDEA-002")
            resolve_finding(r, "F-1", "fine", idea="IDEA-004")
            # F-2 of IDEA-002 is on R-2, outside the set: it does not block.
            full_check(r, "IDEA-001", confirming="**confirm CN-1** · Devon")
            ok(rec(r, "**confirm CN-1** · Devon", reconcile=True))


# ------------------------------------------------------------------ the gates


def gate_idea(**extra: Any) -> str:
    sections: dict[str, Any] = {
        "R": ["R-1 — A batch run must finish within its 30-minute window."],
        "A": [f"A-{i} — Assumption number {i} about the vendor." for i in range(1, 7)],
        "Q": ["Q-1 — Which layer retries vendor 429 responses?", "Q-2 — Does the vendor client accept a deadline?"]
        + [f"Q-{i} — Open question number {i}?" for i in range(3, 9)],
        "O": [
            "O-1 — Retry in the job, with jittered backoff capped by the time left in the window.\n*addresses:* Q-1\n*meets:* R-1",
            "O-2 — Raise the vendor client's retry count to ten.\n*addresses:* Q-1",
        ]
        + [f"O-{i} — Option number {i}.\n*addresses:* Q-{i}" for i in range(3, 8)],
        "I": [
            (
                "I-1 — The vendor client retries 429 responses three times, with a fixed one-second wait.\n"
                "`discovered` · vendor/client.py · 2026-12-13"
            )
        ],
        "CN": [
            "CN-1 — Every retry is logged with the record and the attempt.\n*confirmed by:* Devon · 2026-12-13",
            "CN-2 — Retry in the job layer, not in the vendor client.\n`derived` · from I-1, O-1 · 2026-12-13\n*rests on:* O-1",
        ],
        "RK": [f"RK-{i} — Risk number {i}." for i in range(1, 5)],
        "D": [
            (
                "D-2 — Rely on the vendor client's three built-in retries and add no retry of our own.\n"
                "`stated` · Devon · 2026-12-13\nKilled: not enough\n*addresses:* Q-1\n*rests on:* I-1"
            )
        ],
        "history": [("O-9", "D-2", "killed", "not enough")],
    }
    sections.update(extra)
    return make_idea(title="Retry policy for batch jobs", **sections)


CONFIRM = "**confirm CN-2** · Devon\n**answer Q-1 by CN-2**\n"


def setup(r: Repo, **extra: Any) -> None:
    r.write_raw("IDEA-001", gate_idea(**extra))
    r.adopt_all()


class WorkedExampleTest(unittest.TestCase):
    """The worked example of "The dependency set": CUJ 11's first round of Phase 5."""

    def test_cuj11_first_round(self):
        with temp_repo() as r:
            setup(r)
            # Three earlier findings, dismissed, so that the round's findings are F-4 to F-9.
            _rv, out = full_check(r, text="A-1 | x | y\nA-2 | x | y\nA-3 | x | y")
            for fid in ("F-1", "F-2", "F-3"):
                resolve_finding(r, fid, "Devon: fine")
            review, _ = full_check(
                r,
                confirming=CONFIRM,
                text=(
                    "CN-2 | derived from an option; the step from I-1 is not shown; no confirmed by note | show the step\n"
                    "CN-2 | CN-1 (every retry logged) and CN-2 do not hold together: the client's own retries cannot be logged | say which\n"
                    "Q-1 | CN-2 answers Q-1, but Q-1 is still open | answer Q-1\n"
                    "Q-2 | nothing says why the one open question matters | say why\n"
                    "O-2 | not weighed with meets or fails | weigh it\n"
                    "D-2 | its kill reason is not backed by any entry | back it"
                ),
            )
            # Gated items: CN-2 and Q-1; the set: {CN-2, Q-1, O-1, I-1, R-1}, in file order.
            self.assertEqual(review["gated"], ["R-1", "Q-1", "O-1", "I-1", "CN-2"])
            gated = review["text"].split("## Gated entries\n\n")[1].split("\n## Source passages")[0]
            self.assertIn("R-1, Q-1, O-1, I-1, CN-2", gated)
            rf = refused(rec(r, CONFIRM, reconcile=True))
            self.assertEqual(
                rf["error"], "IDEA-001 has open findings on what CN-2 depends on: F-4 (CN-2), F-5 (CN-2), F-6 (Q-1)"
            )
            self.assertEqual(
                rf["not_blocking"],
                {
                    "findings": ["F-7", "F-8", "F-9"],
                    "message": (
                        "3 more open findings do not block confirming CN-2: F-7, F-8, F-9. They block resolving IDEA-001."
                    ),
                },
            )
            # The person answers F-4 and F-5; F-6 and F-4's missing note are settled by the
            # confirmation, which the skill resolves just before it confirms.
            resolve_finding(r, "F-5", "Devon: CN-1 is about our retries only")
            resolve_finding(r, "F-4", "Devon: the step is shown in O-1")
            resolve_finding(r, "F-6", "settled by the confirmation: Devon confirmed CN-2", "CN-2")
            out = ok(rec(r, CONFIRM, reconcile=True))
            self.assertEqual(out["not_blocking"]["findings"], ["F-7", "F-8", "F-9"])
            self.assertTrue(out["not_blocking"]["message"].startswith("3 open findings do not block confirming CN-2"))
            # They still block resolving the idea.
            rf = refused(r.run("resolve", "IDEA-001", "--summary", "done", session=S1))
            self.assertIn("IDEA-001 has open findings: F-7, F-8, F-9", rf["error"])

    def test_named_under_the_other_side_it_would_not_block(self):
        with temp_repo() as r:
            setup(r)
            full_check(r, confirming=CONFIRM, text="CN-1 | CN-1 and CN-2 do not hold together | say which")
            out = ok(rec(r, CONFIRM, reconcile=True))
            self.assertEqual(out["not_blocking"]["findings"], ["F-1"])


class EachGateTest(unittest.TestCase):
    def test_confirm_follows_the_finding_forward(self):
        # A finding on O-1 is a finding on the conclusion O-1 becomes.
        with temp_repo() as r:
            setup(r)
            full_check(r, text="O-1 | unclear | say more\nO-2 | unclear | say more")
            rf = refused(rec(r, "**move O-1 → CN** · promoted · Devon chose it", reconcile=True))
            self.assertEqual(rf["error"], "IDEA-001 has an open finding on what CN-3 depends on: F-1 (CN-3)")
            self.assertEqual(rf["not_blocking"]["findings"], ["F-2"])

    def test_new_conclusion_links_add_to_the_set(self):
        with temp_repo() as r:
            setup(r)
            full_check(r, text="A-1 | unclear | say more")
            settle(r, ok(rec(r, f"**CN-new1 — Unrelated.**\n{ST}", reconcile=True)))
            full_check(r)
            rf = refused(rec(r, f"**CN-new1 — Relies on A-1.**\n{ST}\n*rests on:* A-1", reconcile=True))
            self.assertEqual(rf["error"], "IDEA-001 has an open finding on what CN-4 depends on: F-1 (A-1)")

    def test_file_findings(self):
        with temp_repo() as r:
            setup(r)
            full_check(r, text="file | the file fails the re-entry test | say what is next")
            out = ok(rec(r, CONFIRM, reconcile=True))  # never a confirmation
            self.assertEqual(out["not_blocking"]["findings"], ["F-1"])
            settle(r, out)
            full_check(r)
            rf = refused(r.run("resolve", "IDEA-001", "--summary", "done", session=S1))  # resolving, yes
            self.assertEqual(rf["error"], "IDEA-001 has an open finding: F-1")

    def test_ungated_decisions(self):
        """Risk accept, prioritize, take-downs, archive and restore stay ungated (F)."""
        with temp_repo() as r:
            setup(r, R=["R-1 — A batch run must finish within its 30-minute window.", "R-2 — Logged."])
            out = ok(rec(r, f"**I-new1 — More.**\n{ST}"))
            record_check(r, out["review"]["check"], "R-1 | unclear | x\nRK-1 | unclear | x")
            ok(
                rec(
                    r,
                    "**risk RK-1 → accepted** · Devon · we live with it\n**prioritize R-2** · should · Devon",
                    reconcile=True,
                )
            )
            ok(r.run("archive", "IDEA-001", "--status", "abandoned", "--reason", "x", session=S1))
            ok(r.run("restore", "IDEA-001", session=S1))

    def test_open_flaws_still_gate(self):
        """An open Flaw targeting the conclusion blocks confirming it once the record gates pass
        (release 3: the Flaw condition replaces OQ7's open-conflict rule)."""
        flaw = "FL-1 — unsupported: Nothing backs CN-2\n`reviewed` · Devon · 2026-12-14\n*targets:* CN-2"
        with temp_repo() as r:
            setup(r, FL=[flaw])
            full_check(r, confirming=CONFIRM)
            rf = refused(rec(r, CONFIRM, reconcile=True))
            self.assertEqual(
                rf["error"],
                "IDEA-001 cannot confirm CN-2 as a conclusion: it is targeted by an open Flaw: FL-1 (unsupported); "
                "fix, accept or reject it first",
            )

    def test_confirming_needs_full(self):
        with temp_repo() as r:
            setup(r)
            code, _out, err = r.run("review-bundle", "IDEA-001", "--confirming", stdin=CONFIRM, session=S1)
            self.assertEqual(code, 2)
            self.assertIn("--confirming goes only with --full", err)
            rf = refused(
                r.run("review-bundle", "IDEA-001", "--full", "--confirming", stdin="**answer Q-1 by I-1**", session=S1)
            )
            self.assertIn("confirms no conclusion", rf["error"])
            rf = refused(
                r.run(
                    "review-bundle", "IDEA-001", "--full", "--confirming", stdin="**confirm CN-9** · Devon", session=S1
                )
            )
            self.assertIn("the confirming report cannot be applied", rf["error"])


class MergeGateTest(unittest.TestCase):
    def stage(self, r: Repo, report: str) -> Any:
        code, out, err = r.run("stage", "IDEA-001", stdin=report, session=S1)
        assert code == 0, (out, err)
        return out

    def digest(self, r: Repo) -> str:
        import hashlib

        return hashlib.sha256((r.ideas / ".imports" / "IMPORT-001.md").read_bytes()).hexdigest()

    def merge(self, r: Repo) -> tuple[int, Any, str]:
        return r.run("merge", "IMPORT-001", "--approved-by", "Devon", "--expect", self.digest(r), session=S1)

    def test_merge_confirming_nothing(self):
        imp = "`imported` · wiki/Retry, Options · 2026-12-15"
        with temp_repo() as r:
            setup(r)
            out = self.stage(r, f"**I-new1 — Something new.**\n{imp}\n")
            record_check(
                r,
                out["review"]["check"],
                "file | the import leaves Q-1's answer unclear | say\nRK-2 | unclear | x",
                "IMPORT-001",
            )
            rf = refused(self.merge(r))
            self.assertEqual(rf["error"], "IMPORT-001 has an open finding: F-1")  # `file` blocks a merge
            self.assertNotIn("not_blocking", rf)
            resolve_finding(r, "F-1", "Devon: fine", idea="IMPORT-001")
            rc = ok(self.merge(r))  # RK-2 is the target's
            self.assertNotIn("not_blocking", rc)


class StandInTest(unittest.TestCase):
    """The quick check in place of a full one: each condition."""

    def first_round(self, r: Repo, confirming: str | None = CONFIRM) -> tuple[Any, Any]:
        """The gate's full check, with one blocking finding (F-1 on CN-2), then its fix: an
        insight that supports CN-2, quick-checked, and F-1 resolved by it."""
        setup(r)
        review, _ = full_check(r, confirming=confirming, text="CN-2 | the step from I-1 is not shown | show it")
        out = ok(rec(r, f"**I-new1 — The client's own retries cannot see the window.**\n{ST}\n*supports:* CN-2\n"))
        quick = out["review"]
        self.assertEqual(quick["kind"], "quick")
        return review, quick

    def test_stands_in(self):
        with temp_repo() as r:
            review, quick = self.first_round(r)
            record_check(r, quick["check"])
            resolve_finding(r, "F-1", "I-2 shows the step", "I-2")
            cj = check_json(r)
            self.assertEqual(cj["full"]["check"], review["check"])
            self.assertEqual(sorted(cj["full"]["gated"]), ["CN-2", "I-1", "O-1", "Q-1", "R-1"])
            self.assertEqual([q["check"] for q in cj["since_full"]], [quick["check"]])
            self.assertIn("I-2", cj["since_full"][0]["read"])
            self.assertIn("CN-2", cj["since_full"][0]["read"])
            out = ok(rec(r, CONFIRM, reconcile=True))
            self.assertEqual(out["stand_in"], {"full": review["check"], "quick": [quick["check"]], "fixes": ["I-2"]})
            si = check_json(r)["stand_ins"]
            self.assertEqual(
                [(s["gate"], s["full"], s["quick"], s["fixes"]) for s in si],
                [("confirming CN-2", review["check"], [quick["check"]], ["I-2"])],
            )

    def test_change_outside_the_fixes(self):
        with temp_repo() as r:
            review, quick = self.first_round(r)
            record_check(r, quick["check"])
            resolve_finding(r, "F-1", "I-2 shows the step", "I-2")
            settle(r, ok(rec(r, f"**I-new1 — Unrelated news about the jobs.**\n{ST}\n")))
            rf = refused(rec(r, CONFIRM, reconcile=True))
            self.assertEqual(
                rf["error"],
                "IDEA-001 needs a full check before a conclusion is confirmed: the quick checks "
                f"since check {review['check']} cannot stand in for one (I-3 changed since "
                f"check {review['check']} and settles none of its findings)",
            )

    def test_quick_check_raised_a_blocking_finding(self):
        with temp_repo() as r:
            _review, quick = self.first_round(r)
            record_check(r, quick["check"], "CN-2 | I-2 and CN-2 do not hold together | say which")
            resolve_finding(r, "F-1", "I-2 shows the step", "I-2")
            # Dismissed, it does not count against the stand-in.
            resolve_finding(r, "F-2", "Devon: they do")
            self.assertIn("stand_in", ok(rec(r, CONFIRM, reconcile=True)))

    def test_quick_check_finding_fixed_needs_full(self):
        with temp_repo() as r:
            _review, quick = self.first_round(r)
            record_check(r, quick["check"], "CN-2 | I-2 and CN-2 do not hold together | say which")
            resolve_finding(r, "F-1", "I-2 shows the step", "I-2")
            resolve_finding(r, "F-2", "I-2 holds", "I-2")
            rf = refused(rec(r, CONFIRM, reconcile=True))
            self.assertIn(
                f"cannot stand in for one (check {quick['check']} raised F-2 on what CN-2 depends on)", rf["error"]
            )

    def test_non_blocking_quick_finding(self):
        with temp_repo() as r:
            _review, quick = self.first_round(r)
            record_check(r, quick["check"], "O-2 | unclear | say more")
            resolve_finding(r, "F-1", "I-2 shows the step", "I-2")
            out = ok(rec(r, CONFIRM, reconcile=True))
            self.assertIn("stand_in", out)
            self.assertEqual(out["not_blocking"]["findings"], ["F-2"])

    def test_new_entry_entered_the_set(self):
        with temp_repo() as r:
            setup(
                r, A=["A-1 — Rests on A-2.\n*rests on:* A-2"] + [f"A-{i} — Assumption number {i}." for i in range(2, 7)]
            )
            review, _ = full_check(r, confirming=CONFIRM, text="CN-2 | the step from I-1 is not shown | show it")
            # The fix rests on A-1, which rests on A-2: A-1 is one step from the fix, A-2 is not.
            out = ok(rec(r, f"**I-new1 — The step.**\n{ST}\n*supports:* CN-2\n*rests on:* A-1\n"))
            settle(r, out)
            resolve_finding(r, "F-1", "I-2 shows the step", "I-2")
            rf = refused(rec(r, CONFIRM, reconcile=True))
            self.assertIn(
                f"cannot stand in for one (A-2 entered what CN-2 depends on since check {review['check']})", rf["error"]
            )

    def test_another_conclusion(self):
        with temp_repo() as r:
            _review, quick = self.first_round(r)
            record_check(r, quick["check"])
            resolve_finding(r, "F-1", "I-2 shows the step", "I-2")
            rf = refused(rec(r, "**confirm CN-1** · Devon", reconcile=True))
            self.assertIn("cannot stand in for one (CN-1 entered what CN-1 depends on", rf["error"])

    def test_not_prepared_for_the_gate(self):
        with temp_repo() as r:
            setup(r)
            review, _ = full_check(r, text="CN-2 | the step from I-1 is not shown | show it")
            settle(r, ok(rec(r, f"**I-new1 — The step.**\n{ST}\n*supports:* CN-2\n")))
            resolve_finding(r, "F-1", "I-2 shows the step", "I-2")
            rf = refused(rec(r, CONFIRM, reconcile=True))
            self.assertIn(
                f"(check {review['check']} was not prepared for this confirmation "
                "(`review-bundle --full --confirming`))",
                rf["error"],
            )

    def test_problem_changed(self):
        with temp_repo() as r:
            review, quick = self.first_round(r)
            record_check(r, quick["check"])
            resolve_finding(r, "F-1", "I-2 shows the step", "I-2")
            settle(r, ok(r.run("retitle", "IDEA-001", "--problem", "A new problem.", session=S1)))
            rf = refused(rec(r, CONFIRM, reconcile=True))
            self.assertIn(f"(the problem changed since check {review['check']})", rf["error"])

    def test_not_read_by_a_quick_check(self):
        with temp_repo() as r:
            _review, quick = self.first_round(r)
            record_check(r, quick["check"])
            resolve_finding(r, "F-1", "I-2 shows the step", "I-2")
            p = r.ideas / ".review" / "IDEA-001" / "check.json"
            cj = json.loads(p.read_text())
            cj["since_full"][0]["read"] = []
            p.write_text(json.dumps(cj))
            rf = refused(rec(r, CONFIRM, reconcile=True))
            self.assertIn("(CN-2 was not read by a quick check since check", rf["error"])

    def test_nothing_fixed_no_stand_in(self):
        with temp_repo() as r:
            setup(r)
            full_check(r, confirming=CONFIRM)
            settle(r, ok(rec(r, f"**I-new1 — More.**\n{ST}\n")))
            rf = refused(rec(r, CONFIRM, reconcile=True))
            self.assertEqual(rf["error"], "IDEA-001 needs a full check before a conclusion is confirmed")

    def test_baseline_forgets_the_full_check(self):
        with temp_repo() as r:
            _review, quick = self.first_round(r)
            record_check(r, quick["check"])
            from idea import review
            from idea.store import Store

            st = Store(r.ideas, r.state)
            review.record_baseline(st, "IDEA-001", r.read("IDEA-001"), check_json(r))
            cj = check_json(r)
            self.assertNotIn("full", cj)
            self.assertFalse((r.ideas / ".review" / "IDEA-001" / "full.md").exists())

    def test_resolve(self):
        with temp_repo() as r:
            setup(r)
            _review, _ = full_check(r, text="Q-2 | nothing says why it matters | say why")
            out = ok(rec(r, f"**I-new1 — Q-2 matters because the window is fixed.**\n{ST}\n*narrows:* Q-2\n"))
            settle(r, out)
            resolve_finding(r, "F-1", "I-2 says why", "I-2")
            out = ok(r.run("resolve", "IDEA-001", "--summary", "done", session=S1))
            self.assertEqual(out["stand_in"]["fixes"], ["I-2"])
            self.assertEqual(check_json(r)["stand_ins"][0]["gate"], "resolving IDEA-001")


class StagingStandInTest(unittest.TestCase):
    IMP = "`imported` · wiki/Retry, Options · 2026-12-15"

    def stage(self, r: Repo) -> Any:
        rep = (
            f"**I-new1 — The client retries three times.**\n{self.IMP}\n"
            f"**CN-new1 — Retry in the job layer.**\n{self.IMP}\n*rests on:* I-new1\n"
        )
        code, out, err = r.run("stage", "IDEA-001", stdin=rep, session=S1)
        assert code == 0, (out, err)
        settle(r, out, "IMPORT-001")
        review = ok(r.run("review-bundle", "IMPORT-001", "--full", session=S1))["review"]
        self.assertEqual(review["gated"], ["I-new1", "CN-new1"])
        record_check(r, review["check"], "I-new1 | says more than the passage | cut it", "IMPORT-001")
        out = ok(
            r.run(
                "replace",
                "IMPORT-001",
                "--item",
                "I-new1",
                session=S1,
                stdin=f"**I-new1 — The client retries.**\n{self.IMP}\n",
            )
        )
        settle(r, out, "IMPORT-001")
        resolve_finding(r, "F-1", "cut down", "I-new1", idea="IMPORT-001")
        return review

    def merge(self, r: Repo) -> tuple[int, Any, str]:
        import hashlib

        d = hashlib.sha256((r.ideas / ".imports" / "IMPORT-001.md").read_bytes()).hexdigest()
        return r.run("merge", "IMPORT-001", "--approved-by", "Devon", "--expect", d, session=S1)

    def test_merge_on_a_stand_in(self):
        with temp_repo() as r:
            setup(r)
            review = self.stage(r)
            rc = ok(self.merge(r))
            self.assertEqual(rc["stand_in"]["full"], review["check"])
            self.assertEqual(rc["stand_in"]["fixes"], ["I-new1"])
            self.assertEqual(check_json(r)["stand_ins"][0]["gate"], "merging IMPORT-001")

    def test_target_changed(self):
        with temp_repo() as r:
            setup(r)
            review = self.stage(r)
            settle(r, ok(rec(r, f"**I-new1 — Unrelated.**\n{ST}\n")))
            # A quick check of the staging file covers the target's change (the refused merge
            # would prepare a full one, which needs no stand-in).
            settle(r, ok(r.run("review-bundle", "IMPORT-001", session=S1)), "IMPORT-001")
            rf = refused(self.merge(r))
            self.assertIn(f"cannot stand in for one (IDEA-001 changed since check {review['check']})", rf["error"])


# ------------------------------------------------------------------ the skill and the standard


class SkillAndStandardTest(unittest.TestCase):
    """The skill handles the new refusals, the not-blocking line and the stand-in; the
    standard tells the reviewer to name a listed gated entry (sub-question G)."""

    def test_skill(self):
        from idea import review

        skill = (review.PLUGIN_ROOT / "skills" / "idea" / "SKILL.md").read_text(encoding="utf-8")
        gates = skill.split("### The full check at the gates")[1].split("### Headless sessions")[0]
        self.assertIn("idea review-bundle <ID> --full --confirming", gates)
        self.assertIn("IDEA-001 has an open finding on what CN-2 depends on: F-4 (CN-2)", gates)
        self.assertIn("settle it there", gates)
        self.assertIn("`not_blocking`", gates)
        self.assertIn(
            "3 more open findings do not block confirming CN-2: F-7, F-8, F-9. They block resolving IDEA-001.", gates
        )
        self.assertIn("`stand_in`", gates)
        self.assertIn("cannot stand in for one", gates)

    def test_standard(self):
        from idea import review

        std = review.STANDARD.read_text(encoding="utf-8")
        quick = std.split("## Quick consistency check")[1].split("## For the reviewer")[0]
        full = std.split("## For the reviewer")[1]
        self.assertIn('"Open and dismissed findings"', quick)
        self.assertNotIn('"Dismissed findings"', std)
        self.assertIn("**Gated entries.**", full)
        self.assertIn("name a listed entry as a finding's item", full)
        brief = " ".join(review.BRIEF.read_text(encoding="utf-8").split())
        self.assertIn('When the bundle lists "Gated entries", name a listed entry as the item', brief)


# ------------------------------------------------------------------ timing


@unittest.skipUnless(os.environ.get("IDEA_PERF") == "1", "set IDEA_PERF=1 to run the timing tests")
class GateTimingTest(unittest.TestCase):
    def test_gates_on_big_idea(self):
        from tests import perf

        with temp_repo() as r:
            lines = perf.big_idea(r)
            n = max(1, lines // 25)
            # Twenty other ideas, each linking into IDEA-001's options.
            for k in range(2, 22):
                r.write_raw(
                    f"IDEA-{k:03d}",
                    make_idea(
                        id=f"IDEA-{k:03d}",
                        I=[f"I-{i} — Backs option {i}.\n*supports:* O-{i} in IDEA-001" for i in range(1, 6)],
                    ),
                )
            r.adopt_all()
            r.commit()
            confirm = (
                f"**CN-new1 — Every option weighed.**\n{ST}\n*rests on:* "
                + ", ".join(f"O-{i}" for i in range(1, n + 1))
                + "\n"
            )
            t = time.monotonic()
            review = ok(r.run("review-bundle", "IDEA-001", "--full", "--confirming", stdin=confirm, session=S1))[
                "review"
            ]
            prep = time.monotonic() - t
            self.assertGreaterEqual(len(review["gated"]), 4 * n)
            record_check(r, review["check"], "R-1 | unclear | x\nA-1 | unclear | x")
            times: list[float] = []
            rf: Any = None
            for _ in range(3):
                t = time.monotonic()
                rf = refused(rec(r, confirm, reconcile=True))
                times.append(time.monotonic() - t)
            self.assertIn("F-1 (R-1)", rf["error"])
            resolve_finding(r, "F-1", "fine")
            t = time.monotonic()
            out = ok(rec(r, confirm, reconcile=True))
            times.append(time.monotonic() - t)
            settle(r, out)
            ok(r.run("review-bundle", "IDEA-001", "--full", session=S1))
            t = time.monotonic()
            refused(r.run("resolve", "IDEA-001", "--summary", "done", session=S1))
            res = time.monotonic() - t
            print(
                f"\ngates on a {lines}-line idea with {len(review['gated'])} gated entries and 20 linking ideas: "
                f"review-bundle --confirming {prep * 1000:.0f} ms; confirming "
                + ", ".join(f"{s * 1000:.0f} ms" for s in times)
                + f"; resolve {res * 1000:.0f} ms"
            )
            self.assertLess(max([*times, prep, res]), 1.0)


if __name__ == "__main__":
    unittest.main()
