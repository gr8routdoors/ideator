# Hostile review, round 2: `idea-sources.md` (release 5)

Reviewer: hostile reviewer persona (`plugins/idea/standards/hostile-reviewer.md`), applied to a design document. Reviewed commit: `9eea718`. Evidence comes only from the document and what it relies on: `idea-grammar.md` (G§n), the other designs in the folder, `docs/roadmap.md`, `docs/team-mind-brief.md`, the code under `plugins/idea/`, and Team Mind's code at `c2805f1`. "D:n" means `docs/designs/idea-sources.md` line n at `9eea718`. Code is named by file and line under `plugins/idea/`.

The scope is the owner's and is not raised. A choice the document states openly is raised only where its own rules make it lead to a wrong outcome.

Severity: **high** means a main journey or a Goal breaks as written. **Medium** means a concrete wrong outcome in a case the design allows. **Low** means a wrong statement or a small missing rule.

---

## 1. The first round's findings

"Fixed" means the text now holds in the case the finding gave. "Answered" means an open choice or a stated residual covers it. "Partly" means the case given is closed and the same wrong outcome is still reached another way.

| Finding | Status | Where, and what is left |
|---|---|---|
| H 1 | Answered (OQ4) | D:92, D:515, D:680: the search is called arbitrary, and Part C waits for a test with a bar |
| H 2 | Fixed | D:278–279, D:330: only a UTF-8 file in the repository is read by the writer; a PDF is given as text |
| H 3 | Fixed | D:332–341: standing entries only, states tried from the top |
| H 4 | Fixed | D:259, D:326, D:341: no current citation; any pin's hash is `as read`; a late older text is named (H2-8 for what is left) |
| H 5 | **Partly** | D:314 fixes a renamed file. The exception "still a file … stays the `address`" gives the same false state for other matches (H2-3) |
| H 6 | Fixed | D:326: computed on the target after the merge |
| H 7 | Fixed | D:306: matched one after another, with those already matched added |
| H 8 | Fixed | D:433, Alternative J: old waiting imports are not merged |
| H 9 | Fixed | The same: there is no migrated staging file whose copy could differ |
| H 10 | Fixed | D:326, D:343, D:347: entries with no quote are named (H2-7 for the wording) |
| H 11 | **Partly** | D:417 takes old citations in a migrated file. When the idea has since pinned that document under a real title, the migrated idea breaks invariant 15 and is not saved (H2-5) |
| H 12 | Answered (Non-Goal, Risks row) | D:80, D:292, D:593: refused at staging; joining is left out and the residual is stated |
| H 13 | **Partly** | D:370: the texts now go with the review's record. `--forget S-n` still leaves them while telling the person the text is gone (H2-6) |
| H 14 | Fixed | D:370: compared with every pin |
| H 15 | Fixed | D:359–361 |
| H 16 | Fixed | D:63, D:154, D:343, D:353, D:585: "words", the other heading, and the residual |
| H 17 | Fixed | D:422, D:428: normal form, and an idea that would break an invariant is not saved |
| H 18 | Fixed | The row is gone; D:515, D:530 |
| H 19 | Fixed | D:513, D:521, D:531–532 (see H2-12 for when it is built) |
| H 20 | Fixed | D:423, D:576 |
| H 21 | Fixed | D:300 |
| H 22 | Fixed | D:324 |
| H 23 | Fixed | D:345: raised only while a standing entry cites the source |
| H 24 | Fixed | D:496, D:572 |
| H 25 | Fixed | D:370, D:553 |
| H 26 | Fixed | D:391–396, D:404 |
| H 27 | Fixed | D:130, D:449–471 |
| DC 1 | Answered (OQ4) | As H 1 |
| DC 2 | Fixed | D:19, D:279, D:475, D:586, D:678 (H2-9 for a case where the mark is wrong) |
| DC 3 | Fixed | As H 2 |
| DC 4 | **Partly** | As H 5 (H2-3) |
| DC 5 | Fixed | D:259 |
| DC 6 | **Partly** | D:348 ends the repeat for a file that then stays as it is. For a file that goes on being edited, the entry the person decided to leave is announced again after every edit (H2-1) |
| DC 7 | Fixed | D:255, D:343, D:677 |
| DC 8 | **Partly** | The free name is back and `.sources/` holds pins only. The forget half is H 13 (H2-6) |
| DC 9 | Fixed | D:261 |
| DC 10 | Fixed | D:433 |
| DC 11 | Fixed | D:310 |
| DC 12 | Fixed | D:324 |
| DC 13 | Fixed | As H 18 and H 19. `retrieve_documents` is still not mentioned; nothing depends on it |
| DC 14 | Fixed | D:330, D:160. The fix leaves a file nobody deletes (H2-6) |
| DC 15 | Fixed | D:683–702 |
| DC 16 | Fixed | D:449–471, D:473 |
| ZO 1 | Fixed | D:278 |
| ZO 2 | Fixed | D:473 |
| ZO 3 | Fixed | `--all` and `rev` are gone; D:361 limits `undo --forget` to texts only that record pinned |
| ZO 4 | Answered (Future Improvements) | D:619, D:662 |
| ZO 5 | Fixed | Seven questions, and "Chosen here; say if you disagree" |

