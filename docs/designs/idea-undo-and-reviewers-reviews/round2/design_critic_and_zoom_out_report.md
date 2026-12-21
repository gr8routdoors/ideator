# Round 2 review: design critic and zoom-out

*   **Document:** `docs/designs/idea-undo-and-reviewers.md` (revised 2026-12-21; Part B rewritten).
*   **Personas:** EGM `design_critic.md` (Mode: REVIEW), then EGM `zoom_out.md` (Mode: REVIEW), from `.claude/skills/egm/agents/`.
*   **Checked against:** `docs/designs/idea-grammar.md` (G§n), `docs/designs/idea-import.md`, `docs/designs/idea-hostile-review.md`, and the code under `plugins/idea/` (`lib/idea/check.py`, `apply.py`, `staging.py`, `store.py`, `review.py`, `document.py`, `hooks.py`, `bin/idea`, `skills/idea/SKILL.md`).
*   **Severity:** high = Blocker, medium = Major, low = Nit, in the personas' own terms. Line numbers are those of the design unless another file is named.

Most of the attention went to Part B and the sections that refer to it. Part A was read once more against the code; it is sound apart from one line-reference finding (17).

---

## Part 1: Design critic

### 1. High: a withdraw breaks invariant 11 (refused) or invariant 12 (in another idea)

*   **Scope:** "Correcting imports", the rule list (line 372) and "Preconditions" (line 378); "Changes to the grammar" (lines 403–412).
*   **What is wrong.** The design says that when the withdrawn entry carried a `kills` or `supersedes` link, its target "stays set aside (nothing un-sets an entry, G§4), and `idea check` lists it as set aside by an entry that no longer stands". The grammar and the code refuse that report instead. Invariant 11 needs the entry named in a `set aside` note to carry the link "followed forward". A withdrawn entry, followed forward, ends at `-`. So the target fails invariant 11, and G§10 step 8 refuses the whole report.
    The other direction has a problem too. The preconditions refuse an entry that *carries* an `invalidates` link or a `kills` link into another idea. They do not refuse an entry that *has* an `invalidated by` note, or a `set aside` note naming another idea, which an idea restored after a take-down can hold. If such an entry is withdrawn, the other idea's `invalidates` or `kills` link follows forward to `-` and that idea fails invariant 12. G§10 step 8 does not check that other idea, because only an idea that holds the take-down link is checked. The next `idea check` then fails an idea nobody touched.
*   **Evidence.**
    *   G§11 invariant 11 (grammar line 534): "Every `set aside` note that names an entry of this idea names an entry that, followed forward, carries a `kills` or `supersedes` link to this entry."
    *   `check.py:287–297`: `by = idea.live_entry(n.by)`; `ok = by is not None and …`, so it fails when `follow` ends at `-` (`document.py:660–661`, `664–667`).
    *   G§10 step 8 (grammar line 506): invariant 12 is checked "for each idea named by a take-down link … that this idea held before the report or holds after it".
    *   `check.py:651–665` (`_take_down_links_have_notes`): `ent is None` (the target followed to `-`) is a failure.
*   **Fix.** Add a ninth grammar change. Amend invariant 11 so that the named entry may instead follow forward to a `withdrawn` row. The target then stays set aside, and the existing information "set aside by an entry that no longer stands" applies (G§4 line 197; `check.py:483–485` already emits it). Add to the preconditions: "or an entry taken down from another idea (an `invalidated by` note, or a `set aside` note naming another idea; invariant 12)". Add that entry to `--withdraw-from`'s skip list. Phase 3 needs tests for both cases.

### 2. High: a quick undo frees numbers that a staging file may still cite, and a re-merge gives them to other content

