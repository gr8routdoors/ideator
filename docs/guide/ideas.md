# What's in an idea

An **idea** is one problem being thought through, kept in one Markdown file. The file has to pass the **re-entry test**: delete the conversation that produced it, and a person or agent reading only the file can state the problem, the current conclusions and the next open question. Every idea file carries this test as one sentence under its title.

The exact rules are in the grammar, [`../designs/idea-grammar.md`](../designs/idea-grammar.md). This page explains them for a reader.

## The parts of an idea

```text
idea ─┬─ header ............ identity, status, dates, counters
      ├─ problem ........... what is being thought through, in the person's words
      ├─ entries ........... numbered claims, each of one kind
      ├─ resolution ........ how and when the idea was closed or restored
      └─ history ........... every identifier that stopped being used, and where its content went
```

An idea's ID is `IDEA-` and a number of three or more digits (`IDEA-001`). Ideas are always cited by ID, never by path. They are never deleted, so a number is never reused.

### Statuses

| Status | Meaning | Where the file is |
|---|---|---|
| `active` | Being thought through | `.ideas/IDEA-NNN.md` |
| `resolved` | You confirmed the problem is answered | `.ideas/IDEA-NNN.md` |
| `abandoned` | Stopped without an answer, with a reason | `.ideas/.archive/IDEA-NNN.md` |
| `superseded` | Replaced by another idea, which is named | `.ideas/.archive/IDEA-NNN.md` |

