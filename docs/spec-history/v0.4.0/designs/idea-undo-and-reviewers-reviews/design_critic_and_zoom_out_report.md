# Review of `idea-undo-and-reviewers.md`: design critic, then zoom-out

Reviewer: subagent, 2026-12-19. Personas: `.claude/skills/egm/agents/design_critic.md` (findings 1–12), then `zoom_out.md` (13–17). "Spec" = `docs/designs/idea-undo-and-reviewers.md`; line numbers are its own unless a file is named. Findings checked against the grammar, `idea-import.md` and the code are marked *verified*.

## Design critic

### 1. Critical: blockers are permanent, so the "ways forward" don't work and undo is rarely possible

**Section:** Blockers rules 2–3 (l.341–343); CUJ 19 step 3 (l.128); OQ2 (l.98).
**What is wrong:** Citations are append-only (G§4: "Links are only ever added, never edited or removed"; G§6: History is never edited). The spec's exception covers only the merge's own lines. So once anything cites an imported entry, the blocker can't be taken back with release 1's commands:
*   "kill O-5" moves O-5 to `D-n` with its tail unchanged (G§5 *move*), so `D-n` still has `meets: R-6`. That is still "any citation… that names an identifier in `allocated`". Restating O-5 with `supersedes` leaves O-5 standing aside, link intact.
*   "answer Q-1 in IDEA-006 some other way" is impossible. Q-1 is resolved, and *answer* needs an open question (G§5 Preconditions). Even a second answer would leave the first `answered by I-8 in IDEA-004` line, which still cites I-8.
*   The writer makes blockers of its own. If the merge moved an entry that another idea's question was answered by, the next report to that idea reopens the question with `*reopened:* … answer now D-2 in IDEA-004` (G§5 "When an answer stops standing"). A `reopened` identifier is a citation (G§4 "Citations"). D-2 is in `allocated`, so the undo is blocked for good by a line nobody chose to write.
*   A `pruned` row whose *New* is an imported entry (rule 3) is permanent too.

In the main journey the agent's normal follow-up reports (derived insights, fixes for findings, answers) cite imported entries within minutes. So "Undo's main use is taking back a mistake soon after" (OQ1) will usually meet a block that can never be lifted. The spec presents this as fixable.
**Fix:** Define which citations block. Say a citation blocks only when it comes from a live, standing entry, or is the latest `answered by` or `fixed by` of a live question or Flaw. Let citations in discarded or set-aside entries, superseded answer lines, `reopened` notes and History rows stand: the `withdrawn` rows keep them valid (invariant 4), and following them forward ends at `-`. Say in the refusal which blockers are permanent. Correct CUJ 19's ways forward. Add a test that each suggested way forward actually lifts its blocker.

### 2. Major: later work on imported entries is lost without notice, and rule 1 contradicts its own example

**Section:** Blockers rule 1 (l.340); "What the result looks like" (moved, merged, closed rows).
**What is wrong:**
*   Rule 1 allows tail lines added after the merge on an entry the merge wrote, except `answered by`, `reopened`, `fixed by` and `state`. Rule 2 checks only citations that *name* allocated identifiers. Say a later report runs `link I-8 · supports CN-1`, `cite I-8`, or `prioritize R-6`. None of these blocks, and the undo withdraws I-8 or R-6 with the later line in it.
*   The same happens to a moved, merged-away or closed entry. If `D-2` gained a later link, the undo rebuilds I-3 "with its `before` text" and drops that link.
*   This defeats the goal "Never a partial undo… when something written after the merge rests on the import" (l.67).
*   Rule 1's own example, *"R-6 changed after the merge: it gained a priority"*, is not blocked by the rule as written: `priority` is not in the exception list.
*   Rule 1 also blocks when it shouldn't. A `changed` entry (one that only gained an `also in` line) that was later moved or merged blocks for good (rules 1 and 3), even though the undo could just remove that line wherever the entry now is, following forward.

**Fix:** Block any line added after the merge to an entry the undo withdraws, or rebuilds from `before`. For `changed` entries, follow forward and remove the merge's lines from the live entry instead of blocking. Remove those lines by their position within the `after` prefix, not "wherever they now stand", since a later line can repeat the same text on the same day.