*   **Scope:** "Quick undo", refusal 3 (line 326), the second warning (line 343), "Numbers" (line 356); CUJ 20 step 3 (line 132); grammar change 2 (line 406); Goals (line 64).
*   **What is wrong.** Refusal 3 searches only other *idea files*. A staging file that cites a number the undone merge handed out gets only a warning, with the reassurance that "a change that names a number that is gone is a conflict there". That holds only until the handed-back staging file is merged again. CUJ 20 sells that step as a feature: "The numbers are handed out afresh, the same ones where nothing came first, since nothing ever cited the undone ones". After the re-merge the number exists again, with whatever content the corrected import gave it.
    Take two imports against IDEA-002. IMPORT-012 holds `answer Q-1 by I-5` against IMPORT-011's I-5. Undo IMPORT-011, drop an insight, and merge it again: I-5 is now a different insight. IMPORT-012's Effects line still reads `Q-1: answered by I-5`, so it is "the same but for numbers" (I"`merge`" step 4) and nothing tells the person that I-5 changed. That is a silent mis-citation of exactly the kind G§6 promises cannot happen. The grammar sentence the design adds also frames the reuse as harmless and does not say that it relaxes G§6's guarantee.
*   **Evidence.**
    *   Design line 326: "The writer reads every other idea file … and looks for a citation".
    *   Line 343: "Another staging file depends on the merge … a change that names a number that is gone is a conflict there."
    *   Line 132: "the same ones where nothing came first, since nothing ever cited the undone ones".
    *   G§6 (grammar line 256): "a number is never handed out twice within an idea … Identifiers are never renumbered, so `CN-3 in IDEA-004` names the same content for good."
*   **Fix.** Move the second warning into refusal 3. Refuse when any staging file, of any target, cites `<id> in IDEA-NNN`, or, when its target is the idea, a bare `<id>`, with an id in `allocated`. The hint is the same: a correcting import. The search reads files the writer already lists (`staging_files`), so it costs almost nothing. Keep the warning only for a staging file that targets the idea without citing an allocated number. Reword grammar change 2 to say plainly that it is the one exception to "never handed out twice", allowed because nothing the writer can read cites those numbers, and that a committed copy (the git warning) is the residual risk. Drop "nothing ever cited" from CUJ 20.

### 3. Medium: "withdrawn" is missing from the grammar's lists of where an entry is gone, so a contradiction on a withdrawn entry can only be rejected

*   **Scope:** "Changes to the grammar" (lines 403–412); "Correcting imports", the rule list (lines 368–374); CUJ 21 step 2 (line 137); "Generated correcting imports" (line 392); Phase 3 file list (line 558).
*   **What is wrong.** The design amends only G§5's list of where an answer can end, and G§6's following forward. Three other grammar rules list the ends that count as "taken down" or "gone", and none of them gains `withdrawn`:
    *   **Fix kind (b)** (G§3). A contradiction Flaw whose target is withdrawn cannot be fixed by kind (b): "that entry no longer stands (discarded, set aside, invalidated from another idea, a closed risk, or gone through a `pruned` row)" does not include a withdrawn row. A contradiction cannot be accepted either. The only way left is *reject*, which records that the reviewer was wrong, although withdrawing the bad side is exactly what fixed it. CUJ 21 tells the person to do that ("Flaws are rejected, not withdrawn"). Until it is done, the open contradiction blocks resolving the idea.
    *   **Risk "gone"** (G§3): a risk whose threatened entries are all withdrawn is not reported.
    *   **Flaw targets "gone"** (G§4): "an open Flaw whose targets are all gone" is not reported for withdrawn targets.

    The code's messages also assume that `-` means a closed risk, and would mislead for a withdrawn entry.
*   **Evidence.**
    *   Grammar line 131 (fix (b)).
    *   Line 114: "When every entry a risk threatens is **gone** (followed forward, it ends at a discarded entry or a closed risk, or … `pruned` row)".
    *   Line 184: "Following a target forward stops at a `pruned` row: a pruned target is gone".
    *   `apply.py:269–270`: `if end == "-": return f"{ident} is no longer live: it was a risk that was closed"`.
    *   `apply.py:672–673`: "was a risk that was closed; a link cannot point to it".
