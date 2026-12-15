# The idea grammar

*   **Author:** Devon
*   **Status:** Draft, for Devon's review
*   **Date:** 2026-12-14
*   **Used by:** [`idea-plugin.md`](idea-plugin.md), the design of the `idea` plugin

--------------------------------------------------------------------------------

This document defines what an idea is made of and the rules for how the parts fit together. Everything else in the plugin is built on it. The writer (`bin/idea`) enforces it, `idea check` verifies it, the skill teaches it to the agent, and the fresh-reader check reviews the judgments it leaves to people.

The document has two halves:

*   **Part 1, the model**, says what each part means and which changes are allowed, without reference to how a file is laid out.
*   **Part 2, the written form**, says exactly how an idea file and a report are written, as a formal grammar.

Where the design document and this one disagree, this one wins, and the design document is corrected.

## Part 1: The model

### 1. The parts at a glance

```text
idea ─┬─ header ............ identity, status, dates, counters
      ├─ problem ........... what is being thought through, in the person's words
      ├─ entries ........... numbered claims, each of one kind:
      │     constraint · assumption · question · insight · conclusion · discarded
      │     each entry has: provenance (where it came from) and links (to other entries)
      ├─ resolution ........ how and when the idea was closed or restored
      └─ history ........... every identifier that stopped being used, and where its content went
```

An **idea** is one problem being thought through. It lives in one file and is read alone: the **re-entry test** says that a reader with only the file can state the problem, the current conclusions and the next open question.

### 2. Ideas

**Identity.** An idea's ID is `IDEA-` followed by a number of at least three digits (`IDEA-001`, …, `IDEA-999`, `IDEA-1000`). The ID is the idea's only name: it is cited by ID, never by path. The next idea's number is one more than the highest number among existing ideas. Ideas are never deleted, so numbers are not reused.

**Statuses.**

| Status | Meaning | Where the file is |
|---|---|---|
| `active` | Being thought through | `<ideas folder>/IDEA-NNN.md` |
| `resolved` | The person confirmed the problem is answered | `<ideas folder>/IDEA-NNN.md` |
| `abandoned` | Stopped without an answer, with a reason | `<ideas folder>/.archive/IDEA-NNN.md` |
| `superseded` | Replaced by another idea, which is named | `<ideas folder>/.archive/IDEA-NNN.md` |

Only an `active` idea can change. A closed idea (any other status) can only be restored to `active`, with one exception: a `resolved` idea can be marked `superseded` directly when newer thinking replaces it, because resolved thinking is what usually gets replaced. Resolved ideas stay beside active ones, so links to them, and to active ideas, never change path; the index records which is which. Only ideas that were given up on (`abandoned`) or replaced (`superseded`) move to `.archive/`, out of the way.

```mermaid
stateDiagram-v2
    [*] --> active: open, or fork from another idea
    active --> active: record · prune · fork (as source) · retitle · link · budget
    active --> resolved: resolve (person confirms; summary)
    active --> abandoned: archive (reason)
    active --> superseded: archive (reason, replacing idea)
    resolved --> superseded: archive (reason, replacing idea)
    resolved --> active: restore
    abandoned --> active: restore
    superseded --> active: restore
```

**Closing is the person's decision.** No rule over the entries decides when an idea is finished. Conclusions can exist while the problem is still open, and an insight that no conclusion used is still true. Closing records the person's one-line summary and lists any questions still open. Every entry stays where it is.

### 3. Entries

An entry is one claim. Each has an **identifier** (a kind prefix and a number, such as `I-3`), a one-line **headline**, a **provenance**, optional body text, and optional **links**.

**Kinds.**

| Prefix | Kind | What it claims | What it needs |
|---|---|---|---|
| `C` | Constraint | Something the answer must respect | A source: said by a person or found |
| `A` | Assumption | Something taken as true without evidence yet | Nothing; it is the bottom rung |
| `Q` | Question | Something not yet known | Nothing |
| `I` | Insight | Something learned | **Evidence**: found in the repository or elsewhere, said by a person, or reasoned from entries that have evidence themselves |
| `CN` | Conclusion | Something decided | **Confirmation**: a person agreed to it, or the evidence it rests on is decisive enough that agreeing would be a formality. Who confirmed it may be recorded with a `confirmed by` line |
| `D` | Discarded | Something no longer held | Arrives only by a move (see §5); keeps its original provenance and gains the reason it was discarded |