### 3. Major: rule 2's list of citations is incomplete, and one gap leaves another idea invalid

**Section:** Blockers rule 2 (l.341).
**What is wrong:** G§4 defines citations as including "the `from` list of a `derived` provenance" and "the identifier in a `reopened` note". Rule 2's list has neither. It also lists `forked to` (which names an idea) instead of `forked from` (which names the question).
*   A later `derived · from I-8` entry, the most common follow-up, doesn't block, so the derived entry ends up resting on a withdrawn entry.
*   Say IDEA-008 was forked after the merge from an imported open question Q-9. The undo withdraws Q-9 and leaves IDEA-008's `forked from Q-9 in IDEA-004` with no matching `forked to`. That breaks invariant 9. Step 4 checks invariants only on the result for the target.

**Fix:** Point rule 2 at G§4's definition of a citation instead of a list of its own. Run invariants 9 and 12 against every idea the undo's result names.

### 4. Major: an undo can bring back an open Flaw past a gate; "holds through the invariants" is wrong (verified)

**Section:** "Checks, findings and gates", "No gate of its own" (l.402).
**What is wrong:** The open-Flaw rule is a precondition of confirming (G§5 Preconditions) and of resolving. It is not one of the invariants (G§11 lists 1–14, none about it), and `idea check` only warns ("a standing conclusion targeted by an open Flaw"). Two cases get past it:
*   The import rejected, fixed or accepted FL-2, which targeted CN-1's dependency set. Later the person confirmed CN-1 (or another conclusion, or a conclusion in another idea gated by FL-2). The undo brings FL-2 back open with nothing blocking it.
*   The undo brings back a confirmed conclusion while an open Flaw raised after the merge targets its dependency set.

**Fix:** Add a blocker: a confirmation written after the merge that the gate would refuse in the undo's result. Treat a restored confirmed conclusion as a confirmation for the gate. Correct the sentence.

### 5. Major: the merge record and the inverse table miss entries created and then changed in the same merge

**Section:** "The merge record" (l.298); "What the result looks like".
**What is wrong:** A staged entry can be moved (`C-n · move I-new1 → CN`), merged (`merge I-new1 → I-2`), closed (`risk RK-new1 → closed`) or answered in the same merge. `new` imports allow moves of staged entries (G§13). In each case:
*   `kind_of_change` is a single value, so it can't say "created then moved".
*   The table removes History rows only for moves of entries that existed before. The row `I-7 → CN-4 · promoted` stays behind, so `movements`, recomputed from History, ends higher than before the merge.

Only the staged Flaw rejected at staging is handled. The record also lacks:
*   the digests of the other ideas that the shortcut at l.348 relies on ("each other idea's file digest is in the record" is not among the fields at l.289–306);
*   the `index.yml` line for an import that opened an idea;
*   for a revision, the union of both merges' `allocated` sets. Without it, undoing a merged revision removes the "revised" `withdrawn` rows and frees numbers.

**Fix:** State the inverse generally: remove every row in `history`, then write a `withdrawn` row for every identifier in `allocated` that ends without an entry. Record a list of changes per identifier. Add the missing fields. Add round-trip tests for created-then-moved, -merged, -closed and -answered.

### 6. Major: "pure undo" contradicts itself on counters and on the reopen pass

**Section:** l.366, l.370, Phase 3 tests (l.549), Goals (l.65).
**What is wrong:**
*   The undo keeps `update_count`, `reports_since_progress` and `last_progress`. Yet the round-trip test expects "the before file but for the `withdrawn` rows and the date", so that test fails by design.
*   `last_progress` then names a progress event that was undone, and the stall count stays reset. That hides exactly the signal the counter exists for (G§7).
*   The spec says that after the result is built, "these rules change nothing". That's false. If the merge's report also caught up on an answer in another idea that had stopped standing (G§10 step 6, not caused by the import), the undo puts that question back as resolved, and running the reopen rules immediately reopens it again.
*   "Before this report", which the re-add rule needs, is not defined for an undo.

**Fix:** Restore `header_before`'s counters, or keep them on purpose and write the tests to match. Don't run the reopen pass, or define what it compares against and state the cross-idea case.

### 7. Major: imports merged one after another, pending staging files and running checks