*   **Fix.** Add "or withdrawn" to G§3's fix (b) list, G§3's "gone" for risks and G§4's "gone" for Flaw targets, as grammar changes 9 to 11. Then `flaw FL-2 → fixed by R-4`, with R-4 withdrawn, is a kind (b) fix. Have `--withdraw-from` list each open Flaw that targets an entry it stages, with "fix it by the withdrawn entry, or reject it", and correct CUJ 21. Add `document.py` (the `-` messages) and `flaws.py` to Phase 3's file list.

### 4. Medium: restoring the target's check record rewinds its counters and can bring back a running check

*   **Scope:** "Quick undo", applying, step 2 (line 348); "Checks, findings and gates", first bullet (line 399).
*   **What is wrong.** `target-record/` is a copy of the whole check record as it was before the merge. Restoring it rewinds `check.json`'s `next` and `findings.json`'s `next`, and restores its `running` value.
    A merge that is not covered prepares a check of the merged file, and the skill starts that reviewer in the background. If the undo comes while that reviewer runs, the restored `next` hands out the same check number again at the next prepare. The late `findings IDEA-NNN --record N` then matches the new running check by number and records findings about the merged file against the restored one. In the other order, a check that was running before the merge comes back as running after it was recorded, and gates then wait on it.
*   **Evidence.**
    *   Design line 312: "`target-record/` (a copy of the target's check record as it was before the merge…)"; line 348: "The target's check record back from `target-record/`".
    *   `staging.py:1357–1360`: the merge calls `review.prepare(...)` when the check is not covered.
    *   `review.py:868–872` (`_running_check`): a result is accepted when `running["check"] == check`, by number alone.
*   **Fix.** The smallest fix is to refuse the undo while a check of the idea or of the staging file is running ("check 12 of IDEA-004 is running; record it or let it end first"), as a confirming merge's gate does. When restoring, keep `check.json`'s and `findings.json`'s `next` at the larger of the current and the restored value, and restore `running` as null. Phase 2 needs one test of each.

### 5. Medium: the merge's write order loses the staging file's check record on one crash, and allows a second merge on another

*   **Scope:** "The merge record", "Order of writes" (line 316); refusal 4 (line 327).
*   **What is wrong.** The order is: write the target, then *move* the staging file's check record into `IMPORT-NNN.tmp/undo/staging-record/`, then write `record.json`, then rename, then delete the staging file. Two crash points fail:
    *   **After the move, before `record.json`.** Recovery "deletes it otherwise". That deletes the staging file's check record, source copies included, while the staging file itself is still there and the target is already merged.
    *   **After the rename, before the staging file is deleted.** A record and a live staging file now both exist. Refusal 4 calls that "possible only after changes outside the writer", which is not so. Nothing stops the person merging that staging file a second time, which duplicates every entry. Today's code has the same last window (`staging.py:1410–1411`), but the design's claim hides it.
*   **Fix.** Use a simpler protocol, which also removes the `.tmp`, rename and recovery logic (see 17 and 18):
    1.  Compute the merged text in memory, as `merge` already does before `s.save`.
    2.  Write the whole record folder first, from *copies* rather than moves, with `after_sha256` taken from the merged text.
    3.  Run the merge exactly as today, including deleting the staging record.

    A record whose `after_sha256` does not match its idea is never offered and is deleted at the next write. For the second window, when a merge finds a record whose `after_sha256` equals the target's digest, it should treat the staging file as already merged (refuse, hint `discard`). Correct refusal 4's sentence.

### 6. Medium: a correcting import cannot answer again a question its withdraw reopens

*   **Scope:** "Correcting imports" (lines 362–374); CUJ 19 steps 3–4 (lines 125–126); "Generated correcting imports" (line 395).
*   **What is wrong.** A withdraw reopens the questions its entry answered in G§10 step 6, after all directives have been applied in step 4. `answer` needs an open question when it is applied. So the natural correction, "withdraw I-8 and answer Q-2 with the corrected insight", is refused in one import. The person needs a second import or report, and a second review. Neither the CUJs nor the generated import's notes ("Q-2 reopens when I-8 is withdrawn") say so.
*   **Evidence.**
    *   G§10 step 6 (grammar line 504).
    *   `apply.py:450–451`: `if q.prefix != "Q" or q.resolved …: raise Refused("… answer needs an open question …")`.
