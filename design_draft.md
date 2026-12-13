# Idea: a Claude Code plugin for tracking a thought and the reasoning through it

*   **Author:** Devon
*   **Status:** Draft
*   **Date:** 2026-12-13

--------------------------------------------------------------------------------

## Overview

`idea` is a Claude Code plugin that keeps the reasoning behind a decision in a file, so a team can pick a problem back up without rediscussing it. An **idea** is one Markdown file per problem. It holds the problem statement, the constraints, the assumptions, the open questions, the insights, the conclusions, and the options that were tried and dropped. Every entry records where it came from: a person said it, it was found in the repository, it was reasoned from other entries, or it was assumed.

The test the file must pass: delete the conversation that produced it, and a person or agent reading only the idea file can carry on at full quality.

The plugin does three kinds of work. A script shipped with the plugin performs every write to an idea file, so numbering, the header, the index and file moves are exact and cost the agent no tokens. A skill lets a person and the agent work with ideas: open one, add to it, move an entry when the thinking changes, fork a new idea from an old one, and close it. Hooks run at session start and on each message to flag ideas that have stalled, offer open ideas to work on, and show which idea is active.

The design carries forward the inquiry model from TinkerBuild's SPEC-014 and ADR-011: the file shape, the entry types and the rules for when an entry may claim a type. It does not carry forward TinkerBuild's workflow, orchestrator or story process. The plugin stands alone.

## The Problem

Design reasoning lives in conversations, and conversations disappear. A week later someone asks why a choice was made, and the team either cannot answer or reconstructs the argument from scratch, often reaching a different result or re-proposing an option that was already rejected. Inside a single long session the same loss happens faster: when Claude Code compacts a conversation it keeps recent text and drops the reasoning behind it, so the agent re-derives settled points and loses detail without any sign that it did.

TinkerBuild tried a fix and showed that the practice works. Its "inquiry" files were kept by hand on four problems, and they caught a missing declaration in a workflow definition, a dropped retry policy, two conclusions that did not hold, and an entry-number collision, each of which would otherwise have been re-derived or shipped.

The same experience showed what fails when the files are kept by hand:

*   **Bookkeeping drifts.** The registry of inquiries was meant to be generated from the files but was edited by hand; three of its four rows disagreed with the files they described, two by about a week.
*   **Counters come from memory.** How many times a file was updated, when it last made progress, and how often an entry moved were typed by the same agent whose fading memory the file exists to make up for.
*   **Concurrent writes collide.** Four agents writing one file at once produced eleven entries with clashing numbers.
*   **Nobody else can use it.** There is no command to start one, no shape to fill in, and nothing outside TinkerBuild that would suggest it.

The proposed solution keeps the file and moves every mechanical part of it into code: one script writes, so the header, numbers and index are always right; the agent's judgment is spent only on what is actually judgment, such as what type an entry deserves and whether an idea is finished.

## Goals

*   **Re-entry from the file alone.** A reader given only an idea file, with no conversation, can state the problem, the current conclusions and the next open question. This is checked by a fresh-reader review that sees nothing but the file.
*   **Every write goes through the script.** Claude's file-editing tools are refused on any file in the ideas folder. After every script operation, the header counters match the body and the integrity check passes.
*   **Identifiers are permanent.** An entry number or idea number is never handed out twice. Every citation still resolves after an entry is moved, merged or pruned.
*   **The index never drifts.** `index.yml` is identical to a fresh regeneration from the idea files after every operation, and the integrity check fails when it is not.
*   **The whole life of an idea is supported without hand-editing:** open, record entries, move an entry, fork a new idea, prune an answered question, close, archive, restore, list, and check.
*   **No answer is lost.** An answered question can be pruned only once its answer is recorded in an insight or conclusion that still stands.
*   **Closing settles every entry.** An idea closes only when it has at least one conclusion, every open question has been answered, forked into a new idea or dropped with a reason, and every insight has been promoted to a conclusion or dropped with a reason. Constraints and assumptions stay as the conclusions' context.
*   **Session start is useful and quiet.** Stalled ideas are listed, ranked by the three signals carried from ADR-011; open ideas are offered for selection; the active idea is shown to the user on each message by the script, with no model tokens spent.
*   **Configuration lives in Claude Code plugin settings:** the ideas folder (default `.ideas`), how eagerly ideas are opened, whether the agent reports what moved each turn, and the size budget.
*   **Missing Python is obvious and harmless.** Without a usable `python3`, the user sees one message saying the plugin is inactive, and no hook errors.