**The maturity ladder.** Assumptions and questions sit at the bottom, insights above them, conclusions at the top. An entry claims the kind it has earned, no more. An unconfirmed conclusion is an insight; an unevidenced insight is an assumption or a question. Leaving an entry on a lower rung costs nothing, and promoting it early costs a lot: other entries come to rest on it. Whether an entry has earned its kind is a **judgment**, made by the agent with the person and reviewed by the fresh-reader check. The writer does not decide it (see §11).

**Provenance.** Every entry says where it came from, with a date:

| Kind | Meaning | Source given |
|---|---|---|
| `stated` | A person said it. This covers only what they actually said: invented detail beneath their headline is a separate `derived` entry | The person's name |
| `discovered` | Found by looking | The file, command or place |
| `derived` | Reasoned from other entries | `from` and the entries it was reasoned from |
| `assumed` | Taken as true for now | none |
| `imported` | Taken from another document (planned for version 2) | The document and passage |

A conclusion cannot be `imported`: an imported claim enters as an insight or an assumption and earns its way up.

**Confirmation record.** A conclusion may carry one line `*confirmed by:* <person> · <date>`, written when the person agrees to it: in the report that adds or promotes it, or later with the `confirm` directive. It is optional: a conclusion whose provenance is `stated` by the deciding person needs none. Only conclusions gain this line. If a confirmed conclusion is later moved, the line moves with the rest of its content and records that it was once confirmed.

### 4. Links

A link is a typed pointer from one entry to others. Links make the reasoning traceable: what a conclusion rests on, what an insight supports, what a finding ruled out.

| Link | Meaning | Allowed on | Points to |
|---|---|---|---|
| `rests on` | This entry is only as good as those | any kind | entries, in this idea or another |
| `supports` | This entry is evidence for those | any kind | entries, in this idea or another |
| `narrows` | This entry limits the scope of those | any kind | entries, in this idea or another |
| `kills` | This entry rules those options out | any kind | questions or insights |
| `supersedes` | This entry replaces those | any kind | entries of the same kind, in this idea |
| `contradicts` | This entry conflicts with those | any kind | entries, in this idea or another |
| `answered by` | This question was answered by that entry | resolved questions only (added by *answer*) | one insight or conclusion |
| `forked to` | This question became its own idea | open questions only (added by *fork*) | one idea ID |
| `forked from` | This idea started as that question | the idea itself, under its title (added by *fork*) | one question in another idea |

Links are only ever added, never edited. A link to an entry that later moved still holds: it is followed forward through History (§6). An entry that **rests on** an entry now discarded is reported by `idea check` as information, not as a failure, because the person should look at it.

**Contradictions** are recorded, not resolved. A `contradicts` link is written on one side and read as holding both ways. `idea check` lists each pair of live entries that contradict each other, as information. Settling a contradiction is ordinary reasoning: a move, a new entry that supersedes one side, or a decision by the person.

A **citation** is an identifier on a link line or in History. An identifier mentioned in body text is prose: it is not checked and does not count as a link.

### 5. Changes to entries

Every change to an idea is one of the operations below. Each is applied by the writer, which also updates the header and History in the same write.

| Operation | What happens | History row | Counts as a move |
|---|---|---|---|
| **add** | A new entry is filed at the end of its kind's section with the next number for its prefix. `D` entries cannot be added, only reached by a move | none | no |
| **link** | A link line is added to an existing live entry | none | no |
| **move** | The entry's content is re-filed under a new kind with the next number for that prefix (headline, provenance, body and links unchanged). For a move to `D`, the reason becomes the first body line | old → new, with the operation | yes |
| **merge** | One entry is removed because it says the same as another of the same kind | removed → kept, `merged`, note keeps the removed headline | yes |
| **answer** | An open question is moved, unchanged and with its number, into `Resolved`, and gains an `answered by` link | none | no |
| **prune** | An answered question is removed to save space | removed → answering entry, `pruned`, note keeps its headline | no |
| **fork** | An open question becomes a new idea; both sides gain a fork link | none | no |
| **confirm** | A conclusion gains a `confirmed by` line | none | no |
| **reopen** | A resolved question whose answer no longer stands goes back to `Open questions`, unchanged and with its number, and gains a `reopened` line. Done by the writer, never asked for (see below) | none | no |