**Still open, in part: H 5 with DC 4, H 11, H 13 with DC 8, DC 6.** None is wholly untouched.

---

## 2. New findings

### H2-1. contradiction · medium · "Has a source changed?" (session start): what is remembered is the text, but what the person decided is about an entry

*   **Evidence.** D:348: the state "remembers, for each source, the hash (or `gone`) it last told the person about, and says nothing while that is unchanged. Deciding to leave an entry as it is therefore ends the matter." CUJ 25 (D:149): "Later sessions do not say it again **unless the file changes again**." D:351: the answer is an import, "or nothing". The Goal (D:63): "A changed source is noticed, and the entries it matters to are named."
*   **Outcome.** It goes wrong both ways.
    *   *Too much.* I-4's sentence is dropped from `docs/retry-policy.md` as too detailed. Devon decides that I-4 still holds and does nothing. The file is a living page. Every later edit, a typing error elsewhere included, gives a new hash, I-4's words are still gone, and session start says so again. The matter is not ended. This is the first round's DC 6 for every file that goes on being edited.
    *   *Too little.* The person has been told of hash H for I-4. Then a pull, or an older import merged late, brings I-9, which quotes words that H does not have. The file still has hash H, so session start stays silent, and I-9 is never named there.
*   **Fix.** Remember the entries told about, for each source, in place of the hash. Speak only when an entry is not in that list, and take an entry out when its words are back. It is one list instead of one hash, "ends the matter" becomes true, and CUJ 25's last sentence becomes "Later sessions do not say it again."

### H2-2. gap · medium · "Has a source changed?" (session start): the one notice goes to the agent and counts as told to the person

*   **Evidence.** CUJ 25 (D:149): "At the next session start **the agent is told**". D:348 remembers what it "last told **the person** about". Session start has two outputs: `additionalContext`, which the agent reads, and `systemMessage`, the one line the person sees (`lib/idea/hooks.py:230`). The document plans the line inside the context: it is the first dropped "when the text is over its limit" (D:348), and the limit is on the context (`_fitted_context`, `hooks.py:271–281`). The design counts on sessions with nobody there (`claude -p`, D:539). They run the same hook.
*   **Outcome.** The notice is now given once. If that session is a `claude -p` run, or is about something else and the agent does not pass the line on, the text counts as told and no later session says it. The person first hears of the change at a confirmation, if there is one. The document also does not say that a line left out at the limit is not remembered. Read as written, a busy folder can lose the notice for good.
*   **Fix.** Put the notice in the `systemMessage` too, where the plugin's other counts for the person are. Say that only a notice that was printed is remembered.

### H2-3. contradiction · medium · "Matching" (which address is kept): a source is compared with a file that its newest version was not read from

