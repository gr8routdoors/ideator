# Hostile review, round 2: `idea-undo-and-reviewers.md` (release 4)

Reviewer: hostile reviewer persona (`plugins/idea/standards/hostile-reviewer.md`, round 4d), applied to a design document. Each section's statements are the claims under review. Evidence comes only from the document and the files it relies on: `idea-grammar.md` (G§n), `idea-import.md`, `idea-hostile-review.md`, `docs/roadmap.md`, the brief, and the code under `plugins/idea/`. Line numbers are those of the files as read on 2026-12-21. "D:n" means `docs/designs/idea-undo-and-reviewers.md` line n.

Part B was weighted. The document's own choices (only the latest merge can be quickly undone, record.json kept, a warning rather than a refusal for a committed file, no restoring of what a bad import moved) are not raised in themselves. A choice is raised only where the document's own rules make it lead to a wrong outcome.

Severity: **high** means a main journey or a Goal breaks as written. **Medium** means a concrete wrong outcome in a case the design allows. **Low** means a wrong statement or a small missing rule with a limited outcome.

---

## Findings

### 1. contradiction · high · "Correcting imports" (what rests on a withdrawn entry; Preconditions) against G§11 invariant 11

*   **Evidence.** D:372: "an entry set aside by a `kills` or `supersedes` link on the withdrawn entry stays set aside (nothing un-sets an entry, G§4), and `idea check` lists it as set aside by an entry that no longer stands". G§11 invariant 11 (idea-grammar.md:534): "Every `set aside` note that names an entry of this idea names an entry that, followed forward, carries a `kills` or `supersedes` link to this entry." Once the killer is withdrawn, following it forward ends at `-` (D:406, change 2), which carries no link, so invariant 11 fails. G§10 step 8 (idea-grammar.md:506) refuses any report that breaks an invariant. D:378 names only invariants 9 and 12 as reasons to refuse a withdraw, and "Changes to the grammar" (D:403–412) does not amend invariant 11.
*   **Outcome.** Every withdraw of an entry that carries a `kills` or `supersedes` link inside its idea is refused at merge. That covers a bad imported option that killed a good one, or a correction that superseded something. Yet `--withdraw-from` stages such withdraws: its skip list (D:390–393) does not name them. The correcting import is then blocked, which defeats Goal "Corrections in the import's own shape" (D:65).
*   **Fix.** Either amend invariant 11 (and change 6) so that a `set aside` note whose entry ends, followed forward, at a `withdrawn` row is valid, or make such a withdraw a precondition refusal and add it to the generated import's skip list with its reason. Add the case to Phase 3's tests.

### 2. gap · high · "Quick undo" (Numbers; warnings) and grammar change 2: freed numbers come back with other content

