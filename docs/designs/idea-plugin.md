# Idea: a Claude Code plugin for tracking a thought and the reasoning through it

*   **Author:** Devon
*   **Status:** Draft, reviewed (EGM stages 5–9 and one re-audit); awaiting Devon's read
*   **Date:** 2026-12-13

--------------------------------------------------------------------------------

## Overview

`idea` is a Claude Code plugin that keeps the reasoning behind a decision in a file, so a team can pick a problem back up without rediscussing it. An **idea** is one Markdown file per problem. It holds the problem statement, the constraints, the assumptions, the open questions, the insights, the conclusions, and the options that were tried and dropped. Every entry records where it came from: a person said it, it was found in the repository, it was reasoned from other entries, it was assumed, or it was imported from another document.

The test the file must pass: delete the conversation that produced it, and a person or agent reading only the idea file can state the problem, the current conclusions and the next open question.

The plugin has three parts:

*   **The writer**, `bin/idea`, a Python script that performs every change to an idea file: numbering, the header, the index and moving files. These are mechanical, so the agent does not reason about them or spend tokens on them; it spends tokens only on the content it reports.
*   **The skill**, which tells the agent how to work with ideas: when to propose one, how to write what it learned, when to move an entry, how to fork, close or check an idea.
*   **Hooks** that run at session start, on each user message and before file edits: they list open and stalled ideas, show the active idea, and refuse direct edits to idea files.

The design carries forward the "inquiry" model from TinkerBuild, a separate project of Devon's (see Additional Resources): the file shape, the entry types and the rules for when an entry may claim a type. It does not carry forward TinkerBuild's workflow, orchestrator or story process, and it has no dependency on TinkerBuild. Besides `python3` 3.9+ and `git`, its one dependency is EGM, the Elephant-Goldfish Model plugin (`google/elephant-goldfish-model`), whose fresh-context reviewer is used to check that an idea file stands on its own. This plugin builds on EGM rather than shipping a reviewer of its own.

**Words used in this document.** *Writer*: `bin/idea`. *Close*: end an idea's active life, either by *resolving* it (the person confirms the problem is answered) or *archiving* it (it was abandoned or superseded); both move the file into the `.archive/` subfolder inside the ideas folder. *History*: the table at the end of each idea that records every identifier that stopped being used, and where its content went. *Fresh-reader check*: a review of one idea file by a reviewer that has seen nothing else.

## The Problem

Design reasoning lives in conversations, and conversations disappear. When someone later asks why a choice was made, the team either cannot answer or reconstructs the argument from scratch, sometimes re-proposing an option that was already rejected. Inside a single long session the same loss happens faster: when Claude Code compacts a conversation it keeps recent text and drops the reasoning behind it.

TinkerBuild kept "inquiry" files by hand on four problems. On those four problems the files caught a missing declaration in a workflow definition, a dropped retry policy, two conclusions that did not hold, and an entry-number collision. The same four problems also showed what fails when the files are kept by hand:

*   **The registry drifted.** The list of inquiries was meant to be generated from the files but was edited by hand; three of its four rows disagreed with the files they described, two of them by about a week.
*   **Counters came from memory.** How many times a file was updated, when it last made progress, and how often an entry moved were typed by the agent from memory, with no check against the file.
*   **Numbers collided.** Two separate failures: four agents writing one file at once produced eleven entries with clashing numbers; and, separately, the number counter and the integrity check disagreed about which numbers were already used, so a number was handed out a second time.
*   **Nobody else could use it.** There was no command to start one, no shape to fill in, and nothing outside TinkerBuild that would suggest it.

The proposed solution keeps the file and moves every mechanical part of it into code. The agent's judgment is spent only on judgment: what an entry says, what type it has earned, and whether an idea is finished.

## Goals

Terms used here are defined in the Technical Plan.

*   **Re-entry from the file alone.** A reviewer given only an idea file and the idea standard can state the problem, the current conclusions and the next open question. Checked by the fresh-reader check.
*   **Writes go through the writer, and anything else is detected.** Claude's file-editing tools are refused on files in the ideas folder. Every change made by the writer updates the header in the same write. A change made by any other means (for example a shell command) is reported at the next session start and by `idea check`.
*   **No number is handed out twice within one checkout,** and every citation still resolves after an entry is moved, merged or pruned. An idea is worked through one agent session at a time, so v1 does not design for two branches changing one idea; if that happens, `idea check` reports the duplicate numbers.
*   **The index matches the files.** After every writer operation, `index.yml` equals a fresh rebuild from the idea files; `idea check` fails when it does not.
*   **The whole life of an idea is supported without editing the file by hand:** open, record, move, fork, prune, close, restore, select, list and check.
*   **No answer is lost.** An answered question can be pruned only when the entry that answered it still stands.
*   **Closing is the person's decision.** Conclusions can exist while the problem is not finished, so no rule decides when an idea is done. The writer closes an idea only when told to, records the person's summary, and lists any questions still open so the person closes knowingly. Insights are never forced into a final state; an insight no conclusion used is still true and stays.
*   **Session start lists what matters.** Active ideas are offered for selection; stalled ideas are listed with the reasons they tripped; files changed outside the writer are reported. The session-start context stays under 2,000 characters.
*   **The active idea is shown on each message** by a notice the writer produces, which adds nothing to the model's context.
*   **Configuration lives in Claude Code plugin settings:** the ideas folder, how eagerly ideas are opened, whether the agent reports what moved, and the size budget.
*   **Missing Python is reported once.** Without `python3` 3.9 or later, the user sees one message at session start saying the plugin is inactive, and no hook prints errors.

## Non-Goals

*   **Importing existing documents into an idea.** Planned for version 2.
*   **Routing conclusions into other documents.** The `Conclusions` section is the output; other tools may read it.
*   **Any TinkerBuild process:** workflows, orchestrator, spec index, stories or acceptance criteria.
*   **Enforcing the rules for entry types in code.** Whether an insight has enough evidence or a conclusion was confirmed stays a judgment, written in the idea standard and checked by the fresh-reader check.
*   **A threshold for "this entry moves too often."** Moves are counted and shown; no number triggers anything until real use shows what a bad number looks like.
*   **Blocking shell commands that write idea files.** They are detected afterwards (see Goals).
*   **A configuration file committed to the repository.** Settings are per user for now; revisit when ideas may be stored outside a repository.
*   **Concurrent work on one idea across branches or people.** An idea is worked through one agent session at a time, and the repository is only the first place ideas are stored (later releases may use others). Duplicate numbers after a merge are detected, not repaired.
*   **Detecting a second ideas folder.** Teams leave the default or agree on one; code review catches strays.
*   **A reviewer of this plugin's own.** EGM's reviewer is used; a reviewer of our own is deferred to a later release (Devon suggested release 3).
*   **Windows.** v1 supports macOS and Linux.

## Open Questions

*   **Platform behaviour to confirm in Phase 0** (see the Detailed Implementation Plan): whether this plugin's skill can start EGM's reviewer and pass it a file from this plugin's folder; how Claude Code shows a hook's `systemMessage`; whether installing this plugin also installs EGM from its own marketplace. Claude Code's plugin documentation says a plugin may declare dependencies on other plugins, including from another marketplace when the marketplace allows it, and that they are installed automatically; Phase 0 confirms this in practice.
*   **Idea-specific reviewers on EGM (direction, not v1 scope).** Devon would rather build on EGM, for example a reviewer persona or standard made for idea files, than build reviewers of our own. v1 already passes this plugin's idea standard to EGM's comprehension reviewer, which is the smallest form of this. A dedicated idea reviewer for EGM is listed under Future Improvements, proposed for the release after v1.

