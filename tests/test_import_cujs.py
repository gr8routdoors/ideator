"""CUJs 6, 7, 8, 11 and 12 of idea-import.md at the writer level (Phase 4, step 18).

Each test plays the agent's part with fixed inputs: the fixture sources, hand-written
staging reports as the agent would draft them, the person's choices as `drop`, `replace`
and `record` calls, and the reviewer's output as fixed finding lines. Every command runs
with `--session`, as the agent's commands do, and the tests assert the files and receipts.
"""

from __future__ import annotations

import hashlib
import json
import unittest
from typing import Any

from tests.helpers import Page, Repo, fixture, imported, make_idea, run_cli, temp_repo, with_source

S1 = "S1"  # the agent's session
S2 = "S2"  # another session in the same checkout (CUJ 8)
MEETING = Page(
    "docs/meetings/2026-12-10-retries.md",
    "Batch retries sync",
    fixture("meeting-transcript.md"),
    "meeting_transcript · text/markdown",
)
PAGE = Page(
    "https://wiki.example.com/x/Retry-solutioning",
    "Retry solutioning",
    fixture("solutioning-page.md"),
    "wiki_page · text/html",
)


def ok(result: tuple[int, Any, str]) -> Any:
    code, out, err = result
    assert code == 0, (out, err)
    return out


def refused(result: tuple[int, Any, str]) -> Any:
    code, out, err = result
    assert code == 1, (code, out, err)
    return out


def record_check(r: Repo, file_id: str, n: int, text: str = "No findings.", session: str = S1) -> Any:
    """The agent passes the reviewer's finding lines (or `No findings.`) to `findings --record`."""
    return ok(r.run("findings", file_id, "--record", str(n), stdin=text, session=session))


def full_check(r: Repo, file_id: str, text: str = "No findings.", session: str = S1) -> Any:
    """`review-bundle --full`, the reviewer, then `findings --record` (the full check at the gates)."""
    review = ok(r.run("review-bundle", file_id, "--full", session=session))["review"]
    assert review["kind"] == "full", review
    return record_check(r, file_id, review["check"], text, session)


def settle(r: Repo, file_id: str, review: Any, session: str = S1) -> None:
    """Record every check a result returns, and those their results return in turn."""
    while review and "check" in review:
        review = record_check(r, file_id, review["check"], session=session).get("review")


def digest(r: Repo, n: int = 1) -> str:
    return hashlib.sha256((r.ideas / ".imports" / f"IMPORT-{n:03d}.md").read_bytes()).hexdigest()


def merge(r: Repo, expect: str, approver: str = "Devon", n: int = 1, session: str = S1) -> tuple[int, Any, str]:
    return r.run("merge", f"IMPORT-{n:03d}", "--approved-by", approver, "--expect", expect, session=session)


def bundle(r: Repo, review: Any) -> str:
    return (r.root / review["bundle"]).read_text(encoding="utf-8")


def counts(r: Repo, idea_id: str) -> Any:
    return json.loads((r.ideas / ".review" / idea_id / "counts.json").read_text())


def status_of(r: Repo, idea_id: str) -> Any:
    return next(i for i in ok(r.run("status"))["ideas"] if i["id"] == idea_id)


# ------------------------------------------------------------------ CUJ 6


# The agent's staging report for the meeting transcript (CUJ 6 step 1): thirteen entries.
CUJ6_REPORT = f"""**R-new1 — The nightly run must finish within its 30-minute window, 02:00 to 02:30.**
{imported("00:01:42 Priya")}
*priority:* must · 2026-12-15 · 00:02:13 Priya: "That's a must."

**R-new2 — Every retry shows in the job log.**
{imported("00:03:02 Lena")}
*priority:* should · 2026-12-15 · 00:03:18 Lena: "it's a nice-to-have"

**R-new3 — No new retry library is added.**
{imported("00:03:31 Sam")}
*priority:* should · 2026-12-15 · 00:03:31 Sam: "not a hill I'll die on"

**Q-new1 — Does the vendor send Retry-After on every 429?**
{imported("00:06:00 Marco")}

**Q-new2 — When the window runs out with records still failing, does the job send a partial file or fail and page?**
{imported("00:11:53 Lena")}

**Q-new3 — Is jitter needed with one job of 32 workers?**
{imported("00:12:22 Sam")}

**Q-new4 — Should the rate limit be a configuration value?**
{imported("00:16:00 Lena")}

**O-new1 — Retry at the job level, with backoff and jitter capped by the time left in the window.**
{imported("00:07:37 Devon")}
*rests on:* I-new1

**O-new2 — Retry failed records in a second pass at the end of the run.**
{imported("00:08:12 Marco")}

**I-new1 — The vendor client retries a 429 three times, with a fixed one-second delay, in every version.**
{imported("00:04:59 Sam")}

**CN-new1 — Retry at the job level, not in the vendor client; client retries go to zero.**
{imported("00:11:01 Priya")}
*rests on:* O-new1, I-new1

**CN-new2 — Add the second pass at the end of the run.**
{imported("00:11:40 Marco")}
*rests on:* O-new2

**RK-new1 — Job retries stacked on the client's retries could exceed 600 requests a minute.**
{imported("00:09:02 Lena")}
*rests on:* I-new1
*threatens:* CN-new1
"""

