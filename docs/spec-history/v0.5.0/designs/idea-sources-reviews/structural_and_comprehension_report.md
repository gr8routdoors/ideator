# Review: `idea-sources.md` (release 5): comprehension, structure, style and consistency

**Reviewed commit:** a2d56c8

Three reviewers in turn. The comprehension pass read only the target. The structural pass used `feature-spec-standard.md` and release 4's design as the model for layout. The style pass reports only sentences that misread or read slowly. A last pass compared the target with its brief, the roadmap, the Team Mind brief and its own examples. Findings about today's behaviour were checked against `idea-grammar.md`, the skill and the writer's code.

**Counts:** 0 Blocker, 7 Major, 19 Minor.

## Paraphrase (comprehension)

**What this proposes.** Each idea file gains a Sources section. A source has a number, a title, an address, a type and one hash per version that was read. An imported entry cites a source, a version, a passage and a short copied quote. The writer refuses a staged citation whose quote is not in the text it was given. Later it looks for the quotes again in the source as it is now, and names the entries whose quote is gone; it changes and blocks nothing. During an import review the writer prints each proposed item beside its passage. On request, the agent may also find documents through Team Mind and stage an import from them, with the same review. Existing ideas are rewritten to the new form at the first write after the upgrade.

**How the existing system works, per this document.** An idea is a Markdown file of numbered entries that only the writer changes, from reports. An import is staged in a separate file, checked by a fresh reviewer, reviewed item by item and merged on the person's approval. A source is a free-text name repeated in each citation. Its text is kept only while the import is staged, and until the next write after the merge. A merge can be undone while nothing else has been written, or corrected by a later import.

No section failed to paraphrase. The gaps are where two rules meet.

## Major

### SC 1. The states do not cover the end of CUJ 25, and "current citation" is used in some rows only

*   **Reviewer:** comprehension. **Severity:** Major. **Section:** "Has a source changed?" (table), with "A citation" and CUJ 25.
*   **Evidence:** `as read`: "every **current citation's** quote is in it". `changed`: "every **current citation's** quote is still in it". `passage changed`: "A quote of a **standing entry** is not in it". CUJ 25 step 5: "I-4 still cites S-1 v1."
*   **Outcome:** After CUJ 25's merge, I-4 is superseded, so it is not standing. Its current citation is still S-1 v1, and that quote is not in v2. The source is then not `as read` (a current citation's quote is missing) and not `passage changed` (the entry is not standing). No row applies. The table also reads the other way for a standing entry that a `cite` moved to v2: its provenance still holds v1's quote, which is "a quote of a standing entry", so an implementer who reads the row literally warns about an entry that was just brought up to date.
*   **Fix:** Use one phrase in all three rows: "the quote of the current citation of every *standing* entry that cites the source". `passage changed`: at least one of these is not in the text, whatever the hash. `as read` and `changed`: all of them are, and the hash is or is not the latest pin's. Add the case after CUJ 25 to Phase 2's tests.

### SC 2. A file that moved is reported as `gone` for good, although `same as` is the rule for it

*   **Reviewer:** comprehension. **Severity:** Major. **Section:** "Matching a staged source at the merge", "Has a source changed?".
*   **Evidence:** Rule 1: "The staged source has a `*same as:* S-2` line, for a page that **moved**". Then: "When the staged address differs, it is added as an `also at` line". The states: "It reads the source as it is now when **the address** is a file in the repository"; `gone`: "The repository has no file at **the address**".
*   **Outcome:** `docs/a.md` is renamed to `docs/b.md` and imported again with `same as`. S-2 keeps `docs/a.md` as its address and gains `also at: docs/b.md`. By the table S-2 is `gone`, one of the two states worth raising unasked, so every check and session start says so. Nothing the person can do ends it. The same happens after an import matched by hash (rule 3).
*   **Fix:** Say which address is read: the address, then each `also at` in order, the first that is a file in the repository. `gone` applies only when none is. Or, for `same as`, make the staged address the address and keep the old one as `also at`. Test a renamed file.

### SC 3. A PDF, or any other file in the repository that is not plain text, cannot be imported