## Non-Goals

*   **Importing existing documents into an idea.** Planned for version 2.
*   **Routing conclusions into other documents.** The `Conclusions` section is the output; other tools may read it.
*   **Any TinkerBuild process:** workflows, orchestrator, spec index, stories or acceptance criteria.
*   **Enforcing the rules for entry types in code.** Whether an insight has enough evidence or a conclusion was confirmed stays a judgment, written down as rules and checked by the fresh reader, not refused by the script.
*   **A threshold for "this entry moves too often."** Movement is counted and shown, but no number triggers anything until real use shows what a bad number looks like.
*   **Blocking shell commands that write idea files.** A `sed -i` run through the shell is not stopped beforehand; the integrity check reports it afterwards.
*   **A configuration file committed to the repository.** Settings are per user for now; revisit when ideas may be stored outside a repository.

## Open Questions

*   **Default for opening ideas.** ADR-011 defaults to `auto` (open without asking). For a plugin that people did not design themselves, `suggest` (propose and wait for a yes) is proposed. Which?
*   **Default for per-turn summaries.** Proposed `on`, as in ADR-011.
*   **Default size budget.** Proposed 1000 lines, as in ADR-011, overridable per idea.
*   **Starting EGM's reviewers from this plugin.** Claude Code does not document whether one plugin can start another plugin's reviewer or read its files. To be settled by a prototype before the Technical Plan relies on it.
*   **How the per-message notice looks.** The hook's notice is shown by Claude Code, possibly styled as a warning. To be settled by a prototype.

## Critical User Journeys (CUJs)

### CUJ 1: Capture the reasoning on a hard problem

*   **Given**: the plugin is enabled with `creation: suggest`, and no idea covers the problem Devon starts discussing.
*   **When**: the discussion turns up a constraint, two options and an open question, and the agent proposes opening an idea and Devon says yes.
*   **Then**: `.ideas/IDEA-001.md` exists with the fixed skeleton, the constraint, the options as insights or open questions, and the question, each numbered and tagged with where it came from; the header shows `update_count: 1`; `.ideas/index.yml` lists IDEA-001 as `active`; Devon sees "Active idea: IDEA-001 — <title>" on his next message.

### CUJ 2: Pick the work back up in a new session

*   **Given**: IDEA-001 and IDEA-002 are active, and IDEA-003 has not progressed in its last several updates.
*   **When**: Devon starts a new Claude Code session in the repository.
*   **Then**: the agent offers IDEA-001 and IDEA-002 to continue and lists IDEA-003 as a stalled candidate to archive; once Devon picks IDEA-001, the agent reads only that file and can say what the next open question is without the earlier conversation.

### CUJ 3: Change your mind without losing the trail

*   **Given**: IDEA-001 has conclusion CN-4 resting on assumption A-2.
*   **When**: A-2 turns out false, and the agent records invalidating A-2 and demoting CN-4 back to an open question.
*   **Then**: A-2 sits under `Discarded` with its reason; CN-4's text is now Q-9 under `Open questions`; the `Retired` table forwards A-2 and CN-4 to their new identifiers so older citations still resolve; `movements` went up by two; the demotion is a line in the thrash log; `idea check` passes.

### CUJ 4: Close an idea and find its reasoning later

*   **Given**: IDEA-001 has conclusions, one open question that deserves its own problem, and one insight nobody needs any more.
*   **When**: Devon forks the open question into a new idea, drops the insight with a reason, and closes IDEA-001.
*   **Then**: IDEA-002 exists with a link back to the question it came from; IDEA-001's `Resolution` section records the fork and the drop; IDEA-001 is `resolved` and sits at `.ideas/.archive/IDEA-001.md`; the index still lists it with its title and status, so a later "why did we decide this?" is one lookup away.

