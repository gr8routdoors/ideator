# Style Goldfish review: idea-import.md, Detailed Implementation Plan (lines 524–710)

Mode: REVIEW. No external style standard; persona audit vectors only.
Severity key: 🔴 Blocker, 🟡 Major, 🟢 Nit.

Overall: the section is terse and mostly free of hyperbole, buzzwords and filler. No blockers. Findings are about claims that do not match their evidence elsewhere in the document, ambiguous references, and criteria that cannot be checked.

---

## 🟡 1. Phase 2, item 11 (Performance test): the prompt-hook budget contradicts the NFR

> "the prompt hook still under 200 ms."

The Non-Functional Requirements (line 500) say: "The prompt hook's approval check adds under 10 ms." The plan tests a 200 ms total. "Still" assumes the reader knows a release 1 baseline that this section does not state. The NFR's 1-second preview target also names the machine ("the development container used for release 1's timing tests"), and the plan drops that condition. Action: CALIBRATE.

**Rewrite:** "**Performance** (`IDEA_PERF=1`), on the release 1 timing container: `preview` of a 50-entry report on a 1,000-line idea finishes in under 1 second; the approval check adds under 10 ms to the prompt hook, which stays under release 1's 200 ms budget."

## 🟡 2. Phase 1, item 4: "step 4" is ambiguous

> "Apply `cite` in step 4: a standing entry, after following placeholders …"

Elsewhere in the document "step 4" means the skill's matching step (line 97, "(step 4)"). Here it means step 4 of the writer's eight steps in G§10. A new reader cannot tell which one.

**Rewrite:** "Apply `cite` in G§10 step 4: …"

## 🟡 3. Phase 2, item 11: "with the right cause" names no causes

> "**Token mismatch refused, with the right cause, after:**"

"The right cause" is subjective and cannot be checked. The causes are listed in "`--expect TOKEN` on `record`". Name them, or say the test asserts the message defined there.

**Rewrite:** "**Token mismatch refused, and the message names the cause defined under "`--expect TOKEN` on `record`", after:**"

## 🟡 4. Phase 0, P1: the record items and the stated purpose cannot be measured

> "how long the report is, and whether it stays within context."
> "This calibrates the skill's guidance and the review's page size."

"Stays within context" has no measure (tokens used? whether compaction happened?). "Calibrates" does not say which decision the result drives or what threshold changes it. Without that, P1 produces data with no reader decision. Action: CALIBRATE.

**Rewrite:** "Record: the number of claims found and each item left out; the kind chosen for each claim; the report's length in lines and the session's context use in tokens. Use the results to set the review's page size (currently about 20 items, step 7) and to correct the skill's matching table where the agent chose the wrong kind."

## 🟡 5. Phase 0, P2: the fallback misstates OQ4's alternative 1

> "the design falls back to OQ4's alternative 1 (the skill asks; the writer checks only that the approved token was previewed)"

OQ4 (line 113) says alternative 1 checks "only that a preview was made". "The approved token" implies a recorded approval, which is what the fallback lacks. A claim about another section must match it.

**Rewrite:** "… falls back to OQ4's alternative 1 (the skill asks the person; the writer checks only that a preview with that token was made) …"

## 🟢 6. Phase 1, item 1: "as Devon decides" is ambiguous

> "Apply "Changes to the grammar" items 1–8 as Devon decides OQ1 and OQ2."

"As" can mean "when" or "according to". The text does not say what happens if Devon chooses an alternative.

**Rewrite:** "Apply "Changes to the grammar" items 1–8 according to Devon's decisions on OQ1 and OQ2. If he chooses an alternative, revise those items before Phase 1 starts."

## 🟢 7. Phase 0, closing line and P2: duplicated instruction, unclear "here"

> "If the hook cannot see the typed text, … and this document is corrected."
> "Record the results in a "Phase 0 results" section here, and correct this design where they differ."

The second sentence repeats the first's "correct the document". "Here" could mean this phase or this file. The passive "is corrected" names no actor.

**Rewrite:** Drop ", and this document is corrected" from P2. Final line: "Add a "Phase 0 results" section after this phase, and correct the design where the results differ."

## 🟢 8. Phase 4: "Record the results here"; "the release's specs and reviews"

