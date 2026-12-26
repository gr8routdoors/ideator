# Consolidated review: `idea-sources.md` (release 5)

*   **Date:** 2026-12-26
*   **First round**, of commit `a2d56c8`. 96 findings, many reported more than once:
    *   [Design critic and zoom out](design_critic_and_zoom_out_report.md): 1 Blocker, 9 Major, 11 Minor (DC, ZO)
    *   [Implementation readiness and codebase details](implementation_readiness_and_codebase_report.md): 2 Blocker, 9 Major, 11 Minor (IR, CD)
    *   [Hostile reader](hostile_report.md): 1 high, 16 medium, 10 low (H)
    *   [Structure and comprehension](structural_and_comprehension_report.md): 7 Major, 19 Minor (SC)
*   **Second round**, of the rewritten spec at commit `9eea718`. No Blocker, nothing high, 37 findings:
    *   [Hostile reader](round2/hostile_report.md): 6 medium, 13 low (H2)
    *   [Implementation readiness and comprehension](round2/readiness_and_comprehension_report.md): 6 Major, 12 Minor (RC)

The fixes made after the second round were checked against the text by the author, and not by a third review.

## Fixed after the first round

| Problem | Fix in the spec |
|---|---|
| Team Mind's search is a stand-in, so a draft would rest on arbitrary documents | Said plainly; Part C waits for a search that passes a test (OQ4). Only two tools are used, and files are opened directly |
| "The current citation" could not be worked out, and one edit put thirty changes in a review | The term is gone. An entry's words are gone when none of its quotes is in the text, and it is cited again only then |
| A quote could leave out the word the claim turns on | A rule for choosing it, checked by the reviewer; Phase 0 measures it |
| The text pinned could be a copy the agent retyped | The writer reads text files in the repository itself; other text is marked in the view |
| A moved or migrated document became a second source; two staged sources with one address clashed | Matching in number order, with one rule for the address that is kept |
| Merging deleted texts that a quick undo needs | One folder of texts and one rule for deleting them |
| Waiting imports from before the upgrade could not be given legal citations | They are not migrated. They can be shown and discarded, and are staged again |
| A checkout that pulled migrated ideas would check everything again | Migration goes by each file's form, not by a version |
| A changed source was announced at every session for good | Named once |
| Texts given to a hostile review were mixed with pins | They stay in its own record, with a mark for what was given |
| Phase 1 could not be built before Phase 2 | The phases are cut anew; each can be pushed with a green suite |
| Terms, productions and examples that did not agree | Corrected; `rev`, `--all` and item positions are removed |

## Fixed after the second round

| Problem (reports) | Fix in the spec |
|---|---|
| Session start remembered the text, so an entry deliberately left alone came up after every edit; and only the agent was told (H2-1, H2-2, RC 5) | It remembers the entries it has named, and tells the person in the hook's own message |
| Matching by hash joined two files that later differ, and a file kept as address gave a false state (H2-3, RC 2) | Matching by hash is removed; Effects say `same text as S-1`. The address is always where the source was last read |
| The deletion rule asked the idea files, which change with the git branch, so a paste could be lost (H2-4, RC 3) | It asks only what is local: staging files, merge records and undo copies |
| An old citation of a document that is already a source could not be migrated (H2-5, RC 1) | Old names are compared with addresses too |
| A file edited between staging and merging was not covered (RC 4) | A source is read once, when it is staged; the view marks a file edited since |
| Commands that only read could see every imported entry as changed after the upgrade (RC 6) | Checked copies are not rewritten; their old names are read as numbers in memory |
| `--forget` missed a hostile review's texts and a page left in `.scratch/` (H2-6, RC 8) | It is refused with the import named; the page is deleted unless its words are gone |
| Entries with no quote counted as "words gone"; `unpinned` hid `gone` (H2-7, RC 12) | Definition and order corrected |
| Warnings when versions come out of order (H2-8) | Computed on the last staged text, with both dates |
| Smaller gaps (H2-9 to H2-13, H2-15 to H2-19, RC 7, RC 9 to RC 11, RC 13 to RC 18) | Each corrected where it stood: the mark for given text, the message for an old waiting import, `same as` checked again, `file://` addresses in Phase 2, naming a source by title, raw HTML files, an absent Sources section, timestamps of one minute, the files and tests of Phase 2, the time limits |

## Answered, not changed

*   **A teammate who did not run the import sees only the quote** (ZO 4, H 1). For a repository file git holds the old text; finding it is under "Future Improvements".
*   **Two sources that turn out to be one page stay two** (H 12). Joining them needs a new command and rewrites citations; entries can be cited again from the one that is kept.
*   **A quote can stay while the claim stops being true** (H 16, DC 1). Stated as a residual. The state says what happened to the words, never that an entry is right.
*   **Two branches that each migrate an idea can conflict** (H2-14). Git shows it, and either side is valid. The upgrade guide has one person migrate.
*   **A headless session can use up the one notice at session start.** Stated as a residual; the agent compares sources again before a confirmation or resolving.

## For Devon

OQ1 to OQ3 in the spec: how the pinning at work differs, whether the Team Mind package and publishing come later, and whether quotes from meetings and chats may be committed. OQ4, that Part C waits for Team Mind's search, became a pick to overrule once real embeddings were in Team Mind's approved plan.
