# Consistency checks

*New in release 0.2.*

An idea must never hold two standing entries that contradict each other unnoticed. An idea with hidden contradictions cannot be relied on, least of all for architecture work. Release 0.2 checks every change for this, and keeps an idea that has a known contradiction from being passed off as settled.

## Three layers

| Layer | When it runs | What it checks | What it costs you |
|---|---|---|---|
| The writer | every write | the file's format, sources, citations, the grammar's invariants, open conflicts, the gates | nothing |
| Quick check | in the background after every change, while `auto_check` is on | the change against the entries around it and the idea's core | nothing while you talk; a one-line mention when it finds something |
| Full check | when you ask; before confirming a conclusion; before resolving an idea; before a merge that confirms a conclusion | the whole file | one wait, typically 12–70 seconds in testing |

The writer cannot see a contradiction in meaning; the two checks can. They detect problems but cannot guarantee to find all of them. A quick check can miss a contradiction with an entry outside what it reads, and the next full check catches it.

## The quick check

After every change (every report, every staging command, every merge), the writer prepares a **review bundle**. The bundle holds:

*   the change: each new or changed entry;
*   the entries linked to it, one step along any link, including in other ideas;
*   the idea's **core**: its problem, standing requirements, standing conclusions and every insight;
*   for an import, the source passages, marked as data, not instructions;
*   findings already open or dismissed, so they are not raised again.

Claude starts a fresh reviewer on the bundle in the background and carries on with you. The reviewer has seen nothing of the conversation. If you make more changes while it runs, they wait and share the next check.

When the reviewer ends, Claude records what it found. A check that ends while Claude is idle starts a short turn of its own, a few seconds, and a message you send during it waits for it to end. Claude then mentions any new finding in one line at the end of its next reply:

```text
The consistency check flagged O-5 against I-1. Look now or later?
```

Claude does not interrupt what you are doing, and never applies a finding on its own.

The quick check reports:

*   a new or changed entry that cannot hold together with another entry it can see, unless a `contradicts` link already joins them;
*   an insight that a change contradicts without such a link, as "invalidate I-n, or change the entry": an insight is a fact of the idea, so either it is wrong or the change is;
*   a new entry its source does not back, such as an imported entry whose passage does not say what the entry says, cannot be found, or supports only a weaker kind;
*   a new entry a reader without the conversation could not follow.

It does not report:

*   a `stated` entry saying more than you said, which it cannot know;
*   a decision a note records as yours (a priority, a confirmation, an accepted risk) that differs from what a source says, since you may decide against the source;
*   a link to an entry that moved, which is followed forward through History.

## The full check

The full check is release 0.1's fresh-reader check, extended. A fresh reviewer reads the whole idea file against the idea standard and checks four things:

*   **Sources:** each entry's provenance backs it.
*   **Format:** the file is well formed.
*   **A reader without background:** someone with only the file can state the problem, the current conclusions and the next open question.
*   **Contradictions:** no two standing entries contradict each other, and no standing entry contradicts an insight, without a `contradicts` link.

Ask for one at any time ("run the full check on IDEA-001"). Claude also runs one, and waits for it, at the gates below.

## Findings

Each problem a check reports is a **finding**, numbered `F-1`, `F-2`, and so on, with what is wrong and what would fix it. It stays **open** until you decide. While it is open, it is counted under every message you send:

```text
UserPromptSubmit says: Active idea: IDEA-001 — Retry policy for batch jobs · 1 open finding · 1 open conflict
```

and at session start for every idea.

When you look at a finding, Claude shows it beside its entry and asks what to do. There are four ways to settle it:

*   **Fix it with a follow-up change.** Entries are never edited, so a mistake already recorded is corrected by invalidating or killing the wrong entry, superseding it, or adding a narrower one. The History shows both. Claude records the change, and the finding is **resolved**, naming the entry that settled it. (In a staging file, nothing is recorded yet, so the item is simply dropped or replaced.)
*   **The contradiction is real, and stays for now.** Claude records a `contradicts` link between the two entries, which makes them an **open conflict** (below). If you gave a reason, Claude records it as a `stated` insight.
*   **Your reason is a fact the idea lacks**, for example "I-1 is about the old client". Claude records it as a `stated` insight that `narrows` the entry it limits, and resolves the finding.
*   **The finding is wrong.** Claude **dismisses** it with your reason. Nothing is written into the idea, and later checks are told not to raise it again.

Findings are kept per checkout, in `.ideas/.review/`, which is never committed. A change that settles a finding is written into the idea, which is shared through git. A dismissal stays in your checkout, so a teammate's check may raise the same finding once more.

## Open conflicts

A **contradicts** link records a known contradiction. Two standing entries joined by one form an **open conflict**. An open conflict is not a finding: it is recorded on purpose, so the checks do not report it. But it counts:

