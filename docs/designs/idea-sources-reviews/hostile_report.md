# Hostile review: `idea-sources.md` (release 5)

Reviewer: hostile reviewer persona (`plugins/idea/standards/hostile-reviewer.md`), applied to a design document. Each section's statements are the claims under review. Reviewed commit: `a2d56c8`. Evidence comes only from the document and what it relies on: `idea-grammar.md` (G§n), `idea-import.md`, `idea-hostile-review.md`, `idea-undo-and-reviewers.md`, the brief, `docs/roadmap.md`, `docs/team-mind-brief.md`, the code under `plugins/idea/`, and Team Mind's code at `c2805f1`. "D:n" means `docs/designs/idea-sources.md` line n; "G:n", `idea-grammar.md` line n. Code is named by file and line.

The scope is the owner's and is not raised. The document's open choices (numbers per idea, warn and never block, no normalization, quotes in the committed file, text kept until forgotten) are not raised in themselves, only where the document's own rules make one lead to a wrong outcome.

Severity: **high** means a main journey or a Goal breaks as written. **Medium** means a concrete wrong outcome in a case the design allows. **Low** means a wrong statement or a small missing rule with a limited outcome.

---

## Findings

### H 1. unsupported · high · "Reading from Team Mind"; CUJ 27: search at the named commit does not find documents by meaning

*   **Evidence.** D:465 says of the server at `c2805f1`: "Its embeddings are placeholders at this commit, so a search can rank poorly; that is why the agent reads documents in full and names the ones it did not read." The placeholder is an MD5 digest of the text spread over 16 numbers (Team Mind `markdown.py:11–18`, `retrieval.py:9–21`), and `semantic_search` ranks by distance between the digest of the query and the digest of each paragraph (`markdown.py:111–117`). Two texts about one subject are no nearer to each other than two unrelated ones; only an identical text is near. I ran the same function over 100 paragraphs, two of them on the vendor's rate limit, with five queries on that subject. The two came at places 63 and 77, 63 and 26, 18 and 36, 73 and 67, 72 and 46. The default limit is 5 (`markdown.py:107`).
*   **Outcome.** CUJ 27 step 2 (D:161) and skill step 4 (D:476, "one to three searches") get arbitrary paragraphs. In any folder larger than a few search results, the document that matters is found only by chance, and the agent then reports in good faith that "nothing found bears on the idea" (D:481). The Goal "An import can be drafted from Team Mind by asking for one" (D:65) holds, at the commit the design is written against, only when the person names the document. Reading in full does not help with documents that never came back, and the Risks row (D:538, "The agent names what it found and did not read") covers only what came back. Phase 0's folder of ten documents (D:613) is small enough to hide this.
*   **Fix.** Say plainly that search at `c2805f1` is arbitrary. Then do one of these: state real embeddings as a precondition of CUJ 27; or have the agent list the documents it can reach and choose by name and text. Team Mind already has `retrieve_documents` with `query_mode: "weight"`, which needs no query (`retrieval.py:37–70`) and which the design never weighs. Give Phase 0 item 4 a bar with enough documents to show the difference.

### H 2. contradiction · medium · "Reading a source" (refusals) against Terms: a PDF, or any file that is not UTF-8 text, in the repository cannot be imported

*   **Evidence.** D:40: "For a page or a PDF it is the text as extracted, not the original bytes." D:253: a document that is not a text file is passed as "the text saved in `.ideas/.scratch/`". D:275 refuses the report when "the address is a file in the repository whose bytes differ from the text given". D:274 refuses text that is not UTF-8. The address may only be a repository path, a URI, `pasted by <person>`, or `unknown`, "which only the migration writes" (D:236).
*   **Outcome.** For `docs/vendor-sla.pdf` in the repository, the extracted text always differs from the file's bytes, so the true address is always refused. The file itself is refused by D:274. The same holds for a Word file, and for a text file in another encoding. The agent can only stage it under a false address. Release 2 has no such refusal. A migrated source whose old name is the path of a PDF (D:380) has the same problem later: its state is computed by hashing the PDF's bytes and looking for quotes in them (D:308), so once it is pinned from extracted text it reads `passage changed` for every entry.
*   **Fix.** Apply the byte comparison, and the automatic state, only when the file at the address is itself valid UTF-8 text. For any other file in the repository, accept extracted text, mark the pin as extracted, and give the state `not read here` until text is passed.

