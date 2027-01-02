# Review, round 5: `idea-sources.md` (release 5): a reason in place of the quote

*   **Reviewed:** commit `016efa4`, the whole spec, with the weight on what changed since `c5545ff`.
*   **Date:** 2026-12-26
*   **Lenses:** the hostile reader and implementation readiness, in one report.
*   **Checked against:** `apply.py`, `staging.py`, `stagingfile.py`, `report.py`, `merged.py`, `review.py`, `SKILL.md`, the standards, a run of today's writer in a temporary folder, and Team Mind at `7403440`. "Line n" is a line of the spec.
*   **Not raised:** no quotes, a reason on each citation, one source cited many times, what a pin is, no sidecar files, the scope.

**Result:** no Blocker, 7 Major, 6 Minor. The quote is gone from the design itself, and the new form is simpler to read and to parse. The Majors are almost all in one place: which citations are still compared. `in place of <passage>` names a set of citations loosely, and three further rules (own hash, later date, the match) try to repair that. Naming the replaced citation exactly removes those rules and closes N5-2, N5-3 and half of N5-5.

## Major

### N5-1. When a new reason may be recorded has three answers, and two of them leave it out

*   **Where:** "Citing again", last paragraph (line 358), against "One source, many citations" (lines 320 to 324); Phase 4 (lines 930 and 931); G§3 and G§12.
*   **What goes wrong.**
    1.  Line 324: a passage is "already imported" only when the entry cites it **for that reason**, so another reason gets a `cite`. Line 358: on a second import the agent stages a `cite` "**only** when its citation is `not pinned`, `changed` or `passage gone`", and "entries whose passages are as they were get none". Case: `Limits` is unchanged, and at the second import the agent sees that it also backs I-4 for a second reason. Line 324 says cite, line 358 says no. The same goes for another passage of that document.
    2.  Today's rules say what a `cite` is for: G§3 ("another source says the same as this entry"), G§12, and the idea standard ("`cite` … only when the source makes the same claim as an entry"). The spec's own second citation on I-4 ("The same line sends a job that still fails to the queue, so three really is the end") is not the same claim. Neither the grammar changes nor Phase 4's list touches these rules. An agent that follows them does not stage it, and a check reviewer that does reports it, which holds up the merge.
    3.  The skill's table also has the row "is a passage staged in another staging file for the same target: nothing". That too leaves out a second reason. Line 324 changes only the "already imported" row.
*   **Fix.** Line 358: limit it to a `cite … in place of`. Add to "Changes to the grammar" and to Phase 4's list one sentence for the three old places: a `cite` is for a passage the entry also rests on, and its reason says how. Add "for that reason" to the table's other row.

### N5-2. Within one import, one new citation can take the place of another new one

*   **Where:** line 354: "It takes the place of every citation above it in the entry that names that source and that passage, except one with the new one's own passage **and** hash."
*   **Case.** I-4 cites `Limits` for reason A and for reason B. The section is rewritten. A still rests on the section; B now rests on one line. The import holds:

    ```text
    C-1 · cite I-4 · S-new1, Limits · in place of Limits · A
    C-2 · cite I-4 · S-new1, line 14 · in place of Limits · B
    ```

    C-2 takes the place of everything above it that names `Limits`. That includes C-1, whose passage is not C-2's own. So reason A is no longer compared, a moment after the person said that it holds. In the other order both survive. The advice to cite the narrowest passage makes the case an ordinary one. The tests only have the same passage for both.
*   **Fix.** Let `in place of` name the citation it replaces, as it is written: `in place of S-1, Limits sha256:<16 digits>` (no hash for one that is `not pinned`). It takes the place of the citations above it with that source, passage and hash. C-1 has another hash, so it stays. The exception for "own passage and hash" goes. Add the case to the tests, in both orders.

### N5-3. The rule for a late merge never applies, because a `cite` is dated on the day of the merge

*   **Where:** line 356 ("A citation never takes the place of one with a later date, which matters when an older import is merged late"); lines 461 and 469 (the day a citation read the source); the tests at lines 900 and 915.
*   **Evidence.** A `cite` has no date (its production at line 541 has none). The writer dates the note when it is applied (`_cite`: `run.today`; `merge`: `clock.today()`). I staged a `cite` on 2026-12-17 and merged it on 2027-01-20 with today's writer: the note says `2027-01-20`. The spec does not change this.
*   **Case.** IMPORT-005 reads `Limits` on 3 January, and IMPORT-006 on 5 January, after another edit. Both hold `cite I-4 … in place of Limits`. IMPORT-006 is merged on the 5th, IMPORT-005 on the 6th. The late note is dated the 6th, so it replaces the good one. I-4 is `changed` again although it was answered. "as read on" in the view, the day in the result, and the warning's comparison of days are wrong in the same way. Two imports read on one day are not told apart even with the right dates.
*   **Fix.** Date the note with the day in the source's `*read:*` line, and say so. With N5-2's form the date rule itself can go: the writer refuses an `in place of` whose citation the target, as it is before this import, no longer compares. IMPORT-005's change is then blocked, and the person drops it. (With the date rule alone, its citation would still be added, compared, and raised.)

