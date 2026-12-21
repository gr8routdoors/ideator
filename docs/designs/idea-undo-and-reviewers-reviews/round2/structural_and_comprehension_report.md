# Round 2: structural and comprehension review of `idea-undo-and-reviewers.md`

*   **Target:** `docs/designs/idea-undo-and-reviewers.md` (576 lines), the whole document, with weight on Part B ("Taking back a merged import") and the sections that point to it.
*   **Personas:** EGM `egm-structural` and `egm-comprehension` (`.claude/skills/egm/agents/`), Mode: REVIEW, read in turn.
*   **Standard compared against:** EGM's design-doc template (`.claude/skills/egm/skills/egm-draft/references/design_doc.md`), the feature-spec standard (`.claude/skills/egm/resources/document_standards/feature-spec-standard.md`), and the layout of the sibling specs (`idea-import.md`, `idea-hostile-review.md`).
*   **References checked:** every `G§n` against `idea-grammar.md`, every `I"…"` against `idea-import.md`, every `H"…"` against `idea-hostile-review.md`, every quoted section name inside the document, the standard's seven extract headings, round 4d's headings, the roadmap headings, and the `SKILL.md`, `hooks.py`, `review.py`, `staging.py`, `store.py` and `gitutil.py` locations the document cites (all of those code locations match).
*   **Severity:** high = the personas' Blocker, medium = Major, low = Nit.

## Comprehension paraphrase

### What this proposes

Release 4 does two things. First, consistency checks stop using EGM's comprehension persona: the plugin ships its own check persona (`standards/check-reviewer.md`, rewritten from hostile-reviewer round 4d), runs every reviewer as a plugin-defined `Read`-only agent instead of `general-purpose` to cut a quick check toward 25,000 tokens, possibly feeds checks an extract of the standard, and drops the EGM dependency, the brief and the "persona missing" state; the check persona must beat EGM on new blind-scored bundle sets before it ships. Second, a merged import can be taken back in two ways. A **quick undo** (`idea undo IMPORT-NNN`) restores, byte for byte, the idea file and its check record from copies the merge kept in `.imports/merged/IMPORT-NNN/undo/`, and hands the staging file and its record back; it writes no History, frees the numbers, and is refused when there are no copies (any later write to the idea deletes them), when the file's digest is not the merge's, when another idea cites a number the merge allocated, or when the staging file already exists. A **correcting import** is an ordinary staged import that uses a new directive, `withdraw E`, which removes a live non-Flaw entry from the file and leaves a `withdrawn` History row (`E → -`, with reason and old headline), so the number stays allocated; questions and Flaws resting on it reopen by the existing "stops standing" rules, other links end at the row, and Effects and `idea check` name the dependents. `idea stage IDEA-NNN --withdraw-from IMPORT-NNN` (from `record.json`) or `--withdraw-from <document>` (from `imported` provenance) stages one withdraw per entry the import created or the document supplied, followed forward, and lists without staging what it cannot or will not take back.

### How the existing system works, per this document

An idea is one Markdown file of numbered entries changed only by the writer through G§5 changes; identifiers are allocated once they head an entry or appear in History's *Old* column and are never reused; links are add-only and History append-only. An import is staged in a git-ignored, per-checkout `IMPORT-NNN.md`, reviewed and approved, then merged into its target as one reconciling report in one write, after which the staging file and its check record are deleted and a receipt is shown once. After every change a background quick check reads a bundle; full checks run at gates; findings gate. Release 3 added Flaws, proposed by the plugin's hostile reviewer and merged as an import. Today nothing takes a merge back, and the only tools to retire a bad entry are moves into `Discarded`, which keep the claim, count as movements and do not apply to every kind.

The paraphrase could be written for every section; no section is unreadable. The four questions the brief asks can be answered from the text, with the exceptions in findings 1, 3, 4, 5, 6 and 7.

## Findings

### 1. high: a withdraw of an entry whose `kills` or `supersedes` link set aside an entry of the same idea breaks invariant 11, which nothing changes