*   **Fix.** Either say it outright in "Correcting imports" and in the generated note ("answer Q-2 again in a later report"), or add one rule to G§10 step 4: `answer` accepts a resolved question whose latest answer, followed forward, ends at an entry withdrawn earlier in the same report. The second option keeps a correction to one review. It is a few lines in `_answer`, and Phase 3 needs a test for it.

### 7. Medium: what a correcting import cannot take back is wider than the Non-Goals say

*   **Scope:** Non-Goals, third bullet (line 74); Goals, "Corrections in the import's own shape" (line 65); "Generated correcting imports" (line 395); Risks, the row "What a bad import moved or set aside cannot come back" (line 464).
*   **What is wrong.** Non-Goals names only "what a bad import moved, merged away or closed". A bad import also changes entries that were already there, in ways a correction cannot reverse:
    *   **`link`:** links are add-only, so `link O-2 · meets · R-1` between two old entries stays for good.
    *   **`cite`:** `also in` notes are append-only, and each one counts.
    *   **`confirm`:** there is no unconfirm. The only way back is a demote, which is a move and counts as thrash.
    *   **`prioritize`:** this one can be set again.

    The generated import "lists … with what becomes of each" but offers nothing for the first three. The goal claims a bad entry "is withdrawn or corrected by a staged import", which is not true for these changes.
*   **Fix.** Extend the Non-Goals bullet and the Risks row with links, `also in` notes and confirmations added to entries that were already there. Give the remedy for each in the generated list: "a link stays; withdraw and re-add the entry if it must go", "a confirmation stays; demote CN-1 if it should not stand", "prioritize again".

### 8. Low: the dependents in the preview miss `derived` provenance, and CUJ 19 omits a dependent

*   **Scope:** "The preview names the dependents" (line 376); Goals (line 66); CUJ 19 step 4 (line 126).
*   **What is wrong.** Effects names "the standing entries that link to it". An entry `derived · from I-8` rests on I-8 at least as much as a `rests on` link does, but it is not a link, so it is not named. Refusal 3 does count `derived` from-lists as citations. CUJ 19's own example shows the narrower rule's effect: Q-2 carries `answered by: I-8`, a link from a standing (resolved) question, yet `I-8: withdrawn, linked from Q-1 in IDEA-006 (C-2)` leaves it out.
*   **Evidence.** `document.py:886–906` (`Idea.citations()`) already yields `derived from`, links, `reopened`, `set aside`, `invalidated by` and `fixed by` citations.
*   **Fix.** Define the dependents as every citation from a standing entry, as `citations()` yields them, and name the `derived` ones as "derived from". Correct CUJ 19's line to `I-8: withdrawn, linked from Q-2, Q-1 in IDEA-006 (C-2)`, or state that answers are left out because "Reopens" lists them.

### 9. Low: the copies are taken before the merge's own first writes

*   **Scope:** "Order of writes" (line 316); "Applying", step 3 (line 349).
*   **What is wrong.** The design takes `before.md`, `staging.md` and `target-record/` "before it writes anything". But `merge` writes before it applies:
    *   With `--session` it brings both check records up to date.
    *   Its step 4 rewrites the staging file when the Effects changed "but for numbers".

    Copies taken first restore a stale staging file and a record that is behind. Step 3's claim that the handed-back file's "target digest is `before.md`'s … so no recomputation is needed" then fails on exactly the path where the target changed between show and merge.
*   **Evidence.** `staging.py:1393–1396` (`bring_up_to_date` on both records); `staging.py:1180–1182` (`_effects_afresh` saves the refreshed staging file).
*   **Fix.** Take the copies after I"`merge`" steps 3–5 (records brought up to date, Effects refreshed, gates passed), immediately before step 7 applies the report. Phase 2's round-trip tests need a case with a refresh.