*   **Evidence.** D:245: the `address` "is where the source was **last read**". D:314: when the staged address differs it becomes the `address`, "but an old address that is still a file in the repository **stays** the `address`, and the staged one is the `also at`". D:330: the state reads the file at the *address*. D:309: a staged address also matches an `also at`. `words gone` is tried before `as read` (D:339–341).
*   **Outcome.** Three ways to it:
    *   *A file that a page replaced.* S-1 is `docs/retry-policy.md`. The team moves the text to the wiki and leaves the file. The agent imports the page with `*same as:* S-1`, the way D:308 gives. S-1 gains v2, read from the page, and keeps the file as its address. I-9 quotes the page. The next session start says `S-1 no longer has the words I-9 rests on`, about a file nobody touched, straight after the approved merge. Changes to the page never show as `not read here`. Importing the file again is `already read` and clears nothing.
    *   *A copy.* `docs/plan-b.md` starts as a copy of `docs/plan-a.md` and is imported while both have the same text. The hash matches (rule 4) and it becomes an `also at` of plan-a's source. Later plan-b is rewritten and imported: rule 2 matches the `also at`, so it is plan-a's "new version". Effects warn that entries from plan-a have lost their words, though plan-a still has them, and entries from plan-b read as `words gone`.
    *   *A path used again.* Last week's `docs/status.md` was moved to an archive and a new one written. Rule 2 makes the new document a new version of the old one. Effects show it, but the person has no way to say "it is another document": `same as` can only join.
*   **Fix.** Remove the exception, so that the staged address always becomes the `address`, as D:245 already says. Then the hash and `also at` need one condition: they match only a source whose own address is not a file in the repository any more. Two files that both exist are two sources. For the third case, accept `*same as:* none`, or state the residual.

### H2-4. gap · medium · "Keeping the text" (the one deletion rule): switching branches deletes copies that the other branch still pins

*   **Evidence.** D:359: "a copy goes when nothing **in this checkout** pins it any more: no idea, no staging file, and no merge that can still be quickly undone", looked at "after a discard, and when a merge's undo copies go (at the next write to the idea …)". Idea files are committed and change with the branch. `.sources/` is git-ignored and does not. The undo copies go on a write to an idea of that number on any branch: `drop_copies` compares only the identifier (`lib/idea/merged.py:274–288`).
*   **Outcome.** On branch `retries`, Sam's pasted chat is imported into IDEA-001 as S-2, merged and committed. Sam switches to `main`, where IDEA-001 has no S-2, and records one entry in it. The undo copies go, no idea in the checkout pins the text, and it is deleted. Back on `retries`, `idea passages IDEA-001 I-9` says `text not in this checkout` for good, because a paste cannot be read again. A discard of any import on `main` does the same once the undo copies are gone. OQ7 and D:573 promise that the text is kept until it is forgotten or nothing pins it.
*   **Fix.** Ask what this *checkout* has imported, not what the branch's ideas say. A copy is kept while a staging file, a merge record's `sources`, or a merge that can still be quickly undone names its hash. Merge records are local and git-ignored, as the copies are, and stay after the undo copies go. Reading every idea file, and the clause on files that cannot be read, then go away. `idea undo IMPORT-NNN --forget` then also deletes the texts that only that import brought, as in release 4.

### H2-5. gap · medium · "Migrating existing ideas" (step 1): an old name is compared with titles only, so a late branch can still leave an idea that cannot be written

*   **Evidence.** D:421: "A name that is already the **title** of one of the idea's sources is that source. Each other name becomes the next `S-n`", with its path or URI as address. Only names of paths among themselves are joined (D:422). In release 5 a new source's title is not its path: the document's own example is `S-2 — Retry design review, 10 Dec` at `docs/meetings/2026-12-10-retries.md` (D:228–229). Invariant 15 (D:408): no address on two sources. D:428: "A migrated idea that would break an invariant is not saved; it is listed with the reason."
*   **Outcome.** After the upgrade the team imports that file, so IDEA-001 has S-2 as above. Then a branch from before the upgrade is merged, with entries that cite `docs/meetings/2026-12-10-retries.md, …`. This is the case D:417 is there for. The name is no title, so it becomes S-3 with S-2's address. Invariant 15 fails and the idea is not saved. "The writer never writes" the old form (D:417), so every later write to IDEA-001 is stopped until someone edits the file by hand and runs `adopt`. This is H 11's outcome again. The same step gives checked copies their numbers ("with the numbers its idea's Sources section gives those names", D:432), and there too the second of two names for one path, which is nobody's title, and a name that only `checked.md` has get no number from the text.
*   **Fix.** One wording: "A name whose title, **address or `also at`** (a path in its normal form) is already on one of the idea's sources is that source." Use it for checked copies too, and say that a name left over there gets the next free number, in the copy only. Add the case to `tests/test_migrate.py`.

