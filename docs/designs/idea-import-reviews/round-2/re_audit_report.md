# Re-audit of idea-import.md (420d813)

**Verdict: ready after listed fixes.** Every round-2 Blocker and Major is resolved. One new Major needs fixing before Phase 3: how findings from a full check of a staging file are named and recorded. The Minors are small edits.

*   **Reviewer:** Design Critic Goldfish, Mode: REVIEW (re-audit)
*   **Standards:** `feature-spec-standard.md`, `implementation-readiness-standard.md`
*   **Target:** `docs/designs/idea-import.md` at `420d813` (unchanged at HEAD)
*   **Inputs:** every report in `round-2/`, `stage_5_7_resolution.md`, `stage_8_9_resolution.md`, `plugins/idea/`, `tests/`, `idea-grammar.md`, `idea-plugin.md`, `docs/roadmap.md`
*   **Not re-argued:** OQ1–OQ8

| Severity | Count |
|---|---|
| Blocker | 0 |
| Major | 1 |
| Minor | 11 |
| Nit | 7 |

`git diff 5db875c 420d813 -- plugins tests` is empty, as the plan says, so the plan's code references can be checked against the current tree.

## 1. Round-2 Blockers and Majors: verification

Each item below was checked against the text at `420d813`. Where it makes a claim about release 1 code, the code was checked too.

| Report | Item | Status at 420d813 |
|---|---|---|
| ZO | B1 (recorded contradictions) | Resolved. OQ7 is decided and carried through Terms, grammar items 3–4, "Keeping an idea consistent", Gates, the matching table, CUJ 7 steps 7–9, Risks, step 5 (`apply_report` refusal) and the tests in steps 6, 11 and 18. |
| ZO | M1 (archive gated vs not) | Resolved. OQ8; Terms "Resolving an idea"; Gates last bullet; step 16 rewrites SKILL.md line 142 (verified: "Closing is the person's decision; nothing blocks it."). |
| ZO | M2 (no record) | Resolved. Baseline rules are in "When the record is missing or behind", and the `--session` boundary is in "What the writer keeps". |
| ZO | M3 (hooks) | Resolved. "The hooks", steps 10 and 13, tests in steps 11 and 15. |
| ZO | M4 (consistency buried) | Resolved. Phase 2 is its own phase with its own exit test. |
| DC | B1 | Resolved, as ZO B1. |
| DC | M1 (renumbering) | Resolved. Placeholders are the item IDs, `last_used` prevents reuse, and staging-file order is specified. |
| DC | M2 (`replace` kind) | Resolved. `replace` accepts an entry of another kind and returns `replaced`; CUJ 6 step 4 uses it. |
| DC | M3 (refused merge) | Resolved. Merge steps 4–5, "Mergeable", step 12 "Blocked items", CUJ 8. |
| DC | M4 (release 1 ideas unchecked) | Resolved, as ZO M2. |
| DC | M5 (liveness) | Resolved. `check.json`, 30-minute loss, `--incomplete`; `--restart` was dropped (ZO8 Minor 1). |
| DC | M6 (permissions, output form) | Resolved. "Permissions and output", Prototype 2, Risks. |
| DC | M7 (checked twice, decisions lost) | Resolved. "One check per import"; dismissed findings in the bundle and copied at merge. |
| DC | M8 (bundle cost) | Resolved. "Bundle size" (400-line and 60% rules); NFR target of 20%. |
| DC | M9 (gate scope) | Resolved. The Gates table has a "Record consulted" column. |
| ST | M1, M2 | Resolved. Rejections give trade-offs. Every `P"…"` names a real heading of `idea-plugin.md` (verified: Overview, What is shared and what is local, The writer: `bin/idea`, Changes made outside the writer, Hooks, The skill, Fresh-reader check). |
| SF | M1–M10 | Resolved. Claims are calibrated (Goals line 110; "Layers 2 and 3 detect; they do not guarantee"); the normative section is single; Non-Goals and the title say "importing and consistency checking". |
| IC | 1, 2, 3, 5, 6 (Major) | Adopted. IC 3 was later narrowed on purpose by ZO8 M2 (`--entry` optional, dismissals local). This is consistent throughout. |
| CO | 1–11 | Resolved. CUJ 6 now adds up (13 staged, 12 merged). One new CUJ 6 issue is in Minor 2. |
| ZO8 | M1 (target changes invisible to staging check) | Resolved. `check.json` holds `target_digest`; the "Uncovered change" paragraph; merge reordered (refresh at step 4, gates at step 5); CUJ 8 and its closing paragraph agree with merge steps 4–5. |
| ZO8 | M2 (`--entry` mandatory) | Resolved. `--how` alone dismisses; the bundle part "Dismissed findings"; Non-Goals and Alternative H. No leftover "every resolution leaves an entry" text. |
| ZO8 | M3 (`--session` boundary) | Resolved. Stated once (the `--session` paragraph). Goals line 116, Gates first bullet, Limits, step 8 and the step 11 test agree. The deliberate difference from ZO8's suggestion (no record gates without `--session`, even when a record exists) is stated in Limits. |
| IR | M1 (`.gitignore`) | Resolved. `ensure_ignored`; `writing()` unchanged. Verified that `test_store.py:132` asserts `.lock\n` after `open`. |
| IR | M2 (staging parse) | Resolved. Header order, exact title and intro lines, section list, EBNF; `frontmatter.py` and `stagingfile.py` listed. `frontmatter.py:51–80` and `:71` are accurate. |
| IR | M3 / CD M2 (known placeholders) | Resolved. `parse_report(text, known=…)`, skipping the check at `report.py:297–300` (verified). |
| IR | M4 (Effects) | Resolved. Effects value, `how` vocabulary, reverse map, "Same but for numbers". See Minor 4 for warnings. |
| IR | M5 (blocked tracing) | Resolved. `Refused.line` and `.problem`; `Problem.entry` exists (`check.py:9–14`); the loop is bounded. |
| IR | M6 / CD M4 (invariant 10 at staging) | Resolved. `to_report(staging, approver)` with the stand-in `the approver`. |
| IR | M7 / CD M5 (clock) | Resolved. `clock.now()` with `IDEA_NOW`; `clock.py` today has only `today()` (verified). |
| IR | M8 (schemas) | Resolved. Step 7 gives `check.json`, `findings.json`, `counts.json` and the results; "The bundle" gives the layout. |
| IR | M9 (test gaps) | Resolved. Every listed gap now has a bullet in step 11, 15 or 18. |
| CD | B1 (release 1 and new imported kinds) | Resolved, and true. `Provenance.parse` accepts `imported` on any kind (`document.py:246–270`). `report.py:321` checks kinds only in reports. `parse_tail` raises "unknown link or note" (`document.py:235`), so only `also in` is refused. The Risks row and the Rollout NFR now say exactly this. |
| CD | M1 (placeholder order) | Resolved. `Report.placeholders` is set to staging-file order. `apply.py:53–58` numbers in that list's order (verified). The example, staging result and receipt agree (Q-new1 → Q-3 … I-new2 → I-3). |
| CD | M3, M6 | Resolved, as IR M2 and IR M1. |
| CD | M7 (`open_conflicts` definition) | Resolved. `contradicting_pairs` (`document.py:595`) plus incoming links through `store.other_active`. See Minor 9 for one asymmetry. |
| CD | M8 (invalidating an option) | Resolved. CUJ 11 uses `killed`. `grammar.py:20–26` confirms `O → D` is `killed` only. |