*   **Section:** Part B, "Correcting imports" (lines 372 and 378) against "Changes to the grammar" (lines 403–412) and G§11.
*   **What is wrong:** line 372 says such a withdraw is allowed and its effect is benign: "an entry set aside by a `kills` or `supersedes` link on the withdrawn entry stays set aside (nothing un-sets an entry, G§4), and `idea check` lists it as set aside by an entry that no longer stands". G§11 invariant 11 says "Every `set aside` note that names an entry of this idea names an entry that, followed forward, carries a `kills` or `supersedes` link to this entry". After the withdraw the note names an entry that follows forward to `-`, so invariant 11 fails, and G§10 step 8 refuses the whole report. "Preconditions" (line 378) lists only invariants 9 and 12 as reasons a withdraw is refused, and "Changes to the grammar" amends only invariant 5. So the document says three different things: allowed with an information line (372), refused (by the grammar as it stands), and not refused (378).
*   **Fix:** decide which is meant. If allowed, add a ninth grammar change: "G§11, invariant 11: … or names an entry whose identifier, followed forward, ends at a `withdrawn` row", and name the `idea check` information line in change 7. If refused, add invariant 11 to the refusals at line 378 and to `--withdraw-from`'s skip list (line 393), and replace the bullet at line 372.

### 2. medium: "Changes to the grammar" does not list every grammar rule the withdraw relies on, and defers a legality rule to this design

*   **Section:** "Changes to the grammar" (lines 403–414), with "Correcting imports" (lines 368–378).
*   **What is wrong:**
    *   Change 1 says "Its preconditions are those of 'Correcting imports'". The grammar's own "Who owns what" (G, line 12) says the grammar owns "which changes are legal" and "Each rule lives in one of the two documents only"; after release 4 the normative grammar would point at a design document for a precondition.
    *   A reopened question gains `*reopened:* <date> · answer now <identifier>` (G§5); when the answer ends at a `withdrawn` row there is no identifier to name, and no change says what the note reads.
    *   G§3 defines a risk's threatened entries as **gone** when they end "at a discarded entry or a closed risk, or the chain passes through a `pruned` row", and a Flaw's fix of kind (b) as a target that "no longer stands (discarded, set aside, invalidated …, a closed risk, or gone through a `pruned` row)". Neither list gains a `withdrawn` row, so a reader cannot say whether a risk threatening only withdrawn entries is reported, or whether a contradiction one of whose targets is withdrawn is fixed by kind (b) or stays open and gates resolving (line 374 implies the latter for `targets`).
    *   The list runs G§5, §6, §7, §9, §10, §11, then G§4, then §13; G§4 is out of order.
*   **Fix:** write the preconditions into change 1 itself (live, not a Flaw, reconciling only, refused by invariants 9 and 12 and whatever finding 1 settles). Add changes for the `reopened` note ("answer now withdrawn" or `-`), for G§3's "gone" and kind (b) lists (state whether a `withdrawn` row counts), and put the G§4 item first. Update Phase 3's "the eight changes" to the new count.

### 3. medium: what happens to check records and running checks during a quick undo is unclear, and `--session` on `undo` contradicts the restore

