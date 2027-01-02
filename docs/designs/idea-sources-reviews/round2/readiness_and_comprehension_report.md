# Review, round 2: `idea-sources.md` (release 5): comprehension, readiness and codebase details

**Reviewed commit:** 9eea718. **Personas:** EGM `comprehension.md` (first, on the target alone), then `implementation_readiness.md` with its standard, and `codebase_details.md` (all Mode: REVIEW).
**Checked against:** `plugins/idea/lib/idea/*.py`, `plugins/idea/bin/idea`, `hooks/hooks.json`, `SKILL.md`, `idea-grammar.md` and the tests. Code was read, not changed; nothing in release 5 is built, so outcomes follow from reading. "Line n" is a line of the target.
**Counts:** 0 Blocker, 6 Major, 12 Minor. Of the 48 old findings, 43 are fixed or answered and 5 are open in part (IR 11, CD 5, CD 6, SC 17, SC 18). None is wholly open.

## Paraphrase (comprehension)

**What this proposes.** Each idea lists its sources, numbered, with an address, a type and one hash per version read. An imported entry cites a version, a passage and a copied quote. The writer reads repository text files itself and takes a file for anything else, and refuses a quote that is not in its passage. An entry's words are "gone" when none of its quotes from a source is left in it; that warns and never blocks. The writer prints each staged item beside its passage. A skill section, held until Team Mind's search works, drafts an import from it. Existing ideas are rewritten at the first write; imports waiting at that moment are staged again.

**How the existing system works, per this document.** Ideas are Markdown files that only the writer changes. An import is staged in a git-ignored file, checked, reviewed item by item and merged on approval. A source is a name in free text. A merge can be quickly undone until the next write to the idea.

No section failed to paraphrase.

## Status of the first round

| Finding | Status | Note |
|---|---|---|
| IR 1 Copies in a checkout that pulls migrated ideas | Fixed | Decided by each file's own form. Leftover: RC 6 |
| IR 2 A migrated waiting import has no legal citation | Fixed | Waiting imports are no longer migrated |
| IR 3 `--expect` and the Sources line | Fixed | Comparison defined; `--forget` refused while an import waits. One edge: RC 7 |
| IR 4 Two staged sources for one document | Fixed | Matched one after another; `same as` refusals stated |
| IR 5 A document that returns to an earlier text | Fixed | By "none of its quotes", with no current citation |
| IR 6 The merge deletes copies an undo needs | Fixed | Copies go when the undo copies go |
| IR 7 A PDF in the repository | Fixed | The writer reads only valid UTF-8; `--source` for the rest |
| IR 8 Waiting import of a known source | Fixed | Matching rule 3, and waiting imports refused |
| IR 9 States with gaps | Fixed | Tried in order; standing entries only |
| IR 10 `S-newN` as an item | Fixed | `drop`, `replace` and prose are all covered |
| IR 11 When a copy counts as unused | Open in part | Unreadable files and merge records are covered; ideas on another branch are not (RC 3) |
| IR 12 Names that are not addresses, secrets | Fixed | |
| CD 1 A migrated import's check record | Answered | Not rewritten any more; running digests are carried over |
| CD 2 Places that read a document name | Fixed | The History reason and `S-newN` in the record are stated; the rest by a pointer to the old report (RC 13) |
| CD 3 Which texts a hostile review was given | Fixed | Kept in its own record; marks defined. Leftover: RC 11 |
| CD 4 False reason for a refused undo | Fixed | |
| CD 5 Result and messages speak of Flaws | Open in part | Result and help text are planned; the "not yet migrated" notice is not (RC 13) |
| CD 6 Where warnings and in-memory migration live | Open in part | Warnings and `adopt` are settled; reading commands against old checked copies are not (RC 6) |
| CD 7 Dropping the session-start line first | Fixed | But see RC 5 |
| CD 8 `idea sources` deletes the page text | Fixed | |
| CD 9 Lines and a file in no phase | Fixed | |
| CD 10 Team Mind details | Fixed | |
| SC 1 States and "current citation" | Fixed | |
| SC 2 A moved file is `gone` for good | Fixed | The staged address becomes the address |
| SC 3 PDF | Fixed | |
| SC 4 No production for a staged citation | Fixed | |
| SC 5 Merge writes a forbidden citation | Fixed | |
| SC 6 Two staged sources, one address | Fixed | |
| SC 7 Phase 1 cannot be built before Phase 2 | Fixed | |
| SC 8 `as read` hides entries with no quote | Fixed | Listed beside the state |
| SC 9 A warning that never ends | Fixed | Once per text; but see RC 5 |
| SC 10 Older text marked "newer" | Fixed | |
| SC 11 Copies an undo needs | Fixed | |
| SC 12 One migrated document, two sources | Fixed | Rule 3 |
| SC 13 Which item number | Fixed | Placeholders only |
| SC 14 Passage forms, hard cases | Fixed | One new ambiguity: RC 9 |
| SC 15 CUJ 24 against the printout | Fixed | |
| SC 16 Which phases are Part C | Fixed | |
| SC 17 EBNF names | Open in part | `source-citation` and invariant 16 are right; `source-address` is used and not defined (RC 10) |
| SC 18 Undefined terms | Open in part | Only "a quick check still able to stand in for a full one" (Phase 2 tests) is left, with no pointer to `idea-import.md` |
| SC 19 "Two reading tools" | Fixed | |
| SC 20 Text given to `idea sources` | Fixed | |
| SC 21 The Team Mind brief differs | Fixed | |
| SC 22 Unused notation | Fixed | |
| SC 23 Alternative I's reason | Fixed | |
| SC 24 OQ11 judged twice | Fixed | |
| SC 25 Sentences that misread | Fixed | |
| SC 26 Test lists | Fixed | |

