# Review: implementation readiness and codebase details

**Target:** `docs/designs/idea-sources.md` (release 5), all of it. Nothing in it is built.
**Reviewed commit:** a2d56c8.
**Personas:** EGM `implementation_readiness.md` (Mode: REVIEW), then EGM `codebase_details.md` (Mode: REVIEW), from `.claude/skills/egm/agents/`.
**Checked against:** `plugins/idea/lib/idea/*.py`, `plugins/idea/bin/idea`, `plugins/idea/skills/idea/SKILL.md`, `plugins/idea/standards/`, `docs/designs/idea-grammar.md` (G§n), and Team Mind at `c2805f1`. Code was read, not changed. The existing suite passes (`python3 -m unittest discover -s tests -t .`: 610 run, 9 skipped). The outcomes below follow from reading the code; none was reproduced, since the release 5 code does not exist.
**Severity:** Blocker = built as written, it loses data or cannot meet the document's own rules. Major = a wrong result a user would meet, or a choice the implementer would have to make. Minor = a small gap or a line to correct.

Python files named without a folder are in `plugins/idea/lib/idea/`; `SKILL.md` and `idea-standard.md` are the plugin's; `markdown.py`, `retrieval.py` and `storage.py` in CD 10 are Team Mind's. The scope is not questioned.

---

## Part 1: implementation readiness

### IR 1. Waiting imports and checked copies are never migrated in a checkout that pulls the migrated ideas. (Blocker)

**Section:** "Migrating existing ideas": "Each staging file whose target is migrated, or that opens a new idea, is rewritten **in the same command**"; "The migration rewrites those copies with the same name-to-number table".

**Evidence.** Idea files are committed, but staging files and check records are git-ignored and belong to one checkout. The migration is driven by ideas still in the old form, and it stops when there are none:

```python
# migrate.py:90-92
pending, every = _read_folder(s, result, trusted)
if not pending:
    return result
```

**Outcome.** Priya upgrades, and her first write migrates every idea, as in CUJ 29. Sam has IMPORT-007 waiting, pulls Priya's commit and upgrades. No idea in Sam's folder is pending, so nothing rewrites IMPORT-007, `checked.md`, `full.md` or `running.md`. Two things follow:

*   IMPORT-007 still has `document, passage` citations and no `## Sources`. `_load_staging` (`staging.py:363-372`) refuses it as "not a valid staging file", with the hint to discard it and stage again (`staging.py:51`). The import is lost.
*   The idea's old `checked.md` either does not parse or differs in every imported entry. `diff` compares `e.render()` (`review.py:311-341`), so each imported entry becomes an unchecked change. `bring_up_to_date` (`review.py:241-279`) resets the copy only when nothing was uncovered and no check was running.

The same happens in one checkout when a waiting import opens a new idea and the folder has no idea to migrate.

**Fix.** Decide by each file's own form, not by the idea's: at the start of every writing command, migrate each idea, staging file, `checked.md`, `full.md` and `running.md` that is still in the old form. For an idea that is already migrated, take the name-to-number table from its Sources titles ("A migrated source keeps its old name as its title" makes this possible). Add a test: migrated ideas pulled into a checkout that holds a waiting import and a running check.

### IR 2. A migrated waiting import has no legal citation, neither in the staging file nor after its merge. (Blocker)

**Section:** "Migrating existing ideas": its document names "become staged sources, **pinned** from the source copy … Its citations gain **no quote**, and the merge does not ask for one"; "Changes to the grammar" 2: `citation = "S-" number " v" number ", " passage " " quote | "S-" number ", " passage` "(only written by the migration)"; change 7: placeholders "are replaced by the source and version the match gives".

**What is wrong.** Three rules do not fit together.

