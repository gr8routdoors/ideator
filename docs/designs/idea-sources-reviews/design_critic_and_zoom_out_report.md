# Release 5 review: design critic and zoom-out

*   **Document:** `docs/designs/idea-sources.md` at commit `a2d56c8` (draft of 2026-12-26; nothing built).
*   **Personas:** EGM `design_critic.md` (Mode: REVIEW, against the feature specification standard), then EGM `zoom_out.md` with `inventive_catalyst.md`'s questions (Mode: REVIEW, against the zoom-out standard), from `.claude/skills/egm/agents/`.
*   **Checked against:** `docs/designs/idea-grammar.md` (G§n), `idea-import.md`, `idea-hostile-review.md`, `idea-undo-and-reviewers.md`, the brief, `docs/roadmap.md`, `docs/team-mind-brief.md`; the code under `plugins/idea/` (`lib/idea/staging.py`, `review.py`, `merged.py`, `migrate.py`, `stagingfile.py`, `bin/idea`, `skills/idea/SKILL.md`); and Team Mind's code at `c2805f1`.
*   **Severity:** *Blocker*: a part cannot do its main job as written. *Major*: a wrong result in a case the spec covers, to settle before building. *Minor*: a gap or a needless piece with a small effect. The scope itself is the owner's and is not questioned.

| | Blocker | Major | Minor |
|---|---|---|---|
| Design critic (DC) | 1 (DC 1) | 9 (DC 2 to DC 10) | 6 (DC 11 to DC 16) |
| Zoom out (ZO) | 0 | 0 | 5 (ZO 1 to ZO 5) |

---

## Part 1: Design critic

### DC 1. Blocker: at the commit the spec is written against, Team Mind's search does not rank by meaning or by words

*   **Section:** "Reading from Team Mind"; "Drafting an import, step by step", step 4; CUJ 27 step 2; OQ4.
*   **Evidence.**
    *   Spec: "Its embeddings are placeholders at this commit, so a search can rank poorly; that is why the agent reads documents in full and names the ones it did not read." CUJ 27: "Seven passages come back, from four documents. It reads the three that bear on the problem".
    *   Team Mind `src/team_mind_mcp/markdown.py`, `_mock_embed`: the vector is the 16 bytes of the text's MD5, and zeros. `semantic_search` ranks by distance between such vectors (`storage.py`, `retrieve_by_vector_similarity`), with a default limit of 5. There is no keyword search.
    *   Computed with the same formula: for the query `vendor rate limits`, "Office plants are watered on Monday." and "Lunch menu for the week" rank ahead of "The vendor rate limit is 100 calls per second."
*   **Outcome.** The order of results is arbitrary, not poor. In a store of any size, one to three searches return passages unrelated to the request, step 4 picks documents from them, and the agent either drafts from the wrong ones or says that nothing bears on the idea. That last answer is false when the document is there, and the person has no way to tell. Reading documents in full does not help, because the right document was never listed. Phase 0 step 4 uses ten documents, so with a limit of five or more it can pass by luck.
*   **Fix.**
    1.  Say it plainly in "Reading from Team Mind" and in OQ4: "at this commit the search is a stand-in and does not find documents by content". It is the fact Devon needs to answer OQ4.
    2.  Give Phase 0 step 4 a bar and a consequence: with at least 50 documents, ten questions, each with one right document; the right one is among those listed for at least eight. If it is not met, Phase 3's Part C and CUJ 27 wait for a Team Mind that meets it, and Parts A and B ship without them (they are "useful without Part C" already).
    3.  If Part C must work at this commit, change step 4: call `semantic_search` with a limit large enough to return the store, and let the agent choose by the passages' text (each result's `metadata.chunk`), not by rank. State the size of store up to which that is affordable. Beyond it, only a document the person names is imported.

### DC 2. Major: for anything that is not a file, the "source text" is retyped by the agent, so the passage view and the hash are a retelling after all