*   **Section:** "The commands" (line 427) against "Quick undo", "Applying" (lines 345–354), and "What a merge changes" (line 299).
*   **What is wrong:** line 427 says "`undo` takes `--session` as other writing commands do, so the check records it restores are brought up to date first". Applying step 2 then overwrites the target's record with `target-record/` and step 3 restores the staging record from `staging-record/`, so bringing them up to date first has no visible effect, and the reader cannot tell what `--session` is for here. The table at line 299 says the merge leaves "a prepared check" in the target's record, which the skill runs in the background; if that check is still running or arrives after the undo, its `findings --record N` names a check the restored record does not hold. Nothing says whether the undo refuses, waits, or how the late result is recorded (the document says this only for withdrawn entries, line 380). Step 4 recomputes `counts.json` "for every other idea the merge rewrote counts for", but `record.json` (line 311) lists no such ideas.
*   **Fix:** state what `--session` does for `undo` (for example: it marks the merged file's running check lost before restoring, then restores). Add to "Quick undo" what happens to a check of the merged target that is running or finishes later (refuse while one is running and young, as gates do, or record a late result as `incomplete`). Add `counts_written` (the other ideas) to `record.json`, or say the undo derives them from the merged file's contradictions.

### 4. medium: CUJ 21 shows `--withdraw-from <document>` listing Flaws that "Generated correcting imports" does not list

*   **Section:** CUJ 21 step 2 (line 137) against "Generated correcting imports" (lines 386–393).
*   **What is wrong:** CUJ 21 says the command "lists the Flaws it does not withdraw (FL-2 targets one of them; Flaws are rejected, not withdrawn)". The skip list's Flaw item (line 392) is "Flaws, for the person to reject if they rest on the import", which reads as Flaws the import created (record form). In the document form no Flaw can match, since every Flaw has `reviewed` (or `derived`) provenance, never `imported` (G§11 invariant 13). The list CUJ 21 shows, Flaws that *target* an entry being withdrawn, is a different list that the section never defines.
*   **Fix:** split the bullet at line 392 into two: "Flaws the import created (record form only), for the person to reject" and "open or accepted Flaws whose targets include an entry staged for withdrawal, for the person to reject or keep". Also say whether Effects reports such a Flaw under the withdrawn entry's `linked from`.

### 5. medium: `--withdraw-from <document>` does not say how `also in` notes are treated

*   **Section:** "Generated correcting imports" (line 386).
*   **What is wrong:** the document form stages a withdraw "for every live entry, other than a Flaw, whose provenance is `imported` from that document". An entry whose provenance names the bad document but that carries an `also in` note from another source (G§3: "Another source says the same as this entry") is still withdrawn, although another source supports it. An entry whose provenance names a good source and carries an `also in` note from the bad document is untouched, though the note now cites a draft. A reader cannot say what the command stages in either case.
*   **Fix:** add both cases to the skip list or the rule: for example, list rather than stage an entry that has an `also in` note from another document, and list entries whose `also in` notes name the document, for the person to decide.

### 6. medium: the skill's step 3 and CUJ 20 disagree on when to quick-undo

*   **Section:** "Taking back an import, step by step (the skill)", step 3 (line 433) against CUJ 20 (lines 128–132) and the Overview (line 26).
*   **What is wrong:** step 3 says a correcting import is used "whenever the person says entries are wrong rather than asking to undo". In CUJ 20 Devon says "Fix that import" because two insights overreach and a requirement is wrong, which is a statement that entries are wrong, yet the agent quick-undoes; the Overview calls the quick undo "the simple way to revise an import". A new reader (or an agent following the skill) gets the opposite answer from step 3.
*   **Fix:** reword step 3: "A correcting import when no quick undo is listed, or when the person wants the mistake kept on record (for example because the idea was shared). While a quick undo is listed and the person asks to fix or revise the import, offer the quick undo and then edit the staging file, as in CUJ 20."

### 7. medium: the `withdrawn` finding status is defined only for a merge, though `withdraw` may be sent in any reconciling report

*   **Section:** "Correcting imports", "Findings on a withdrawn entry" (line 380), against Non-Goals (line 75) and the decision at line 108.
*   **What is wrong:** line 380 says "At the merge, every finding … whose subject is a withdrawn entry gets a new status, `withdrawn`, with how "IMPORT-010 merged"". Lines 75 and 108 say an ordinary reconciling report may also send `withdraw`. For such a report the reader cannot say whether findings on the entry become `withdrawn` or fall back to `dismissed` (`review.py:1075`), which line 380 says would mislead later reviewers.
*   **Fix:** write the rule for every write that applies a withdraw: "When a write withdraws an entry, every finding … gets the status `withdrawn`, with how naming the import merged or `report`".

### 8. medium: the terms the withdraw rules turn on are not defined in this document

*   **Section:** "Terms" (lines 40–47) and "Background" (lines 31–38), against "Correcting imports" and "Generated correcting imports".
*   **What is wrong:** the withdraw rules depend on three distinctions that a reader new to the project cannot make from this document:
    *   **live** versus **standing**: "`withdraw E` needs a live entry of the target, under any section" (line 378) and "the preview names every standing entry that links to it" (line 376). The difference (live includes `Discarded` and set-aside entries; G§3, line 85) decides whether a discarded entry can be withdrawn and whether a discarded linker is named. Neither word is defined here.
    *   **reconciling report**: "accepted only in a reconciling report" (line 378), "an ordinary reconciling report" (line 75). Background says a merge applies "one reconciling report" but never what makes a report reconciling (G§10 "Who may send what").
    *   **Effects**: the staging file's written-out "what the merge would do", which carries the dependent list (lines 126, 166, 343, 376, 412) and is never defined here (the hostile-review spec's Background does define it).
