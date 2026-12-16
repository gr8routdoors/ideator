# Round 3: design critic review of the changed sections (a37ac05)

Reviewer: EGM Design Critic (REVIEW mode). Standard: `.claude/skills/egm/resources/document_standards/feature-spec-standard.md`. Target: `docs/designs/idea-import.md` at `a37ac05`, the sections listed in `round-3/changes.md`. I checked code claims against `plugins/idea/lib/idea/` and `tests/`, and grammar claims against `docs/designs/idea-grammar.md`. OQ1–OQ9 are taken as decided. Every line reference I spot-checked is correct: `apply.py:37`, `:53–58`, `:70`, `:216`, `:270`; `store.py:61`, `:69`, `:97`, `:110–111`, `:136`, `:332`, `:453`; `check.py:141–144`, `:169–172`, `:193`; `document.py:31`, `:235`, `:424`, `:487`, `:595–611`, `:769–770`; `index.py:15–26`, `:48`; `report.py:288–291`, `:321`; `status.py:19`, `:65`; `tests/test_grammar.py:25`, `:48`, `:76`; `test_hooks.py:49`; `test_store.py:132`. With `assumption` added to `KIND_WORDS`, `test_links_match_grammar` would parse the new `invalidates` row as the design says.

**Counts:** Blocker 0 · Major 3 · Minor 8 · Nit 5.

---

## Major

### M-1. Merging away the invalidating entry silently breaks invariant 12 in the resolved idea

*   **Scope:** grammar items 5 and 9 (merge row, invariant 12); "Conflicts with a resolved idea"; Phase 1, steps 4–6.
*   **Problem:** G§5 *merge* drops the removed entry's tail. Grammar item 5 makes one exception, `also in` notes, and step 5 implements only that. Take a later reconciling `**merge I-4 → I-5**` in IDEA-012 after CUJ 12. It removes I-4 and its `*invalidates:* A-2 in IDEA-003` line. A-2's `*invalidated by:* … I-4 in IDEA-012` now follows forward to I-5, which carries no `invalidates` link, so invariant 12 fails, but only in IDEA-003. G§10 step 8 and `apply_report` check invariants "for this idea" (`apply.py` step 8 runs `check_idea` on IDEA-012 alone). IDEA-012 has no `invalidated by` note and no orphan link, so the merge is accepted. Nothing catches the break until someone runs `idea check IDEA-003`. Release 1's analogue, invariant 11 for a `kills` carrier, cannot slip through this way because both sides are in one file. The cross-file split is new, and the tests in step 6 do not cover it.
*   **Fix:** In grammar item 5 and step 5, carry the removed entry's `invalidates` links over to the kept entry, as `also in` notes are carried. Invariant 12 then holds by following forward. The alternative is to refuse a merge whose removed entry carries `invalidates`. In either case, have step 8 also check invariant 12 on every idea named by an `invalidates` link that the report removes or moves. Add a step 6 test: merging the invalidating insight keeps invariant 12 in both files, or is refused.

### M-2. Pruned questions of a resolved idea are lost when their answer is invalidated