### 10. Low: a quick undo of a hostile review can leave two pending hostile reviews

*   **Scope:** "Quick undo", refusal 4 (line 327) and "A hostile review" (line 358).
*   **What is wrong.** The design says the handed-back file "is the idea's waiting hostile review". `stage --hostile` allows only one hostile review per idea that is not yet merged. A new hostile review staged after the merge (staging writes no idea file, so the copies survive) plus the undo gives two.
*   **Evidence.** `staging.py:762–767`: "`{pending} is a hostile review of {idea_id} not yet merged; merge or discard it first`".
*   **Fix.** Add to refusal 4: "or, for a hostile review, another hostile review of the idea is staged", with the hint to discard it first.

### 11. Low: a committed History note names a number that exists only in one checkout

*   **Scope:** CUJ 19 step 3 (line 125); "Generated correcting imports" (line 384).
*   **What is wrong.** The default reason, `IMPORT-NNN (<sources>) taken back`, is written into a `withdrawn` History row in a committed file. Import numbers are per checkout (design line 36: "Import numbers are per checkout: `.imports/` is git-ignored and keeps its own counter"). A teammate reads an import number that means nothing in their checkout, or means a different import.
*   **Fix.** Make the default reason `<sources> taken back (imported <date>)`, with no import number, for both forms.

### 12. Low: CUJ 19's change numbers do not follow the stated order

*   **Scope:** CUJ 19 steps 3–4 (lines 125–126); `record.json`'s `created` (line 311).
*   **What is wrong.** `created` is "in staging-file order", which G§13 defines as section order R, A, Q, O, I, CN, RK, FL (grammar line 606). The generated import then has R-6 as C-1 and I-8 as C-3. CUJ 19 shows R-6 as C-5 and I-8 as C-2.
*   **Fix.** Renumber the CUJ (`R-6 … (C-1)`, `I-8 … (C-3)`), or state the order the generator uses.

### 13. Low: the by-document generator is underspecified

*   **Scope:** "Generated correcting imports" (lines 386–393); CUJ 21 step 2 (line 137).
*   **What is wrong.** Three gaps:
    *   **Live or standing.** Line 386 selects every *live* entry; CUJ 21 says every *standing* entry. Live includes entries that are set aside or discarded.
    *   **Flaws.** CUJ 21 lists "the Flaws it does not withdraw (FL-2 targets one of them)". Line 392's skip list means Flaws the import *created*. A Flaw never has `imported` provenance (invariant 13), so document mode selects no Flaw, and listing Flaws that *target* selected entries is specified nowhere.
    *   **Several imports of one document.** Every import of the document is selected. A draft and its final version often share one path (`docs/vendor-sla.md`), so a later correct import is withdrawn too.
*   **Fix.** Choose one (live is safer: a set-aside bad entry should also go) and use it in both places. Specify "lists every open Flaw that targets a staged withdraw" (see 3). Note in the result when the document's entries carry more than one import date, so that the person can drop the later ones.

### 14. Low: what `--session` does for `undo` is unclear

*   **Scope:** "The commands" (line 427).
*   **What is wrong.** The design says: "`undo` takes `--session` … so the check records it restores are brought up to date first." Records that are about to be overwritten from copies gain nothing from being brought up to date. It is also unclear whether an undo without `--session` restores `target-record/`, `staging-record/` and `counts.json`, or leaves them alone as other commands without `--session` do.
*   **Fix.** State that `--session` makes `undo` restore the check records and recompute `counts.json`, and that without it only the idea file and the staging file are restored, as a merge without `--session` keeps no records. Combined with the refusal in 4, nothing needs to be brought up to date.

### 15. Low (Part A): the "Removing EGM" table misses some `persona_missing` code and gives the wrong line for another