*   **Evidence.** D:356: "The identifiers in `goes` are free again ... Merging the handed-back staging file therefore gives the same numbers again". D:132 (CUJ 20): "The numbers are handed out afresh, the same ones where nothing came first, since nothing ever cited the undone ones". Grammar change 2 (D:406): the numbers are free "while nothing else cites what that merge handed out". Yet refusal 3 (D:326) reads only other *idea files*. Another staging file that cites an allocated number only gets a warning (D:343), and so does a merged file committed at `HEAD` (D:342). The warning's remedy (D:343) holds only while the number is gone: "a change that names a number that is gone is a conflict there".
*   **Outcome.** Take CUJ 20 with a second staging file staged after the merge, whose change reads `answer Q-5 by I-6` (or `rests on I-6 in IDEA-002`). Undo, drop two insights, merge again. I-6 now heads a different insight. The other staging file's change still parses against a live I-6, so no conflict arises, and its merge answers Q-5 with the wrong entry. The same happens to a teammate's idea that cites a pushed I-6. So "nothing else cites" is not what the mechanism checks. The grammar's new exception to "a number is never handed out twice" (G§6, idea-grammar.md:256) therefore rests on a check that is not run.
*   **Fix.** Do one of these:
    *   refuse a quick undo, rather than warn, when another staging file cites an allocated number or targets the idea;
    *   have the handed-back staging file carry a numbering floor (for example `last_allocated` taken from record.json's `allocated`), so that its re-merge never reuses an undone number. That drops "the same numbers again".

    Then reword grammar change 2 to say exactly what is checked.

### 3. gap · high · "Quick undo" (Applying): no write order or crash recovery

*   **Evidence.** D:345: "Applying writes, in one writing session: 1. The idea file back ... 3. The staging file back ... 5. The record folder deleted". The merge gets a `.tmp` order and a recovery rule (D:316), but the undo gets neither. A writing session saves files one by one: on an exception it records the digests of the files already saved (`store.py:145–151`). Refusal 2 (D:325) refuses once the idea's digest is not `after_sha256`. Phase 2's tests name only "a crash before the rename" (D:554), which is the merge's.
*   **Outcome.** Suppose a crash comes after step 1 and before step 3. The idea is back as it was before the merge, but the staging file is not restored. Every later `idea undo` is refused by refusal 2, and the approved staging file exists only in `undo/staging.md`. If the session's end-of-write cleanup (D:314, "deletes the `undo/` of each record whose target is that idea") also runs on that path, the staging file is lost for good. Goal "Nothing lost silently" (D:66) fails.
*   **Fix.** Give the undo an order: restore the staging file and its record first, then the target record, then the idea file, then delete the record folder. Add a recovery rule: when the idea's digest equals `before.md`'s and the record still exists, finish the undo. Add a crash test for the undo.

### 4. gap · medium · "The merge record" (Order of writes): crash windows of the merge itself

*   **Evidence.** D:316: "writes the target ... then moves the staging file's check record into `IMPORT-NNN.tmp/undo/staging-record/`, writes `record.json`, renames the folder to `IMPORT-NNN/`, and deletes the staging file. A writer that finds an `IMPORT-NNN.tmp/` folder renames it into place when it holds `record.json` and the target's digest is its `after_sha256`, and deletes it otherwise." D:327, refusal 4: a staging file that is back already is "possible only after changes outside the writer".
*   **Outcome.** Two failure cases follow.
    *   A crash after the move but before `record.json` is written leaves a `.tmp` without `record.json`, which the next writer deletes, staging-file check record and source copies included. Meanwhile the target is already merged and the staging file is still there, so the next session can merge it a second time, writing every entry twice.
    *   A crash after the rename but before the staging file is deleted leaves the staging file in place. Refusal 4 then fires, against its own claim that this needs an outside change, and the leftover can still be merged again.
*   **Fix.** In recovery, when the target's digest equals the `.tmp` record's `after_sha256` (or the record's), finish the merge by deleting the leftover staging file. When it does not, move `staging-record/` back before deleting `.tmp`. Alternatively, delete the staging file before the rename. Test both windows.

### 5. gap · high · "Correcting imports" and grammar changes: Flaws whose targets are withdrawn

*   **Evidence.** G§3 (idea-grammar.md:131) defines a kind (b) fix as one whose target "no longer stands (discarded, set aside, invalidated from another idea, a closed risk, or gone through a `pruned` row)". A withdrawn target ends at `-`, which is none of these. G§3 "gone" (idea-grammar.md:114) also leaves out withdrawn rows. "A contradiction is fixed only this way" (idea-grammar.md:131), and "a contradiction cannot be accepted" (idea-grammar.md:126). Open Flaws block resolving (idea-grammar.md:190). D:374 says only that a Flaw's `targets` "ends at the `withdrawn` row". CUJ 21 (D:137) leaves FL-2 targeting a withdrawn entry and says no more. The grammar changes (D:403–412) do not touch G§3.
*   **Outcome.** An import contradiction Flaw (reviewer `import`, which the standard stages "whenever the source and an entry cannot both hold") that targets the bad entry and a good one cannot be fixed once the bad entry is withdrawn. It cannot be accepted either. The person must reject it, which records that the Flaw was wrong when it was right, or the idea can never be resolved. The same holds in another idea whose contradiction targets the withdrawn entry. Risks threatening only withdrawn entries are not reported as having all their targets gone.
*   **Fix.** Amend G§3 so that a target ending at a `withdrawn` row is taken down for a kind (b) fix and counts as gone for risks and Flaw targets. Alternatively, have the withdraw close each Flaw that targets it, with a row. Add CUJ 21's FL-2 outcome and a test.

### 6. gap · medium · Grammar changes 1 and 4: the `reopened` note has no identifier to name

*   **Evidence.** G§9 (idea-grammar.md:388): `"*reopened:* " date " · answer now " entry-ref`, and for a Flaw (line 395) `" · fix now " entry-ref`. G§13 (line 590): `flaw-effect = entry-id " (fix now " entry-ref ")"`. G§5 (idea-grammar.md:244) writes "answer now <identifier>", the answer followed forward. Following a withdrawn entry forward stops at `-` (D:406).
*   **Outcome.** In CUJ 19 (D:126), Q-2 reopens when I-8 is withdrawn, but the grammar gives no legal text for its `reopened` note or for the Effects flaw-effect. The implementer must choose `- `, `I-8` or something else, and that choice changes the file every reader sees.
*   **Fix.** Add the form to change 4, for example `answer now I-8 (withdrawn)` or `answer now -`, with its EBNF, and the same for `fix now`.

### 7. contradiction · medium · Goals ("Nothing lost silently", "Nothing undone or withdrawn without the person's approval") against withdraw in an ordinary report

*   **Evidence.** D:75: "`withdraw` may also be sent in an ordinary reconciling report". D:108 and change 5 (D:409) say the same. Goal D:66: "the preview names every standing entry that links to it". Goal D:67: "Nothing undone or withdrawn without the person's approval, as nothing is merged without it". The finding rule is defined only "At the merge" (D:380).
*   **Outcome.** A withdraw sent with `idea record IDEA-NNN --reconcile` has no Effects preview, no `--approved-by` and no `--expect`. Its findings are not marked `withdrawn`, so they turn `dismissed` (`review.py:1075`) and are shown to reviewers as rejected by the person. Both Goals are absolute, and on this path both are false.
*   **Fix.** Either accept `withdraw` only in a staging file, or give a report's withdraw a preview and the same finding rule, and soften the Goals to say what enforces them.

### 8. gap · medium · "Quick undo" refusals: other ideas that relied on what the merge closed

*   **Evidence.** D:326 refuses only when another idea cites an identifier in `allocated`. D:329 says "Nothing else refuses: the idea's state cannot have changed without a write." A merge may carry `flaw FL-n → fixed by …` or `→ rejected` on a contradiction that targets another idea's entry (G§13, idea-grammar.md:608; H"Changes to staging files", idea-hostile-review.md:451). An open contradiction blocks confirmation and resolving in both ideas (G§4, idea-grammar.md:190).
*   **Outcome.** Suppose the merge rejects contradiction FL-1 of IDEA-004, which targets `CN-2 in IDEA-006`. IDEA-006 then confirms a conclusion or is resolved, which FL-1 had blocked, without citing any number the merge allocated. A quick undo then brings FL-1 back open beneath a confirmation or a resolution that its gate would have refused. The idea's own state did not change, but another idea's did.
*   **Fix.** Refuse a quick undo when `before.md` has an open Flaw that targets another idea and the merged file closed or removed it, or, more generally, when an idea named by the merge's cross-idea links was written since. Add the case to Phase 2's tests.

### 9. gap · medium · "Quick undo" and "Checks, findings and gates": a check of the merged file still in flight

*   **Evidence.** After a merge with `--session` and automatic checks on, the receipt holds "a prepared check, or the target's running check" (idea-import.md:734). CUJ 18 undoes "A minute later" (D:117). Applying restores "The target's check record back from `target-record/`", from before the merge (D:348). D:329 says "Nothing else refuses".
*   **Outcome.** The check started on the merged file runs on while the undo removes its running entry and rolls the record's check counter back. When its result arrives, `idea findings --record N` names a check the restored record does not hold, or, after the next change, a different check with the same number. Findings on the merged file could then be recorded against the restored one.
*   **Fix.** Refuse the undo while a check of the idea prepared since the merge is running, or end it as the gates end a lost check. Also say how a late result is handled.

### 10. gap · medium · "Quick undo" (A hostile review): two hostile staging files for one idea

*   **Evidence.** idea-hostile-review.md:448: "Another hostile staging file for the same target idea is refused while one exists ... so two reviews cannot stage the same Flaw twice." D:358: "A hostile review is undone the same way: the staging file handed back is the idea's waiting hostile review." For another staging file whose target is the idea, D:343 only warns, and refusal 4 (D:327) checks only the same import.
*   **Outcome.** Merge hostile review IMPORT-016, then stage hostile review IMPORT-020 on the same idea, then undo IMPORT-016. The idea now has two waiting hostile reviews, the state release 3 forbids, and both may stage the same Flaw.
*   **Fix.** Refuse the undo of a hostile review while another hostile staging file targets the idea, with the hint to merge or discard it first. Test it.

### 11. contradiction · medium · "Quick undo" of a new idea against G§2

*   **Evidence.** D:347: "for a new idea, the idea file removed". D:340: "For a new idea, `goes` is `["IDEA-012"]`". G§2 (idea-grammar.md:38): "The next idea's number is one more than the highest number among existing ideas. Ideas are never deleted, so numbers are not reused." Grammar change 2 (D:406) frees only "the numbers it handed out" inside the file, and does not amend G§2.
*   **Outcome.** The grammar says ideas are never deleted, while the design deletes one and hands out its ID again at the next `open` or merge. That reuse is exactly what G§2's rule is for: a committed or pushed IDEA-012 elsewhere then names a different idea.
*   **Fix.** Amend G§2 in "Changes to the grammar" to name the quick undo of a new idea as the one exception, under refusal 3's condition.

### 12. error · low · "Quick undo" warnings: a staging file whose target was a new idea

*   **Evidence.** D:343: "Its next command sees the target changed and recomputes Effects, as after any change to the target". For a new idea the undo removes the target (D:347). Staging command step 2 and merge step 2 instead refuse a missing target: "IDEA-001 does not exist; discard IMPORT-002" (idea-import.md:679, 712).
*   **Outcome.** The warning tells the person that the other staging file will recompute, when in fact it will be refused and has to be discarded.
*   **Fix.** For a new idea, word the warning as "IMPORT-NNN targets IDEA-012, which the undo removes; it will have to be discarded", or refuse the undo.

### 13. gap · medium · "Generated correcting imports" (`--withdraw-from <document>`): what the import added without `imported` provenance

*   **Evidence.** D:386: the document form withdraws "every live entry, other than a Flaw, whose provenance is `imported` from that document". Only the record form "also lists the import's changes to entries that were already there" (D:395). An import also stages `derived` entries from what it imports (G§13 example, idea-grammar.md:660–661: "`derived` · from I-new2, CN-1"), and `cite` changes that add `also in` notes, which count as evidence for good (idea-grammar.md:158: "every `also in` note counts"). Effects names "the standing entries that link to it" (D:376), but a `derived` from-list is a citation, not a link (idea-grammar.md:199). CUJ 21's ask is "Take out everything from the vendor SLA draft" (D:137).
*   **Outcome.** In CUJ 21's own case (another checkout, no record), the import's derived questions and insights stay, `also in docs/vendor-sla.md` notes keep vouching for existing entries, and neither the result nor Effects names any of them. Goal "Nothing lost silently" (D:66) holds only for linked entries.
*   **Fix.** Make the document form list, without staging, the entries with an `also in` note naming the document and the standing entries whose `derived` from-list reaches a withdrawn entry. Count `derived` citations among the dependents Effects names.

### 14. gap · medium · "Generated correcting imports" (`--withdraw-from IMPORT-NNN`): older entries merged into a created one

*   **Evidence.** D:384: a withdraw for every created entry "that is still live, followed forward through moves". The skip list (D:391) covers only "entries merged into an entry the import did not create". G§5 merge (idea-grammar.md:210): "One entry is removed because it says the same as another standing entry ... citations to it follow forward to the kept entry."
*   **Outcome.** Suppose that after the import a report merged the pre-existing I-2 (a sound claim) into the imported I-8, which was kept. The generated import withdraws I-8, and with it I-2's content and the `also in` notes I-2 handed over, with no line in the result saying so.
*   **Fix.** List, without staging, every created entry that is the kept side of a later `merged` row whose removed entry the import did not create, so the person can stage I-2's claim again.

### 15. inconsistency · low · CUJ 21 and "Generated correcting imports": "standing" against "live"; "gone" defined twice

*   **Evidence.** D:137: "stages a withdraw for every standing entry whose `imported` provenance names that document". D:386: "every live entry". D:378: a withdraw takes "a live entry ... under any section". D:390: "entries that are gone already (followed forward, they end at `-` or a `pruned` row)", against G§3's "gone" (idea-grammar.md:114), which includes ending at a discarded entry.
*   **Outcome.** A discarded entry from the document is live but not standing, so CUJ 21 and the command disagree on whether it is withdrawn. The skip list's "gone" contradicts the grammar's term of the same name.
*   **Fix.** Use "live" in CUJ 21, and call D:390's case "no longer live" rather than "gone".

### 16. error · low · "Correcting imports" (Preconditions): invariant 9 is not what refuses a forked question

*   **Evidence.** D:378: "It is refused, as any change is, when the result would break an invariant (G§10 step 8): for an entry with a `forked to` line (invariant 9)". G§10 step 8 (idea-grammar.md:506) checks every invariant "for this idea", and for other ideas only invariant 12 and the ideas a take-down changed. Withdrawing the question removes its `forked to` line from this idea, so this idea passes. The `forked from` that is left without a match is in the other idea, which step 8 does not check.
*   **Outcome.** The mechanism the design names would let the withdraw through and leave the forked idea's `forked from` dangling. Only an explicit rule prevents this.
*   **Fix.** State it as an explicit precondition ("not a question with a `forked to` line"), not as an invariant G§10 step 8 catches.

### 17. inconsistency · medium · Goal "Corrections in the import's own shape" against Part B's changes to checks and merges

*   **Evidence.** Goal D:65: "Nothing about how staging files are reviewed, checked, gated or merged changes." D:376: "The quick check's bundle for a `withdraw` change holds the withdrawn entry and the standing entries that link to it". D:380: "At the merge, every finding ... gets a new status, `withdrawn`". D:412: a new Effects `how`. Phase 3 changes `review.py` and `stagingfile.py` (D:558–559).
*   **Outcome.** The absolute claim is false by the design's own text. A reader who relies on it, for example in release 3's tests, will miss the changed bundle, merge and Effects.
*   **Fix.** Reword the Goal: "Staging files are staged, approved and gated as before; the bundle, the merge's finding statuses and Effects gain the withdraw's parts".

### 18. inconsistency · medium · Overview and grammar change 2 ("Links stay add-only and History append-only") against what a quick undo removes

*   **Evidence.** D:29: "Links stay add-only and History append-only." D:406: "No exception to append-only History or add-only links is needed: a quick undo writes an earlier file back". G§4 (idea-grammar.md:186): "Links are only ever added, never edited or removed." G§6 (line 258): "History is never edited". In CUJ 18 (D:116–118) the undo removes Q-2's `answered by` link and the `I-3 → D-2 killed` row. Alternative A is rejected partly for "two exceptions to the grammar's append-only History and add-only links" (D:473).
*   **Outcome.** By the grammar's own text, the quick undo removes links and History rows, which is what those rules forbid. Saying "no exception is needed" is a matter of wording, and Alternative A's rejection partly rests on that wording.
*   **Fix.** In grammar change 2, state outright that a quick undo replaces the file with an earlier one, so that links and History rows the merge added leave the file, and that this is the one sanctioned exception. Then reword Alternative A's reason to the costs that actually differ (a revision base, six kinds of blocker, about 1,000 lines).

### 19. error · medium · "The reviewer agents" (the standard's extract): its size, and a section it leaves out

*   **Evidence.** D:241: the extract holds "Stated means only what was said", "Each provenance kind", "Requirements and priority", "Flaws", "Signs an entry has not earned its kind", "Quick consistency check" and "For the reviewer", "about 14 KB". In `standards/idea-standard.md` those seven sections add up to about 18.3 KB (523 + 1,178 + 621 + 3,620 + 983 + 6,474 + 4,926 bytes). The extract leaves out "Importing", yet "Quick consistency check" defers to it by name ("its kind is stronger than the passage ("Importing")", idea-standard.md:166, also line 217), and it holds the rule "An imported entry says only what its passage says" (line 132). That rule is behind Phase 0's tuning shape "an imported entry that says more than its passage" (D:532).
*   **Outcome.** The extract's saving is about a quarter smaller than stated, and the cost estimate built on it is off. A quick check that follows the extract meets a reference to a section it was not given, on exactly the imported-entry problems the bar measures.
*   **Fix.** Add "Importing" (about 4.5 KB) to the extract, or the parts of it that the check sections cite, and restate the size and the cost estimate.

### 20. error · low · "The check reviewer": the "Full check" part is read in every quick check

*   **Evidence.** D:205: "both are one file, since the full-check part is read only when the bundle says `kind: full`". The agent reads the persona file with `Read` (D:232–236, D:250), which returns the whole file. The cost estimate counts "about 10 KB of check persona" (D:241).
*   **Outcome.** If the variant with the full-check part ships, every quick check pays for that part too, above the estimate the extract decision is made on.
*   **Fix.** Say "followed only", and count the part in Phase 0's quick-check cost. Alternatively, ship it as a second file that only a full bundle names.

### 21. gap · medium · Phase 0 (Baseline) and "Starting the reviewer": the prompt EGM's persona runs with

*   **Evidence.** D:253 removes "in Mode: REVIEW" (an EGM persona's mode) from step 1 of the prompt. D:535, the baseline: "EGM's comprehension persona ... through `idea:check-reviewer`". D:512: "both personas through the same agent (`idea:check-reviewer`, with the persona copy swapped)". Release 3's prompt (`SKILL.md:251`) told EGM's persona its mode.
*   **Outcome.** If the baseline runs on release 4's prompt, EGM's persona is not told its mode and may do worse than it did in releases 2 and 3. The bar ("at least as many planted problems caught per run as EGM's") could then pass against a weakened baseline: the test passes while the Goal "Equal to or better than EGM" (D:60) fails.
*   **Fix.** Specify that the baseline runs with release 3's step 1 ("in Mode: REVIEW"), or report it both ways.

### 22. inconsistency · low · Brief against "Open Questions": which bar

*   **Evidence.** Brief (idea-undo-and-reviewers-brief.md:16): "The bar is the release 3 rule: equal to or better than EGM". D:86: "This is stricter than release 3's held-out rule (at least the critic's catches minus one, with fewer false Flaws, hostile OQ12)". idea-hostile-review.md:122 confirms the "minus one" rule.
*   **Outcome.** The brief and the design name different bars for the same measurement.
*   **Fix.** Correct the brief: "the bar Devon set on 2026-12-18, stricter than release 3's held-out rule".

### 23. gap · low · Goal (round-trip test) against Phases 2 and 3

*   **Evidence.** Goal D:64: "A test checks the round trip for one merge of every kind of change a merge makes." Phase 2's list (D:554) is built before `withdraw` exists, and Phase 3's tests (D:561) have no quick undo of a merge that withdraws.
*   **Outcome.** A merge that holds a `withdraw` (writing a `withdrawn` row and reopening questions) is never tested for an exact round trip, although release 4 lets a correcting import be quickly undone.
*   **Fix.** Add "merge then quick undo of a correcting import (withdraws, reopened and re-added questions and Flaws)" to Phase 3's tests.

### 24. error · low · "Quick undo" (Applying, step 3): the restored staging file's `target_digest`

*   **Evidence.** D:349: "Its frontmatter's target digest is `before.md`'s, which the idea now has again, so its Effects stand as approved and no recomputation is needed." Merge step 4 (idea-import.md:714) recomputes Effects but writes the refreshed staging file only "If the result differs from the stored Effects". D:316 takes `staging.md` "before it writes anything", so before that refresh.
*   **Outcome.** A target change after the last staging command that leaves Effects the same leaves `target_digest` at an older digest. The restored file's digest then differs from `before.md`'s, and the claim is false. The next command recomputes anyway, so the harm is a needless refresh, but the stated reason is wrong.
*   **Fix.** Drop the claim, or have the merge rewrite `target_digest` before taking `staging.md`.

### 25. gap · low · "Quick undo" (Applying, step 3): the staging file's digest

*   **Evidence.** For the idea file, D:347 says "The digest of the file written is recorded ... so the restored file is not an outside change." Step 3 (D:349) says nothing of the staging file's digest. Yet a staging file's digest "is recorded like an idea's" (idea-import.md:679), and the merge deletes "the staging file, its digest and its check record" (idea-import.md:718). An unrecorded file is an outside change (`digests.py`, `OutsideChecker`), and for a staging file the only remedy is discard.
*   **Outcome.** Unless the implementer infers it, CUJ 20's next `drop` or `replace` is refused as a change outside the writer, and the handed-back import can only be discarded.
*   **Fix.** Add to step 3: "and its digest recorded".

### 26. error · low · "The merge record": "a few hundred bytes"

*   **Evidence.** D:314 and D:439: `record.json` is "a few hundred bytes". D:311: it holds `created`, `changes` ("each staged change as merged, with final numbers"), `allocated` and `sources`. D:53: a bad import "writes dozens of entries and changes".
*   **Outcome.** With dozens of entries and changes, at about 30 to 50 bytes a line, the record is a few kilobytes. The size argument for keeping it indefinitely is understated.
*   **Fix.** Say "a few kilobytes at most", or bound it.

### 27. unsupported · low · "The merge record": `approved_by` kept with nothing to read it

*   **Evidence.** D:311 adds `approved_by` to `record.json`, which is kept "Until a quick undo of it or `--forget`" (D:439). The quick undo, `--withdraw-from` and `idea status` read `created`, `changes`, `allocated`, `after_sha256`, `sources` and `merged` (D:318, D:324–326, D:384, D:395). None reads `approved_by`.
*   **Outcome.** A person's name is stored indefinitely in git-ignored state that no goal or command needs.
*   **Fix.** Drop the field, or name the use it serves.

### 28. gap · low · Grammar change 8: the merge's name replacement for `withdraw`

*   **Evidence.** D:364: "As in every staged `confirm`, `risk … accepted` and `flaw` directive, the merge replaces the name with the approver's." D:384: "The name in each change is a placeholder the merge replaces". G§13 lists only those three directives (idea-grammar.md:608, 630: "the approver in every staged `confirm`, `risk … accepted` and *(release 3)* `flaw` directive"). Change 8 (D:412) only allows `withdraw` among the changes.
*   **Outcome.** The normative grammar, which owns how a staging file is merged, would not replace the name, and the `withdrawn` row would record the agent's placeholder.
*   **Fix.** Add `withdraw` to both G§13 sentences in change 8.

### 29. unsupported · medium · Risks ("A quick undo after the merged idea was pushed"): the residual claim

*   **Evidence.** D:460, under Residual: "`idea check` reports the duplicate numbers once the branches meet". Invariant 4 (idea-grammar.md:527) requires only that a citation name an allocated identifier, and invariant 3 (line 526) catches only two entries headed by one identifier in one file.
*   **Outcome.** A teammate's other idea that cites the pushed `I-8 in IDEA-004` resolves, after the branches meet, against the re-handed I-8 with no failure. Duplicates show only when two versions of IDEA-004 itself are merged textually. The residual risk is larger than stated: wrong citations go silent.
*   **Fix.** State the residual as silent mis-citation across ideas, or remove it by Finding 2's fix.

---

## Summary

Part A holds up mostly. Its real problems are the standard's extract, which is about 18 KB rather than 14 KB and leaves out the "Importing" section that the check sections cite by name, and an unstated baseline prompt that could let the bar pass against a weakened EGM. Part B's two-tool shape is sound, but its interfaces with the grammar are under-specified in ways that break its own journeys:

*   Invariant 11 refuses any withdraw of an entry that killed or superseded another.
*   G§3's fix and "gone" rules have no case for a withdrawn target, so contradiction Flaws on a withdrawn entry can never be fixed (CUJ 21's FL-2).
*   The `reopened` note has no legal text once an answer is withdrawn.
*   G§2 still says ideas are never deleted, yet the quick undo of a new idea deletes one.

The quick undo's safety argument, that freed numbers are reused only "while nothing else cites" them, is checked only against other idea files. Staging files and pushed copies get warnings, and a re-merge then silently redirects their citations. The undo itself has no crash order, and the merge's new `.tmp` recovery can delete a staging file's record or leave a staging file that merges twice. It also does not handle an in-flight check of the merged file, a second hostile staging file, or another idea that relied on a Flaw the merge closed. `--withdraw-from <document>`, the only form in another checkout, misses derived entries and `also in` notes, so CUJ 21's "take out everything" does not hold. Several absolute claims are contradicted by the design's own text: "nothing about how staging files are ... merged changes", "links stay add-only", and "nothing withdrawn without approval" next to withdraw in ordinary reports.

**Findings by severity: high 4 (1, 2, 3, 5); medium 14 (4, 6, 7, 8, 9, 10, 11, 13, 14, 17, 18, 19, 21, 29); low 11 (12, 15, 16, 20, 22, 23, 24, 25, 26, 27, 28). Total 29.**