### H 3. gap · medium · "Has a source changed?": the states do not cover the case CUJ 25 ends in

*   **Evidence.** The states (D:312–314): `as read` needs the latest pin's hash and "every current citation's quote is in it"; `changed` needs another hash and every current citation's quote; `passage changed` needs "a quote of a *standing* entry" missing. A current citation belongs to any entry, standing or not (D:249).
*   **Outcome.** Follow CUJ 25 (D:144–148). After the merge, S-1's latest pin is v2 and the file has v2's hash. I-4 is superseded, so not standing, and still cites S-1 v1 with a quote that v2 does not hold. So `as read` fails (I-4's quote is missing), `changed` fails (the hash is the latest pin's), and `passage changed` fails (I-4 does not stand). No other row applies. `idea sources IDEA-001` has no state for S-1 straight after the journey that is meant to settle it. The same happens for any source with a discarded or set-aside entry whose words are gone. Two more overlaps have no order: a migrated page outside the repository is both `unpinned` and `not read here`, and a migrated file that was deleted is both `unpinned` and `gone`.
*   **Fix.** Count only standing entries' citations in the first two rows, and say that the rows are read top to bottom, in which order.

### H 4. error · medium · "A citation" (current citation), "Matching", "What a new version takes away": the highest version is not the newest text

*   **Evidence.** The current citation is "the one with the highest version" (D:249). At the merge "a hash the source already has is that version, and any other hash is a new version, one higher than the last" (D:294), and the match is recomputed at the merge (D:296). States compare with "the latest pin" (D:312). So version order is the order of first merging, not the order of the document's texts.
*   **Outcome.** Two cases go wrong.
    *   *A text that comes back.* `docs/retry-policy.md` is imported as v1, changed and imported as v2, then reverted to v1's text. I-7 is cited at v2 with a quote that only v2 has, so the source reads `passage changed` and session start says so. "The answer to a changed passage is an ordinary import of the new version" (D:325), but that import is `S-1 v1 (already read)`. The `cite` it adds is at v1, lower than v2, so I-7's current citation stays the v2 one. The warning cannot be cleared by any import of the current text, and the file never reads `as read`, because its hash is not the latest pin's.
    *   *A waiting import merged late.* IMPORT-004 reads Monday's text; IMPORT-005 reads Tuesday's and is merged first, as v2. IMPORT-004's older text then becomes v3. Effects warn "S-new1 no longer has the passage I-9 rests on" (D:304) for entries taken from the newer text, and `idea sources` compares the file with Monday's pin as the latest.
*   **Fix.** Let the last `also in` line that names the source be the current citation, whatever its version. Take "read now" to be any pin's hash, and say which version it is. Compare a new pin's read date with the last pin's, and leave out D:304's warnings when the text staged is the older one.

### H 5. gap · medium · "Matching" (`same as`) against the states: a file that moved is `gone` for good

*   **Evidence.** Matching rule 1 exists "for a page that moved or was named differently" (D:289). After such a match, "when the staged address differs, it is added as an `also at` line"; the old address is replaced only when it is `unknown` (D:294). The state "reads the source as it is now when the *address* is a file in the repository" (D:308), and is `gone` when "the repository has no file at the address" (D:315). `gone` is raised by `idea check` and at every session start (D:319–322). No command changes a merged source's address (D:491–501).
*   **Outcome.** A teammate renames `docs/retry-policy.md` to `docs/policies/retry.md`. The agent imports it from there with `*same as:* S-1`, which is the way the design gives. S-1 gains an `also at` line and v2, but its `address` stays the old path. From then on it is reported `gone` at every session start, and real changes to the file at its new path are never noticed. The Goal "A changed source is noticed" (D:62) fails for every renamed file. `also at` is also defined as "another address where the *same text* was read" (D:237), which is not true of a `same as` match with a new version.
*   **Fix.** On a `same as` match make the staged address the `address` and keep the old one as `also at`, or have the state read the first `address` or `also at` path that exists.

### H 6. error · medium · "What a new version takes away": a promotion silences the warning

