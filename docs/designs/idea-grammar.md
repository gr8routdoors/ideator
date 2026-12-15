# The idea grammar

*   **Author:** Devon
*   **Status:** Draft, for Devon's review
*   **Date:** 2026-12-15
*   **Used by:** [`idea-plugin.md`](idea-plugin.md), the design of the `idea` plugin

--------------------------------------------------------------------------------

This document defines what an idea is made of and the rules for how the parts fit together. Everything else in the plugin is built on it. The writer (`bin/idea`) enforces it, `idea check` verifies it, the skill teaches it to the agent, and the fresh-reader check reviews the judgments it leaves to people. Release 1 implements all of it.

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
      │     on the ladder:  assumption · question · option · insight · conclusion
      │     beside it:      requirement · risk · discarded
      │     each entry has: provenance (where it came from), links (to other entries)
      │     and notes (dated facts about the entry, such as who confirmed it)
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

**Closing is the person's decision.** No rule over the entries decides when an idea is finished. Conclusions can exist while the problem is still open, and an insight that no conclusion used is still true. Closing records the person's one-line summary and lists what is still open: questions, risks that are not closed, and conclusions that fail a `must` requirement. Every entry stays where it is.

### 3. Entries

An entry is one claim. Each has an **identifier** (a kind prefix and a number, such as `I-3`), a one-line **headline**, a **provenance**, optional body text, optional **links** to other entries, and optional **notes**.

**Kinds.**

| Prefix | Kind | What it claims | What it needs |
|---|---|---|---|
| `R` | Requirement | Something the problem demands of an answer, with a priority (below) | A source: said by a person or found |
| `A` | Assumption | Something taken as true without evidence yet | Nothing; bottom rung |
| `Q` | Question | Something not yet known | Nothing; bottom rung |
| `O` | Option | A candidate answer being weighed, to one question or to the whole problem | Nothing; bottom rung |
| `I` | Insight | Something learned | **Evidence**: found in the repository or elsewhere, said by a person, or reasoned from entries that have evidence themselves |
| `CN` | Conclusion | Something decided | **Confirmation**: a person agreed to it, or the evidence it rests on is decisive enough that agreeing would be a formality. Who confirmed it may be recorded (below) |
| `RK` | Risk | Something that could go wrong, attached to the entries it threatens | A source, like any entry. Has a state (below) instead of a rung |
| `D` | Discarded | Something no longer held | Arrives only by a move (§5); keeps its original provenance and gains the reason it was discarded |

**The maturity ladder.** Assumptions, questions and options sit at the bottom, insights above them, conclusions at the top. An entry claims the kind it has earned, no more. An unconfirmed conclusion is an insight; an unevidenced insight is an assumption or a question. Leaving an entry on a lower rung costs nothing, and promoting it early costs a lot: other entries come to rest on it. Whether an entry has earned its kind is a **judgment**, made by the agent with the person and reviewed by the fresh-reader check. The writer does not decide it (§11).

Requirements, risks and discarded entries are not on the ladder. Requirements describe the problem; risks attach to other entries; discarded entries are what fell off.

**Requirements and priority.** A requirement describes the problem: what any answer has to respect. Its priority, in MoSCoW terms:

| Priority | Meaning |
|---|---|
| `must` | An answer that fails it is not an answer. The default when no priority is given |
| `should` | Expected; failing it needs a reason |
| `could` | Wanted if it costs little |
| `won't` | Explicitly out of scope, recorded so it is not raised again |

Options and conclusions are weighed against requirements with `meets` and `fails` links (§4). A conclusion that fails a live `must` requirement is flagged by `idea check` and listed when the idea is resolved.

**Options.** An option is a candidate answer, kept visible whether or not it is chosen. It addresses one question or the idea's problem as a whole. Choosing an option is promoting it to a conclusion. Rejecting it is killing it into `Discarded`, where History keeps its trail. Options make rejected alternatives visible, which is what architecture decisions are reviewed for.

