# Working with ideas

You work with ideas by talking to Claude. Claude decides what goes in an idea, and the writer makes every change, refusing any change that would break the file's rules. This page follows an idea from opening to closing. You never need to type the writer's commands; they are in the [reference](reference.md#running-the-writer-yourself) for when you want to.

## Opening an idea

Ask in your own words: "open an idea for the retry policy", "track this as an idea". Claude opens it with a title and the problem in your words, and selects it. If the thinking is for something, such as a design doc or a ticket, say so: Claude records it in the idea's `resolves_into` list, which is how the plugin tells whether anything has come of the idea. When work comes of an idea, name it there, or mention the idea's ID in a file you commit (a design doc, a code comment); otherwise the idea is eventually reported as [stalled](#picking-work-back-up).

Whether Claude also offers to open ideas on its own depends on the `creation` setting ([reference](reference.md#settings)). By default it proposes one in a line when a problem looks worth tracking, and waits for your yes.

To start an idea from a document you already have, see [Importing sources](importing.md).

## Recording as you go

After each turn that changes the idea, Claude sends the writer one report, as in the [example](ideas.md#an-example). Claude then says in a line or two what moved, and tells you:

*   about any question the report **reopened**, because its answer stopped standing;
*   about any **warning**, such as a conclusion that fails a `must` requirement;
*   when the idea is over its **size budget** ([below](#keeping-an-idea-small));
*   about anything the background [consistency check](consistency-checks.md) finds, in one line.

That check is a fresh reviewer reading each change for contradictions. What it finds are **findings**, which you settle or dismiss; a contradiction you choose to keep is an **open conflict**. Both are explained on the [next page](consistency-checks.md); for now, know that confirming and resolving wait for them.

## Your decisions stay yours

Three changes record a decision only you can make:

*   **confirming a conclusion**, which records your name in a `confirmed by` note;
*   **setting or changing a requirement's priority**;
*   **accepting a risk**.

Claude asks you before recording any of these, and records the name you give. A conclusion Claude found or reasoned stays unconfirmed until you agree to it.

## Weighing options and deciding

1.  **Name the options.** Each alternative is an option that `addresses` the question it answers, or the whole problem.
2.  **Weigh them.** Claude records which requirements each option `meets` and `fails`, and the risks that `threaten` it.
3.  **Choose.** When you pick one, Claude asks you to confirm it, then in one report promotes it to a conclusion with your `confirmed by` note, answers the question with it, and kills the other options with a reason. The [example](ideas.md#an-example) is exactly this.

Before the confirmation is recorded, Claude runs a full consistency check of what the conclusion depends on, and shows you what it finds. Confirming waits until those findings are dealt with, and while the idea has an open conflict ([Consistency checks](consistency-checks.md#what-waits-for-a-check)).

A chosen conclusion that fails a `must` requirement is a warning, not a refusal: the decision is yours.

## Changing your mind

Nothing is edited or deleted. Say what turned out wrong, and Claude records it as a move: a false assumption is invalidated, the conclusion that rested on it demoted, and any question it answered reopens. The History keeps both the mistake and the correction. [How an idea changes](ideas.md#how-an-idea-changes) lists the moves.

## Forking a sub-problem

When an open question deserves its own idea, ask Claude to fork it ("fork Q-7 into its own idea"). The new idea starts with `*forked from:* Q-7 in IDEA-001` under its title, and the question gains a `forked to` link. The question stays open in the original idea, and can later be answered by a conclusion in the new one (`CN-2 in IDEA-002`).

## Working across ideas

An entry can cite entries in other ideas, as in `*rests on:* CN-3 in IDEA-004`. Citations follow entries that move. If an answer in another idea stops standing, the question here reopens at this idea's next report, and `idea check` warns you until then. A risk in one idea can threaten entries in another; checking or resolving the threatened idea lists it.

Claude reads only the selected idea's file, and other ideas only when following a citation.

## Keeping an idea small

Each new idea gets a size budget, 1,000 lines by default (`budget_lines`). Files only grow: History, discarded entries and notes all count. When a report takes the file past its budget, Claude tells you and offers to:

*   **prune** answered questions: each is removed, leaving a History row pointing to its answer (only questions whose answer stands and comes from this idea);
*   **fork** a sub-problem into its own idea, when nothing can be pruned;
*   **close** the idea.

You can also ask Claude to change an idea's budget (at least 100 lines).

## Checking an idea

Ask Claude to "check the idea" or "check all ideas". `idea check` checks the file's structure and reports three levels:

*   **Failures:** the file breaks one of the grammar's rules, the index (`index.yml`, one line per idea) differs from the files, or a file was changed outside the writer. Only failures make the check fail.
*   **Warnings:** for example, a conclusion that fails a `must` requirement, or an answer in another idea that no longer stands.
*   **Information:** for example, an entry that rests on a discarded entry, or a risk whose targets are all gone.

Whether the idea makes *sense* (whether it contradicts itself or its sources, and whether it reads on its own) is the [consistency check](consistency-checks.md)'s job.

## Closing an idea

Closing is your decision; no rule decides when an idea is finished.

**Resolving** says the problem is answered. Ask Claude to resolve the idea, and it:

1.  shows you what is still open: open questions, and where any was forked; risks not closed, including risks in other ideas that threaten this one; conclusions that fail a `must` requirement; open conflicts, with an offer to settle each;
2.  runs a full consistency check and shows you its findings;
3.  asks whether the problem is answered, and agrees a one-line summary with you;
4.  resolves it.

The Resolution section records the date, your summary, and what was left open. A resolved idea stays in `.ideas/`. Resolving waits for the same things confirming does, over the whole idea ([Consistency checks](consistency-checks.md#what-waits-for-a-check)).

**Archiving** closes an idea without claiming it is answered: **abandoned**, with a reason, or **superseded** by another idea you name. A resolved idea can also be marked superseded. An archived idea moves to `.ideas/.archive/`. Nothing blocks archiving.

**Restoring** makes any closed idea active again.

## Picking work back up

At the start of each session, and after Claude Code compacts a conversation, Claude is given:

*   the selected idea, if any;
*   up to 10 active ideas, with their last progress and counts of open questions, open risks and warnings;
*   up to 5 **stalled** ideas, with the reasons;
*   any idea file changed outside the writer;
*   imports waiting for your approval, and each active idea's open findings and open conflicts.

An idea is **stalled** when:

*   **nothing landed:** after three or more reports, no tracked file outside the ideas folder mentions its ID, and no path in its `resolves_into` list exists;
*   **it was never recorded:** it was opened before today and has had no report; or
*   **its questions are frozen:** three reports in a row added no conclusion and answered no question.

An idea's age never counts.

The selected idea is kept per user and per repository, so all your sessions in one checkout share it.

## Direct edits are refused

Claude's file-editing tools are refused on everything in the ideas folder except `.ideas/.scratch/`, which holds temporary files such as a long report. Claude records the change through the writer instead.

A change made by other means, such as a shell command or your editor, is detected. It is reported at the next session start and by `idea check`, and the writer refuses to write that idea until you decide. Claude shows you the change and asks whether you want it:

*   **Yes:** Claude runs `idea adopt`, which accepts the file if it still follows the grammar.
*   **No:** undo it, for example with `git checkout -- <file>`.

A change that arrives from a teammate through `git pull` or a merge matches the committed version and is not reported, even if the teammate edited it by hand; `idea check` still checks that it follows the grammar.

**Next:** [Consistency checks](consistency-checks.md).