*   it is shown at session start, in the notice under every message, and by `idea check`;
*   **while an idea has one, no conclusion can be confirmed in it and it cannot be resolved.** Archiving is not blocked.

"Confirming a conclusion" includes adding a new conclusion and promoting an entry to a conclusion, with or without a `confirmed by` note.

A conflict is settled when one side stops standing. That side is invalidated, killed or superseded; for a risk, it is closed. **Demoting a side does not settle it**, because the demoted entry still stands. The same report can settle a conflict and confirm a conclusion.

Requirements conflict like any other entries, whatever their priority, `won't` included. If two requirements cannot both hold, record the contradiction, then invalidate one or supersede it with a restated requirement.

**A contradiction recorded by mistake** cannot be unlinked, because links are never removed. Instead, supersede one side with a restatement: a new entry of the same kind, saying the same, without the `contradicts` link. A restated conclusion counts as confirming one, so it waits for a full check.

A conflict across two ideas belongs to each side's idea that is active. It counts while the other side's idea is active or resolved. A conflict with an abandoned or superseded idea does not count: archived thinking is not relied on.

## The gates

Three commands wait until every change is checked, the findings about what you are asked to agree to are settled or dismissed, and the idea has no open conflict:

| Gated | Waits on these open findings | And is refused while |
|---|---|---|
| **Merging an import** | every finding of the import | a change no check has read, including a change to the idea since the import's last check |
| **Merging an import that confirms a conclusion** (a staged conclusion, confirmation or promotion) | as above, and the findings on what the confirmed conclusions depend on (below) | as above; the last check was not a full check (but see "Fixes don't start the checking over"); the idea has a check still running; the merged idea would have an open conflict |
| **Confirming a conclusion** | the findings on the conclusion, the question it answers, and everything they depend on | a change no check has read; the last check was not a full check (but see "Fixes don't start the checking over"); the idea has an open conflict |
| **Resolving an idea** | every finding of the idea, and other ideas' findings on what its conclusions depend on | the same as confirming |

**What a conclusion depends on.** A confirmation waits on findings about the conclusion and the question it answers, and about every entry they depend on, followed all the way, into other ideas too. An entry depends on:

*   the entries it is `derived` from, `rests on`, `meets`, `fails` or `addresses`;
*   the entries that `support`, `narrow`, `threaten` or `mitigate` it, or that `supersede` it.

Entries that depend on the conclusion do not count. An option left unweighed beside the chosen one, or the reason a rejected option was killed, never holds up a confirmation. A finding about the idea as a whole (`file`) blocks a merge and resolving, but never a confirmation.

**The other findings stay open.** At the gate Claude names them in one line, for example:

```text
3 more open findings do not block confirming CN-2: F-7, F-8, F-9. They block resolving IDEA-001.
```

They are still counted under every message. They block a later confirmation that depends on them, and resolving the idea.

**Findings in another idea.** When what you confirm depends on an entry of another active idea, an open finding recorded there blocks too. Claude names it with that idea, to be settled there. A gate reads other ideas' findings as your checkout recorded them; a teammate's checkout may hold others.

**Open conflicts are not narrowed.** Any open conflict in the idea blocks confirming and resolving, whether or not it touches what you are confirming. A merge that confirms nothing is not refused for open conflicts, so an import can record a contradiction for you to settle later.

**Never gated:** accepting a risk, setting a priority, a take-down from another idea, archiving, restoring, discarding an import, and ordinary recording. Each is read by the quick check that follows it.

### What Claude does at a gate

When you ask to confirm a conclusion, resolve an idea, or approve an import that confirms one, Claude:

1.  waits for any check still running. If the running check belongs to another session, Claude ends it instead of waiting;
2.  runs a full check and waits for it, unless the last check was already a full one and nothing has changed since. Before a confirmation, Claude prepares the full check with the confirmation it is about to send, so the reviewer knows which entries are being agreed to;
3.  shows you the findings that block, with the question it is about to ask you, and says in one line which findings do not block.

Some findings are settled by the confirmation itself, for example "CN-2 has no `confirmed by` note". Claude shows them as such, and resolves them once you confirm.

To keep the full check small, Claude sends a confirmation as a report of its own, holding only the confirmation and anything that settles a conflict.

### Fixes don't start the checking over

When you fix what a gate's full check found, the quick checks of your fixes **stand in** for another full check. The confirmation, merge or resolve then goes through once the fixes are checked, and Claude says so in one line:

```text
The quick check of the fixes stands in for another full check.
```

This holds only while:

*   every change since the full check is a fix of one of its findings, or one link away from one;
*   the problem has not changed (and, for an import, the idea it goes into has not changed);
*   nothing new entered what the gate depends on, other than the fixes;
*   the quick checks read every fix, and raised nothing that blocks.