*   **Reviewer:** comprehension. **Severity:** Major. **Section:** "Reading a source" (refusals), with "Terms".
*   **Evidence:** "the text is not UTF-8, or is empty" is refused. So is "the address is a file in the repository whose bytes differ from the text given (…the hint is to pass the file itself)". Terms: "For a page or **a PDF** it is the text as extracted, not the original bytes".
*   **Outcome:** For `docs/vendor.pdf`, the extracted text is refused because its bytes differ, and the hint sends the agent to pass the PDF itself, which is refused as not UTF-8. This works today: the skill names such a source by its repository path and passes the saved text. `idea sources` would have the same fault, since it compares the file's bytes with the hash of extracted text.
*   **Fix:** Limit the "bytes differ" refusal to files that are themselves UTF-8 text. For any other file in the repository, accept the extracted text and treat the source as one the writer cannot read again: `not read here` unless the agent gives the text, and `gone` when the file is missing. Say the same in Part C, step 6 ("For a file in the repository, `--source` names the file itself").

### SC 4. The grammar has no form for a staged citation, and its reading rule misreads one

*   **Reviewer:** comprehension. **Severity:** Major. **Section:** "Changes to the grammar", items 2, 4 and 6, with "Reading a source".
*   **Evidence:** The staged example is `S-new1, Constraints "no more than 3 retries"`: a placeholder, no version, a quote. The EBNF has two citation forms, one with a version and a quote, and one with neither, "only written by the migration". The rule below it: "one without a version **has none**, and any quotation marks belong to its passage". Item 4 also allows only "citations that name them without a version", while "Reading a source" lets a staged citation be `S-2 v1`.
*   **Outcome:** A parser written from item 2 reads the staged example as a passage with no quote, and the writer then refuses it ("a citation has no quote"). The grammar is the normative document, and staged source blocks have no production at all.
*   **Fix:** In item 4 add the productions: `staged-source` (address, type, optional `rev` and `same as`) and `staged-citation = "S-new" number ", " passage " " quote | "S-" number " v" number ", " passage " " quote`. Limit the "has none" sentence to a citation in an idea file that names an `S-n` with no version. State the exception for a waiting import that was migrated (`S-new1, passage`, no quote).

### SC 5. Merging a migrated waiting import writes a citation the grammar forbids

*   **Reviewer:** comprehension. **Severity:** Major. **Section:** "Migrating existing ideas" (Waiting imports), with "Changes to the grammar", items 2 and 7.
*   **Evidence:** Migration: "its document names become staged sources, **pinned** from the source copy in its check record when there is one … Its citations gain **no quote**, and the merge does not ask for one". Item 7: "Placeholders of sources are replaced by the source **and version** the match gives". Item 2: "A citation with a version ends in a quote".
*   **Outcome:** The merge writes `S-3 v1, 00:14:20 Priya` with no quote. The file then fails invariant 1, so the merge is refused, or an implementer loosens the parser for every citation.
*   **Fix:** Say what the merge writes for a citation with no quote: `S-3, 00:14:20 Priya`, with no version, even when the source gets a pin. Change the EBNF comment to "only written by the migration, and by the merge of an import that was waiting at the migration". Phase 1's test "a waiting import with and without source copies, then merged" should check that text.

### SC 6. Two staged sources with one address: the advice leads to a merge the invariants refuse

*   **Reviewer:** comprehension. **Severity:** Major. **Section:** "Matching a staged source at the merge", "The commands", invariant 15.
*   **Evidence:** "To use a newer text, stage it as a **new source**." Matching compares each staged source with "a source" of the target, and "Otherwise it is a **new source**". Invariant 15: "no two sources share an address".
*   **Outcome:** The agent stages a page as S-new1, then its newer text as S-new4, and items cite both. If the target does not have the page yet, each is read as a new source, and the result breaks invariant 15. The spec does not say that the second should match the first. A related case: `same as: S-2` on a staged source whose address or hash already belongs to S-3 gives two sources one address (S-3's `address`, S-2's `also at`). It is not said whether that counts as sharing.
*   **Fix:** Add: "Staged sources are matched one after another in `S-newN` order, each against the target's sources and those already matched, so S-new4 above becomes the next version of the same source." Say that invariant 15 covers `also at`, and that a `same as` is refused when the address or the hash belongs to another source. Add both cases to Phase 2's tests.

