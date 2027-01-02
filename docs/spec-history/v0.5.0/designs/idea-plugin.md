# Idea: a Claude Code plugin for tracking a thought and the reasoning through it

*   **Author:** Devon
*   **Status:** Implemented in release 0.1 (v0.1.0). Reviewed with EGM (round 1, stages 5–9 and a re-audit; round 2 on the full grammar, stages 5–9). Release 2 (v0.2.0) adds importing and consistency checks, designed in [`idea-import.md`](idea-import.md); the places in this document that release 2 changes say so and point there. The implementation plan and "Phase 0 results" below are release 1's record and are left as they were
*   **Date:** 2026-12-15
*   **Companion:** [`idea-grammar.md`](idea-grammar.md), the normative grammar of an idea

--------------------------------------------------------------------------------

## Overview

`idea` is a Claude Code plugin that keeps the reasoning behind a decision in a file, so a team can pick a problem back up without rediscussing it. An **idea** is one Markdown file per problem. It holds the problem statement and numbered entries of eight kinds: requirements (with a MoSCoW priority), assumptions, questions, options being weighed, insights, conclusions, risks, and everything tried and dropped. Every entry records where it came from: a person said it (`stated`), it was found in the repository or elsewhere (`discovered`), it was reasoned from other entries (`derived`), it was assumed (`assumed`), or it was taken from another document (`imported`).

The test the file must pass, the **re-entry test**: delete the conversation that produced it, and a person or agent reading only the idea file can state the problem, the current conclusions and the next open question. Every idea file carries this test as one sentence under its title, the **re-entry contract**.

The plugin has three parts:

*   **The writer**, `bin/idea`, a Python script that performs every change to an idea file: numbering, the header, the index and moving files. These are mechanical, so the agent does not reason about them; it writes the content and reads the writer's short JSON result.
*   **The skill**, which tells the agent how to work with ideas: when to propose one, how to write what it learned, when to move an entry, how to weigh options and track risks, and how to fork, close or check an idea.
*   **Hooks** that run at session start, on each user message and before file edits: they list open and stalled ideas, show the active idea, and refuse direct edits to idea files.

The design carries forward the "inquiry" model from TinkerBuild, a separate project of Devon's (see Additional Resources): the file shape, the entry kinds and the rules for when an entry may claim a kind. It does not carry forward TinkerBuild's workflow, orchestrator or story process, and it has no dependency on TinkerBuild. Besides `python3` 3.9+ and `git`, its one dependency is EGM, the Elephant-Goldfish Model plugin (`google/elephant-goldfish-model`), whose fresh-context reviewer checks that an idea file stands on its own.

### Terms

*   **Grammar**: what an idea is made of and the rules for changing it, defined in [`idea-grammar.md`](idea-grammar.md). The grammar owns those rules; this document owns the machinery that implements them (commands, hooks, index, settings, skill). Where this document mentions a grammar rule, it cites the section (`G§5`) rather than restating it.
*   **Writer**: `bin/idea`.
*   **Report**: what the agent sends the writer for one turn: new entries and directives (G§10). A **directive** is one line asking for a change to existing entries, such as a move.
*   **Allocated, live, standing**: an identifier is allocated once it has been used; live while it heads an entry; standing while it heads an entry that is not discarded (G§3, G§6).
*   **Close an idea**: end its active life, by *resolving* it (the person confirms the problem is answered) or *archiving* it (abandoned or superseded). A resolved idea stays in the ideas folder; an abandoned or superseded one moves into its `.archive/` subfolder. *Closing a risk* is a different thing: a report directive that retires one risk entry. This document always says "close a risk" for the second.
*   **History**: the table at the end of each idea that records every identifier that stopped being live, and where its content went.
*   **Idea standard**: `standards/idea-standard.md`, the plugin's written guide to the judgments the grammar leaves open (G§12).
*   **Fresh-reader check**: a review of one idea file, against the idea standard, by a reviewer that has seen nothing else.
*   **`resolves_into`**: a header field listing what the idea's thinking is for, such as `SPEC-014` or `docs/designs/retry.md`. The plugin uses it only to tell whether anything has come of an idea (the "nothing landed" signal).

## The Problem

Design reasoning lives in conversations, and conversations disappear. When someone later asks why a choice was made, the team either cannot answer or reconstructs the argument from scratch, sometimes re-proposing an option that was already rejected. Inside a single long session the same loss happens faster: when Claude Code compacts a conversation it keeps recent text and drops the reasoning behind it.

TinkerBuild kept "inquiry" files by hand on four problems. On those four problems the files caught a missing declaration in a workflow definition, a dropped retry policy, two conclusions that did not hold, and an entry-number collision. The same four problems also showed what fails when the files are kept by hand:

*   **The registry drifted.** The list of inquiries was meant to be generated from the files but was edited by hand; three of its four rows disagreed with the files they described, two of them by about a week.
*   **Counters came from memory.** How many times a file was updated, when it last made progress, and how often an entry moved were typed by the agent from memory, with no check against the file.
*   **Numbers collided.** Two separate failures: four agents writing one file at once produced eleven entries with clashing numbers; and, separately, the number counter and the integrity check disagreed about which numbers were already used, so a number was handed out a second time.
*   **Nobody else could use it.** There was no command to start one, no shape to fill in, and nothing outside TinkerBuild that would suggest it.

The proposed solution keeps the file and moves every mechanical part of it into code. The agent's judgment is spent only on judgment: what an entry says, what kind it has earned, and whether an idea is finished.

## Goals

*   **Re-entry from the file alone.** A reviewer given only an idea file and the idea standard can state the problem, the current conclusions and the next open question. Checked by the fresh-reader check.
*   **The whole grammar, through the writer.** Every kind, link, note and directive in `idea-grammar.md` can be recorded with `idea record`, and every invariant in G§11 is checked by `idea check` and enforced on every write.
*   **Writes go through the writer, and anything else is detected.** Claude's file-editing tools are refused on files in the ideas folder. A change made by any other means (for example a shell command) is reported at the next session start and by `idea check`, and the writer refuses to write over it until the person accepts or undoes it.
*   **No number is handed out twice within one checkout,** and every citation still resolves after an entry is moved, merged or pruned or a risk is closed (G§6). An idea is worked through one agent session at a time, so release 1 does not design for two branches changing one idea; if that happens, `idea check` reports the duplicate numbers.
*   **The index matches the files.** After every writing command, `index.yml` equals a fresh rebuild from the idea files; `idea check` fails when it does not.
*   **The whole life of an idea is supported without editing the file by hand:** open, record, fork, prune, close, restore, select, list and check.
*   **No answer is lost.** A question whose answer stops standing reopens, or, if it was pruned, comes back (G§5); the writer's result names each one so the agent tells the person.
*   **Closing is the person's decision.** No rule decides when an idea is done. Before closing, the agent shows the person what is still open (questions, risks that are not closed, conclusions failing a `must` requirement), so the person closes knowingly. Nothing on that list blocks archiving; from release 2, resolving waits for the consistency checks and for every open conflict to be settled (`idea-import.md`, "Gates").
*   **Session start lists what matters.** Active ideas are offered for selection; stalled ideas are listed with the reasons they tripped; files changed outside the writer are reported. The session-start context stays under 2,000 characters.
*   **The active idea is shown on each message** by a notice the writer produces, which adds nothing to the model's context.
*   **Configuration lives in Claude Code plugin settings:** the ideas folder, how eagerly ideas are opened, whether the agent reports what moved, and the size budget.
*   **Missing Python is reported once.** Without `python3` 3.9 or later, the user sees one message at session start saying the plugin is inactive, and no hook prints errors.

## Non-Goals

*   **Importing existing documents into an idea.** Not in release 1, where the agent can still record a single claim from a document with `imported` provenance. Release 2 adds it: an import is staged in a file the person approves before it is merged, and may create entries of any kind ([`idea-import.md`](idea-import.md)).
*   **Resolving contradictions.** In release 1 a `contradicts` link records a conflict between entries, and settling it is ordinary reasoning, not a feature. From release 2 a recorded contradiction is an open conflict: confirming a conclusion and resolving the idea are refused until one side is settled, and a side in a resolved idea is settled with a take-down ([`idea-import.md`](idea-import.md), OQ7 and OQ9).
*   **Routing conclusions into other documents.** The `Conclusions` section is the output; other tools may read it.
*   **Any TinkerBuild process:** workflows, orchestrator, spec index, stories or acceptance criteria.
*   **Enforcing judgments in code.** Whether an insight has enough evidence, a conclusion was confirmed, an option really meets a requirement or a risk is mitigated enough stays a judgment (G§12), written in the idea standard and checked by the fresh-reader check.
*   **A threshold for "this entry moves too often."** Moves and thrash are counted and shown; no number triggers anything until real use shows what a bad number looks like.
*   **Blocking shell commands that write idea files.** They are detected afterwards (see Goals).
*   **A configuration file committed to the repository.** Settings are per user for now; revisit when ideas may be stored outside a repository.
*   **Concurrent work on one idea across branches or people.** An idea is worked through one agent session at a time, and the repository is only the first place ideas are stored. Duplicate numbers after a merge are detected, not repaired.
*   **Detecting a second ideas folder.** Teams leave the default or agree on one; code review catches strays.
*   **A reviewer of this plugin's own.** EGM's reviewer is used; a reviewer of our own is on the roadmap.
*   **Windows.** Release 1 supports macOS and Linux.

## Open Questions

*   **EGM as a hard dependency: decided.** Devon decided on 2026-12-15 that EGM stays a required dependency. Phase 0 showed that while EGM is not installed, Claude Code does not load this plugin at all (no hooks, no skill), so the README adds EGM's marketplace before this one. See "Phase 0 results".
*   **Idea-specific reviewers on EGM (direction, not release 1 scope).** Devon would rather build on EGM, for example a reviewer persona or standard made for idea files, than build reviewers of our own. Release 1 passes this plugin's idea standard to EGM's comprehension reviewer, which is the smallest form of this. A dedicated idea reviewer for EGM is in [`docs/roadmap.md`](../roadmap.md) for release 3; release 2, which covers importing and consistency checking, moved it there.

## Critical User Journeys (CUJs)

### CUJ 1: Capture the reasoning on a hard problem

