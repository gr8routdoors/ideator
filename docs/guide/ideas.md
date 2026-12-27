# What's in an idea

An idea is one problem, in one file. The file must pass the **re-entry test**: someone who never saw the conversation, reading only the file, can state the problem, the current conclusions and the next open question. Every idea carries that test as a sentence under its title.

## An example

Devon is working out who should retry a vendor's "429 Too Many Requests" errors. On day 1, Claude recorded:

*   a requirement Devon stated;
*   their two questions;
*   two options;
*   an insight Claude found in the vendor's code;
*   a risk.

On day 2, Devon chose an option. This is the file after day 2:

```markdown
---
id: "IDEA-001"
title: "Retry policy for batch jobs"
status: "active"
opened: "2026-12-13"
updated: "2026-12-14"
last_progress: "2026-12-14"
update_count: 3
reports_since_progress: 1
movements: 2
resolves_into: []
budget_lines: 1000
---

# IDEA-001 — Retry policy for batch jobs

Reading this file makes you current. If you cannot answer 'what is the next open question?' from this file alone, the file has failed.

## Problem

Batch jobs fail on transient vendor errors, and nobody has decided which layer should retry them.

## Requirements

**R-1 — A batch run must finish within its 30-minute window.**
`stated` · Devon · 2026-12-13

## Assumptions

*(none yet)*

## Open questions

**Q-2 — Should a job that still fails after retries alert the on-call engineer?**
`stated` · Devon · 2026-12-13

### Resolved

**Q-1 — Which layer should retry 429 responses?**
`stated` · Devon · 2026-12-13
*answered by:* CN-1

## Options

*(none yet)*

## Insights

**I-1 — The vendor client already retries 429 responses three times.**
`discovered` · vendor/client.py · 2026-12-13
The retry happens inside the client library, before our code sees the error.
*supports:* O-2

## Conclusions

**CN-1 — Add no retry of our own; rely on the vendor client.**
`derived` · from I-1 · 2026-12-13
*addresses:* Q-1
*meets:* R-1
*confirmed by:* Devon · 2026-12-14

## Risks

**RK-1 — Retrying in the job on top of the client's retries could trip the vendor's rate limit.**
`derived` · from I-1 · 2026-12-13
*threatens:* O-1

## Flaws

*(none yet)*

### Fixed

*(none yet)*

## Discarded

**D-1 — Retry 429 responses in the job, up to three times.**
`stated` · Devon · 2026-12-13
Killed: Would retry on top of the client (RK-1).
*addresses:* Q-1
*meets:* R-1

## Sources

*(none yet)*

## Resolution

*(none yet)*

## History

| Old | New | Operation | Date | Note |
|---|---|---|---|---|
| O-2 | CN-1 | promoted | 2026-12-14 | Devon chose it: the client's retries are enough. |
| O-1 | D-1 | killed | 2026-12-14 | Would retry on top of the client (RK-1). |
```

Reading it from the top:

*   **The problem** is in Devon's words.
*   **Each entry** has an identifier (`R-1`), a one-line headline, and a line saying where it came from and when. Some have body text, then links and notes in *italics*.
*   **Q-2 is the next open question.** With the problem and CN-1, it is what makes the file pass the re-entry test.
*   **Q-1 is resolved.** CN-1 answers it.
*   **CN-1 was an option.** On day 2, Devon chose O-2. The writer promoted it to a conclusion, numbered CN-1, and added Devon's `confirmed by` note.
*   **O-1 was rejected.** It was killed into Discarded with its reason, and kept its links.
*   **History** records both changes. Because History maps O-2 to CN-1, I-1's `supports: O-2` link still works: it is read as pointing at CN-1.
*   **RK-1** threatens only an option that was dropped. `idea check`, the writer's structural check, points this out so someone can decide whether the risk still matters.
*   **Every section is always there.** *(none yet)* means it is empty now. `## Flaws` holds the problems reviewers found, and `### Fixed` those settled. `## Sources` lists the documents that imported entries came from.
*   **The header** is kept by the writer; never edit it.

