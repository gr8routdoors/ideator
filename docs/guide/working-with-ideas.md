# Working with ideas

You work with ideas by talking to Claude. Claude decides what goes in an idea, and the writer (`bin/idea`) makes every change, refusing any change that would break the file's rules. This page walks through the life of an idea. The commands Claude runs are listed in the [command reference](commands.md), but you never need to type them.

## Opening an idea

How readily Claude opens an idea depends on the `creation` setting ([Settings](settings.md)):

*   `off`: only when you ask.
*   `suggest` (the default): Claude proposes one in a line when a problem looks worth tracking, and waits for your yes.
*   `auto`: Claude opens one without asking, and says so.

Ask in your own words: "open an idea for the retry policy", "track this as an idea". Claude opens it with a title and the problem in your words, and selects it. If the thinking is for something, such as a design doc or a ticket, say so. Claude records it in the idea's `resolves_into` list, which the plugin uses to tell whether anything has come of the idea.

To start an idea from a document you already have, see [Importing sources](importing.md).

## Recording as you go

After each turn that changes the idea, Claude sends the writer one **report**. A report can hold new entries, such as a requirement you stated, an insight Claude found in the code, or an option you are weighing. It can also hold one-line changes to existing entries, such as a move, an answer or a link. The writer applies the whole report or none of it, and numbers, dates and files everything.

With `summaries: true` (the default), Claude then says in a line or two what moved. It also tells you:

*   about any question the report **reopened**, because its answer stopped standing;
*   about any **warning**, such as a conclusion that fails a `must` requirement;
*   when the idea is over its **size budget** (see "Keeping an idea small" below).

From release 0.2, each change is also checked for contradictions in the background, and Claude mentions anything the check finds in one line. See [Consistency checks](consistency-checks.md).

## Your decisions stay yours

Some changes record a decision that only you can make:

*   **confirming a conclusion**, which records your name in a `confirmed by` note;
*   **setting or changing a requirement's priority**;
*   **accepting a risk**.

Claude asks you before recording any of these, and records the name you give. A conclusion Claude found or reasoned stays unconfirmed until you agree to it.

## Weighing options and deciding

1.  **Name the options.** Claude records each alternative as an option that `addresses` the question it answers, or the whole problem.
2.  **Weigh them against the requirements.** Claude records which requirements each option `meets` and `fails`, and the risks that `threaten` it.
3.  **Choose.** When you pick one, Claude asks you to confirm it, then in one report:
    *   promotes the option to a conclusion, with your `confirmed by` note;
    *   answers the question with that conclusion;
    *   rejects the other options, by killing them into Discarded with a reason.

    It also records any risk state you give, such as `mitigated`, with your reason.

If the conclusion you chose fails a `must` requirement, `idea check` shows a warning, and resolving the idea lists it. It does not stop you.