*   **Fix:** add three Terms entries: "**Live / standing** (G§3): live while it heads an entry, anywhere, `Discarded` included; standing when live and not discarded, set aside or invalidated", "**Reconciling report** (G§10): a report sent after reading the whole file, the only kind that may change what is already in it or record a decision; a merge is applied as one", and "**Effects** (G§13): the section of a staging file in which the writer states what the merge would do".

### 9. medium: "Reviewer files" and "The reviewer agents" disagree on what a full check reads

*   **Section:** "Reviewer files" (lines 215 and 222) against "The reviewer agents" (line 241).
*   **What is wrong:** the tree says `idea-standard.md` is read by "hostile reviews; full checks if Phase 0 keeps it", and line 222 says "for checks they name `check-standard.md` (or `idea-standard.md`)", both implying a full check may read the extract. Line 241 says flatly: "A full check and a hostile review read the whole standard."
*   **Fix:** pick one. If full checks always read the whole standard, change line 215 to "(hostile reviews and full checks)" and line 222 to "for quick checks … `check-standard.md` (or `idea-standard.md`), for full checks `idea-standard.md`".

### 10. medium (structural): the architecture sits outside "Technical Plan (Architecture)"

*   **Section:** heading hierarchy, lines 151–449.
*   **What is wrong:** "Technical Plan (Architecture)" (H2) holds only two tables ("What changes", "Who implements each part"). The architecture itself is in "Part A: the plugin's own reviewers" and "Part B: taking back a merged import", which are H2 peers of the Technical Plan rather than inside it, so the document's outline reads Technical Plan, Part A, Part B, Risks. The EGM template and the feature-spec standard expect the proposed architecture under the Technical Plan heading.
*   **Fix:** demote "Part A" and "Part B" to H3 under "Technical Plan (Architecture)" and their subsections to H4 (or rename the H2s "Technical Plan, Part A: …" and "Technical Plan, Part B: …"). Update the quoted section references, which use subsection names only and so do not change.

### 11. medium (structural): the Detailed Implementation Plan does not name files and tests as the template and the sibling specs do

*   **Section:** "Detailed Implementation Plan", Phases 2–4 (lines 549–568).
*   **What is wrong:** the template's "Target Files to Create/Modify" asks for each file with "(Create | Modify)", and `idea-import.md` and `idea-hostile-review.md` give each step a `#### n. <file> (Create|Modify)` heading. Here Phase 1 names its test files, but Phase 2's and Phase 3's long test lists ("Tests: for one merge of every kind of change …", "Tests: a withdraw of each kind and section …") name no test file, and only `merged.py` is marked new; whether undo gets `tests/test_merged.py`, `tests/test_undo.py` or goes into `tests/test_staging.py` is left to the builder. Phase 4 does not list `idea-plugin.md`, though the grammar says the plugin design owns commands and `idea undo` is a new command (G line 12).
*   **Fix:** give Phases 1–4 numbered `#### n. <file> (Create|Modify)` steps, as release 3 does, naming the test files for Phases 2 and 3; add `idea-plugin.md` (or `idea-import.md`, whichever owns the command table) to Phase 4's "Changed in release 4" list.

### 12. low: references that do not resolve as written

*   **Section:** header (line 7), "Quick undo" (line 358), "Open Questions" (lines 83, 89), Alternative D (line 487), Phase 5 (line 572), and the `I"…"` uses.
*   **What is wrong:**
    *   `H"Staging the review"` (line 358): `idea-hostile-review.md` has no such heading; the nearest is step 3, "**Stages the review**", of "The hostile review, step by step".
    *   The header defines `I"<heading>"` as "a section of `idea-import.md`", but `I"`merge`"` (lines 36, 293, 343) and `I"Reviewer files"` (line 211) are bold run-in labels (import lines 709 and 1137), not headings, and `I"The import, step by step"` (lines 362, 433) is headed "The import, step by step (the skill)".
    *   "the release 4 prep doc and the timeline" (line 83) and "the prep doc's question 1" (line 487) are not linked.
    *   The header says "'OQ1' alone is this document's", but the document now has no numbered OQ; line 89 names "OQ1 to OQ4" of the first draft, which a reader will look for here.
    *   "CUJ 11 headless" (line 572) is release 2's CUJ 11, unqualified, while OQs are qualified ("import OQ7").