1.  *After the merge.* The staged source is pinned, so the match gives `S-2 v1`, and the merge writes `S-2 v1, Constraints`. A citation with a version must end in a quote, so the new idea file breaks invariant 1. `_check_invariants` (`apply.py:1085-1089`) checks the idea as built, not the text, so it depends on the implementer whether the merge is refused or an unreadable file is written.
2.  *In the staging file.* The EBNF has no citation of an `S-newN`; only prose describes it. A new one is `S-new1, Constraints "no more than 3 retries"`, a migrated one `S-new1, Constraints`. Neither has a version, and the rule that separates the two forms ("A citation with a version ends in a quote … one without a version has none") is about versions. A migrated passage that ends in quotation marks, such as `section "Limits and retries"`, therefore reads as passage `section` with a quote nobody chose.
3.  *Phase 1's test* "a waiting import with and without source copies, then merged" has no expected result in the document.

In an idea file the two forms *can* be told apart: `S-n vN, ` against `S-n, `, and a quote holds no `"`, so the last `"…"` is the quote. The gap is only in staging files and in what they merge to.

**Fix.** State both rules in the grammar:

*   A citation without a quote merges as `S-n, passage`, with no version, even when its source has a pin. The pin is still added to the source.
*   Give staged citations their own production, with a mark for the migrated kind, for example `staged-citation = "S-new" number ", " passage " " quote | "S-new" number " unquoted, " passage`. The second is only written by the migration and refused in a report.

### IR 3. What `--expect` and "effects changed" do with the Sources line is not defined, and both simple answers are wrong. (Major)

**Section:** "Matching a staged source at the merge": "The writer recomputes the match at every staging command and at the merge, so an import merged in between is taken into account"; "Effects show it on one line".

**Evidence.** The merge compares the Effects the person saw with new ones, `same_but_for_numbers(shown, m.view.value)` (`staging.py:1433`). `_normalized` (`stagingfile.py:264-294`) lists each key it compares, leaves out the new-entries line, hides only numbers given by moves and re-adds, and compares warnings exactly. The document does not say how `sources` enters it.

**Outcome.**

*   *Compared as written:* another import adds a source first, `S-new1 → S-4 v1` becomes `S-5 v1`, and the merge is refused with `effects_changed: true`. The person must approve again for a number.
*   *Left out:* `S-new1 → S-4 v1 (new source)` becomes `S-1 v2 (new version)`, and the result says `effects_changed: false`. The skill then merges "without asking the person again" (`SKILL.md:219`).
*   *After the upgrade:* a migrated staging file has stored Effects without the line, so its first merge is refused as "IDEA-NNN has changed since IMPORT-NNN was shown", although nothing changed. The rewrite also changes the file's digest, so an `--expect` approved before the upgrade is refused by `_shown_text` (`staging.py:1413-1420`).
*   *After `--forget`:* it deletes a copy "also when other ideas pin" it. If a waiting import pins it, the "no longer has the passage" warnings can no longer be computed, and the exact comparison of warnings refuses the merge.

**Fix.** Add to the grammar's "same but for numbers": the Sources line is compared by staged source, `how`, and, for `new version` and `already read`, the source it matched; the number of a new source and all version numbers are hidden. Have the migration recompute Effects when it rewrites a staging file, and say that an import shown before the upgrade is shown once more. Have `--forget` skip a copy a waiting import pins, and name the import.

### IR 4. Staged sources are matched only against the target, so two for one document break the merge. (Major)

**Section:** "Matching a staged source at the merge" (the four rules); invariant 15: "no two sources share an address"; "The commands": "To use a newer text, **stage it as a new source**".

**Outcome.** The document's own advice leads here.

*   *Two staged sources with one address:* the agent stages `S-new1` from a wiki page, the page is corrected during review, and the agent stages `S-new2` with the same address. Each is compared with the target. If the page is new to the idea, both are "new source", and the merge breaks invariant 15. If the page is S-3 with one pin, both are "one higher than the last", so both are v2.
*   *`same as` against an address:* `S-new1` says `*same as:* S-2`, but its address is S-1's. Rule 1 wins, the address is added to S-2 as `also at`, and S-1 and S-2 now share it.
*   *A hash that is a pin of two sources* (rule 3) has no stated winner. `same as` naming a source that is not in the target, or used with `--new`, has no stated refusal.