From release 0.2, confirming a conclusion first waits for a full consistency check. It is refused while an open finding is on the conclusion or on what it depends on, and while the idea has an open conflict. See [Consistency checks](consistency-checks.md#the-gates).

## Changing your mind without losing the trail

Entries are never edited or deleted. When something turns out wrong, Claude records it as a move, and the History keeps both the mistake and the correction:

*   An assumption turns out false: it is **invalidated** into Discarded, with the reason.
*   A conclusion rested on it: it is **demoted** back to a question or an option. It keeps its links and its `confirmed by` note as a record.
*   A question that conclusion answered **reopens** automatically, and Claude tells you.
*   A conclusion you want to weigh again: it is put back as an option (`CN`→`O`).
*   An entry said the same as another: the two are **merged**.
*   An entry was poorly worded: a new entry **supersedes** it.

See [What's in an idea](ideas.md#how-entries-change) for every allowed move.

## Forking a sub-problem

When an open question deserves its own idea, ask Claude to fork it ("fork Q-7 into its own idea"). The new idea starts with `*forked from:* Q-7 in IDEA-001` under its title, and the question gains a `forked to` link. The question stays open in the original idea. It can be answered later by a conclusion in the new idea (`CN-2 in IDEA-002`).

## Working across ideas

An entry can cite entries in other ideas, as in `*rests on:* CN-3 in IDEA-004`. Citations follow entries that move. If an answer in another idea stops standing, the question here reopens at this idea's next report, and `idea check` warns you until then. A risk in one idea can threaten entries in another. Checking or resolving the threatened idea lists it.

Claude reads only the selected idea's file, and other ideas only when following a citation.

## Keeping an idea small

Each new idea gets a size budget, 1,000 lines by default (`budget_lines` setting). Files only grow: History, discarded entries and notes all count. When a report takes the file past its budget, Claude tells you and offers one of:

*   **prune** answered questions, which removes them into History (only questions whose answer stands and comes from this idea can be pruned);
*   **fork** a sub-problem into its own idea, when nothing can be pruned;
*   **close** the idea.

You can also ask Claude to change an idea's budget (at least 100 lines).

## Checking an idea

Ask Claude to "check the idea" or "check all ideas". `idea check` reports three levels:

*   **Failures:** the file breaks one of the grammar's invariants, the index differs from the files, or a file was changed outside the writer.
*   **Warnings:** for example, a conclusion that fails a `must` requirement, or an answer in another idea that no longer stands.
*   **Information:** for example, an entry that rests on a discarded entry, a pair of entries that contradict each other, or a risk whose targets are all gone.

Only failures make the check fail.

In release 0.1 you could also ask for the **fresh-reader check**. In it, EGM's comprehension reviewer, which has not seen the conversation, reads the idea against the idea standard and says where it does not stand on its own. In release 0.2 this became the **full consistency check** ([Consistency checks](consistency-checks.md)).

## Closing an idea

Closing is your decision; no rule decides when an idea is finished.

**Resolving** says the problem is answered. Ask Claude to resolve the idea, and it:

1.  shows you what is still open:
    *   open questions, and where any was forked;
    *   risks not closed, including risks in other ideas that threaten this one;
    *   conclusions that fail a `must` requirement;
    *   (0.2) open conflicts, with an offer to settle each;
2.  (0.2) runs the full consistency check and shows its findings;
3.  asks whether the problem is answered, and agrees a one-line summary with you;
4.  resolves it.

The idea's Resolution section records the date, your summary, and what was left open. A resolved idea stays in `.ideas/`. From release 0.2, resolving is refused until a full check has covered the idea, while any of its findings is open, and while it has an open conflict ([Consistency checks](consistency-checks.md#the-gates)).

**Archiving** closes an idea without claiming it is answered:

*   **abandoned**, with a reason;
*   **superseded** by another idea you name, with a reason. A resolved idea can also be marked superseded.

An archived idea moves to `.ideas/.archive/`. Archiving is never blocked, by findings, conflicts or anything else.

**Restoring** makes any closed idea active again, moving it back out of `.archive/` if it was there.

## Picking work back up

At the start of each session (and after Claude Code compacts a conversation), the session-start hook gives Claude:

*   the selected idea, if any;
*   up to 10 active ideas, with their last progress and counts of open questions, open risks and warnings;
*   up to 5 **stalled** ideas, with the reasons they tripped;
*   any idea file changed outside the writer;
*   (0.2) imports waiting for approval, and each active idea's open findings and open conflicts.

An idea is **stalled** when one of these signals trips:

*   **Nothing landed:** after three or more reports, no tracked file outside the ideas folder mentions the idea's ID, and no path in its `resolves_into` list exists.
*   **Never recorded:** it was opened before today and has had no report.
*   **Questions frozen:** three reports in a row added no conclusion and answered no question.

Stalled ideas are ranked by how many signals they trip. An idea's age never counts.

**One active idea per repository.** The selected idea is kept per user and per repository, so all of your sessions in one checkout share it.

## Direct edits are refused

Claude's file-editing tools are refused on everything in the ideas folder, with the message "Idea files are written only by the idea writer". Claude then records the change through the writer instead. From release 0.2 there is one exception: Claude may write temporary files in `.ideas/.scratch/` (see [Files and folders](files.md)).

A change made by other means, such as a shell command or your editor, is detected. It is reported at the next session start and by `idea check`, and the writer refuses to write that idea until someone decides about it. Claude shows you what `idea check` reports and asks whether you want the change:

*   **Yes:** Claude runs `idea adopt`, which accepts the file if it still follows the grammar.
*   **No:** undo it, for example with `git checkout -- <file>`.

A change that arrives from a teammate through `git pull` or a merge matches the committed version and is not reported.