**Legal moves.** A move names one of four operations, and only these pairs are allowed:

| Operation | From → To | Meaning |
|---|---|---|
| `promoted` | `A`→`I`, `Q`→`I`, `I`→`CN`, `Q`→`CN` | The entry earned the next rung |
| `demoted` | `CN`→`I`, `CN`→`Q`, `I`→`Q`, `I`→`A` | The entry claimed more than it had earned |
| `invalidated` | `C`, `A`, `I`, `CN` → `D` | Evidence shows it is false |
| `killed` | `Q`, `I` → `D` | An option was ruled out: not false, but not pursued |

A constraint can only be invalidated. A resolved question cannot be moved or forked. A `D` entry cannot be moved.

**When an answer stops standing.** A question's answer *stands* while its latest `answered by` link, followed forward through History, ends at a live insight or conclusion. When a move in a report makes it end anywhere else (a question, an assumption or a discarded entry), the writer reopens the question in the same write: it returns to the end of `Open questions` with its number, keeps its `answered by` line as a record, and gains `*reopened:* <date> · answer now <identifier>`. A conclusion demoted to an insight still answers the question, so nothing reopens. Reopening is not progress and does not change `last_progress`. If the question is answered again, it gains a second `answered by` line, and the latest one counts.

**Pruning.** A question in `Resolved` may be pruned only while its answer stands. A pruned question cannot be reopened, because it is no longer in the file. If an answer later stops standing and had answered a pruned question, the writer's result names that question (its headline is kept in the History note) so the agent can ask it again as a new question.

**Forking.** Only a live open question that has not been forked already can be forked. The new idea's `Problem` is the question's headline unless the person words it differently.

### 6. Identity: identifiers, History and lineage

**Numbering.** Each prefix is numbered separately within an idea (`Q-1`, `Q-2`, …; `I-1`, …). An identifier is:

*   **allocated** if it is an entry heading anywhere in the file or appears in History's *Old* column;
*   **live** if it is an entry heading.

A new entry gets one more than the highest *allocated* number of its prefix, so a number is never handed out twice within an idea, even after the entry that held it moved, merged or was pruned. Only live identifiers can be the subject of an operation. Citations may name any allocated identifier.