**Risks.** A risk is something that could go wrong with the entries it `threatens`: any kind of entry, in this idea or another. It is off the ladder and is never moved; because links follow moved entries forward through History (§6), a risk stays attached to an entry as it is promoted, demoted or renumbered. Its **state** is one of:

| State | Meaning | How it is reached |
|---|---|---|
| `open` | Not yet dealt with | The start; or reopened |
| `mitigated` | Something reduces it enough. Entries that do so link to it with `mitigates` | The `mitigate` directive, with a reason |
| `accepted` | A person decided to live with it | The `accept` directive, naming the person, like `confirmed by` |
| `closed` | No longer relevant | The `close` directive: the risk leaves the file and becomes a History row (§6) |

When every entry a risk threatens has been discarded or pruned, the risk is **reported**, not closed: whether it still matters is a judgment.

**Provenance.** Every entry says where it came from, with a date:

| Kind | Meaning | Source given |
|---|---|---|
| `stated` | A person said it. This covers only what they actually said: invented detail beneath their headline is a separate `derived` entry | The person's name |
| `discovered` | Found by looking | The file, command or place |
| `derived` | Reasoned from other entries | `from` and the entries it was reasoned from |
| `assumed` | Taken as true for now | none |
| `imported` | Taken from another document | The document and passage |

A conclusion cannot be `imported`: an imported claim enters as an insight or an assumption and earns its way up.

**Notes** are dated facts about an entry, appended after its links. A newer note of the same kind replaces an older one in effect, but both stay in the file as a record.

| Note | On | Meaning |
|---|---|---|
| `confirmed by` | conclusions | Who agreed to it, and when. Optional: a conclusion `stated` by the deciding person needs none. If the conclusion is later moved, the note moves with it and records that it was once confirmed |
| `priority` | requirements | The requirement's priority, and when and why it changed. No note means `must` |
| `reopened` | questions | Written by the writer when the question's answer stopped standing (§5) |
| `mitigated`, `accepted by`, `reopened` | risks | The risk's state changes. No state note means `open` |

### 4. Links

A link is a typed pointer from one entry to others. Links make the reasoning traceable: what a conclusion rests on, what an option meets, what a risk threatens.

| Link | Meaning | Allowed on | Points to |
|---|---|---|---|
| `rests on` | This entry is only as good as those | any kind | entries, in this idea or another |
| `supports` | This entry is evidence for those | any kind | entries, in this idea or another |
| `narrows` | This entry limits the scope of those | any kind | entries, in this idea or another |
| `kills` | This entry rules those out | any kind | questions, options or insights |
| `supersedes` | This entry replaces those | any kind | entries of the same kind, in this idea |
| `contradicts` | This entry conflicts with those | any kind | entries, in this idea or another |
| `addresses` | This option is a candidate answer to those | options | questions in this idea, or this idea's own ID (the whole problem) |
| `meets` | This answer satisfies those requirements | options and conclusions | requirements, in this idea or another |
| `fails` | This answer does not satisfy those requirements | options and conclusions | requirements, in this idea or another |
| `threatens` | This risk could harm those | risks | entries, in this idea or another |
| `mitigates` | This entry reduces those risks | any kind | risks, in this idea or another |
| `answered by` | This question was answered by that entry | resolved questions only (added by *answer*) | one insight or conclusion |
| `forked to` | This question became its own idea | open questions only (added by *fork*) | one idea ID |
| `forked from` | This idea started as that question | the idea itself, under its title (added by *fork*) | one question in another idea |

Links are only ever added, never edited. "Points to" is checked when the link is written; a link to an entry that later moved still holds, followed forward through History (§6).

**Contradictions** are recorded, not resolved. A `contradicts` link is written on one side and read as holding both ways. Settling one is ordinary reasoning: a move, a new entry that supersedes one side, or a decision by the person.

**Reported by `idea check`**, as information unless marked:

*   an entry that rests on an entry now discarded;
*   each pair of live entries that contradict each other;
*   **(warning)** a live conclusion that `fails` a live `must` requirement;
*   a risk whose threatened entries have all been discarded or pruned.