### H2-6. gap · medium · "Keeping the text", CUJ 26 and CUJ 28: two copies of a private text that `--forget` does not reach

*   **Evidence.** CUJ 28 (D:177): Sam asks "that the chat **not stay on the machine**"; the agent runs `idea sources IDEA-004 --forget S-2`. D:363: it deletes the pin copies "at once", and is refused only while an import *pins* one.
    1.  *Hostile reviews.* D:370: a hostile review's texts "stay in its own check record, `.review/IMPORT-NNN/sources/`, and go with it … they are not pins", and the agent is given the path of the pin copy so that it can pass it. A text under 400 lines is also written whole into `hostile.md` (`staging.py:1080–1094`), and after the merge both are kept in the merge record until the next write to the idea (`merged.py:159–177`).
    2.  *Pages read again.* D:330: a file given to `idea sources` "from `.scratch/` is **left there**". Nothing else deletes it: `clear_scratch` deletes only files named in a command (`bin/idea:194–213`), and the skill forbids the agent to delete them (`SKILL.md:17`).
*   **Outcome.** (1) A hostile review of IDEA-004 that was given S-2 is waiting, or was the last merge. Sam's chat is still there, in one or two files, after the agent has said that it is gone. (2) On CUJ 26's own main path, where no words are gone and nothing is staged, the whole wiki page stays in `.scratch/` for good, under no source and out of `--forget`'s reach.
*   **Fix.** (1) The record already keeps the name each text was given under, `S-2`. Let `--forget S-n` delete those texts and the `hostile.md` built from them too, or refuse with that review named, as for an import. (2) Leave the file in `.scratch/` only when words are gone, the one case in which it is staged next. Otherwise clear it as every other command does.

### H2-7. error · low · "A citation": by the definition, an entry with no quote has lost its words

*   **Evidence.** D:259: "An entry's words are gone from a source when **none of its quotes** from that source is in the text." D:339 repeats it. A migrated entry has no quotes, so none is in the text. D:343 and D:261 treat it as another case. D:343, "entries that cite the source **with no quote**", also fits an entry with an old provenance and a new `cite` that has a quote.
*   **Outcome.** A builder who writes the rule down as given (`not any(…)`) reports every migrated entry of a newly pinned source as `words gone`, at session start and in Effects, with no quote to show. The second wording lists entries after CUJ 29 step 5 has dealt with them.
*   **Fix.** "…when it has at least one quote from that source and none of them is in the text"; "entries that have no quote from the source at all".

### H2-8. gap · low · "What a new version takes away": wrong or missing warnings when versions do not come in order

*   **Evidence.** D:326 warns "for each new version", for each standing entry of the merged target whose words are not in *that* text. D:556 tells the agent to stage a newer text as a second staged source with the same address. `already read` is no new version (D:314).
*   **Outcome.** (1) S-new1 (older) and S-new2 (newer) are both cited. An entry staged from S-new2's new words gets `S-new1 no longer has the words …`, though S-new1 never had them. (2) A file goes back to v1's text and is imported again: `already read`, so Effects say nothing of I-7, whose only quote is v2's, while `idea sources` says `words gone`. (3) The remark on an older text compares days (D:326), so two imports read on one day and merged in the other order give the warning without the remark.
*   **Fix.** Warn once per source, on the text of the last staged source matched to it, whatever the word in brackets.

### H2-9. error · low · "Reading a source", "The passage view": `text saved by the agent` is inferred, and is untrue of a file that was named

*   **Evidence.** D:279: when the text exists as a file on the machine "that is the file it names", and yet "the passage view marks **such text** as `text saved by the agent`"; D:475 marks all text "the writer did not read itself". The staging file's pin line and the idea's pin hold no such fact (D:386, D:409).
*   **Outcome.** A document outside the repository that is passed untouched (step 5 of Part C, D:531–532) is shown as saved by the agent. For merged entries the mark can only be guessed from the present address, and becomes wrong when a page's source later gets a repository path as its address, or the reverse.
*   **Fix.** Word the mark as what the writer knows: `text given by the agent`. For merged entries leave it out, or say it from the `type`.