*   **Evidence.** D:304: the warning is given "where a quote is gone, and the import does not withdraw, *move*, supersede or cite that entry again". A move may be `promoted` (`I`→`CN`, `O`→`CN`) or `demoted` to a kind that still stands (G:233–234), and keeps provenance and tail unchanged (G:209).
*   **Outcome.** An import of a page's new version also moves I-4 to a conclusion, confirmed by the approver. The passage I-4 rests on is no longer in that very version. The entry stands, on a higher rung, with a citation whose words are gone, and Effects say nothing. This is the case where the person most needs the warning. "Cite that entry again" has the same hole when the `cite` names another source: it does not renew the lost citation.
*   **Fix.** Leave the warning out only when the entry no longer stands after the merge, or when its current citation of this source is renewed by the import.

### H 7. gap · medium · "Matching a staged source at the merge": two staged sources that are one document

*   **Evidence.** Each staged source is matched against "a source of the target" (D:287–292). Nothing says whether a staged source is matched against one that the same merge has just created or given a version. D:503 makes the case ordinary: "giving the text of a source already staged again is refused … To use a newer text, stage it as a new source", that is, a second staged source with the same address. Invariant 15 (D:369): "no two sources share an address", and "no hash is on two pins of one source".
*   **Outcome.** In an import that opens an idea, or whose document the target does not have yet, S-new1 and S-new2 have one address and two texts, and both are cited. Read as written, neither matches a source of the target, so both become new sources with the same address, and invariant 15 refuses the merge. The person has approved a file that cannot be merged. When the target does have the source, both are "one higher than the last" and get the same version number.
*   **Fix.** Match staged sources one after another, in file order, each against the target with the earlier ones applied. Compute Effects the same way, and add the case to Phase 2's tests.

### H 8. contradiction · medium · "Migrating existing ideas" (waiting imports) against the grammar: a citation with a version and no quote

*   **Evidence.** D:389: a waiting import's sources are "pinned from the source copy in its check record when there is one", and "its citations gain no quote, and the merge does not ask for one". Change 7 (D:371): placeholders "are replaced by the source and version the match gives". Change 2 allows two citations only: with a version *and* a quote, or with neither, the second "only written by the migration" (D:360–361); D:366: "A citation with a version ends in a quote".
*   **Outcome.** The usual waiting import has source copies, because every import staged in a session with `--source` does. After the upgrade its S-new1 has a pin, so the merge writes `S-4 v1, 00:14:20 Priya · <date>`, which the grammar does not allow. Invariant 1 refuses the merge, or the idea no longer parses. Dropping the version instead contradicts change 7 and leaves a pin that nothing cites. The last sentence of D:389 has a similar hole: "a staged source with no pin merges into a source with no pin" cannot hold when another import has pinned that address in the meantime.
*   **Fix.** Say what such a citation becomes. The simplest rule: a staged citation with no quote is merged without a version. Allow that form from a merge too, and define the match of an unpinned staged source with a pinned source.

### H 9. gap · medium · "Migrating existing ideas" (waiting imports): the staging file's own checked copy is not migrated

*   **Evidence.** D:388 rewrites "the copies of the *idea* as last checked (`checked.md`, `full.md`)". For staging files, D:389 rewrites the file and carries over "its check record's target digest", and no more. A staging file has a `checked.md` of its own, and its items are compared with that copy as rendered text (`staging.py:1825–1861`, `1864–1883`).
*   **Outcome.** After the upgrade every imported item and every `cite` of a waiting import reads differently from `.review/IMPORT-NNN/checked.md`, so every one is `CHANGED` and uncovered. If the old copy no longer parses in release 5, all of them are `NEW`. An import that had been checked and was only waiting for approval needs a new check of every imported item. That contradicts what D:386–388 promises ("no entry looks changed") and the verification claim that a migrated idea "asks for no new check" (D:654). Release 3's migration did not have this problem, because it changed no staging file's text.
*   **Fix.** Rewrite the staging file's `checked.md` and any `running.md` with the same names and placeholders. Add "a checked waiting import is still covered after the migration" to Phase 1's tests.

### H 10. gap · medium · "Has a source changed?" and CUJ 29 step 4: once pinned, a migrated source reads `as read` while entries' claims may be gone