*   **Section:** "Reading a source"; Overview, Part B; Alternative G; "Drafting an import", step 5; CUJ 26 step 2.
*   **Evidence.** "otherwise the text saved in `.ideas/.scratch/`"; "Each text is saved to `.scratch/`"; against "printed by the writer from the text that was read and pinned, not retold by the agent" and "A printout from the pinned text cannot misquote." The skill's only way to save such text is the Write tool (`SKILL.md` line 17), which has the agent write the whole text out again. The writer compares bytes only for a file in the repository. Some page-reading tools return a digest of a page, not its text.
*   **Outcome.** For wiki pages, connector results, pasted text and every Team Mind document outside the repository, the agent can shorten or smooth a line while saving it. The quote is then found in the agent's own version, and the person sees that version under the claim as "the source's own words". The check that Part B exists for passes on a paraphrase. In CUJ 26, a second read saved slightly differently reports `passage changed` on a page nobody edited. Phase 0 step 2 would show this, but "decides only what the guide says about pages".
*   **Fix.**
    *   Prefer bytes the agent did not write. Whenever the text exists as a file on the machine, `--source` names that file. This covers every Team Mind document at `c2805f1`: its only ingester, `markdown.py`, skips any URI that is not `file://` (`else: continue`). Where a page can be downloaded with a command, save that output.
    *   Let the writer record which case it was, and have the view's source line end with `text as saved by the agent` when the text came from `.scratch/`. The idea file needs nothing.
    *   Correct the Overview's and Alternative G's claim to match.
    *   Phase 0 step 2: also compare the saved text with the page's text, and stop if lines were dropped or reworded.

### DC 3. Major: a PDF or an office document in the repository can no longer be imported

*   **Section:** "Reading a source", the refusals; Terms, "Source text"; "Has a source changed?".
*   **Evidence.** The report is refused when "the address is a file in the repository whose bytes differ from the text given", and when "the text is not UTF-8". Terms: "For a page or a PDF it is the text as extracted, not the original bytes."
*   **Outcome.** For `docs/vendor-sla.pdf`, the extracted text differs from the file's bytes (first refusal), and the file itself is not UTF-8 (second refusal). There is no accepted way to stage it, though release 4 imports it. If the agent gets round it with another address, a later comparison by address fails too: hashing the PDF's bytes against a pin of extracted text, and searching those bytes for quotes, gives `passage changed` for every entry, at every session start.
*   **Fix.** Compare with the file, at staging and in `idea sources`, only when the file is itself UTF-8 text. Otherwise the text given is accepted as extracted, and the source's state is `not read here` until text is given. ZO 1 makes this simpler still. Add a PDF in the repository to Phase 2's tests.

### DC 4. Major: a source that moved stays `gone` for good

*   **Section:** "Matching a staged source at the merge"; "Has a source changed?".
*   **Evidence.** Match 1 is "for a page that moved or was named differently". Then: "When the staged address differs, it is added as an `also at` line; when the source's address or type is `unknown`, the staged one replaces it." State `gone`: "The repository has no file at the address".
*   **Outcome.** `docs/retries.md` (S-2) is renamed to `docs/design/retries.md`. The person imports it again with `*same as:* S-2`, or it matches by hash. S-2 keeps the dead path as its `address` and gets the live one as `also at`. The state reads only the address, so S-2 is `gone` at every `idea check` and every session start from then on, and changes to the file at its new place are never noticed. No command corrects it. The same happens to a page whose URL changed, except that there the agent is sent to the old URL each time.
*   **Fix.** The address of the latest version read is the `address`; the earlier one moves to `also at`. Refuse a staged address that already belongs to another source of the idea than the one named by `same as`, since invariant 15 forbids it anyway. Test: rename, import again, state `as read`.

### DC 5. Major: when a source goes back to an earlier text, its warning can never be cleared

*   **Section:** "A citation" (current citation); "Matching a staged source at the merge"; invariant 15.
*   **Evidence.** The current citation is "the one with the highest version". "With 1 to 3, a hash the source already has is that version". Invariant 15: "no hash is on two pins of one source". `also in` notes are never removed (G§3).
*   **Outcome.** S-1 v1 says "at most three attempts". v2 says "no more than 3 tries", and a `cite` moves I-4 to v2. The edit is then reverted. The file has v1's hash, so an import of it gives v1, and a new `cite` of I-4 is a v1 citation. The v2 citation stays the current one, and its quote is not in the file. I-4 is reported as `passage changed` for good, although the document says exactly what I-4 says and I-4 cites those words.
*   **Fix.** Drop the notion of a current citation. An entry's passage is gone when **none** of the quotes with which it cites that source is in the text. That is one rule in place of an ordering of versions with two tie-breaks, and it needs no other change. Trade-off: an entry that cites two different passages of one source is not reported while either one is left, which is reasonable, since it still has support.

