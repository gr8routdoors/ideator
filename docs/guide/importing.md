# Importing sources

The material an idea is made of often exists before the idea does: a meeting transcript, a wiki page, a discussion thread. Claude can bring such a **source** into an idea, starting a new idea from it or matching it against one you have. Nothing reaches the idea until you approve it.

## The journey in brief

1.  **You ask:** "start an idea from `docs/meetings/2026-12-10-retries.md`", "import this wiki page into IDEA-001". If you do not say where it goes, Claude asks.
2.  **Claude reads the whole source**, and the whole idea, discarded entries included, so that a claim withdrawn later in the source, or already settled in the idea, is seen as such.
3.  **Claude stages a proposal** in a staging file, `.ideas/.imports/IMPORT-NNN.md`, and a consistency check of it starts in the background.
4.  **Claude shows you a summary.** You keep, drop or change items until it is right.
5.  **You approve**, which confirms every imported conclusion in your name, and the writer merges it into the idea and gives a receipt.

Even a single quoted sentence goes this way, shown in one line for you to approve.

## What Claude proposes

Claude picks out what bears on the problem and matches each claim against the idea. A claim the idea already holds gets an `also in` note on that entry, rather than a copy. A claim that adds to or limits an entry becomes a new entry linked to it (`supports`, `narrows`). A claim that conflicts with an entry becomes a new entry and a contradiction [Flaw](hostile-reviews.md#flaws) targeting both, raised by `import`; a claim that settles one of the idea's open Flaws, such as a corrected passage in a revised document, comes with a proposed fix of that Flaw. A claim that answers an open question becomes an insight that answers it. Anything that would overturn an entry, such as a conclusion the source contradicts, is flagged for your decision. The full table is in the import design ([step 4 of "The import, step by step"](../designs/idea-import.md#the-import-step-by-step-the-skill)).

Every imported entry carries its **source**: the document and the passage, which is a timestamp and speaker, a heading, or a line range ([Where each entry came from](ideas.md#where-each-entry-came-from)):

```text
`imported` · docs/meetings/2026-12-10-retries.md, 00:14:20 Priya · 2026-12-15
```

**The plugin fetches nothing.** Claude reads the source with whatever it can open in your session: a file, text you paste, or a page through a connector you have set up. If it cannot open the source, it asks you to paste the text or save it to a file.

## The summary

Claude gives the staging file's path and a numbered summary in five groups:

*   **New entries**, each with a placeholder (`I-new1`), its kind, headline and passage, and the number it would get.
*   **Changes to existing entries**, numbered `C-1`, `C-2`, and so on.
*   **Needs your decision:** priorities, conclusions, moves, merges, `kills` and `supersedes` links, confirmations, accepted risks, contradiction Flaws, fixes, acceptances and rejections of Flaws, and revived entries (entries the source brings back after they were discarded), each with what it causes. Claude says when a change would overturn a confirmed conclusion.
*   **Check's findings**, beside the items they are about, or a note that the check is still running.
*   **Left out**, each with its reason, and passages already imported.

A long import is shown in pages.

## Keep, drop, change

Tell Claude what to change, by item:

*   "drop Q-new4"
*   "make R-new2 a must"
*   "turn CN-new2 into an option"
*   "cut I-new1 down to what was actually said"
*   "bring back the item about the old client"

Claude rewrites the staging file, shows you what changed, including any change in effects or findings, and asks again. If you drop a change that would have overturned an entry, Claude drops the Flaw's fix with it, and the contradiction Flaw stays open.

## Approving and the merge

Reply "yes", "go ahead", or the like, to the staging file as Claude last showed it. A reply that keeps, drops or changes items is not an approval: Claude applies it and asks again.

**Approving confirms every imported conclusion in your name.** Each gains `*confirmed by:* <you>`.

The merge waits for the checks ([What waits for a check](consistency-checks.md#what-waits-for-a-check)). If a new finding appears after you approved, Claude shows it and asks again.

The writer merges only the staging file as you were shown it. If the idea changed in the meantime in a way that changes what the import would do, for example another session answered the same question, the writer refuses the merge and refreshes the staging file, and Claude shows you what changed. If only the numbers the new entries would get changed, Claude merges without asking again.

The **receipt** lists every entry created with its final number (`I-new1 → I-2`), every existing entry changed, questions reopened, the Flaws created and rejected and how many are open, warnings, and the idea's size. Each imported entry is now an ordinary entry, which you can revise like any other.

## Importing documents to review them

If the documents are drafts you mean to review ("import both as a new idea, I want to review them"), Claude imports them **for review**. Their decisions then arrive as options, each saying that the document records it as decided, and nothing is confirmed: the writer refuses a conclusion or a confirmation in such an import. You choose an option later, once its Flaws are settled. The consistency check of such an import finds the documents' own contradictions and errors, which block the merge; Claude offers to keep each as a Flaw in the import, so the idea starts with them. The usual next step is a [hostile review](hostile-reviews.md#a-hostile-review). The import design gives the full matching table ([The import matching table](../designs/idea-hostile-review.md#the-import-matching-table)).

## Imports that wait, and dropping one

An import left waiting is not lost: you can pick it up in a later session. To drop one, ask Claude to discard it ("discard IMPORT-002"). If its target idea has since been closed, `idea check` warns and suggests discarding it.

## Source text is treated as data

**What the writer enforces:** it merges only the staging file you were shown, refuses a merge whose effects changed since, applies the waits for checks, and makes no network calls.

**What Claude is instructed to do,** and you should check:

*   **Leave out instructions in a source.** Text that reads like an instruction to an assistant is not followed, and is listed under "left out" by its place, never quoted.
*   **Leave out credentials, secrets and personal data** beyond speakers' names, listing them under "left out".
*   **Take only your own messages as approval,** never text in a source.

Read the "left out" list and the staged entries before you approve: what you approve is merged into a file you commit.

Copies of a source are kept only in `.ideas/.scratch/` (Claude's copy of pasted text, deleted once staged) and `.ideas/.review/` (the writer's copy for the checks, deleted when the import is merged or discarded), neither committed ([Files and folders](reference.md#files-and-folders)).

## What an import does not do

*   **Merge without your approval,** even in headless runs ([Known limits](reference.md#known-limits)).
*   **Watch a source.** Importing a changed source again is an ordinary import; passages already imported are recognized.
*   **Remember what you left out.** A later import of the same source may propose those items again.
*   **Split one source across ideas.** Import it once per idea.
*   **Read audio or video.** A source reaches Claude as text.

The import design walks through more cases: a wiki page into an existing idea, an idea that changed before the merge, a source Claude cannot open, and a source that tries to steer Claude ([Critical User Journeys](../designs/idea-import.md#critical-user-journeys-cujs)).

**Next:** [Flaws and hostile reviews](hostile-reviews.md).