## Technical Plan (Architecture)

### Shape of the plugin

The plugin is a directory with a Claude Code manifest, one command, one skill, three hooks, one fallback reviewer agent and one standard. This repository also acts as its marketplace.

```text
ideator/                                  repository root, also the marketplace
├── .claude-plugin/marketplace.json       lists the plugin; allows the EGM dependency
└── plugins/idea/
    ├── .claude-plugin/plugin.json        manifest: settings, dependency on EGM
    ├── bin/idea                          the only writer (Python 3, standard library)
    ├── lib/idea/                         the writer's modules
    ├── hooks/hooks.json                  SessionStart, UserPromptSubmit, PreToolUse
    ├── hooks/run.sh                      checks for python3, then calls bin/idea
    ├── skills/idea/SKILL.md              how the agent and a person use ideas
    ├── agents/fresh-reader.md            fallback reviewer if EGM's cannot be used
    ├── standards/idea-standard.md        what an idea file must satisfy
    └── templates/idea.md                 the skeleton a new idea is given
```

The work splits on one line: anything mechanical is done by `bin/idea`, and anything that needs judgment is done by the agent following the skill. The agent decides what an entry says, which type it deserves, and whether an idea is finished. The script decides everything else: numbers, header fields, which section an entry goes in, the index, and where the file lives.

```text
 person ⇄ agent ──(skill)──► bin/idea ──► .ideas/IDEA-NNN.md
                                    └────► .ideas/index.yml
 hooks ─────────────────────► bin/idea ──► read only (plus the active-idea state)
```

### The idea file

An idea is `<ideas folder>/IDEA-NNN.md`, with a three-digit number. The ideas folder defaults to `.ideas` at the repository root. Closed ideas live in `<ideas folder>/.archive/` under the same name.

**Header.** YAML front matter with exactly these fields, carried from ADR-011:

| Field | Meaning | Changed by |
|---|---|---|
| `id` | `IDEA-NNN` | `open` |
| `title` | one line | `open`, `retitle` |
| `status` | `active`, `resolved`, `abandoned` or `superseded` | `resolve`, `archive`, `restore` |
| `opened` | date opened | `open` |
| `updated` | date of the last write | every write |
| `last_progress` | date a conclusion was added or a question answered | `record` |
| `update_count` | number of recorded reports | `record` |
| `movements` | number of entry moves | `record` |
| `resolves_into` | what this thinking is for, e.g. `[SPEC-014, docs/designs/retry.md]`; may be empty | `open`, `link` |
| `budget_lines` | size budget for this file | `open` (from the setting), `budget` |

The script rejects a header with any other field. Dates are ISO calendar dates and are written by the script, never typed.

**Body.** Every new idea gets the same sections in the same order: `Problem`, `Constraints`, `Assumptions`, `Open questions` (with a `Resolved` subsection), `Insights`, `Conclusions`, `Discarded`, `Resolution`, `Retired`, `Thrash log`. The first line after the header is `# IDEA-NNN — <title>` followed by the re-entry contract from TinkerBuild: "Reading this file makes you current. If you cannot answer 'what is the next open question?' from this file alone, the file has failed."

**Entries.** Each entry is a bold heading with its identifier and a one-line headline, a provenance line, then any body text:

```markdown
**C-1 — This is parked work; it must not interrupt the current release.**
`stated` · Devon · 2026-10-06
```

Prefixes are `C-` constraint, `A-` assumption, `Q-` open question, `I-` insight, `CN-` conclusion, `D-` discarded. Provenance is one of `stated`, `discovered`, `derived`, `assumed`, `imported`. Links to other entries are written as `*rests on:* I-1, A-2`, and as `*kills:*`, `*supports:*`, `*narrows:*`, `*supersedes:*`. A citation to an entry in another idea is written `CN-3 in IDEA-004`, with the entry and the idea next to each other. An idea is always cited by its ID, never by its filename.

**What counts as defined.** An identifier is defined if it appears in any one of four places: an entry heading, a row in the `Resolved` subsection, a row in a prune record, or a row in the `Retired` table. One function in the script answers this, and both number allocation and the integrity check use it, so a number can never be handed out twice. This is the fix for the collision TinkerBuild hit, where the counter and the checker disagreed.