### H2-10. error · low · "Waiting imports": the refusal tells the agent to delete its draft first

*   **Evidence.** D:433: "**Discard it** and import docs/x.md again; the items in the file can be used as a draft." `discard` deletes the file and its check record (`staging.py:1356–1367`). While it is not discarded, the skill's matching table has "a passage staged in another staging file for the same target: nothing" (`SKILL.md`, "Importing a source", step 4).
*   **Outcome.** Followed in order, the draft is gone before it is used. Followed the other way, the agent leaves the items out as already staged.
*   **Fix.** "Read it, stage docs/x.md again with quotes, then discard this one", and except such a file from the table's row.

### H2-11. gap · low · "Matching": `same as` when another merge took the address in between

*   **Evidence.** The clash is refused at staging (D:292). At the merge, rule 1 applies first (D:308), and the comparison looks only at the words in brackets and the source matched (D:324), which have not changed.
*   **Outcome.** S-new1 has `same as: S-2` and address U. An import merged in between adds S-5 at U. Nothing the merge compares has changed, S-2 gets U too, and the merge stops on invariant 15 with no word on what to do.
*   **Fix.** Recheck D:292's condition whenever the match is recomputed, and give the hint (drop the `same as` line with `idea replace`).

### H2-12. gap · low · Phases 2 and 5: `file://` addresses become repository paths only in Phase 5

*   **Evidence.** D:532 stores a `file://` URI inside the repository as a path "so the same file imported directly is the same source". D:724 builds it in Phase 5, which "can follow in a later release" (D:669). D:245 accepts any URI before that.
*   **Outcome.** In a release 5 without Part C, `file:///…/repo/docs/x.md` is accepted as a URI, takes text from the agent, and reads `not read here`. After Phase 5 the same file is imported as a path and becomes a second source, and two are never joined.
*   **Fix.** Move the one rule to Phase 2.

### H2-13. inconsistency · low · Hostile reviews: `--source` does not take what `--withdraw-from` takes

*   **Evidence.** D:371 accepts a title or an address when one source has it. D:370 and D:553 take any name that is not an `S-n` as a new document. A hostile review waiting at the upgrade "carries on" (D:433) with texts recorded under old document names.
*   **Outcome.** `--source docs/x.md docs/x.md`, today's habit, gives `S-1: not given` and `docs/x.md: given (new)`, so the reviewer is told that the idea does not cite the document it has just been given. A waiting review whose bundle is rebuilt after the upgrade says the same of each of its texts.
*   **Fix.** Resolve the name as `--withdraw-from` does, and only then treat it as new.

### H2-14. gap · low · "Migrating existing ideas": the result depends on the files the branch has

*   **Evidence.** D:422: the address is the path "when the name is the path of a file in the repository", otherwise `unknown`. Release 3 relied on the migration writing the same text on every branch ("which git merges cleanly", `idea-hostile-review.md:429`).
*   **Outcome.** `docs/x.md` was deleted on trunk and is still on a branch. Each migrates on its own, one writes `unknown` and the other the path, and git reports a conflict in every idea that names it. The Risks rows (D:591, D:594) name other conflicts.
*   **Fix.** Take a name that has the form of a relative path and a file ending as a path whether or not the file is there; its state is `unpinned` either way. Or add the residual.

### H2-15. gap · low · "Reading a source": a text file that is not prose cannot be given as text

*   **Evidence.** D:278: for any valid UTF-8 file in the repository `--source` "is refused as not needed". Headings are found by their `#` marks (`staging.py:1972`).
*   **Outcome.** For an exported wiki page `docs/page.html`, a notebook or an RTF file, release 4 took the extracted text. Now the passage is raw markup in the view, a heading cannot be named, and a quote must avoid tags and `"`.
*   **Fix.** Accept `--source` for such a file when the agent gives it, with the mark, and treat its state as a PDF's. Or say that these are cited by line.

### H2-16. error · low · States: `not read here` says more than is known

