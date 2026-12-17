# Working with ideas

You work with ideas by talking to Claude. Claude decides what goes in an idea, and the writer makes every change, refusing any change that would break the file's rules. This page follows an idea from opening to closing, then coming back to it.

## Opening an idea

Ask in your own words: "open an idea for the retry policy", "track this as an idea". Claude opens it with a title and the problem in your words, and selects it.

If the thinking is for something, such as a design doc, say so: Claude records it in the idea's `resolves_into` list. When something has come of the idea, a path in that list exists, or a committed file outside the ideas folder mentions the idea's ID (a design doc, a code comment). If neither happens, the idea is eventually reported as [stalled](#when-an-idea-is-stalled). A ticket number in `resolves_into` does not count, so mention the ID in a committed file instead.

Whether Claude also offers to open ideas on its own depends on the `creation` setting ([Settings](reference.md#settings)). To start an idea from a document you already have, see [Importing sources](importing.md).

## Recording as you go

After each turn that changes the idea, Claude sends the writer one report, as in the [example](ideas.md#an-example). Claude then says in a line or two what moved, and tells you:

*   about any question the report **reopened**, because its answer stopped standing;
*   about any **warning**, such as a conclusion that fails a `must` requirement;
*   when the idea is over its **size budget** ([below](#keeping-an-idea-small));
*   about anything a [consistency check](consistency-checks.md) finds, in one line.

A consistency check is a fresh reviewer reading changes for contradictions. Its **findings** are for you to resolve or dismiss, and confirming a conclusion or resolving an idea waits for them; the [next page](consistency-checks.md) explains how.

## Your decisions stay yours

Three changes record a decision only you can make:

*   **Confirming a conclusion,** which records your name in a `confirmed by` note.
*   **Setting or changing a requirement's priority.**
*   **Accepting a risk.**

Claude asks you before recording any of these, and records the name you give. A conclusion Claude found or reasoned stays unconfirmed until you agree to it.

## Weighing options and deciding

1.  **Name the options.** Each alternative is an option that `addresses` the question it answers, or the whole problem.
2.  **Weigh them.** Claude records which requirements each option `meets` and `fails`, and the risks that `threaten` it.
3.  **Choose.** When you pick one, Claude asks you to confirm it and runs a full consistency check of the idea. It then promotes the option to a conclusion with your `confirmed by` note and answers the question with it, and in the next report kills the other options with a reason. The [example](ideas.md#an-example) shows the result.

Confirming waits only for the check's findings on what the conclusion depends on ([What waits for a check](consistency-checks.md#what-waits-for-a-check)). A chosen conclusion that fails a `must` requirement is a warning, not a refusal: the decision is yours.

## Changing your mind

Nothing is edited or deleted. Say what turned out wrong, and Claude records it as a move: a false assumption is invalidated, the conclusion that rested on it demoted, and any question it answered reopens. The History keeps both the mistake and the correction. [How an idea changes](ideas.md#how-an-idea-changes) lists the moves.

## Forking a sub-problem

When an open question deserves its own idea, ask Claude to fork it ("fork Q-7 into its own idea"). The new idea starts with `*forked from:* Q-7 in IDEA-001` under its title, and the question gains a `forked to` link. The question stays open in the original idea, and can later be answered by a conclusion in the new one (`CN-2 in IDEA-002`).

## Working across ideas

An entry can cite entries in other ideas, as in `*rests on:* CN-3 in IDEA-004`. Citations follow entries that move. If an answer in another idea stops standing, the question here reopens at this idea's next report, and `idea check` warns you until then. A risk in one idea can threaten entries in another; checking or resolving the threatened idea lists it.

Claude reads only the selected idea's file, and other ideas only when following a citation.

## Keeping an idea small

Each new idea gets a size budget (the `budget_lines` setting). Files only grow: History, discarded entries and notes all count. When a report takes the file past its budget, Claude tells you and offers to:

*   **prune** answered questions: each is removed, leaving a History row pointing to its answer (only questions whose answer stands and comes from this idea);
*   **fork** a sub-problem into its own idea, when nothing can be pruned;
*   **close** the idea.

You can also ask Claude to change one idea's budget.

## The structural check (`idea check`)

Ask Claude to "check the idea" or "check all ideas". `idea check` checks each file's structure, costs no tokens, and reports three levels:

*   **Failures:** the file breaks one of the grammar's rules, the index (`index.yml`, one line per idea) differs from the files, or a file was changed outside the writer. Only failures make the check fail.
*   **Warnings:** for example, a conclusion that fails a `must` requirement, or an answer in another idea that no longer stands.
*   **Information:** for example, an entry that rests on a discarded entry, or a risk whose targets are all gone.

Whether the idea makes *sense*, whether it contradicts itself or its sources, is for the [consistency checks](consistency-checks.md).

## Closing an idea

Closing is your decision; no rule decides when an idea is finished.

**Resolving** says the problem is answered. Ask Claude to resolve the idea, and it:

1.  shows you what is still open: open questions, and where any was forked; risks not closed, including risks in other ideas that threaten this one; conclusions that fail a `must` requirement; open conflicts, with an offer to settle each;
2.  runs a full consistency check and shows you its findings;
3.  asks whether the problem is answered, and agrees a one-line summary with you;
4.  resolves it.

The Resolution section records the date, your summary, and what was left open: questions, risks not closed, and conclusions failing a `must`. A resolved idea stays in `.ideas/`. Resolving waits for the check ([What waits for a check](consistency-checks.md#what-waits-for-a-check)).

**Archiving** closes an idea without claiming it is answered: **abandoned**, with a reason, or **superseded** by another idea you name. A resolved idea can also be marked superseded. An archived idea moves to `.ideas/.archive/`. Nothing blocks archiving.

**Restoring** makes any closed idea active again.

## Direct edits are refused

Claude's file-editing tools are refused on everything in the ideas folder except `.ideas/.scratch/`, which holds temporary files such as a long report. Claude records the change through the writer instead.

A change made by other means, such as a shell command or your editor, is detected. It is reported at the next session start and by `idea check`, and the writer refuses to write that idea until you decide. Claude shows you the change and asks whether you want it:

*   **Yes:** Claude runs `idea adopt`, which accepts the file if it still follows the grammar.
*   **No:** undo it, for example with `git checkout -- <file>`.

## Picking work back up

At the start of each session, and after Claude Code compacts a conversation, Claude is given a summary of your ideas: the selected one, the active ones with their open questions and risks, stalled ones, files changed outside the writer, imports waiting for approval, and open findings and conflicts. Long lists are shortened to fit. The exact contents are in the plugin design ([Hooks](../designs/idea-plugin.md#hooks)).

### When an idea is stalled

An idea is reported as stalled, with the reason, when:

*   **nothing has come of it:** after several reports, no path in its `resolves_into` list exists, and no committed file outside the ideas folder mentions its ID;
*   **it was never recorded:** it was opened before today and has had no report; or
*   **its questions are frozen:** several reports in a row added no conclusion and answered no question.

An idea's age never counts. The exact thresholds are in the plugin design ([Hooks](../designs/idea-plugin.md#hooks), "Stalled ranking").

## Working as a team

*   **Ideas are shared through git;** imports waiting and findings are not ([Files and folders](reference.md#files-and-folders)).
*   **One session works an idea at a time.** Two branches that both add ideas or entries can collide on numbers ([Branches and merges](reference.md#branches-and-merges)).
*   **A teammate's change arrives through `git pull` unreported,** even one they edited by hand, as long as it matches the commit; `idea check` still checks its structure.
*   **Agree on the ideas folder** (`ideas_dir`): settings are per person ([Settings](reference.md#settings)).
*   **Teammates without the plugin** can read ideas: they are plain Markdown. Edits they commit by hand arrive like any other change, and `idea check` finds any that break the grammar.
*   **Upgrade together** when a release says so ([Upgrading](upgrading.md)).

**Next:** [Consistency checks](consistency-checks.md).