### The writer: `bin/idea`

`bin/idea` is a Python 3.9+ program using only the standard library. Claude Code puts a plugin's `bin/` on the shell's PATH while the plugin is enabled, so the agent runs it like any command. It is the only thing that writes idea files and the index. Each subcommand reads the file, checks the request, writes the file, regenerates the index, and prints a short result. If any check fails, it writes nothing and prints why.

Every subcommand takes `--dir <ideas folder>`. The skill fills this in from the plugin setting, because Claude Code substitutes `${user_config.ideas_dir}` into skill text but does not export settings to shell commands the agent runs. The repository root is found with `git rev-parse --show-toplevel`, or the current directory if there is no repository.

| Subcommand | What it does |
|---|---|
| `open title="…" [resolves_into=…]` | Allocates the next number, writes the skeleton and header, updates the index. |
| `record IDEA-NNN [--reconcile]` | Reads a report on standard input and files it (see below). |
| `fork IDEA-NNN from=Q-7 title="…"` | Opens a new idea whose `Problem` starts "Forked from Q-7 in IDEA-NNN", and adds `*forked to:* IDEA-MMM` under Q-7 in the source. Both files and the index are written in one operation. |
| `link IDEA-NNN add=…` / `drop=…` | Adds or removes an entry in `resolves_into`. |
| `prune IDEA-NNN entries=Q-3,Q-6` | Collapses answered questions into one-line prune records (see below). |
| `resolve IDEA-NNN plan=<file>` | Closes the idea (see below). |
| `archive IDEA-NNN status=abandoned reason="…"` | Closes without resolving. `status=superseded` also needs `by=IDEA-MMM`. |
| `restore IDEA-NNN` | Moves an archived idea back to active. |
| `retitle IDEA-NNN title="…"` / `budget IDEA-NNN lines=N` | Changes the title or this idea's budget. |
| `select IDEA-NNN` / `select none` | Sets or clears the active idea for this repository. |
| `status` | Lists active ideas and the stalled ranking. Writes nothing. |
| `check [IDEA-NNN]` | Runs the integrity check. Writes nothing. |
| `reindex` | Rebuilds the index from the files. |
| `hook session-start` / `hook prompt` / `hook pre-tool` | Entry points for the three hooks. |

**Recording a report.** The agent writes what it learned as Markdown in the same entry format, using placeholder identifiers for new entries (`I-new1`, `Q-new2`) so that new entries can cite each other. `record` replaces each placeholder with the next free number of its type, files each entry under the section its prefix belongs to, and in the same write bumps `updated` and `update_count`, sets `last_progress` if a conclusion was added or a question answered, and adds each move to `movements`. There is no way to change an idea's body without updating its header.

A report may also contain directives that change existing entries. These are refused unless the caller passes `--reconcile`, which the skill passes only when the agent holding the whole file is the one reporting. This keeps a subagent that never read the file from rewriting entries it has not seen.

```markdown
**move CN-4 → Q** · demoted · it rests on A-2, which no longer holds
**move A-2 → D** · invalidated · the API does retry on 429
**merge I-6 → I-3** · same finding, worded twice
**answer Q-2 by I-new1**
```

A move rewrites the entry under its new section with a new number of the new type, adds a row to `Retired` forwarding the old number, and adds one to `movements`. A merge drops the duplicate's text and forwards its number to the entry it merged into. An answer moves the question with its discussion into `Resolved`, noting which entry answered it. A move that reverses an earlier move on the same entry (any demotion or invalidation, or a promotion of an entry the thrash log already shows moving backward) also appends a line to the thrash log, beginning with the identifiers so later counts can be read from it:

```markdown
**CN-4 → Q-9 · demoted · 2026-12-13.** It rests on A-2, which no longer holds.
```

The script also refuses: a directive naming an identifier the file does not define; a `CN-` entry whose provenance is `imported`; and, after a write, any citation to an undefined identifier.