## Critical User Journeys (CUJs)

### CUJ 1: Capture the reasoning on a hard problem

*   **Given**: the plugin is enabled with `creation: suggest`, and no idea covers the problem Devon starts discussing.
*   **When**: the discussion turns up a constraint, two options and an open question; the agent proposes opening an idea; Devon says yes; the agent opens it and records what was found.
*   **Then**: `.ideas/IDEA-001.md` exists with the fixed skeleton; the constraint, the options (as insights or open questions) and the question are filed under their sections, each numbered and tagged with where it came from; the header shows `update_count: 1`; `.ideas/index.yml` lists IDEA-001 as `active`; IDEA-001 is selected; Devon sees "Active idea: IDEA-001 — <title>" on his next message.

### CUJ 2: Pick the work back up in a new session

*   **Given**: IDEA-001 and IDEA-002 are active; IDEA-003 has had four reports since its last progress.
*   **When**: Devon starts a new Claude Code session in the repository.
*   **Then**: the agent offers IDEA-001, IDEA-002 and IDEA-003 to continue, and lists IDEA-003 as stalled because its questions are frozen. Once Devon picks IDEA-001, the agent reads only that file and states the next open question without the earlier conversation.

### CUJ 3: Change your mind without losing the trail

*   **Given**: IDEA-001 has conclusion CN-4 resting on assumption A-2.
*   **When**: A-2 turns out false; the agent records invalidating A-2 and demoting CN-4 back to an open question.
*   **Then**: A-2's text is now D-3 under `Discarded`; CN-4's text is now Q-9 under `Open questions`, still showing `*rests on:* A-2`; the History table has two rows forwarding A-2 to D-3 and CN-4 to Q-9; `movements` went up by two; `idea check` passes and lists Q-9 as resting on a discarded entry (a report, not a failure).

### CUJ 4: Close an idea and find its reasoning later

*   **Given**: IDEA-001 has conclusions, one open question that deserves its own problem, and an insight that no conclusion used.
*   **When**: Devon forks the open question into a new idea, tells the agent the problem is answered, and agrees the one-line summary it proposes; the agent resolves IDEA-001.
*   **Then**: IDEA-002 exists with the line `*forked from:* Q-7 in IDEA-001` under its title; IDEA-001's `Resolution` section holds the date, the summary and the list of questions left open (Q-7, forked to IDEA-002); the unused insight is still in `Insights`; IDEA-001 has `status: resolved` and sits at `.ideas/.archive/IDEA-001.md`; the index still lists it with its title and status.

## Technical Plan (Architecture)

### Shape of the plugin

This repository is both the plugin's source and its marketplace.

```text
ideator/                                  repository root and marketplace
├── .claude-plugin/marketplace.json       lists the plugin and the EGM dependency
├── plugins/idea/                         the plugin as installed
│   ├── .claude-plugin/plugin.json        manifest: settings, dependency on EGM
│   ├── bin/idea                          the writer (Python 3.9+, standard library)
│   ├── lib/idea/                         the writer's modules
│   ├── hooks/hooks.json                  SessionStart, UserPromptSubmit, PreToolUse
│   ├── hooks/run.sh                      checks for python3, then calls bin/idea
│   ├── skills/idea/SKILL.md              how the agent uses ideas
│   ├── standards/idea-standard.md        entry rules and the reviewer's checklist
│   └── templates/idea.md                 skeleton of a new idea
└── tests/                                tests (not shipped in the plugin)
```

The split: anything mechanical is done by the writer, and anything that needs judgment is done by the agent following the skill.

```text
 person ⇄ agent ──(skill)──► bin/idea ──writes──► .ideas/IDEA-NNN.md, .ideas/index.yml
                                     └──writes──► plugin data folder (digests, active idea)
 hooks ────────────────────► bin/idea ──reads──► idea files, index, plugin data folder
```

### What is shared and what is local

| Data | Where | Shared through git? |
|---|---|---|
| Idea files | `<ideas folder>/IDEA-NNN.md`, closed ones in `<ideas folder>/.archive/` | yes |
| Index | `<ideas folder>/index.yml`, rebuilt from the idea headers only | yes |
| Ignore file | `<ideas folder>/.gitignore`, containing `.lock` | yes |
| Write lock | `<ideas folder>/.lock` | no (ignored) |
| Digests of files as the writer last wrote them | plugin data folder, `digests.json` | no (per user) |
| Active idea | plugin data folder, `active.json` | no (per user) |
| Settings | Claude Code plugin settings | no (per user) |

Nothing in a committed file depends on one checkout or one user, so a merge of `index.yml` is always repaired by rebuilding it. The plugin data folder is `${CLAUDE_PLUGIN_DATA}`, which Claude Code keeps per user across plugin updates and deletes when the plugin is uninstalled.

### The idea file

An idea is `<ideas folder>/IDEA-NNN.md`; a closed idea is `<ideas folder>/.archive/IDEA-NNN.md`. `NNN` is at least three digits, zero-padded (`IDEA-001` … `IDEA-999`, then `IDEA-1000`). Ideas are cited by ID, never by path; the writer finds the file by trying both locations.

**Header.** Front matter between `---` lines, one field per line in this order, each value written as JSON (which is also valid YAML, so no YAML parser is needed):

| Field | Meaning | Written by |
|---|---|---|
| `id` | `"IDEA-NNN"` | `open`, `fork` |
| `title` | one line | `open`, `fork`, `retitle` |
| `status` | `"active"`, `"resolved"`, `"abandoned"` or `"superseded"` | `open`, `resolve`, `archive`, `restore` |
| `opened` | date opened, `"YYYY-MM-DD"` in local time | `open`, `fork` |
| `updated` | date of the last writer change | every writing command |
| `last_progress` | date a conclusion was added or a question answered; equals `opened` at first | `record` |
| `update_count` | number of reports recorded | `record` |
| `reports_since_progress` | reports recorded since `last_progress` last moved | `record` |
| `movements` | number of History rows that are moves (see History) | `record` |
| `resolves_into` | what this thinking is for: references outside the idea such as `"SPEC-014"` or `"docs/designs/retry.md"`; may be `[]` | `open`, `link` |
| `budget_lines` | size budget for this file | `open`, `fork`, `budget` |

Example:

```markdown
---
id: "IDEA-001"
title: "Retry policy for batch jobs"
status: "active"
opened: "2026-12-13"
updated: "2026-12-13"
last_progress: "2026-12-13"
update_count: 1
reports_since_progress: 0
movements: 0
resolves_into: []
budget_lines: 1000
---
```

`reports_since_progress` is one field beyond the ten TinkerBuild's ADR-011 fixed; it lets the "questions frozen" signal count reports instead of comparing dates.

**Body.** The first line after the header is `# IDEA-NNN — <title>`, then a line `*forked from:* Q-n in IDEA-MMM` if the idea was forked, then the re-entry contract ("Reading this file makes you current. If you cannot answer 'what is the next open question?' from this file alone, the file has failed."). Then these sections, as level-2 headings, in this order: `Problem`, `Constraints`, `Assumptions`, `Open questions` (containing a level-3 `Resolved` subsection at its end), `Insights`, `Conclusions`, `Discarded`, `Resolution`, `History`. The `Problem` section holds the person's statement of the problem as plain text, written by `open --problem` and replaced by `retitle --problem`. An empty section (and an empty `Resolved` subsection) holds the single line `*(none yet)*`, which the writer removes when it files the first entry there and restores when the last entry leaves.