**Fix.** Match staged sources in number order, each against the target *as extended by the ones before it*. Then `S-new2` becomes v2 of the source `S-new1` created. Refuse a `same as` when another source holds the address, or when the source does not exist. For rule 3, take the lowest source number. Say that invariant 15 covers `also at` lines too.

### IR 5. A document that returns to an earlier text is reported as changed for good. (Major)

**Section:** "Matching": "a hash the source already has **is that version**"; "A citation": the current citation is "the one with the **highest version**"; invariant 15: "no hash is on two pins of one source".

**Outcome.** S-1 has v1 (text A) and v2 (text B), and I-4 is cited at v2 with a quote only B has. The edit is then reverted, so the file is A again.

1.  The state is `passage changed`, and session start says so each time.
2.  The person imports the document again, as the design advises. The hash is v1's, so Effects say `already read`, no "no longer has the passage" warning is given (it is only "for each new version"), and a `cite` on I-4 is written at v1.
3.  I-4's current citation is still v2, the highest. The state stays `passage changed`, and no import can clear it.

**Fix.** Compare with the *latest* pin only: its hash is "already read", and any other hash is a new version, also when an older pin has it. Drop "no hash is on two pins" from invariant 15. The reverted text becomes v3, and everything else works as designed.

### IR 6. The merge deletes source copies that a quick undo needs. (Major)

**Section:** "Keeping the text": "A merge does the same for staged sources that were not cited"; "**A quick undo** keeps them: the staging file is back, and pins them"; Phase 2: "merge then quick undo gives the file and the staging file back byte for byte, **and the copies are there**".

**Outcome.** The person drops the only two items that cite `S-new2`. The staged source stays, because "a staged source is never removed". The merge deletes its copy. A quick undo restores the staging file (`merged.py:529-538`), which pins `S-new2`, but its text is gone. The person now wants one of the dropped items back. Its quote cannot be checked, and giving the text again "is refused". Today this works, because `keep` copies the check record, with every source text in it, into the merge record (`merged.py:173`).

The files themselves do come back byte for byte: `undo/staging.md` and `undo/before.md` do not depend on where the copies are. Only the uncited copies are at risk.

**Fix.** Delete uncited copies when the undo copies go (`drop_copies`, `merged.py:274-287`, and `forget`), not at the merge. Also allow `--source S-new1 PATH` for a source already staged when the text has the pinned hash. That restores a missing copy and changes nothing else.

### IR 7. A PDF, or any other file that is not text, cannot be imported from the repository. (Major)

**Section:** "Reading a source": the report is refused when "the address is a file in the repository whose **bytes differ** from the text given", and when "the text is not UTF-8"; Terms: "For a page or a **PDF** it is the text as extracted, not the original bytes".

**Outcome.** The agent imports `docs/vendor-limits.pdf`. It passes the extracted text, whose bytes differ from the file, so it is refused with the hint "pass the file itself". It passes the file, which is not UTF-8, so it is refused again. The only way through is a false address. If the check were relaxed at staging alone, `idea sources` would still compare the pin of the text with the bytes of the PDF and always show it as changed.

**Fix.** Apply the byte rule, and the comparison in `idea sources`, `idea check` and session start, only when the repository file is valid UTF-8 text. For any other file the address stays the path, the extracted text is pinned, and the state is `not read here` until the agent gives the text with `--source`.

### IR 8. A waiting import of a source the idea already has becomes a second source with the same title. (Major)

**Section:** "Migrating existing ideas", step 1 (the address is `unknown` unless the name is a repository path or a URI) and "Waiting imports"; "Matching", rule 2: "`unknown` never match by address".

**Outcome.** IDEA-002 cites `Retry solutioning page`, and IMPORT-008 waits with more claims from the same page. The skill tells the agent to reuse the target's name (`SKILL.md:162`), so this is the usual case. The migration makes S-3 (title that name, address `unknown`, no pin) and in IMPORT-008 a staged source with the same title and address. No matching rule applies, so the merge adds S-5 with S-3's title. Sources are "never removed", so the split stays, and `--withdraw-from "Retry solutioning page"` is refused because two sources have the title.