**Pruning.** `prune` accepts only questions that have been answered, and only when the answering entry still exists and is not under `Discarded`. Each pruned question collapses to one line in the `Resolved` subsection, keeping its number defined:

```markdown
**Q-3** — Which retry budget applies to batch jobs? · answered by **I-7**
```

Anything that is not an answered question is refused. When a write leaves the file longer than its `budget_lines`, the script prints a warning and lists the prunable questions; if there are none, it says so and suggests forking part of the problem or closing the idea. It never prunes on its own.

**Closing.** An idea can be resolved when it has at least one conclusion and no open question left. The agent walks the remaining entries with the person and writes a plan, one line per entry that still needs a decision:

```markdown
Q-4 → IDEA-007
I-5 · dropped · superseded by the vendor's own retry
```

`resolve` refuses the plan if any open question or insight is missing from it. Open questions must be answered, forked (`→ IDEA-MMM`, after running `fork`) or dropped. Insights must be promoted to a conclusion (by a move before closing) or dropped. Constraints and assumptions stay where they are as the conclusions' context. The plan is written into `Resolution`, `status` becomes `resolved`, the file moves to `.archive/`, and the index is rebuilt. A dropped insight is not moved to `Discarded`, because it may still be true; it was simply not worth carrying forward.

```mermaid
stateDiagram-v2
    [*] --> active: open / fork
    active --> active: record · prune · link
    active --> resolved: resolve
    active --> abandoned: archive
    active --> superseded: archive by=
    resolved --> active: restore
    abandoned --> active: restore
    superseded --> active: restore
```

### The index

`<ideas folder>/index.yml` is rebuilt by the script after every write. For each idea, live and archived, it holds `title`, `status`, `opened`, `updated`, `last_progress`, `resolves_into`, the path, and a `digest`: a SHA-256 hash of the file as the script last wrote it. It also records the next free number.

The digest is how hand edits are caught. `check` recomputes each file's hash and compares it with the index; a mismatch means the file was changed by something other than the script, such as a shell command. `reindex` refuses to rebuild over a mismatch unless it is given `--accept-edits`, so a hand edit is never silently adopted. `check` also fails when the index differs from what a rebuild would produce, when a header has an unknown field or a missing section, or when any citation points at an undefined identifier.

Archived ideas are listed from the index and never opened by `status` or the hooks. A merge conflict in `index.yml` is fixed by running `reindex --accept-edits` after resolving the idea files themselves, because the index holds nothing the files do not.

### Hooks

`hooks/hooks.json` registers three hooks. Each runs `hooks/run.sh <name>`, which first checks for `python3` at version 3.9 or later. If it is missing, the session-start hook prints one message to the user ("idea plugin inactive: python3 3.9+ not found") and every hook exits successfully without output, so nothing errors on later messages.

*   **SessionStart** (on startup, resume, clear and compact) runs `idea hook session-start`. It returns context for the model, not shown to the user: the active ideas with their titles, last progress dates and open-question counts; the stalled ranking; the currently selected idea, if any; and the creation policy from settings. It also returns one short line for the user, such as "idea: 2 active, 1 stalled". The skill tells the agent to offer the active ideas as a choice when none is selected. Running on `compact` matters: after Claude Code compacts the conversation, the agent is told again which idea it is working in.
*   **UserPromptSubmit** runs `idea hook prompt` on each message the user sends. If an idea is selected for this repository, it returns a `systemMessage`, which Claude Code shows the user directly: "Active idea: IDEA-003 — Retry policy for batch jobs". It adds nothing to the model's context, so it costs no tokens. If the prototype shows this notice does not work in practice, the fallback is for the same hook to add one line of context asking the agent to begin its reply with that banner.
*   **PreToolUse**, matching the `Edit`, `Write`, `MultiEdit` and `NotebookEdit` tools, runs `idea hook pre-tool`. If the target path is inside the ideas folder, it denies the call and tells the agent to use `idea record` or another subcommand. Writes made by the script itself go through Python, not these tools, so they are not affected.

Hooks receive settings as `CLAUDE_PLUGIN_OPTION_<KEY>` environment variables and the plugin's data folder as `CLAUDE_PLUGIN_DATA`.