**History.** History has one row for every identifier that stopped being live, saying where its content went: *Old*, *New*, operation, date, and a note (the reason, or for `merged` and `pruned` the removed entry's headline). History is never edited or reordered.

**Following forward.** To find where an identifier's content is now, follow History rows from *Old* to *New* until reaching a live identifier. For a `pruned` row, *New* is the entry that answered it. Every citation resolves this way, so links never break.

**Lineage.** An entry's lineage is the chain of History rows leading back from it. **Thrash** is a move that reverses an earlier move in the same lineage: a `demoted` or `invalidated` row after a `promoted` one, or a `promoted` row after a `demoted` one. Thrash is counted from History and shown beside the move count. No threshold triggers anything.

**Other ideas.** An entry in another idea is cited as `CN-3 in IDEA-004`. `idea check` confirms that the idea exists and the identifier is allocated there.

### 7. Header fields and counters

| Field | Meaning |
|---|---|
| `id` | The idea's ID |
| `title` | One line |
| `status` | See §2 |
| `opened` | Date opened |
| `updated` | Date of the last change |
| `last_progress` | Date a conclusion was last added (new or by promotion) or a question was last answered |
| `update_count` | Number of reports recorded |
| `reports_since_progress` | Reports recorded since `last_progress` last moved |
| `movements` | Number of History rows that are moves |
| `resolves_into` | What this thinking is for: references outside the idea, such as `SPEC-014` or `docs/designs/retry.md` |
| `budget_lines` | Size budget for the file |

A **report** is one turn's worth of changes, recorded together (§10). How each command changes the counters:

| Command | `updated` | `update_count` | `reports_since_progress` | `last_progress` | `movements` |
|---|---|---|---|---|---|
| `record` with progress (adds a conclusion or answers a question) | today | +1 | set to 0 | today | + moves in the report |
| `record` without progress | today | +1 | +1 | unchanged | + moves in the report |
| `fork` (source idea), `prune`, `link`, `retitle`, `budget` | today | unchanged | unchanged | unchanged | unchanged |
| `open`, `fork` (new idea) | today | 0 | 0 | today | 0 |
| `resolve`, `archive`, `restore` | today | unchanged | unchanged | unchanged | unchanged |

A reopen happens inside `record` and adds nothing to the counters beyond what that `record` adds.

### 8. Resolution

The `Resolution` section is the idea's closing record, one line per event, oldest first:

*   **resolved**: the date and the person's summary, then, if any questions were still open, a line listing them, each with the idea it was forked to if it was;
*   **abandoned**: the date and the reason;
*   **superseded**: the date, the replacing idea and the reason;
*   **restored**: the date.

## Part 2: The written form

### 9. The idea file

Notation: `"…"` is literal text, `[…]` is optional, `{…}` repeats zero or more times, `NL` is a line break. Lines are UTF-8. The writer separates blocks (header, title, each section heading, each entry, each table) with one blank line; blank lines elsewhere are ignored, except inside entry body text, where they are kept.

```ebnf
idea-file      = header title-line [forked-from] contract
                 problem constraints assumptions questions insights
                 conclusions discarded resolution history ;

header         = "---" NL
                 "id: " json-string NL            (* "IDEA-001" *)
                 "title: " json-string NL
                 "status: " json-string NL        (* active | resolved | abandoned | superseded *)
                 "opened: " json-date NL
                 "updated: " json-date NL
                 "last_progress: " json-date NL
                 "update_count: " integer NL
                 "reports_since_progress: " integer NL
                 "movements: " integer NL
                 "resolves_into: " json-string-array NL
                 "budget_lines: " integer NL
                 "---" NL ;
                 (* every value is JSON, which is also YAML; fields appear in exactly this order *)

title-line     = "# " idea-id " — " title NL ;
forked-from    = "*forked from:* " entry-id " in " idea-id NL ;
contract       = "Reading this file makes you current. If you cannot answer "
                 "'what is the next open question?' from this file alone, the file has failed." NL ;

problem        = "## Problem" NL text-line { text-line } ;
constraints    = "## Constraints" NL ( empty | entry-C { entry-C } ) ;
assumptions    = "## Assumptions" NL ( empty | entry-A { entry-A } ) ;
questions      = "## Open questions" NL ( empty | entry-Q { entry-Q } )
                 "### Resolved" NL ( empty | entry-Q { entry-Q } ) ;
insights       = "## Insights" NL ( empty | entry-I { entry-I } ) ;
conclusions    = "## Conclusions" NL ( empty | entry-CN { entry-CN } ) ;
discarded      = "## Discarded" NL ( empty | entry-D { entry-D } ) ;
resolution     = "## Resolution" NL ( empty | resolution-line { resolution-line } ) ;
history        = "## History" NL ( empty | history-table ) ;
empty          = "*(none yet)*" NL ;

entry-X        = heading-X NL provenance NL { body-line NL } { link-line NL | note-line NL } ;
                 (* entry-C uses prefix C, entry-A prefix A, and so on: an entry's prefix
                    must match its section *)
heading-X      = "**" X "-" number " — " headline "**" ;
number         = digit { digit } ;                (* no leading zeros *)
headline       = one line, not ending in "**" ;

provenance     = "`stated` · " person " · " date
               | "`discovered` · " location " · " date
               | "`derived` · from " entry-ref { ", " entry-ref } " · " date
               | "`assumed` · - · " date
               | "`imported` · " document ", " passage " · " date ;

link-line      = "*rests on:* " refs | "*supports:* " refs | "*narrows:* " refs
               | "*kills:* " refs | "*supersedes:* " refs | "*contradicts:* " refs
               | "*answered by:* " entry-id | "*forked to:* " idea-id ;
note-line      = "*confirmed by:* " person " · " date        (* conclusions only *)
               | "*reopened:* " date " · answer now " entry-id ;  (* questions only; written by the writer *)
refs           = entry-ref { ", " entry-ref } ;
entry-ref      = entry-id [ " in " idea-id ] ;
entry-id       = prefix "-" number ;
prefix         = "C" | "A" | "Q" | "I" | "CN" | "D" ;
idea-id        = "IDEA-" digit digit digit { digit } ;

resolution-line = "- " date " · resolved · " summary NL
                | "- " date " · left open · " open-item { ", " open-item } NL
                | "- " date " · abandoned · " reason NL
                | "- " date " · superseded by " idea-id " · " reason NL
                | "- " date " · restored" NL ;
open-item      = entry-id [ " (forked to " idea-id ")" ] ;

history-table  = "| Old | New | Operation | Date | Note |" NL
                 "|---|---|---|---|---|" NL
                 history-row { history-row } ;
history-row    = "| " entry-id " | " entry-id " | " operation " | " date " | " note " |" NL ;
operation      = "promoted" | "demoted" | "invalidated" | "killed" | "merged" | "pruned" ;

date           = digit digit digit digit "-" digit digit "-" digit digit ;   (* local time *)
```

**Escaping.** A line of body text that would otherwise read as structure (it begins with `**`, `#`, `|`, `- ` inside `Resolution`, or `*<link name>:*`) is written with a leading backslash: `\**C-9 — not an entry**`. The backslash is stored as written and removed when the file is read. In a History note, `|` is written `\|`. Problem text follows the same rule.

### 10. Reports

A report is what the agent sends the writer for one turn. It is made of new entries and directives, in any order, separated by blank lines.

```ebnf
report         = { new-entry | directive } ;

new-entry      = new-heading NL provenance NL { body-line NL } { new-link-line NL }
                 [ confirmed-line NL ] ;                     (* confirmed-line on CN only *)
confirmed-line = "*confirmed by:* " person " · " date ;
new-heading    = "**" new-prefix "-new" number " — " headline "**" ;
new-prefix     = "C" | "A" | "Q" | "I" | "CN" ;            (* no D: discarding is a move *)
new-link-line  = link-line, where any entry-id may also be a placeholder ;
placeholder    = new-prefix "-new" number ;                 (* I-new1, CN-new2 … *)

directive      = move | merge | answer | link | confirm ;
move           = "**move " entry-id arrow prefix "** · " move-op " · " reason ;
merge          = "**merge " entry-id arrow entry-id "** · " reason ;   (* same prefix *)
answer         = "**answer " q-id " by " ( entry-id | placeholder ) "**" ;
link           = "**link " entry-id "** · " link-name " · " refs-or-placeholders ;
confirm        = "**confirm " cn-id "** · " person ;          (* dated today by the writer *)
link-name      = "rests on" | "supports" | "narrows" | "kills" | "supersedes" | "contradicts" ;
move-op        = "promoted" | "demoted" | "invalidated" | "killed" ;
arrow          = " → " | " -> " ;
```

Rules:

*   Placeholders let new entries cite each other; the writer replaces each with the next allocated number of its prefix and returns the mapping. A placeholder used but not defined in the report is refused.
*   A heading with a real number is refused: a report cannot rewrite an existing entry. A correction is a new entry that `supersedes` the old one, or a move.
*   `move`, `merge` and `answer` rewrite what is already in the file, so the writer accepts them only from the agent that has read the whole file (the `--reconcile` flag). `link`, `confirm` and new entries only add, so they are always accepted.
*   Directives name live identifiers only. Naming an identifier that is only in History is refused with a message saying where its content went.

### 11. Invariants

`idea check` verifies these on every idea. The writer never produces a file that breaks one.

1.  The file matches §9: header fields present, in order, with the right value types; sections present and in order; every entry in the section of its prefix.
2.  `id` matches the file name, and `status` matches the folder: `active` and `resolved` in the ideas folder, `abandoned` and `superseded` in `.archive/`.
3.  No live identifier appears twice; no idea ID is used by two files.
4.  Every citation names an allocated identifier: in this idea, or in the named idea for `in IDEA-NNN`.
5.  Every History row's *Old* is not live; its *New* is allocated.
6.  Every move row is a legal pair from §5, and `movements` equals the number of move rows.
7.  `answered by` and `reopened` lines appear only on questions; every question in `Resolved` has an answer that stands; every open question with an `answered by` line also has a later `reopened` line. `confirmed by` appears only on conclusions, or on entries whose History shows they were conclusions.
8.  Every `forked to` has a matching `forked from` in the named idea, and the reverse.
9.  No `CN` entry has `imported` provenance.
10. The index lists every idea with exactly the values in its header.

Reported as information, not failure: entries resting on a discarded entry; pairs of live entries that contradict each other.

**Not in the grammar: judgments.** Whether an insight has enough evidence, whether a conclusion was confirmed, whether a `stated` entry says only what the person said, whether the links make sense, and whether the file passes the re-entry test. These are written in the idea standard and reviewed by the fresh-reader check, not enforced.

## Example

An idea after three reports. On day 1 the agent recorded a constraint, an assumption and a question. On day 2 Devon decided the job should retry, which answered the question. On day 3 the agent found that the vendor client already retries, so the assumption was invalidated and the conclusion that rested on it was demoted back to a question.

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

## Constraints

**C-1 — A batch run must finish within its 30-minute window.**
`stated` · Devon · 2026-12-13

## Assumptions

*(none yet)*

## Open questions

**Q-2 — The job retries 429 responses itself, up to three times.**
`stated` · Devon · 2026-12-14
*rests on:* A-1, C-1
*confirmed by:* Devon · 2026-12-14

**Q-1 — Which layer should retry 429 responses?**
`stated` · Devon · 2026-12-13
*answered by:* CN-1
*reopened:* 2026-12-15 · answer now Q-2

### Resolved

*(none yet)*

## Insights

**I-1 — The vendor client already retries 429 responses three times.**
`discovered` · vendor/client.py · 2026-12-15
The retry happens inside the client library, before our code sees the error.
*narrows:* Q-2

## Conclusions

*(none yet)*

## Discarded

**D-1 — The vendor client does not retry failed calls.**
`assumed` · - · 2026-12-13
Invalidated: the client retries 429 responses three times (I-1).

## Resolution

*(none yet)*

## History

| Old | New | Operation | Date | Note |
|---|---|---|---|---|
| A-1 | D-1 | invalidated | 2026-12-15 | The client retries 429 responses three times (I-1). |
| CN-1 | Q-2 | demoted | 2026-12-15 | It rested on A-1, which no longer holds. |
```

What `idea check` says about it: no failures. Q-2 rests on A-1, which followed forward is D-1, a discarded entry, so it is listed for the person to look at. Q-2 keeps the `confirmed by` line it had as CN-1. The open questions are Q-2 and the reopened Q-1, and I-1 suggests the answer to Q-2 is "no".

The day-3 report that produced this:

```markdown
**I-new1 — The vendor client already retries 429 responses three times.**
`discovered` · vendor/client.py · 2026-12-15
The retry happens inside the client library, before our code sees the error.
*narrows:* CN-1

**move A-1 → D** · invalidated · The client retries 429 responses three times (I-new1).
**move CN-1 → Q** · demoted · It rested on A-1, which no longer holds.
```

The writer assigned `I-new1` → `I-1` and applied both moves. Q-1's answer, CN-1, now led to Q-2, a question, so Q-1's answer no longer stood and the writer reopened Q-1. It also forwarded the `narrows` link: it was written against `CN-1`, and since CN-1 moved in the same report the stored link reads `Q-2`. Within one report, links to entries the same report moves are rewritten to the new identifiers. Links written in earlier reports are never rewritten; they resolve through History.

## Decisions made

Devon's decisions on this grammar, 2026-12-15:

1.  Link rules stay permissive (§4); no restrictions until real use shows a need.
2.  Conclusions may carry an optional `confirmed by` line (§3), in release 1.
3.  A question whose answer falls below insight reopens on its own (§5); an answer demoted from conclusion to insight still stands.
4.  Resolved ideas stay in the ideas folder; only abandoned and superseded ideas move to `.archive/` (§2).
5.  A `contradicts` link records a conflict between entries (§4); resolving conflicts is out of scope.
6.  A demoted conclusion keeps its `confirmed by` line (§3); a resolved idea can be superseded directly (§2); a pruned question whose answer stops standing is named in the writer's result (§5).