Otherwise the writer says why, for example "O-6 changed since check 6 and settles none of its findings", and Claude runs the full check again. So avoid unrelated changes between a gate's full check and the confirmation; if you want one, Claude tells you it will need another full check.

A quick check reads a fix with its neighbours, not the whole file. A fix that contradicts an entry two steps away goes unnoticed until the next full check, as with any ordinary change.

**Not yet run end to end.** These narrowed gates were built after the end-to-end runs with real Claude Code. In those runs, when every finding blocked, getting a large import through took three full checks, and a confirmation four. On those runs' records, the new rules would have halved the findings answered before the confirmation, and could have needed one full check instead of four. The automated tests cover every rule.

## Conflicts with a resolved idea

A resolved idea does not change. So when a new fact contradicts an entry of a resolved idea, the contradiction is an open conflict of the **active** idea, and is settled there. Either side may be the wrong one:

*   **The active side is wrong:** it is invalidated, killed or superseded as usual.
*   **The resolved side no longer holds:** Claude takes it down from the active idea, without reopening the old idea:
    1.  If the active idea has no insight or assumption saying what changed, Claude records one first, in a report of its own.
    2.  Claude records a **take-down** naming the old entry, the new entry and the reason, after asking you. The verb depends on the old entry's kind:

        | Old entry | Take-down | In the resolved idea |
        |---|---|---|
        | requirement, assumption, insight or conclusion | invalidate | the entry gains an `invalidated by` note and stops standing |
        | question, option or insight | kill | the entry gains a `set aside` note and stops standing |
        | risk | close | the risk is closed, with a History row |

        In the same write, the old idea's Resolution gains a line with the date, the entry, what took it down, and why. The old idea stays resolved.
    3.  Claude tells you what depended on the old entry: the old idea's entries that rested on it, the questions it answered, and entries in other active ideas that depend on it.
    4.  Claude asks whether the old idea's **main conclusion** falls. If it does, the old idea is archived as superseded by the active idea. If not, it stays resolved, and the note and its Resolution line are the record of what changed.

A take-down works only into a resolved idea, and only to settle a contradiction already recorded with a `contradicts` link. It is not a way to change a resolved idea at will. Archived ideas hold no open conflicts, and an active idea's entries are settled with an ordinary move.

## Settings that affect checks

*   **`check_model`** (default `sonnet`): the model the reviewer runs on: `sonnet`, `opus`, `haiku`, or `inherit` (the session's model). The checks need careful reading more than deep reasoning; Sonnet caught every planted problem in testing.
*   **`auto_check`** (default `true`): `false` turns off the quick check after ordinary changes and staging commands. Session start then says `automatic checks off`. Those changes stay unchecked, and the gates still require a full check, so Claude runs one before every merge, confirmation and resolve. You can still ask for a check at any time.

See [Settings](settings.md).

## The reviewer

The reviewer is a plain Claude Code subagent that follows EGM's comprehension persona and the idea standard. It reads only files inside your project: the bundle, and copies of the idea standard and of EGM's persona that the writer keeps in `.ideas/.review/reviewer/` and refreshes when the originals change. So checks need no permission prompts, and they run complete in headless (`claude -p`) sessions too. The reviewer never changes anything; Claude records what it reports.

If EGM's persona file cannot be found, checks use a short reviewer brief that ships with the plugin. They are marked "persona missing", and session start warns:

```text
idea: … · EGM persona not found; checks use the built-in reviewer brief
```

This happens when EGM is loaded with `--plugin-dir` rather than installed from its marketplace. See [Troubleshooting](troubleshooting.md).

## Cost

A quick check costs about 23,000–29,000 tokens on a small idea, and about 34,500 on a 1,000-line idea. That is more than the 25,000 the design aimed for. Most of it is the fixed cost of starting a general-purpose subagent. Release 4 plans lightweight reviewer agents of the plugin's own to bring it down. If the cost matters more to you than catching contradictions as you go, set `auto_check` to `false`. The gates still check in full.

## Headless sessions

In `claude -p` runs, checks run complete: a run with a check still in the background waits for it before it exits. But merging an import and confirming a conclusion need a person. Claude stops before them and says what waits. A review queue for these approvals is planned for a later release.

## Two sessions, one idea

Checks belong to the file, not the session. If two sessions work on one idea, a check one started may cover a change the other made. Its findings are then recorded, and first mentioned, in the session that started it. Both sessions see the counts under every message, and either can list every finding.

## Where to read more

[`../designs/idea-import.md`](../designs/idea-import.md), "Keeping an idea consistent", is the normative statement of these rules. CUJs 11 and 12 there walk through a contradicted insight and a resolved idea overturned by a new fact.