*   **Evidence.** Migrated citations have no version and no quote (D:381). When the document is imported again it becomes `S-1 v1` (D:178), so it is no longer `unpinned` (D:317). `as read` asks that "every current citation's *quote*" be in the text (D:312), and the import's warnings look for "the *quote* of every standing entry" (D:304). An entry with no quote cannot fail either.
*   **Outcome.** IDEA-001 has twelve entries from an old transcript or page. It is imported again months later, now without the section four of them came from. The agent cites eight again. The four others keep `S-1, Constraints`. The import warns of nothing, and `idea sources` then says `as read`, for which the person is told "Nothing". Before the import the source at least showed as `unpinned`. The import that was to make the idea traceable hides exactly the entries it could not find, which goes against "nothing claimed that is not known" (D:66).
*   **Fix.** Count current citations without a quote. Show them in the state ("4 entries cite no version") and as an Effects warning at the import that first pins the source.

### H 11. gap · medium · "Migrating existing ideas": a branch from before the upgrade makes a migrated idea unreadable

*   **Evidence.** "After that, any imported claim is written in the new form only" (D:384). The section `## Sources` is what marks a file as written by release 5 (D:353). "An idea changed outside the writer, or one that does not parse, is left as it is and listed" (D:376). `adopt` refuses a file that does not parse (`store.py:952–957`). The non-goal (D:79) covers only an older plugin reading a new file.
*   **Outcome.** A team upgrades on trunk, and every idea is migrated in one commit. A branch opened the week before has merged an import under release 4, which added entries reading `` `imported` · docs/x.md, Limits · … ``. Git joins the added lines without a conflict where they do not touch a rewritten line. The file now has `## Sources` and old citations. It does not parse, the migration does not take it because it is already migrated, `adopt` refuses it, and every command on that idea fails until someone writes sources and citations by hand. Any team with an open branch at the upgrade can meet this. The Risks row on the migration gives its residual as "None" (D:535).
*   **Fix.** Let the migration also take a file that has `## Sources` and citations in the old form (parse the old form, and refuse only to write it), giving each name the next number. Or have the upgrade guide say to merge open branches first, and state the residual.

### H 12. gap · medium · "Migrating existing ideas" with `same as` and invariant 15: two names of one document can never be joined

*   **Evidence.** The Problem's own case is "Two imports of one page can use two names" (D:51). The migration makes "each different name" a source (D:380). `*same as:*` applies before the address match (D:287–290), and then a different staged address is added as `also at`, or replaces an `unknown` one (D:294). Invariant 15 forbids two sources that share an address (D:369).
*   **Outcome.** An idea cites `Retry solutioning` and `https://wiki.example.com/x/Retry-solutioning`, the same page. They become S-1 (`unknown`) and S-2 (the URI). On the next import the page matches S-2. S-1 stays `unpinned`, and "what did we take from this page?" still has two answers. If the agent uses the tool for this, `*same as:* S-1`, the staged address goes to S-1, S-2 already has it, and invariant 15 refuses the merge. Nothing says that staging refuses it first, or what the hint is. No other step joins two sources.
*   **Fix.** Say what `same as` does when another source has the address: refuse at staging with the reason, or join the two sources (keep the numbers and move the address). Name the residual if joining is left out.

### H 13. gap · medium · "Hostile reviews" and "Keeping the text": a text given to a hostile review has no owner and cannot be forgotten

*   **Evidence.** A hostile review takes `--source S-n PATH`, may be given text that no pin has, and "adds no pin" (D:341). Its text goes to `.ideas/.sources/`: "at staging, the writer copies each source text" there (D:331), and `.review/IMPORT-NNN/sources/` is "no longer written" (D:512). A copy goes away by three paths: `discard` and a merge delete copies of *staged* sources (D:333), and `--forget S-n` deletes "the copies of all of S-n's *pins*" (D:335).
*   **Outcome.** Devon gives a hostile review a newer private transcript for S-2. No staged source and no pin names its hash. After the merge or a discard, nothing deletes `.sources/<hash>.txt`, and `idea sources IDEA-004 --forget S-2` leaves it there while reporting S-2's text as deleted. That defeats CUJ 28 (D:168–171), and it contradicts D:519 ("until they are forgotten or their import is discarded"). Release 4 deleted this copy with the check record. Also, nothing records which hash was given for which source, although `idea review-bundle IMPORT-NNN --hostile` rebuilds the bundle from the texts given (`staging.py:1129–1146`).
*   **Fix.** Record the given texts (source, hash) in the hostile staging file's check record. Delete an unpinned copy when that import is merged or discarded, and have `--forget S-n` cover it.