# The check of step 1 finds two problems (step 2), as the reviewer would word them.
CUJ6_FINDINGS = (
    "CN-new2 | rests on O-new2, which the meeting later called not tested (00:11:44 Priya: "
    '"In principle. Not decided.") | make it an option\n'
    'I-new1 | says "in every version"; the passage is about the 2019 version (00:05:24 Sam) | '
    "cut it down to what Sam said\n"
)


class Cuj6NewIdeaFromTranscriptTest(unittest.TestCase):
    def test_transcript_to_new_idea(self):
        with temp_repo() as r:
            self.stage_transcript(r)
            self.record_first_check(r)
            shown = self.apply_devons_choices(r)
            self.approve_and_merge(r, shown)
            self.assert_merged_idea(r)

    def stage_transcript(self, r: Repo) -> None:
        MEETING.place(r)

        # Step 1: stage the whole transcript as a new idea. Every entry is new, so the
        # writer prepares a full check instead of a quick one.
        out = ok(
            r.run(
                "stage",
                "--new",
                "--title",
                "Retrying vendor 429s in the nightly job",
                "--problem",
                "The nightly enrichment job dies when the vendor answers 429.",
                stdin=with_source(CUJ6_REPORT, MEETING),
                session=S1,
            )
        )
        self.assertEqual(out["target"], "new")
        self.assertEqual(len(out["items"]["entries"]), 13)
        self.assertEqual(out["numbers"]["R-new1"], "R-1")
        self.assertEqual((out["review"]["check"], out["review"]["kind"]), (1, "full"))
        self.assertIn("# Check 1 of IMPORT-001: full", bundle(r, out["review"]))
        self.assertIn("**CN-new2 — Add the second pass", bundle(r, out["review"]))

    def record_first_check(self, r: Repo) -> None:
        # Step 2: the check's two findings, recorded beside the staged entries they name.
        out = record_check(r, "IMPORT-001", 1, CUJ6_FINDINGS)
        self.assertEqual([(f["id"], f["item"]) for f in out["recorded"]], [("F-1", "CN-new2"), ("F-2", "I-new1")])
        self.assertNotIn("review", out)

    def apply_devons_choices(self, r: Repo) -> str:
        """Return the staging file's digest as shown to Devon."""
        # Step 4: Devon's choices. The first replace prepares check 2; the later commands
        # find it running, so their changes wait for the next check.
        out = ok(
            r.run(
                "replace",
                "IMPORT-001",
                "--item",
                "R-new2",
                session=S1,
                stdin=(
                    f"**R-new2 — Every retry shows in the job log.**\n{imported('00:03:02 Lena')}\n"
                    "*priority:* must · 2026-12-15 · Devon made it a must\n"
                ),
            )
        )
        self.assertEqual(out["review"]["check"], 2)
        out = ok(
            r.run(
                "replace",
                "IMPORT-001",
                "--item",
                "I-new1",
                session=S1,
                stdin=(
                    "**I-new1 — The vendor client retries a 429 three times, with a fixed one-second delay.**\n"
                    f"{imported('00:04:59 Sam')}\n"
                ),
            )
        )
        self.assertEqual(out["review"]["running"], 2)
        out = ok(
            r.run(
                "replace",
                "IMPORT-001",
                "--item",
                "CN-new2",
                session=S1,
                stdin=(
                    f"**O-new3 — Add the second pass at the end of the run.**\n{imported('00:11:40 Marco')}\n"
                    "*rests on:* O-new2\n"
                ),
            )
        )
        self.assertEqual(out["replaced"], {"CN-new2": "O-new3"})
        self.assertEqual(out["review"]["running"], 2)
        out = ok(r.run("drop", "IMPORT-001", "--items", "Q-new4", session=S1))
        self.assertEqual(out["review"]["running"], 2)
        entries = out["items"]["entries"]
        self.assertEqual(len(entries), 12)
        kinds = [e.split("-")[0] for e in entries]
        self.assertEqual({k: kinds.count(k) for k in set(kinds)}, {"R": 3, "O": 3, "Q": 3, "I": 1, "RK": 1, "CN": 1})
        self.assertEqual(entries[entries.index("O-new2") + 1], "O-new3")  # filed last under Options
        # The finding on CN-new2 moved to O-new3; both are settled by the changes.
        fs = {f["id"]: f["item"] for f in ok(r.run("findings", "IMPORT-001", session=S1))["findings"]}
        self.assertEqual(fs, {"F-1": "O-new3", "F-2": "I-new1"})
        ok(
            r.run(
                "findings",
                "IMPORT-001",
                "--resolve",
                "F-1",
                "--how",
                "made an option",
                "--entry",
                "O-new3",
                session=S1,
            )
        )
        self.assertEqual(
            ok(
                r.run(
                    "findings",
                    "IMPORT-001",
                    "--resolve",
                    "F-2",
                    "--how",
                    "cut down to the passage",
                    "--entry",
                    "I-new1",
                    session=S1,
                )
            )["open"],
            0,
        )
        return digest(r)

    def approve_and_merge(self, r: Repo, shown: str) -> None:
        # Step 5: Devon approves. CN-new1 is still staged, so the merge confirms a conclusion
        # and needs a full check of the final state. The agent waits for check 2; recording it
        # returns check 3, for the changes made while check 2 ran.
        out = record_check(r, "IMPORT-001", 2)
        check3 = out["review"]
        self.assertEqual(check3["check"], 3)
        # A twelve-entry import is too small for the "Bundle size" rule to make check 3 full
        # (build notes, item 70): its quick parts are about half of the merged file's lines,
        # which carries the header and the empty sections. So check 3 is quick, and the agent
        # runs the full check of "The full check at the gates", step 3.
        self.assertEqual(check3["kind"], "quick")
        self.assertNotIn("review", record_check(r, "IMPORT-001", 3))
        # Quick checks 2 and 3 cannot stand in for the full check: R-new2 changed too, at
        # Devon's request, and settles no finding of check 1 ("The quick check in place of
        # a full one").
        rf = refused(merge(r, shown))
        self.assertEqual(
            rf["error"],
            "IMPORT-001 needs a full check before a conclusion is confirmed: the quick "
            "checks since check 1 cannot stand in for one (R-new2 changed since check 1 "
            "and settles none of its findings)",
        )
        self.assertEqual(digest(r), shown)  # nothing was written
        out = full_check(r, "IMPORT-001")
        self.assertEqual((out["check"], out["recorded"]), (4, []))

        rc = ok(merge(r, shown))
        self.assertEqual(rc["id"], "IDEA-001")
        self.assertEqual(rc["import"], "IMPORT-001")
        self.assertEqual(len(rc["created"]), 12)
        self.assertEqual((rc["created"]["CN-new1"], rc["created"]["O-new3"]), ("CN-1", "O-3"))
        self.assertIs(rc["checked"], True)
        self.assertEqual(
            rc["sources"], [{"staged": "S-new1", "source": "S-1", "how": "new", "address": MEETING.address}]
        )

    def assert_merged_idea(self, r: Repo) -> None:
        # Step 6: the idea as merged.
        text = r.read("IDEA-001")
        self.assertIn(
            "**CN-1 — Retry at the job level, not in the vendor client; client retries go to zero.**\n"
            f"`imported` · {MEETING.pinned('00:11:01 Priya')}\n*rests on:* O-1, I-1\n*confirmed by:* Devon · 2026-12-15",
            text,
        )
        self.assertIn(
            "**R-1 — The nightly run must finish within its 30-minute window, 02:00 to 02:30.**\n"
            f"`imported` · {MEETING.pinned('00:01:42 Priya')}\n",
            text,
        )
        self.assertIn(
            "**R-2 — Every retry shows in the job log.**\n"
            f"`imported` · {MEETING.pinned('00:03:02 Lena')}\n*priority:* must · 2026-12-15 · Devon made it a must",
            text,
        )
        self.assertIn("**O-3 — Add the second pass at the end of the run.**", text)
        self.assertNotIn("Should the rate limit be a configuration value?", text)
        self.assertNotIn("-new", text)
        self.assertFalse((r.ideas / ".imports" / "IMPORT-001.md").exists())
        self.assertEqual(ok(r.run("status"))["selected"], "IDEA-001")
        self.assertEqual(r.run("check", "IDEA-001")[0], 0)