Claude changes an idea by sending the writer a **report**. On day 2 it sent two. First the decision, on its own, after a full consistency check ([What waits for a check](consistency-checks.md#what-waits-for-a-check)):

```markdown
**move O-2 → CN** · promoted · Devon chose it: the client's retries are enough.
**confirm CN-1** · Devon
**answer Q-1 by CN-1**
```

Then the rejected option:

```markdown
**move O-1 → D** · killed · Would retry on top of the client (RK-1).
```

Claude decides what goes in a report. `confirm CN-1` can name the conclusion the move creates because Claude reads the file and knows the next number; the writer refuses the report if it is wrong. The writer does the rest: it numbers new entries, writes the dates, History rows and counters, and applies all of a report or none of it.

## Entries

Every entry is one claim of one kind:

| Prefix | Kind | What it claims |
|---|---|---|
| `R` | Requirement | Something any answer must respect |
| `A` | Assumption | Something taken as true without evidence yet |
| `Q` | Question | Something not yet known |
| `O` | Option | A candidate answer, still being weighed |
| `I` | Insight | Something learned, with evidence |
| `CN` | Conclusion | Something decided |
| `RK` | Risk | Something that could go wrong with the entries it threatens |
| `FL` | Flaw | A problem a reviewer found in the idea, with its type and the entries it targets ([Flaws and hostile reviews](hostile-reviews.md)) |
| `D` | Discarded | Something no longer held, with the reason |

**An entry claims only the rung it has earned.** Assumptions, questions and options sit at the bottom of a ladder, insights above them, conclusions at the top. A conclusion needs a person's agreement, or evidence so decisive that agreeing would be a formality; without that it is an insight. An insight without evidence is an assumption or a question. A question never climbs the ladder: it is settled by being answered by an insight or conclusion of its own. These are judgments, not rules the writer can enforce: a conclusion stays unconfirmed until someone [confirms it](working-with-ideas.md#your-decisions-stay-yours). Leaving an entry low costs nothing; promoting it early costs a lot, because other entries come to rest on it.

Requirements, risks, Flaws and discarded entries are off the ladder:

*   **A requirement** has a priority: `must` (the default), `should`, `could`, or `won't`, which marks something out of scope.
*   **A risk** has a state: `open`, `mitigated` or `accepted`. When it stops mattering it is closed ("close RK-1, we dropped that option"), or recorded as having happened, naming the entry it caused.
*   **A Flaw** has a type (`contradiction`, `inconsistency`, `error`, `gap` or `unsupported`) and is open until it is fixed, accepted or rejected, always with a person's reason ([Flaws and hostile reviews](hostile-reviews.md)).
*   **A discarded entry** gets there only by being moved.

Each prefix is numbered separately (`Q-1`, `Q-2`, …). Numbers are never reused or renumbered, so `CN-3 in IDEA-004` always names the same claim.

## Where each entry came from

| Provenance | Meaning |
|---|---|
| `stated` | A person said it in the session, named |
| `discovered` | Found by looking: code, a command's output, a page |
| `derived` | Reasoned from other entries, which are listed |
| `assumed` | Taken as true for now |
| `imported` | Taken from a document: the source, the passage in it, when it was read, and why the entry rests on it |
| `reviewed` | Raised by a reviewer, named; only on Flaws |

`stated` covers only what the person said. Someone speaking in a recorded meeting is `imported`, with the speaker in the passage. Imported entries arrive through an import you approve ([Importing sources](importing.md)).

### Sources and citations

Each document an idea draws on is listed once, under `## Sources`:

```text
**S-1 — Retry design review, 10 Dec**
*address:* `docs/meetings/2026-12-10-retries.md`
*type:* meeting_transcript · text/markdown

**S-2 — Client limits**
*address:* https://github.com/acme/platform/blob/release%2F2/docs/limits.md
*type:* design_doc · text/markdown
```

A **source** has a title, an address and a type. It is not a claim, so it is not an entry. Its address is a path in this repository, a link that a teammate can open, or `none` with what is known, such as `none · pasted by Sam`. In a link to a file in another repository, the branch is part of the address: a `/` in its name is written `%2F`, and `HEAD` stands for the default branch. You never write one yourself: the writer turns what you or Claude give into this form.

Entries **cite** a source. This one rests on two passages, the second in an `also in` note:

```text
**I-4 — A client makes at most three attempts.**
`imported` · S-1, 00:14:20 Priya · sha256:8888630012b156cb · 2026-12-15 · Priya sets the cap at three, and gives the vendor's throttling as the cause.
*also in:* S-2, lines 12–14 · sha256:c81f60a3972e04bd · 2026-12-15 · The page makes the same cap a rule for every client.
```

A citation gives, in order:

*   **the source and the passage:** a heading, an HTML ID, lines, a timestamp and speaker, a page or cells of a file that is not text, or `whole document`;
*   **a hash** of the passage as it was read, so that a later change to it is noticed ([When a source has changed](importing.md#when-a-source-has-changed)). A file that is not text, such as a PDF, is hashed whole;
*   **the day** it was read;
*   **the reason:** what in the passage the entry depends on. After a change, it is what lets you judge whether the entry still holds.

The same passage can be cited many times, by one entry or by several, each with its own reason.

## Links and notes

**Links** say how entries relate: an entry `rests on` another, or `supports` or `narrows` it. An option `addresses` a question, and `meets` or `fails` a requirement. A risk `threatens` an entry, and an entry `mitigates` a risk. A question is `answered by` an insight or conclusion. A Flaw `targets` the entries it is about. Release 2's `contradicts` link is retired: a contradiction is now a Flaw, and a `contradicts` link left in an older file has no effect. Two links also **set aside** what they point to, which then stops standing:

*   `kills` rules an entry out;
*   `supersedes` replaces it with a better-worded entry of the same kind.

A set-aside entry stays where it is, with a `set aside` note naming the entry that set it aside. Use a `kills` link when a named entry rules another out: the reason is that entry, and both stay in view. Use a **killed** move ([below](#how-an-idea-changes)) to drop an entry for a reason you state: it goes to Discarded with a new number and the reason.

Links are only ever added, never edited or removed.

**Notes** are dated facts appended to an entry: who confirmed a conclusion, a requirement's priority, a risk's state, a question being reopened, or another passage it rests on (`also in`).

The full tables of links and notes, with what each may point to, are in the grammar ([§3–§4](../designs/idea-grammar.md#3-entries)).

## How an idea changes

Entries are never edited. When thinking moves on, an entry is **moved** to another kind, with a new number and a History row:

*   **promoted**, when it earned a higher rung (as O-2 did);
*   **demoted**, when it claimed too much;
*   **invalidated**, when it turned out false;
*   **killed**, when it is not pursued (as O-1 was);
*   **reframed**, when it is better asked as a question or weighed as an option.

Some changes are not moves. Duplicates are **merged**, and a question is **answered** by an insight or conclusion. An entry that should never have been there, such as one from the wrong import, is **withdrawn** by a correcting import: it leaves the file, and History keeps its headline and the reason ([Taking an import back](importing.md#taking-an-import-back)).

**Nothing is silently lost.** If a question's answer stops standing (it is invalidated, killed, or demoted below an insight), the writer **reopens** the question and Claude tells you. The grammar's own example walks through this: an assumption turns out false, the conclusion that rested on it is demoted, and the question it answered reopens ([grammar, "Example"](../designs/idea-grammar.md#example)). Every legal move is listed in [grammar §5](../designs/idea-grammar.md#5-changes-to-entries).

## Statuses

An idea is **active** while it is being worked on. It is closed by being:

*   **resolved:** you confirmed the problem is answered;
*   **abandoned:** with a reason;
*   **superseded:** by another idea, which is named.

Any closed idea can be restored ([Closing an idea](working-with-ideas.md#closing-an-idea)).

**Next:** [Working with ideas](working-with-ideas.md).
