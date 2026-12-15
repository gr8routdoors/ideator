# Stage 7: style review of idea-import.md (ec605bb, lines 1–721)

*   **Reviewer:** Style Goldfish (EGM), Mode: REVIEW
*   **Target:** `docs/designs/idea-import.md` at commit `ec605bb`, lines 1–721 (the working tree matches the commit)
*   **Standard:** none supplied; audited against the persona's vectors (hyperbole, jargon, filler, subjective judgments, synonym redundancy, defensive caveats and uncalibrated claims)

## Summary

| Severity | Count |
|---|---|
| Blocker | 0 |
| Major | 10 |
| Nit | 14 |
| **Total** | **24** |

| Vector | Count |
|---|---|
| Uncalibrated claims (CALIBRATE) | 10 |
| Defensive caveats, stale hedges (DROP) | 2 |
| Terminology drift and inconsistency | 4 |
| Redundancy | 3 |
| Wordiness, filler, vague wording | 4 |
| Formatting and notation | 1 |

The prose is mostly dry and direct. There is no marketing language. Most of the problems are claims written as absolutes ("never", "nobody waits", "always", "only importing") that later sections of the same document narrow. The consistency model is restated in seven places, and the restatements have drifted apart. The gate list is the clearest case.

---

## Major findings

### M1. "Nobody waits" and "the person never waits for the quick check" overstate what the document specifies (CALIBRATE)

*   **Affected scope:** line 23 ("in the background, so nobody waits"); line 101 ("The person never waits for the quick check; they wait only for the full check, before confirming a conclusion or closing"); line 129; line 695 ("the person never waits for it").
*   **Style rationale:** Other passages describe waits. Line 490: "If a quick check is still running at that moment, the agent waits for it too." Line 546 merges only "once the background check is done". Line 440 refuses a merge, a confirmation or a resolve while "a change that no check has covered yet" exists. So at every gate the person can wait for a running quick check. Line 101 also leaves out the full-check wait before merging a staging file that holds a conclusion (lines 490 and 530). Calibrate: "The person does not wait for the quick check while discussing. At a gate (merge, confirming a conclusion, resolve) the agent waits for any running check, and runs the full check where the gate requires it."

### M2. "An idea never becomes inconsistent unnoticed" and "Three layers enforce them" claim more than an LLM review can deliver (CALIBRATE)

*   **Affected scope:** line 100 (Goal heading), line 423 ("Three layers enforce them"), line 129 ("an absolute requirement").
*   **Style rationale:** Line 482 says: "A contradiction with an entry that is neither linked to the change nor in the core can be missed." The full check runs only on request and at gates (line 429). So an unlinked contradiction can stay unnoticed until the next full check. Layers 2 and 3 *detect*. Only layer 1 *enforces*, and line 431 says layer 1 "cannot see a contradiction in meaning". Calibrate the goal to what is specified, for example: "Every change is reviewed for contradictions in the background, and a full review runs before any conclusion is confirmed or an idea is resolved." Replace "enforce" with "check" in line 423. Keeping "absolute requirement" as Devon's stated requirement is fine, as long as the design does not claim it is guaranteed.

### M3. "Closing" is gated in the Overview, but `archive` is explicitly not gated (terminology)

*   **Affected scope:** line 23 ("closing an idea are refused while any is open"), line 35 ("refuses to merge, confirm a conclusion or close"), line 100 ("or be closed"), line 633 ("close refused"), versus line 232 ("merge, confirm and resolve refused") and line 440 ("`resolve`. … Archiving is not gated").
*   **Style rationale:** In release 1 (`idea-plugin.md`, Terms), "close" covers both `resolve` and `archive`. So the Overview, Goals and Risks claim a gate on archiving that line 440 rules out. Use "resolve" (or "resolving an idea") everywhere the gate is described. The same lists also leave out the second gate condition, "a change that no check has covered yet" (line 440). Name it once in the Overview, or point to "Gates".

### M4. "Nothing reaches an idea until the person approves it" is contradicted by the document's own Limits paragraph (CALIBRATE)

*   **Affected scope:** line 25 (bold sentence), line 90 ("Nothing reaches an idea except by merging a staging file"), versus line 419 ("A report that labels imported claims `stated` or `discovered` avoids staging") and line 628.
*   **Style rationale:** The writer cannot verify approval (line 419). It refuses only reports that are *labelled* `imported`. The absolute claim belongs to the writer's mechanism, not to the outcome. Calibrate: "The writer merges only a staging file, and only with `--approved-by` and the digest last shown. The skill merges only after the person's approval." Leave the bypass caveat in Limits, where it is now.