Only an active idea changes. A closed idea can be restored to active, and a resolved idea can also be marked superseded directly. From release 0.2 there is one more exception: an entry of a resolved idea can be **taken down** from an active idea when new facts overturn it (see [Consistency checks](consistency-checks.md#conflicts-with-a-resolved-idea)).

## Entries

An entry is one claim. It has an identifier such as `I-3`, a one-line headline, a **provenance** saying where it came from, optional body text, and a tail of **links** and **notes**.

### Kinds

| Prefix | Kind | What it claims |
|---|---|---|
| `R` | Requirement | Something any answer has to respect, with a priority |
| `A` | Assumption | Something taken as true without evidence yet |
| `Q` | Question | Something not yet known |
| `O` | Option | A candidate answer being weighed, to a question or to the whole problem |
| `I` | Insight | Something learned, with evidence |
| `CN` | Conclusion | Something decided |
| `RK` | Risk | Something that could go wrong with the entries it threatens |
| `D` | Discarded | Something no longer held, with the reason |

Each prefix is numbered separately within an idea (`Q-1`, `Q-2`, …). A number is never handed out twice in an idea, and identifiers are never renumbered, so `CN-3 in IDEA-004` always names the same content.

### The maturity ladder

Assumptions, questions and options sit at the bottom, insights above them, conclusions at the top. An entry claims the kind it has earned, no more. A conclusion nobody confirmed is really an insight, and an insight with no evidence is an assumption or a question. Leaving an entry low costs nothing. Promoting it early costs a lot, because other entries come to rest on it.

Requirements, risks and discarded entries are not on the ladder. Requirements describe the problem, risks attach to other entries, and discarded entries are what fell off.

### Requirements and priority

Each requirement has a MoSCoW priority. With none given, it is `must`.

| Priority | Meaning |
|---|---|
| `must` | An answer that fails it is not an answer |
| `should` | Expected; failing it needs a reason |
| `could` | Wanted if it costs little |
| `won't` | Explicitly out of scope, recorded so it is not raised again |

Options and conclusions are weighed against requirements with `meets` and `fails` links. A conclusion that fails a `must` requirement is shown as a warning. It never blocks anything.

### Options

An option is a candidate answer. It stays visible whether or not it is chosen. **Choosing** an option promotes it to a conclusion. **Rejecting** one moves it to Discarded, and History keeps its trail.

### Risks

A risk `threatens` other entries, in this idea or another. Its state is `open` until a note changes it:

| State | Meaning |
|---|---|
| `open` | Not yet dealt with |
| `mitigated` | Something reduces it enough |
| `accepted` | A person decided to live with it; the note names them |
| `closed` | No longer relevant; the risk leaves the file for a History row |
| `happened` | It came about and caused another entry; the risk leaves the file for a History row pointing to that entry |

### Provenance

Every entry says where it came from, with a date:

| Kind | Meaning | Source given |
|---|---|---|
| `stated` | A person said it in the session | The person's name |
| `discovered` | Found by looking: code, a command's output, a page | The file, command or place |
| `derived` | Reasoned from other entries | The entries it came from |
| `assumed` | Taken as true for now | none |
| `imported` | Taken from another document | The document and the passage |

`stated` covers only what the person actually said. A claim made by someone speaking in a recorded meeting is `imported`, with the speaker named in the passage (`00:14:20 Priya`). In release 0.1 an imported entry could only be an insight or an assumption. From release 0.2 it can be of any kind, and every import goes through a staging file you approve (see [Importing sources](importing.md)).

## Links

A link is a typed pointer from one entry to others. Links show what rests on what.

| Link | Meaning | On |
|---|---|---|
| `rests on` | This entry is only as good as those | any entry |
| `supports` | This entry is evidence for those | any entry |
| `narrows` | This entry limits the scope of those | any entry |
| `contradicts` | This entry conflicts with those | any entry |
| `kills` | This entry rules those out, and sets them aside | any entry |
| `supersedes` | This entry replaces those (same kind), and sets them aside | any entry |
| `addresses` | This option is a candidate answer to those questions, or to the whole idea | options |
| `meets`, `fails` | This answer satisfies, or does not satisfy, those requirements | options and conclusions |
| `threatens` | This risk could harm those | risks |
| `mitigates` | This entry reduces those risks | any entry |
| `answered by` | This question was answered by that insight or conclusion | questions |
| `forked to`, `forked from` | This question became its own idea, and the reverse | questions, ideas |
| `invalidates` (0.2) | This entry shows that one, in a resolved idea, no longer holds | insights and assumptions |

Links are only ever added, never edited or removed. A link to an entry that later moved still holds: it is followed forward through History.

An entry is **standing** while it is in the file, not discarded, not **set aside** by a `kills` or `supersedes` link, and (from release 0.2) not invalidated from another idea.

## Notes

Notes are dated facts appended to an entry. For each kind of note, the latest one counts, and earlier ones stay as a record.

| Note | On | Meaning |
|---|---|---|
| `confirmed by` | conclusions | Who agreed to it, and when |
| `priority` | requirements | The priority, when it was set, and why |
| `state` | risks | The risk's state, when, why, and for `accepted` who |
| `reopened` | questions | Written by the writer when the question's answer stopped standing |
| `set aside` | any | Written by the writer when a `kills` or `supersedes` link names the entry |
| `also in` (0.2) | any | Another source says the same as this entry. Every one counts, not only the latest |
| `invalidated by` (0.2) | any | Written in a resolved idea when an entry of an active idea takes this one down |

## How entries change

Entries are never edited after they are written. They change only in these ways, each recorded:

*   **Move:** the entry is re-filed under another kind with a new number. Five operations are allowed:
    *   `promoted`: `A`→`I`, `I`→`CN`, `O`→`CN` (choosing an option).
    *   `demoted`: `CN`→`I`, `CN`→`Q`, `CN`→`O`, `I`→`Q`, `I`→`A`.
    *   `invalidated`: `R`, `A`, `I` or `CN` → `D` (it is false, or a requirement does not apply).
    *   `killed`: `Q`, `O` or `I` → `D` (not false, but not pursued; `O`→`D` is rejecting an option).
    *   `reframed`: `A`→`Q`, `Q`→`O`.
*   **Merge:** a duplicate is removed in favour of another standing entry of the same kind.
*   **Answer:** an open question moves into Resolved with an `answered by` link to an insight or conclusion. A question is never promoted: it is settled only by an answer recorded as its own entry.
*   **Prune:** an answered question is removed to save space.
*   **Confirm, prioritize, risk state:** notes recording your decisions.
*   **Close a risk:** as `closed`, or as `happened` with the entry it caused.
*   **Cite** (0.2): an `also in` note.

To drop a requirement from scope, set its priority to `won't`, which keeps it visible. A requirement can be moved only to Discarded. Risks and discarded entries never move.

### When an answer stops standing

If a question's answer stops standing (it is invalidated, killed, or demoted to a question, option or assumption), the writer **reopens** the question in the same write. A `reopened` note says what the answer is now, and the writer's result names the question so Claude tells you. A conclusion demoted to an insight still answers its question. A question that was pruned is **re-added** as a new question instead.

### History and counters

Every identifier that stops being live gets a History row: old ID, new ID, operation, date and a note. The header keeps counters the writer maintains:

*   `update_count`: reports applied.
*   `reports_since_progress`: reports since a conclusion was added or a question answered.
*   `movements`: moves recorded.

**Thrash** is a move that reverses an earlier one, such as a demotion after a promotion. It is counted and shown beside `movements`, and never triggers anything.

## An annotated example

This is the grammar's worked example: an idea after three reports. On day 1, Claude recorded a requirement, an assumption and a question. On day 2, Devon decided the job should retry, which answered the question. On day 3, Claude found that the vendor client already retries. The assumption was invalidated, and the conclusion that rested on it was demoted back to a question.

```markdown
---
id: "IDEA-001"
title: "Retry policy for batch jobs"
status: "active"
opened: "2026-12-13"
updated: "2026-12-15"
last_progress: "2026-12-14"
update_count: 3
reports_since_progress: 1
movements: 2
resolves_into: ["docs/designs/batch-retries.md"]
budget_lines: 1000
---

# IDEA-001 — Retry policy for batch jobs

Reading this file makes you current. If you cannot answer 'what is the next open question?' from this file alone, the file has failed.

## Problem

Batch jobs fail on transient vendor errors, and nobody has decided which layer should retry them.

## Requirements

**R-1 — A batch run must finish within its 30-minute window.**
`stated` · Devon · 2026-12-13

**R-2 — Retries should show in the job log.**
`stated` · Devon · 2026-12-15
*priority:* should · 2026-12-15 · Useful for support, not essential.

## Assumptions

*(none yet)*

## Open questions

**Q-1 — Which layer should retry 429 responses?**
`stated` · Devon · 2026-12-13
*answered by:* CN-1
*reopened:* 2026-12-15 · answer now Q-2

**Q-2 — Should the job retry 429 responses itself, up to three times?**
`stated` · Devon · 2026-12-14
*rests on:* A-1, R-1
*confirmed by:* Devon · 2026-12-14

### Resolved

*(none yet)*

## Options

**O-1 — Add no retry of our own; rely on the vendor client.**
`derived` · from I-1 · 2026-12-15
*addresses:* Q-1
*meets:* R-1
*fails:* R-2

## Insights

**I-1 — The vendor client already retries 429 responses three times.**
`discovered` · vendor/client.py · 2026-12-15
The retry happens inside the client library, before our code sees the error.
*narrows:* Q-2

## Conclusions

*(none yet)*

## Risks

**RK-1 — Retrying in the job on top of the client's retries could trip the vendor's rate limit.**
`derived` · from I-1 · 2026-12-15
*threatens:* Q-2

## Discarded

**D-1 — The vendor client does not retry failed calls.**
`assumed` · - · 2026-12-13
Invalidated: The client retries 429 responses three times (I-1).

## Resolution

*(none yet)*

## History

| Old | New | Operation | Date | Note |
|---|---|---|---|---|
| A-1 | D-1 | invalidated | 2026-12-15 | The client retries 429 responses three times (I-1). |
| CN-1 | Q-2 | demoted | 2026-12-15 | It rested on A-1, which no longer holds. (was: "The job retries 429 responses itself, up to three times.") |
```

How to read it:

*   **The header** says the idea is active, had three reports, and that the last made no progress (`reports_since_progress: 1`). `resolves_into` names what the thinking is for.
*   **Q-1 is open again.** It was answered by CN-1, but CN-1 is now Q-2, a question, so the writer reopened Q-1 and wrote `answer now Q-2`.
*   **Q-2 was a conclusion.** It kept its links and its `confirmed by` note when it was demoted, so the trail of who once agreed to it stays.
*   **A-1 became D-1.** Its first body line gives the reason, and History has a row for it. `Q-2` still `rests on: A-1`. That link now leads to a discarded entry, which `idea check` lists for you to look at.
*   **O-1 fails R-2**, but R-2 is only `should` and O-1 is not a conclusion, so there is no warning.
*   **What to work on next:** Q-1, with O-1 as its candidate answer and RK-1 as a reason to be wary of Q-2.

Every rule this example follows is in the grammar, [`../designs/idea-grammar.md`](../designs/idea-grammar.md), sections 3 to 9.