**Entries.** An entry is a block that starts with a heading line matching exactly

```text
^\*\*(C|A|Q|I|CN|D)-([0-9]+) — (.+?)\*\*$
```

followed by a provenance line, an optional body, and optional link lines, and ends at the next entry heading or section heading.

```markdown
**I-3 — The vendor API already retries 429 responses three times.**
`discovered` · docs/vendor/api.md · 2026-12-13
The retry happens inside the client library, before our code sees the error.
*rests on:* A-1
*supports:* Q-2
```

*   **Prefixes:** `C` constraint, `A` assumption, `Q` open question, `I` insight, `CN` conclusion, `D` discarded.
*   **Provenance line:** `` `<kind>` · <source> · <date> ``. `<kind>` is one of `stated` (source: the person's name), `discovered` (source: the file or command), `derived` (source: `from` and the entries it was reasoned from), `assumed` (source: `-`), `imported` (source: the document and passage).
*   **Link lines:** `*rests on:*` (depends on), `*supports:*` (adds evidence for), `*narrows:*` (limits the scope of), `*kills:*` (rules out), `*supersedes:*` (replaces), `*answered by:*` (on a resolved question), `*forked to:*` (on a question forked into a new idea), `*forked from:*` (under a forked idea's title). Each is followed by a comma-separated list of identifiers.
*   **Citations** are only the identifiers on link lines and in History. An identifier in body prose is text, not a citation, and is never checked. An identifier in another idea is written `CN-3 in IDEA-004`.
*   **Escaping.** A body line that should be read as text but begins with `**`, `#`, `|` or `*<link name>:*` is written with a leading backslash (`\**C-9 — …**`). The agent writes the backslash in its report; the writer stores the line unchanged; the parser removes the backslash when reading. In a History note, `|` is written `\|`.

**Answered questions.** Answering a question moves its whole entry, unchanged, from `Open questions` into the `Resolved` subsection and adds an `*answered by:*` line. It keeps its number. A resolved question cannot be moved or forked.

**History.** The last section is one table recording every time an identifier stopped being used:

```markdown
| Old | New | Operation | Date | Note |
|---|---|---|---|---|
| A-2 | D-3 | invalidated | 2026-12-13 | The vendor API does retry on 429. |
| CN-4 | Q-9 | demoted | 2026-12-13 | It rests on A-2, which no longer holds. |
| I-6 | I-3 | merged | 2026-12-13 | "Vendor retries 429s" — same finding as I-3. |
| Q-2 | I-3 | pruned | 2026-12-13 | "Does the vendor retry 429s?" — answered by I-3. |
```

Operations: `promoted`, `demoted`, `invalidated`, `killed` and `merged` are **moves** and are counted in `movements`; `pruned` is not. For `merged` and `pruned` the note keeps the removed entry's headline.

**Allocated and live.** An identifier is *allocated* if it is an entry heading anywhere in the file or appears in History's `Old` column. An identifier is *live* if it is an entry heading. Numbering uses allocated: the next number of a prefix is one more than the highest allocated number of that prefix. Directives may only name live identifiers; a directive naming an identifier that is only in History is refused with a message naming where it went. Both rules are one function each in the writer, used by numbering, directives and `idea check` alike.

**Thrash.** A move is *thrash* when it reverses an earlier move of the same entry: a `demoted` or `invalidated` row whose entry's lineage (the chain of History rows leading back from its old identifier) contains a `promoted` row, or a `promoted` row whose lineage contains a `demoted` row. Thrash is counted from History on demand, nothing extra is stored, and the count is shown beside `movements` by `status` and in the session-start context. TinkerBuild's `resolve` relation is called `answered by` here, because "resolve" now names closing an idea.

### The writer: `bin/idea`

`bin/idea` is a Python 3.9+ program using only the standard library. Every subcommand:

1.  takes the lock on `<ideas folder>/.lock` (for writing commands);
2.  reads the files it needs and checks the request against the rules below;
3.  writes each changed file to a temporary name and renames it into place, rebuilds the index the same way, and updates the user's digests;
4.  prints one JSON object on stdout: `{"ok": true, ...}` with the results, or `{"ok": false, "error": "...", "hint": "..."}` with exit code 1. A usage error (unknown subcommand or bad arguments) exits 2 with argparse's message on stderr. Nothing is written when a check fails.

Three global options come before the subcommand: `--dir <ideas folder>` (absolute), `--state <plugin data folder>` (absolute) and `--default-budget N` (used by `open` and `fork` when `--budget` is not given). The session-start hook gives the agent the exact command prefix with all three filled in (see Hooks), so the agent never needs to know where the settings live. The repository root is the git top level of the current directory (`git rev-parse --show-toplevel`), or the current directory if it is not in a repository; a relative `--dir` is taken relative to it. Outside a git repository the `HEAD` comparison and the "nothing landed" signal are skipped.

| Subcommand | Arguments | Result |
|---|---|---|
| `open` | `--title T --problem TEXT` `[--resolves-into R]…` `[--budget N]` | New idea; result has `id`. The writer selects it. |
| `record` | `IDEA-NNN` `[--reconcile]`, report on stdin | Result has `assigned` (placeholder → number), `warnings`. |
| `fork` | `IDEA-NNN --from Q-n --title T [--problem TEXT] [--budget N]`, or `--repair IDEA-MMM` | New idea forked from a question; result has `id`. `--repair` adds a missing back link. |
| `link` | `IDEA-NNN (--add R \| --drop R)` | Updates `resolves_into`. Dropping an absent value is refused. |
| `retitle` | `IDEA-NNN [--title T] [--problem TEXT]` | Updates the title (header and `#` line) and/or replaces the `Problem` text. |
| `budget` | `IDEA-NNN --lines N` | Updates `budget_lines`; N ≥ 100. |
| `prune` | `IDEA-NNN --entries Q-a,Q-b` | Removes answered questions into History. |
| `resolve` | `IDEA-NNN --summary TEXT` | Closes as `resolved`; result lists questions left open. |
| `archive` | `IDEA-NNN --status abandoned --reason TEXT` or `--status superseded --by IDEA-MMM --reason TEXT` | Closes without resolving. `--by` must name an existing idea. |
| `restore` | `IDEA-NNN` | Back to `active`; moves the file out of `.archive/`. |
| `select` | `IDEA-NNN` or `--none` | Sets the active idea for this repository. Refused unless the idea is active. |
| `status` | (none) | Active ideas, stalled ranking, outside changes. Writes nothing. |
| `check` | `[IDEA-NNN]` | Integrity problems; exit 1 if any. Writes nothing. |
| `reindex` | (none) | Rebuilds `index.yml`. |
| `hook` | `session-start` \| `prompt` \| `pre-tool` | Hook entry points; read hook JSON on stdin. |

On a closed idea, every writing command except `restore` is refused.

**Recording a report.** The agent writes what it learned in the entry format above, using placeholders `<prefix>-new<k>` (for example `I-new1`) for new entries so they can cite each other. In a report, a new entry's heading matches

```text
^\*\*(C|A|Q|I|CN)-new([0-9]+) — (.+?)\*\*$
```

and a heading with a real number is refused: a report cannot rewrite an existing entry. A correction is a new entry that `*supersedes:*` the old one, or a move. A report may also contain directives, one per line, matching:

```text
^\*\*move (C|A|Q|I|CN)-([0-9]+) → (A|Q|I|CN|D)\*\* · (promoted|demoted|invalidated|killed) · (.+)$
^\*\*merge (C|A|Q|I|CN)-([0-9]+) → \1-([0-9]+)\*\* · (.+)$
^\*\*answer Q-([0-9]+) by (I|CN)-([0-9]+|new[0-9]+)\*\*$
^\*\*link (C|A|Q|I|CN)-([0-9]+)\*\* · (rests on|supports|narrows|kills|supersedes) · (.+)$
```

The `link` directive adds a link line to an existing entry (the last group is a comma-separated list of identifiers); it only adds, so it is allowed without `--reconcile`.

`->` is accepted in place of `→`. `record`:

*   replaces each placeholder with the next allocated number of its prefix and files each entry at the end of its section;
*   refuses `move`, `merge` and `answer` directives unless `--reconcile` is given;
*   applies each directive: a move rewrites the entry under the target section with the next number of the target prefix and adds a History row; a merge removes the source entry and adds a History row; an answer moves the question into `Resolved` and adds `*answered by:*`;
*   updates the header in the same write: `updated`; `update_count` + 1; if the report adds a `CN` entry (new or by promotion) or answers a question, `last_progress` = today and `reports_since_progress` = 0, otherwise `reports_since_progress` + 1; `movements` + the number of move rows added;
*   prints the budget warning when the file exceeds `budget_lines`, listing prunable questions or, if there are none, suggesting a fork or closing.

**Legal moves.**

| Operation | From → To | Meaning |
|---|---|---|
| `promoted` | `A`→`I`, `Q`→`I`, `I`→`CN`, `Q`→`CN` | The entry earned the next rung (an insight needs evidence; a conclusion needs a person's confirmation). |
| `demoted` | `CN`→`I`, `CN`→`Q`, `I`→`Q`, `I`→`A` | The entry claimed more than it had earned. |
| `invalidated` | `A`, `I`, `CN` → `D` | Evidence shows it is false. |
| `killed` | `Q`, `I` → `D` | An option was ruled out; not false, but not pursued. |

A constraint can only be invalidated. Any other pair, or an operation that does not match the direction, is refused. A `D` entry keeps the moved entry's provenance line and gains the directive's reason as its first body line. Merges are only between entries of the same prefix. `record` also refuses: an `imported` provenance on a `CN` entry; a link line citing an identifier that is not allocated; a placeholder used but not defined in the report.

**`--reconcile`** is a guard against accidents, not a security boundary: the skill passes it only when the agent that has read the whole file is reporting, so a subagent's report piped through without it cannot rewrite entries.

**Forking.** `fork IDEA-NNN --from Q-n` requires Q-n to be a live open question without a `*forked to:*` line (a question is forked once). It opens a new idea with the line `*forked from:* Q-n in IDEA-NNN` under its title and, unless `--problem` is given, the question's headline as its `Problem`, then adds `*forked to:* IDEA-MMM` to Q-n. `fork`, `prune`, `link`, `retitle` and `budget` change `updated` but not `update_count`, which counts reports only. The new file is written first and the source second; if the second write fails, the new idea exists without the back link, and `idea check` reports "IDEA-MMM forked from Q-n in IDEA-NNN, link missing", which `fork --repair IDEA-MMM` fixes.

**Pruning.** `prune` accepts only questions in `Resolved` whose `*answered by:*` entry, followed forward through History (for example I-3 promoted to CN-5), ends at a live entry not under `Discarded`. Each pruned question is removed and becomes a `pruned` History row whose note keeps its headline. Anything else is refused.

**Closing.** Whether an idea is finished is the person's call: conclusions can exist while the original problem is not answered, and an insight no conclusion used is still true. So `resolve` checks nothing about the entries. The skill has the agent ask the person to confirm the idea is finished and agree a one-line summary, then run `resolve IDEA-NNN --summary TEXT`. The writer writes into `Resolution` the date, the summary, and a list of questions still open (each with `forked to IDEA-MMM` where it has that link), sets `status` to `resolved`, moves the file to `.archive/` and rebuilds the index. Every entry stays where it is.

`archive` writes `<status> · <date> · <reason>` (and `by IDEA-MMM` for superseded) into `Resolution` and moves the file. `restore` appends `restored · <date>` to `Resolution`, sets `active` and moves the file back.

```mermaid
stateDiagram-v2
    [*] --> active: open / fork
    active --> active: record · prune · link · retitle · budget · fork (as source)
    active --> resolved: resolve
    active --> abandoned: archive
    active --> superseded: archive --by
    resolved --> active: restore
    abandoned --> active: restore
    superseded --> active: restore
```

### The index

`index.yml` is rebuilt from the idea headers after every writing command. One line per idea, each a JSON object (valid YAML), ordered by number:

```yaml
# Generated by bin/idea from the idea headers. Do not edit; run `idea reindex`.
IDEA-001: {"title": "Retry policy for batch jobs", "status": "resolved", "opened": "2026-12-13", "updated": "2026-12-20", "last_progress": "2026-12-20", "resolves_into": [], "archived": true}
IDEA-002: {"title": "Idempotency keys for batch jobs", "status": "active", "opened": "2026-12-20", "updated": "2026-12-20", "last_progress": "2026-12-20", "resolves_into": [], "archived": false}
```

It holds nothing that is not in the headers, so it is identical in every checkout that has the same idea files. The next idea number is one more than the highest number among idea files in both folders. Ideas are never deleted, only closed, so a number is not reused; deleting an idea file by hand is reported by `idea check` when the committed index still lists it.

### Changes made outside the writer

After each write, the writer stores the file's SHA-256 hash in `digests.json` in the plugin data folder. `idea check` and the session-start hook compare each idea file's current content with:

*   the stored hash (the user's own last write), and
*   the version committed at `HEAD` (`git rev-parse HEAD:<path>` against `git hash-object <path>`).

A file matching either is fine; this covers teammates' changes arriving by `git pull` or merge. A file matching neither was changed outside the writer and is reported. `idea check` also validates every file's structure, so a malformed outside change is reported even when hashes cannot be compared.

### Branches

Numbers are allocated within one checkout. An idea is worked through one agent session at a time, so v1 does not design for two branches changing one idea. If it happens anyway, `idea check` reports two idea files claiming one ID, or one identifier with two entry headings in a file; the person fixes the file by hand (the edit guard is bypassed by a shell edit, which is then reported as an outside change until the next writer call). Automatic renumbering is a future improvement.

### Integrity check

`idea check` reports, per idea: a header field missing, unknown, out of order or with a wrong value type; `id` not matching the filename; `status` not matching the folder; a section missing or out of order; a duplicate live identifier; a citation to an identifier that is not allocated; `movements` not equal to the number of move rows in History; a forked question without its back link or the reverse; a file changed outside the writer; and, across ideas, a duplicate idea ID, an index that differs from a rebuild, and an idea listed in the index with no file. It also lists, as information rather than failure, entries whose `*rests on:*` names an entry now under `Discarded` (following History forwards).

### Hooks

`hooks/hooks.json` registers three hooks; each runs `"${CLAUDE_PLUGIN_ROOT}/hooks/run.sh" <name>`. `run.sh` checks `command -v python3` and `python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))'`. If either fails, the `session-start` hook prints `{"systemMessage": "idea plugin inactive: python3 3.9 or later not found"}` and every hook exits 0 with no other output. Otherwise it runs `python3 "${CLAUDE_PLUGIN_ROOT}/bin/idea" hook <name>` with stdin passed through.

Hooks read the repository root from the git top level of the hook input's `cwd`, the ideas folder from `CLAUDE_PLUGIN_OPTION_IDEAS_DIR`, other settings from `CLAUDE_PLUGIN_OPTION_CREATION`, `CLAUDE_PLUGIN_OPTION_SUMMARIES` and `CLAUDE_PLUGIN_OPTION_BUDGET_LINES`, and the data folder from `CLAUDE_PLUGIN_DATA`. The writer uses the same root rule, so the hooks and the writer always agree on which folder is the ideas folder. Paths are compared after resolving symbolic links and `..`.

*   **SessionStart** (matcher `startup|resume|clear|compact`). Output:

    ```json
    {"systemMessage": "idea: 2 active, 1 stalled, 0 changed outside the writer",
     "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "<context>"}}
    ```

    The context gives: the command prefix to use (`python3 <plugin root>/bin/idea --dir <ideas folder> --state <data folder> --default-budget <budget_lines>`, with absolute paths); the `creation` and `summaries` settings; the selected idea, if any, with its path; up to 10 active ideas with title, last progress and number of open questions; up to 5 stalled ideas with the signals they tripped; and any files changed outside the writer. On `compact` this re-tells the agent which idea it is working in after Claude Code compacts the conversation. When the ideas folder does not exist, the context holds only the prefix, the settings and "no ideas yet", and there is no `systemMessage`.
*   **UserPromptSubmit.** If an idea is selected for this repository: `{"systemMessage": "Active idea: IDEA-003 — Retry policy for batch jobs"}`. Otherwise no output. It adds nothing to the model's context. If Phase 0 shows Claude Code does not display this notice, or displays it as an error, the fallback is `{"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": "Begin your reply with: Active idea: IDEA-003 — Retry policy for batch jobs"}}`, which costs about 20 tokens per message.
*   **PreToolUse** (matcher `Edit|Write|MultiEdit|NotebookEdit`). If `tool_input.file_path` (or `notebook_path`) resolves inside the ideas folder:

    ```json
    {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
     "permissionDecisionReason": "Idea files are written only by the idea writer. Use `idea record` (or another idea subcommand) instead."}}
    ```

    Otherwise no output.

If a hook hits an unexpected error, it exits 0 so the user's session continues. The `pre-tool` hook then also prints `{"systemMessage": "idea: edit guard failed; this edit was not checked"}`, so a failed guard is visible rather than silent.

**Stalled ranking.** Computed from headers and one `git grep`:

1.  **Nothing landed.** Applies once `update_count` ≥ 3. No tracked file outside the ideas folder mentions the idea's ID, and no `resolves_into` value that is a path (contains `/` or ends in `.md`) exists. Values that are not paths, such as `"SPEC-014"`, are not checked. IDs are found with one `git grep -h -o -E 'IDEA-[0-9]{3,}' -- . ':(exclude)<ideas folder>'`.
2.  **Seed never grown.** `update_count` is 0 and `opened` is before today.
3.  **Questions frozen.** `reports_since_progress` ≥ 3: three reports in a row added no conclusion and answered no question.

Ideas are ranked by the number of signals tripped, then by `reports_since_progress`. The age of an idea never counts. `movements` is shown beside each but does not rank.

### Settings

Declared under `userConfig` in `plugin.json`. Claude Code asks for unset values when the plugin is enabled; they can be changed with `/config` or `/plugin configure`. They are per user.

| Key | Type | Default | Effect |
|---|---|---|---|
| `ideas_dir` | string | `.ideas` | Folder for ideas, relative to the repository root |
| `creation` | string: `off`, `suggest`, `auto` | `suggest` | `off`: open an idea only when asked. `suggest`: propose one when a problem looks worth tracking and wait for a yes. `auto`: open one without asking |
| `summaries` | boolean | `true` | After a turn that changed an idea, the agent says in one or two lines what moved |
| `budget_lines` | number, 100 or more | `1000` | Size budget given to each new idea |

`creation` and `summaries` steer the agent's judgment, so they reach it as text in the session-start context. Whether a problem deserves an idea is a judgment, which is why no script decides it.

**Re-entry cost.** An idea file at its 1000-line budget is roughly 12,000–20,000 tokens. The agent reads the selected idea's file once when it is selected and again after compaction; it does not re-read it on every message, because the writer's JSON result tells it what changed. The budget warning is the control on this cost.

### Active idea

`select` records the active idea for a repository in `active.json` in the plugin data folder, keyed by repository root, under its own lock file in the same folder. It is per user and shared by all of that user's sessions in the same repository. `open` and `fork` select the new idea. A selection pointing at an idea that has since closed is cleared when read.

### The skill

`skills/idea/SKILL.md` can be invoked by the model (needed for `creation: suggest` and `auto`) and by the person as `/idea:idea`. It tells the agent:

*   to use the command prefix from the session-start context for every writer call, and never to edit an idea file directly;
*   when to propose or open an idea, by the `creation` setting;
*   to offer the active ideas with the question tool when none is selected;
*   to read only the selected idea's file, and archived ideas only by following a citation;
*   how to write a report (format, placeholders, provenance, links, escaping), and to pass `--reconcile` only for its own reports after reading the whole file;
*   how to walk a person through forking, pruning on a budget warning, closing (asking the person to confirm the idea is finished, agreeing a one-line summary, and naming any questions still open) and restoring;
*   how to run the fresh-reader check;
*   when `summaries` is `true`, to say in one or two lines what moved after each change.

The entry rules live in `standards/idea-standard.md`, which the skill and the reviewer both read.

### Fresh-reader check

The skill starts a reviewer in a fresh context and gives it two absolute paths: the idea file and `${CLAUDE_PLUGIN_ROOT}/standards/idea-standard.md`. The reviewer writes nothing and returns findings, one per line, naming the entry, what is wrong and what would fix it. It checks:

*   whether a newcomer can state the problem, the current conclusions and the next open question from the file alone;
*   whether each entry has earned its type under the standard;
*   whether links make sense, and whether any conclusion rests on a discarded entry.

**Reviewer.** The reviewer is EGM's comprehension reviewer, `egm:egm-comprehension`, a "naive reader" persona instructed to read with no prior context and to change nothing. The plugin declares EGM as a dependency, and the repository's marketplace allows EGM's marketplace, which Claude Code requires before installing a dependency from another marketplace. Phase 0 confirms that this plugin's skill can start EGM's reviewer and that the reviewer can read the standard from this plugin's folder. If either fails, work stops and the choice goes to Devon; v1 does not plan a reviewer of its own.

## Risks & Mitigations

| Risk | Effect | Mitigation | Detection |
|---|---|---|---|
| Two branches allocate the same idea or entry number | Ambiguous citations after merge | Accepted for v1: one session works an idea at a time; fixed by hand | `idea check` after merge; git conflict for same-named files |
| A shell command or another tool edits an idea file | Header or index out of step | Writer is the documented path; edit tools refused | Session start and `idea check` compare hashes with the user's last write and with `HEAD` |
| The edit guard hook fails | A direct edit is allowed | Hook prints a visible warning | The warning; hash check at next session start |
| Python missing | Plugin inactive, edit guard off | One message at session start | That message |
| Teammates set different ideas folders | Two indexes and number sequences | Accepted for v1 (per-user settings, decided by Devon); teams agree a folder and code review catches strays | None in v1 |
| Claude Code does not show the per-message notice | No active-idea banner | Fallback asks the agent to print it | Phase 0 |
| This plugin cannot start EGM's reviewer | No fresh-reader check | Stop and decide with Devon before Phase 1 | Phase 0 |
| Cross-marketplace dependency blocks install | Plugin cannot be installed | README gives the EGM marketplace step | Phase 0 |
| A crash between the two writes of `fork` | New idea without back link | Write order fixed; `fork --repair` | `idea check` |
| A crash leaves `.lock` | Writes would block | Lock is an OS file lock (`fcntl.flock`), released when the process exits; the file's existence does not matter | None needed |
| Large idea files | High token cost on re-entry | Budget warning, prune, fork | Budget warning |
| Body text that looks like structure | Phantom entries or directives | Anchored patterns; writer escapes such lines | Parser tests |

## Alternatives Considered

### Alternative A: Keep ideas by convention, with no writer

*   **Pros**: Nothing to build beyond a skill and a template; works without Python.
*   **Cons**: Every number, date and counter would be typed by the agent; TinkerBuild's registry drifted, its counters had no check, and its numbers collided under exactly this arrangement. Mechanical bookkeeping also costs tokens every turn.
*   **Reason for Rejection**: Writes must be deterministic and must not spend the agent's reasoning where none is needed.

### Alternative B: No index

Each idea's header is the only record; listing reads every file.

*   **Pros**: Nothing to rebuild.
*   **Cons**: No single file shows every idea and its status, on GitHub or to an agent without the plugin; archived ideas' status cannot be seen without opening them.
*   **Reason for Rejection**: A rebuilt index gives that one-file view at no risk, because it holds nothing the headers do not.

### Alternative C: The index as the source of truth

Titles and statuses live only in `index.yml`; files carry the body.

*   **Pros**: Status lives in one place.
*   **Cons**: An idea file would no longer stand alone; a bad merge of the index would lose data nothing could rebuild.
*   **Reason for Rejection**: It breaks the re-entry test, which reads one file.

### Alternative D: A gitignored, per-checkout index

*   **Pros**: No merges of `index.yml` at all.
*   **Cons**: No committed one-file view.
*   **Reason for Rejection**: Once the index holds only header-derived data, merges are repaired by rebuilding, so the committed view costs nothing.

### Alternative E: A descriptive slug in the filename (`IDEA-004-retry-policy.md`)

*   **Pros**: Someone scanning the folder sees what each file is about.
*   **Cons**: The path cannot be built from the ID, so a link cannot be written before the file exists; a slug fixed at opening goes stale when the idea is reframed.
*   **Reason for Rejection**: The index gives the at-a-glance view; people are not meant to open idea files by hand.

### Alternative F: Collision-proof identifiers (random suffix or per-author prefix)

*   **Pros**: Branches can never collide.
*   **Cons**: `IDEA-7f3a` and `devon/Q-9` are harder to read, say and cite; the predictable path is lost.
*   **Reason for Rejection**: An idea is worked through one session at a time, so collisions need an unusual workflow; detection handles that case and keeps identifiers readable.

### Alternative G: A structured store (JSON) rendered to Markdown

*   **Pros**: No Markdown parsing; no ambiguity between text and structure.
*   **Cons**: The Markdown would no longer be the source; removing the plugin would leave JSON as the record; reviewing an idea in a pull request would mean reading generated output or JSON.
*   **Reason for Rejection**: Anchored patterns and an escaping rule remove the ambiguity while keeping the file readable on its own.

### Alternative H: Separate commands for each kind of change

The agent would call `move`, `merge` and `answer` one at a time instead of sending one report.

*   **Pros**: Each command is simpler.
*   **Cons**: One turn of thinking would be split across several writes, each counting as a report, which would distort the "questions frozen" signal.
*   **Reason for Rejection**: One report per turn keeps `update_count` meaning "turns that changed the idea".

### Alternative I: A separate configuration file in the repository

*   **Pros**: Settings would be shared by the team.
*   **Cons**: Another file to read and validate; does not fit ideas stored outside a repository.
*   **Reason for Rejection**: Deferred by Devon until ideas may be stored outside a repository; the shared-folder risk is listed above.

### Alternative J: Show the active idea through the agent, a mod or a status line

*   **Pros**: An agent-written banner sits inside the reply; a mod band or status line is always visible.
*   **Cons**: The agent can forget and spends tokens; mods are not available on every Claude Code surface; a plugin cannot install the main status line.
*   **Reason for Rejection**: A notice produced by the writer is deterministic and costs no tokens; the agent banner is kept as the fallback.

### Alternative K: An active idea per session

*   **Pros**: Two sessions in one repository could work on different ideas.
*   **Cons**: Needs the session's identifier in every writer call.
*   **Reason for Rejection**: Rare in v1; per user per repository is simpler. Listed under Future Improvements.

### Alternative L: A mechanical closing rule

`resolve` would refuse until every open question and insight was answered, forked, promoted or dropped.

*   **Pros**: Nothing is left dangling.
*   **Cons**: Conclusions can stand while the problem is unfinished, and an insight no conclusion used is still true; forcing each into a final state is busywork that misrepresents the thinking.
*   **Reason for Rejection**: Devon's call: closing is a status the person confirms.

### Alternative M: A reviewer shipped in this plugin

*   **Pros**: No dependency; no cross-marketplace install step.
*   **Cons**: Rebuilds something EGM already does well.
*   **Reason for Rejection**: Devon's call: depend on EGM, and build on it later (idea-specific reviewers) rather than beside it.

### Alternative N: Split a large idea across several files

*   **Pros**: No size pressure.
*   **Cons**: A reader would have to ask which file to open.
*   **Reason for Rejection**: Fork a separate problem instead.

## Non-Functional Requirements

*   **Security & Privacy**: No network calls. The writer reads the repository (idea files, the index, one `git grep`) and writes only inside the ideas folder and the plugin data folder. The edit guard narrows what the agent may edit; it never widens it.
*   **Performance**: The prompt hook reads `active.json` and one index line and finishes in under 200 ms with 100 ideas. The session-start hook finishes in under 2 seconds on a repository of 100,000 tracked files.
*   **Concurrency**: Writing commands hold an exclusive `fcntl.flock` on `<ideas folder>/.lock`; each file is written to a temporary name and renamed into place.
*   **Platforms**: macOS and Linux; Python 3.9 or later.
*   **Rollout & Rollback**: Installed and removed like any plugin. Uninstalling deletes the plugin data folder (digests and active idea only). Idea files and the index stay in the repository as plain Markdown and YAML.

## Additional Resources

*   TinkerBuild, repository `gr8routdoors/tinkerbuild`, branch `claude/spec-14-inquiry-support-kzlasm`:
    *   SPEC-014, "Inquiry End to End": `.tinkerbuild/specs/SPEC-014-inquiry-end-to-end/` (README.md, design.md)
    *   ADR-011, "The inquiry as durable knowledge substrate": `.tinkerbuild/architecture/ADRs/ADR-011-inquiry-as-knowledge-substrate.md`
    *   Entry rules: `.tinkerbuild/rubrics/inquiry-entries.md`
*   EGM, the Elephant-Goldfish Model plugin: `https://github.com/google/elephant-goldfish-model` (marketplace `egm`, plugin `egm`); a copy is vendored in this repository at `.claude/skills/egm/`.
*   Claude Code documentation: plugin manifest and `userConfig`, plugin dependencies, hooks, and plugin paths and data, at `https://code.claude.com/docs/en/plugins` and `https://code.claude.com/docs/en/hooks`.
*   Design brief for this document: `docs/designs/idea-plugin-brief.md`; review reports: `docs/designs/idea-plugin-reviews/` (start with `consolidated_review_report.md`).

## Future Improvements

*   Import existing documents into an idea, entering as insights and assumptions, never conclusions (v2).
*   A committed configuration file, once ideas may be stored outside a repository.
*   A threshold for repeated movement, once real use shows what a bad number looks like.
*   An active idea per session.
*   An EGM reviewer or standard made for idea files, run through EGM's review loop (proposed for the release after v1).
*   A reviewer of this plugin's own, only if EGM no longer fits (Devon suggested release 3 at the earliest).
*   `idea renumber` to repair duplicate numbers after branches merge, if real use shows they happen.
*   Windows support.

--------------------------------------------------------------------------------

## Detailed Implementation Plan

Work proceeds in phases. Each phase ends with its tests passing and leaves the repository in a working state. Paths are relative to the repository root.

### Phase 0: Prototypes

Run in a scratch directory outside the repository with `claude --plugin-dir <prototype> --plugin-dir <egm>`, where `<egm>` is a checkout of `google/elephant-goldfish-model`. Record each result under "Phase 0 results" at the end of this document before Phase 1.

1.  **EGM reviewer from this plugin.** A minimal plugin declaring the EGM dependency, with a skill that starts `egm:egm-comprehension` through the Agent tool on a sample file, passing a standard from its own folder by absolute path. Pass if the reviewer starts and reads both files (permission prompts allowed). On fail: stop and take the result to Devon before Phase 1.
2.  **Per-message notice.** A `UserPromptSubmit` hook returning `systemMessage`. Pass if the text is shown to the user in the terminal and is not styled as an error. On fail: `hooks.py` `prompt()` returns the `additionalContext` fallback, and the skill tells the agent to begin replies with the banner it is given.
3.  **Installing with a cross-marketplace dependency.** From a local marketplace listing the plugin with the EGM dependency and `allowCrossMarketplaceDependenciesOn: ["egm"]`, run `claude plugin install idea@<local marketplace>` without having added EGM's marketplace. Record whether EGM is installed automatically. If not, the README lists `claude plugin marketplace add google/elephant-goldfish-model` before installing.
4.  **Platform names.** In the same prototype, confirm: the `CLAUDE_PLUGIN_OPTION_<KEY>` variable names hooks receive for each setting; that `CLAUDE_PLUGIN_DATA` is set for hooks and survives a plugin update; that a `systemMessage` from SessionStart is shown; that the skill is invoked as `/idea:idea`; and that `claude plugin validate` exists. Correct this document for any difference before Phase 1.

### Phase 1: File model

#### 1. `plugins/idea/lib/idea/__init__.py` (Create)

*   Empty package marker.

#### 2. `plugins/idea/lib/idea/frontmatter.py` (Create)

*   `read_header(text) -> (dict, body)`: parses the `---` block line by line as `key: <JSON value>`; raises `SchemaError` on a missing, unknown or out-of-order field or a value of the wrong type. `write_header(dict) -> str` writes fields in the fixed order with `json.dumps(value, ensure_ascii=False)`. `HEADER_FIELDS` lists the eleven fields and their types.

#### 3. `plugins/idea/lib/idea/document.py` (Create)

*   Parses the body into sections (fixed order in `SECTIONS`), entries (identifier, headline, provenance, body lines, link lines) and the History table, using the patterns in the Technical Plan; unescapes `\` lines. Functions: `allocated(doc) -> set`, `live(doc) -> set`, `next_number(doc, prefix)`, `citations(doc)` (link lines, including `*forked from:*`, and History), `lineage(doc, ident)`, `thrash_count(doc)`, `render(doc)`. `render(parse(text)) == text` for every file the writer produces.

#### 4. `plugins/idea/templates/idea.md` (Create)

*   The header with placeholders in `string.Template` syntax (`$id`, `$title`, `$opened`, `$budget_lines`), counters at 0, `last_progress` and `updated` equal to `$opened`, the title line, the re-entry contract, and the nine sections each holding `*(none yet)*`.

#### 5. `tests/__init__.py`, `tests/test_frontmatter.py`, `tests/test_document.py` (Create)

*   `tests/__init__.py` inserts `plugins/idea/lib` into `sys.path`. Tests: header round trip; each schema error; parsing every structure in the Technical Plan's examples; escaped lines; `allocated` vs `live` with History rows; `next_number` after moves, merges and prunes; `lineage` and `thrash_count` for CUJ 3; render round trip.

**Exit test:** `python3 -m unittest discover -s tests -t .` passes.

### Phase 2: Writer core

#### 6. `plugins/idea/lib/idea/report.py` (Create)

*   Parses a report into new entries (with placeholders) and directives using the patterns in the Technical Plan; accepts `->` for `→`; returns errors with the report line number for unknown prefixes, provenance kinds, operations, illegal move pairs and undefined placeholders.

#### 7. `plugins/idea/lib/idea/store.py` (Create)

*   One function per writing subcommand: `open_idea`, `record`, `fork`, `link`, `retitle`, `set_budget`. Each follows the four steps under "The writer". Holds the lock with `fcntl.flock`. Writes the ideas folder's `.gitignore` (one line, `.lock`) whenever it is missing. Raises `Refused(message, hint)` on any failed check.

#### 8. `plugins/idea/lib/idea/index.py` (Create)

*   `build(ideas_dir) -> str` (the exact `index.yml` text, from headers of files matching `IDEA-[0-9]{3,}.md` in the folder and in `.archive/`), `write(ideas_dir)`, `lookup(ideas_dir, ident) -> path`, `next_idea_number(ideas_dir)`.

#### 9. `plugins/idea/lib/idea/digests.py` (Create)

*   `record_write(state_dir, repo_root, path)`, `changed_outside(state_dir, repo_root, path) -> bool` using the stored hash and `git rev-parse HEAD:<path>` against `git hash-object <path>`.

#### 10. `plugins/idea/bin/idea` (Create, mode 755)

*   `#!/usr/bin/env python3`. Inserts `Path(__file__).resolve().parent.parent / "lib"` into `sys.path`; defines the subcommands and arguments in the writer table with `argparse` (`--dir`, `--state` and `--default-budget` on the top-level parser, before the subcommand; defaults `.ideas`, `~/.claude/plugins/data/idea` and 1000 if absent); calls one library function per subcommand; prints the JSON result; exits 0, 1 (refused) or 2 (usage).

#### 11. `tests/test_report.py`, `tests/test_store.py`, `tests/test_index.py`, `tests/test_cli.py` (Create)

*   Report: each directive form including `link`, `->`, each error, a heading with a real number refused, escaped lines kept. Store: placeholder numbering never reuses an allocated number (including after merge and prune); header fields after `record` (including `reports_since_progress` reset and increment, and `last_progress` on a promotion to `CN`); directives refused without `--reconcile`; each legal move and a refused illegal one; merge across prefixes refused; `imported` `CN` refused; link to an unallocated identifier refused; budget warning with and without prunable questions; `fork` writes both files and the back link; `link` add, drop and drop-absent; `open` writes `--problem`; `retitle` changes the `#` line and the `Problem`; forking a question twice refused; `fork`/`prune` leave `update_count` unchanged; `--default-budget` used when `--budget` is absent; `budget` below 100 refused; `.gitignore` written once. Index: rebuild equals stored; next number after an archived idea. CLI: JSON output shape for success and refusal; exit codes.

**Exit test:** all tests pass.

### Phase 3: Lifecycle and checks

#### 12. `plugins/idea/lib/idea/store.py` (Modify)

*   Add `prune`, `resolve`, `archive`, `restore`, `fork --repair`, following the Technical Plan's rules and refusals; writing commands other than `restore` refused on closed ideas.

#### 13. `plugins/idea/lib/idea/check.py` (Create)

*   `check(ideas_dir, repo_root, state_dir, ident=None) -> list[Problem]` implementing every check listed under "Integrity check", plus the information list of entries resting on discarded entries.

#### 14. `tests/test_lifecycle.py`, `tests/test_check.py`, `tests/test_cujs.py` (Create)

*   Lifecycle: prune refusals (unanswered, non-question, answer discarded) and a prune allowed after the answer was promoted; resolve with open questions lists them (forked ones with their link) and still closes; resolve, archive (both statuses, `--by` must exist) and restore move files and write `Resolution`; commands refused on closed ideas. Check: each problem, using fixtures that simulate a merged branch with duplicate numbers, a shell edit, and a teammate's pulled change (matches `HEAD`, not reported). CUJs 1, 3 and 4 end to end through `bin/idea` in a temporary git repository. (CUJ 2 needs a live Claude Code session and is covered in Phase 6.)

**Exit test:** all tests pass.

### Phase 4: Status, state and hooks

#### 15. `plugins/idea/lib/idea/status.py` (Create)

*   `active(ideas_dir)`; `stalled(ideas_dir, repo_root)` implementing the three signals and the ranking under "Stalled ranking", with the exact `git grep` command given there.

#### 16. `plugins/idea/lib/idea/state.py` (Create)

*   Reads and writes `active.json` under `<state dir>/active.lock`; `select` refuses a non-active idea; a closed selection is cleared on read.

#### 17. `plugins/idea/lib/idea/hooks.py` (Create)

*   `session_start()`, `prompt()`, `pre_tool()` producing exactly the JSON under "Hooks"; caps of 10 active and 5 stalled ideas and 2,000 characters of context; the edit-guard failure message.

#### 18. `plugins/idea/hooks/hooks.json` and `plugins/idea/hooks/run.sh` (Create; `run.sh` mode 755)

*   `hooks.json`:

    ```json
    {"hooks": {
      "SessionStart": [{"matcher": "startup|resume|clear|compact", "hooks": [{"type": "command", "command": "\"${CLAUDE_PLUGIN_ROOT}/hooks/run.sh\" session-start"}]}],
      "UserPromptSubmit": [{"hooks": [{"type": "command", "command": "\"${CLAUDE_PLUGIN_ROOT}/hooks/run.sh\" prompt"}]}],
      "PreToolUse": [{"matcher": "Edit|Write|MultiEdit|NotebookEdit", "hooks": [{"type": "command", "command": "\"${CLAUDE_PLUGIN_ROOT}/hooks/run.sh\" pre-tool"}]}]
    }}
    ```

*   `run.sh`: POSIX shell, as described under "Hooks".

#### 19. `tests/test_status.py`, `tests/test_state.py`, `tests/test_hooks.py` (Create)

*   Status: each signal, including that a new idea trips none until its thresholds; ranking; age never counts. State: select, refusal, clearing. Hooks: each hook's JSON for sample inputs; deny inside the ideas folder and allow outside, including a symlinked path; context caps; the guard-failure message; `run.sh` with `PATH` lacking `python3` prints only the session-start message; timing of the prompt hook under 200 ms and the session-start hook under 2 s on generated fixtures.

**Exit test:** all tests pass.

### Phase 5: Skill, standard, reviewer and packaging

#### 20. `plugins/idea/standards/idea-standard.md` (Create)

*   Adapted from TinkerBuild's `inquiry-entries.md`: the evidence rule for insights, the confirmation rule for conclusions, each provenance kind, "`stated` covers only what was said", the warning signs of an entry that has not earned its type, the re-entry test, the reviewer's three checks and its output format.

#### 21. `plugins/idea/skills/idea/SKILL.md` (Create)

*   Front matter `name: idea` and a description that triggers on design discussions, decisions and returning to earlier reasoning. Body as listed under "The skill", using the command prefix from the session-start context, and EGM's comprehension reviewer.

#### 22. `plugins/idea/.claude-plugin/plugin.json` (Create)

*   `name: "idea"`, `version: "0.1.0"`, `description`, `dependencies: [{"name": "egm", "marketplace": "egm"}]`, and `userConfig` with the four settings: `ideas_dir` (`type: "string"`, `default: ".ideas"`), `creation` (`type: "string"`, `options: ["off", "suggest", "auto"]`, `default: "suggest"`), `summaries` (`type: "boolean"`, `default: true`), `budget_lines` (`type: "number"`, `min: 100`, `default: 1000`), each with `title` and `description`.

#### 23. `.claude-plugin/marketplace.json` (Create)

*   ```json
    {"name": "ideator",
     "owner": {"name": "Devon"},
     "allowCrossMarketplaceDependenciesOn": ["egm"],
     "plugins": [{"name": "idea", "source": "./plugins/idea", "description": "Track an idea and the reasoning through it."}]}
    ```

    The dependency itself is declared once, in `plugin.json`.

#### 24. `README.md` (Modify) and `.gitignore` (Create)

*   README: what the plugin does; install (`claude plugin marketplace add gr8routdoors/ideator`, then, if Phase 0 step 3 requires it, `claude plugin marketplace add google/elephant-goldfish-model`, then `claude plugin install idea@ideator`); the Python requirement; the four settings; a short example idea file.
*   `.gitignore`: `__pycache__/`, `*.pyc`.

**Exit test:** `claude plugin validate plugins/idea/.claude-plugin/plugin.json` and `claude plugin validate .claude-plugin/marketplace.json` pass.

### Phase 6: End-to-end verification

In a scratch git repository, with `claude --plugin-dir ./plugins/idea --plugin-dir <egm>`, walk CUJs 1 to 4 and confirm:

*   the session-start line and the offer of active ideas appear;
*   the active-idea notice shows on each message;
*   a direct `Edit` of an idea file is refused with the guard's reason;
*   `idea check` passes after each step;
*   the fresh-reader check returns at least one finding for an idea file containing a conclusion with no `*rests on:*` line and no `stated` provenance, and no findings for the CUJ 4 file.

### Verification Plan

*   **Build**: `python3 -m compileall -q plugins/idea/lib plugins/idea/bin`; `claude plugin validate` on both manifests.
*   **Unit and integration tests**: `python3 -m unittest discover -s tests -t .`, under Python 3.9 and the newest Python 3.
*   **Coverage requirement**: every refusal and every check named in the Technical Plan has a test that triggers it.
*   **End to end**: Phase 6.

## Phase 0 results

*(to be filled in after Phase 0)*

--------------------------------------------------------------------------------

*Drafted with EGM*