### M5. Non-Goals says "release 2 is about importing only", but it also adds consistency checking for every change (CALIBRATE)

*   **Affected scope:** line 117; also the title (line 1) and line 29.
*   **Style rationale:** Lines 23, 35 and 421–490 add a check that runs "after every change, imports included", with writer gates on confirm and resolve that are unrelated to imports. "Importing only" is no longer accurate as the reason for deferring the idea-file reviewer. Calibrate: "release 2 covers importing and consistency checking". Consider adding "and consistency checking" to the title, so that a reader who skims the title does not miss half the scope.

### M6. "Two deliberate changes" undercounts how release 1 commands change (CALIBRATE)

*   **Affected scope:** line 104 (Goals, "Release 1 files stay valid").
*   **Style rationale:** The document changes more than the two listed (`record` refusing imported claims, and the new `idea check` warning). It also says:
    *   `confirm` (directive or move to `CN`) and `resolve` are refused while a finding is open or a change is unchecked (line 440);
    *   `idea check` also checks staging files and warns on a closed target (line 603);
    *   `status` gains `imports` (line 382);
    *   the session-start line gains new counts (line 607).

    The gates in particular change the meaning of existing commands. List them, or reword the sentence to "with these changes:", followed by the full list.

### M7. Stale conditional on OQ2 (DROP)

*   **Affected scope:** line 31: "If OQ2 is accepted, a new `also in` note records …".
*   **Style rationale:** OQ2 is decided (line 125: "Decided: yes"), and line 246 says "all eight items, as decided". The conditional makes a reader wonder whether the `also in` note ships. Drop "If OQ2 is accepted,". The same applies to the "(OQ2)" tags used as if they marked a pending option (lines 85, 227, 252, 260, 268, 270). Keep them only as cross-references.

### M8. CUJ 6 contradicts the skill's rule for staging files that hold a conclusion, and its entry count does not add up (CALIBRATE)

*   **Affected scope:** lines 140–159 (CUJ 6), versus line 530 (step 5a) and line 490.
*   **Style rationale:**
    *   In step 1 the staging file holds a conclusion, and the agent starts "the quick consistency check … in the background". Step 5a says: "If the staging file holds a conclusion, it uses `--full` and the full check instead", and line 490 says the agent waits for it. The CUJ is the reader's worked example, so it must match the rule. Otherwise state that the rule applies only at merge time.
    *   Step 1 lists 3 R + 2 O + 4 Q + 1 RK + 1 CN = 11 entries. Step 2 mentions an insight that step 1 does not list. Step 3 drops Q-4. Step 6 then says "ten entries created". 11 (or 12 with the insight) − 1 = 10 or 11, and which one depends on the missing insight. List the insight in step 1, and make the receipt count follow from the list.

### M9. Garbled cross-reference notation in the header (formatting)

*   **Affected scope:** line 7: `"P"…"" is a section of idea-plugin.md`.
*   **Style rationale:** The definition is unreadable as written (an empty quoted pair after an ellipsis). The notation is used at lines 415, 482, 617 and 666 (`P"Recording a report"`, `P"Skill"`, `P"Data"`, `P"Overview"`), and `P2` at lines 486 and 695 means something else (a phase). Write it as: "`P"<heading>"` names a section of `idea-plugin.md` by its heading". Spell out "Phase 2 of `idea-plugin.md`" where `P2` is meant. The cited section names should match real headings: `idea-plugin.md` has no "Skill", "Data" or "Recording a report" heading. Its headings are "The skill" and "What is shared and what is local", and "Recording a report" is not a heading there.

### M10. The consistency model is restated in seven places, and the restatements have drifted (redundancy)

*   **Affected scope:** Overview line 23; "six parts" line 35; Goals lines 100–101; OQ6 line 129; "Keeping an idea consistent" lines 421–490; Risks lines 633–638; NFR line 695.
*   **Style rationale:** Each restatement lists the gates, the core or the waits slightly differently:
    *   gates: close / resolve / "merge, confirm and resolve";
    *   core: "requirements, conclusions" (line 129) versus "every standing requirement, every standing conclusion" (lines 70, 469);
    *   full-check triggers: line 429 leaves out the merge of a staging file with a conclusion, which line 490 includes.

    M1 and M3 come from this drift. Keep the normative statement in "Keeping an idea consistent". Cut OQ6's body to the decision and the rejected options, and make the Overview and Goals one sentence each that points to it.

---

## Nits