### DC 6. Major: a warning the person has dealt with comes back at every session start

*   **Section:** "Has a source changed?"; CUJ 25; OQ7.
*   **Evidence.** "**Session start** adds one line for the selected idea"; "The answer to a changed passage is an ordinary import of the new version, or nothing." The table gives `passage changed` whenever "A quote of a standing entry is not in it", also when the text has the latest pin's hash.
*   **Outcome.** Two ordinary decisions do not end the warning. (1) "Nothing": the section was removed as too detailed, and I-4 is still true. (2) Importing v2 and deciding to leave I-4 although Effects warned about it: the state is still `passage changed`, against the very version just reviewed. In both cases every session opens with the same line until I-4 is superseded or withdrawn. A line that is always there is soon ignored, which is the spec's own reason against blocking (Alternative E), and then a real change goes unseen too.
*   **Fix.** Raise it once per text. The writer keeps, in its state folder, the hash it last told the person about for each source, and session start speaks only when the file's hash is neither that one nor the latest pin's. `idea sources` and `idea check` go on showing the state. If even that is too much, drop the session-start line and keep the check at the gates, which is where a stale passage does harm.

### DC 7. Major: nothing requires the quote to hold the words the claim turns on, so the change Part A is for can pass as "changed, every quote still there"

*   **Section:** "A citation"; Terms, "Quote"; OQ6; "Has a source changed?"; Phase 0 step 1.
*   **Evidence.** "**Quote**: a few words copied from the passage." The rules are length, characters and spacing only. The state looks for the quote anywhere in the text: "every current citation's quote is still in it". OQ6: "The quote is what separates 'the page changed' from 'the page no longer says this'".
*   **Outcome.** I-4, "Retries are capped at three attempts", quotes `the vendor client stops retrying after`. The page changes three to five (CUJ 25's own case). The quote is still there, the state is `changed`, and nobody is told. The same happens when a short quote also occurs elsewhere, or when the passage moves under a heading such as "Superseded limits". The goal "A changed source is noticed, and the entries it matters to are named" fails silently, and "every quoted passage still there" reads as reassurance.
*   **Fix.**
    *   Add a rule to the skill and to `idea-standard.md`: the quote holds the words that would have to change for the claim to stop being true (the number, the name, the "must" or "not"). It costs one sentence.
    *   For a passage given as a heading or a timestamp, look in that passage first. When the quote is only elsewhere, report it with where it is now, as the staging refusal already does.
    *   Give Phase 0 step 1 a second measure: for each quote written, would changing the claim's key value in the source break it? *Bar:* 90%.

### DC 8. Major: a hostile review can no longer be given a document the idea does not cite, and texts given to one are never deleted

*   **Section:** "Hostile reviews, bundles and withdrawing"; "Keeping the text"; "The commands".
*   **Evidence.** "**A hostile review** takes `--source S-n PATH`. The bundle lists the idea's sources in place of document names, each `given` or `not given` as today". Today there is a third case: `given (new)`, a document given that the idea does not name (`idea-hostile-review.md`, "The hostile bundle", item 3; `staging.py` line 1104; `tests/test_hostile.py` line 197; and the hostile reviewer's section of `idea-standard.md`, line 241). On the texts: "A hostile review adds no pin"; `--forget S-n` "deletes the copies of all of S-n's pins"; the merge rule covers "staged sources that were not cited", and a hostile review has no staged sources.
*   **Outcome.**
    *   An idea built in conversation has no sources, so its hostile review cannot be given any document, for example the runbook it should be checked against. Release 4 allows this. The spec does not list it as a change.
    *   A newer text given for S-3 is copied to `.ideas/.sources/` under a hash that no pin has. When the review is merged, no rule deletes the copy and no command can name it. A private page stays on the machine after the person ran `--forget S-3` and was told that it is gone.
*   **Fix.** Keep a hostile review's texts in its own check record, as today, deleted with it. Accept either `S-n` or a free name in `--source` there, and keep `given (new)`. `.sources/` then holds pinned texts only, which makes its deletion rules true as written.

### DC 9. Major: what to stage for an entry that still holds after a re-import is not decided, and one reading floods the review

*   **Section:** "A citation"; CUJ 29 step 4; Phase 3 (`SKILL.md` step 4).
*   **Evidence.** "when a document is imported again and an entry still holds, a `cite` moves it to the new version"; CUJ 29: "Entries that still say what it says get an `also in` note with a quote". The skill's present rule for that case is the opposite: "nothing; list it as 'already imported'" (`SKILL.md`, "Importing a source", step 4, first row). Phase 3 lists step 4 among the changed steps without saying how it changes.
*   **Outcome.** Read as the spec states it, importing a new version of a transcript that 30 entries came from stages 30 `cite` changes for a one-line edit. The person goes through three pages of them, and the idea gains 30 permanent lines each time. The one item that matters is among them.
*   **Fix.** State the rule: stage a `cite` only when the entry has no quote for this source (migrated), or its quotes are no longer in the new text and the entry still holds. An entry whose quote is still there needs nothing, because the state goes by quotes (with DC 5's rule, that is complete). Then say what pins the new version when nothing is staged: nothing does, and the state stays `changed`, which is not raised.

### DC 10. Major: a waiting import that is migrated merges into something the grammar cannot write

*   **Section:** "Migrating existing ideas", "Waiting imports"; "Changes to the grammar", items 2 and 5.
*   **Evidence.** Waiting files get "staged sources, pinned from the source copy in its check record when there is one" and "Its citations gain no quote, and the merge does not ask for one." But the grammar has `citation = "S-" number " v" number ", " passage " " quote | "S-" number ", " passage`, the second "only written by the migration".
*   **Outcome.** After the match gives S-3 v1, the merge must write either `S-3 v1, passage` without a quote, which breaks invariant 1 and is refused, or `S-3, passage`, which says "version unknown" for a text that is pinned, and which the merge is not supposed to write. The person's approved import cannot be merged, or loses its pin silently. Also, the text says that the *idea's* checked copies are rewritten, but not the staging file's own (`.review/IMPORT-NNN/checked.md`, which `staging.uncovered` compares), so every item of a checked import would count as unchecked.
*   **Fix.** Cut this machinery. Staging files are local to one checkout and short-lived. The guide already says to undo first; let it say "merge or discard waiting imports first" too. A release 4 staging file with imported items then allows only `discard`, with the hint to import the document again. One that holds only Flaws has no citation to rewrite and carries on. Cost: someone who skips the advice stages one import again. If it is to be migrated after all, treat its names as the idea migration does (no pin, no version), allow the merge to write the short form, and rewrite its checked copies.

### DC 11. Minor: a migrated page and its next import become two sources

*   **Section:** "Migrating existing ideas", step 1; "Matching a staged source at the merge".
*   **Evidence.** A name that is no path or URI gets address `unknown`, and "`unknown` never match[es] by address". A path that does not exist on the branch being migrated is `unknown` too.
*   **Outcome.** "Retry solutioning page" is S-2 with address `unknown`. Importing the page by its URL makes S-5, unless the agent thinks of `same as`. A source is never removed and two are never joined, so `--withdraw-from S-5` misses what came in as S-2, and the question "what did we take from this page?" again has two answers.
*   **Fix.** Add to match 2: the staged address or title equals the *title* of a source whose address is `unknown`. Otherwise, when a new source is about to be made and such sources exist, Effects names them once.

### DC 12. Minor: a renumbered source makes an approved import ask for approval again

*   **Section:** "Matching a staged source at the merge" (the Effects line).
*   **Evidence.** `- Sources: S-new1 → S-3 v2 (new version), …`, recomputed at the merge. The rule in I"Same but for numbers" leaves out only the `New entries` and `Size after merge` lines and masks only entry numbers. The spec does not say how the new line is compared.
*   **Outcome.** Two imports wait for one idea, each with a new source. Merging the first turns the second's `S-4 v1` into `S-5 v1`. By the rule as written, Effects then differ, and the merge is refused with "the import's effects changed", though nothing the person judged has changed. The code compares a fixed list of fields (`stagingfile.py`, `_normalized`), so a builder who only adds the line gets the opposite: a change from `new source` to `new version` passes unseen.
*   **Fix.** State that source numbers and versions are masked like entry numbers, and that what is compared is the words in brackets (`new source`, `new version`, `already read`).

### DC 13. Minor: facts about Team Mind to correct

*   **Section:** "Reading from Team Mind".
*   **Evidence and outcome.**
    *   `list_record_types`: "What the server holds … Tells an empty server from an empty search". It returns the record types that the enabled plugins declare (`discovery.py`, `get_record_type_catalog()`), whether or not a document was ever ingested. So an empty server is reported as one that holds documents. A search needs no such help: nearest-neighbour search returns something whenever anything is stored, so no result means an empty store.
    *   There is a second search tool, `retrieve_documents` (`retrieval.py`), not mentioned.
    *   `get_full_document` does not decode the URI's path. Directory ingestion writes percent-encoded URIs (`as_uri()`), so `docs/rate limits.md` fails with "Document no longer available", and the skill would tell the person that an existing document is gone.
*   **Fix.** Drop `list_record_types` from the table and the skill. Have the writer decode a `file://` URI before it compares it with the repository's path. When `get_full_document` fails for a `file://` URI, look for the file before calling it unreadable.

### DC 14. Minor: comparing a page deletes the text needed for the import that follows

*   **Section:** CUJ 26 step 2; "The commands" (`idea sources … --source S-n PATH`, "Writes nothing").
*   **Evidence.** `bin/idea`, `clear_scratch`: a `--source` file in `.scratch/` is deleted once the command has succeeded.
*   **Outcome.** The agent reads the page, compares it, and finds a passage gone. To stage the new version it must read and save the page again, which costs a second read and may give a different text from the one just reported on (DC 2).
*   **Fix.** Do not clear the `--source` files of `idea sources`; the staging that follows, or the usual clean-up, does it. Say so in the commands table.

### DC 15. Minor: Phase 1 cannot pass the existing tests on its own

*   **Section:** "Detailed Implementation Plan": "Each is built and tested with only what came before it, and pushed when its tests pass."
*   **Evidence.** Phase 1 changes the citation form in `document.py`, `report.py` and `stagingfile.py`. The code that reads the old form (`provenance.source.partition(", ")` in `staging.py`, `merged.py` and the withdraw planner) and `--source NAME PATH` change in Phase 2.
*   **Outcome.** Between the phases every staging, merge, withdraw and hostile test fails, or the builder writes a bridge for both forms and throws it away.
*   **Fix.** Make Phases 1 and 2 one pushed step, or split differently: Phase 1 is only `sources.py` and its tests (finding passages and quotes, hashing, keeping), which nothing depends on yet; Phase 2 is the grammar, the migration, staging and merging together.

### DC 16. Minor: the worked example contradicts the text

*   **Section:** CUJ 24; "The passage view".
*   **Evidence.** CUJ 24 step 1: "three new entries and one change, all citing `S-new1`"; the printout has Q-new1 "derived from I-new1: not in a source". "**Items** are in staging-file order", which G§13 defines as R, A, Q, O, I, …; the printout shows I-new1, Q-new1, R-new1. The printout also shows R-new1 as `(should)` already, while in CUJ 24 step 4 the person asks for that change.
*   **Outcome.** The printout is the only definition of the view's format. A builder who copies its order breaks the stated rule, and a test written from the rule fails against the example.
*   **Fix.** Reorder the printout (R-new1, Q-new1, I-new1, C-1), and correct the CUJ's wording.

---

## Part 2: Zoom out

The objective is clear, the root problem is the right one, and the three parts share one mechanism (a pinned text and a quote found in it). Reusing the import review unchanged, keeping Team Mind out of the writer, and rejecting blocking, a shared registry and committed texts (Alternatives A, D, E and H) are the simple choices and are well argued. What follows can be cut or made simpler. The largest simplifications are already in Part 1: no "current citation" (DC 5), a hostile review's texts left where they are (DC 8), `cite` only where needed (DC 9), and no migration of waiting imports (DC 10).

### ZO 1. Minor: `--source` for a file in the repository says the same thing twice

*   **Section:** "Reading a source"; "Drafting an import", step 6; "The commands".
*   **Evidence.** The report has `*address:* docs/retries.md`, and the command must repeat it: "a staged source has no `--source` text" is refused, and so is "a file in the repository whose bytes differ from the text given".
*   **Outcome.** The most common source needs an argument that can only be right or be refused, plus a refusal, a hint and tests to police it. That refusal is also what breaks PDFs (DC 3).
*   **Fix.** When the address is a UTF-8 text file in the repository, the writer reads it itself, and `--source` for it is refused as not needed. `--source` is only for text that cannot be read at the address. One argument, one refusal and DC 3 go away together, and the agent cannot hand over a retyped copy.

### ZO 2. Minor: the passage view numbers items a second time

*   **Section:** "The passage view"; "The review, step by step", items 2 and 3.
*   **Evidence.** The printout heads an item `3. R-new1`, and the summary is to "name items by number". Placeholders are stable and never reused (G§13); the ordinals are the position in the file.
*   **Outcome.** The person says "drop 2", then, still looking at the first page, "8 should be a should". After the drop, 8 is another item, and the agent changes the wrong one or has to ask. The spec does not say what number an item gets when `idea passages IMPORT-NNN R-new1` prints it alone.
*   **Fix.** Drop the ordinals and use the placeholder everywhere. Keep "items 1–10 of 23" in the heading for paging.

### ZO 3. Minor: three small pieces that nothing uses

*   **Section:** "The commands"; "A source in the idea file"; "Keeping the text".
*   **Evidence and outcome.**
    *   **`idea sources --all`** is in no CUJ, only in OQ5's argument. It groups by address, so it says nothing about pasted text or migrated names. A search for the path in `.ideas/` answers the same question.
    *   **`rev`** is "never compared", and no output is said to show it. It adds a line form in reports, a part of the pin line in two grammars, and a field of `replace`.
    *   **Two ways to forget.** `idea undo IMPORT-NNN --forget` would also delete "the copies of the versions that import read", even when another import or idea rests on the same version. A person tidying up one merge record loses the passage behind other entries.
*   **Fix.** Leave out `--all` and `rev` until someone asks for them. Let `undo --forget` delete the merge record only, and `sources --forget` be the one way to delete a text; the skill's privacy paragraph then names one command.

### ZO 4. Minor (false compromise): for a file in the repository, git already keeps the old text for every teammate

*   **Section:** Alternatives C and D; "Keeping the text"; "The passage view", "For an idea"; CUJ 25 step 3.
*   **Evidence.** "The quote carries what a teammate needs to find the place", and the old passage comes "from this checkout's pin copy". Alternative D accepts that only the importing checkout can show it, because committing texts would publish transcripts.
*   **Outcome.** The teammate who did not run the import gets the same session-start notice ("S-1 no longer has the passage I-4 rests on"), asks what it used to say, and is told `text not in this checkout`, although the old version is in the repository's history. A document in the repository is already shared, so the privacy reason does not apply to it.
*   **Fix.** When there is no copy and the address is a repository path, look through the versions of that path in git for one whose SHA-256 is the pin's, and print from it. The hash makes the match certain. *Cost:* one bounded walk of the file's history (say, its last 50 versions), only for `idea passages IDEA-NNN`; nothing is found if the version read was never committed. If it is not wanted now, name it in "Future Improvements" and in Alternative D.

### ZO 5. Minor: thirteen open questions, six of them not worth asking

*   **Section:** "Open Questions", OQ5 to OQ13.
*   **Evidence.** OQ11 and OQ12 say of themselves "two constants change" and "one number in the skill changes". OQ11 is also decided in Phase 0 step 3. OQ13 recommends "later", and the same thing is already a Non-Goal. The brief records that the last design's questions were not answered one by one.
*   **Outcome.** Devon meets thirteen questions, with OQ1 (which must be answered before Phase 1) among constants. As with the last design, they stay "proposed, not decided", and the build waits or goes ahead on guesses.
*   **Fix.** Keep OQ1 to OQ4, and the three that change what the person gets: OQ6 (quote required), OQ7 (warn or block) and OQ8 (texts kept). Move the other six to a short list, "Chosen here, say if you disagree".

---

## What was checked and holds

*   The scope matches the brief and the roadmap. The Alternatives Rule is met: nine alternatives, each with a concrete reason, and no rejection is attributed to Devon without a date.
*   Dropping a staged source that nothing cites, recomputing the match at the merge, and the hash rules for `new version` against `already read` agree with one another, apart from DC 4 and DC 5.
*   A quick undo after a release 5 merge restores the file whole, so it takes the source and pin out with the entries, and the staging file still finds its text in `.sources/`.
*   The writer opens no URI and does not follow an address or a symbolic link out of the repository, and it prints a repository file only when its bytes have the pin's hash. So an address committed by someone else cannot make it print another file.
*   Finding a passage by quote mends a real fault: today's paragraph rule returns a whole transcript that has no blank lines (`staging.py`, `_passage`).