# ------------------------------------------------------------------ CUJs 7 and 8


def retry_idea() -> str:
    """IDEA-001 of CUJ 7's Given: R-1, A-1, I-1, O-1, O-2, CN-1 (confirmed by Devon, answering
    Q-1), an open Q-2, and CN-2, which Devon asks to confirm later (step 8)."""
    return make_idea(
        title="Retry policy for batch jobs",
        problem="Nightly batch jobs fail when the vendor rate-limits them.",
        R=["R-1 — A batch run must finish within its 30-minute window."],
        A=["A-1 — The vendor client does not know the job's deadline.\n`assumed` · - · 2026-12-13"],
        Q=["Q-2 — Does the vendor client accept a deadline?"],
        Qr=["Q-1 — Which layer retries vendor 429 responses?\n*answered by:* CN-1"],
        O=["O-1 — Retry in the vendor client.\n*addresses:* Q-1", "O-2 — Retry in the job.\n*addresses:* Q-1"],
        I=[
            "I-1 — The 429 responses all come between 02:00 and 02:10.\n`discovered` · the vendor dashboard · 2026-12-13"
        ],
        CN=[
            (
                "CN-1 — Retry in the job, with a fixed one-second wait between attempts.\n*rests on:* O-2\n"
                "*confirmed by:* Devon · 2026-12-13"
            ),
            "CN-2 — Log every retry with the record and the attempt.\n`derived` · from CN-1 · 2026-12-13",
        ],
    )