### N1. Hyperbole in the motivation (CALIBRATE)
Line 23: "an idea with a logical flaw in it is useless for architecture work." "Useless" is an absolute. Attribute it or narrow it: "an idea with contradicting entries cannot be relied on for architecture work." Line 633 ("can no longer be trusted") has the same problem.

### N2. Unmeasured durations and costs stated as fact (CALIBRATE)
*   Line 129 and line 435: "tens of seconds of waiting per change". No measurement is cited, and Phase 0 is where cost is measured. Use "a wait per change (measured in Phase 0)", or cite the measurement.
*   Line 442: "so it costs little extra time". Unsupported.
*   Line 636: "a bundle much smaller than the idea". The core holds every standing requirement and conclusion and every live insight, so for an idea made mostly of those, the bundle approaches the idea's size. Use "a bundle limited to the change, its neighbours and the core".

### N3. Subjective framing in the layer table (DROP)
Line 429: "at moments that are rare and matter most". Replace it with the facts: "once per confirmation, merge with a conclusion, or resolve".

### N4. Unverified prevalence claim (CALIBRATE)
Line 76: "takes long enough that it is rarely done". Attribute it to Devon or to the brief, or soften it to "is often skipped".

### N5. Filler in parentheticals
*   Line 427: "(G§11: invariants 1, 4 and the others)". Write "(all G§11 invariants)".
*   Line 246: "as decided". Redundant after the Open Questions section; drop it.

### N6. Terminology for the checks varies
"Quick consistency check", "quick check", "background check", "consistency check", "full fresh-reader check", "full check" and "fresh-reader check" are all used. Terms (line 67) defines only the quick check. Add "Full check" to Terms, and use one short form for each check. "Background check" also has an unrelated everyday meaning; avoid it (lines 158, 218, 545, 546, 634).

### N7. "Core" loses its qualifiers in OQ6
Line 129: "the problem, requirements, conclusions and every live insight". Terms (line 70) and line 469 say "standing". Use the defined term "the idea's core" and do not re-enumerate it.

### N8. Ambiguous pronoun in OQ5
Line 128: "because it records each entry's provenance at a finer grain". "It" could refer to the passage, the speaker name or `stated`. Rewrite as "because naming the speaker records provenance at the same grain as `stated`".

### N9. Ambiguous step reference
Line 698: "change with OQ1 (step 6)". The document has several numbered "step 6" items (CUJ steps, skill step 6, grammar change item 6). Name it: "(grammar change 1)" or "(Phase N, step 6)". Also, `test_record.py:339` is the `def` line of `test_imported_only_insight_or_assumption`. Citing the test name is more durable than a line number.

### N10. Detached list item in skill step 6
Lines 536–537: the "check's findings" bullet is separated from the list above it by a blank line, so it renders as a second list. Join it to the list. Step "5a" (line 530) uses an irregular sub-number inside an ordered list. Make it a paragraph of step 5, or renumber the steps.

### N11. Informal attribution
Lines 652 and 682: "Devon's call". Use "Decided by Devon (2026-12-15)", as line 690 does.

### N12. Vague future reference
Line 690: "borrowing from Devon's existing work in this area". No reader can act on it. Name the work or drop the clause. Line 652: "its format moves toward editing ideas in release 3" is vague too. Line 715 already says it better ("a step toward editing ideas in the same way").

### N13. Duplicated review-status caveat
Line 4 (Status) and line 707 both say that the staging design has not been reviewed by EGM. Keep it in Status, and make line 707 only point to the reports. When round 2 completes, both lines need to change, so stating it once reduces upkeep.

### N14. "Open Questions" heading with no open questions
Line 122: all six questions are decided, and "revised OQ1 and OQ3 the same day" is history that no reader decision depends on (DROP). Consider renaming the section "Decisions", or say "None open; decisions follow."

---

## Checked and kept (no finding)

*   Line 369 ("Always mergeable"): the heading's absolute is narrowed in the paragraph's last sentence ("against the target as it was when the effects were computed"). KEEP.
*   Line 419 (Limits): states the guards' scope accurately ("guard against accidents, not against an agent acting in bad faith"). KEEP.
*   Line 482: discloses that the quick check can miss contradictions outside the bundle. KEEP. It is the evidence behind M2.
*   Line 601: "a `contradicts` link written in a third idea is not seen". The limit is stated precisely. KEEP.
*   Line 696: the performance number is labelled "a target, measured in Phase 2". KEEP.
*   Line 698: the cited tests exist and assert the old rule (`tests/test_record.py:339` `test_imported_only_insight_or_assumption`; `tests/test_report.py:80` "never as a conclusion"). KEEP, apart from N9.