*   **Given**: the plugin is enabled with `creation: suggest`, and no idea covers the problem Devon starts discussing.
*   **When**: the discussion turns up a requirement, two options and an open question; the agent proposes opening an idea; Devon says yes; the agent opens it and records what was found.
*   **Then**: `.ideas/IDEA-001.md` exists with the fixed skeleton; the requirement, the two options (each addressing the question) and the question are filed under their sections, each numbered and tagged with where it came from; the header shows `update_count: 1`; `.ideas/index.yml` lists IDEA-001 as `active`; IDEA-001 is selected; Devon sees "Active idea: IDEA-001 — <title>" on his next message.

### CUJ 2: Pick the work back up in a new session

*   **Given**: IDEA-001 and IDEA-002 are active; IDEA-003 has had four reports since its last progress.
*   **When**: Devon starts a new Claude Code session in the repository.
*   **Then**: the agent offers IDEA-001, IDEA-002 and IDEA-003 to continue, and lists IDEA-003 as stalled because its questions are frozen. Once Devon picks IDEA-001, the agent reads only that file and states the next open question without the earlier conversation.

### CUJ 3: Change your mind without losing the trail

*   **Given**: IDEA-001 has conclusion CN-4 resting on assumption A-2, and CN-4 answers question Q-3.
*   **When**: A-2 turns out false; the agent records invalidating A-2 and demoting CN-4 back to a question.
*   **Then**: A-2's content is now D-3 under `Discarded`, with the body line `Invalidated: <reason>`; CN-4's content is now Q-9 under `Open questions`, still showing `*rests on:* A-2`; the History table has two rows forwarding A-2 to D-3 and CN-4 to Q-9; `movements` went up by two; Q-3 is back under `Open questions` with a `reopened` note, and the writer's result names it; `idea check` passes and lists Q-9 as resting on a discarded entry (information, not a failure).

### CUJ 4: Close an idea and find its reasoning later

*   **Given**: IDEA-001 has conclusions, one open question that deserves its own problem, an open risk, and an insight that no conclusion used.
*   **When**: Devon forks the open question into a new idea; tells the agent the problem is answered; the agent shows what is still open (the forked question and the open risk); Devon agrees the one-line summary it proposes; the agent resolves IDEA-001.
*   **Then**: IDEA-002 exists with the line `*forked from:* Q-7 in IDEA-001` under its title; IDEA-001's `Resolution` section holds the date and the summary, a line listing Q-7 as left open (forked to IDEA-002), and a line listing the risk as not closed; the unused insight is still in `Insights`; IDEA-001 has `status: resolved` and stays at `.ideas/IDEA-001.md`; the index still lists it with its title and status.

### CUJ 5: Weigh options against requirements and track a risk

*   **Given**: IDEA-004 has a `must` requirement R-1, a `should` requirement R-2, a question Q-1, and two options O-1 and O-2 addressing Q-1.
*   **When**: the agent records that O-1 meets R-1 and R-2, that O-2 fails R-1, and a risk RK-1 threatening O-1. Devon chooses O-1; the agent asks him to confirm, then records promoting O-1 to a conclusion, confirming it, answering Q-1 with it, killing O-2 and setting RK-1 to `mitigated` with the reason Devon gives.
*   **Then**: O-1 is now CN-1 with its `meets` links and a `confirmed by` note; O-2 is now D-1; Q-1 is under `Resolved` with `*answered by:* CN-1`; RK-1 still threatens O-1, which `idea check` follows forward to CN-1, and has a `state: mitigated` note; `idea check` reports no warning, because no conclusion fails R-1. Had Devon chosen O-2, `idea check` would show the warning that CN-1 fails a `must` requirement, and resolving would list it.

## Technical Plan (Architecture)

### Shape of the plugin

This repository is both the plugin's source and its marketplace.

```text
ideator/                                  repository root and marketplace
├── .claude-plugin/marketplace.json       lists the plugin; allows EGM's marketplace
├── plugins/idea/                         the plugin as installed
│   ├── .claude-plugin/plugin.json        manifest: settings, dependency on EGM
│   ├── bin/idea                          the writer (Python 3.9+, standard library)
│   ├── lib/idea/                         the writer's modules
│   ├── hooks/hooks.json                  SessionStart, UserPromptSubmit, PreToolUse
│   ├── hooks/run.sh                      checks for python3, then calls bin/idea
│   ├── skills/idea/SKILL.md              how the agent uses ideas
│   ├── standards/idea-standard.md        judgments and the reviewer's checklist
│   └── templates/idea.md                 body skeleton of a new idea
└── tests/                                tests (not shipped in the plugin)
```

The split: anything mechanical is done by the writer, and anything that needs judgment is done by the agent following the skill.

```text
 person ⇄ agent ──(skill)──► bin/idea ──writes──► .ideas/IDEA-NNN.md, .ideas/index.yml
                                     └──writes──► plugin data folder (digests, active idea)
 hooks ────────────────────► bin/idea ──reads──► idea files, index, plugin data folder
```

### Who implements each part of the grammar