*   **Evidence.** D:338: the person is told "that it has not been looked at since the last pin's date". What a check finds is not stored (D:121).
*   **Outcome.** After CUJ 26 step 3 the page was read today with all its words in place, and the next `idea sources` says it has not been looked at since 15 December. The agent offers to read it again at every confirmation.
*   **Fix.** "Last version read on 15 December."

### H2-17. gap · low · G§13: whether a staging file with no staged source has the section

*   **Evidence.** D:409 puts `## Sources` before `## Changes` without saying whether it is there when empty. A staging file must equal its rendering byte for byte (`stagingfile.py`, `_check_exact_form`). Release 4 files without imported claims carry on (D:433).
*   **Outcome.** If the section is always written, every waiting hostile review and correcting import from release 4 fails to parse.
*   **Fix.** Present only when there is a staged source.

### H2-18. gap · low · States: "under another heading" for a passage that is not a heading

*   **Evidence.** D:343 lists entries whose quote is "under another heading than the one cited". A passage may be a line range or a timestamp (D:43).
*   **Outcome.** For a line range, any line added above moves the quote. The builder decides whether every such entry is listed or none.
*   **Fix.** Limit the list to citations whose passage is a heading.

### H2-19. inconsistency · low · CUJ 27: seven passages

*   **Evidence.** D:167: two queries, "Seven passages come back, from four documents". D:530 uses a limit of 20, and D:515 says that a search never comes back empty while anything is stored, which is so because it returns the nearest passages up to the limit, however far they are.
*   **Outcome.** Seven come back only from a store that holds seven. With a working search too, a real store returns 20 for each query, many of no use, and step 4 names no rule for "found": step 7 then lists all of those documents as "found and not read".
*   **Fix.** Correct the journey, and have the agent name only the documents it judged to bear on the problem and did not read.

---

## 3. The journeys, walked

*   **CUJ 24** works as written. The printout, the order of items, the line numbers and the receipt agree.
*   **CUJ 25** works to its end: rule 2 matches, I-4 no longer stands, no warning is given, and S-1 is `as read (v2)`. Its step 2 is where H2-1 and H2-2 apply.
*   **CUJ 26** works. It leaves the page's text in `.scratch/` (H2-6) and a wrong date in the next state (H2-16).
*   **CUJ 27** works on a server with a working search, apart from H2-19.
*   **CUJ 28** works when no hostile review was given the chat (H2-6).
*   **CUJ 29** works. The case beside it, a late branch, does not always (H2-5).

## 4. Checked and not raised

*   **An entry whose words are partly gone.** One quote left counts as support. The document states this, and D:585 states the residual.
*   **A quick undo after `--forget`.** The staging file comes back without its text, as the person asked; "a copy that is not there is never an error" (D:365).
*   **Undo copies and bundles.** An import's bundles are deleted when its check is recorded (`review.py:1037`), so a finished import keeps no other copy of a source.
*   **Titles with a comma** in the staging header's `sources`: the header holds JSON, so nothing breaks.
*   **The two productions of `source-citation`** can be told apart by ` v` and a number after `S-n`, and the last `"…"` is always the quote, because a quote holds none.
*   **The state table's order.** `unpinned` before `gone` hides a deleted file, but nothing can be compared for such a source.
*   **Phases.** Each can be built with what came before. Only H2-12's rule is in the wrong one.

## Summary

The rewrite closed most of the first round, usually by taking something out. No main journey breaks as written. What is left is at the edges of four rules that each look at the wrong thing: session start remembers a text where the person decided about an entry (H2-1), and counts telling the agent as telling the person (H2-2); a source is compared with an address its newest version did not come from (H2-3); the deletion rule asks what this branch's ideas pin, not what this checkout imported (H2-4). The migration compares names with titles only (H2-5), and `--forget` misses two copies (H2-6). H2-3 is mostly fixed by removing a clause, and H2-4's fix no longer reads the ideas at all. The others change what is compared.

**By severity: high 0; medium 6 (H2-1 to H2-6); low 13 (H2-7 to H2-19). First-round findings still open in part: H 5, H 11, H 13, DC 4, DC 6, DC 8.**