### N5-4. Merging two entries silences the kept entry's own citation

*   **Where:** line 323 and G§5 (line 560), with line 354's "every citation above it in the entry".
*   **Case.**

    ```text
    I-4  S-2, Limits · h1 · "sets the cap"                  (now `changed`, not answered)
    I-6  S-2, Limits · h1 · "names the throttling"
         also in: S-2, Limits · h2 · in place of Limits · "still names the throttling"
    ```

    `merge I-6 → I-4` puts I-6's lines below I-4's. The `in place of Limits` now has I-4's own citation above it, and takes its place. The cap was changed, nobody said that it still holds, and it is never raised again. A merge of entries can be recorded directly, with no staging and no view, so line 354's promise ("none is lost unseen") does not reach it. N5-2's form does not help: the hash is the same.
*   **Fix.** Refuse the merge when a line it carries over would take the place of a citation of the kept entry that is still compared, and name the way out: merge the other way round (`I-4 → I-6`), or cite the kept entry again first. One test.

### N5-5. Two ordinary answers cannot be written down, so they are raised for good

*   **Where:** "There are three answers" (lines 344 to 348); line 354 ("that names that source"); line 418; the Non-Goal at line 81; the risk rows at lines 769, 770 and 775.
*   **Case 1: the document has another source by now.** `docs/a.md` is S-1. It is moved, and imported again without `same as`: it becomes S-5. S-1 is `gone`, in the first row of the table at line 471. The advice is to cite the entries again from S-5. But `in place of` reaches only citations of the same source, so S-1's stay compared, and `same as` is refused since the address is S-5's. `idea check`, and every confirmation that rests on them, says `gone` from then on. A branch that was merged ends the same way (line 418 says so).
*   **Case 2: the entry stands, but not on this passage.** I-4 rests on S-2 and on S-3. S-2 no longer says it; S-3 does. "It still holds" asks for a new reason for S-2 that does not exist. "It no longer holds" supersedes an entry that is right. Leaving it means `changed` in every `idea check`. "Each citation stands by itself" makes this a normal case.
*   **Fix.** Let `in place of` name a source as well (N5-2's form does): `S-5, Limits · … · in place of S-1, Limits … · <reason>`. For case 2, S-3 is cited again in place of S-2's citation. Add it as a fourth answer: "It holds on something else." The sentences that accept the noise at lines 81, 418 and in the risks can then go.

### N5-6. How a staged entry carries its second citation has two answers

*   **Where:** line 320 ("each further one is added with a `cite`, which can name a staged entry too") against line 545 ("The provenance **and the notes** of a staged entry are those of 2, with a `staged-citation`"); line 406; line 642.
*   **Evidence.** Today a report refuses `*also in:*` on a new entry ("use **cite** on the entry"; tried), and G§10's `new-tail-line` has no such line. The spec does not change it, but line 545 reads as if it were allowed.
    *   With `cite` only, line 642 ("Several citations of one passage **by one item**") never applies: each citation is an item of its own. I-new1's second reason is then shown as `C-3`, after all the entries and perhaps on another page. `idea passages IMPORT-004 I-new1` does not show it. Replacing I-new1 leaves it behind, and dropping I-new1 is refused until C-3 is dropped too.
    *   Repeating "a whole citation the target has, unchanged" through `cite` needs a form with a date, which only a comment gives.
*   **If left:** the parser, the staging file and the view are built on a guess, for the feature the owner asked for by name.
*   **Fix.** Allow `*also in:*` lines on a staged entry, and keep `cite` for entries of the target. An item then holds all its citations: shown together, replaced and dropped together. The comment at line 542 goes. Name `new-tail-line` in the list of changes to G§10.

### N5-7. A changed line counts as `moved` when the same text is also somewhere else

*   **Where:** the states, line 336: `moved` comes before `changed`, and applies when "exactly one **other** run of as many lines has the hash"; line 126; line 474.
*   **Case.** An entry cites `line 12`, `  timeout: 30`, of a settings file or a table. Line 40 has the same text under another heading, and always had. Line 12 is changed to `60`. Exactly one other line has the hash, so the state is `moved` to line 40. It counts as unchanged: it is not raised at session start or by `idea check`. Before a confirmation the agent is told that it only moved. The passage changed, and the writer says it did not. With the quote gone nothing else catches it, and a citation of one line is what the narrowest-passage rule leads to.
*   **Fix.** Refuse at staging a line range whose text is in the document more than once, as is done for a heading or timestamp that is there twice: "cite more lines". Add it to the refusals and the tests.

## Minor

### N5-8. The passage "as it is now" can be unrelated text, and nothing says so

*   **Where:** lines 337, 344 and 656; Phase 0, line 887.
*   **Case.** An entry cites `lines 10–20`. Ten lines are added above, and a word in the passage is changed. The state is `changed`, and the text now is what stands at lines 10 to 20: another paragraph. The person, or a teammate with no copy, judges the reason against it and concludes that the source no longer says it. Before, the quote gave the place.
*   **Fix.** For a line range that is `changed`, the view says after `now`: `what is at these lines now; the passage may have moved`. One sentence in the skill: look for it in the document before saying what you think.

### N5-9. A correcting entry cannot repeat a citation that took the place of another

*   **Where:** line 406 ("word for word"), Invariant 16 (line 548), the production of `provenance` (line 522).
*   **Case.** The live citation of I-4 is an `also in` with `in place of Limits`. I-new1 corrects I-4 and is to carry it. As a provenance it cannot hold `in place of`, so it is not word for word. As a note, Invariant 16 refuses it unless the replaced citation is repeated above it.
*   **Fix.** "A repeated citation leaves out its `in place of`." The new entry then carries the live ones only. Say that a note may become the provenance.

### N5-10. What session start remembers is per passage, and the state is per citation

*   **Where:** line 478.
*   **Case.** I-4 cites `Limits` twice: before an edit (now `changed`) and after it, for another reason and without `in place of` (`as read`). The memory holds one record for "a passage of an entry", and "it leaves the file when it is `as read` again". By the second citation it is. So it leaves, and is named again at every session. Also, for a name that is in the document twice by now, "the hash the passage had then" is two hashes.
*   **Fix.** "It leaves the file when no compared citation of it is `changed` or gone. When the name is there more than once, all the hashes are kept."

### N5-11. Phase 0's second and third measures have nothing to measure

*   **Where:** lines 884 to 887.
*   **Evidence.** The reports are written from three documents of release 2. The ten real edits are of "such documents from git", which are other documents, with no citations to compare. The transcript in release 2's fixtures was never edited since it was added. Nothing says how many changed citations are needed: ten edits, most of them elsewhere in the document, may give five. Then "fewer than one in ten" cannot be seen and one case moves "90% agree" by 20 points. OQ6's likeliest trouble, how often the notice is noise, is decided on this.
*   **Fix.** Start from the edits: take ten documents in git with a real edit, have the reports written from the text before it, and add edits until 30 citations are `changed` or `passage gone`. Keep the three documents for the first measure.

### N5-12. A leftover of the quote stays in the skill

*   **Where:** Phase 4, lines 930 and 931.
*   **Evidence.** The advice "Add a short quoted phrase in the body where the source may be edited later" is removed from the idea standard only. The skill gives it too, in "Importing a source", step 5. Step 5 is in Phase 4's list, without this point.
*   **If left:** the agent goes on writing quotes into bodies, which the owner decided against and which commits source text.
*   **Fix.** Name the skill's step 5 beside the standard.

### N5-13. New rules without a test

*   **Where:** Phase 2's and Phase 3's lists.
*   **Missing:** two `in place of` of one import with different new passages (N5-2); a `cite` merged on a later day than it was read, and its date (N5-3); two entries merged where one has an `in place of` (N5-4; the list only has a merge without one); a second reason for a passage that is as it was, at a second import (N5-1); the text of a cited line being in the document twice, before and after an edit (N5-7).
*   **Fix.** Add the five.

## Checked and not raised

*   **Leftovers.** No quote, `words gone`, 12 lines, 120 characters or comparison by entry is left in the spec's design, its CUJs, risks, sizes and phases, or in the brief, the roadmap and `team-mind-brief.md`, apart from N5-12. What remains is history (Settled, Alternative O) or another sense of the word (line 668, Alternative G).
*   **The examples** parse one way only. Field count tells a reason that starts with `in place of` from the real thing. The hash of line 41 is right (`8888630012b156cb`).
*   **Nothing in today's code joins citations.** Two equal `cite` lines on one entry gave two `also in` notes, in the staging file and after the merge. Today's entry merge drops the removed entry's `imported` provenance; G§5's change covers it.
*   **Orders that hold.** A quick undo puts the file back whole. A match that changes between staging and merging is computed again. Two staged sources with one address keep all their citations, and are compared with the last text. A text that goes back to what it was is `as read` again.
*   **A renamed heading** is `passage gone`, and `in place of` the old name works, also for a migrated citation with free prose as its passage.
*   **What a new reading changes:** after the merge, by citation, with none for an entry that is superseded or a citation that is replaced. It is decidable.
*   **The passage view.** `idea passages IDEA-NNN` always names its entries, so it is never cut; the 20 lines apply to an import only. The rule on tracked files shows no text that an address in an idea file could point to, and still allows a passage that has the hash.
*   **Part C.** The table holds at `7403440`: passages by meaning with the rating taken into account, five by default, with URI, metadata, tenant and id; `get_full_document` gives the sent text, or reads the source again, and can give several texts; no tool returns the content hash, semantic types or media type; HTML is refused at ingestion; `file://` is read on the server's machine. One exception to "never comes back empty": a store from before the search by meaning gives an error that says to rebuild it. The agent would pass that on. OQ4 and Phase 0's bar (8 of 10) give a decision.

**Verdict:** the change is sound and the quote is gone, but the spec is not ready to build from until the rule for which citations are still compared is fixed: 0 Blocker, 7 Major, 6 Minor.