# The agent's staging report for the solutioning page (CUJ 7 step 1).
CUJ7_REPORT = f"""**I-new1 — The vendor client accepts a per-call deadline since version 3.2.**
{imported("Vendor behaviour")}
*supports:* A-1

**I-new2 — The vendor now sends Retry-After on every 429.**
{imported("Vendor behaviour")}

**FL-new1 — contradiction: I-new2 and CN-1 cannot both hold**
`reviewed` · import · 2026-12-15
*targets:* I-new2, CN-1

**O-new1 — Honour Retry-After in the job, and cap the wait at the time left in the window.**
{imported("Options")}
*addresses:* Q-1

**O-new2 — Pass the time left in the window to the vendor client as its deadline.**
{imported("Options")}
*addresses:* Q-1

**cite R-1** · S-new1, Constraints · The page gives the window as a fixed limit.
**answer Q-2 by I-new1**
**move CN-1 → D** · invalidated · contradicted by the solutioning session
"""

Q_NEW1 = "**Q-new1 — Does CN-1 still hold, given I-new2?**\n`derived` · from I-new2, CN-1 · 2026-12-15\n"


def cuj7_until_step5(test: unittest.TestCase, r: Repo) -> Any:
    """CUJ 7 steps 1–5: stage, check, drop C-3, add Q-new1. Return the last staging result."""
    r.write_raw("IDEA-001", retry_idea())
    r.adopt_all()
    page = r.root.parent / "page.md"  # the page's text, saved to scratch space
    page.write_text(PAGE.text)

    out = ok(
        r.run("stage", "IDEA-001", "--source", "S-new1", str(page), stdin=with_source(CUJ7_REPORT, PAGE), session=S1)
    )
    test.assertEqual(
        out["items"],
        {"entries": ["O-new1", "O-new2", "I-new1", "I-new2", "FL-new1"], "changes": ["C-1", "C-2", "C-3"]},
    )
    # Step 2: Q-1 would reopen and CN-1 is confirmed; no open conflict, since with C-3 CN-1
    # no longer stands. The quick check finds nothing: the contradiction is recorded (OQ7).
    test.assertEqual(out["reopens"], ["Q-1"])
    test.assertEqual(out["flaws_reopened"], [])
    test.assertIn({"entry": "CN-1", "how": "invalidated to D-1", "item": "C-3"}, out["changes"])
    test.assertEqual(out["review"]["kind"], "quick")
    test.assertIn("Vendor behaviour", bundle(r, out["review"]).split("## Source passages")[1])
    test.assertNotIn("review", record_check(r, "IMPORT-001", out["review"]["check"]))

    # Step 5: Devon keeps everything except C-3. The drop restores CN-1 beside I-new2, an
    # uncovered change, so the writer prepares a check whose bundle marks CN-1 CHANGED.
    out = ok(r.run("drop", "IMPORT-001", "--items", "C-3", session=S1))
    test.assertIn("CHANGED\n**CN-1 — Retry in the job, with a fixed one-second wait", bundle(r, out["review"]))
    running = out["review"]["check"]
    out = ok(r.run("record", "IMPORT-001", stdin=Q_NEW1, session=S1))
    test.assertEqual(out["review"]["running"], running)
    test.assertEqual(out["reopens"], [])
    test.assertEqual(out["flaws_reopened"], [])
    test.assertIn("CN-1 stands with an open Flaw: FL-new1", out["warnings"])
    return out