## New findings: Major

### RC 1. An old citation of a document that release 5 already lists makes the idea impossible to migrate

*   **Reviewer:** implementation readiness. **Severity:** Major. **Section:** "Migrating existing ideas", steps 1 and the paragraph after step 3 (lines 417-428).
*   **Evidence:** "a branch from before the upgrade is merged into a migrated idea" is a supported case. Step 1: "A name that is already the **title** of one of the idea's sources is that source. **Each other name becomes the next `S-n`**", with the path or the URI as its address. Invariant 15: "no address … is on two sources". "A migrated idea that would break an invariant is **not saved**".
*   **Outcome:** After the upgrade, `docs/retries.md` is imported as S-2, titled "Retry design review, 10 Dec". An older branch imported the same file under release 4, so its entry reads `docs/retries.md, 00:14:20 Priya`. After the git merge that name is no source's title, so the migration makes S-3 with S-2's address, breaks invariant 15 and does not save. Every later writing command meets the same mixed file. The writer "never writes" the old form, so the idea can only be repaired by hand. The same happens for a page's URI, and for `./docs/x.md` when S-1 is `docs/x.md`. It also leaves a checked copy that says `./docs/x.md` without a number, because the copies use "the numbers its idea's Sources section gives those names".
*   **Fix:** One rule in step 1: "A name is that source when it equals its title, or when, in its normal form, it is its address or an `also at`." When two sources have the title, take the lowest number. For a name found only in a checked copy, which no source has: leave it, since `diff` ignores entries that are gone (`review.py:311-314`). Test the merge of an old branch for a document first imported after the upgrade.

### RC 2. Matching by hash joins two files that later differ, and then only one of them is ever compared

