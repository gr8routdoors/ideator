# Consistency checks

An idea must not hold two standing entries that contradict each other unnoticed: an idea with hidden contradictions cannot be relied on. So every change is checked, and an idea with a known contradiction cannot be passed off as settled.

## Two checks

The writer checks a file's structure but cannot see a contradiction in meaning. Two checks can, each run by a fresh reviewer that has seen nothing of the conversation:

*   **The quick check** runs in the background after every change: every report, every change to a staging file, and every merge. It reads the change, the entries linked to it, and the idea's core (its problem, requirements, conclusions and insights). You carry on talking while it runs.
*   **The full check** reads the whole idea against the [idea standard](../../plugins/idea/standards/idea-standard.md): whether each entry's source backs it, whether the file is well formed, whether a reader with only the file can state the problem, the conclusions and the next open question, and whether any two standing entries contradict each other without saying so. Ask for one at any time ("run the full check on IDEA-001"); Claude also runs one before you confirm a conclusion or resolve an idea, and you wait for it.

The checks find problems but cannot promise to find all of them. A quick check can miss a contradiction with an entry outside what it reads; the next full check catches it.

The reviewer never changes anything. It reads only files inside your project, so checks need no permission prompts and run in `claude -p` sessions too. What the checks cover, and what they deliberately leave alone, is in the import design ([Keeping an idea consistent](../designs/idea-import.md#keeping-an-idea-consistent)).

## Findings

Each problem a check reports is a **finding**, numbered `F-1`, `F-2`, and so on, with what is wrong and what would fix it. Claude mentions a new one in a line at the end of its next reply, and never acts on it alone:

```text
The consistency check flagged O-5 against I-1. Look now or later?
```

A finding stays **open** until you decide, and is counted in the notice under every message and at session start. When you look at it, Claude shows it beside its entry and asks what to do. There are four answers:

*   **Fix it.** Entries are never edited, so the fix is a follow-up change: invalidate or kill the wrong entry, supersede it, or add a narrower one. The finding is **resolved**, naming the entry that settled it. In a staging file, the item is simply dropped or replaced.
*   **The contradiction is real, and stays for now.** Claude records a `contradicts` link between the two entries, making them an [open conflict](#open-conflicts).
*   **You know a fact the idea lacks**, for example "I-1 is about the old client". Claude records it as a `stated` insight in your name, your statement being its evidence, that `narrows` the entry; that resolves the finding.
*   **The finding is wrong.** Claude **dismisses** it with your reason, and later checks are told not to raise it again.

Findings are kept in your checkout only, in `.ideas/.review/`, which is never committed. A fix is written into the idea and shared through git; a dismissal is not, so a teammate's check may raise the same finding once more.

## Open conflicts

Two standing entries joined by a `contradicts` link form an **open conflict**: a contradiction recorded on purpose. The checks do not report it again, but it is shown at session start, in the notice under every message, and by `idea check`, and **while an idea has one, no conclusion can be confirmed in it and it cannot be resolved.**

A conflict is settled when one side stops standing: it is invalidated, killed or superseded, or, for a risk, closed. Demoting a side does not settle it, because the demoted entry still stands. The same report can settle a conflict and confirm a conclusion.

A contradiction recorded by mistake cannot be unlinked, because links are never removed. Supersede one side with a restatement that has no `contradicts` link.

## What waits for a check

Three things wait for the checks and your decisions on their findings:

| You ask to … | Claude first | Waits until these findings are resolved or dismissed |
|---|---|---|
| **Merge an import** | waits for the import's check, and runs a full check if the import confirms a conclusion | every finding on the import |
| **Confirm a conclusion** | runs a full check | findings on the conclusion and on what it depends on |
| **Resolve an idea** | runs a full check | every finding on the idea, and findings in other ideas on what its conclusions depend on |

Confirming and resolving also wait while the idea has an open conflict, any open conflict, not only one that touches the conclusion.

**What a conclusion depends on** is what it was reasoned from and rests on, the requirements it meets or fails, the question it answers, and what supports or threatens those, followed all the way, into other ideas too. What depends on the conclusion does not count: an option left unweighed beside the chosen one never holds up a confirmation. The exact rule is in the import design ([The dependency set](../designs/idea-import.md#the-dependency-set)).

Other open findings don't hold up the confirmation, and Claude names them in one line:

```text
3 more open findings do not block confirming CN-2: F-7, F-8, F-9. They block resolving IDEA-001.
```

**Fixing what the full check found doesn't mean another full check.** The quick checks of your fixes stand in for it, as long as you make only the fixes between the full check and the confirmation. An unrelated change in between needs a new full check, and Claude says so ([conditions](../designs/idea-import.md#the-quick-check-in-place-of-a-full-one)).

Nothing else waits: recording, accepting a risk, setting a priority, archiving, restoring and discarding an import are checked in the background afterwards.

## When a resolved idea turns out wrong

A resolved idea does not change. When a new fact in an active idea contradicts an entry of a resolved one, the conflict belongs to the active idea and is settled there. If the active side is wrong, it is set aside as usual. If the resolved side no longer holds, Claude asks you, then **takes it down from the active idea**. An entry of the active idea gains an `invalidates` link (or, for a question or option, a `kills` link) to the old entry, as in `*invalidates:* CN-2 in IDEA-003`; the old entry gains an `invalidated by` (or `set aside`) note and stops standing; the resolved idea's Resolution gains a line saying what took it down and why. Claude tells you what depended on it. If the old idea's main conclusion falls, Claude offers to mark it superseded by the active idea. The import design walks through it ([Conflicts with a resolved idea](../designs/idea-import.md#conflicts-with-a-resolved-idea)).

## What checks cost

A check uses a subagent, which costs tokens (the `check_model` setting chooses its model). If that matters more to you than catching contradictions as you go, set `auto_check` to `false`. Ordinary changes then go unchecked until a gate, and Claude runs a full check before every merge, confirmation and resolve ([Settings](reference.md#settings)).

**Next:** [Importing sources](importing.md).