class Cuj7WikiPageIntoIdeaTest(unittest.TestCase):
    def test_wiki_page_into_existing_idea(self):
        with temp_repo() as r:
            out = cuj7_until_step5(self, r)
            shown = out["digest"]

            # Step 6: "go ahead". The agent records the drop's check, then the next one, and merges.
            settle(r, "IMPORT-001", {"check": 2})
            rc = ok(merge(r, shown))
            self.assertEqual(
                rc["created"],
                {
                    "Q-new1": "Q-3",
                    "O-new1": "O-3",
                    "O-new2": "O-4",
                    "I-new1": "I-2",
                    "I-new2": "I-3",
                    "FL-new1": "FL-1",
                },
            )
            self.assertEqual(
                rc["changed"], [{"entry": "R-1", "how": "also in"}, {"entry": "Q-2", "how": "answered by I-2"}]
            )
            self.assertEqual((rc["flaws"], rc["open_flaws"]), ({"created": ["FL-1"], "rejected": []}, 1))
            self.assertIs(rc["checked"], True)
            text = r.read("IDEA-001")
            why = "The page gives the window as a fixed limit."
            self.assertIn(f"*also in:* {PAGE.pinned('Constraints', why=why)}\n", text)
            resolved = text.split("### Resolved")[1].split("## Options")[0]
            self.assertIn("**Q-1 — Which layer retries vendor 429 responses?**", resolved)  # stays resolved
            open_qs = text.split("## Open questions")[1].split("### Resolved")[0]
            self.assertIn("**Q-3 — Does CN-1 still hold, given I-3?**", open_qs)

            # Step 7: an open conflict, and the contradicted-answer warning.
            code, chk, _ = r.run("check", "IDEA-001")
            self.assertEqual(code, 0)
            self.assertIn(
                ("warning", "contradicted-answer", "Q-1"),
                [(p["severity"], p["code"], p["entry"]) for p in chk["problems"]],
            )
            self.assertEqual(status_of(r, "IDEA-001")["open_flaws"], 1)
            self.assertEqual(counts(r, "IDEA-001")["open_flaws"], 1)

            # Step 8: confirming CN-2, which is derived from CN-1, and resolving are refused for
            # the contradiction Flaw, even after a full check (release 3: the Flaw condition).
            full_check(r, "IDEA-001")
            rf = refused(r.run("record", "IDEA-001", "--reconcile", stdin="**confirm CN-2** · Devon", session=S1))
            self.assertEqual(
                rf["error"],
                "IDEA-001 cannot confirm CN-2 as a conclusion: CN-1, in what it depends on, is targeted by an open "
                "Flaw: FL-1 (contradiction); fix or reject it first",
            )
            rf = refused(r.run("resolve", "IDEA-001", "--summary", "Job-level retries.", session=S1))
            self.assertEqual(rf["error"], "IDEA-001 has an open Flaw: FL-1 (contradiction); fix or reject it first")

            # Step 9: the vendor's documentation confirms I-3. CN-1 is invalidated and Q-3 answered.
            out = ok(
                r.run(
                    "record",
                    "IDEA-001",
                    "--reconcile",
                    session=S1,
                    stdin=(
                        "**move CN-1 → D** · invalidated · contradicted by I-3\n**answer Q-3 by I-3**\n"
                        "**flaw FL-1 → fixed by CN-1** · Devon · CN-1 is invalidated\n"
                    ),
                )
            )
            self.assertEqual(out["reopened"], ["Q-1"])
            settle(r, "IDEA-001", out["review"])
            self.assertEqual(status_of(r, "IDEA-001")["open_flaws"], 0)
            # Confirming and resolving still need a full check; with it, both pass.
            rf = refused(r.run("record", "IDEA-001", "--reconcile", stdin="**confirm CN-2** · Devon", session=S1))
            self.assertEqual(rf["error"], "IDEA-001 needs a full check before a conclusion is confirmed")
            full_check(r, "IDEA-001")
            out = ok(r.run("record", "IDEA-001", "--reconcile", stdin="**confirm CN-2** · Devon", session=S1))
            settle(r, "IDEA-001", out["review"])
            full_check(r, "IDEA-001")
            ok(r.run("resolve", "IDEA-001", "--summary", "Job-level retries, logged.", session=S1))
            self.assertIn('status: "resolved"', r.read("IDEA-001"))


class Cuj8IdeaChangedAfterShowingTest(unittest.TestCase):
    def test_effects_changed(self):
        with temp_repo() as r:
            out = cuj7_until_step5(self, r)
            settle(r, "IMPORT-001", {"check": 2})
            shown = digest(r)
            self.assertIn(
                "- New entries: Q-new1 → Q-3, O-new1 → O-3, O-new2 → O-4, I-new1 → I-2, I-new2 → I-3, FL-new1 → FL-1",
                (r.ideas / ".imports" / "IMPORT-001.md").read_text(),
            )
            # Meanwhile another session adds I-2 and answers Q-2 with it.
            other = ok(
                r.run(
                    "record",
                    "IDEA-001",
                    "--reconcile",
                    session=S2,
                    stdin=(
                        "**I-new1 — The vendor client accepts a deadline argument.**\n`discovered` · vendor/client.py · 2026-12-15\n"
                        "**answer Q-2 by I-new1**\n"
                    ),
                )
            )
            self.assertEqual(other["review"]["check"], 1)  # IDEA-001's check, left running in S2
            before = r.read("IDEA-001")

            # Steps 1–2: the merge is refused; C-2 is blocked; nothing is written to IDEA-001.
            rf = refused(merge(r, shown))
            self.assertEqual(
                rf["error"],
                "IDEA-001 has changed since IMPORT-001 was shown, and the import's "
                "effects changed; the staging file was refreshed",
            )
            self.assertIs(rf["effects_changed"], True)
            self.assertEqual([b["item"] for b in rf["blocked"]], ["C-2"])
            self.assertNotEqual(rf["digest"], shown)
            self.assertEqual(r.read("IDEA-001"), before)
            self.assertIn("- Blocked: C-2", (r.ideas / ".imports" / "IMPORT-001.md").read_text())

            # Step 3: the agent starts the check; Devon drops C-2.
            settle(r, "IMPORT-001", rf["review"])
            out = ok(r.run("drop", "IMPORT-001", "--items", "C-2", session=S1))
            self.assertEqual(out["blocked"], [])
            self.assertNotIn("review", out)  # dropping C-2 uncovers nothing

            # Step 4: Devon says "yes"; the merge goes through, but IDEA-001's own check of the
            # other session's report had not finished, so the merge is not covered.
            rc = ok(merge(r, out["digest"]))
            self.assertEqual((rc["created"]["I-new1"], rc["created"]["I-new2"]), ("I-3", "I-4"))
            self.assertIs(rc["checked"], False)
            self.assertEqual(rc["changed"], [{"entry": "R-1", "how": "also in"}])
            self.assertEqual(rc["review"]["running"], 1)  # S2's check of IDEA-001 covers the merge

    def test_only_numbers_changed(self):
        with temp_repo() as r:
            cuj7_until_step5(self, r)
            settle(r, "IMPORT-001", {"check": 2})
            shown = digest(r)
            # The other session only adds an unrelated entry, and its check is recorded.
            other = ok(
                r.run(
                    "record",
                    "IDEA-001",
                    session=S2,
                    stdin=("**I-new1 — The job runs 32 workers.**\n`discovered` · jobs/enrich.yaml · 2026-12-15\n"),
                )
            )
            settle(r, "IDEA-001", other["review"], session=S2)
            # Refused once, for a new check: only numbers changed.
            rf = refused(merge(r, shown))
            self.assertIs(rf["effects_changed"], False)
            self.assertIn(
                "IMPORT-001 has changes no consistency check has covered: IDEA-001 changed since its last check",
                rf["error"],
            )
            self.assertIn("check", rf["review"])
            self.assertEqual(rf["digest"], digest(r))
            # The agent runs that check and merges with the new digest, without asking again.
            settle(r, "IMPORT-001", rf["review"])
            rc = ok(merge(r, rf["digest"]))
            self.assertEqual((rc["created"]["I-new1"], rc["created"]["I-new2"]), ("I-3", "I-4"))
            self.assertIs(rc["checked"], True)


