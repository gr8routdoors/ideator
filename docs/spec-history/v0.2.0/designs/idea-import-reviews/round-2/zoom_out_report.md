# Stage 5: zoom-out review of idea-import.md (ec605bb)

*   **Reviewer:** Skeptical Architect (zoom-out goldfish), Mode: REVIEW
*   **Standard:** `.claude/skills/egm/resources/document_standards/zoom-out-standard.md`
*   **Target:** `docs/designs/idea-import.md`, whole file, commit ec605bb (the staging-file design)
*   **Baseline read:** `idea-import-brief.md`, `idea-plugin.md`, `idea-grammar.md`, `docs/roadmap.md`, `plugins/idea/` (release 1 code: `store.py`, `apply.py`, `hooks.py`, `index.py`, `status.py`, `bin/idea`, `SKILL.md`) and `tests/`
*   **Not re-argued:** OQ1–OQ6 as Devon decided them. The findings below are about where the design does not carry them out, or contradicts itself.

## Context sufficiency (§0)

Passes. The Overview, "Background: release 1 in brief", Terms and The Problem are enough for a reader new to the project to see what release 2 is for and why: the reasoning in transcripts and wiki pages is lost or drifts, and bulk input needs review before it lands in an append-only file. The consistency requirement (OQ6) is motivated as well.

## Overall verdict

At the architectural level the staging design is simpler than the preview-and-token design it replaces. It needs one file in idea format and a small set of writer commands. It reuses the parser, renderer, `apply_report`, the lock, the digest mechanism and the pre-tool guard. Those reuse claims check out against the code: `writing()` in `store.py:97` already manages `.gitignore`; `pre_tool` in `hooks.py:139` denies edits anywhere under the ideas folder, `.imports/` and `.review/` included; and `index.idea_files` in `index.py:15` matches `IDEA-NNN.md` only, so `.imports/` will not be listed as ideas. The split between the writer (mechanics) and the agent (judgment) stays clean.

The weak points are in the consistency subsystem (OQ6). It is spread across about seven restatements in the document, and they disagree:

*   what counts as a contradiction;
*   which commands are gated;
*   what a file with no review record means;
*   what the hooks show.

The plan also leaves parts of it out. One Blocker, four Majors, eight Minors and seven Nits.

## Findings

### Blocker 1: The design never says whether a recorded `contradicts` link counts as an inconsistency, so the merge gate and the reviewer's instructions cannot be written

*   **Scope:** Overview (lines 23, 100); "Keeping an idea consistent" (lines 423, 476–480); the matching table in step 4 (lines 520–521); CUJ 7 (steps 2, 6, 7); Risks (line 639).
*   **Discrepancy:** Line 423 states the absolute requirement that "no two entries contradict each other", and Goal line 100 that "an idea never becomes inconsistent unnoticed". But importing is designed to record contradictions:
    *   The matching table stages "a new imported entry that `contradicts` it" whenever a source conflicts with an entry.
    *   CUJ 7 ends with I-3 `contradicts` the confirmed CN-1, both standing, after Devon drops C-3. Only an `idea check` warning shows it (step 7), and the Risks row "Contradictions stay unresolved" accepts that.

    The reviewer is told to report "a NEW or CHANGED entry that cannot hold together with another entry in the bundle" (line 477). I-3 against CN-1 is exactly that. So either:

    *   the quick check raises a finding on every import that records a conflict, and that finding blocks the merge (line 440) until it is "resolved", which CUJ 7 never shows; or
    *   the reviewer must skip contradictions already recorded with a link, which nothing says. CUJ 7 step 2's "finds no further contradiction" quietly assumes this.

    The person, the implementer of the gate, and the author of the standard's "Quick consistency check" section will each read the requirement differently. This is the heart of OQ6, not a detail.
*   **Recommended fix:** Define "consistent" once, in "Keeping an idea consistent", in terms of the grammar. For example: a contradiction is acceptable when it is recorded, meaning a `contradicts` link exists and there is an open question about it, or the move that settles it. A finding is a contradiction with no such record. Then:
    *   have the reviewer's instructions and the standard say that recorded contradictions are not findings;
    *   bring CUJ 7 steps 2 and 7 in line with that rule;
    *   restate Goal line 100 and line 423 in those terms.

    If Devon instead wants every recorded contradiction to block a merge until it is settled, CUJ 7 and the matching table must show how that is resolved. Either way, this needs Devon's word, because it defines his absolute requirement.

### Major 1: Archiving is ungated, but OQ6, the Overview, Goals and Risks all say closing is refused while a finding is open