**Stalled ranking.** Carried from ADR-011, computed from headers and the index alone:

1.  **Nothing landed.** No tracked file outside the ideas folder mentions the idea's ID (found with one `git grep` for all IDs at once, so it stays fast on large repositories), and none of the paths in `resolves_into` exists.
2.  **Seed never grown.** `update_count` is 0 and `updated` equals `opened`.
3.  **Questions frozen.** `updated` is later than `last_progress`: the idea keeps being written to, but no question has been answered and no conclusion added since. This is SPEC-014's reading of ADR-011's "open questions unchanged across several updates", using fields that already exist rather than storing a history.

Ideas are ranked by how many signals they trip, then by how old `last_progress` is. Age alone never counts. The movement count is printed beside each but does not rank.

### Active idea

`select` records which idea is active for a repository in `${CLAUDE_PLUGIN_DATA}/active.json`, keyed by the repository root. The skill passes the folder in with `--state ${CLAUDE_PLUGIN_DATA}`, which Claude Code substitutes into skill text. The data folder is per user and survives plugin updates. This means the active idea is shared by all sessions a user has open in the same repository; it is not per session.

### Settings

Declared under `userConfig` in `plugin.json`. Claude Code asks for unset values when the plugin is enabled, and they can be changed later through `/config` or `/plugin configure`. They are per user.

| Key | Type | Default | Effect |
|---|---|---|---|
| `ideas_dir` | string | `.ideas` | Folder for ideas, relative to the repository root |
| `creation` | string: `off`, `suggest`, `auto` | `suggest` | `off`: open an idea only when asked. `suggest`: propose one when a problem looks worth tracking, and wait for a yes. `auto`: open one without asking |
| `summaries` | boolean | `true` | After each turn that changed an idea, the agent reports what moved in one or two lines |
| `budget_lines` | number, at least 100 | `1000` | Size budget written into each new idea's header |

`creation` and `summaries` steer the agent's judgment, so they reach it as text: the session-start context states the policy and the skill says how to act on it. Whether a problem deserves an idea is itself a judgment, which is why no script decides it.

### The skill

`skills/idea/SKILL.md` is the one skill. It can be invoked by the model, which `creation: suggest` and `auto` need, and by the person as `/idea:idea`. It tells the agent:

*   when to propose or open an idea, according to `creation`;
*   how to write a report: entry format, placeholders, provenance, and the rules for each type (an insight needs evidence from outside the reasoning that produced it; a conclusion needs a person's confirmation; `stated` covers only what the person actually said);
*   to call `bin/idea` for every change and never edit an idea file directly;
*   to read only the active idea's file, and to read archived ideas only by following a citation;
*   how to walk a person through closing, forking, pruning and archiving;
*   to report what moved after each change when `summaries` is on.

The entry rules live in `standards/idea-standard.md`, which the skill and the fresh reader both read, so the rules are written once.

### Fresh-reader check

The `verify IDEA-NNN` action in the skill starts a reviewer in a fresh context that receives only two paths: the idea file and `standards/idea-standard.md`. It reports findings and writes nothing. It checks:

*   re-entry: whether a newcomer can state the problem, the current conclusions and the next open question from the file alone;
*   whether each entry has earned its type under the standard;
*   whether links between entries make sense, and whether any conclusion rests on something discarded.

The plugin declares EGM as a dependency in `plugin.json` (`{"name": "egm", "marketplace": "egm"}`), and the repository's `marketplace.json` lists `egm` under `allowCrossMarketplaceDependenciesOn`, which Claude Code requires before it will install a dependency from another marketplace. The reviewer used is EGM's comprehension reviewer, `egm:egm-comprehension`, which is built to answer whether a fresh reader can understand a document and runs with read-only tools and without the project's `CLAUDE.md`.

Claude Code does not document whether one plugin's skill can start another plugin's agent. This is the first thing the implementation verifies. If it cannot, the skill uses `agents/fresh-reader.md`, shipped in this plugin with the same restrictions (`tools: [Read, Grep, Glob]`, `omitClaudeMd: true`) and the same two inputs, and EGM stays available to the person through its own commands.