A **citation** is an identifier on a link line, a note or in History. An identifier mentioned in body text is prose: it is not checked and does not count as a link.

### 5. Changes to entries

Every change to an idea is one of the operations below. Each is applied by the writer, which also updates the header and History in the same write.

| Operation | What happens | History row | Counts as a move |
|---|---|---|---|
| **add** | A new entry is filed at the end of its kind's section with the next number for its prefix. `D` entries cannot be added, only reached by a move | none | no |
| **link** | A link line is added to an existing live entry | none | no |
| **move** | The entry's content is re-filed under a new kind with the next number for that prefix (headline, provenance, body, links and notes unchanged). For a move to `D`, the reason becomes the first body line | old → new, with the operation | yes |
| **merge** | One entry is removed because it says the same as another of the same kind | removed → kept, `merged`, note keeps the removed headline | yes |
| **answer** | An open question is moved, unchanged and with its number, into `Resolved`, and gains an `answered by` link | none | no |
| **prune** | An answered question is removed to save space | removed → answering entry, `pruned`, note keeps its headline | no |
| **fork** | An open question becomes a new idea; both sides gain a fork link | none | no |
| **confirm** | A conclusion gains a `confirmed by` note | none | no |
| **prioritize** | A requirement gains a `priority` note | none | no |
| **mitigate**, **accept**, **reopen risk** | A risk gains a state note | none | no |
| **close risk** | The risk is removed | removed → `-`, `closed`, note keeps its headline and the reason | no |
| **reopen question** | A resolved question whose answer no longer stands goes back to `Open questions`, unchanged and with its number, and gains a `reopened` note. Done by the writer, never asked for (below) | none | no |

**Legal moves.** A move names one of four operations, and only these pairs are allowed:

| Operation | From → To | Meaning |
|---|---|---|
| `promoted` | `A`→`I`, `Q`→`I`, `I`→`CN`, `Q`→`CN`, `O`→`CN` | The entry earned the next rung. `O`→`CN` is choosing an option |
| `demoted` | `CN`→`I`, `CN`→`Q`, `CN`→`O`, `I`→`Q`, `I`→`A` | The entry claimed more than it had earned. `CN`→`O` puts a choice back up for weighing |
| `invalidated` | `R`, `A`, `I`, `CN` → `D` | Evidence shows it is false, or, for a requirement, that it does not apply |
| `killed` | `Q`, `O`, `I` → `D` | Ruled out: not false, but not pursued. `O`→`D` is rejecting an option |

A requirement can only be invalidated; to drop one from scope, set its priority to `won't`, which keeps it visible. A resolved question cannot be moved or forked. Risks and discarded entries cannot be moved.

**When an answer stops standing.** A question's answer *stands* while its latest `answered by` link, followed forward through History, ends at a live insight or conclusion. When a move in a report makes it end anywhere else (a question, an option, an assumption or a discarded entry), the writer reopens the question in the same write: it returns to the end of `Open questions` with its number, keeps its `answered by` line as a record, and gains `*reopened:* <date> · answer now <identifier>`. A conclusion demoted to an insight still answers the question, so nothing reopens. Reopening is not progress and does not change `last_progress`. If the question is answered again, it gains a second `answered by` line, and the latest one counts.

**Pruning.** A question in `Resolved` may be pruned only while its answer stands. A pruned question cannot be reopened, because it is no longer in the file. If an answer later stops standing and had answered a pruned question, the writer's result names that question (its headline is kept in the History note) so the agent can ask it again as a new question.

**Choosing an option** that addresses a question does not answer the question by itself; the report that promotes the option normally also answers the question with the new conclusion.

**Forking.** Only a live open question that has not been forked already can be forked. The new idea's `Problem` is the question's headline unless the person words it differently.

### 6. Identity: identifiers, History and lineage

**Numbering.** Each prefix is numbered separately within an idea (`Q-1`, `Q-2`, …; `RK-1`, …). An identifier is:

*   **allocated** if it is an entry heading anywhere in the file or appears in History's *Old* column;
*   **live** if it is an entry heading.

A new entry gets one more than the highest *allocated* number of its prefix, so a number is never handed out twice within an idea, even after the entry that held it moved, merged, was pruned or was closed. Identifiers are never renumbered, so `CN-3 in IDEA-004` names the same content for good. Only live identifiers can be the subject of an operation. Citations may name any allocated identifier.

**History.** History has one row for every identifier that stopped being live, saying where its content went: *Old*, *New*, operation, date, and a note (the reason, or for `merged`, `pruned` and `closed` the removed entry's headline too). History is never edited or reordered.

**Following forward.** To find where an identifier's content is now, follow History rows from *Old* to *New* until reaching a live identifier. For a `pruned` row, *New* is the entry that answered it. For a `closed` row, *New* is `-`: the risk is closed, and that is where following stops. Every citation resolves this way, so links never break.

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
| `record` with progress (adds a conclusion, new or by promotion, or answers a question) | today | +1 | set to 0 | today | + moves in the report |
| `record` without progress | today | +1 | +1 | unchanged | + moves in the report |
| `fork` (source idea), `prune`, `link`, `retitle`, `budget` | today | unchanged | unchanged | unchanged | unchanged |
| `open`, `fork` (new idea) | today | 0 | 0 | today | 0 |
| `resolve`, `archive`, `restore` | today | unchanged | unchanged | unchanged | unchanged |

Notes, risk state changes and reopened questions happen inside `record` and add nothing beyond what that `record` adds.

### 8. Resolution

The `Resolution` section is the idea's closing record, one line per event, oldest first:

*   **resolved**: the date and the person's summary, followed by a line for each of these that applies: questions left open (each with the idea it was forked to, if it was); risks not closed (each with its state); conclusions that fail a `must` requirement;
*   **abandoned**: the date and the reason;
*   **superseded**: the date, the replacing idea and the reason;
*   **restored**: the date.

## Part 2: The written form

### 9. The idea file

Notation: `"…"` is literal text, `[…]` is optional, `{…}` repeats zero or more times, `NL` is a line break. Lines are UTF-8. The writer separates blocks (header, title, each section heading, each entry, each table) with one blank line; blank lines elsewhere are ignored, except inside entry body text, where they are kept.

```ebnf
idea-file      = header title-line [forked-from] contract
                 problem requirements assumptions questions options insights
                 conclusions risks discarded resolution history ;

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
requirements   = "## Requirements" NL ( empty | entry-R { entry-R } ) ;
assumptions    = "## Assumptions" NL ( empty | entry-A { entry-A } ) ;
questions      = "## Open questions" NL ( empty | entry-Q { entry-Q } )
                 "### Resolved" NL ( empty | entry-Q { entry-Q } ) ;
options        = "## Options" NL ( empty | entry-O { entry-O } ) ;
insights       = "## Insights" NL ( empty | entry-I { entry-I } ) ;
conclusions    = "## Conclusions" NL ( empty | entry-CN { entry-CN } ) ;
risks          = "## Risks" NL ( empty | entry-RK { entry-RK } ) ;
discarded      = "## Discarded" NL ( empty | entry-D { entry-D } ) ;
resolution     = "## Resolution" NL ( empty | resolution-line { resolution-line } ) ;
history        = "## History" NL ( empty | history-table ) ;
empty          = "*(none yet)*" NL ;

entry-X        = heading-X NL provenance NL { body-line NL } { link-line NL } { note-line NL } ;
                 (* entry-R uses prefix R, entry-A prefix A, and so on: an entry's prefix
                    must match its section *)
heading-X      = "**" X "-" number " — " headline "**" ;
number         = digit { digit } ;                (* no leading zeros *)
headline       = one line, not ending in "**" ;

provenance     = "`stated` · " person " · " date
               | "`discovered` · " location " · " date
               | "`derived` · from " entry-ref { ", " entry-ref } " · " date
               | "`assumed` · - · " date
               | "`imported` · " document ", " passage " · " date ;

link-line      = "*" link-name ":* " refs
               | "*addresses:* " address { ", " address }
               | "*answered by:* " entry-id
               | "*forked to:* " idea-id ;
link-name      = "rests on" | "supports" | "narrows" | "kills" | "supersedes" | "contradicts"
               | "meets" | "fails" | "threatens" | "mitigates" ;
address        = entry-id | idea-id ;            (* a question here, or this idea's own ID *)

note-line      = "*confirmed by:* " person " · " date                         (* conclusions *)
               | "*priority:* " priority " · " date [ " · " reason ]          (* requirements *)
               | "*reopened:* " date " · answer now " entry-id                 (* questions *)
               | "*mitigated:* " date " · " reason                            (* risks *)
               | "*accepted by:* " person " · " date " · " reason              (* risks *)
               | "*reopened:* " date " · " reason ;                           (* risks *)
priority       = "must" | "should" | "could" | "won't" ;

refs           = entry-ref { ", " entry-ref } ;
entry-ref      = entry-id [ " in " idea-id ] ;
entry-id       = prefix "-" number ;
prefix         = "R" | "A" | "Q" | "O" | "I" | "CN" | "RK" | "D" ;
idea-id        = "IDEA-" digit digit digit { digit } ;

resolution-line = "- " date " · resolved · " summary NL
                | "- " date " · left open · " open-item { ", " open-item } NL
                | "- " date " · risks not closed · " risk-item { ", " risk-item } NL
                | "- " date " · fails a must · " entry-id " fails " entry-id { ", " entry-id " fails " entry-id } NL
                | "- " date " · abandoned · " reason NL
                | "- " date " · superseded by " idea-id " · " reason NL
                | "- " date " · restored" NL ;
open-item      = entry-id [ " (forked to " idea-id ")" ] ;
risk-item      = entry-id " (" ( "open" | "mitigated" | "accepted" ) ")" ;

history-table  = "| Old | New | Operation | Date | Note |" NL
                 "|---|---|---|---|---|" NL
                 history-row { history-row } ;
history-row    = "| " entry-id " | " ( entry-id | "-" ) " | " operation " | " date " | " note " |" NL ;
                 (* "-" only for closed *)
operation      = "promoted" | "demoted" | "invalidated" | "killed" | "merged" | "pruned" | "closed" ;

date           = digit digit digit digit "-" digit digit "-" digit digit ;   (* local time *)
```

**Escaping.** A line of body text that would otherwise read as structure (it begins with `**`, `#`, `|`, `- ` inside `Resolution`, or `*<link or note name>:*`) is written with a leading backslash: `\**R-9 — not an entry**`. The backslash is stored as written and removed when the file is read. In a History note, `|` is written `\|`. Problem text follows the same rule.

### 10. Reports

A report is what the agent sends the writer for one turn. It is made of new entries and directives, in any order, separated by blank lines.

```ebnf
report         = { new-entry | directive } ;

new-entry      = new-heading NL provenance NL { body-line NL } { new-link-line NL }
                 [ new-note-line NL ] ;
new-heading    = "**" new-prefix "-new" number " — " headline "**" ;
new-prefix     = "R" | "A" | "Q" | "O" | "I" | "CN" | "RK" ;   (* no D: discarding is a move *)
new-link-line  = link-line, where any entry-id may also be a placeholder ;
new-note-line  = "*confirmed by:* " person " · " date            (* on a new CN *)
               | "*priority:* " priority " · " date ;            (* on a new R; omit for must *)
placeholder    = new-prefix "-new" number ;                     (* I-new1, RK-new2 … *)

directive      = move | merge | answer | link | confirm | prioritize
               | mitigate | accept | reopen-risk | close-risk ;
move           = "**move " entry-id arrow move-target "** · " move-op " · " reason ;
move-target    = "A" | "Q" | "O" | "I" | "CN" | "D" ;
merge          = "**merge " entry-id arrow entry-id "** · " reason ;   (* same prefix *)
answer         = "**answer " q-id " by " ( entry-id | placeholder ) "**" ;
link           = "**link " entry-id "** · " link-name " · " refs-or-placeholders
               | "**link " o-id "** · addresses · " address { ", " address } ;
confirm        = "**confirm " cn-id "** · " person ;
prioritize     = "**prioritize " r-id "** · " priority " · " reason ;
mitigate       = "**mitigate " rk-id "** · " reason ;
accept         = "**accept " rk-id "** · " person " · " reason ;
reopen-risk    = "**reopen " rk-id "** · " reason ;
close-risk     = "**close " rk-id "** · " reason ;
move-op        = "promoted" | "demoted" | "invalidated" | "killed" ;
arrow          = " → " | " -> " ;
```

Rules:

*   Placeholders let new entries cite each other; the writer replaces each with the next allocated number of its prefix and returns the mapping. A placeholder used but not defined in the report is refused.
*   A heading with a real number is refused: a report cannot rewrite an existing entry. A correction is a new entry that `supersedes` the old one, or a move.
*   `move`, `merge`, `answer` and `close` rewrite or remove what is already in the file, so the writer accepts them only from the agent that has read the whole file (the `--reconcile` flag). Every other directive and every new entry only adds, so they are always accepted.
*   The writer dates every note a directive adds with today's date.
*   Directives name live identifiers only. Naming an identifier that is only in History is refused with a message saying where its content went.
*   Within one report, links to an entry the same report moves are rewritten to its new identifier. Links written in earlier reports are never rewritten; they resolve through History.
*   Link targets are checked against §4's "Points to" column when written; a link of the wrong shape (for example `meets` pointing at a question) is refused.

### 11. Invariants

`idea check` verifies these on every idea. The writer never produces a file that breaks one.

1.  The file matches §9: header fields present, in order, with the right value types; sections present and in order; every entry in the section of its prefix.
2.  `id` matches the file name, and `status` matches the folder: `active` and `resolved` in the ideas folder, `abandoned` and `superseded` in `.archive/`.
3.  No live identifier appears twice; no idea ID is used by two files.
4.  Every citation names an allocated identifier: in this idea, or in the named idea for `in IDEA-NNN`.
5.  Every History row's *Old* is not live; its *New* is allocated, or `-` on a `closed` row, whose *Old* is a risk.
6.  Every move row is a legal pair from §5, and `movements` equals the number of move rows.
7.  Notes and kind-specific links sit on the kinds §3 and §4 allow: `answered by` and question `reopened` notes on questions; `addresses` on options; `meets` and `fails` on options or conclusions; `threatens` and risk state notes on risks; `priority` on requirements; `confirmed by` on conclusions. A note or link carried by a move may also sit on the entry it moved to, which History shows.
8.  Every question in `Resolved` has an answer that stands; every open question with an `answered by` line also has a later `reopened` note.
9.  Every `forked to` has a matching `forked from` in the named idea, and the reverse.
10. No `CN` entry has `imported` provenance.
11. The index lists every idea with exactly the values in its header.

**Not in the grammar: judgments.** Whether an insight has enough evidence, whether a conclusion was confirmed, whether a `stated` entry says only what the person said, whether an option really meets a requirement, whether a risk is mitigated enough, whether the links make sense, and whether the file passes the re-entry test. These are written in the idea standard and reviewed by the fresh-reader check, not enforced.

## Example

An idea after three reports.

*   **Day 1:** the agent recorded a requirement, an assumption and a question.
*   **Day 2:** Devon decided the job should retry, which answered the question.
*   **Day 3:** the agent found that the vendor client already retries. The assumption was invalidated, and the conclusion that rested on it was demoted back to a question. The agent also recorded a softer requirement, the option of adding no retry of our own, and a risk.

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
*priority:* should · 2026-12-15

## Assumptions

*(none yet)*

## Open questions

**Q-2 — The job retries 429 responses itself, up to three times.**
`stated` · Devon · 2026-12-14
*rests on:* A-1, R-1
*confirmed by:* Devon · 2026-12-14

**Q-1 — Which layer should retry 429 responses?**
`stated` · Devon · 2026-12-13
*answered by:* CN-1
*reopened:* 2026-12-15 · answer now Q-2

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
Invalidated: the client retries 429 responses three times (I-1).

## Resolution

*(none yet)*

## History

| Old | New | Operation | Date | Note |
|---|---|---|---|---|
| A-1 | D-1 | invalidated | 2026-12-15 | The client retries 429 responses three times (I-1). |
| CN-1 | Q-2 | demoted | 2026-12-15 | It rested on A-1, which no longer holds. |
```

What `idea check` says about it: no failures and no warnings (O-1 fails R-2, but R-2 is only `should`, and O-1 is not a conclusion). Q-2 rests on A-1, which followed forward is D-1, a discarded entry, so it is listed for the person to look at. Q-2 keeps the `confirmed by` note it had as CN-1. The open questions are Q-2 and the reopened Q-1. O-1 is a candidate answer to Q-1, and RK-1 is a reason to be wary of Q-2.

The day-3 report that produced this:

```markdown
**I-new1 — The vendor client already retries 429 responses three times.**
`discovered` · vendor/client.py · 2026-12-15
The retry happens inside the client library, before our code sees the error.
*narrows:* CN-1

**R-new1 — Retries should show in the job log.**
`stated` · Devon · 2026-12-15
*priority:* should · 2026-12-15

**O-new1 — Add no retry of our own; rely on the vendor client.**
`derived` · from I-new1 · 2026-12-15
*addresses:* Q-1
*meets:* R-1
*fails:* R-new1

**RK-new1 — Retrying in the job on top of the client's retries could trip the vendor's rate limit.**
`derived` · from I-new1 · 2026-12-15
*threatens:* CN-1

**move A-1 → D** · invalidated · The client retries 429 responses three times (I-new1).
**move CN-1 → Q** · demoted · It rested on A-1, which no longer holds.
```

The writer assigned the placeholders (`I-new1` → `I-1`, `R-new1` → `R-2`, `O-new1` → `O-1`, `RK-new1` → `RK-1`) and applied both moves. Q-1's answer, CN-1, now led to Q-2, a question, so Q-1's answer no longer stood and the writer reopened Q-1. The `narrows` and `threatens` links were written against `CN-1`; since CN-1 moved in the same report, the stored links read `Q-2`.

## Decisions made

Devon's decisions on this grammar, 2026-12-15:

1.  Link rules stay permissive (§4); no restrictions until real use shows a need. The links added for options, requirements and risks are typed by what they mean.
2.  Conclusions may carry an optional `confirmed by` note (§3).
3.  A question whose answer falls below insight reopens on its own (§5); an answer demoted from conclusion to insight still stands.
4.  Resolved ideas stay in the ideas folder; only abandoned and superseded ideas move to `.archive/` (§2).
5.  A `contradicts` link records a conflict between entries (§4); resolving conflicts is out of scope.
6.  A demoted conclusion keeps its `confirmed by` note (§3); a resolved idea can be superseded directly (§2); a pruned question whose answer stops standing is named in the writer's result (§5).
7.  Constraints are renamed **Requirements**, with an optional MoSCoW priority; there is no separate Criterion kind (§3).
8.  **Options** are on the bottom rung and address a question or the whole idea; chosen means promoted to a conclusion, rejected means killed (§3, §5).
9.  **Risks** are off the ladder, threaten any entry, have open, mitigated, accepted and closed states, and close into History (§3).
10. The whole grammar is in release 1.
11. Prefixes: `R` requirement, `O` option, `RK` risk.
12. Choosing an option and answering the question it addresses stay separate steps (§5), normally sent in the same report.
13. A conclusion that fails a `must` requirement is a warning, never a block on resolving (§4, §8).