### H 14. error · medium · "Hostile reviews": `given, newer than the version cited` is asserted from a hash that only differs

*   **Evidence.** D:341: the bundle "marks a given text whose hash is not the latest pin's: `given, newer than the version cited`". The same item has the agent pass "the path of a pin copy when there is one". Copies are per checkout (D:510), so a checkout may hold only an old version's copy.
*   **Outcome.** Devon's checkout imported S-3 v1; a teammate imported v2 elsewhere and pushed. Devon asks for a hostile review, and the agent passes the one pin copy here, v1. Its hash is not the latest pin's, so the reviewer is told that the text is *newer* than the version cited, when it is older. The reviewer then raises `error` Flaws on entries that v2 supports. For a migrated source with no pin, the rule has nothing to compare with, and the mark is undefined.
*   **Fix.** Compare with every pin. Say `given, v1` when the hash is a pin's, `given, not a version the idea has read` otherwise, and `given` for a source with no pin.

### H 15. contradiction · medium · "Keeping the text": the merge deletes copies that a quick undo says are kept

*   **Evidence.** D:333: a merge deletes the copies of "staged sources that were not cited". D:334: "A quick undo keeps them: the staging file is back, and pins them." D:370: a staged source is never removed from the staging file. D:628 tests that after an undo "the copies are there".
*   **Outcome.** An import from two documents: the person drops every item of the second, then approves. The merge deletes S-new2's copy. Devon undoes the merge to bring one of those items back, which is CUJ 20 of release 4. The staging file has S-new2 and its pin, but no text. An item that cites it cannot be compared with the text (D:277), and giving the text again is refused (D:503). Release 4 restored every source copy (`merged.py:173` and `:538`).
*   **Fix.** Delete the uncited staged sources' copies when the merge's undo copies go, not at the merge. Or let `idea record --source S-newN` give the same text again when its copy is missing and the hash equals the pin.

### H 16. unsupported · medium · Goals and "Has a source changed?": a source reads as unharmed when its quote is anywhere in it

*   **Evidence.** The Goal: "A changed source is noticed, and the entries it matters to are named. A change that leaves every quoted *passage* in place is only information" (D:62). CUJ 25: "with every quoted passage still there" (D:150). The rule looks for the quote "in *it*", the whole text (D:312–314), not in the cited passage. The quote is 10 to 120 characters, or a whole shorter line (D:245). At staging it must be in its passage (D:277).
*   **Outcome.** The page's "Constraints" section is deleted and its sentence moved under "Superseded limits". Or the sentence stays and the next one now reads "This applies only until March". The state is `changed`, the person is told only if they ask (D:313), and then hears that every quoted passage is still there. The passage is gone or says something else. With a quote that is a short whole line ("Approved."), the check says almost nothing. The document admits the opposite mistake, a quote lost while the claim holds (D:327), but not this one, and Risks has no row for it.
*   **Fix.** Look for the quote in the cited passage as it is now (the document already has the function, D:283) and report "found, but no longer under Constraints" as its own case. Reword the Goal and CUJ 25 to "the quoted words". Add the residual to Risks.

### H 17. error · medium · "Migrating existing ideas" (addresses): the migration can write files that break invariants 1 and 15

*   **Evidence.** D:380: the address "is the name when that is the path of a file in the repository". Each *different* name becomes a source. An address has "no `.` or `..` parts" (D:236), and no two sources share one (D:369). Document names before release 5 are free text (G:441).
*   **Outcome.** `./docs/x.md` is the path of a file in the repository, so by D:380 the migration writes it as an address that D:236 does not allow. If it is normalized, an idea that cites both `docs/x.md` and `./docs/x.md` gets two sources with one address. Either way the migrated idea fails an invariant, and G§10 step 8 (G:513) refuses every later report to it. The person sees an idea that cannot be written since the upgrade.
*   **Fix.** Normalize the path, and let names that normalize to one address share one source, whose title is the first name. Check each migrated idea against the invariants before saving it, and list it as not migrated when it fails.