Other release 1 claims also hold: `apply.py:18/20/70/216`, `report.py:17/129/227/288–291/317–333/321/346–347`, `document.py:153/668`, `check.py:169–172` and `:193–194`, `status.py:19`, `hooks.py:58`, `digests.py:50/55`, `index.py:48–49`, `store.py:332/453`, `test_record.py:12/242/339`, `test_report.py:80`, `test_grammar.py:76`, `test_hooks.py:46/49/70`, the SKILL.md lines (65, 68, 70–83, 121–134, 142) and `idea-standard.md` lines 36 and 83–102. No release 1 test confirms, moves to `CN` or resolves while a `contradicts` pair stands: the only such links are in `test_check.py:81`, `test_document.py:17/195` and `test_record.py:312`, and none of them confirms. The new contradicted-answer warning does not change `test_check.py`'s expected warnings, because Q-4 there is pruned, not resolved. The one wrong reference is in Nit 1.

## 2. New findings

### Major

#### M1. A full check of a staging file reads final numbers, but its findings must name placeholders, and findings on target entries cannot be recorded or settled

*   **Scope:**
    *   "The bundle", last bullet (line 721: a full bundle of a staging file is "the target as it would read after the merge");
    *   `findings --record` validation (line 664);
    *   `findings --resolve` (line 665: for a staging file, `E` must be staged);
    *   CUJ 6 step 2 (line 175);
    *   step 15, "`review-bundle IMPORT-NNN --full` holds the target as it would read after the merge" (line 1431);
    *   "The full check at the gates".
