# Consistency checks

An idea must not hold two standing entries that contradict each other unnoticed. So changes are checked, in the background as you go or at the latest before a conclusion is confirmed, an idea resolved or an import merged, and an idea with a known, unsettled problem cannot be passed off as settled.

## Two checks

The writer checks a file's structure but cannot see a contradiction in meaning. Two checks can, each run by a fresh reviewer that has seen nothing of the conversation:

*   **The quick check** runs in the background after a change: a report, a change to a staging file, or a merge its import's check did not already cover. It reads the change, the entries linked to it, and the idea's core (its problem, requirements, conclusions and insights). You carry on talking while it runs. The `auto_check` setting turns it off.
*   **The full check** reads the whole idea against the [idea standard](../../plugins/idea/standards/idea-standard.md), including whether a reader with only the file could follow it ([the re-entry test](ideas.md)). Ask for one at any time ("run the full check on IDEA-001"). Claude also runs one before you confirm a conclusion or resolve an idea, and you wait for it.

The checks find problems but cannot promise to find all of them. A quick check can miss a contradiction with an entry outside what it reads; the next full check catches it.

The reviewer is the plugin's own check reviewer, run as a Claude subagent the plugin defines, `idea:check-reviewer`, which has only the Read tool: the idea, and copies of any sources being imported, are sent to the model the `check_model` setting chooses. It follows the plugin's check reviewer persona ([`check-reviewer.md`](../../plugins/idea/standards/check-reviewer.md)), written from the hostile reviewer's for checks: a choice you stated is not a finding, nor is a problem already recorded as a Flaw or a finding you dismissed. It changes nothing itself, and reads only files inside your project, so with Claude Code's default permissions it asks for none. If Claude Code cannot start the plugin's agent (for example, when the plugin's agents did not load), Claude runs a general-purpose subagent with the same instructions and tells you once that checks cost more until the plugin is reinstalled. When the check is of an import, the reviewer is also given the passages its entries [cite](ideas.md#sources-and-citations), and checks that each entry says no more than its passage does and that the passage bears out the reason. A check of the idea itself shows it each citation's reason, not the passage. What else the checks look for, and what they deliberately leave alone, is in the import design ([Keeping an idea consistent](../designs/idea-import.md#keeping-an-idea-consistent)).

## Findings

Each problem a check reports is a **finding**, numbered `F-1`, `F-2`, and so on, with what is wrong and what would fix it. Claude mentions a new one in a line at the end of its next reply, and never acts on it alone:

```text
The consistency check flagged O-5 against I-1. Look now or later?
```

A finding stays **open** until it is resolved or dismissed. It is counted in the notice under every message and at session start. When you look at it, Claude shows it beside its entry and asks what to do. There are four answers:

*   **Fix it.** Entries are never edited, so the fix is a follow-up change: move the wrong entry to Discarded, set it aside with a `kills` or `supersedes` link, or add a narrower entry. The finding is **resolved**, naming the entry that fixed it. In a staging file, the item is dropped or replaced.
*   **It is real, but you will settle it later.** Claude keeps it as a [Flaw](hostile-reviews.md#flaws) (for a contradiction, a contradiction Flaw targeting both entries), raised by `consistency check`, and resolves the finding. Unlike the finding, the Flaw is committed with the idea, so your team sees it, and it holds up only what it targets and resolving the idea.
*   **You know a fact the idea lacks**, for example "I-1 is about the old client". Claude records it as a `stated` insight in your name, your statement being its evidence, that `narrows` the entry; that resolves the finding.
*   **The finding is wrong.** Claude **dismisses** it with your reason, and later checks are told not to raise it again.

A fix is written into the idea and shared through git; findings and dismissals are not ([Known limits](reference.md#known-limits)). A finding on an entry that a [correcting import](importing.md#later-a-correcting-import) withdraws is marked withdrawn at the merge: it is shown to no reviewer and holds nothing up.

## Flaws and the checks

A [Flaw](hostile-reviews.md#flaws) is a problem already recorded, by a hostile review, by you, or from a finding you kept. The checks read Flaws but do not report them again: a quick check shows the reviewer the Flaws on the entries it reads, marked as not under review, and a full check is shown the Flaws you rejected, so it does not raise them either. Recording, fixing, accepting or rejecting a Flaw is not a change to check.

## What waits for a check

| You ask to … | Claude first | It waits until these findings are resolved or dismissed |
|---|---|---|
| **Confirm a conclusion** | runs a full check | the findings on the conclusion and on what it depends on, in this idea and others |
| **Resolve an idea** | runs a full check | every finding on the idea, and findings in other ideas on what its conclusions depend on |
| **Merge an import** ([next page](importing.md)) | waits for the import's check; runs a full check if the import confirms a conclusion | every finding on the import; and if it confirms a conclusion, also what confirming waits for |

**Open Flaws hold things up too, whatever the checks find:** a conclusion cannot be confirmed while an open Flaw targets it, and an idea cannot be resolved while it has any open Flaw. Fixing, accepting or rejecting the Flaw lets it through ([What a Flaw holds up](hostile-reviews.md#what-a-flaw-holds-up)).

**What a conclusion depends on** is what it was reasoned from and rests on, the requirements it meets or fails, the question it answers, and what supports or threatens those, followed all the way, into other ideas too. What depends on the conclusion does not count: an option left unweighed beside the chosen one never holds up a confirmation. The exact rule is in the import design ([The dependency set](../designs/idea-import.md#the-dependency-set)).

Other open findings do not hold up the confirmation, and Claude names them in one line:

```text
3 more open findings do not block confirming CN-2: F-7, F-8, F-9. They block resolving IDEA-001.
```

**Fixing what the full check found does not need another full check.** The quick checks of your fixes stand in for it, as long as you make only the fixes between the full check and the confirmation. An unrelated change in between needs a new full check, and Claude says so ([conditions](../designs/idea-import.md#the-quick-check-in-place-of-a-full-one)).

Nothing else waits. Recording, accepting a risk and setting a priority are checked in the background afterwards; fixing, accepting or rejecting a Flaw is not checked. Archiving, restoring and discarding an import add no claim and are not checked. A [quick undo](importing.md#right-after-the-merge-a-quick-undo) is not checked either: it puts the idea back together with its check record. A correcting import waits for its checks like any import; one that only withdraws confirms nothing, so it needs no full check.

Headless (`claude -p`) runs stop before a confirmation or a merge ([Known limits](reference.md#known-limits)).

## When a resolved idea turns out wrong

A resolved idea does not change. When a new fact in an active idea contradicts an entry of a resolved one, the contradiction is recorded as a contradiction Flaw in the active idea and is settled there. If the active side is wrong, it is set aside as usual. If the resolved side no longer holds, Claude records what changed as an insight or assumption, asks you, then **takes the old entry down from the active idea**: an entry of the active idea `invalidates` or `kills` the old entry, or closes it, if it is a risk; the old entry stops standing, the Flaw is fixed by it, and the resolved idea's Resolution gains a line saying what took it down and why. Claude tells you what depended on it, and if the old idea's main conclusion falls, offers to mark that idea superseded. The import design walks through it ([Conflicts with a resolved idea](../designs/idea-import.md#conflicts-with-a-resolved-idea)).

## What checks cost

A check costs tokens twice: the reviewer subagent's, and the turn in your session that records its findings, which is usually the larger. The release notes give current measurements ([release notes](../releases/)). If the cost matters more to you than catching contradictions as you go, set `auto_check` to `false`: ordinary changes then go unchecked until you confirm a conclusion, merge an import or resolve an idea, and Claude runs a full check before each ([Settings](reference.md#settings)).

**Next:** [Importing sources](importing.md), then [Flaws and hostile reviews](hostile-reviews.md).