### H 18. error · low · "Reading from Team Mind": `list_record_types` does not say what the server holds

*   **Evidence.** D:463: "`list_record_types` | What the server holds | Tells an empty server from an empty search". The tool returns the record types the registered plugins declare (`discovery.py:46–66`, `server.py:222–224`). It reads no storage.
*   **Outcome.** An empty server returns the same list as a full one, so an agent that uses it as described tells the person that Team Mind holds documents when it holds none. Phase 5 tests "an empty one" (D:646). At this commit an unfiltered search returns the nearest paragraphs whenever there are any (`storage.py:547–651`), so an empty result already means there is nothing to search.
*   **Fix.** Drop the row, and take an empty search to mean that nothing is indexed.

### H 19. error · low · "Reading from Team Mind": what `get_full_document` returns

*   **Evidence.** D:462: the document "**as it is now**: the file or page behind the URI, read again". The tool first returns a stored `local_payload` when the document's record has one (`retrieval.py:118–128`), and reads the URI only otherwise. For a `file://` URI it uses the path without decoding it (`retrieval.py:132–137`), while ingesting a folder stores encoded URIs (`ingestion.py:77`, `as_uri()`).
*   **Outcome.** A plugin that stores its text returns the text as ingested, and a changed document is pinned as if it had been read today. No plugin in the repository does this at `c2805f1`; the tool's own test does. A document with a space in its path is found by search and then reported by the tool as no longer available, so the agent says it "can no longer be read" (D:166, D:477) of a file that is there. The rule that turns a `file://` URI into a repository path (D:478) also has to decode it, and does not say so.
*   **Fix.** State both facts. Have the agent read a `file://` document in the repository itself, and say that the URI is decoded.

### H 20. contradiction · low · Security and privacy ("Addresses are committed too") against the migration

*   **Evidence.** D:522: "A user name or password in one is refused." The refusal is at staging (D:276). The migration takes a name as the address whenever it is "a URI with a scheme" (D:380), with no such check.
*   **Outcome.** A release 4 name `https://user:secret@wiki…` is written into the new `address` and `title` lines of a committed file, against the stated rule. The secret was already in the file, so this is one more copy, not a first leak.
*   **Fix.** Have the migration write `unknown` for such an address and name the idea in its result. Limit D:522 to new addresses.

### H 21. gap · low · "Finding a passage": a heading that is there twice

*   **Evidence.** D:283 says which passage is meant when a timestamp is there more than once ("the one that holds the quote"), and nothing for a heading. D:621 plans a test for "a heading that is there twice". Today's function takes the first match (`staging.py:1970–1985`).
*   **Outcome.** A design page with "Options" under each of three parts: a correct citation of the second one is refused with "is on line 88, under "Options", not under "Options"". The agent can only fall back to line numbers, which move with every edit.
*   **Fix.** Extend the timestamp's rule to headings.

### H 22. gap · low · "Matching": the `Sources` line in "Same but for numbers"

*   **Evidence.** The match is recomputed at the merge (D:296), and Effects gain a `Sources` line (D:298–302, D:370). A merge is refused when the recomputed Effects differ from those shown in more than numbers (`idea-import.md:649`, `:714`; `stagingfile.py:264–301`). The document does not say how the new line is compared.
*   **Outcome.** The person approves `S-new1 → S-4 v1 (new source)`. Another import merged in between makes it `S-3 v2 (new version)`. Depending on what the implementer picks, the merge goes ahead with a different match than the one shown, or it is refused merely because S-4 became S-5.
*   **Fix.** Compare the staged source and the `how`, and for a match with an existing source its number. Mask the number of a new source and every version.

### H 23. gap · low · "Has a source changed?": `gone` for a source that no standing entry cites

*   **Evidence.** `gone` has no condition on entries (D:315), and "a source that is gone" is raised unasked, by `idea check` and at session start (D:319–322). A source is never removed (D:234), also after `--withdraw-from` (D:342).
*   **Outcome.** A vendor document turns out to be a draft. Everything from it is withdrawn, and the team deletes the file. From then on every session on that idea starts with a line that S-2 is gone, with no entries to name, and nothing the person can do ends it.
*   **Fix.** Raise `gone` only when a standing entry has a current citation of the source.

### H 24. unsupported · low · Goals, "Security and privacy": "the person sees every quote before the merge"

