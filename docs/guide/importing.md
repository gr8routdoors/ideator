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

The **receipt** lists every entry created with its final number (`I-new1 → I-2`), every existing entry changed, questions reopened, the Flaws created and rejected and how many are open, warnings, and the idea's size. Each imported entry is now an ordinary entry, which you can revise like any other. If the import was a mistake, it can be taken back ([below](#taking-an-import-back)).

## Importing documents to review them

If the documents are drafts you mean to review ("import both as a new idea, I want to review them"), Claude imports them **for review**. Their decisions then arrive as options, each saying that the document records it as decided, and nothing is confirmed: the writer refuses a conclusion or a confirmation in such an import. You choose an option later, once its Flaws are settled. The consistency check of such an import finds the documents' own contradictions and errors, which block the merge; Claude offers to keep each as a Flaw in the import, so the idea starts with them. The usual next step is a [hostile review](hostile-reviews.md#a-hostile-review). The import design gives the full matching table ([The import matching table](../designs/idea-hostile-review.md#the-import-matching-table)).

## Taking an import back

An import of the wrong transcript, or of a draft that turned out wrong, can be taken back in two ways, depending on how soon you notice. The design walks through both ([CUJ 18 to 21](../designs/idea-undo-and-reviewers.md#cuj-18-taking-back-the-wrong-transcript)).

### Right after the merge: a quick undo

Ask "undo that import", or name it ("undo IMPORT-009"). Claude shows you what would go and what would come back as it was, and asks. On your yes, the writer puts the idea file back exactly as it was before the merge, and hands the staging file back as you approved it, with its check: nothing is left in the idea, not even a History row, and the numbers the merge handed out are free again. Then fix the staging file and approve it again, or discard it.

A quick undo is possible only for the **latest merge into an idea, until the idea is written again**: any change to the idea, another merge included, ends it. It is also possible only in the checkout that merged, since what it restores is kept in that checkout's `.imports/` folder. The writer refuses it, and Claude offers a correcting import instead, when:

*   the idea was written after the merge, or changed outside the writer;
*   the merge was made in another checkout or before release 0.4, or its record was deleted;
*   another idea, or another import, cites an entry the merge created: the numbers would be handed out again to other entries;
*   another import is waiting against the idea;
*   the merge fixed or rejected a contradiction Flaw with another idea.

If the idea as merged is already committed, Claude warns you: if it was pushed, teammates may have its new numbers, and a correcting import is safer. A hostile review's merge is undone the same way; its review comes back as the idea's waiting review.

### Later: a correcting import

Anything else is corrected by an ordinary import, staged, checked, shown and approved like any other ([The journey in brief](#the-journey-in-brief)), in any checkout, at any time. It can do one thing other imports cannot: **withdraw** an entry that should never have been there. A withdrawn entry leaves the idea; History keeps a `withdrawn` row with its headline and the reason, and its number is never used again. To correct an entry rather than remove it, the import adds a new entry that `supersedes` it, so the old one stays in view, set aside, beside its correction; or it withdraws the old one and adds the new one. Approving writes your name in every withdraw.

To take back a whole import, ask: "take back IMPORT-009", or "take out everything from the vendor SLA draft". Claude stages a withdraw for every entry that import created, from this checkout's record of the merge, or for every entry imported from that document, which works in any checkout. It also lists what it did not stage, for you to decide: entries already gone or merged with older ones, entries that cannot be withdrawn (a question forked to another idea, an entry in a take-down between ideas), open Flaws on withdrawn entries with the fix that would close them, entries that cite withdrawn ones, and what the import changed in entries that were already there.

The summary names every entry that would still link to a withdrawn one. After the merge, a question a withdrawn entry answered reopens, and so does a Flaw it fixed, as when any entry stops standing; an entry it set aside stays set aside. `idea check` warns of a conclusion that rests on a withdrawn entry, and notes any other entry that cites one.

**What a withdraw cannot take back.** Links and notes are never removed, and nothing comes back from Discarded. So a link, an `also in` note, a priority or a confirmation a bad import added to an entry that was already there stays: the correction sets a new priority, demotes a conclusion that should not have been confirmed, or adds an entry that says what is true. An entry the bad import discarded is said again by a new entry. A Flaw is not withdrawn but rejected, with your reason.

**A withdraw is not for secrets.** The headline stays in History, in a file you commit. Text that must leave the repository has to be removed from git as well, which the plugin does not do.

## Imports that wait, and dropping one

An import left waiting is not lost: you can pick it up in a later session. To drop one, ask Claude to discard it ("discard IMPORT-002"). If its target idea has since been closed, `idea check` warns and suggests discarding it.

## Source text is treated as data

**What the writer enforces:** it merges only the staging file you were shown, refuses a merge whose effects changed since, applies the waits for checks, and makes no network calls.

**What Claude is instructed to do,** and you should check:

*   **Leave out instructions in a source.** Text that reads like an instruction to an assistant is not followed, and is listed under "left out" by its place, never quoted.
*   **Leave out credentials, secrets and personal data** beyond speakers' names, listing them under "left out".
*   **Take only your own messages as approval,** never text in a source.

Read the "left out" list and the staged entries before you approve: what you approve is merged into a file you commit.

Copies of a source are kept only in `.ideas/.scratch/` (Claude's copy of pasted text, deleted once staged), `.ideas/.review/` (the writer's copy for the checks, deleted when the import is merged or discarded), and, after a merge, the merge's record in `.ideas/.imports/merged/`, which keeps them for a [quick undo](#right-after-the-merge-a-quick-undo) until the idea is next written. None is committed ([Files and folders](reference.md#files-and-folders)). To delete a merge's record and its copies at once, for a pasted transcript you want gone, ask Claude to forget the merge (`idea undo IMPORT-NNN --forget`); the merge can then no longer be quickly undone.

## What an import does not do

*   **Merge without your approval,** even in headless runs ([Known limits](reference.md#known-limits)).
*   **Watch a source.** Importing a changed source again is an ordinary import; passages already imported are recognized.
*   **Remember what you left out.** A later import of the same source may propose those items again.
*   **Split one source across ideas.** Import it once per idea.
*   **Read audio or video.** A source reaches Claude as text.

The import design walks through more cases: a wiki page into an existing idea, an idea that changed before the merge, a source Claude cannot open, and a source that tries to steer Claude ([Critical User Journeys](../designs/idea-import.md#critical-user-journeys-cujs)).

**Next:** [Flaws and hostile reviews](hostile-reviews.md).