# ------------------------------------------------------------------ CUJ 11


class Cuj11ChangeContradictsInsightTest(unittest.TestCase):
    def test_contradicted_insight(self):
        with temp_repo() as r:
            r.write_raw(
                "IDEA-001",
                make_idea(
                    title="Retry policy for batch jobs",
                    Q=["Q-1 — Which layer retries vendor 429 responses?"],
                    O=[f"O-{i} — Option number {i}.\n*addresses:* Q-1" for i in range(1, 5)],
                    I=[
                        "I-1 — The vendor client retries 429 responses three times.\n`discovered` · vendor/client.py · 2026-12-13"
                    ],
                    CN=[
                        "CN-1 — Retries are logged.\n*confirmed by:* Devon · 2026-12-13",
                        "CN-2 — Retry in the job layer.\n`derived` · from I-1 · 2026-12-13",
                    ],
                ),
            )
            r.adopt_all()
            stated = "`stated` · Devon · 2026-12-16"
            # Step 1: O-5 is recorded at once, with a quick check in the background; two more
            # points recorded while it runs wait for the next check.
            out = ok(
                r.run(
                    "record",
                    "IDEA-001",
                    session=S1,
                    stdin=(
                        f"**O-new1 — Rely on the vendor client, which does not retry.**\n{stated}\n*addresses:* Q-1\n"
                    ),
                )
            )
            first = out["review"]
            self.assertEqual(first["kind"], "quick")
            self.assertIn("NEW\n**O-5 — Rely on the vendor client, which does not retry.**", bundle(r, first))
            self.assertIn(
                "**I-1 — The vendor client retries 429 responses three times.**",
                bundle(r, first).split("## The core")[1],
            )
            for headline in ("Batches stay under 1,000 records.", "The job runs nightly."):
                out = ok(r.run("record", "IDEA-001", session=S1, stdin=f"**I-new1 — {headline}**\n{stated}\n"))
                self.assertEqual(out["review"]["running"], first["check"])

            # Step 2: the check reports the contradiction; recording it numbers it F-1 and
            # prepares the next check, for the two later reports.
            out = record_check(
                r,
                "IDEA-001",
                first["check"],
                "O-5 | contradicts I-1: I-1 says the client retries | invalidate I-1, or change O-5\n",
            )
            self.assertEqual([f["id"] for f in out["recorded"]], ["F-1"])
            self.assertEqual(out["open"], 1)
            settle(r, "IDEA-001", out["review"])
            # Step 3: every prompt shows the open finding.
            self.assertEqual(counts(r, "IDEA-001")["open_findings"], 1)

            # Step 4: F-1 is on O-5, which CN-2 does not depend on (CN-2 is derived from I-1), so
            # it does not block confirming CN-2 ("Gates"); the confirmation waits for a full check,
            # and the refusal names F-1 as not blocking.
            rf = refused(r.run("record", "IDEA-001", "--reconcile", stdin="**confirm CN-2** · Devon", session=S1))
            self.assertEqual(rf["error"], "IDEA-001 needs a full check before a conclusion is confirmed")
            self.assertEqual(
                rf["not_blocking"]["message"],
                "1 open finding does not block confirming CN-2: F-1. It blocks resolving IDEA-001.",
            )
            # Devon wants it settled first anyway: resolving is blocked by it.
            rf = refused(r.run("resolve", "IDEA-001", "--summary", "x", session=S1))
            self.assertIn("IDEA-001 has an open finding: F-1", rf["error"])

            # Step 5: Devon says I-1 is right. O-5 is killed and a corrected option added.
            out = ok(
                r.run(
                    "record",
                    "IDEA-001",
                    "--reconcile",
                    session=S1,
                    stdin=(
                        "**move O-5 → D** · killed · contradicts I-1\n"
                        f"**O-new1 — Rely on the vendor client's three retries, with none of our own.**\n{stated}\n*addresses:* Q-1\n"
                    ),
                )
            )
            self.assertEqual(out["moved"], {"O-5": "D-1"})
            settle(r, "IDEA-001", out["review"])
            out = ok(
                r.run(
                    "findings",
                    "IDEA-001",
                    "--resolve",
                    "F-1",
                    "--how",
                    "O-5 killed; Devon: I-1 holds",
                    "--entry",
                    "O-5",
                    session=S1,
                )
            )
            self.assertEqual((out["status"], out["open"]), ("resolved", 0))
            text = r.read("IDEA-001")
            self.assertIn("| O-5 | D-1 | killed |", text)
            self.assertIn("**D-1 — Rely on the vendor client, which does not retry.**", text)

            # Step 6: the full check before the confirmation, then the confirmation alone.
            rf = refused(r.run("record", "IDEA-001", "--reconcile", stdin="**confirm CN-2** · Devon", session=S1))
            self.assertEqual(rf["error"], "IDEA-001 needs a full check before a conclusion is confirmed")
            full_check(r, "IDEA-001")
            ok(r.run("record", "IDEA-001", "--reconcile", stdin="**confirm CN-2** · Devon", session=S1))
            self.assertIn("*confirmed by:* Devon · 2026-12-15", r.read("IDEA-001").split("**CN-2 —")[1])

    def test_dismissed_finding_is_listed_in_later_bundles(self):
        with temp_repo() as r:
            r.write_raw(
                "IDEA-001",
                make_idea(
                    I=[
                        "I-1 — The vendor client retries 429 responses three times.\n`discovered` · vendor/client.py · 2026-12-13"
                    ]
                ),
            )
            r.adopt_all()
            out = ok(
                r.run(
                    "record",
                    "IDEA-001",
                    session=S1,
                    stdin=(
                        "**O-new1 — Rely on the vendor client, which does not retry.**\n`stated` · Devon · 2026-12-16\n"
                        "*addresses:* IDEA-001\n"
                    ),
                )
            )
            record_check(
                r, "IDEA-001", out["review"]["check"], "O-1 | contradicts I-1 | invalidate I-1, or change O-1\n"
            )
            # Devon says only that the finding is wrong: dismissed with --how alone.
            out = ok(
                r.run(
                    "findings",
                    "IDEA-001",
                    "--resolve",
                    "F-1",
                    "--how",
                    "Devon: I-1 is about the old client",
                    session=S1,
                )
            )
            self.assertEqual(out["status"], "dismissed")
            out = ok(r.run("review-bundle", "IDEA-001", "--full", session=S1))
            self.assertIn(
                "- F-1 · O-1 | contradicts I-1 | dismissed: Devon: I-1 is about the old client",
                bundle(r, out["review"]).split("## Open and dismissed findings")[1],
            )