### SC 7. Phase 1 cannot be built and tested before Phase 2

*   **Reviewer:** structural. **Severity:** Major. **Section:** "Detailed Implementation Plan", Phase 1.
*   **Evidence:** "Each is built and tested with only what came before it, and pushed when its tests pass." Phase 1 changes the citation form in `document.py`, `report.py` and `stagingfile.py`, and tests "a waiting import with and without source copies, **then merged**". Phase 2 holds "`staging.py`, `apply.py`: staged sources, the refusals, **matching**" and `--source`'s new meaning.
*   **Outcome:** After Phase 1 the parser no longer has a `document`, but `staging.py`, which Phase 2 changes, still reads it (the staging header's `sources`, `--withdraw-from`, `idea_documents`, the staged passages) and `--source` still takes a name. The strict type check and `tests/test_staging.py` fail, and the merge test has no matching to run. The phase cannot be pushed.
*   **Fix:** Move staged sources, matching and the plain merge into Phase 1, and leave the states, `idea sources`, the lost-passage warnings and the passage view in Phase 2. Or say that phases 1 and 2 are pushed together, and move the "then merged" test to Phase 2.

## Minor

### SC 8. A source is `as read` although some of its entries were never compared

*   **Reviewer:** comprehension. **Severity:** Minor. **Section:** "Has a source changed?", CUJ 29 step 4.
*   **Evidence:** After the re-import, "Entries that still say what it says get an `also in` note with a quote, and are pinned from then on." The others keep `S-1, passage`, with no quote. `unpinned` applies only when the *source* has no pin.
*   **Outcome:** S-1 now has a pin and is shown `as read`, or `changed` with every quote in place. Nobody is told that some entries have no quote to look for, which goes against the goal "nothing claimed that is not known".
*   **Fix:** Have `idea sources` list the standing entries whose current citation has no quote as `not compared`, beside any state, and count them in `idea check`'s information line.

### SC 9. "Or nothing" leaves a warning that never ends

*   **Reviewer:** comprehension. **Severity:** Minor. **Section:** "Has a source changed?".
*   **Evidence:** "The answer to a changed passage is an ordinary import of the new version, **or nothing**."
*   **Outcome:** A person who decides that the entry still holds, and does nothing, sees the same session-start line in every session. A reader takes "nothing" as closing the matter.
*   **Fix:** Say that the line stays until the entry is cited again from the new version, and that a one-line import with a `cite` is the way to say "it still holds". If that is not wanted, say what silences the line.

### SC 10. An older text given to a hostile review is marked "newer"

*   **Reviewer:** comprehension. **Severity:** Minor. **Section:** "Hostile reviews, bundles and withdrawing".
*   **Evidence:** "marks a given text whose hash is not the latest pin's: `given, newer than the version cited`". The next sentence tells the agent to pass a pin copy.
*   **Outcome:** When only v1's copy is in the checkout and v2 is the latest pin, the bundle calls v1 newer. The reviewer may then raise Flaws from an old text as if it were the current one.
*   **Fix:** Three marks: `given, v2` for the latest pin, `given, v1 (v2 is the latest read)` for another pin, and `given, not a version read before` for any other hash.

### SC 11. A merge deletes copies that a quick undo needs back

*   **Reviewer:** comprehension. **Severity:** Minor. **Section:** "Keeping the text", "Data", Phase 2.
*   **Evidence:** "A merge does the same for staged sources that were **not cited**." Then: "**A quick undo** keeps them: the staging file is back, and pins them." Phase 2 tests that after an undo "the copies are there". "Data" says a copy is kept "until `--forget`, or until a discard leaves nothing that pins it", which leaves out the merge.
*   **Outcome:** An undo after a merge with an uncited source hands back a staging file whose source has no text. An item added from that source can no longer be compared, and its text may not be given again.
*   **Fix:** Delete uncited copies when the merge's undo copies go (the next write to the idea), not at the merge. Add that case, and `idea undo --forget`, to "Data".

### SC 12. A waiting import can turn one migrated document into two sources

*   **Reviewer:** comprehension. **Severity:** Minor. **Section:** "Migrating existing ideas", "Matching a staged source at the merge".
*   **Evidence:** A name that is neither a path nor a URI gets the address `unknown`, and "`unknown` never match by address". A migrated target has no pins, so its sources cannot match by hash.
*   **Outcome:** The target cites `wiki/Retry-solutioning` and a waiting import stages more from it. After the migration both have the address `unknown`, so the merge adds a second source with the same title. `--withdraw-from` with that title is then refused, since it needs "exactly one source". A later re-import of any such source has the same problem unless the agent writes `same as`, which the spec asks for only when a page "moved or was named differently".
*   **Fix:** Have the migration write `*same as:* S-n` on a staged source whose name the target used. Add "or whose address is `unknown`" to rule 1, and to the skill.

### SC 13. Item numbers in the passage view: which number, and does it change?

*   **Reviewer:** comprehension. **Severity:** Minor. **Section:** "The passage view", "The review, step by step".
*   **Evidence:** "Items are in staging-file order … and carry the number they would get." The printout has two numbers per entry, `1.` and `→ I-9`. The other groups "name items by number", and CUJ 24 has "Item 1 should say why."
*   **Outcome:** The sentence does not say which number it means. If the leading number is a position, dropping item 1 makes item 3 item 2, and "drop 3" said from an earlier printout hits the wrong item.
*   **Fix:** "Each has its position in the list, and each staged entry the number it would get (`→ I-9`)." Then either keep positions fixed while the file is staged, or say that the agent shows the renumbered list after a drop.

### SC 14. Two passage forms have no rule for the hard case

*   **Reviewer:** comprehension. **Severity:** Minor. **Section:** "Finding a passage"; Phase 1's tests.
*   **Evidence:** The repeated case is settled only for a timestamp: "the passage is the one that holds the quote". Phase 1 tests "a heading that is there twice" and "a line range past the end", with no expected result.
*   **Outcome:** The test's author has to decide the behaviour.
*   **Fix:** Apply the quote rule to a repeated heading too. Say that a range past the end is refused as a passage that is not in the text, or cut at the last line.

### SC 15. CUJ 24 and the Part B printout disagree about the same import

*   **Reviewer:** consistency. **Severity:** Minor. **Section:** CUJ 24, "The passage view".
*   **Evidence:** CUJ 24: "three new entries and one change, **all citing `S-new1`**". The printout of IMPORT-004: "2. Q-new1 · … derived from I-new1: **not in a source**." Also, `docs/meetings/2026-12-10-retries.md` in IDEA-001 becomes S-2 in CUJ 24 and S-1 in CUJ 29.
*   **Outcome:** Phase 5 replays CUJ 24 and compares printouts, so its fixture cannot match both texts.
*   **Fix:** CUJ 24: "two new entries and one change citing `S-new1`, and a question derived from one of them". Use another idea number in CUJ 29.

### SC 16. The plan says which phases are Part C, and gets it wrong

*   **Reviewer:** structural. **Severity:** Minor. **Section:** "Detailed Implementation Plan" (opening), Phase 3, "Overview".
*   **Evidence:** "Phases 1 to 3 are Part A and Part B, which are useful without Part C." Phase 3 writes "Importing from Team Mind" and tests CUJ 27. The Overview says the parts are "built in this order", while Phase 2 holds both Part A and "the passage view (Part B's writer half)".
*   **Outcome:** A reader looks for Part C in a later phase and finds none.
*   **Fix:** "Phase 1 is Part A, Phase 2 the rest of Part A and the writer's half of Part B, Phase 3 the skill for all three parts. Part C is one section of Phase 3 and can be left out."

### SC 17. The EBNF shows a name that the text below it replaces, and reuses `citation`

*   **Reviewer:** structural. **Severity:** Minor. **Section:** "Changes to the grammar", items 2 and 5.
*   **Evidence:** The block uses `address` twice; the paragraph under it says that this `address` "is named `source-address`". The block also adds `citation`, and invariant 16 says "every **citation** names a source in the file". G§11 invariant 4 already says "Every **citation** names an allocated identifier", meaning a reference to an entry, and G§9 says that an `also in` note "is not a citation".
*   **Outcome:** Someone who copies the block defines `address` twice, and invariants 4 and 16 contradict each other as worded.
*   **Fix:** Write `source-address` and `source-citation` in the block, and "source citation" in invariant 16. Name the G§9 sentence that changes.

### SC 18. Terms used without a definition

*   **Reviewer:** comprehension. **Severity:** Minor. **Section:** "Terms", "Background".
*   **Evidence:** Used but not explained here: the `cite` directive and the `also in` note it writes ("a `cite` moves it to the new version"), Flaw ("an import that proposes Flaws"), "maturity ladder", "confirm gate" and "resolve gate" (OQ7), "status tail", and "stand-in" (Phase 1).
*   **Outcome:** `cite` and `also in` carry the rule for the current citation, and a new reader has to infer them from an example.
*   **Fix:** Add to "Background": "An `also in` note, written by the `cite` directive, says that another source says the same as an entry. A Flaw is a recorded problem in the idea; an open one blocks confirming the entries it is about and resolving the idea (the gates)." Point "maturity ladder" to G§3, and "stand-in" to `idea-import.md`, "The quick check in place of a full one".

### SC 19. Part C names "the two reading tools above" under a table of three

*   **Reviewer:** comprehension. **Severity:** Minor. **Section:** "Reading from Team Mind", "Drafting an import, step by step (the skill)", step 2.
*   **Evidence:** The table has `semantic_search`, `get_full_document` and `list_record_types`. Step 2 looks for "the two reading tools above". No step calls the third, though the table says that it "Tells an empty server from an empty search", and Phase 5 tests an empty server.
*   **Outcome:** The skill's author does not know which two are needed, or what the agent says when a search finds nothing.
*   **Fix:** Name the two in step 2. Add to step 4: "When nothing comes back, `list_record_types`, when it is there, tells whether Team Mind is empty; the agent says which."

### SC 20. It is not said what happens to a text given to `idea sources`

*   **Reviewer:** comprehension. **Severity:** Minor. **Section:** "Has a source changed?", CUJ 26.
*   **Evidence:** CUJ 26 passes `.ideas/.scratch/retry-page.md` with `--source`; the command "writes nothing". Today the writer deletes a `.scratch/` file after a command that names it with `--source` succeeds.
*   **Outcome:** When the passage has changed and the person wants the new version imported, the agent stages a file that is no longer there, or the page has to be read again.
*   **Fix:** Say that `idea sources` leaves the file, so that it can be staged next, and what removes it when it is not. Or say that it is deleted and must be saved again.

### SC 21. The Team Mind brief differs on two points

*   **Reviewer:** consistency. **Severity:** Minor. **Section:** `docs/team-mind-brief.md`, "Touch points", "Source identity".
*   **Evidence:** The brief: "the plugin computes the hash itself and **asks for the type**", and "when the source changes, **the entries that rest on it are flagged**". The target: "**the agent judges** the type", and only entries whose passage is gone are named; "A change that leaves every quoted passage in place is only information."
*   **Outcome:** A reader of the brief expects a question to the person at each import, and a flag on every entry at any edit.
*   **Fix:** In the brief: "and the agent judges the type", and "the entries whose quoted passage is no longer there are named".

### SC 22. Section notation that is defined and not used, and one name that is not a heading

*   **Reviewer:** consistency. **Severity:** Minor. **Section:** header ("Builds on"), Phase 0 item 1.
*   **Evidence:** The header defines `I"<heading>"` and `U"<heading>"`; neither is used in the document. Where it relies on those designs it names no section ("as release 3 did for Flaws", "release 2's three forms"). Phase 0 cites ("Risks"); the heading is "Risks & Mitigations".
*   **Outcome:** The reader learns a notation for nothing, and has no pointer where one would help.
*   **Fix:** Use it in the places that lean on earlier designs: "Keeping the text" (U"The merge record"), the three passage forms (I"The import, step by step (the skill)") and the migration. Or remove the two definitions. Write "Risks & Mitigations".

### SC 23. Alternative I is rejected on the maintainer's word, without a link

*   **Reviewer:** structural. **Severity:** Minor. **Section:** "Alternative I".
*   **Evidence:** "**Reason for rejection:** Devon asked for a draft on request, and it needs work in Team Mind." The standard says that a rationale must "not attribute a rejection to a maintainer without linking their issue, discussion, or PR".
*   **Outcome:** The technical reason comes second and reads as an afterthought.
*   **Fix:** "It needs an observer inside Team Mind, which this release does not change, and it stages imports nobody asked for ([`idea-sources-brief.md`](idea-sources-brief.md), "Agreed shape", 3)."

### SC 24. OQ11 is decided in Phase 0 and judged again in Phase 5

*   **Reviewer:** consistency. **Severity:** Minor. **Section:** Phase 0 item 3, "Risks & Mitigations", OQ11.
*   **Evidence:** Phase 0: "*Decides:* OQ11." Risks: "Judged in **Phase 5**; two constants". Phase 5 has no such step. The view also has a third limit, 300 characters a line.
*   **Outcome:** Nobody knows which phase settles the page size.
*   **Fix:** "Judged in Phase 0 (OQ11)". Include the line limit in OQ11, or say that it is fixed.

### SC 25. Sentences that misread

*   **Reviewer:** style. **Severity:** Minor. **Section:** as listed.
*   **Evidence, outcome and fix:**
    *   "The passage view": "It is the one command, with the bundle files, whose output is text and not JSON". This reads as a command that takes bundle files. Write: "Its output is text, not JSON, because the agent is to show it as it is. The bundle files are the only other text the writer makes for reading."
    *   "The passage view", "An item with no source": one sentence covers five cases, and "with the passages of the staged entries it names left to those items" has to be read twice. Make it a short list, one line per case: derived entry, stated entry, Flaw, change.
    *   "Reading a source": "Its staged citations carry no version". "Its" has nothing to refer to. Write: "A citation of a staged source carries no version".
    *   "A source in the idea file": "never removed or renumbered, **also when** nothing cites it any more". "Keeping the text": "**also when** other ideas pin them". Both read as an extra condition. Write "even when".
    *   "What a new version takes away": "every standing entry of the target whose current citation is of that source". The current citation is defined per source, so an entry has one for each. Write: "every standing entry that cites that source, taking its current citation of it".
    *   Phase 0 item 1: "With the import drafts of release 2's Phase 0 and Phase 5 as sources (…), have an agent write ten reports each". It is not clear whether that is per source or per phase. Write: "Take three source documents from release 2's Phase 0 and Phase 5 (…). For each, have an agent write ten reports".

### SC 26. The test lists of Phases 1 and 2 are single paragraphs

*   **Reviewer:** style. **Severity:** Minor. **Section:** Phase 1 and Phase 2, "Tests".
*   **Evidence:** Each is one bullet with about twenty cases, joined by semicolons, for five to seven test files.
*   **Outcome:** It is slow to check that every case was built, and a case is easily missed.
*   **Fix:** One sub-bullet per test file, with its cases.

## Checked, with no finding

*   **Links.** All six linked files exist. Every `G§n` used (3, 5, 6, 9, 10, 11, 13) exists, and 15 and 16 are the next free invariant numbers. OQ 1 to 13 are defined, and every OQ reference names the right question. CUJ 24 follows CUJ 23. `idea-import.md` has an Alternative F on a Sources section, and the skill's import step 6 has five groups, as the target says.
*   **Structure.** Every area the standard requires is there: problem, goals and non-goals, architecture, alternatives with reasons, risks with mitigations, security and limits. Heading levels nest without a gap, the order follows release 4, and tables and code blocks are well formed.
*   **Examples.** The three full hashes have 64 hexadecimal digits. The quotes have 22 to 42 characters, hold no `"` or ` · `, and are in the passages shown, with line breaks read as spaces. Lines 41 and 43 fit a two-line passage followed by the next speaker. "Items 1–4 of 4" and the order of the items are right. A source with one pin is five lines with its blank. The Effects example and the `sources` result use the three outcomes consistently.
*   **Sibling documents.** The brief and the roadmap ("Release 5", "Later") say the same as the target on scope, order, dates, what is assumed (OQ2) and what comes later. The Team Mind brief does too, but for SC 21.