*   **Fix:** change line 358 to `H"The hostile review, step by step"`, step 3; say in the header that `I"…"` also names a bold paragraph label; link the prep doc (`docs/designs/idea-undo-and-reviewers-brief.md` if that is it, or the artifact); replace the header's OQ sentence with "This document has no open questions; 'first-draft OQ1–OQ4' name the 2026-12-19 draft's"; write "import CUJ 11".

### 13. low: project terms used without a definition or link

*   **Section:** throughout.
*   **What is wrong:** **EGM** is never expanded or linked (first use line 4; line 17 implies it is a plugin). **Take-down** (lines 305, 378, 393, 561), **pruned** (lines 370, 371, 390), **thrash** (line 53) and **the idea's core** (line 37) come from the grammar and release 2 and are not defined here. Part A uses round 4d's internal names without a pointer to `rounds/r4d.md` at the point of use: "pass 2", "pass 9", "the three lists (Goals, Additions, Accepted costs)", "Targets and what not to raise". Phase 0 uses "the `recorded-contra` bundles" (line 531) undefined. "The idea's waiting hostile review" (line 358) is undefined.
*   **Fix:** add one Background line naming EGM (the Elephant-Goldfish Model plugin of reviewer personas, vendored at `.claude/skills/egm/`); add take-down, pruned and thrash to Terms with their G§ references; link `idea-hostile-review-r4/rounds/r4d.md` in "The check reviewer" where passes are first named; gloss `recorded-contra` as release 2's bundles whose contradiction is already recorded.

### 14. low: "Links stay add-only" without saying that a withdraw removes the withdrawn entry's own links

*   **Section:** Overview (line 29) and "Changes to the grammar", change 2 (line 406).
*   **What is wrong:** G§4 says "Links are only ever added, never edited or removed." The Overview says "Links stay add-only", and change 2 says no exception is needed because "a withdraw adds a row". But removing the entry from the file removes every link on its tail (`meets`, `answers`, `rests on`). The precedent exists (a rejected Flaw and the removed side of a *merge* also leave with their tails), but a reader comparing the two sentences sees a contradiction.
*   **Fix:** add to change 2: "A link leaves the file only with its entry, as on a rejected Flaw or the removed side of a merge; no link is removed from an entry that stays."

### 15. low: `record.json`'s `allocated` and a new idea's number do not match the grammar's wording

*   **Section:** "The merge record" (line 311), "Quick undo", "Numbers" (line 356).
*   **What is wrong:** `allocated` is "every identifier allocated in the file the merge wrote and not in the file before it: entry headings, and History's *Old* and *New*", but G§6 (and Background line 35) define allocation by headings and *Old* only; *New* is always allocated already (invariant 5), so the extra word does nothing but makes the reader check. For a new idea, `goes` is `["IDEA-012"]` and refusal 3 checks citations of the idea, but "Numbers" speaks only of entry identifiers; whether IDEA-012 is handed out again to the next new idea is not stated.
*   **Fix:** write "entry headings and History's *Old* column (G§6)". Add to "Numbers": "For a new idea, its idea number is free again: no file holds it and nothing cites it."

### 16. low: the merge's order of writes and its recovery leave two states unstated

*   **Section:** "The merge record", "Order of writes" (line 316), and "Quick undo", refusal 4 (line 327).
*   **What is wrong:** the merge "copies `before.md`, `staging.md` and `target-record/` into `IMPORT-NNN.tmp/`", but the layout puts them in `undo/` (line 312); the next sentence moves the staging record into `IMPORT-NNN.tmp/undo/staging-record/`. A writer that crashes after the rename and before deleting the staging file leaves both `merged/IMPORT-NNN/` and `IMPORT-NNN.md`; the recovery rule does not say whether it deletes the staging file, and refusal 4 says that state is "possible only after changes outside the writer".
*   **Fix:** write `IMPORT-NNN.tmp/undo/` in the first sentence. Add: "A writer that finds `merged/IMPORT-NNN/` beside `IMPORT-NNN.md` whose target's digest is `after_sha256` deletes the staging file", and drop "possible only after changes outside the writer" from refusal 4 or add "or a merge cut short".

