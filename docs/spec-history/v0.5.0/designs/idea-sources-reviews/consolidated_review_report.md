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

*   **Third round**, of commit `775acae`, after Devon raised parts of documents, binary files, generated documents and other repositories. Nothing blocking, 35 findings:
    *   [Hostile reader](round3/hostile_report.md): 10 medium, 9 low (H3)
    *   [Implementation readiness and comprehension](round3/readiness_and_comprehension_report.md): 8 Major, 8 Minor (RC3)
*   **Fourth round**, of the changed sections at commit `b2f3e1d`, after Devon settled what a pin is. No Blocker, 19 findings:
    *   [Changed sections](round4/changed_sections_report.md): 7 Major, 12 Minor (N4), and what became of each finding of the third round

*   **Fifth round**, of the changed sections at commit `016efa4`, after a reason took the place of the quote. No Blocker, 13 findings:
    *   [Changed sections](round5/changed_sections_report.md): 7 Major, 6 Minor (N5)
*   **The form of an address**, on its own, before Devon decides on it: [what was asked and what came back](address/). See "The form of an address" below.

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

## Fixed after the third round

The design that round read, with a commit on each pin, numbered versions of a source and two hashes, was replaced the same day: a pin is an optional branch and one hash of what is cited (Devon, 2026-12-26). Most findings went with it. The rest were fixed in the new text: an address has one normal form and is shown before the merge, what is hashed is stated exactly, the options have a table, and files that are not text are pinned by their bytes alone. The last table of the fourth round's report lists each one.

## Fixed after the fourth round

| Problem | Fix in the spec |
|---|---|
| What the writer learned from a clone was lost at the next command (N4-1) | The marks are kept with the staged source, and a match by the old `file://` address is written down as `same as` |
| The comparison with the remote branch passed files that were never committed, and could fetch (N4-2) | Object names are compared, with git's transports switched off |
| The branch taken from a clone was not what a teammate would write (N4-3, N4-8) | The branch on the remote that the clone's branch follows; `default branch not known` is said; no branch means the default; one fallback when there is no address |
| A deleted branch still read as unchanged in an old clone (N4-4) | `git fetch --prune` first, or the age of the clone is said |
| Where a passage ends was not defined (N4-5) | Headings and timestamps are defined; an element with no end tag is refused |
| One address had two rows in the table of options (N4-6) | One row each |
| Three open questions gave the old design's costs (N4-7) | Reworded; OQ1 is said to be new |
| Smaller gaps (N4-9 to N4-19) and what was left of H3-12, H3-13, RC3-1, RC3-5, RC3-9 and RC3-15 | Each corrected where it stood: a merged branch, raw links, user names, grammar for the new Effects lines, showing a moved passage, keeping `.scratch/` text, given text, repeated citations, a worked example of the hash, `--forget` by title, submodules, a source given only its text or only its file |

## Fixed after the fifth round

| Problem | Fix in the spec |
|---|---|
| When a new reason may be recorded had three answers (N5-1) | Any time, as one more citation; `in place of` only when an earlier one is out of date |
| Which citations a new one takes the place of was worked out from the passage's name and the date, so it could take the place of another new one, of the other entry's in a merge, or of none (N5-2, N5-3, N5-4) | `in place of` names the exact citation: source, passage and hash. It is refused when the entry no longer has it as one that is compared, so a late merge is stopped. Citations that go to another entry leave their `in place of` behind |
| Two ordinary answers to a change could not be written down (N5-5) | `in place of` can name another passage or another source, and there is a fourth answer, "it holds, but on something else" |
| How a staged entry carries a second citation had two answers (N5-6) | As `also in` lines of its own; `cite` is for entries the target has |
| A changed line counted as moved when its text was also elsewhere (N5-7) | Lines whose text is in the document twice are refused at staging |
| Smaller gaps (N5-8 to N5-13) | Each corrected where it stood: a note that the passage may have moved, a correcting entry's citations, what session start remembers, enough documents for Phase 0's measures, a leftover of the quote, the missing tests |

## The form of an address

The spec had `git+https://<host>/<repository>//<path>`, with the branch beside it. Devon asked for one more hostile look with fresh readers, covering every kind of source and with real alternatives (2026-12-26). The four readers got [the requirements](address/requirements.md) and [28 sources](address/sources.md), and were not told which form the spec had.