*   **Scope:** "Removing EGM", rows `hooks.py` and `review.py` (lines 261, 264).
*   **What is wrong.**
    *   **`hooks.py`.** The row lists lines 28–30, 83–97, 127–145 and 170. The session-start path that warns the person is not listed: `persona_missing` at `hooks.py:246–263` (`systemMessage` "EGM persona not found …") and `_session_message` at `hooks.py:362–384`.
    *   **`review.py`.** The row says `persona_missing` is "no longer written (1107)". Line 1107 is in `persona_missing()`, the reader. The writes are at `review.py:758` and `769`, with a read at `965` and in `record_findings` at `1028–1029`.
*   **Fix.** Correct both rows, so that Phase 1's "a test that no file … names `egm`" does not end up being the only thing that finds them.

---

## Part 2: Zoom out

Overall the rewrite does what Devon asked. One copy-and-restore command and one new directive replace the rewind, the revise and the revision base. "What a merge changes" matches `staging.merge` as it is (verified: the target write, `_carry_over`, `_copy_dismissed`, the record deleted, `_write_counts_after_merge`, `set_active`). Alternatives A, B, C and H give honest reasons. A few pieces are still more than the two uses need.

### 16. Medium: `withdraw` in an ordinary reconciling report is a second path, without the preview

*   **Scope:** "Decided by the lead" (line 108); Non-Goals (line 75); "Preconditions" (line 378); Goals (line 66).
*   **Simplicity rationale.** Devon asked for corrections "in an import format". The design's guarantee "the preview names every standing entry that links to it" lives in the staging file's Effects. A `withdraw` sent in `idea record --reconcile` gets no Effects and no preview, so Goal "Nothing lost silently" does not hold on that path. The path also widens the surface: `record` results, the skill's ordinary-report guidance, and the tests for "a report that is not reconciling". Nothing in the CUJs needs it.
*   **Recommendation.** For release 4, accept `withdraw` only among a staging file's changes. In grammar change 5, write "accepted only in a staging file", and make `record` refuse it with the hint "stage it: `idea stage IDEA-NNN`". It can be opened up later if it is wanted.

### 17. Medium: two `--withdraw-from` modes, and a `record.json` that outlives the copies only to serve one of them

*   **Scope:** "The merge record" (lines 311, 314); "Generated correcting imports" (lines 384–395); refusal 1's hint (line 324); Data (line 439).
*   **Simplicity rationale.** `record.json` is kept after `undo/` goes, forever, "a few hundred bytes". In practice it is a few KB per merge, since it holds `created`, `changes` and `allocated` for each import, and nothing ever prunes it. Its only use then is `--withdraw-from IMPORT-NNN`. The by-document mode does the same job in every checkout, from what is already in the committed file. It differs only when one document was imported more than once, and finding 13's note on import dates covers that. Keeping both means two selection rules, two refusal paths, a record lifecycle with three end states (copies kept, record only, gone), a `--forget` that also kills the generator, and two hints in refusal 1.
*   **Recommendation.** Drop `--withdraw-from IMPORT-NNN`. Keep `record.json` only as the quick undo's metadata, deleted with `undo/` at the next write: one lifecycle, one Data row, and `--forget` becomes "delete the copies now". `record.json` then needs only `import`, `target`, `new`, `merged`, `sources` and `after_sha256`. If Devon wants the by-import form, it can come back as a filter on the document form.

### 18. Low: the `.tmp` and rename protocol is more machinery than the risk needs

*   **Scope:** "Order of writes" (line 316); Phase 2's "a crash before the rename" (line 554).
*   **Simplicity rationale.** Every other multi-file write in the writer relies on per-file atomic writes and on the digest check that follows (`store.writing`, `store.py:145–153`). The quick undo already refuses unless the idea's digest equals `after_sha256`, so a record written *before* the merge is harmless if the merge never happens. The temporary folder, the rename and the recovery rule ("renames it into place when … and deletes it otherwise") then add nothing.
*   **Recommendation.** As in finding 5: write the record first, from copies, and run the merge unchanged. A record whose `after_sha256` does not match is not offered and is cleaned up at the next write. That is one rule in place of three, and one test in place of the crash-recovery test.

### 19. Low: `allocated` is defined wrongly and need not be stored; refusal 3 re-lists what the code already has

