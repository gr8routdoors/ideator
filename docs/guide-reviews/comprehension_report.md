# Stage 6: Comprehension review

**Target:** README.md and docs/guide/*.md after the stage 5 restructure (commit `3066a0a`), read in the guide's order.
**Reviewer:** EGM Comprehension Goldfish (`agents/comprehension.md`), REVIEW mode, no standard. Reader: a Claude Code user new to the plugin.

## Paraphrase (reviewer's, condensed)

`idea` saves the reasoning behind a decision as one committed Markdown file per problem. Claude decides what to record; a script, the writer, writes it. Entries are typed and numbered, say where they came from, link to each other, and are never edited, only moved, linked or noted. Claude can stage a document as an import for approval, and background consistency checks look for contradictions and hold up confirming, resolving or merging until what they find is dealt with. Every page could be paraphrased; the example-first page 2 works. Problems are forward references, a few steps the reader cannot carry out, and one apparent contradiction about conclusions.

## Findings and resolutions

No 🔴 blockers.

| # | Sev | Finding | Resolution |
|---|---|---|---|
| 1 | 🟡 | ideas.md "a conclusion nobody agreed to is really an insight" seems to contradict "stays unconfirmed until you agree" | ideas.md now gives the grammar's rung (agreement, or evidence decisive enough that agreeing is a formality), says these are judgments the writer cannot enforce, and links to confirming |
| 2 | 🟡 | getting-started "Commit the file" omits `index.yml` and `.gitignore` | Step 4 commits the `.ideas/` folder and says what `.gitignore` keeps out |
| 3 | 🟡 | `idea check`, `idea adopt` … look like shell commands | Glossary ("The writer") says they are writer commands you ask Claude to run, not on your `PATH`, with a link; first use in ideas.md glossed |
| 4 | 🟡 | reference.md: the reader cannot get the command prefix | Says to ask Claude to show it |
| 5 | 🟡 | Checks used on pages 3–4 before page 5 explains them | Reading order swapped (checks 4, importing 5); working-with-ideas gives a two-sentence "checks in brief"; glossary gains quick and full check |
| 6 | 🟡 | Session-start summary line unexplained | Getting started names each item and says Claude offers to deal with it |
| 7 | 🟡 | "Selected idea" used from page 1, defined on page 3 | Defined at first use in getting started and in the glossary |
| 8 | 🟡 | "Nothing landed" stall rule implies an unstated convention | working-with-ideas "Opening an idea" says to name the output in `resolves_into` or mention the ID in a committed file |
| 9 | 🟡 | `kills` link vs killed move not distinguished; "set aside" undefined | ideas.md explains set-aside entries stay in place with a note, versus a move to Discarded; glossary defines set aside |
| 10 | 🟡 | "Taken down" never shown | consistency-checks shows the `invalidates` link and `invalidated by` note; glossary links there |
| 11 | 🟡 | "Fix the file by hand" (branches) gives no steps | reference.md gives the steps (renumber the later one, update its citations, `idea adopt`, `idea reindex`); troubleshooting links them |
| 12 | 🟢 | Project README: EGM unexplained, order not stated | One sentence: what EGM is and that its marketplace comes first |
| 13 | 🟢 | Header counters unexplained | One bullet: counters feed the stall signals, `budget_lines` is the budget |
| 14 | 🟢 | *(none yet)* misleading | Explained: the section is empty now |
| 15 | 🟢 | "followed forward to CN-1" hard to parse | Rewritten as suggested |
| 16 | 🟢 | How Claude knew CN-1's number | One sentence: Claude reads the next number; the writer refuses a wrong one |
| 17 | 🟢 | Closing a risk never shown | Example request added |
| 18 | 🟢 | Pruning undefined | Says it leaves a History row pointing to the answer |
| 19 | 🟢 | First mention of the index | Glossed with `index.yml` |
| 20 | 🟢 | "revived entries" undefined | Defined inline |
| 21 | 🟢 | Single-sentence import misplaced | Moved to "The journey in brief" |
| 22 | 🟢 | Journey omits that approving confirms conclusions | Added to step 5 |
| 23 | 🟢 | "staging command" assumes knowledge | "every change to a staging file" |
| 24 | 🟢 | Notice with counts never shown | Getting started shows the counted form |
| 25 | 🟢 | Your fact becomes an insight without evidence? | Says it is `stated`, your statement being its evidence |
| 26 | 🟢 | Upgrading names `invalidates`/`invalidated by` unintroduced | Links grammar §4 (and finding 10 now shows them) |
| 27 | 🟢 | Maintainer notes inside the reader's index | Heading "For maintainers: keeping this guide current", marked as the place readers can stop; release process updated to the new name |
| 28 | 🟢 | Teammate's committed hand edit: reported? | Says it is not reported, and `idea check` still checks it |

All 28 resolved. `tests/test_guide.py` passes after the changes.