**Fix.** When the migration rewrites a staging file and the target already has a source with that name, write `*same as:* S-n`. Release 4 treated equal names as one document, so this carries over what was recorded.

### IR 9. The state table leaves cases without a state, CUJ 25's own result among them. (Minor)

**Section:** "Has a source changed?": `as read` and `changed` need "every current citation's quote" in the text; `passage changed` needs "A quote of a **standing** entry" missing.

**Outcome.** At the end of CUJ 25, I-4 is superseded, still cites S-1 v1, and its quote is not in v2. The file has v2's hash. Not every current citation's quote is there, and no standing entry's quote is missing, so S-1 has no state. The table also does not say how a migrated citation without a quote counts on a source that has since been pinned (CUJ 29, step 4).

**Fix.** Say "standing entry" in all three rows, and leave citations without a quote out of the test, listed by entry as `no quote recorded`.

### IR 10. A staged source is an item for `replace` only, and its placeholder is not covered in prose. (Minor)

**Section:** "The commands": "`idea replace IMPORT-NNN --item S-new1`"; "Changes to the grammar" 6 and 7.

**What is missing.** Whether `drop --items S-new1` is refused; whether the replaced source keeps its number; whether changing a title or `same as` makes the citing items unchecked; and what happens to `S-new1` in a body, a headline or a reason. `PLACEHOLDER_RE` is built from `grammar.PREFIXES`, which has no `S` (`document.py:26,35`), so `as S-new1 says` would go into the committed idea unreplaced and unnoticed.

**Fix.** Add one paragraph: `drop` refuses an `S-newN`; `replace` keeps its number and makes no item unchecked; and a report with `S-newN` anywhere but a source heading or a citation is refused.

### IR 11. When a copy counts as unused is not fully said. (Minor)

**Section:** "Keeping the text": `discard` deletes copies "that no idea and no other staging file in the checkout pins".

**What is missing.** An idea or staging file that does not parse, or was changed outside the writer, cannot be asked what it pins. Merge records also matter: a discard could delete a copy that an import still open to a quick undo pins, when that import did not cite it (IR 6).

**Fix.** "If any idea or staging file cannot be read, nothing is deleted. The staging copy in a merge record that still has its undo copies counts as pinning."

### IR 12. The rule for migrated addresses takes in names that are not addresses, and secrets. (Minor)

**Section:** "Migrating existing ideas", step 1: the address is the name "when that is the path of a file in the repository or a URI with a scheme".

**Outcome.** `Re: retry limits` has a valid scheme by syntax and becomes an address. Only an `unknown` address is replaced later, so the real page never matches it. `./docs/a.md` is the path of a file, but the address rule allows no `.` part. A name such as `https://user:secret@…` becomes an address, against "A user name or password in one is refused".

**Fix.** Migrate a name as a URI only when it has `://`, holds no space and has no user part. Write a path in its normal form, and give two names of one path one source. Everything else is `unknown`; the title keeps the name.

---

## Part 2: codebase details

### CD 1. A migrated import's own check record is not carried over, and the rewrite as placed would look like a change made outside the writer. (Major)

**Section:** "Migrating existing ideas", "Waiting imports": "Its check record's **target digest** is carried over, as release 3 does."

**Evidence and outcome.** Release 3 never rewrote a staging file, so carrying a digest was enough. Release 5 does, and three things in the code then matter.

1.  *The copies of the import.* `staging.uncovered` compares each item's `render()` with the import's own `checked.md` (`staging.py:1825-1845`, `1864-1883`), and `parse_staging_or_none` gives `None` for a file in the old form. If only the digest is carried, every item is new, a check the person waited for is asked for again, and a stand-in is lost, since it needs `full.md` (`staging.py:2574`). The document covers these copies for ideas ("Checks"), but not for imports.
2.  *A running check.* `carry_digests` updates only `last` and `full` (`migrate.py:143`). A check running at the upgrade has its own `running.target_digest`, which `_finish_running_check` copies into `last` (`review.py:1040-1041`). When it finishes, every item is uncovered again. This gap exists today; "A running check's record is treated the same way" promises more.
3.  *The digest of the staging file.* The migration records what it saved at `migrate.py:114`, before `carry_digests` at `migrate.py:117`, and `writing` then clears the list (`store.py:151`). A staging file rewritten where release 3 visits staging files is never recorded. The next command refuses it as "changed outside the writer" (`staging.py:367-368`), with the hint to discard it.