*   [A comparison](address/comparison.md) of nine forms against their published specifications, with their parsers run where they could be.
*   [A hostile review](address/hostile.md) of the two forms left, [written as rules](address/rules.md).
*   Two writers who wrote the 28 addresses from the rules alone ([one](address/writer1.json), [two](address/writer2.json)). They agreed on 28 of 28 with the plain URL, and on 27 of 28 with the other.

**Result:** both critics put an ordinary URL first, with the path and the branch beside it, and gave the same reason against the spec's form: other tools accept it and misread it. The spec now has the plain URL. What the reviews found missing in both forms is in "Addresses": tokens that git's own settings put into a remote's URL, private SSH names, parameters that matter, addresses whose page is after the `#`, a clone on no branch, and comparing addresses by a rule that is never stored. Alternative P has the table of forms.

**The new sections were then checked once more**, with the rules for `in place of`: no Blocker, 9 Major, 3 Minor, all fixed. The ones that would have hurt: matching a migrated source by its title alone joined two pages called "Meeting notes" (now only pointed at); a token after the `#` was kept; an SSH alias such as `github.com-work` passed for a host; and a clone's outdated idea of the default branch went unsaid.

### One string or three parts

Devon did not take that result yet (2026-12-26): a GitHub link on a branch may be the simple way, SSH if it has to be Git, and a structure in place of a string has to earn its cost. So two forms were tried and compared alone.

*   [What the reviewers were given](address/head-to-head/context.md), with both forms at their best, and [what had been tried on GitHub and GitLab](address/head-to-head/facts.md). They were not told which form anyone preferred.
*   [A comparison](address/head-to-head/comparison.md) with some twenty tools' published forms. It chose one string.
*   [A hostile engineer](address/head-to-head/hostile.md) who built both and made the mistakes an agent makes. They chose the parts, repaired: the branch or `default branch` always written, encoded names questioned, and a link beside them if wanted. Without those repairs they put the repaired string first.

**The first review was wrong on one point.** It dropped the host's page because the branch and the path cannot be told apart in it. They can when the `/` of a branch is written `%2F`, which GitHub and GitLab both take, and `HEAD` stands for the default branch on both.

**Where the two agree:** written correctly, both forms work, with no two sources taken for one. No other kind of source needs parts. The branch has to be settled when the source comes in. **Where they part** is which risk weighs more. One string opens and travels, and a pasted link that was never checked looks finished. The parts refuse a pasted link, open only the repository, and need a second form for every tool with one field. They also differ on which is easier to leave. For the hostile engineer the parts can always become a string, and a string whose branch was never settled cannot become parts. For the comparison the string keeps the page on a company's server, which the parts lose.

**The spec then showed both forms and recommended one string, with the branch said each time a source is staged.** That takes away the hostile engineer's main fault as long as addresses come in through the writer, and by their own account it is as good as the others then. What stays is a link written by hand; they hold to the parts because the file cannot show afterwards whether the discipline held. The spec's form B had their first two repairs, and the link as something that can be added.

The new text was then checked once more: 12 findings, all fixed. The main ones: form B was described without its repairs, form A's encoding was not complete, an old link would have become an unchecked address in the migration, and the list of what the choice changes was too short.

## Answered, not changed

*   **A teammate who did not run the import does not see the passage as it was** (ZO 4, H 1). They have the reason, and the passage as it is now. For a repository file git holds the old text; finding it is under "Future Improvements".
*   **Two sources that turn out to be one page stay two in the list** (H 12). Entries can be cited again from the one that is kept, in place of the other.
*   **Two branches that each migrate an idea can conflict** (H2-14). Git shows it, and either side is valid. The upgrade guide has one person migrate.
*   **A headless session can use up the one notice at session start.** Stated as a residual; the agent compares sources again before a confirmation or resolving.

## Devon's choice

**One string** (Devon, 2026-12-26, 20:48 UTC), with a second point that settles most of what the reviewers argued about: what a person enters and what is stored are two representations, and the idea's Markdown file is mostly an internal format. So the spec stores one form, which only the writer makes, and takes an address in any of four ways: a file in a clone, a pasted link with its branch, a repository with a path and a branch, or the stored form itself. The parts, which the hostile engineer preferred, are one of the ways to give an address, because nobody has to encode anything in them. They stay in the spec as a recorded alternative for storing (Alternative P).

Nothing in these reports is open for Devon.
