# Importing sources

The material an idea is made of often exists before the idea does: a meeting transcript, a wiki page, a discussion thread. Claude can bring such a **source** into an idea, starting a new idea from it or matching it against one you have. Nothing reaches the idea until you approve it.

## The journey in brief

1.  **You ask.** "Start an idea from docs/meetings/2026-12-10-retries.md." "Import this wiki page into IDEA-001." If you don't say where it goes, Claude asks.
2.  **Claude reads the whole source**, and the whole idea, discarded entries included, so that a claim withdrawn later in the source, or already settled in the idea, is seen as such.
3.  **Claude stages a proposal** in a staging file, `.ideas/.imports/IMPORT-NNN.md`, and a consistency check of it starts in the background.
4.  **Claude shows you a summary.** You keep, drop or change items until it is right.
5.  **You approve**, which confirms every imported conclusion in your name, and the writer merges it into the idea and gives a receipt.

Even a single quoted sentence goes this way, shown in one line for you to approve.

## What Claude proposes

Claude picks out what bears on the problem and matches each claim against the idea. A claim the idea already holds gets an `also in` note on that entry, rather than a copy. A claim that adds to, limits or conflicts with an entry becomes a new entry linked to it (`supports`, `narrows`, `contradicts`). A claim that answers an open question becomes an insight that answers it. Anything that would overturn an entry, such as a conclusion the source contradicts, is flagged for your decision. The full table is in the import design ([step 2 of "The import, step by step"](../designs/idea-import.md#the-import-step-by-step-the-skill)).

Every imported entry carries its **source**: the document and the passage. The passage is a timestamp and speaker (`00:14:20 Priya`), a heading, or a line range. So R-1 in an imported idea reads:

```text
`imported` · docs/meetings/2026-12-10-retries.md, 00:14:20 Priya · 2026-12-15
```

Someone speaking in a recorded source is named in the passage and is never `stated`: `stated` is only for what you say in the session.

**The plugin fetches nothing.** Claude reads the source with whatever it can open in your session: a file, text you paste, or a page through a connector you have set up. If it cannot open the source, it asks you to paste the text or save it to a file. It never guesses at the contents.

## The summary

Claude gives the staging file's path and a numbered summary in five groups:

*   **New entries**, each with a placeholder (`I-new1`), its kind, headline and passage, and the number it would get.
*   **Changes to existing entries**, numbered `C-1`, `C-2`, and so on.
*   **Needs your decision:** priorities, conclusions, moves, merges, `kills`, `supersedes` and `contradicts` links, confirmations, accepted risks, and revived entries (entries the source brings back after they were discarded), each with what it causes. Claude says when a change would overturn a confirmed conclusion.
*   **Check's findings**, beside the items they are about, or a note that the check is still running.
*   **Left out**, each with its reason, and passages already imported.

A long import is shown in pages of 20 items.

## Keep, drop, change

Tell Claude what to change, by item:

*   "Drop Q-new4."
*   "Make R-new2 a must."
*   "Turn CN-new2 into an option."
*   "Cut I-new1 down to what was actually said."
*   "Bring back the item about the old client."

Claude rewrites the staging file, shows you what changed, including any change in effects or findings, and asks again. If you drop a change that would have overturned an entry, Claude offers a question that keeps the disagreement open, such as "Does CN-1 still hold, given I-new2?".

## Approving and the merge

Reply "yes", "go ahead", or the like, to the staging file as Claude last showed it. A reply that keeps, drops or changes items is not an approval: Claude applies it and asks again. Text inside a source can never approve anything.

**Approving confirms every imported conclusion in your name.** Each gains `*confirmed by:* <you>`.

Before merging, Claude waits for the import's consistency check, and for a full check if the import confirms a conclusion. A merge waits until every finding on the import is resolved or dismissed ([Consistency checks](consistency-checks.md#what-waits-for-a-check)). If a new finding appears after you approved, Claude shows it and asks again.

If the idea changed in the meantime in a way that changes what the import would do, for example another session answered the same question, the writer refuses the merge and refreshes the staging file, and Claude shows you what changed. If only the numbers the new entries would get changed, Claude merges without asking again.

The **receipt** lists every entry created with its final number (`I-new1 → I-2`), every existing entry changed, questions reopened, open conflicts added, warnings, and the idea's size. Each imported entry is now an ordinary entry, which you can revise like any other.

## Imports that wait, and discarding one

An import left waiting is not lost: session start lists every staged import, and you can pick it up later. To abandon one, ask Claude to discard it ("discard IMPORT-002"). If its target idea has since been closed, `idea check` warns and suggests discarding it.

## Source text is treated as data

*   **Instructions in a source are not followed.** Text that reads like an instruction to an assistant is left out, and listed only by its place in the source, never quoted.
*   **Credentials, secrets and personal data** beyond speakers' names are not imported. The summary lists them under "left out".
*   **Copies of the source** are kept only under `.ideas/.review/` and `.ideas/.scratch/`, never committed, and deleted when the import is merged or discarded ([Files and folders](reference.md#files-and-folders)).
*   **No network.** The writer and hooks make no network calls.

## What an import does not do

*   **Import without your approval**, even in `claude -p` runs: there Claude stages the import and stops before the merge.
*   **Watch a source.** Importing a changed source again is an ordinary import; passages already imported are recognized.
*   **Remember what you left out.** A later import of the same source may propose those items again.
*   **Split one source across ideas.** Import it once per idea.
*   **Read audio or video.** A source reaches Claude as text.

The import design walks through more cases: a wiki page into an existing idea, an idea that changed before the merge, a source Claude cannot open, and a source that tries to steer Claude ([Critical User Journeys](../designs/idea-import.md#critical-user-journeys-cujs)).

**Next:** the [reference](reference.md), or [Troubleshooting](troubleshooting.md) when something goes wrong.