**Fix.** Write: "The staging file, and the `checked.md`, `full.md` and `running.md` of its own check record, are rewritten with one table; `last`, `full` and `running` all get the new target digest; the staging files are saved before the digests are recorded; their `counts.json` is written again." Test each.

### CD 2. Code that reads a document name and is not mentioned; one place would lose the source from committed History. (Major)

**Section:** "Hostile reviews, bundles and withdrawing": "The merge record names each source as `{"source": "S-2", "version": 1, "title": …, "sha256": …}`"; "Who implements each part".

**Evidence.** Every place that takes a name out of a provenance, a note or a record:

| Place | What it does | What the document must say |
|---|---|---|
| `staging.py:962`, `_taken_back` 931-935 | Builds a withdraw's reason from `x.get("name", "")` of the record's sources, and drops empty names | **Which text to use.** With the new record shape every name is empty, so the History rows of a correcting import read only `taken back` |
| `staging.py:965` | The reason for `--withdraw-from <document>` is the argument as typed | `taken back: S-2` tells a reader of History less than the title. Say title and number |
| `staging.py:1627-1634`, `changes_as_merged` | Records the merged directives, replacing entry placeholders only | Replace `S-newN` too. Otherwise the record keeps `cite I-2 · S-new1, …`, which `--withdraw-from IMPORT-NNN` later shows in `import_changes` |
| `staging.py:827-854` | `--withdraw-from`: exact name in the provenance; `also in` notes naming it go in `skipped` | Compare by `S-n`; an `also in` citation of `S-n` is still skipped, as today |
| `merged.py:194-207`, `604` | The record's sources, else names from provenance; `idea status` returns them under `undo` | The new shape in `status` and the receipt, with release 4 records beside it |
| `staging.py:1541`, `1563-1565`, `1600` | The receipt's `sources`, only with a session, from the check record | Now from the staged pins, with or without `--session` |
| `staging.py:513-526` | The staging header's `sources` | Covered (titles) |
| `staging.py:1062-1070`, `1994-2085` | Documents and passages of the bundles | Covered |
| `apply.py:397`, `report.py:176-177, 323-336`, `document.py:267-278, 466-470` | Read, renumber and write a citation | Covered by the grammar |
| `merged.py:335-343`, `staging.py:921`, `bin/idea:84-88` | Hints and help: `--withdraw-from <document>` | New wording |

**Outcome.** The first row is the serious one. After the upgrade, `idea stage IDEA-001 --withdraw-from IMPORT-004` writes History notes that no longer say what was taken back. They are committed and never rewritten.

**Fix.** Put the table's third column in "Hostile reviews, bundles and withdrawing". For the reason: `taken back: <title> (S-2)`, with `name` for a release 4 record.

### CD 3. A hostile review has nowhere to keep which texts it was given. (Major)

**Section:** "Data": `.ideas/.review/IMPORT-NNN/sources/`: "**No longer written**"; "A hostile review **adds no pin**"; "marks a given text whose hash is not the latest pin's: `given, newer than the version cited`".

**Evidence.** The bundle's `given` marks and its Sources part come from `sources/sources.json` in the check record (`_source_copies`, `staging.py:1073-1077`; `build_hostile_bundle`, `1097-1126`). `idea review-bundle IMPORT-NNN --hostile` rebuilds the bundle from there when the idea has changed (`1129`, `SKILL.md:384`).

**Outcome.**