*   **Problem:** The full bundle of a staging file is `to_report` applied to the target. It shows staged entries under the numbers the merge would give them (I-2, I-3, Q-3) and target entries under their own IDs. The reviewer names what it sees, but `findings --record` on a staging file accepts only:
    *   "an identifier allocated in the file", which a staging file has none of, and which reads ambiguously as the target;
    *   `file`;
    *   a placeholder;
    *   a `C-n`.

    This causes three failures:
    1.  A finding on a staged entry, named I-3, is refused, and with it the whole output. The check is then recorded as incomplete, so a merge that confirms a conclusion can never pass its gate once the full check finds anything. Worse, if the final number happens to be allocated in the target, the line is accepted and attached to the wrong entry.
    2.  CUJ 6 shows findings from a check made full by the 60% rule, yet names them with placeholders (CN-new2, I-new1). That contradicts the bundle layout.
    3.  A full check reads "the whole file". It will raise problems in target entries the import does not touch, such as an old unrecorded contradiction in IDEA-001. Such a finding goes into the staging file's record and blocks the merge. It cannot be resolved with `--entry`, because the settling entry would be in the target, not staged. It can only be dismissed, and a dismissal is then copied into the target's record. This also contradicts the Gates rule that "the target's own findings … do not gate a merge into it".

    An engineer has to invent the naming, the mapping and where target findings go.
*   **Fix:**
    *   Render the staging full bundle with staged entries headed by their placeholders. `to_report` plus the reverse map already give this. Say so in "The bundle" and in step 12.
    *   For a staging file, accept as items placeholders, `C-n`, `file`, and identifiers allocated in the target.
    *   State that a finding whose item is a target entry not touched by any item is recorded in the target's record, not the staging file's. Then it gates the target's own commands, not the merge, as the Gates bullet already says.
    *   Fix CUJ 6 step 2 to match, and add a step 15 test: a full staging check with one finding on a staged entry and one on an untouched target entry.

### Minor

1.  **CUJ 6 steps 4–5 skip a check that the rules require** (lines 179–180; step 18, line 1500). Step 4 runs three `replace`, one `drop` and two `--resolve` commands. By "One pattern" step 2, only the first `replace` prepares a check; the other two return `{"running": N}`. When that check is recorded, `findings --record` returns a second check covering the remaining replacements. So "the check of step 4 is one … nothing is uncovered" is wrong. The person waits for two checks, and whether the second is `full` depends on the 60% rule. Step 18's assertion "the checks after steps 1 and 4 are full; the merge needs no separate `review-bundle --full`" is then underdetermined. *Fix:* rewrite step 5 to wait for both checks (or use one `record`-style batch), and make step 18 assert on the last check before the merge.
2.  **A merge refusal does not say what kind of check it prepares** (merge step 5, line 530; skill step 8, line 821). When a merge that confirms a conclusion is refused for an uncovered change, the result's `review` is quick unless the 60% rule applies. After it runs, the merge is refused again, this time for want of a full check. Skill step 8 says to merge "once the check is done", which loops. *Fix:* the refusal of a merge that confirms prepares a `full` check (`prepare(…, full=True)`). Say so in merge step 5 and test it in step 15.
3.  **`counts.json` cannot hold "lost"** (lines 620, 894, 1238). Whether a running check is lost depends on the time of reading, but `counts.json` is written only at write time. Session start reads "lost" from it (line 894), so it never sees a check that is lost later. *Fix:* store `running` as `{"check", "started"}` in `counts.json` and let the reader compute loss with `clock.now()` and `LOST_AFTER`, or read `check.json`.
4.  **Effects warnings are all of the target's warnings, but conflicts are only the new ones** (lines 471, 1353–1354). `Result.warnings` is every warning of the result (`apply.py:308`). Effects therefore lists warnings the target already had, and the summary presents them as the import's effects ("needs your decision … a warning"). The mismatch also has a second effect: an unrelated target change that adds a warning makes "Same but for numbers" false, which forces a re-approval. *Fix:* "warnings the result has that the target did not", as for conflicts. Apply the same rule to the receipt, or say that the receipt keeps `record`'s meaning.
5.  **"Mergeable" does not say blocked compared to what** (line 476). "Refused … if afterwards an item is blocked that was not blocked before." If "before" means the Effects stored in the file, computed against an older target, then after any target change every adding command is refused, and only `drop` works until a merge refreshes the file. If it means before this command against the current target, it costs two Effects computations. *Fix:* state the comparison (the second reading matches the stated intent).
6.  **`discard` may refuse the very file it is the remedy for** (line 496; step 12, line 1364: "takes the lock, checks for an outside change, and deletes"). The outside-change hint says to discard and stage again, and `adopt IMPORT-NNN` is refused. If `discard` refuses on an outside change, the file can only be deleted by hand. *Fix:* `discard` deletes a staging file changed outside the writer, and test it in step 15.
7.  **A staging file with no record becomes a baseline** (line 633). Only a staging file created with `--session` starts with an empty `checked.md`. One created without `--session` and later merged with it gets a baseline under the general rule. Its whole content then counts as covered, and the carry-over gives the target a `baseline` that never read the import. *Fix:* a missing staging-file record always starts empty.
8.  **The "accepted contradiction" path records the wrong pair** ("What the agent does with findings", line 752). For a finding "O-5 contradicts I-1" that the person accepts, the agent records a new `stated` insight with `contradicts` links to "the entries it concerns". That creates open conflicts between the insight and O-5 and between the insight and I-1, not between O-5 and I-1. The O-5/I-1 contradiction stays unrecorded, so the definition of consistent (line 560) is not met. The gates then name the bookkeeping insight, and invalidating it clears the count while the real pair stays unlinked. *Fix:* record `**link O-5** · contradicts · I-1`, with an optional `stated` insight for the reason, and resolve with `--entry O-5`.
9.  **Cross-idea conflicts with archived ideas are asymmetric** (step 4, lines 1141–1143; line 561). Incoming links count only from active ideas. Outgoing links go through `contradicting_pairs`, which does not check the other idea's status (`document.py:595–611`), so a link from IDEA-001 into an archived IDEA-002 still blocks IDEA-001. Whether this holds depends on which side wrote the link. *Fix:* apply the same rule to both directions, or state the asymmetry and its reason.
10. **The prompt notice can show a stale conflict count while its digest matches** (line 902). `counts.json` is keyed to the selected idea's own digest. A pull that changes another idea's `contradicts` link into it leaves that digest unchanged, so the notice keeps the old count until the next write with `--session` (ZO8 Minor 3, partly open). The same staleness affects the pulled-change rule's reliance on `counts.json`'s `uncovered` flag (line 634) after a write without `--session`. *Fix:* state the limit next to "counts made stale … are left out", or have session start rewrite conflict counts.
11. **Two statements of the reviewer's "already settled" rule differ, and the passage forms are not defined.**
    *   "The reviewer" (line 745) says a finding "that a live **entry** in the bundle already settles". The standard's section (line 853) says "a live **insight**", and omits "Dismissed findings", which step 17 adds. Use one wording.
    *   Part 4 of the bundle (line 675) says how to find a line range, a heading or a timestamp, but not how the writer tells which form a free-text passage is. Line ranges have no written form ("lines 10–20"? "L10–20"?). Give the three forms and the rule that decides between them.