*   **Reviewer:** implementation readiness. **Severity:** Major. **Section:** "Matching a staged source at the merge", rule 4 and the paragraph after rule 5 (lines 311-314); "Has a source changed?" (line 330).
*   **Evidence:** Rule 4: "The **hash** equals a pin of a source: the same text under another address." Then: "an old address that is **still a file** in the repository stays the `address`, and the staged one is the `also at`". The comparison: "The writer reads a source as it is now when **its address** is a text file". No rule reads an `also at`.
*   **Outcome:** `docs/policy-2026.md` starts as a copy of `docs/policy-2025.md`, which is S-1 v1. Importing it gives `S-1 v1 (already read)`, with the 2026 file as `also at`. It is edited and imported again: rule 2 matches the `also at`, so it becomes S-1 v2, and I-9 quotes the new words. `idea sources` reads the 2025 file, where I-9's words are not found. Session start and `idea check` then say that S-1 no longer has the words I-9 rests on, which is false and cannot be ended by an import. A real change to the 2026 file is never noticed.
*   **Fix:** Drop rule 4. `same as` already covers a move, and Effects show `new source`, so a missed one is seen in review. If a silent move must be caught, limit the rule to a source whose address is a repository path **with no file**. Either way, say in the next paragraph that `pasted by …` and `unknown` never replace an address (today a pasted copy with `same as` moves a page's URL to `also at`), and that an address that becomes the `address` again leaves the `also at` lines.

### RC 3. "Nothing in this checkout pins it" deletes the texts of ideas on another branch

*   **Reviewer:** codebase details. **Severity:** Major. **Section:** "Keeping the text" (line 359); "Data": "until nothing in the checkout pins it".
*   **Evidence:** "a copy goes when nothing in this checkout pins it any more: no idea, no staging file, and no merge that can still be quickly undone." It is not said that only some copies are looked at. `.sources/`, `.imports/` and `.review/` are git-ignored, so they stay when the branch changes. The idea files do not. `drop_copies` runs at the end of every writing session (`store.py:161`, `merged.py:274-286`).
*   **Outcome:** Sam merges a pasted chat into IDEA-004 on a feature branch, commits, and switches to `trunk`, where IDEA-004 has no such pin. Any discard there, or the next write to another idea with undo copies, sweeps `.sources/`. The chat's text goes, though a committed idea pins it. A pasted text cannot be read again. Back on the branch, `idea passages IDEA-004 I-4` says that the text is not in this checkout, for good.
*   **Fix:** Look only at the pins of what is going: "When a staging file is discarded, or a merge's undo copies go, each text **that file pins** is deleted when nothing else in the checkout pins it." Nothing sweeps the folder. `--forget` stays the way to delete the rest. It is the smaller rule, and Phase 2's tests stay the same but for one with a branch change.

### RC 4. It is not said what happens when a repository file changes after it was staged, and two rules then go wrong

*   **Reviewer:** implementation readiness, with comprehension. **Severity:** Major. **Section:** "Reading a source" (line 278), "Changing a staged source" (line 302), "The passage view" (line 475), "Overview", Part B (line 19).
*   **Evidence:** "the writer reads the file", with no word on when. The commands table says only that `--source` text cannot be given twice, which a repository file never has. `idea replace --item S-new1`: "The new address must keep the kind it had: a text file in the repository **only when its bytes are the pinned ones**." Overview: "For a text file in the repository that text **is the file itself**." The view marks only "Text the writer did not read itself".
*   **Outcome:** An import drafted with nobody at the session waits for a day, and a teammate edits the file.
    1.  *Approval.* The view prints the old passage with no mark, as "the file itself". The person approves "capped at three" while the file says five. The next session start says that the words are gone.
    2.  *`replace`.* Correcting the title of S-new1 needs the whole block again, address included. The file's bytes are no longer the pinned ones, so it is refused, and titles are "kept" for good after the merge.
    3.  *`record`.* A new item with a quote from the file as it is now is refused as not in the passage, with no hint why.
    4.  *The mark.* Nothing stores who read a text, so the view has to infer it from the address. When a page at v1 becomes a repository file at v2, v1's agent-saved text is printed without the mark.
*   **Fix:** One rule: "A staged source is read once, when it is staged. `record`, `replace` and the merge use its pin copy, whatever the file says now." The byte rule applies only to an address that differs from the staged one. The view then has one test in place of a remembered fact: the source's line says `the file as it is now` when the address is a text file with the pin's hash, and otherwise `read on 2026-12-17`, with `text saved by the agent` when the address is not a file in the repository. Add to the refusal of a quote: `docs/x.md has changed since it was staged; stage it as a new source`.

### RC 5. Session start counts a change as told when only the agent's context got it

*   **Reviewer:** codebase details. **Severity:** Major. **Section:** "Has a source changed?", "Session start" (line 348); CUJ 25, step 2; "Data".
*   **Evidence:** "the writer's per-user state remembers, for each source, the hash (or `gone`) it last **told the person** about, and says nothing while that is unchanged." The hook writes to two places: `additionalContext`, which the agent reads, and `systemMessage`, "the one-line summary shown to the person" (`hooks.py:226-230`, `319-340`). The line is planned for the first. The hook runs on `startup|resume|clear|compact` (`hooks/hooks.json`).
*   **Outcome:** Devon starts a session about something else. The line goes into the agent's context and is recorded as told. The context is compacted, or cleared, the hook runs again, and the line is not repeated. Devon was never told, and no later session says it, which is the promise of CUJ 25. The same happens in a `claude -p` run, and when the line is "left out … when the text is over its limit", because it is not said that nothing is remembered then.
*   **Fix:** Put the notice in `systemMessage` too, as the open findings already are (`IDEA-001: S-1 no longer has the words I-4 rests on`), and remember it only when it was written there. Then `compact` and `clear` need no special case. Say where it is kept: a file of its own beside `active.json`, by ideas folder, idea and source, since `active.json` maps each folder to one identifier (`state.py:19-54`).

### RC 6. A read before the first write can see every imported entry as changed

*   **Reviewer:** codebase details. **Severity:** Major. **Section:** "Migrating existing ideas", "What the rewrite must not disturb", "Checks" (line 432) and line 436.
*   **Evidence:** A checked copy with old citations "is rewritten **at the start of a writing command** … So no entry looks changed." And: "The writer reads **an idea** that is not yet migrated for commands that only read: it migrates in memory". Nothing says that of the checked copies. Three commands compare the idea with `checked.md` by each entry's whole text (`review.py:292-340`) without a writing session: `idea review-bundle` and `idea findings` take only the lock (`store.py:1048`, `1087`), and `idea check` only reads (`store.py:1141-1142`).
*   **Outcome:** The first command after the upgrade, or after pulling ideas a teammate migrated, is `idea review-bundle IDEA-001`. The idea says `S-1 …`, its checked copy says `docs/x.md, …`, so every imported entry is CHANGED and goes to a reviewer again. `idea check` lists all of them as uncovered. That is what the section says cannot happen.
*   **Fix:** Take a mechanism out: do not rewrite the copies. "Wherever the writer reads a checked copy, it reads its old citations as the numbers that its idea's Sources section gives those names, in memory, as it does for an idea." That is one place, the parse in `review.py`, and it serves every command. The copies are replaced at the next check anyway. Test `review-bundle` and `idea check` as the first command, in both checkouts.

## New findings: Minor

### RC 7. A new source's number can still refuse a merge

*   **Reviewer:** implementation readiness. **Section:** "What the merge compares" (line 324).
*   **Evidence:** "for `new version` and `already read`, **which source** was matched" counts. The matched source can be one this import adds: `S-new1 → S-4 v1 (new source), S-new2 → S-4 v2 (new version)`, the case "The commands" advises for a newer text.
*   **Outcome:** Another import adds a source first, S-4 becomes S-5, and the merge asks for approval again for a number.
*   **Fix:** "A source this import adds is compared by its placeholder." In `_normalized` (`stagingfile.py:264-294`), hide those numbers.

### RC 8. `--forget` leaves other copies of the text on the machine

*   **Reviewer:** codebase details. **Section:** CUJ 28; "`idea sources IDEA-NNN --forget S-n`" (line 363).
*   **Evidence:** A hostile review keeps its texts in `.review/IMPORT-NNN/sources/`. A merge copies the whole check record, any bundle still in it included, to `.imports/merged/IMPORT-NNN/undo/staging-record/` (`merged.py:171-173`). `--forget` deletes only from `.sources/`.
*   **Outcome:** Sam asks for the chat to be gone. The agent says that it is, while a hostile review given S-2, waiting or just merged, still holds it.
*   **Fix:** The result of `--forget` names each import whose record holds a text with that hash, and the skill offers `idea discard` or `idea undo --forget` for it.

### RC 9. A timestamp passage can hold another speaker's words

*   **Reviewer:** comprehension. **Section:** "Finding a passage" (line 300).
*   **Evidence:** It runs "to the line before the next one with **another** timestamp of the same form". When a timestamp "is there more than once, the passage is the first one that holds the quote". The first sentence reads a repeat as the same passage, the second as a new one.
*   **Outcome:** In a chat with `14:20` stamps, `14:20 Priya "…"` is accepted with Sam's words from the same minute.
*   **Fix:** "to the line before the next one with a timestamp of the same form, the same time included". Say whether the speaker must be on the line; if not, that the view shows it.

### RC 10. The staged address has no definition in the grammar, and allows what the text forbids

*   **Reviewer:** comprehension. **Section:** "Changes to the grammar", items 2 and 4; "A source in the idea file".
*   **Evidence:** `source-address` is used three times in the EBNF and never defined. The text: "`unknown`, which **only the migration writes**". The list of refusals does not name a staged `unknown`. Nor does it name a path under `.ideas/`, such as `.ideas/.scratch/page.md`, which is a text file in the repository.
*   **Outcome:** A scratch file staged by its path is pinned as a repository file and is `gone` once deleted. Outside git, which the writer allows (`Store.root` is `None`, `store.py:42`; `hooks.py:85`), "the repository's root" means nothing and `docs/x.md` has no legal address.
*   **Fix:** Define `source-address` and `staged-address` (without `unknown`). Refuse a path inside the ideas folder. Outside git, paths are relative to the ideas folder's parent.

### RC 11. A hostile review given a source by title or path reads as a new document

*   **Reviewer:** codebase details. **Section:** "Hostile reviews, bundles and withdrawing" (line 370); "Waiting imports": a hostile review "carries on".
*   **Evidence:** Only the number (`S-3`) names a source; "any other name" is a new document. A review staged before the upgrade has document names in its `sources.json` (`staging.py:1073-1077`), and its bundle is rebuilt from there after the migration changes the idea (`SKILL.md:384`).
*   **Outcome:** The bundle says `S-3: not given` and `docs/x.md: given (new)`, and the reviewer leaves out Flaws that need the document.
*   **Fix:** Accept a title or address that exactly one source has, as `--withdraw-from` does.

### RC 12. Two readings of the states

*   **Reviewer:** comprehension. **Section:** "Has a source changed?" (table).
*   **Evidence:** `words gone`: "For at least one entry, **none of its quotes** from this source is in the text". That is also true of an entry with no quote. And `unpinned` is tried before `gone`, so a migrated source whose file was deleted is never `gone`, against "a source that is gone while a standing entry cites it" is raised.
*   **Outcome:** After CUJ 29's step 5, S-1 is `words gone` for every entry not yet cited again. A deleted file behind a migrated source is not reported.
*   **Fix:** "an entry with at least one quote from it, none of which is in the text". Put `gone` first.

### RC 13. Files and wording the plan leaves out

*   **Reviewer:** implementation readiness. **Section:** "Detailed Implementation Plan".
*   **Evidence and fix:**
    *   Phase 2 does not name `bin/idea` (what `--source`, `--item` and `--withdraw-from` take, and the `migrate` help text), nor the notice "N ideas not yet migrated" (`status.py:64-80`, `hooks.py:192-202`, `Idea.migrated`, which means "has `## Flaws`", `document.py:600`). Without the last, a release 4 folder is never announced as not migrated.
    *   Phase 2's tests leave out the existing files that stage old citations or pass `--source NAME`, and so fail with it: `test_import_cujs.py`, `test_cli.py`, `test_stagingfile.py`, `test_report.py`, `test_flaw_surfaces.py`, `helpers.py` and `perf.py`. Name them, so that the suite is green at the push.
    *   Phase 2 points at CD 2 of a review report for "every other place". Put the list in the plan.
    *   Say that phases are pushed to the release branch and reach `trunk` together, as release 4 did. Between Phases 2 and 4 the skill still teaches the old citation, which the writer refuses.

### RC 14. The staging file's new section has no "absent" rule

*   **Reviewer:** implementation readiness. **Section:** "Changes to the grammar", item 6.
*   **Evidence:** `parse_staging` demands every section in order (`stagingfile.py:352-369`), and `## Flaws` needed `has_flaws_section` for release 2 files. Item 6 adds `## Sources` with no such exception, while a hostile review from before the upgrade "carries on".
*   **Outcome:** Read literally, a waiting hostile or correcting import is "not a valid staging file".
*   **Fix:** "Absent in a file from before release 5; written at its next staging command."

### RC 15. A test that cannot be written

*   **Reviewer:** comprehension. **Section:** Phase 2, `tests/test_staging.py`.
*   **Evidence:** "each of the **five** matches, with a **known and a new** hash". Rule 4 is a match by a known hash, and rule 5 is a new source, which has none.
*   **Fix:** "rules 1 to 3 with a known and a new hash; rules 4 and 5".

### RC 16. 200 ms is met only if the quotes are not always searched for

*   **Reviewer:** implementation readiness. **Section:** "Non-Functional Requirements".
*   **Evidence:** Measured here on 20 texts of 1 MB: hashing takes 25 ms; joining runs of spaces takes 130 ms at best and 660 ms with a regular expression, before any search.
*   **Fix:** "An entry with a quote from the version whose hash the text has is not searched for." Unchanged files then cost only the hash.

### RC 17. A copy that is missing while its import waits

*   **Reviewer:** implementation readiness. **Section:** "Keeping the text": "A copy that is not there is never an error."
*   **Evidence:** For a staged source this meets "a staged citation always points at words that are in the pinned text". `not compared` is defined only for `S-2 v1`.
*   **Outcome:** After git-ignored files are cleaned away, the implementer has to choose whether `record` refuses or accepts, and the warnings about lost words vanish from Effects.
*   **Fix:** `record` and `replace` refuse an item that cites a staged source with no copy: "discard and stage again". The merge goes on.

### RC 18. An old waiting import looks ready in session start

*   **Reviewer:** codebase details. **Section:** "Waiting imports" (line 433).
*   **Evidence:** `_import_line` prints `IMPORT-007 → IDEA-001, 7 items` (`hooks.py:139-159`) for any file that parses, and the file must parse to be shown.
*   **Outcome:** The person is offered an import that can only be discarded, and learns it at the merge.
*   **Fix:** The line ends in `staged before sources were pinned; stage it again`.

## Checked, and holds

*   **Open question references.** OQ 1 to 7 are defined, and every reference names the right one.
*   **Examples.** The quotes are in the passages shown, within the length limits and without `"` or ` · `. The order and the numbers of the printout match CUJ 24. CUJ 25 ends in `as read`, as the table now gives.
*   **Quick undo and waiting imports.** A waiting import that cites `S-2 v1` or says `same as: S-2` cannot be left pointing at a source an undo removed: the undo is refused while another import is staged against the idea (`merged.py:388-397`).
*   **Merge records against deletion.** `undo/staging.md` holds the pins of uncited sources, a session never drops the copies of its own merge (`merged.py:282`), and an old waiting file that does not parse stops deletion, which is safe.
*   **Warnings after the merge.** `View.merged` is the target as the merge would leave it (`staging.py:177-182`), so entries withdrawn, superseded or cited again are seen as stated. Numbers the import itself gives by a move are already hidden in warnings (`stagingfile.py:279-293`).
*   **`adopt`.** It checks before it migrates today (`store.py:953-971`); migrating in memory first, as stated, is what it needs.
*   **`replace --item S-new1` uncovers nothing.** `staging_diff` compares entries and changes only (`staging.py:1825-1854`).
*   **Phases.** Phase 1 is unused code with its own tests. Phase 2 is one step and can be green with RC 13's files. Phase 3 needs only Phases 1 and 2. Phase 4 and Phase 5 touch no earlier phase's code but the `file://` rule. The guide's tests parse no imported citation, so Phase 2 does not break them.