*   With that file gone and no pin in the staging file, a rebuild cannot know what was given. Every document reads `not given`, and the reviewer is told not to raise `unsupported` or `error` Flaws that need one (`idea-standard.md:248`). The review gets weaker, and nobody is told.
*   A given text that is not a pin of the idea lies in `.sources/` with nothing pointing at it. Neither `discard` nor `--forget S-n` ever deletes it, against "until their import is discarded".
*   `given (new)`, a document the idea does not name, exists today (`staging.py:1104`, `idea-standard.md:241`). With `--source S-n PATH` it cannot be given, and the document does not say it is dropped.
*   "Newer than the version cited" is wrong when the text is an older one, or when the source has no pin.

**Fix.** Keep a small `given.json` (`{"S-3": "<sha256>"}`) in the hostile import's check record. A rebuild, a quick undo (which already restores the record) and `discard` all read it. Mark such a text `given, not the version cited`, and a source without a pin `given`. Say whether `given (new)` stays or goes, and change the standard's line 241 to match.

### CD 4. After the upgrade a refused quick undo gives a false reason, and its copies stay. (Minor)

**Section:** "**Quick undo.** The migration is a write to the idea, so a merge made before the upgrade can no longer be quickly undone".

**Evidence.** `writing` clears `s.written` after the migration (`store.py:150-151`), so `drop_copies` does not see the migrated ideas. The undo is still refused, but by the digest: "IDEA-001 was changed outside the writer since the merge", "run `idea check IDEA-001`" (`merged.py:359-363`). That is false, and the check finds nothing. The undo folder also keeps its source texts until the next write to that idea.

**Fix.** Have the migration delete the undo copies of the ideas it rewrote. `_no_copies` then answers with the correcting import. Recovery needs no change: `merged.recover` runs before the migration (`store.py:149-150`), so a merge or an undo cut short under release 4 is finished in the old form first.

### CD 5. The migration's result and messages are about Flaws. (Minor)

**Section:** CUJ 29, step 2: "The result lists the ideas migrated."

**Evidence.** `result.migrated` gets an idea only `if flaws` (`migrate.py:111-112`). An idea counts as migrated when it has `## Flaws` (`document.py:600`, `migrate.py:187`), which every release 3 or 4 idea has. The help text is "turn release 2's contradicts links into contradiction Flaws" (`bin/idea:163`).

**Fix.** Define the result, for example `{"id", "flaws": […], "sources": n}` for every idea rewritten, plus the staging files rewritten. Say that "migrated" now means "has `## Sources`", with the Flaws step run only on an idea without `## Flaws`. Add `status.py:64-80` and the help text to the plan.

### CD 6. Where the changed-source warnings and the in-memory migration live is not said. (Minor)

**Section:** "`idea check IDEA-NNN` adds a warning for each"; "The writer reads an idea that is not yet migrated … it migrates in memory".

**Evidence.**

*   `check_idea(idea, load, path)` has no repository root (`check.py:65`). It also runs inside every apply (`apply.py:1088`), staging command (`staging.py:348`) and status (`status.py:20`). Warnings placed there would read repository files in each of those, and could end up in Effects.
*   `idea adopt` parses the file and runs `check_idea` *before* it migrates (`store.py:953-971`). With invariant 16 in `check_idea`, an old-form idea changed outside the writer is refused by `adopt`, which is its only way to be migrated.
*   `findings` and `review-bundle` take the lock without a writing session (`store.py:1048`, `1087`), so they meet files not yet migrated.

**Fix.** Say: the state warnings are added in `store.check` only, from `sources.py`; invariants 15 and 16 hold for a file that has `## Sources`; the parser still reads the old citation in a file without that section, and the in-memory migration is one function the reader calls after parsing.

### CD 7. Session start has no way to drop a tail line first. (Minor)

**Section:** "It is in the status tail, and **dropped before anything else** when the text is over its limit."

**Evidence.** `_fitted_context` (`hooks.py:271-279`) shortens the active, import and stalled lists to make room for the *whole* tail, and then cuts the end of the text. A new tail line would therefore push ideas out of the list, and may itself be cut in half.

**Fix.** Try each size with the sources line only at the fullest size: build the text with it, and if that is over the limit, leave the line out before shortening anything. Name `_fitted_context` in Phase 2.