**Section:** Blockers; Non-Goals.
**What is wrong:**
*   Undo IMPORT-009 while a later IMPORT-010 also added lines to R-2. The undo removes 009's lines from the middle of R-2's tail. R-2 then no longer "begins with" 010's `after` text, so 010 can never be undone. An out-of-order undo quietly makes later records useless.
*   A staging file staged after the merge (a hostile review, or IMPORT-012 with `answer Q-4 by I-8`) isn't checked. After the undo its items point to withdrawn entries and turn up blocked at merge.
*   A check running on the target can record findings on withdrawn entries after the undo has already resolved them.

**Fix:** Block, or require last-in-first-out, when a later record touched the same entries. List open staging files that cite `allocated` identifiers as blockers. Resolve findings on withdrawn entries when they are recorded, not only at the undo.

### 8. Major: revising breaks grammar rules the change list doesn't cover, and its checks are undefined

**Section:** "Revise"; "Changes to the grammar".
**What is wrong:**
*   Giving back kept numbers goes against G§6 ("a number is never handed out twice") and G§10 step 2 (placeholders take "one more than the highest allocated"). Neither is in the grammar changes.
*   Blocker 5 ("A revision of this import is staged") refuses the revision's own merge, because step 1 re-checks every blocker.
*   The merge deleted the check record (I"`merge`" step 8). So CUJ 20's "A quick check runs on the changed items" has nothing to tell kept items from changed ones.
*   The reviewer's bundles show the target with the merged import still in it, so every staged entry looks like a duplicate of its merged twin.
*   Revising an import that opened an idea is undefined: the "undone" result is an abandoned idea.
*   "A revision that changes nothing writes nothing but the date" (l.397, l.554) contradicts the next sentence, which re-confirms every kept conclusion with a new approver and date. Every History row and note also gets a new date.

**Fix:** Add the grammar exceptions, or drop number reuse (finding 15). Leave rule 5 out of the revision's merge. Keep the check record with the merge record. Build revision bundles against the target with the import undone. Define or refuse a revision of an import that opened an idea.

### 9. Major: the check persona can't be built from "core" verbatim; the spec contradicts itself on what it keeps

**Section:** "The check reviewer" (l.189–196).
**What is wrong:**
*   "Three rules" are "taken… unchanged", yet "the alternatives rule" is "left out". The alternatives rule is rule 1's fourth bullet (`hostile-reviewer.md`: "the idea weighs alternatives… `unsupported`"). Its fifth bullet is the Accepted-costs test, also said to be left out.
*   The opening paragraphs, also "unchanged", say "You review one idea, given as a hostile bundle… and report its Flaws". That clashes with the check's findings form.
*   The passes a check keeps (the fresh reader, pass 2, pass 9) sit inside the numbered Method, between hostile-only passes. So `core` and `hostile` have to interleave in many marked pieces, and the check copy reads "2." and "9." with nothing around them.
*   The passes can't be "applied to The change against Linked entries" without new words, and `core` is word-for-word round 4d.
*   Nothing says which part "Targets and what not to raise" or "Output" (Flaw form) belongs to.

**Fix:** Ship `check-reviewer.md` as its own file, seeded from round 4d and tuned in Phase 0. Test that `hostile-reviewer.md` equals `rounds/r4d.md`. If one source matters, add a test that the shared paragraphs are identical (see 13).

### 10. Major: the bar ignores the cost it names, it is saturated, and the held-out set is not clean

**Section:** NFR "Check accuracy"; Phase 0; Risks row 1.
**What is wrong:**
*   The bar counts planted problems caught and false findings. It doesn't count valid extra findings, which gate just the same. Risks row 1 admits "valid findings beyond the change at hand still cost rounds", and a hostile stance raises more of them. Release 2 counted "other valid" separately (`idea-import-phase0/results.md` l.155).
*   On quick bundles EGM scored 12/12 caught and 0 false on Sonnet (same file, l.392). So the bar comes down to "no false finding in any quick run" and can't show "better".
*   The held-out bundles use the release 3 held-out draft. `results.md` says the round 4d author "had seen the held-out key". The keys are written by the person tuning the persona.
*   EGM runs as `general-purpose` while ours runs as the light agent. That mixes the effect of the persona with the effect of the agent.