### Nits

1.  Step 7 (line 1221) says "`writing()` (`store.py:98`)". `def writing` is on line 97 and the decorator is on 96. The stage 9 nit this fixed was itself off by one.
2.  The bundle example (line 689) shows O-5 as `stated` · Devon, but CUJ 11 (line 240) says O-5 is derived from a remark.
3.  "G§13 goes after G§12, before the grammar's `## Example` section" (line 316). In `idea-grammar.md`, "## Choices made in this grammar" and "## Limits" come between them. Say "directly after G§12".
4.  `same_but_for_numbers` compares a recomputed value (blocked messages set) with a parsed one (messages null, line 1125). Say that blocked items compare by `item` only.
5.  Step 15 tests that `merge` refuses a staging file changed outside the writer, but the nine merge steps never check it. Step 1's digest comparison would refuse first, with a different message. Add the check, or reword the test.
6.  `store.other_active` iterates `index.idea_files` (line 1162), which includes `.archive/` (`index.py:15–26`). Say that it filters by header status.
7.  CUJ 7 step 2 says I-new2 "adds an open conflict with CN-1" while C-3 is still staged. With C-3 the conflict, followed forward, is with the demoted option, so Effects would name that option.

## 3. Readiness

*   **Feature spec standard:** met.
    *   Problem, goals and non-goals, architecture, eight alternatives with trade-offs (none rests on a bare attribution), and risks with detection.
    *   OQ1–OQ8 are decided and traced to plan steps ("Decisions carried").
*   **Implementation readiness standard:** met apart from Major 1.
    *   The file boundary is complete, and was checked against the tree: every touched module, test file, fixture and release document is listed.
    *   Each phase has an exit test.
    *   Schemas, bundle layout, EBNF, the Effects value, the blocked-item rule and the `--session` boundary leave no design choice open.
*   **What an engineer would still have to guess:**
    *   how full-check findings on a staging file are named and where target findings go (M1);
    *   the kind of check a refused confirming merge prepares (Minor 2);
    *   the "before" in "Mergeable" (Minor 5);
    *   the passage forms (Minor 11).

    The rest are corrections to text that is already specific.

With M1 fixed, the plan can be built without guessing.