### CD 8. `idea sources --source` would delete the page text the agent needs next. (Minor)

**Section:** CUJ 26, step 2: `idea sources IDEA-002 --source S-3 .ideas/.scratch/retry-page.md`; "Writes nothing".

**Evidence.** `clear_scratch` (`bin/idea:194-212`) deletes any `--source` file in `.scratch/` once a command succeeds. If the state is `passage changed` and the person says "import the new version", the text is gone. The page has to be read again and may differ, which "Risks" expects.

**Fix.** Leave `sources` out of `clear_scratch`, and have the skill delete the file, or pass it to `idea stage`, which does.

### CD 9. A few lines that will be wrong, and one file, are in no phase. (Minor)

**Section:** Phase 3: `standards/idea-standard.md` "(what an imported entry's provenance must show)"; "Who implements each part"; Phase 1.

**Evidence.** `SKILL.md`'s sections are all listed. In the standard, that description covers the import rules (lines 119-131) but not the Flaw example that names a document (line 70) or the hostile review's "Documents" (lines 241 and 248: `given`, `not given`, `given (new)`). Line 124, "Add a short quoted phrase in the body where the source may be edited later", is now the quote's job and should go. The writer's `store.py` appears nowhere, though `check`, `adopt` and the order in `writing` all change (CD 1, CD 6).

**Fix.** Name these lines in Phase 3, and `store.py` in the table and in Phase 1.

### CD 10. The Team Mind table is right, with three details that affect the steps. (Minor)

**Section:** "Reading from Team Mind"; "Drafting an import", step 6.

**Checked and true at `c2805f1`:** the three tools and their arguments; `#chunk-n` on the URI (`markdown.py:200`); the returned metadata, score and `parent_id`; hash, semantic types and media type stored and not returned (`storage.py:636-651`); the full document read again from its URI (`retrieval.py`); placeholder embeddings (`_mock_embed`).

**Not said:**

*   The Markdown plugin takes in `file://` URIs only and skips `http(s)` ones without an error (`markdown.py:152-153`). A search at this commit finds files, never web pages.
*   `get_full_document` does not decode the path of a `file://` URI (`retrieval.py:133`), while folders are taken in as `as_uri()`, which encodes. A document with a space in its name is found and cannot be read.
*   It returns text with line ends converted (`read_text`, `retrieval.py:137`), so its hash can differ from the file's. Step 6's "`--source` names the file itself" avoids that inside the repository.

**Fix.** Add the first to the table. In step 5, have the agent open a `file://` document itself when Team Mind cannot. In step 6, say that the writer decodes `%20` and the like before it compares a `file://` URI with the repository's path.

---

## What holds

*   **Quick undo byte for byte:** yes for the idea and the staging file, since both are restored from whole copies (`merged.py:529-542`). Only IR 6's copies are missing.
*   **Recovery order:** right as it is (CD 4).
*   **Citations in an idea file:** can be read in one way only (IR 2).
*   **Statements about today:** the "What changes" table, "Background" and "The Problem" agree with the code, including the paragraph around the first match (`_passage`, `staging.py:1946-1985`) and the copies kept only with `--session` (`staging.py:623-626`).

## Summary

The design fits the code it changes, and Part B and Part C can be built as written. The risk is in the migration, and in the merge when it meets sources that are already known.

*   The migration follows ideas, but what it must not disturb (waiting imports, checked copies) belongs to each checkout (IR 1, CD 1). A migrated import also has no legal form to merge into (IR 2).
*   Matching looks at one staged source at a time and at every old pin. It needs an order, and to look at the latest pin only (IR 4, IR 5, IR 8).
*   The merge's "effects changed" test needs one sentence about the new line (IR 3).

No fix adds a command, and only one adds a file (`given.json`, in place of the one the design removes).

**Findings: 22. Blocker 2 (IR 1, IR 2), Major 9 (IR 3 to IR 8, CD 1 to CD 3), Minor 11 (IR 9 to IR 12, CD 4 to CD 10).**