*   **Scope:** grammar items 5 and 9 ("When an answer stops standing", invariant 8's exception); "Conflicts with a resolved idea"; Phase 1, step 5 (step 6 reopening); step 6 tests.
*   **Problem:** G§5 says "Pruned questions are not lost". The writer re-adds a pruned question when a report makes its answer stop standing ("it stood before the report and does not after it"). Resolved ideas often hold pruned questions, pruned before resolution to save space. When `invalidate` takes down the entry that answered one:
    *   at the `invalidate` write, steps 5–6 run only on the active idea, and the resolved copy may change only by a note and a Resolution line;
    *   after `restore`, the answer already did not stand before the next report, so the re-add rule never fires;
    *   step 5 extends only *reopening*, of questions still under `Resolved`;
    *   invariant 8 does not look at pruned questions, so `idea check` gives no warning.

    The question disappears for good. This is the restore path the change list says it covers, and only resolved questions are covered.
*   **Fix:** Extend the re-add rule (G§5 "Pruned questions are not lost", G§10 step 6, `apply.py`'s re-add loop): at a report to the question's idea, also re-add a pruned question whose answer, followed forward, carries an `invalidated by` note and that has not been re-added yet. The existing `readded_from` check already prevents a second re-add. Have `idea check` warn on such a pruned row in a resolved idea. List these questions in the `invalidate` result next to `rested_on_by`, so the agent can tell the person. Add a test for restore followed by a report that re-adds the question.

### M-3. Conflicts with an option, question or risk of a resolved idea have no way to be settled

*   **Scope:** OQ9; "Keeping an idea consistent" (rules bullet); "Conflicts with a resolved idea"; grammar item 4 (`invalidates` "Points to"); "Gates" refusal message; CUJ 12 step 2; skill step 16.
*   **Problem:** The open-conflict rule counts any standing pair across an active and a resolved idea, because `contradicts` is allowed on and to any kind. But `invalidate` accepts only a requirement, assumption, insight or conclusion as its target, mirroring G§5's `invalidated` move. Suppose the resolved side is a standing option ("rely on the vendor's deduplication"), a question or a risk. Then:
    *   the active idea cannot confirm or resolve;
    *   the refusal message tells the agent to use `invalidate`, which is refused for that kind;
    *   the remaining ways out are taking down the active side even when it is right, restoring the old idea (rejected in OQ9), or archiving the whole old idea as superseded.

    The design does not carry out OQ9's "the person settles it by naming what changed" for these kinds, and does not say the gap exists.
*   **Fix:** Choose one rule and state it:
    *   let the cross-idea change also take down an option or question of a resolved idea (a *kill from another idea*, with the same note), and say what happens with risks; or
    *   leave pairs whose resolved side cannot be invalidated out of open conflicts; or
    *   name restore as the path for those kinds, and add the resolved-idea hint to the refusal only when the resolved side is of an invalidatable kind.

    Add a test for a conflict with a standing option of a resolved idea.

---

## Minor

### m-1. "One write" across two files is not atomic, and a half-done write has no repair

*   **Scope:** "Conflicts with a resolved idea"; step 5 (`record` saves `others_written`); Concurrency NFR; Risks ("A write reaches into a resolved idea").
*   **Problem:** `Session.save` writes each file atomically, but in sequence. If the second save fails (a crash, a full disk, a read-only file), the first file stays written. `digests.record` runs only after the `writing()` block exits normally (`store.py:110–111`), so it is skipped. The first file then:
    *   reads as "changed outside the writer";
    *   fails invariant 12, so `adopt` refuses it (`store.py` `adopt` runs `check_idea`).

    If IDEA-012 is the half that was written, every later report to the active idea is refused at step 8. For the same two-file pattern, release 1 has `fork --repair`; this design has nothing comparable, and the Risks row says "written under one lock" as if that made the write atomic.
*   **Fix:** Save the resolved idea first. A missing link in the active idea is easier to repair than a missing note, and the active idea is the one people write to. Add a repair path, for example `idea record` refusing with a hint to run `idea invalidate --repair IDEA-NNN`, which appends the missing half. State the limit in Risks.

### m-2. A stale `others` list can refuse a confirmation that the same report settles

*   **Scope:** step 5 (`apply_report(…, others=…)`, `other_linking`); "Gates" bullet ("a report that settles a conflict may confirm a conclusion in the same write").
*   **Problem:** `record` computes `others=other_linking(…)` from parsed files before `apply_report` runs. `invalidate` puts a *copy* of the resolved idea behind `load`, but the `others` list keeps the original object. If the resolved idea's own entry carries the `contradicts` link into the active idea (possible for links written before resolution, or under release 1), `open_conflicts(load, others)` still sees A-2 standing in the stale object. It then refuses a confirmation that the same report made valid.
*   **Fix:** Resolve `others` through `load` after step 4, or replace any invalidated idea in `others` with its copy. Add a test where the link is on the resolved side and the same report has `invalidate` plus `confirm`.

### m-3. Invariant 8's exception misses an answer that falls through a `supersedes` chain

*   **Scope:** grammar item 9; step 4 (`answer-gone` covers "an answer in this idea that has an `invalidated by` note").
*   **Problem:** `answer_entity_stands` (`document.py:487–502`) treats an answer that has been superseded as standing while its superseder stands. If `invalidate` targets the superseding insight, the resolved idea's question loses its answer. But the answer entity itself has no `invalidated by` note, so the exception does not apply and invariant 8 fails. `invalidate` is then refused, with nothing written, under "when IDEA-003 would break an invariant". The person cannot settle the conflict, and the refusal does not say why.
*   **Fix:** Word the exception as "an answer that no longer stands because an entry on its chain has an `invalidated by` note", and test that case.

### m-4. The grammar change list leaves out parts of the grammar that `invalidate` changes, and the plan does not update `citations()`

*   **Scope:** "Changes to the grammar", items 4, 6, 7 and 9; Phase 1, steps 3–4.
*   **Problem:**
    *   G§10 "How a report is applied" is not amended. Step 4 now writes another idea, step 6 must reopen answers invalidated from another idea (and re-add, M-2), and step 8 must check the other idea's invariants. Plan step 5 does all three, but the normative grammar does not say so.
    *   G§4's list of citations, which invariant 4 relies on, does not gain the `invalidated by` note. Item 6 says the identifiers are citations, but G§4 is where citations are listed.
    *   In code, `Idea.citations()` (`document.py`, near line 528) yields only `reopened` and `set aside` notes, so invariant 4 would never check the new note's reference. Steps 3–4 do not mention this.
*   **Fix:** Add these G§10 and G§4 edits to items 4 and 7, and a step 3 bullet: `citations()` yields the `invalidated by` note's `Ref(entry, idea)`. Add a test that a note naming an unallocated entry fails invariant 4.

### m-5. `invalidate` does not require a recorded contradiction

*   **Scope:** "Conflicts with a resolved idea"; step 5 preconditions.
*   **Problem:** OQ9 frames `invalidate` as the way to settle a contradiction with a resolved idea. The writer, however, accepts it for any standing insight or assumption against any standing R/A/I/CN of any resolved idea, with or without a `contradicts` pair between them. This is the only write a closed idea accepts, and the only review is the active idea's quick check, whose bundle shows the old entry only as a linked entry.
*   **Fix:** Require a `contradicts` link, followed forward, between the subject and the target, written before or in the same report. Otherwise, state that none is required and say why. Add a test either way.

### m-6. Effects of the invalidation outside the old idea are neither reported nor flagged

*   **Scope:** "Conflicts with a resolved idea" (`"invalidated": [{"entry", "rested_on_by"}]`); "Changes to `idea check`".
*   **Problem:**
    *   `rested_on_by` lists only entries of the old idea. Entries of active ideas that rest on the invalidated entry, and their questions answered by it (which reopen only at their next report), are not listed.
    *   `resting_on_discarded` and `ref_gone` (`document.py`) test only for a `D` prefix, so an entry resting on an invalidated entry, in any idea, gets no `rests-on-discarded` information item.
*   **Fix:** List entries in other active ideas that rest on the invalidated entry or are answered by it. Extend `rests-on-discarded`, or add a sibling item, to cover entries with an `invalidated by` note.

### m-7. The Alternatives rule is not met for OQ9's mechanism

*   **Scope:** OQ9's "*Rejected:*" sentence; "Alternatives Considered".
*   **Problem:** The standard requires a concrete technical or scope trade-off for each rejected alternative. OQ9 rejects "a new status for a partly overturned idea" and "restoring the old idea to change it" without saying why. "Reasoning in the header" has a reason, in Devon's wording. The Alternatives section has no entry for the OQ9 design.
*   **Fix:** Give one line each:
    *   a new status: a new header value that release 1 would refuse, and new state transitions;
    *   restoring: reopens every resolved question, needs a full check and a new resolve, and gives up the resolved idea's record.

    Alternatively, add a short Alternative I.

### m-8. Upgrading can newly block active ideas, and Rollout does not say so

*   **Scope:** Rollout & Rollback; Compatibility; Risks ("Ideas stall with unsettled conflicts").
*   **Problem:** Release 1 allowed `contradicts` links of any age, including links into ideas that were later resolved. Under OQ7 and OQ9 these become open conflicts as soon as a team upgrades, so confirming and resolving in those active ideas stop working without warning. Compatibility only says that no release 1 *test* hits this.
*   **Fix:** In Rollout, say that release 2 may report open conflicts in existing ideas, including with resolved ideas. Suggest running `idea check` right after upgrading, and have the README's upgrade note mention it.

---

## Nit

*   **n-1.** The two refusal messages differ in where the parenthesis closes. "Gates" appends "; a side in a resolved idea is …" after "(invalidate, kill or supersede it)", but CUJ 12 step 2 puts it inside the parentheses. Tests in steps 6 and 18 assert this message, so pick one form.
*   **n-2.** Grammar item 5's G§7 row says "an entry of a **closed** idea", but only a resolved idea can receive the note. G§2's state diagram also needs `resolved --> resolved: invalidate from another idea`.
*   **n-3.** The drop rule ("Uncovered change", step 15 tests) lists moves, merges, `kills` and `supersedes`, but not a `C-n` `risk … → closed` or `→ happened`, which also removes a target entry that a drop would restore. Include it, or say why it is left out.
*   **n-4.** `status` already parses every idea file, resolved ones included (`status.py:64` loads each file before the active filter at `:65`). Step 10's "and the resolved ideas whose text links into one" can use those parsed ideas instead of a second `other_linking` scan per active idea, which repeats the file reads N times at session start.
*   **n-5.** With `--session`, step 8 brings the resolved idea's record up to date before the `invalidate` write and calls `write_counts` after it. The record then keeps `uncovered: true` until the idea is restored, and `idea check` lists that as information on every run. Say that this is expected for a closed idea, or leave the uncovered flag out for closed ideas.