**Fix:** Add a limit on findings per run (or on extra findings) relative to EGM. Use a held-out idea nobody has studied, with keys written by someone else or frozen and committed first. Also run EGM's persona through `idea:check-reviewer`.

### 11. Major: by the spec's own numbers, the cost target likely needs the trimmed standard

**Section:** "The reviewer agents" (cost paragraph); NFR "Cost".
**What is wrong:** Release 2's fixed part was 27,000 tokens: 17,000 for the agent plus 25.6 KB of standard and persona copies, about 10,000 tokens (`idea-import.md` l.2298).
*   The standard is now 30.3 KB (`wc -c`). The check persona will be about 10–12 KB, against EGM's 4.7 KB.
*   At the same tokens per byte, the fixed part is about 4,300 + 16,000 ≈ 20,000. Add release 2's roughly 7,500 tokens for the 996-line bundle: about 27,500, over the 25,000 target.

**Fix:** Plan on the trimmed standard copy from the start, not as a fallback. State the estimate.

### 12. Minor: wrong claims about the code, and small inconsistencies (verified)

*   `standards/idea-standard.md` has no "EGM's persona" wording (grep finds no "persona" or "EGM"). The row in "Removing EGM" is wrong.
*   `SKILL.md:406` (the full check at the gates) also says "in place of EGM's own file", and the spec doesn't list it.
*   `apply.py`'s `Result` returns identifiers and `how` (`changed`, `assigned`, `moved`…), not each entry's text before and after, or the lines added. The record must be computed by comparing the parsed file before and after the merge, not taken from what `apply.py` returns.
*   The Status line cites `idea-undo-and-reviewers-reviews/review-report.md`, but that folder was empty.
*   The NFR says Phase 5 measures the hostile agent's cost; it's Phase 6. The hostile reviewer's accuracy under the new agent (round 4d was measured as general-purpose with Read and Write) is never re-measured.
*   No CUJ for undoing an import that opened an idea, or for undoing an earlier import when a later one exists.
*   "So that nothing stands in it" (l.374) is false when later entries were added to that idea.
*   Crashes: a crash between writing the idea and writing the record loses the import's undo. A crash between the undo's write and setting `undone` leaves a confusing state. Say the order and how to recover.

## Zoom-out

### 13. Major: one persona file assembled from markers is more machinery than two files

Markers, assembly code in `review.py`, a test that the parts rebuild round 4d, and digests of both source and copy all exist to keep one source. Finding 9 shows the core can't be shared word for word anyway. Two files plus a test that the shared paragraphs match gives the same guarantee with no assembly step. `copy_reviewer_files` (`review.py:600–652`) already copies files by digest under their own names, so two files reuse it unchanged.

### 14. Major: the record could be two snapshots, not a per-entry schema

The record stores staging text, per-entry before and after texts, the added lines, header before and after, History rows, `allocated`, `created` and `moved`. All of that comes from the file before and after the merge (≤ the line budget, about 60 KB) plus the staging text. Keep those three and compute the changes at undo time. The record then can't disagree with the file it describes, which removes the Risks row "A bug in the record". It also covers finding 5's composite cases without new kinds of change.

### 15. Major: number reuse in revisions buys almost nothing

Blockers forbid anything citing an imported identifier, so no citation can depend on a kept number. Reuse needs a G§6 exception, a `Kept` Effects line, byte comparison and special numbering at merge. "Items left unchanged keep their numbers" is not in the brief (it asks to "revise it and merge it again, as one unit"). Simpler: a revision is an undo plus a normal re-merge in one write. Everything gets new numbers, and the old ones are withdrawn.

### 16. Minor: the general-purpose fallback may not be needed

Phase 0 step 1 tests whether plugin agents load in all three install modes. If they do, the fallback is a second path to keep up with no user. Decide after Phase 0, and say in the spec that it's conditional.

### 17. Minor: Part B shouldn't wait on Part A's go/no-go

"If neither meets the bar… the build stops" (l.194) also stops undo and revise, which don't depend on the reviewer. They ship together (brief item 6), but they can be built and tested separately. Say that Phase 0's stop affects Phase 1 only.