# ------------------------------------------------------------------ CUJ 12


class Cuj12ResolvedIdeaOverturnedTest(unittest.TestCase):
    def test_take_down_from_another_idea(self):
        with temp_repo(today="2026-12-20") as r:
            r.write_raw(
                "IDEA-003",
                make_idea(
                    id="IDEA-003",
                    title="Handling vendor callbacks",
                    status="resolved",
                    A=["A-2 — The vendor sends each callback at most once."],
                    Qr=["Q-1 — Do callbacks need deduplication?\n*answered by:* CN-1"],
                    CN=[
                        "CN-1 — Process callbacks without deduplication.\n*rests on:* A-2\n*confirmed by:* Devon · 2026-11-20"
                    ],
                    resolution=["2026-11-20 · resolved · Callbacks are processed as they come."],
                ),
            )
            r.write_raw(
                "IDEA-012",
                make_idea(
                    id="IDEA-012",
                    title="Retry policy for the vendor",
                    I=[f"I-{i} — Insight number {i} about the vendor." for i in range(1, 4)],
                    CN=[
                        "CN-1 — Retry in the job.\n*confirmed by:* Devon · 2026-12-13",
                        "CN-2 — Log each retry.\n*confirmed by:* Devon · 2026-12-13",
                        "CN-3 — Acknowledge each callback within 5 seconds.\n`derived` · from I-1 · 2026-12-13",
                    ],
                ),
            )
            r.adopt_all()
            ok(r.run("select", "IDEA-012"))
            resolved_before = r.read("IDEA-003")

            # Step 1: I-4 contradicts A-2 in IDEA-003, recorded as a contradiction Flaw of IDEA-012.
            out = ok(
                r.run(
                    "record",
                    "IDEA-012",
                    session=S1,
                    stdin=(
                        "**I-new1 — The vendor resends a callback it gets no acknowledgement for within 10 seconds.**\n"
                        "`stated` · Devon · 2026-12-20\n"
                        "**FL-new1 — contradiction: I-new1 and A-2 in IDEA-003 cannot both hold**\n"
                        "`reviewed` · Devon · 2026-12-20\n*targets:* I-new1, A-2 in IDEA-003\n"
                    ),
                )
            )
            settle(r, "IDEA-012", out["review"])
            st = ok(r.run("status"))
            self.assertEqual([(i["id"], i["open_flaws"]) for i in st["ideas"]], [("IDEA-012", 1)])
            self.assertEqual(counts(r, "IDEA-012")["open_flaws"], 1)
            self.assertEqual(r.read("IDEA-003"), resolved_before)
            prompt = run_cli(
                ["hook", "prompt"], stdin=json.dumps({"cwd": str(r.root)}), env={"CLAUDE_PLUGIN_DATA": str(r.state)}
            )[1]
            self.assertEqual(
                prompt["systemMessage"],
                "Selected idea: IDEA-012 — Retry policy for the vendor · 1 open Flaw (FL-1 contradiction)",
            )
            self.assertEqual(counts(r, "IDEA-003")["open_flaws"], 0)  # a resolved idea holds none

            # Step 2: resolving IDEA-012 is refused for the open contradiction (release 3: CN-3
            # does not depend on either side, so confirming it is not, OQ1).
            full_check(r, "IDEA-012")
            rf = refused(r.run("resolve", "IDEA-012", "--summary", "x", session=S1))
            self.assertEqual(rf["error"], "IDEA-012 has an open Flaw: FL-1 (contradiction); fix or reject it first")

            # Step 3: Devon says A-2 no longer holds. The take-down writes both files.
            reason = "the vendor resends unacknowledged callbacks since its December release"
            out = ok(
                r.run(
                    "record",
                    "IDEA-012",
                    "--reconcile",
                    session=S1,
                    stdin=(
                        f"**invalidate A-2 in IDEA-003 by I-4** · {reason}\n"
                        "**flaw FL-1 → fixed by A-2 in IDEA-003** · Devon · taken down\n"
                    ),
                )
            )
            self.assertEqual(
                out["taken_down"],
                [
                    {
                        "entry": "A-2 in IDEA-003",
                        "how": "invalidated",
                        "rested_on_by": ["CN-1"],
                        "answers": [],
                        "elsewhere": [],
                    }
                ],
            )
            self.assertEqual(out["review"]["kind"], "quick")
            self.assertIn("CHANGED\n**I-4 —", bundle(r, out["review"]))
            # IDEA-003's record is brought up to date, but no check is prepared for a closed idea.
            self.assertIsNone(json.loads((r.ideas / ".review" / "IDEA-003" / "check.json").read_text())["running"])
            settle(r, "IDEA-012", out["review"])
            new = r.read("IDEA-012")
            self.assertIn("*invalidates:* A-2 in IDEA-003", new)
            self.assertIn("*fixed by:* 2026-12-20 · A-2 in IDEA-003 · Devon · taken down", new)
            old = r.read("IDEA-003")
            self.assertIn(
                "**A-2 — The vendor sends each callback at most once.**\n`stated` · Devon · 2026-12-13\n"
                "*invalidated by:* 2026-12-20 · I-4 in IDEA-012",
                old,
            )
            self.assertIn(f"- 2026-12-20 · invalidated · A-2 by I-4 in IDEA-012 · {reason}", old)
            self.assertIn('updated: "2026-12-20"', old)
            self.assertIn('status: "resolved"', old)
            self.assertEqual(status_of(r, "IDEA-012")["open_flaws"], 0)
            self.assertEqual(r.run("check", "IDEA-012")[0], 0)
            self.assertEqual(r.run("check", "IDEA-003")[0], 0)

            # Step 4: IDEA-003's main conclusion falls; Devon archives it as superseded.
            out = ok(
                r.run(
                    "archive",
                    "IDEA-003",
                    "--status",
                    "superseded",
                    "--by",
                    "IDEA-012",
                    "--reason",
                    "CN-1 rested on A-2, which I-4 in IDEA-012 invalidated",
                    session=S1,
                )
            )
            self.assertTrue((r.ideas / ".archive" / "IDEA-003.md").exists())
            self.assertFalse((r.ideas / "IDEA-003.md").exists())

            # Step 5: the full check of IDEA-012, then the confirmation of CN-3 alone.
            full_check(r, "IDEA-012")
            ok(r.run("record", "IDEA-012", "--reconcile", stdin="**confirm CN-3** · Devon", session=S1))
            self.assertIn("*confirmed by:* Devon · 2026-12-20", r.read("IDEA-012").split("**CN-3 —")[1])
            self.assertEqual(r.run("check")[0], 0)


if __name__ == "__main__":
    unittest.main()