> "Record the results here. Then copy the release's specs and reviews into `docs/spec-history/v0.2.0/`"

"Here" has no location. "The release's specs and reviews" does not list files.

**Rewrite:** "Add the results to a "Phase 4 results" section after this phase. Then copy `docs/designs/idea-import.md`, `docs/designs/idea-grammar.md` and `docs/designs/idea-import-reviews/` into `docs/spec-history/v0.2.0/`, and tag `v0.2.0`." (Adjust the list to the actual files.)

## 🟢 9. Phase 4: "never" overstates what one manual run per CUJ shows

> "the agent never applies before the person's phrase;"

Five manual runs can show that the agent did not apply early in those runs, not that it never does. Action: CALIBRATE.

**Rewrite:** "in each run, the agent applies only after the person types the phrase;"

## 🟢 10. Phase 1, item 2: bullets have no verbs

> "The `cite` directive in the directive table, not in `RECONCILING`."

Items 3, 4 and 7 use imperative verbs ("parse", "Apply", "Factor"). Item 2 lists nouns, so the reader has to guess the change.

**Rewrite:** "Add `IMPORTED_KINDS = {…}` for the report parser." / "Allow `NOTES["also in"]` on every kind, as a cumulative note." / "Add `cite` to the directive table, not to `RECONCILING`."

## 🟢 11. Phase 1, item 3: `Report.imports()` is listed as a parser behavior

> "`report.py`, `parse_report`: … `Report.imports()` is true when …"

This is a new method, not a parsing rule. Put it in its own bullet with a verb.

**Rewrite:** Add a sibling bullet: "`report.py`: add `Report.imports()`, true when any new entry is imported or any directive is a `cite`."

## 🟢 12. Phase 1, item 4: "and set-aside entries" reads as "written"

> "`Result` records every note and link written, and set-aside entries, so `preview` can list them."

As written, "written" seems to apply to set-aside entries as well.

**Rewrite:** "`Result` records every note and link written and every entry set aside, so `preview` can list them."

## 🟢 13. Phase 2, item 7: "without the save" is redundant

> "`preview` is `_compute` without the save"

`_compute` does not save, so "without the save" adds nothing.

**Rewrite:** "`preview` calls `_compute` and writes only the preview files; `record` calls `_compute` and saves; `open --report` …"

## 🟢 14. Phase 2, item 7: "the `.json`" has no name

> "the `.json` records token, date and idea."

The reader does not know the file's name.

**Rewrite:** "`<key>/preview.json` records the token, the date and the idea identifier." (Use the real file name.)

## 🟢 15. Phase 2, item 11: heading repeats its own body; "Housekeeping" holds a refusal test

> "**Preview has no side effects in the ideas folder:** `preview` writes nothing there"
> "**Housekeeping:** … an outside change refuses `preview` as it refuses `record`."

The first heading says the same thing as its body. An outside-change refusal is a correctness test, not housekeeping.

**Rewrite:** "**No writes to the ideas folder:** directory listing and digests unchanged after `preview`." Move the outside-change test to "**Token mismatch / refusals**", or rename the group "Preview files and refusals".

## 🟢 16. Phase 2 exit test: "CUJ 8 passes as a test" names no test

> "**Exit test:** the full suite passes; CUJ 8 passes as a test."

Item 11 lists no CUJ 8 test or file, so the reader cannot find the test.

**Rewrite:** "… CUJ 8 passes as `tests/test_preview.py` (the "a report recorded in between" case)." Or add the CUJ 8 test to item 11.

## 🟢 17. Phase 1, item 6 heading: "(Modify/Create)" does not say which files are created

> "#### 6. Tests (Modify/Create): `tests/test_grammar.py`, `tests/test_report.py`, `tests/test_record.py`, `tests/test_check.py`"

Item 11 separates Create and Modify, and this heading does not.

**Rewrite:** "Tests (Modify): …", or split it as item 11 does.

## 🟢 18. Verification Plan: "the current Python 3" is not fixed

> "on Python 3.9 and on the current Python 3."

The meaning of "current" changes over time, so the check cannot be repeated.

**Rewrite:** "on Python 3.9 and Python 3.13" (or whichever version the container ships, named).