*   **Scope:** OQ6 (line 129); Overview (lines 23, 35); Goals (line 100); Gates (line 440); Who implements (line 597); Risks (line 633); tests in step 10 (line 892).
*   **Discrepancy:** In release 1, "closing" means both `resolve` and `archive`: `bin/idea` describes `archive` as "close as abandoned or superseded", and `SKILL.md`'s "Closing and restoring" covers both. OQ6, as Devon decided it, says closing is refused while any finding is open. The Gates paragraph gates only `resolve` and says "Archiving is not gated: an abandoned idea need not be consistent". The tests assert that `archive` is not refused. The exemption is sensible for `abandoned`. It is less clearly right for `archive --status superseded --by IDEA-MMM`, where a reader is pointed to the newer idea and the older one stays a record. Either way, it narrows a decision without saying so.
*   **Recommended fix:** Make the text say "resolving" wherever it now says "closing" for the gate (OQ6's summary in the Overview, Goals, Risks), with the archive exemption written there as a deliberate reading of OQ6. Also get Devon's word on the exemption, including `superseded`. Step 11 must also rewrite SKILL.md line 142, "Closing is the person's decision; nothing blocks it", which the plan does not mention.

### Major 2: Files with no review record (every release 1 idea, every new idea) are not defined, and the "unchecked changes" gate breaks release 1's tests and the compatibility goal

*   **Scope:** Gates (line 440); "What the writer keeps" (line 449); Goals (line 104); Non-Functional Requirements, Compatibility (line 698); Phase 2 step 7 (line 835).
*   **Discrepancy:** A change "no check has covered" is "any difference between `checked.md` and the file". Release 1 ideas, and ideas opened with `idea open` or `fork`, have no `checked.md`. The literal reading is that their whole content is unchecked, so `resolve`, `confirm` and a move to `CN` are refused until a check has run and been recorded.

    Three consequences:

    *   The Compatibility claim that "release 1's tests pass unchanged" except two imported-kind tests is wrong. `tests/test_lifecycle.py:48, 87, 99`, `tests/test_cujs.py:81, 136` and `tests/test_cli.py:25, 62` call `resolve` through the CLI, and the gate would refuse them.
    *   Goal line 104 lists only two deliberate changes to release 1 commands. The gates on `resolve` and on confirming are a third, and they are not listed.
    *   The first bundle for an existing idea would mark every entry NEW, so the quick check becomes a full check, at a cost Phase 0 does not measure.
*   **Recommended fix:**
    *   Define the baseline. When there is no `checked.md`, the next check is a `--full` check. Say whether a file with no record is gated until one has run, or is treated as checked from the moment of upgrade.
    *   Add the gates to Goal line 104's list of deliberate changes.
    *   Correct the Compatibility paragraph, and add a step 10 item for the release 1 tests that resolve or confirm: the test helper records an empty check first, or the tests assert the new refusal.

### Major 3: The plan does not implement "shown on every message" or the session-start findings count that OQ6 requires

*   **Scope:** OQ6 (line 129, "kept open and shown on every message"); line 439; Overview (line 34); "The session-start hook" (lines 605–607); Phase 2 step 8 (lines 837–841); step 10 (line 895); Risks (line 637).
*   **Discrepancy:** Line 439 says the prompt hook shows the open-findings count on every message and session start shows it too. Risks line 637 says session start "lists files with unchecked changes". But:
    *   "The session-start hook" section, the Overview's hooks bullet and step 8 (`hooks.session_start`) add only the staged-imports count.
    *   No step changes `hooks.prompt` at all.
    *   `status` gains only `imports` in step 8, yet step 10 tests "open findings in `status`" and "the prompt notice with open findings".

    The tests in step 10 cover behaviour that no step builds. The prompt hook's 200 ms budget now also has to read `findings.json`, which nobody has considered.
*   **Recommended fix:** Add to "The session-start hook" section (rename it "The hooks") and to step 8:
    *   the prompt notice's findings count;
    *   the session-start count of open findings and of files with unchecked changes;
    *   `status` fields for both.

    Give the summary-line format with these counts, as line 607 does for imports, and keep it within the 2,000-character cap.

### Major 4: The consistency subsystem is a cross-cutting feature buried as bullets inside "Phase 2: Staging and merging"

*   **Scope:** Phase 2 step 7 (lines 834–835); step 10 (lines 885–894, `test_review.py` not in the heading); Non-Goals (line 117).
*   **Discrepancy:** OQ6 brings in:
    *   two new commands (`review-bundle`, `findings`);
    *   a new module (`review.py`);
    *   a new per-checkout record folder (`.review/`);
    *   gates on release 1 commands (`record` with `confirm`, `resolve`);
    *   hook changes;
    *   a skill workflow.

    It applies to every change, not only imports. The plan places it as two bullets under `store.py`, with its tests inside the staging test step, so the staging work and the consistency work cannot be built, tested or reviewed on their own, and Phase 2's exit test covers both at once. Non-Goals line 117 still says "release 2 is about importing only", which this release no longer is.
*   **Recommended fix:** Give consistency checking its own phase, after Phase 1 and before or beside staging, with its own steps (`review.py`, CLI, gates, hooks, `tests/test_review.py`) and its own exit test. Staging then uses it. Reword Non-Goals line 117, for example: "release 2 is importing and keeping ideas consistent; the idea-file reviewer moves to release 3."

### Minor 1: Step 5a and CUJ 6 disagree on which check runs for a staging file that holds a conclusion

*   **Scope:** Step 5a (line 530); "The full check at the gates" (line 490); CUJ 6 steps 1–2 and 5.
*   **Discrepancy:** Step 5a uses `--full` and the full check when the staging file holds a conclusion. CUJ 6's first staging file holds a conclusion, but step 1 starts "the quick consistency check". Line 490 also has the agent wait for the full check before such a merge, while 5a writes the summary as the check runs. Both can be true, but CUJ 6 shows neither.
*   **Recommended fix:** Make CUJ 6 step 1 start the full check, which Devon does not wait for at that point. Or state that 5a's choice is made at merge time: the background check is always the quick one, and the full check runs before merging only if a conclusion is still staged.

### Minor 2: The core for a `new` staging file is undefined

*   **Scope:** The bundle, item 3 (line 469).
*   **Discrepancy:** "For a staging file, the core is its target's." A `new` import has no target.
*   **Recommended fix:** "For `new`, the staging file's own problem and staged requirements, conclusions and insights."

### Minor 3: Refusing a merge on pure renumbering costs a re-approval and a new check, with no gain in safety

*   **Scope:** Numbering (line 357); `merge` step 2 (line 400); CUJ 8.
*   **Discrepancy:** If the target only gains an unrelated entry of the same prefix, the staged numbers shift, and the merge refuses and rewrites the staging file. The rewritten file then differs from `checked.md`, so a new quick check has to finish before the merge gate opens. The person approved claims, not numbers, and the receipt already reports the final IDs.
*   **Recommended fix:** Refuse only when effects other than numbering change (reopens, re-adds, set-asides, warnings, refusals). Renumber silently at merge and report the mapping in the receipt, and do not count renumbering as an unchecked change. CUJ 8 can keep its refusal by having the concurrent change alter an effect.

### Minor 4: Every import is checked twice, and the quick check carries the whole source

*   **Scope:** "One pattern" (line 437); the bundle, item 4 (line 470); P2 (line 742); Risks (line 636).
*   **Discrepancy:** After a merge, the target differs from its own `checked.md`, so the content the staging file's check already covered is checked again on the target. `drop`, which only removes items, also starts a new check. `--source` copies the source whole, so a one-hour transcript goes into every quick check of an import. None of P2's three bundles includes a source, yet the P2 decision rule is meant to bound the check's cost.
*   **Recommended fix:**
    *   On a clean merge, have the writer carry the staging file's check over to the target's `checked.md`, or say why the second check is wanted.
    *   Treat a `drop` as covered by the check that is already running.
    *   Add a bundle with a source to P2, and consider cutting the source to the cited passages with some context around each.

### Minor 5: OQ2 is decided, but conditionals for it remain

*   **Scope:** Line 31 ("If OQ2 is accepted"); Phase 1 step 1 (line 752, "items 2–5 if Devon accepts OQ2"); Decision gate (line 727, "Had Devon declined it…").
*   **Discrepancy:** Line 246 says all eight grammar items are written "as decided". These three passages still treat OQ2 as open.
*   **Recommended fix:** Drop the conditionals and the counterfactual list.

### Minor 6: The gate rule is restated in about seven places, and the restatements have drifted

*   **Scope:** Lines 23, 35, 100, 129, 440, 597, 633 and 892.
*   **Discrepancy:** The places name different sets of gated commands: "merge, confirm, close"; "merge, confirm, resolve"; "with open findings" alone, or "or unchecked changes" as well. Majors 1 and 2 come from this drift.
*   **Recommended fix:** State the gate once, normatively, in "Gates": the commands, the conditions (an open finding, an uncovered change, a file with no record) and the exemptions. Have the other sections refer to it.

### Minor 7: The merge gate does not say which file's findings it checks

*   **Scope:** Gates (line 440); `merge` steps (lines 398–403).
*   **Discrepancy:** "While the idea or staging file has an open finding." For `merge IMPORT-NNN` it is unclear whether open findings or unchecked changes on the target also block the merge. CUJ 8 has the target changing in another session, which leaves unchecked changes on the target exactly when the merge is retried.
*   **Recommended fix:** Say which. The simplest choice is that the staging file's state gates the merge and the target's own gates apply to its own commands. Then add the case to the `test_review.py` list.

### Minor 8: The writer's staging header keeps fields that carry nothing

*   **Scope:** Header (line 353).
*   **Discrepancy:** `status` is always `"staged"`, and nothing reads it. The staging file is also always in `.imports/`, so the field cannot tell anything apart.
*   **Recommended fix:** Drop `status` from `STAGING_HEADER_FIELDS`, or say what it is reserved for. If the reason is release 3's editing of ideas, the Backlog should say so.

### Nit 1: Garbled cross-reference notation

*   **Scope:** Line 7.
*   **Discrepancy:** The notation reads `"P"…""` and cannot be read as written.
*   **Recommended fix:** Write it as `P"<heading>"`.

### Nit 2: CUJ 7's question number does not follow from its Given

*   **Scope:** CUJ 7 (line 178).
*   **Discrepancy:** The Given names Q-1 and Q-2 only, but the receipt lists Q-5 as created.
*   **Recommended fix:** Add Q-3 and Q-4 to the Given, or call the new question Q-3.

### Nit 3: CUJ 7 merges without waiting for the check its own step started

*   **Scope:** CUJ 7, steps 5–6.
*   **Discrepancy:** Step 5's `record IMPORT-002` starts a check, but step 6 merges at once. CUJ 6 step 5 shows the wait.
*   **Recommended fix:** Add "once the new check has finished with no findings" to step 6.

### Nit 4: CUJ 11 has the agent try a confirmation it knows will be refused

*   **Scope:** CUJ 11, step 4.
*   **Discrepancy:** The agent knows F-1 is open, yet it tries the confirmation, and the writer refuses it.
*   **Recommended fix:** Have the agent raise F-1 first. Keep the writer's refusal as the backstop, mentioned in one clause.

### Nit 5: Line and file references in the plan are slightly off

*   **Scope:** Phase 2 steps 7 and 10.
*   **Discrepancy:**
    *   `writing()` is at `store.py:97`, not 96.
    *   `review.py` is listed as a bullet under `store.py`.
    *   `tests/test_review.py` is missing from step 10's heading.
*   **Recommended fix:** Correct the line number, and give `review.py` and `tests/test_review.py` their own entries.

### Nit 6: Step 14's roadmap edits are already in the roadmap

*   **Scope:** Phase 3 step 14 (lines 942–945).
*   **Discrepancy:** `docs/roadmap.md` already lists release 3's revising of a merged import and the EGM reviewer for idea files, the Backlog's auto-approval, and the Backlog's tailored review context. The roadmap's release 2 consistency bullet also omits "before closing".
*   **Recommended fix:** Reduce step 14 to whatever is still missing, such as the "before closing" wording.

### Nit 7: The Status line will be out of date once this round is done

*   **Scope:** Status line (line 4); Additional Resources (line 707).
*   **Discrepancy:** Both say the staging design has not been through EGM. That stops being true after this round.
*   **Recommended fix:** Update both lines when this round's results are written in.

## Not flagged (checked and judged proportionate)

*   **Reuse of release 1's machinery.** The staging file reuses the idea format, the parser, the renderer and `apply_report`, and `_effects` runs "exactly as a merge would". This is the right reuse: one code path for effects and merges, which the "Effects match the merge" tests enforce.
*   **`drop`, `replace`, `record IMPORT`, `discard` as separate commands.** Each maps to one kind of reply from the person, and `replace` keeps IDs the person has already seen, so none of them is redundant.
*   **Writer-built bundles.** OQ6 fixes what the bundle contains. Building it in the writer keeps the mechanics deterministic, and Phase 0's P2 has a rule to revisit its contents if it costs too much.
*   **`.review/` and `.imports/` inside the project, ignored by git.** This is justified: the reviewer can read the bundle without a permission prompt, and the pre-tool guard already covers both folders.
*   **The Detailed Implementation Plan's line-level detail.** It follows release 1's convention for an implementation plan. The architecture sections above it stay at the level of interfaces and data flow; the JSON results and file layouts are interface contracts, not weeds.
*   **Alternatives A–F.** They are recorded and reasoned, and the deferral of source identifiers (Alternative F) is a good YAGNI call.