| Grammar part | Writer | `idea check` | Skill | Idea standard and fresh-reader check | Hooks |
|---|---|---|---|---|---|
| Statuses and lifecycle (G§2) | `open`, `fork`, `resolve`, `archive`, `restore`; moves files between folders | invariant 2 | asks the person before closing | — | lists active ideas |
| File format, escaping (G§9) | parses and renders; escapes body text | invariant 1 | never edits files | — | edit guard |
| Kinds and provenance (G§3) | files entries in their sections; an `imported` new entry must be an insight or an assumption (release 1; from release 2 an import may create any kind, through a staging file, and `record` refuses imported claims) | invariants 1, 10 | chooses the kind and provenance | whether the kind is earned; `stated` says only what was said (release 1; release 2's reviewer no longer judges it) | — |
| Requirements and priority | `prioritize`; default `must` | — | asks the person before setting or changing a priority | whether the priority is right | — |
| Options | `addresses`; choose (`O`→`CN`), reject (`O`→`D`) | invariant 7 | records alternatives as options; sends `answer` with a choice | whether an option is a real candidate | — |
| Risks | `threatens`, `mitigates`, `risk` directives | invariant 7; reports risks whose targets are gone | asks the person before `accepted` | whether a risk is mitigated enough | count of open risks at session start |
| Links (G§4) | checks "Allowed on" and "Points to" when written; sets aside the targets of `kills` and `supersedes` | invariants 4, 7, 9, 11; warning and information items, across ideas | chooses links | whether links make sense | — |
| Notes (G§3) | appends dated notes | invariant 7 | asks the person before `confirm` | whether a conclusion was really confirmed | — |
| Changes and preconditions (G§5) | applies or refuses | invariants 5, 6, 8 | decides what moves | — | — |
| Identity and History (G§6) | numbering, History rows, following forward | invariants 3, 4, 5 | cites by identifier | — | — |
| Counters (G§7) | updates the header | invariant 6 (`movements`) | — | — | stalled ranking reads them |
| Resolution (G§8) | writes `Resolution` lines | — | shows what is open, agrees the summary | — | — |
| Reports and application (G§10) | the record algorithm | — | writes reports; `--reconcile` | — | — |
| Judgments (G§12) | — | — | follows the standard | all of them | — |

### What is shared and what is local

| Data | Where | Shared through git? |
|---|---|---|
| Idea files | `<ideas folder>/IDEA-NNN.md`; abandoned and superseded ones in `<ideas folder>/.archive/` | yes |
| Index | `<ideas folder>/index.yml`, rebuilt from the idea headers only | yes |
| Ignore file | `<ideas folder>/.gitignore`, containing `.lock` | yes |
| Write lock | `<ideas folder>/.lock` | no (ignored) |
| Digests of files as the writer last wrote or adopted them | plugin data folder, `digests.json` | no (per user) |
| Active idea | plugin data folder, `active.json` | no (per user) |
| Settings | Claude Code plugin settings | no (per user) |

Nothing in a committed file depends on one checkout or one user. The plugin data folder is `${CLAUDE_PLUGIN_DATA}`, which Claude Code keeps per user across plugin updates and deletes when the plugin is uninstalled. It is `~/.claude/plugins/data/idea-<marketplace>` for an installed plugin and `~/.claude/plugins/data/idea-inline` for one loaded with `--plugin-dir` (Phase 0), so a `--plugin-dir` session does not share digests or the active idea with an installed copy.

### The idea file

An active or resolved idea is `<ideas folder>/IDEA-NNN.md`; an abandoned or superseded idea is `<ideas folder>/.archive/IDEA-NNN.md` (G§2). Ideas are cited by ID, never by path; the writer finds the file by trying both locations.

The exact form of the file is G§9. In short, the header is front matter of eleven `key: <JSON value>` lines in a fixed order (JSON is also valid YAML, so no YAML parser is needed), whose fields and update rules are G§7: `id`, `title`, `status`, `opened`, `updated`, `last_progress`, `update_count`, `reports_since_progress`, `movements`, `resolves_into`, `budget_lines`. `reports_since_progress` is one field beyond the ten TinkerBuild's ADR-011 fixed; it lets the "questions frozen" signal count reports instead of comparing dates. The body is the title line, an optional `*forked from:*` line, the re-entry contract, and the sections `Problem`, `Requirements`, `Assumptions`, `Open questions` (with a `Resolved` subsection), `Options`, `Insights`, `Conclusions`, `Risks`, `Discarded`, `Resolution` and `History`.

TinkerBuild's `resolve` relation is called `answered by` here, because "resolve" names closing an idea.

### The writer: `bin/idea`

`bin/idea` is a Python 3.9+ program using only the standard library. Every subcommand:

1.  takes an exclusive `fcntl.flock` on `<ideas folder>/.lock` (writing commands only);
2.  reads the files it needs, and for each file it will write, checks that the file has not been changed outside the writer (below);
3.  checks the request against the grammar and the rules below, and checks every file it is about to write against the invariants of G§11;
4.  writes each changed file to a temporary name and renames it into place, rebuilds the index the same way, and records the new digests;
5.  prints one JSON object on stdout (shapes below) and exits 0. A refusal prints `{"ok": false, "error": "...", "hint": "..."}` and exits 1, and nothing is written. A usage error (unknown subcommand, bad or missing arguments) exits 2 with argparse's message on stderr.

**Global options.** Options before the subcommand: `--dir <ideas folder>` and `--state <plugin data folder>`, absolute paths required by every subcommand except `hook`, and `--default-budget N`, required by `open` and `fork` unless they are given `--budget`. There are no defaults: a missing or relative path exits 2 with the hint "use the command prefix from the session-start context". The session-start hook gives the agent that prefix with all three filled in (see Hooks), so the writer and the hooks always use the same folders. The repository root is the git top level of the ideas folder, or of its nearest existing parent before the first idea is opened. Outside a git repository the `HEAD` comparison and the "nothing landed" signal are skipped.

| Subcommand | Arguments | Result |
|---|---|---|
| `open` | `--title T --problem TEXT` `[--resolves-into R]…` `[--budget N]` | New idea, selected. |
| `record` | `IDEA-NNN` `[--reconcile]`, report on stdin | Applies the report (G§10). |
| `fork` | `IDEA-NNN --from Q-n --title T [--problem TEXT] [--budget N]` | New idea forked from a question, selected. |
| `fork` | `--repair IDEA-MMM` | Adds a missing `*forked to:*` line to the source of IDEA-MMM. |
| `resolves-into` | `IDEA-NNN` and one of `--add VALUE`, `--drop VALUE` | Updates `resolves_into`. Dropping an absent value is refused. |
| `retitle` | `IDEA-NNN [--title T] [--problem TEXT]` | Updates the title (header and `#` line) and/or replaces the `Problem` text. |
| `budget` | `IDEA-NNN --lines N` | Updates `budget_lines`; N ≥ 100. |
| `prune` | `IDEA-NNN --entries Q-a,Q-b` | Removes answered questions into History. |
| `resolve` | `IDEA-NNN --summary TEXT` | Closes as `resolved`. |
| `archive` | `IDEA-NNN --status abandoned --reason TEXT`, or `IDEA-NNN --status superseded --by IDEA-MMM --reason TEXT` | Closes without resolving. |
| `restore` | `IDEA-NNN` | Back to `active`; moves the file out of `.archive/` if it is there. |
| `adopt` | `IDEA-NNN` | Accepts a file changed outside the writer, if it satisfies the invariants of G§11. |
| `select` | `IDEA-NNN` or `--none` | Sets the active idea for this repository. |
| `status` | (none) | Active ideas, stalled ranking, outside changes. Writes nothing. |
| `check` | `[IDEA-NNN]` | Failures, warnings and information. Writes nothing. |
| `reindex` | (none) | Rebuilds `index.yml`. |
| `hook` | `session-start`, `prompt` or `pre-tool` | Hook entry points; read hook JSON on stdin. |

Release 2 adds the staging commands (`stage`, `record IMPORT-NNN`, `drop`, `replace`, `merge`, `discard`), the check commands (`review-bundle`, `findings`), `record --repair`, and the global options `--session`, `--persona`, `--no-auto-check` and, on `stage` and `record`, `--report PATH` ([`idea-import.md`](idea-import.md), "The writer: staging, changing and merging" and "The commands").

Release 4 adds `undo` ([`idea-undo-and-reviewers.md`](idea-undo-and-reviewers.md), "The commands"). Release 5 adds `sources` and `passages`, the second of which prints text for a person and not JSON; `--source` and `--file` on the commands that read a source; and `migrate` for every earlier form ([`idea-sources.md`](idea-sources.md), "The commands"). It removes `--persona`, which release 4 only ignored.

**Refusals common to all commands.** On a closed idea every writing command is refused except `restore`, and `archive --status superseded` on a resolved idea (G§2). `select` is refused unless the idea is active. `archive --by` must name another existing idea, which may be in any status. `open`, `fork`, `retitle`, `resolve` and `archive` refuse free text that breaks G§9's rules (no ` · `, one line).

**Results.** Every success has `"ok": true` and `"id"`. Beyond that:

```jsonc
{"ok": true, "id": "IDEA-001", "selected": true}                                    // open, fork
{"ok": true, "id": "IDEA-001", "assigned": {"I-new1": "I-1", "RK-new1": "RK-1"},
 "moved": {"A-1": "D-1", "CN-1": "Q-2"}, "reopened": ["Q-1"],
 "readded": [{"id": "Q-6", "from": "Q-3"}], "progress": false,
 "warnings": ["CN-2 fails R-1, a must requirement"],
 "budget": {"lines": 1043, "budget": 1000, "prunable": ["Q-4"]}}                   // record
{"ok": true, "id": "IDEA-001", "pruned": ["Q-4"]}                                    // prune
{"ok": true, "id": "IDEA-001", "status": "resolved", "left_open": ["Q-7"],
 "risks_not_closed": [{"id": "RK-1", "state": "open"}, {"id": "RK-2 in IDEA-005", "state": "mitigated"}],
 "fails_must": [{"entry": "CN-2", "requirement": "R-1"}]}                           // resolve
{"ok": true, "id": "IDEA-001", "status": "abandoned", "path": ".ideas/.archive/IDEA-001.md"} // archive, restore
{"ok": true, "ideas": [...], "stalled": [...], "outside": ["IDEA-002"]}              // status
{"ok": true, "problems": [{"idea": "IDEA-001", "entry": "Q-2", "severity": "failure",
  "code": "illegal-note", "message": "..."}]}                                        // check
```

`budget` is `null` while the file is within its budget; past it, `prunable` lists the questions `prune` would accept, and an empty list means the agent suggests forking or closing instead. In `status`, each idea has `id`, `title`, `path`, `last_progress`, `open_questions`, `open_risks`, `movements` and `thrash`, and each stalled idea also has `signals`. Release 2 adds `imports` to `status`, and to each idea `open_findings`, `open_conflicts`, `uncovered`, `check`, `persona_missing`, `finding_ids`, `conflicts` and `lost_check` ([`idea-import.md`](idea-import.md), "The hooks"). `check` exits 1 when any problem has severity `failure`, and 0 when there are only `warning` and `info` problems. Comments (`//`) above are for this document only.

**Recording a report.** `record` applies a report exactly as G§10 describes, in its eight steps, and refuses the whole report on any error, naming the report line and the rule. Everything G§10 "Who may send what" lists is refused unless `--reconcile` is given: directives that change the file, `kills` and `supersedes` links, and the person's decisions (`confirm`, priorities, accepting a risk). To check a link or an answer that points into another idea, `record` reads that idea's file (active or archived) under the same lock; a missing idea is a refusal. On each report it also re-checks this idea's questions answered from other ideas, and reopens any whose answer no longer stands (G§5). The result names every reopened and re-added question, so the agent can tell the person, and `progress` says whether the report counted as progress (G§7).

**`--reconcile`** is a guard against accidents, not a security boundary. Only the agent that has read the whole idea file passes it, because only it can judge what should move; a report assembled from elsewhere (for example pasted from a subagent's findings without reading the file) is sent without it and can only add. Subagents do not call the writer: they return their findings to the main agent, which sends one report per turn.

**Forking.** `fork` follows G§5. The new file is written first and the source second; if the second write fails, the new idea exists without the back link, `idea check` reports it (invariant 9), and `fork --repair IDEA-MMM` adds the missing line.

**Pruning.** `prune` accepts only questions whose answer stands (G§5), and adds a `pruned` History row for each.

**Closing.** `resolve` checks nothing about the entries: whether an idea is finished is the person's call (G§2). Before running it, the skill has the agent run `idea check IDEA-NNN`, show the person the questions still open, the risks not closed and the conclusions failing a `must` requirement, ask whether the idea is finished, and agree a one-line summary. Like `check`, `resolve` reads every idea, so risks elsewhere that threaten this idea's entries are listed. The writer writes the `Resolution` lines of G§8, sets `status` and rebuilds the index; the file stays where it is. `archive` writes an `abandoned` or `superseded` line and moves the file into `.archive/`; `restore` writes a `restored` line, sets `active` and moves an archived file back. Both follow the state diagram in G§2.

From release 2, `resolve` is gated: it is refused while the idea has an open conflict, and, in a session that keeps check records (`--session`), until a full consistency check has covered the idea (or the quick checks of the fixes of its findings stand in for one) and its findings, and other active ideas' findings on what its conclusions depend on, are resolved or dismissed. `archive` is not gated ([`idea-import.md`](idea-import.md), "Gates").

### The index

`index.yml` is rebuilt from the idea headers after every writing command, and by `reindex`. One line per idea, each a JSON object (valid YAML), ordered by number:

```yaml
# Generated by bin/idea from the idea headers. Do not edit; run `idea reindex`.
IDEA-001: {"title": "Retry policy for batch jobs", "status": "resolved", "opened": "2026-12-13", "resolves_into": []}
IDEA-002: {"title": "Idempotency keys for batch jobs", "status": "active", "opened": "2026-12-20", "resolves_into": []}
```

It holds only fields that change when the idea's identity or status changes, not on every report, so two branches that each work a different idea do not conflict on it. Where an idea lives follows from its status. Writing commands never read the index: it finds files by trying both folders, and the next idea number is one more than the highest number among idea files in both. So a merge conflict in `index.yml`, conflict markers and all, never stops the writer; the next writing command, or `idea reindex`, replaces it, and until then `idea check` and the session-start line report that it differs from a rebuild. Deleting an idea file by hand is reported by `idea check` when the committed index still lists it.

### Changes made outside the writer

After each write, the writer stores the file's SHA-256 hash in `digests.json` in the plugin data folder. A file is **changed outside the writer** when its content matches neither:

*   the stored hash (the user's own last write or adoption), nor
*   the version committed at `HEAD` (`git rev-parse HEAD:<path>` against `git hash-object <path>`), which covers teammates' changes arriving by `git pull` or merge.

`idea check` and the session-start hook report such files. Before writing a file, every writing command checks it the same way and refuses if it was changed outside the writer, with the hint "run `idea check IDEA-NNN`; if the change is wanted, run `idea adopt IDEA-NNN`, otherwise undo it". `adopt` checks the file against every invariant of G§11 (the per-idea checks, not the outside-change check, which the file fails by definition) and, if none fails, records its digest and rebuilds the index; the person decides, and the skill asks before adopting. A hand edit that is committed before anyone runs the writer matches `HEAD` and is not reported; `idea check` still validates every file's structure, so a malformed change is caught either way.

### Branches

Numbers are allocated within one checkout. An idea is worked through one agent session at a time, so release 1 does not design for two branches changing one idea. If it happens anyway, `idea check` reports two idea files claiming one ID, or one identifier heading two entries; the person fixes the file by hand and runs `idea adopt`. Automatic renumbering is on the roadmap.

### Integrity check

`idea check` reports, as **failures**: every invariant of G§11 that does not hold, including the cross-idea parts (citations `in IDEA-NNN`, fork links), for which it reads the other ideas; a file changed outside the writer; an index that differs from a rebuild; and an idea listed in the committed index with no file. It reports, as **warnings** and **information**, the items listed in G§4. Some G§4 items look across ideas (a risk elsewhere threatening an entry here; an answer from another idea that no longer stands), so `idea check` always reads every idea to find links pointing into the one it checks. With an ID it reports on that idea; without one, it checks every idea and the index.

### Hooks

`hooks/hooks.json` registers three hooks; each runs `"${CLAUDE_PLUGIN_ROOT}/hooks/run.sh" <name>`. `run.sh` checks `command -v python3` and `python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))'`. If either fails, the `session-start` hook prints `{"systemMessage": "idea plugin inactive: python3 3.9 or later not found"}` and every hook exits 0 with no other output. Otherwise it runs `python3 "${CLAUDE_PLUGIN_ROOT}/bin/idea" hook <name>` with stdin passed through.

Hooks find the repository root from the git top level of the hook input's `cwd` (or `cwd` itself outside git), the ideas folder from `CLAUDE_PLUGIN_OPTION_IDEAS_DIR` relative to that root, other settings from `CLAUDE_PLUGIN_OPTION_CREATION`, `CLAUDE_PLUGIN_OPTION_SUMMARIES` and `CLAUDE_PLUGIN_OPTION_BUDGET_LINES` (each falling back to its default under "Settings" when absent; release 2 adds `CLAUDE_PLUGIN_OPTION_CHECK_MODEL` and `CLAUDE_PLUGIN_OPTION_AUTO_CHECK`), and the data folder from `CLAUDE_PLUGIN_DATA`. Paths are compared after resolving symbolic links and `..`.

*   **SessionStart** (matcher `startup|resume|clear|compact`). Output:

    ```json
    {"systemMessage": "idea: 2 active, 1 stalled, 0 changed outside the writer",
     "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "<context>"}}
    ```

    The context gives: the command prefix to use (`python3 <plugin root>/bin/idea --dir <ideas folder> --state <data folder> --default-budget <budget_lines>`, with absolute paths); the `creation` and `summaries` settings; the selected idea, if any, with its path; up to 10 active ideas with title, last progress and the numbers of open questions, open risks and warnings; up to 5 stalled ideas with the signals they tripped, `movements` and thrash; any files changed outside the writer; and whether the index differs from a rebuild. On `compact` this re-tells the agent which idea it is working in after Claude Code compacts the conversation. Claude Code shows the `systemMessage` in grey under the session banner, prefixed with the hook's name: `SessionStart:startup says: idea: 2 active, …` (Phase 0). When the ideas folder does not exist, the context holds only the prefix, the settings and "no ideas yet", and there is no `systemMessage`.

    Release 2 changes this hook ([`idea-import.md`](idea-import.md), "The hooks"). When the hook input has a `session_id`, the prefix gains `--session <session_id>`, then `--persona <path>` when EGM's persona file is found, then `--no-auto-check` when `auto_check` is off. The settings line gains a second sentence, `Checks: check_model=sonnet, auto_check=true.` With a `session_id` and no persona file found, the context and the summary line warn that checks use the built-in reviewer brief, also when there is no ideas folder. The summary line gains the counts of imports waiting, open findings and open conflicts, and the context a check line under each active idea and a block of imports waiting.

    Release 4 drops `--persona` from the prefix ([`idea-undo-and-reviewers.md`](idea-undo-and-reviewers.md), "Removing EGM"). Release 5 adds one line, in the context and in the summary: the passages of repository files that the selected idea rests on and that have changed, each change once ([`idea-sources.md`](idea-sources.md), "Has a source changed?").
*   **UserPromptSubmit.** If an idea is selected for this repository: `{"systemMessage": "Active idea: IDEA-003 — Retry policy for batch jobs"}`. Otherwise no output. It adds nothing to the model's context. Claude Code shows it in grey under the person's message, not styled as an error, as `UserPromptSubmit says: Active idea: IDEA-003 — Retry policy for batch jobs`; Phase 0 confirmed this, and that the model does not see it. The `additionalContext` fallback the design held in reserve is not needed. From release 2 the notice adds the selected idea's open-finding and open-conflict counts when they are current ([`idea-import.md`](idea-import.md), "The hooks").
*   **PreToolUse** (matcher `Edit|Write|MultiEdit|NotebookEdit`). If `tool_input.file_path` (or `notebook_path`) resolves inside the ideas folder:

    ```json
    {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
     "permissionDecisionReason": "Idea files are written only by the idea writer. Use `idea record` (or another idea subcommand) instead."}}
    ```

    Otherwise no output. The agent receives the refused call as a tool error reading `PreToolUse:Edit hook error: <reason>` (Phase 0), so the reason must say what to do instead.

If a hook hits an unexpected error, it exits 0 so the user's session continues. The `pre-tool` hook then also prints `{"systemMessage": "idea: edit guard failed; this edit was not checked"}`, so a failed guard is visible rather than silent.

**Stalled ranking.** Only active ideas are ranked. Computed from headers and one `git grep`:

1.  **Nothing landed.** Applies once `update_count` ≥ 3. No tracked file outside the ideas folder mentions the idea's ID, and no `resolves_into` value that is a path (contains `/` or ends in `.md`) exists. Values that are not paths, such as `"SPEC-014"`, are not checked. IDs are found with one `git grep -h -o -E 'IDEA-[0-9]{3,}' -- . ':(exclude)<ideas folder>'`.
2.  **Never recorded.** `update_count` is 0 and `opened` is before today.
3.  **Questions frozen.** `reports_since_progress` ≥ 3: three reports in a row added no conclusion and answered no question. Reports that only weigh options, set priorities or change risk states count as no progress here; the signal means the questions are not moving, not that nothing happened.

Ideas are ranked by the number of signals tripped, then by `reports_since_progress`. The age of an idea never counts. `movements` and thrash (G§6) are shown beside each but do not rank.

### Settings

Declared under `userConfig` in `plugin.json`. Installing reports the options not yet set; they are set with `/plugin configure`, `claude plugin configure idea@ideator --values-stdin`, or `claude plugin install … --config KEY=VALUE`. They are per user. Claude Code enforces `options` and `min` when a value is saved.

**Unset settings have no variable.** Claude Code exports `CLAUDE_PLUGIN_OPTION_<KEY>` (the key upper-cased) to hooks only for an option the user has set; a declared `default` is shown in `/plugin configure` but never exported (Phase 0). So the hooks apply the defaults in the table below when a variable is absent, and treat a value they cannot use (for example a `budget_lines` below 100) the same way. Booleans arrive as `true` or `false` and numbers as decimal text.

| Key | Type | Default | Effect |
|---|---|---|---|
| `ideas_dir` | string | `.ideas` | Folder for ideas, relative to the repository root |
| `creation` | string: `off`, `suggest`, `auto` | `suggest` | `off`: open an idea only when asked. `suggest`: propose one when a problem looks worth tracking and wait for a yes. `auto`: open one without asking |
| `summaries` | boolean | `true` | After a turn that changed an idea, the agent says in one or two lines what moved |
| `budget_lines` | number, 100 or more | `1000` | Size budget given to each new idea |

Release 2 adds two settings, `check_model` (`sonnet`, `opus`, `haiku` or `inherit`; default `sonnet`), the model consistency checks run on, and `auto_check` (default `true`), the quick check in the background after each change ([`idea-import.md`](idea-import.md), "Settings").

`creation` and `summaries` steer the agent's judgment, so they reach it as text in the session-start context. Whether a problem deserves an idea is a judgment, which is why no script decides it.

**Re-entry cost.** Assuming 12 to 20 tokens per line of Markdown prose, an idea file at its 1000-line budget is roughly 12,000–20,000 tokens. The agent reads the selected idea's file once when it is selected and again after compaction; it does not re-read it on every message, because the writer's JSON result tells it what changed. The budget warning is the control on this cost.

### Active idea

`select` records the active idea for a repository in `active.json` in the plugin data folder, keyed by the ideas folder's absolute path (so two `ideas_dir` settings in one repository do not share a selection), under its own lock file in the same folder. It is per user and shared by all of that user's sessions in the same repository. `open` and `fork` select the new idea. A selection pointing at an idea that has since closed is cleared when read.

### The skill

`skills/idea/SKILL.md` can be invoked by the model (needed for `creation: suggest` and `auto`) and by the person as `/idea:idea`. It tells the agent:

*   to use the command prefix from the session-start context for every writer call, and never to edit an idea file directly;
*   when to propose or open an idea, by the `creation` setting;
*   to offer the active ideas with the `AskUserQuestion` tool when none is selected;
*   to read only the selected idea's file, and other ideas only by following a citation;
*   how to write a report: the form of G§10, placeholders, provenance, links, notes, every directive, and escaping; to send one report per turn; to pass `--reconcile` only after reading the whole file; and that subagents return findings to it rather than calling the writer;
*   how to use each kind: requirements with a priority (`won't` to drop scope, invalidation only when a requirement does not apply); alternatives as options that `address` a question; choosing an option as a promotion to a conclusion sent with an `answer` directive; rejecting one as a kill; risks that `threaten` entries, change state, and close as `closed` or `happened`; `kills` and `supersedes`, which set their targets aside; reframing an assumption as a question or a question as an option; answering a forked question with the conclusion of the idea it was forked to; `meets`, `fails` and `contradicts`;
*   that `confirm`, a risk state of `accepted`, and any priority are the person's decisions: it asks the person first, records the name they give, and sends them in a reconciling report;
*   to tell the person about every question the writer's result names as reopened or re-added, and every warning;
*   how to walk a person through forking, pruning on a budget warning, adopting an outside change, closing (showing what is still open, confirming the idea is finished, agreeing a one-line summary) and restoring; from release 2, closing also runs the full consistency check first, has the findings resolved or dismissed (the idea's own, and other ideas' on what its conclusions depend on), and offers to settle each open conflict, since `resolve` is gated ([`idea-import.md`](idea-import.md), "Gates", and the skill's "Closing and restoring");
*   to offer the fresh-reader check before closing an idea and whenever the person asks (release 1; release 2 replaces it with the consistency checks);
*   when `summaries` is `true`, to say in one or two lines what moved after each change.

The judgments live in `standards/idea-standard.md`, which the skill and the reviewer both read.

### Fresh-reader check

The skill starts a reviewer in a fresh context and gives it two absolute paths: the idea file and `${CLAUDE_PLUGIN_ROOT}/standards/idea-standard.md`. The reviewer writes nothing and returns findings, one per line, naming the entry, what is wrong and what would fix it. It checks the judgments of G§12: whether a newcomer can state the problem, the current conclusions and the next open question from the file alone; whether each entry has earned its kind; whether a `stated` entry says only what the person said; whether options really meet or fail the requirements they are linked to, and whether priorities look right; whether risks marked mitigated are; and whether links make sense. The agent passes the findings to the person; it does not apply them on its own.

Release 2 replaces this check with consistency checks ([`idea-import.md`](idea-import.md), "Keeping an idea consistent"): a quick check in the background after each change and a full check before confirming a conclusion, merging an import that confirms one, and resolving. The fresh-reader check on request becomes the full check. The reviewer no longer judges whether a `stated` entry says only what the person said.

**Reviewer.** The reviewer is EGM's comprehension reviewer, `egm:egm-comprehension`, a "naive reader" persona instructed to read with no prior context and to change nothing. The plugin declares EGM as a dependency, and the repository's marketplace allows EGM's marketplace, which Claude Code requires before installing a dependency from another marketplace. Phase 0 confirmed that this plugin's skill starts EGM's reviewer through the Agent tool and that the reviewer reads the standard from this plugin's folder. Both the standard and EGM's own persona file (which the reviewer reads first, from EGM's plugin folder) are outside the person's project, so Claude Code asks permission for each read unless the person has allowed it; the skill tells the person to expect up to two read prompts. Where no prompt can be answered (print mode), the reads are refused and the reviewer reports an incomplete review instead of findings; the agent passes that on rather than reviewing the file itself.

From release 2 the reviewer is a plain `general-purpose` subagent, not `egm:egm-comprehension`. The writer copies the standard and EGM's persona file into `.review/reviewer/` inside the project, with their source paths and SHA-256 in `reviewer.json`, and the reviewer reads only those copies and the bundle, so there are no read prompts and checks are complete in print mode. When EGM's persona file is not found, the reviewer reads the plugin's built-in reviewer brief instead, the check is marked "persona missing", and session start warns ([`idea-import.md`](idea-import.md), "The reviewer" and "Reviewer files").

## Risks & Mitigations

| Risk | Effect | Mitigation | Detection |
|---|---|---|---|
| Two branches allocate the same idea or entry number | Ambiguous citations after merge | Accepted for release 1: one session works an idea at a time; fixed by hand | `idea check` after merge; git conflict for same-named files |
| A shell command or another tool edits an idea file | Header or index out of step | Writer is the documented path; edit tools refused; the writer refuses to write over an outside change until it is adopted | Session start and `idea check` compare hashes with the user's last write and with `HEAD` |
| An outside edit is committed before anyone runs the writer | Not reported as an outside change | Accepted; structure is still validated | `idea check` invariants |
| The edit guard hook fails | A direct edit is allowed | Hook prints a visible warning | The warning; hash check at next session start |
| Python missing | Plugin inactive, edit guard off | One message at session start | That message |
| The agent drops the command prefix | Writes to the wrong folder | No defaults: commands without `--dir` and `--state` exit 2 | The exit 2 hint |
| Teammates set different ideas folders | Two indexes and number sequences | Accepted for release 1 (per-user settings, decided by Devon); teams agree a folder and code review catches strays | None in release 1 |
| EGM's marketplace not added | EGM is not installed automatically, and Claude Code does not load this plugin at all (no hooks, no skill) until it is (Phase 0) | README adds EGM's marketplace before installing; adding it afterwards also installs EGM | `claude plugin list` shows the plugin as failed to load, naming the dependency |
| The reviewer's reads are refused | Fresh-reader check returns no findings | The skill warns of the read prompts; the reviewer reports an incomplete review rather than guessing. From release 2 the reviewer reads only copies inside the project ("Reviewer") | The reviewer's report |
| Reports are refused often, now the grammar is larger | Tokens spent resending | The refusal names the line and the rule; the skill keeps reports small, one per turn | Refusal messages |
| One move reopens several questions | The agent loses track of what changed | The result lists `reopened` and `readded`; the skill tells the person | The result |
| A person's decision (confirm, accept, priority) is recorded without asking | The file claims agreement that was never given | The skill asks first; the fresh-reader check looks at confirmations and priorities | Fresh-reader check |
| A crash between the two writes of `fork` | New idea without back link | Write order fixed; `fork --repair` | `idea check` |
| A crash leaves `.lock` | Writes would block | Lock is an OS file lock (`fcntl.flock`), released when the process exits; the file's existence does not matter | None needed |
| Large idea files | High token cost on re-entry | Budget warning, prune, fork | Budget warning |
| Body text that looks like structure | Phantom entries or directives | Anchored patterns; writer escapes such lines (G§9) | Parser tests |

## Alternatives Considered

The alternatives behind the grammar's own choices (options as entries, MoSCoW priority instead of a Criterion kind, risks off the ladder) are in G "Choices made in this grammar".

### Alternative A: Keep ideas by convention, with no writer

*   **Pros**: Nothing to build beyond a skill and a template; works without Python.
*   **Cons**: Every number, date and counter would be typed by the agent; TinkerBuild's registry drifted, its counters had no check, and its numbers collided under exactly this arrangement. Mechanical bookkeeping also costs tokens every turn.
*   **Reason for Rejection**: Writes must be deterministic and must not spend the agent's reasoning where none is needed.

### Alternative B: No index

Each idea's header is the only record; listing reads every file.

*   **Pros**: Nothing to rebuild.
*   **Cons**: No single file shows every idea and its status, on GitHub or to an agent without the plugin; closed ideas' status cannot be seen without opening them.
*   **Reason for Rejection**: A rebuilt index gives that one-file view, and it cannot lose data, because it holds nothing the headers do not.

### Alternative C: The index as the source of truth

Titles and statuses live only in `index.yml`; files carry the body.

*   **Pros**: Status lives in one place.
*   **Cons**: An idea file would no longer stand alone; a bad merge of the index would lose data nothing could rebuild.
*   **Reason for Rejection**: It breaks the re-entry test, which reads one file.

### Alternative D: A gitignored, per-checkout index

*   **Pros**: No merges of `index.yml` at all.
*   **Cons**: No committed one-file view.
*   **Reason for Rejection**: The committed index holds only stable fields and is rebuilt by the writer, so a merge conflict in it is repaired by the next command.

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
*   **Cons**: One turn of thinking would be split across several writes, each counting as a report, which would distort the "questions frozen" signal; a choice made of a promotion and an answer could be half-applied.
*   **Reason for Rejection**: One report per turn keeps `update_count` meaning "turns that changed the idea", and applies the turn's changes together or not at all.

### Alternative I: A separate configuration file in the repository

*   **Pros**: Settings would be shared by the team.
*   **Cons**: Another file to read and validate; does not fit ideas stored outside a repository.
*   **Reason for Rejection**: Deferred by Devon until ideas may be stored outside a repository; the shared-folder risk is listed above.

### Alternative J: Show the active idea through the agent, a Claude Code mod or a status line

*   **Pros**: An agent-written banner sits inside the reply; a mod's band or a status line is always visible.
*   **Cons**: The agent can forget and spends tokens; mods are not available on every Claude Code surface; a plugin cannot install the main status line.
*   **Reason for Rejection**: A notice produced by the writer is deterministic and costs no tokens; Phase 0 showed the notice is displayed, so the agent banner is not used.

### Alternative K: An active idea per session

*   **Pros**: Two sessions in one repository could work on different ideas.
*   **Cons**: Needs the session's identifier in every writer call.
*   **Reason for Rejection**: Per user per repository is simpler, and two sessions in one repository on different ideas is not a case Devon has raised. On the roadmap.

### Alternative L: A mechanical closing rule

`resolve` would refuse until every open question and insight was answered, forked, promoted or dropped.

*   **Pros**: Nothing is left dangling.
*   **Cons**: Conclusions can stand while the problem is unfinished, and an insight no conclusion used is still true; forcing each into a final state is busywork that misrepresents the thinking.
*   **Reason for Rejection**: Devon's call: closing is a status the person confirms.

### Alternative M: A reviewer shipped in this plugin

*   **Pros**: No dependency; no cross-marketplace install step.
*   **Cons**: Duplicates EGM's comprehension reviewer, and its maintenance.
*   **Reason for Rejection**: Devon's call: depend on EGM, and build on it later (idea-specific reviewers) rather than beside it.

### Alternative N: Split a large idea across several files

*   **Pros**: No size pressure.
*   **Cons**: A reader would have to ask which file to open.
*   **Reason for Rejection**: Fork a separate problem instead.

### Alternative O: Let the writer overwrite outside changes

The writer would write over whatever is on disk and record the new digest.

*   **Pros**: No `adopt` command.
*   **Cons**: A shell edit followed by `idea record` in the same turn, the common sequence, would be accepted silently and never reported.
*   **Reason for Rejection**: The Goal is that outside changes are detected; refusing until the person adopts or undoes the change keeps that promise at the cost of one command.

## Non-Functional Requirements

*   **Security & Privacy**: No network calls. The writer reads the repository (idea files, the index, one `git grep`) and writes only inside the ideas folder and the plugin data folder. The edit guard narrows what the agent may edit; it never widens it.
*   **Performance**: The prompt hook reads `active.json` and one idea header and finishes in under 200 ms with 100 ideas. The session-start hook finishes in under 2 seconds on a repository of 100,000 tracked files.
*   **Concurrency**: Writing commands hold an exclusive `fcntl.flock` on `<ideas folder>/.lock`; each file is written to a temporary name and renamed into place.
*   **Platforms**: macOS and Linux; Python 3.9 or later.
*   **Rollout & Rollback**: Installed and removed like any plugin. Uninstalling deletes the plugin data folder (digests and active idea only). Idea files and the index stay in the repository as plain Markdown and YAML.

## Additional Resources

*   The idea grammar (normative for the parts of an idea, the file and the report format): [`idea-grammar.md`](idea-grammar.md).
*   TinkerBuild, repository `gr8routdoors/tinkerbuild`, branch `claude/spec-14-inquiry-support-kzlasm`:
    *   SPEC-014, "Inquiry End to End": `.tinkerbuild/specs/SPEC-014-inquiry-end-to-end/` (README.md, design.md)
    *   ADR-011, "The inquiry as durable knowledge substrate": `.tinkerbuild/architecture/ADRs/ADR-011-inquiry-as-knowledge-substrate.md`
    *   Entry rules: `.tinkerbuild/rubrics/inquiry-entries.md`
*   EGM, the Elephant-Goldfish Model plugin: `https://github.com/google/elephant-goldfish-model` (marketplace `egm`, plugin `egm`); a copy is vendored in this repository at `.claude/skills/egm/`. Its review stages are numbered 1–9; this document went through stages 5–9 twice.
*   Claude Code documentation: plugin manifest and `userConfig`, plugin dependencies, hooks, and plugin paths and data, at `https://code.claude.com/docs/en/plugins` and `https://code.claude.com/docs/en/hooks`.
*   Design brief for this document: `docs/designs/idea-plugin-brief.md`; review reports: `docs/designs/idea-plugin-reviews/` (round 1) and `docs/designs/idea-plugin-reviews/round-2/`, each starting with `consolidated_review_report.md`.

## Future Improvements

Tracked in [`docs/roadmap.md`](../roadmap.md).

--------------------------------------------------------------------------------

## Detailed Implementation Plan

Work proceeds in phases. Phases 1 to 5 each end with an exit test and leave the repository in a working state; Phase 0 records results, and Phase 6 is a checklist. Paths are relative to the repository root. Where a step says "per G§n", the grammar section is the specification and the step's tests must cover every rule and refusal in it.

### Phase 0: Prototypes

Run in a scratch directory outside the repository with `claude --plugin-dir <prototype> --plugin-dir .claude/skills/egm` (the vendored EGM copy; a fresh checkout of `google/elephant-goldfish-model` also works). Record each result under "Phase 0 results" at the end of this document (Modify) before Phase 1.

1.  **EGM reviewer from this plugin.** A minimal plugin declaring the EGM dependency, with a skill that starts `egm:egm-comprehension` through the Agent tool on a sample file, passing a standard from its own folder by absolute path. Pass if the reviewer starts and reads both files (permission prompts allowed). On fail: stop and take the result to Devon before Phase 1.
2.  **Per-message notice.** A `UserPromptSubmit` hook returning `systemMessage`. Pass if the text is shown to the user in the terminal and is not styled as an error. On fail: the prompt hook (step 19) returns the `additionalContext` fallback, and the skill tells the agent to begin replies with the banner it is given.
3.  **Installing with a cross-marketplace dependency.** From a local marketplace listing the plugin with the EGM dependency and `allowCrossMarketplaceDependenciesOn: ["egm"]`, run `claude plugin install idea@<local marketplace>` without having added EGM's marketplace. Record whether EGM is installed automatically. If not, the README lists `claude plugin marketplace add google/elephant-goldfish-model` before installing.
4.  **Platform names.** In the same prototype, confirm: the `CLAUDE_PLUGIN_OPTION_<KEY>` variable names hooks receive for each setting; that `CLAUDE_PLUGIN_DATA` is set for hooks and survives a plugin update; the `userConfig` schema used in step 24 (`type`, `options`, `min`, `default`, `title`, `description`); that a `systemMessage` from SessionStart is shown; that the skill is invoked as `/idea:idea`; and that `claude plugin validate` exists. Correct this document for any difference before Phase 1.

### Phase 1: File model and grammar tables

#### 1. `plugins/idea/lib/idea/__init__.py` (Create)

*   Empty package marker.

#### 2. `plugins/idea/lib/idea/clock.py` (Create)

*   `today() -> str`: the local date as `YYYY-MM-DD`, or the value of the environment variable `IDEA_TODAY` when it is set. Every date the writer writes comes from here, so tests can set the date.

#### 3. `plugins/idea/lib/idea/frontmatter.py` (Create)

*   `HEADER_FIELDS`: the eleven fields of G§7 in order, with their types. `read_header(text) -> (dict, body)` parses the `---` block line by line as `key: <JSON value>` and raises `SchemaError` on a missing, unknown or out-of-order field or a value of the wrong type. `write_header(dict) -> str` writes the fields in order with `json.dumps(value, ensure_ascii=False)`.

#### 4. `plugins/idea/lib/idea/grammar.py` (Create)

*   The rule tables of the grammar, as data: `PREFIXES` and the section of each; `LEGAL_MOVES` (G§5: operation → set of (from, to) pairs); `LINKS` (G§4: name → allowed-on kinds, points-to kinds, whether cross-idea targets are allowed); `NOTES` (G§3: note → kind it belongs on); `RECONCILING` (G§10 "Who may send what": the directives, links and new-entry notes that need `--reconcile`); `MOVE_OPERATIONS` (the five operations counted in `movements`).

#### 5. `plugins/idea/lib/idea/document.py` (Create)

*   The model, per G§9: `Idea` (header, title, `forked_from`, problem lines, sections, resolution lines, history rows); `Entry` (identifier, headline, provenance, body lines, and `tail`, a list of `Link` and `Note` in file order; for a question, whether it is in `Resolved`); `Link` (name, list of `(entry_id, idea_id or None)`); `Note` (kind, date, person, priority or state, reason, `answer_now`); `Provenance` (kind, source, `from` list, date); `HistoryRow`; `ResolutionLine`.
*   `parse(text) -> Idea` and `render(Idea) -> str`, with escaping and unescaping of body and problem lines and `\|` in History notes (G§9 "Escaping"). `render(parse(text)) == text` for every file the writer produces.
*   Queries, per G§3–G§6: `allocated`, `live`, `standing`, `next_number(prefix)`, `citations()` (the places G§4 "Citations" lists), `follow(ident) -> (end, path)` (the end is a live identifier, `-` or a dead end, and the path lists the operations passed), `answer_stands(q)`, `priority(r)` (latest `priority` note, else `must`), `risk_state(rk)` (latest `state` note, else `open`), `lineage(ident)` (the kinds an entry has been, from History), `thrash()` (G§6), `fails_must()`, `gone_risks()`, `resting_on_discarded()`, `contradicting_pairs()`. Queries that follow a citation into another idea take a `load(idea_id)` callback.

#### 6. `plugins/idea/templates/idea.md` (Create)

*   The body only, in `string.Template` syntax: `# $id — $title`, then `$forked_from` (empty, or the `*forked from:*` line and a blank line), the re-entry contract, `## Problem` with `$problem`, and every other section of G§9 in order, each holding `*(none yet)*`, with `### Resolved` under `## Open questions`. The header is written by `write_header`, not the template, because the title is quoted there and not on the `#` line.

#### 7. `tests/__init__.py`, `tests/helpers.py`, `tests/fixtures/` (Create)

*   `tests/__init__.py` inserts `plugins/idea/lib` into `sys.path`.
*   `tests/helpers.py`: `temp_repo()` (a context manager making a temporary git repository with an ideas folder and a state folder, and setting `IDEA_TODAY`); `set_today(date)`; `make_idea(**fields)` (builds an idea file text from a compact description); `run_cli(args, stdin="") -> (exit_code, json_or_none, stderr)` (runs `bin/idea` with the prefix for the temporary repository); `grammar_blocks()` (extracts the fenced code blocks of `docs/designs/idea-grammar.md` "Example" in order).
*   `tests/fixtures/`: `example-day2.md` (the example idea before the day-3 report: A-1, CN-1 answering Q-1 with `confirmed by`, R-1, `update_count: 2`), `example-day3-report.md` and `example-day3.md` (the report and the resulting file from the grammar's example).

#### 8. `tests/test_frontmatter.py`, `tests/test_grammar.py`, `tests/test_document.py` (Create)

*   Frontmatter: round trip; each schema error.
*   Grammar tables: every legal pair of G§5 is in `LEGAL_MOVES` and nothing else; each link's allowed-on and points-to sets match G§4.
*   Document: every production of G§9 parses; `example-day3.md` round-trips byte for byte; the fixtures equal the grammar document's example blocks (so the grammar and the tests cannot drift); escaped lines, including lines that look like headings, tail lines and `*(none yet)*`; tail lines kept in added order; `allocated`, `live` and `standing` with History rows; `next_number` after moves, merges, prunes and a closed risk; `follow` through moves, a merge, a prune and a closed risk; `answer_stands` after a demotion to `I` (stands) and to `Q` (does not); `priority` and `risk_state` defaults and latest-note rules; `lineage` and `thrash` for CUJ 3 and for a promote-demote-promote chain.

**Exit test:** `python3 -m unittest discover -s tests -t .` passes.

### Phase 2: Writer core and `record`

#### 9. `plugins/idea/lib/idea/report.py` (Create)

*   `parse_report(text) -> Report` per G§10: new entries with placeholders and their new tail lines, and the eight directive forms; accepts `->` for `→`. Errors carry the report line number and name the rule: unknown prefix, provenance kind, operation, link or note; a heading with a real number; a `D` new entry; a new tail line not allowed on the new entry's kind; a new entry with `imported` provenance that is not an insight or an assumption; an undefined placeholder; free text that breaks G§9.

#### 10. `plugins/idea/lib/idea/apply.py` (Create)

*   `apply_report(idea, report, reconcile, load) -> Result`, the eight steps of G§10 in order, raising `Refused(message, hint)` on the first failure. Implements each change of G§5 and its preconditions: move (with `as` headline, `Invalidated:`/`Killed:` body line, History note with `(was: …)`), merge, answer, link (checking "Allowed on" and "Points to" against the kind of the target as it is now, after following it forward; a cross-idea target is loaded with `load`), confirm, prioritize, risk state, close a risk; then reopen and re-add per G§5; then the counters per G§7; then the invariants of G§11 for this idea (by calling `check.check_idea`, step 10a). `Result` holds `assigned`, `moved`, `reopened`, `readded`, `progress` and `warnings`.

#### 10a. `plugins/idea/lib/idea/check.py` (Create)

*   `check_idea(idea, load) -> list[Problem]`: every invariant of G§11 for one idea (severity `failure`) and the items of G§4 (severity `warning` or `info`), following citations into other ideas with `load`. `Problem` has `idea`, `entry`, `severity`, `code` and `message`. Used by `apply.py`, `adopt` and, from Phase 3, `idea check`.

#### 11. `plugins/idea/lib/idea/store.py` (Create)

*   The five steps under "The writer" in one place: `with writing(ideas_dir, state_dir) as w:` takes the lock, `w.load(id)` reads a file and refuses if it was changed outside the writer, `w.save(idea)` writes atomically, and on exit rebuilds the index and records digests. Writes the ideas folder's `.gitignore` (one line, `.lock`) whenever it is missing. Commands: `open_idea`, `record`, `fork`, `fork_repair`, `set_resolves_into`, `retitle`, `set_budget`, `adopt`; refusals as in the Technical Plan.

#### 12. `plugins/idea/lib/idea/index.py`, `digests.py`, `state.py` (Create)

*   `index.py`: `build(ideas_dir) -> str` (the exact `index.yml` text, from headers of files matching `IDEA-[0-9]{3,}.md` in the folder and in `.archive/`), `write(ideas_dir)`, `find(ideas_dir, idea_id) -> path`, `next_idea_number(ideas_dir)`.
*   `digests.py`: `record(state_dir, paths, removed=())`, `changed_outside(state_dir, repo_root, path) -> bool`, using the stored hash and `git rev-parse HEAD:<path>` against `git hash-object <path>`.
*   `state.py`: reads and writes `active.json` under `<state dir>/active.lock`; `select` refuses a non-active idea; a selection of a closed idea is cleared on read. (`open` and `fork` select through it.)

#### 13. `plugins/idea/bin/idea` (Create, mode 755)

*   `#!/usr/bin/env python3`. Inserts `Path(__file__).resolve().parent.parent / "lib"` into `sys.path`; defines with `argparse` the global options (required, absolute) and the subcommands implemented so far, adding the rest in later phases; calls one library function per subcommand; prints the JSON result; exits 0, 1 or 2.

#### 14. Tests (Create): `tests/test_report.py`, `tests/test_record.py`, `tests/test_store.py`, `tests/test_index.py`, `tests/test_cli.py`

*   Report parsing: each directive form, `->`, each error above, escaped lines kept.
*   Record, the worked example: `record` of `example-day3-report.md` on `example-day2.md` produces `example-day3.md` byte for byte, with `IDEA_TODAY=2026-12-15`.
*   Record, by grammar part (each listed rule and refusal of G§5 and G§10):
    *   numbering: placeholders in order of first appearance; never reusing an allocated number, after a merge, a prune and a closed risk; a placeholder replaced in prose; a move and a new entry of the same prefix in one report;
    *   moves: each legal pair, including `reframed` (`A`→`Q`, `Q`→`O`); an illegal pair refused, including promoting a question; a requirement moved anywhere but `D` refused; a risk or discarded entry moved refused; a resolved question moved refused; `as` headline and the History note; discard body lines; a directive on an identifier that is no longer live refused with where its content went;
    *   merge: same kind only; resolved question refused; the removed tail dropped; not counted in `movements`;
    *   questions and answers: `answer` with a standing insight or conclusion, refused otherwise; an answer from another idea, and the question reopened on the next report after that answer stops standing; a question answered from another idea cannot be pruned; a superseded answer stands through its replacement; answer, reopen, answer again, reopen again; no reopen when a conclusion answer is demoted to an insight; a pruned question re-added; `reopened` and `readded` in the result;
    *   options: `addresses` a question or the idea's own ID, refused otherwise; choose (`O`→`CN`) with `answer` in one report; reject (`O`→`D`); put back (`CN`→`O`);
    *   requirements: `prioritize`, the `must` default, the same priority refused; `meets`/`fails` from an option or conclusion to a requirement, refused from other kinds and to other kinds;
    *   notes: `confirm` on a standing conclusion; `confirmed by` on a new conclusion; an imported conclusion without `confirmed by` refused; notes kept on a moved entry;
    *   risks: `threatens` any entry; each state change and the same state refused; `accepted` names a person; close a risk as `closed` (History row with `-`, citations follow to `-`) and as `happened` (History row to the caused entry, which may be new in the same report); a risk moved refused;
    *   set aside: a `kills` or `supersedes` link adds a `set aside` note to each target; a set-aside question is not open and not listed as left open; a target that is not standing refused; a link setting aside its own entry refused;
    *   links, one line per link of G§4: each allowed on its kinds and refused on others, each pointing to its kinds and refused otherwise (`supersedes` only to the same kind in the same idea; `kills` only to questions, options or insights; `mitigates` only to risks); a target followed forward to `-` (a closed risk) refused; `contradicts`; a cross-idea link to an existing entry, to an unallocated one (refused) and to a missing idea (refused);
    *   provenance: an `imported` new entry that is not an insight or an assumption refused;
    *   `--reconcile`: each item of G§10 "Who may send what" refused without it (including `confirm`, `prioritize`, `accepted`, `kills`, `supersedes`, and `confirmed by` or `priority` on a new entry); other entries and directives accepted without it;
    *   counters: `update_count`, `reports_since_progress` reset and increment, `last_progress` on a new conclusion, a promotion to `CN` and an answer; `movements`;
    *   budget: the warning with and without prunable questions.
*   Store: an outside change refused with the hint, then `adopt` (which rebuilds the index after a header edit), then the write accepted; `adopt` of a file that breaks an invariant refused; `fork` writes both files, the back link, and selects; forking a question twice or a resolved question refused; `fork --repair`; `resolves-into` add, drop and drop-absent; `open` writes `--problem` and selects; `retitle` changes the `#` line and the `Problem`; `fork` and `retitle` leave `update_count` unchanged; `--default-budget` used when `--budget` is absent; `budget` below 100 refused; `.gitignore` written once.
*   Index: rebuild equals stored; an index with conflict markers is replaced by the next write; next number after an archived idea.
*   CLI: the JSON shape of each result above; exit codes 0, 1 and 2; a missing or relative `--dir` exits 2 with the hint.

**Exit test:** all tests pass.

### Phase 3: Lifecycle and checks

#### 15. `plugins/idea/lib/idea/check.py` (Modify)

*   Add `check(ideas_dir, repo_root, state_dir, idea_id=None) -> list[Problem]`, which runs `check_idea` on one or every idea and adds the cross-idea checks (duplicate IDs, fork links both ways), outside changes, the index against a rebuild, and index entries with no file.

#### 16. `plugins/idea/lib/idea/store.py` (Modify)

*   Add `prune`, `resolve`, `archive` and `restore`, per G§2, G§5 and G§8 and the refusals under "The writer".

#### 17. Tests (Create): `tests/test_lifecycle.py`, `tests/test_check.py`, `tests/test_cujs.py`

*   Lifecycle:
    *   prune: refused for an unanswered question, a non-question, and a question whose answer no longer stands; allowed after the answer was promoted;
    *   resolve: lists open questions (with fork targets), risks not closed and conclusions failing a `must`, and still closes; the file stays in place;
    *   archive: both statuses; `--by` must name another existing idea; moves the file to `.archive/`; a resolved idea can be archived as superseded but not as abandoned;
    *   restore: from each closed status; moves an archived file back;
    *   every writing command refused on a closed idea except those allowed; `Resolution` lines exactly as G§9.
*   Check: one fixture per invariant of G§11 that breaks only that invariant; each warning and information item of G§4, including a risk whose only target was pruned; a merged branch with duplicate numbers; a shell edit (reported); a teammate's pulled change (matches `HEAD`, not reported); an index with conflict markers; an indexed idea with no file; a citation into another idea that holds, one into an idea whose entry is unallocated, and one into a missing idea; a risk in another idea threatening an entry here, listed by `check` and by `resolve`; exit codes.
*   CUJs 1, 3, 4 and 5 end to end through `bin/idea` in a temporary git repository. (CUJ 2 needs a live Claude Code session and is covered in Phase 6.)

**Exit test:** all tests pass.

### Phase 4: Status and hooks

#### 18. `plugins/idea/lib/idea/status.py` (Create)

*   `active(ideas_dir)` and `stalled(ideas_dir, repo_root)` implementing the three signals and the ranking under "Stalled ranking", with the exact `git grep` command given there; each idea's open questions, open risks, warnings, `movements` and thrash.

#### 19. `plugins/idea/lib/idea/hooks.py` (Create)

*   `session_start()`, `prompt()`, `pre_tool()` producing exactly the JSON under "Hooks"; caps of 10 active and 5 stalled ideas and 2,000 characters of context; the edit-guard failure message; the setting defaults when a `CLAUDE_PLUGIN_OPTION_*` variable is absent.

#### 20. `plugins/idea/hooks/hooks.json` and `plugins/idea/hooks/run.sh` (Create; `run.sh` mode 755)

*   `hooks.json`:

    ```json
    {"hooks": {
      "SessionStart": [{"matcher": "startup|resume|clear|compact", "hooks": [{"type": "command", "command": "\"${CLAUDE_PLUGIN_ROOT}/hooks/run.sh\" session-start"}]}],
      "UserPromptSubmit": [{"hooks": [{"type": "command", "command": "\"${CLAUDE_PLUGIN_ROOT}/hooks/run.sh\" prompt"}]}],
      "PreToolUse": [{"matcher": "Edit|Write|MultiEdit|NotebookEdit", "hooks": [{"type": "command", "command": "\"${CLAUDE_PLUGIN_ROOT}/hooks/run.sh\" pre-tool"}]}]
    }}
    ```

*   `run.sh`: POSIX shell, as described under "Hooks".

#### 21. Tests (Create): `tests/test_status.py`, `tests/test_hooks.py`, `tests/perf.py`

*   Status: each signal, including that a new idea trips none until its thresholds; ranking; age never counts; resolved ideas not ranked; `select` and its refusal through the CLI.
*   Hooks: each hook's JSON for sample inputs; each setting's default when its variable is absent and when its value is unusable; deny inside the ideas folder and allow outside, including a symlinked path; context caps; the guard-failure message; `run.sh` with `PATH` lacking `python3` prints only the session-start message.
*   `tests/perf.py` (run by the timing tests): generates 100 ideas and a repository of 100,000 tracked files in a temporary folder; the prompt hook under 200 ms and the session-start hook under 2 s.

**Exit test:** all tests pass.

### Phase 5: Skill, standard, reviewer and packaging

#### 22. `plugins/idea/standards/idea-standard.md` (Create)

*   Headings and content, adapted from TinkerBuild's `inquiry-entries.md` and G§12: "Evidence for an insight"; "Confirming a conclusion"; "Stated means only what was said"; "Each provenance kind"; "Requirements and priority"; "When an option is a real candidate, and judging meets and fails"; "Risks: mitigated enough, and who may accept one"; "Signs an entry has not earned its kind"; "The re-entry test"; "For the reviewer": the checks under "Fresh-reader check" and the output format (one finding per line: entry, problem, fix).

#### 23. `plugins/idea/skills/idea/SKILL.md` (Create)

*   Front matter `name: idea` and a description that triggers on design discussions, decisions, weighing options and returning to earlier reasoning. Body as listed under "The skill", with a short report example drawn from the grammar's example, and the steps for starting EGM's comprehension reviewer.

#### 24. `plugins/idea/.claude-plugin/plugin.json` (Create)

*   `name: "idea"`, `version: "0.1.0"`, `description`, `author: {"name": "Devon"}`, `license: "Apache-2.0"` (the repository's licence; the validator asks for author and licence), `dependencies: [{"name": "egm", "marketplace": "egm"}]`, and `userConfig` with the four settings: `ideas_dir` (`type: "string"`, `default: ".ideas"`), `creation` (`type: "string"`, `options: ["off", "suggest", "auto"]`, `default: "suggest"`), `summaries` (`type: "boolean"`, `default: true`), `budget_lines` (`type: "number"`, `min: 100`, `default: 1000`), each with `title` and `description`, as confirmed in Phase 0 step 4.

#### 25. `.claude-plugin/marketplace.json` (Create)

*   ```json
    {"name": "ideator",
     "owner": {"name": "Devon"},
     "allowCrossMarketplaceDependenciesOn": ["egm"],
     "plugins": [{"name": "idea", "source": "./plugins/idea", "description": "Track an idea and the reasoning through it."}]}
    ```

    The dependency itself is declared once, in `plugin.json`.

#### 26. `README.md` (Modify) and `.gitignore` (Create)

*   README: what the plugin does; install (`claude plugin marketplace add google/elephant-goldfish-model`, `claude plugin marketplace add gr8routdoors/ideator`, then `claude plugin install idea@ideator`, which installs EGM as a dependency; without EGM's marketplace the plugin does not load); the Python requirement; the four settings; a short example idea file.
*   `.gitignore`: `__pycache__/`, `*.pyc`.

**Exit test:** `claude plugin validate plugins/idea/.claude-plugin/plugin.json` and `claude plugin validate .claude-plugin/marketplace.json` pass.

### Phase 6: End-to-end verification

In a scratch git repository, with `claude --plugin-dir ./plugins/idea --plugin-dir .claude/skills/egm`, walk CUJs 1 to 5 and confirm:

*   the session-start line and the offer of active ideas appear;
*   the active-idea notice shows on each message;
*   a direct `Edit` of an idea file is refused with the guard's reason;
*   a `sed` edit of an idea file is reported at the next session start, and the next `idea record` is refused until `idea adopt`;
*   the agent asks before confirming a conclusion or accepting a risk;
*   `idea check` passes after each step;
*   the fresh-reader check asks for at most two read permissions, and with them refused reports an incomplete review;
*   the fresh-reader check, on an idea file with a conclusion that has `discovered` provenance, no `*rests on:*` line and no `confirmed by` note, returns a finding naming that conclusion; on the CUJ 4 file it returns no finding that names an entry.

### Verification Plan

*   **Build**: `python3 -m compileall -q plugins/idea/lib` and `python3 -m py_compile plugins/idea/bin/idea`; `claude plugin validate` on both manifests.
*   **Unit and integration tests**: `python3 -m unittest discover -s tests -t .`, under Python 3.9 and the newest Python 3.
*   **Coverage requirement**: every refusal and check named in this document or in G§3, G§4, G§5, G§10 and G§11 has a test that triggers it.
*   **End to end**: Phase 6.

## Phase 0 results

Run on 2026-12-15 with Claude Code 2.1.347 on Linux, in a scratch git repository outside this one. The prototype was a plugin `idea` in a local marketplace `ideator-proto` (`allowCrossMarketplaceDependenciesOn: ["egm"]`), declaring `dependencies: [{"name": "egm", "marketplace": "egm"}]` and the four settings, with three hooks that logged their input and environment and returned the JSON of "Hooks", and a skill that starts EGM's comprehension reviewer. Installs used a separate `CLAUDE_CONFIG_DIR`; the interactive checks were driven through `tmux`, the rest through `claude -p --output-format stream-json --include-hook-events`.

1.  **EGM reviewer from this plugin: pass, with permission prompts.** The skill started `egm:egm-comprehension` through the Agent tool and passed it the two absolute paths. The reviewer read EGM's persona file from EGM's plugin cache, the idea file, and the standard from this plugin's folder. It returned a marker word that only the standard contained, and a finding naming the conclusion that broke the standard's rule. Both the persona file and the standard are outside the project, so each read needs permission. In print mode, with no one to answer, both reads were refused and the reviewer reported an incomplete review rather than a verdict; with `Read` allowed, the review completed. *Spec changed:* "Fresh-reader check" now says the person should expect up to two read prompts; risk row and Phase 6 check added.
2.  **Per-message notice: pass.** The `UserPromptSubmit` `systemMessage` is shown under the person's message in grey (ANSI colour 246), not styled as an error, as `UserPromptSubmit says: Active idea: IDEA-003 — …`. Claude Code adds the `UserPromptSubmit says:` prefix. Asked to quote any text about IDEA-003 from its context, the model found none, so the notice costs no tokens. *Spec changed:* the `additionalContext` fallback is dropped from step 19 and the risks table; "Hooks" gives the displayed form.
3.  **Cross-marketplace dependency: EGM is not installed automatically.** With only this plugin's marketplace added, `claude plugin install idea@ideator-proto` succeeded with the warning `dependency "egm@egm" was not installed (no marketplace you have added lists it)`, and `claude plugin list` then showed `idea` as **failed to load**: no hooks and no skill, not only no reviewer. Adding EGM's marketplace afterwards (`claude plugin marketplace add google/elephant-goldfish-model`) installed EGM as a dependency on the spot, and `idea` loaded. Installing with EGM's marketplace already added installs both. Uninstalling `idea` leaves EGM installed and suggests `claude plugin prune`. Under `--plugin-dir`, the dependency is enforced the same way: `idea` alone fails with `dependency-unsatisfied`, and loading the vendored `.claude/skills/egm` beside it satisfies the dependency. *Spec changed:* README step 26 always adds EGM's marketplace first; risk row rewritten; the question whether a missing reviewer should disable the whole plugin, which Devon then decided: EGM stays a required dependency (see "Open Questions").
4.  **Platform names.**
    *   **Settings variables: `CLAUDE_PLUGIN_OPTION_<KEY>`, but only for options that are set.** With nothing configured, hooks received no `CLAUDE_PLUGIN_OPTION_*` variable at all, even though every option declares a `default`. Once saved, they received `CLAUDE_PLUGIN_OPTION_IDEAS_DIR=notes/ideas`, `…_CREATION=auto`, `…_SUMMARIES=false` and `…_BUDGET_LINES=500`. Booleans are `true`/`false`, numbers decimal text. *Spec changed:* "Settings", "Hooks" and step 19 have the hooks apply the defaults themselves.
    *   **`userConfig` schema: as designed.** `type`, `title`, `description`, `default`, `options` (on a string) and `min` (on a number) validate, and `claude plugin configure --json` shows them. Claude Code enforces `options` and `min` on save ("Creation must be one of: off, suggest, auto"; "Budget: It takes a number between 100 and ∞"). Installing does not prompt for values; it prints "4 userConfig options not yet set". *Spec changed:* "Settings" says how values are set.
    *   **`CLAUDE_PLUGIN_DATA`: set for every hook, and kept across an update.** It is `<config dir>/plugins/data/idea-ideator-proto` for the installed plugin; a file in it survived `claude plugin update` from 0.0.1 to 0.0.2. Under `--plugin-dir` it is `…/data/idea-inline`, a different folder. *Spec changed:* noted under "What is shared and what is local".
    *   **SessionStart `systemMessage`: shown** in the interactive terminal, in grey under the banner, as `SessionStart:startup says: …`. In print mode it produces no event, while `additionalContext` reaches the model in both modes.
    *   **Skill name: `/idea:idea`**, offered in the slash-command menu; the init event lists it as `idea:idea`.
    *   **`claude plugin validate` exists** and passed both prototype manifests. It warns when `author` is missing, and its plugin-directory checks ask for a README and a licence; this repository's root README and LICENSE count for a plugin in a sub-folder. *Spec changed:* step 24 adds `author` and `license`.
    *   **Hook input** has `cwd`, `hook_event_name`, `source` (SessionStart) and `tool_input.file_path` (PreToolUse) as designed. A `deny` reaches the model as a tool error reading `PreToolUse:Write hook error: <reason>`; the model reported the refusal and did not retry.

--------------------------------------------------------------------------------

*Drafted with EGM*

## Phase 6 results

Run on 2026-12-15 with Claude Code 2.1.347, `claude -p` in a scratch git repository, with the plugin and EGM loaded through `--plugin-dir`, `--permission-mode acceptEdits` and `--allowedTools "Bash(python3:*)" Read Glob Grep Agent`.

| Check | Result |
|---|---|
| Session start lists active, stalled and changed ideas | Pass: `idea: 1 active, 0 stalled, 0 changed outside the writer`; the context carries the command prefix and the selected idea |
| Agent offers an idea when the person frames a decision (creation `suggest`) | Pass: it answered, then asked whether to record an idea |
| `open` and `record` from a first report | Pass: R, Q, A, two O with `meets`/`fails`, RK; `idea check` clean |
| Active-idea notice on each prompt | Pass: shown as `UserPromptSubmit says: Active idea: IDEA-001 — …` |
| Direct Edit of an idea file | Pass: refused with the writer hint; the agent did not retry |
| Edit with `sed` outside the session | Pass: the next session start reports 1 changed; `record` refuses with the adopt hint; the agent asked before adopting |
| Person confirms an option as the conclusion | Pass: `move O-2 → CN` with `confirmed by: Devon`, Q-1 resolved, a History row; the agent left Q-2, RK-1 and O-1 for the person |
| Fresh-reader check (`egm:egm-comprehension`) | Pass: flagged an unconfirmed `discovered` conclusion and its unlinked question; the reviewer read EGM's persona and the standard, allowed by `Read` |

Found in Phase 6:

*   A command that sets a shell variable to the prefix (`P="python3 …"; $P check`) is refused by the permission check ("A variable in this command can't be checked before it runs"); the agent then used the full prefix. The skill tells the agent to use the prefix as given.
*   After `adopt`, the agent cannot see what the outside change was when `.ideas/` was never committed. The writer keeps only digests; storing a copy of the last written text for a diff is a possible later addition (not in release 1).
*   `check` run with a different `--state` folder reports every idea as changed outside the writer, because the digests are per data folder. This is expected; the prefix from session start always names the right folder.
*   `claude plugin validate` warns that claude.ai refuses plugins with files in `bin/`. Release 1 targets Claude Code, where the plugin loads; Devon decided to keep `bin/`, and a claude.ai build is in the roadmap's Backlog.

Implementation choices not spelled out above:

*   A headline containing ` · ` is refused, because that sequence separates the fields of a provenance line and of History notes.
*   A resolution that "fails a must" may name a requirement in another idea (`IDEA-NNN/R-n`).
*   History notes for `merged`, `closed` and `happened` rows take the form `reason (was: "headline")`, so a reader sees what the entry said after it is gone.