*   **Scope:** `record.json`'s `allocated` (line 311); refusal 3's parenthesis (line 326).
*   **Simplicity rationale.**
    *   **`allocated`.** The design defines it as "entry headings, and History's *Old* and *New*". G§6 allocation is headings and *Old* only (grammar line 256; `document.py:629–630`). It need not be stored at all: refusal 2 guarantees the file is the merged one, so the set is `allocated(now) − allocated(before.md)`, computed at undo time with the existing `Idea.allocated()`.
    *   **Refusal 3.** The list of citation kinds in its parenthesis restates `Idea.citations()` (`document.py:886–906`). It is better to name that function and add the one case it does not yield. `citations()` skips refs with no entry (`if r.entry is not None`), so `forked to: IDEA-012` must be checked separately for an undo that removes a new idea.
*   **Recommendation.** Drop `allocated` from `record.json` and compute it. In refusal 3, write "every citation `Idea.citations()` yields, plus `forked to` lines naming the idea". The writer needs no second list to keep in step with the grammar.

### 20. Low: `--expect` on `undo` checks nothing that refusal 2 does not, and Part B has no size estimate

*   **Scope:** "Quick undo" (line 322); "The commands" (line 421); Alternative A (line 473).
*   **Simplicity rationale.**
    *   **`--expect`.** The preview's `digest` is always `after_sha256`, because refusal 2 refuses any other digest. So `--expect` on apply repeats refusal 2. It is harmless and mirrors `merge`, but the agent must thread a value that can never differ.
    *   **No size estimate.** Devon's test for the rewrite is size: the rejected draft is put at "about 1,000 to 1,200 lines". The design gives no comparable estimate for the new Part B, so the claim that it is smaller cannot be checked. By its parts (a new `merged.py`, edits in seven modules, eight to eleven grammar changes) a rough estimate is worth stating.
*   **Recommendation.** Keep `--expect` only if uniformity with `merge` matters to the skill, and say so. Otherwise apply with `--approved-by` alone. Add one line under Alternative A: "Part B as designed here: about N lines of code and M of tests".

---

## Sections that are fine

*   **Parts of Part B.** "Two tools" (its table agrees with the prose). "What a merge changes" (checked against `staging.merge`). "Approval" and the decision that a quick undo takes `--approved-by`. "Security and privacy". The Risks rows for undo after a push and for lost work. Alternatives B, C and H.
*   **Part A.** "The check reviewer", "Reviewer files", "The reviewer agents" and "Starting the reviewer", apart from finding 15. The `SKILL.md` references (`:244`, `:251`, `:258`, `:406`) and `review.py:49`, `:647–649` and `:1075` match the code.
*   **Non-Functional Requirements, Phase 0 and Phase 1.** Consistent with Part A's goals.

## Summary

Part B now matches Devon's two uses and is clearly smaller than the rewind it replaces. But the claim that "what rested on a withdrawn entry is handled by the rules that already handle an entry that stops standing" does not survive contact with the grammar. Invariant 11 refuses any withdraw of an entry that set another aside, and invariant 12 breaks in another idea when a taken-down entry is withdrawn (1). The lists of where an entry is "gone" (fix kind (b), risks, Flaw targets) lack `withdrawn`, so a contradiction on a withdrawn entry can only be rejected (3). The quick undo has two correctness gaps. It frees numbers that other staging files may still cite, and a re-merge then gives them to different content without any signal (2). And restoring the check record whole rewinds its counters and running check (4). The merge's write order has two crash windows (5). For simplicity, the design would lose nothing by:

*   accepting `withdraw` only in staging files (16);
*   dropping the by-import generator, so that `record.json` lives and dies with the copies (17);
*   writing the record before the merge instead of the `.tmp` protocol (18);
*   computing `allocated` instead of storing it (19).

**Findings: 20 in all. High: 2 (1, 2). Medium: 7 (3, 4, 5, 6, 7, 16, 17). Low: 11 (8–15, 18–20).**