### 17. low: per-checkout import numbers end up in the committed file

*   **Section:** "Generated correcting imports" (line 384), CUJ 19 step 3 (line 125), "Findings on a withdrawn entry" (line 380).
*   **What is wrong:** Background (line 36) says import numbers are per checkout. The generated reason "IMPORT-NNN (<sources>) taken back" goes into a History note that is committed and shared; in a teammate's checkout IMPORT-009 names nothing, or a different import of theirs.
*   **Fix:** make the default reason name the source and the merge date ("<sources>, merged <date>, taken back"), or say in the section that the import number is local and why it is kept.

### 18. low: "active idea" names both the selected idea and a status

*   **Section:** "What a merge changes" (line 303), "Applying" step 6 (line 352), refusal 3 (line 326), skill step 1 (line 431).
*   **What is wrong:** line 303 ("The active idea | Set to the target") and line 352 ("no idea is active") mean the idea the session has selected; line 326 ("active, resolved or archived") means the `status`; line 431 calls the first "the selected idea", as release 3's renamed notice does ("Selected idea").
*   **Fix:** use "the selected idea" at lines 303 and 352.

### 19. low (structural): "Data" and "Security and privacy" sit under Part B but cover Part A

*   **Section:** "Data" (lines 435–442) and "Security and privacy" (lines 444–449).
*   **What is wrong:** both are H3s inside "Part B: taking back a merged import", yet "Data" lists Part A's reviewer copies and `agents/*.md`, and "Security and privacy" ends with Part A's reviewer agents. A reader looking for Part A's data finds it under Part B.
*   **Fix:** move both to the end of "Technical Plan (Architecture)" (after Part B, as shared subsections), or split each into a Part A and a Part B list.

### 20. low: three sentences that can be read two ways

*   **Section:** "Correcting imports" (line 365), "The check reviewer" (line 205), "Generated correcting imports" (line 395).
*   **What is wrong:**
    *   "With `supersedes I-8`, I-8 stays in the file, set aside, beside its correction; with I-8 withdrawn in the same import, it does not." It is unclear whether a correction may carry `supersedes I-8` while I-8 is withdrawn in the same import (G§13 applies new entries before changes, so the link would be written and its target then withdrawn), or whether the two are alternatives.
    *   "The variant that meets the bar with fewer false findings ships; both are one file, since the full-check part is read only when the bundle says `kind: full`." "Both are one file" reads as if both variants ship.
    *   "The import form also lists …" (line 395): "the import form" means `--withdraw-from IMPORT-NNN` as against `<document>`, which a reader can mistake for the staging file.
*   **Fix:** write "A correction either carries `supersedes I-8`, so I-8 stays set aside beside it, or comes with `withdraw I-8`, so I-8 leaves the file; not both." Write "Whichever variant ships is one file: the full-check part, if kept, is read only when …". Write "`--withdraw-from IMPORT-NNN` also lists …".

## Summary

The document is well organized at the subsection level, its cross-references mostly resolve (all seven standard headings for the extract, round 4d's headings, the roadmap headings and every cited code location exist), and a new reader can say what a quick undo does and refuses, what a correcting import is, what `withdraw` writes and what `--withdraw-from` stages. The rewrite of Part B leaves one real contradiction: the withdraw rules allow taking back an entry whose `kills` or `supersedes` link set aside an entry of the same idea, but grammar invariant 11, which the "Changes to the grammar" list leaves untouched, would refuse it (finding 1). That list also misses rules the withdraw relies on (finding 2). The other medium findings are gaps a reader hits when following a case through: check records and running checks during a quick undo, the Flaw and `also in` cases of `--withdraw-from <document>`, the skill's step 3 against CUJ 20, finding statuses after a withdraw in an ordinary report, the undefined live/standing/reconciling/Effects terms, and one disagreement on what a full check reads. On structure, Part A and Part B sit outside "Technical Plan (Architecture)", and the implementation plan names no test files for Phases 2 and 3. The low findings are unresolved or loose references (`H"Staging the review"` above all), undefined project terms and ambiguous sentences. Counts: 1 high, 10 medium, 9 low (20 findings).