*   **Evidence.** D:64: "The person sees each imported item beside the source's own words before approving, for every import". D:518: "The person sees every quote in the review before the merge." D:445: a person "who says to merge without going through them has decided that; the agent merges". D:534 admits that the agent can fail to show the printout. No rule of the writer ties a merge to `idea passages`.
*   **Outcome.** The one safeguard named for committing words from private chats is stated as a fact, and it does not hold in a case the design allows on purpose. A person can approve quotes they never saw.
*   **Fix.** Say "is shown", and name the exception in both places. When the person merges without going through the items, have the agent say how many quotes will be committed, and from which sources.

### H 25. gap · low · "Hostile reviews": a document the idea does not cite can no longer be given

*   **Evidence.** Release 3's bundle lists "each source given that the idea does not name, marked `given (new)`" (`idea-hostile-review.md:483`, `staging.py:1104`). Release 5 takes only `--source S-n PATH`, and the bundle lists "the idea's sources … each `given` or `not given` as today" (D:341, D:500).
*   **Outcome.** Reviewing an idea against a document it has not imported, such as a new vendor contract, stops working. The document says "as today", and neither "What changes" (D:182–194) nor the non-goals mention the loss.
*   **Fix.** Keep a form for a text that is not a source of the idea, or state that it is dropped and why.

### H 26. inconsistency · low · Change 2 (D:366) against staged citations

*   **Evidence.** D:366: "A citation with a version ends in a quote …; one without a version has none, and any quotation marks belong to its passage." Staged citations have no version and must have a quote (D:262, D:269, D:277). The EBNF of `citation` (D:360–361) has no production for them, and change 4 (D:368) does not say that they end in a quote.
*   **Outcome.** The normative grammar, read literally, takes the whole of `Constraints "no more than 3 retries"` in a staged entry as the passage. In a migrated staging file, where citations have no quote (D:389), a passage that ends in quotation marks (`Decision on "retry"`) cannot be told from a passage with a quote.
*   **Fix.** Give the staged citation its own production in G§13, and say how a migrated one without a quote is read (for example from the source's lack of a `pin`, or from a mark).

### H 27. inconsistency · low · CUJ 24 against the passage view's example

*   **Evidence.** CUJ 24 step 1 (D:126): IMPORT-004 has "three new entries and one change, *all* citing `S-new1`". The view of the same IMPORT-004 (D:412–413) shows Q-new1 as "derived from I-new1: not in a source".
*   **Outcome.** The journey is a test fixture (D:634: "CUJ 24 to 29 with the writer"), and the two descriptions of it cannot both be built.
*   **Fix.** Say "two of the entries and the change cite `S-new1`; the question is derived".

---

## Checked and not raised

*   **A quick undo frees source numbers.** Release 4 refuses an undo while another staging file targets the idea, and no other idea can cite an `S-n`, so a freed number cannot redirect a citation.
*   **`.sources/` in an upgraded folder.** The writer appends a missing line to `.ideas/.gitignore` (`review.py:114–123`), so "by the same means as `.review/`" holds.
*   **Pasted text left in `.scratch/`.** A `--source` file there is deleted once the command succeeds and kept when it is refused (`bin/idea:194–213`), so CUJ 28 and the retries after a refused quote work.
*   **"Nothing was written to Team Mind."** `semantic_search` and `get_full_document` write nothing at `c2805f1`; usage changes only through `provide_feedback`.
*   **Printing a file because an address names it.** The hash condition (D:521) holds for `idea passages`, and `idea sources` prints no text from a file.

## Summary

Part B is sound: the view prints pinned text, and its rules agree with release 2's review. Part A's idea holds, but its rules for versions, states and matching were written for one document read in order, once per import. They give a wrong or missing answer when a text comes back, an older import is merged late, a file is renamed, one document is staged twice, or an entry no longer stands. That last case is where the design's own CUJ 25 ends. The migration covers ideas well. It is weakest where old and new meet: waiting imports (a citation the grammar does not allow, a checked copy left behind), branches from before the upgrade, and entries without a quote that go silent once their source is pinned. Part C rests on a search that, at the commit named, does not rank by meaning.

**Findings by severity: high 1 (1); medium 16 (2 to 17); low 10 (18 to 27). Total 27.**
