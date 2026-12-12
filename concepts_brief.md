# Idea: a Claude Code plugin for tracking a thought and the reasoning through it

* **Author:** Devon
* **Date:** 2026-12-12

> Source: this brief carries forward the decisions in TinkerBuild's SPEC-014 ("Inquiry End to End") and ADR-011 ("The inquiry as durable knowledge substrate"), on branch `claude/spec-14-inquiry-support-kzlasm` of `gr8routdoors/tinkerbuild`. It keeps their ideas and drops their process: there is no TinkerBuild workflow, orchestrator, story breakdown or per-story acceptance criteria here. Items marked **[PROPOSED — needs Devon]** are defaults Claude chose because no answer exists yet.

## Overview

Teams keep rediscussing the same topics because the reasoning behind a decision lives in a conversation, and the conversation is gone the next time someone asks. An **idea** is one Markdown file per problem that holds that reasoning: the constraints, assumptions, open questions, insights, conclusions, and the options that were tried and rejected, each with where it came from. The test is the one ADR-011 set: delete the transcript, and an agent or person reading only the idea file can carry on at full quality.

The product is a standalone Claude Code plugin named `idea`. It gives an idea file a fixed shape, does every write to it through one program so the header and numbering stay correct, flags ideas that have gone quiet at session start, and closes an idea by settling every live entry into its Conclusions section or dropping it with a reason.

The target user is a developer or small team using Claude Code on a repository where design thinking spans more than one session.

## Analysis

**What carries over from TinkerBuild unchanged.**

- One file per problem, never split. If a file outgrows its size budget, the problem is split instead, because a reader who has to ask "which file?" has lost the re-entry guarantee.
- A YAML header with a fixed field set: `id`, `title`, `status`, `opened`, `updated`, `last_progress`, `update_count`, `movements`, `resolves_into`, `budget_lines`. Unknown fields are rejected. Dates live in the file, not in git, because squash-merging erases history.
- Statuses: `active`, `resolved`, `abandoned`, `superseded`. Any non-active status moves the file into an `.archive/` folder beside the live files, keeping its filename. Archiving can always be undone.
- Fixed body sections: `Problem`, `Constraints`, `Assumptions`, `Open questions` (with a `Resolved` table inside it), `Insights`, `Conclusions`, `Discarded`, `Resolution`, `Retired`, `Thrash log`.
- Entry types by prefix: `C-` constraint, `A-` assumption, `Q-` open question, `I-` insight, `CN-` conclusion, `D-` discarded. Each entry records its provenance: `stated`, `derived`, `discovered`, `assumed`, or `imported`. Entries link to others by named relations: `rests-on`, `kill`, `resolve`, `support`, `narrow`, `supersede`.
- Entry numbers are never reused, including after an entry moves or is collapsed, because other entries and other documents cite them.
- The maturity gradient has prices: an insight needs evidence from outside the reasoning that produced it; a conclusion needs a person's confirmation. These stay judgment, written down as rules, not enforced by code.
- Moving an entry (promote, demote, invalidate, merge, kill) is recorded like creating one: the entry is rewritten under its new section with a new ID, a row in `Retired` forwards the old ID, and `movements` goes up by one. A move that reverses an earlier move on the same entry is also written to the thrash log.
- Every write updates the header in the same operation (`updated`, `update_count`, `last_progress` when a conclusion lands or a question is answered, `movements`). Nobody types those numbers by hand.
- The stalled-idea scan ranks on three signals: nothing references it and nothing it promised exists; a seed never grown (`update_count` still 0); questions frozen (`updated` moves while `last_progress` does not). Age is never a signal. The movement count is shown but does not rank.

**What changes because there is no TinkerBuild around it.**

- **No orchestrator.** In TinkerBuild only the orchestrator writes an inquiry file. Here that role needs a new owner (see Key Decisions, single writer).
- **No destination map.** TinkerBuild routes each conclusion to an artifact declared by its workflow. Here conclusions stay in the idea file's `Conclusions` section, and that section is the output other tools draw from or hook into.
- **No project config file.** Settings come from Claude Code plugin settings (`userConfig` in `.claude-plugin/plugin.json`).
- **Delivery is solved.** TinkerBuild's commands sat in a `scripts/` folder that its upgrade path could not deliver to adopters. A plugin ships its own executables and hooks, so that gap disappears.

**Risks and objections found while carrying this over.**

1. **Plugin settings are per user, not per project.** Claude Code stores a plugin's `userConfig` answers in the user's own `settings.json`. A folder setting of `.ideas` therefore applies to every repository that user opens, and two teammates can disagree about where a repository's ideas live. This conflicts with "the idea tree belongs to the project". The draft must either accept that, or have the plugin also honour a value committed in the repository.
2. **"Show the open idea at the start of every response" has no direct hook.** Claude Code has no per-response hook. The closest mechanisms are: a `UserPromptSubmit` hook that injects the selected idea into context once per user message and tells the model to open its reply with a one-line banner (depends on the model following the instruction), or a plugin "mod" that draws a band above the prompt (shown by the interface, not in the chat text, and a newer feature not available on every surface).
3. **A hook cannot ask the user to pick from a list.** A `SessionStart` hook can only add context for the model (`additionalContext`) and show the user a short message (`systemMessage`). The pick itself has to be asked by the model, for example with its question tool, after the hook supplies the list.
4. **The single-writer rule is only as strong as its enforcement.** If the skill merely asks the model to use the plugin's command, the model can still edit the file directly and the header goes stale, which is the exact failure TinkerBuild documented. A `PreToolUse` hook that refuses direct `Edit`/`Write` on idea files would make the rule mechanical.
5. **Runtime dependency.** Hooks and the writer need an interpreter. Neither Python nor Node is guaranteed on every machine running Claude Code. This is a draft-time decision.

## Goals vs. Non-Goals

* **In-Scope Goals (v1, bare-bones but working):**
  * Open an idea: allocate the next number, write the fixed skeleton and header.
  * Record entries into an idea, numbered correctly, with the header updated in the same write.
  * Move an entry (promote, demote, invalidate, merge, kill) with its `Retired` row, counter bump, and thrash-log line for reversals.
  * Close an idea: every live entry is either in `Conclusions` or explicitly dropped with a reason, recorded in `Resolution`; status becomes `resolved`; the file moves to `.archive/`.
  * Archive as `abandoned` or `superseded` (the latter naming its replacement), and restore any archived idea.
  * A session-start hook that (a) flags stalled ideas ranked by the three signals, and (b) lists open ideas so the model can offer the user a choice of which one to work on.
  * Show the selected idea at the start of the agent's responses in chat.
  * Settings through Claude Code plugin settings: ideas folder (default `.ideas`), creation eagerness, per-turn summaries, size budget.
  * A person-facing skill that drives all of the above without the person hand-editing the file.
* **Out-of-Scope Non-Goals:**
  * Importing existing material into an idea (version 2).
  * Routing conclusions into other artifacts, or a role-to-artifact destination map. `Conclusions` is the output.
  * Any TinkerBuild workflow, orchestrator, spec index, or story/acceptance-criteria process.
  * A calibrated threshold for the movement signal (ADR-011 leaves it deliberately uncalibrated).
  * Pruning answered questions to stay under budget (v1 reports budget pressure only). **[PROPOSED — needs Devon]**
  * The fresh-reader check (see Key Decisions), pending Devon's decision.

## Alternatives Weighed

* **Keep TinkerBuild's role-to-artifact destination map for closing.** Rejected by author: there is no workflow to declare destinations, and other integrations can read the `Conclusions` section directly.
* **A custom project config file (like `.tinkerbuild/config.yaml`).** Rejected by author: use Claude Code plugin settings instead. (Note the per-user scope risk in Analysis item 1.)
* **Import of existing documents in v1.** Rejected by author for v1: ship a bare-bones working plugin first; import is version 2.
* **Leaving every write to skill instructions (convention, no single writer).** Rejected, carried from SPEC-014: the last time writes were left to convention, four agents wrote one file at once and produced eleven colliding entries, and hand-typed header counters drifted by about a week.
* **Splitting a large idea across several files.** Rejected, carried from ADR-011: it destroys the "read one file and you are current" guarantee.
* **Importing claims as conclusions marked unratified.** Rejected, carried from ADR-011 (relevant to v2 import): an import enters as insights and assumptions only.
* **A per-update history to measure "questions frozen" directly.** Rejected, carried from SPEC-014: comparing `updated` against `last_progress` already expresses it with no new state.

## Key Decisions & Staging for Next Steps

**Decided by Devon:**

1. **Folder:** configurable; default `.ideas/`. Archive at `.ideas/.archive/`.
2. **Configuration:** Claude Code plugin settings (`userConfig`), no custom config file.
3. **Closing:** conclusions stay in the idea file's `Conclusions` section; no destination map in v1.
4. **Startup hook:** yes. It flags stalled ideas and offers open ideas for selection; the selected idea is then shown on each response (see below).
5. **Scope:** import is version 2; v1 is a bare-bones working plugin.

**Further decisions and proposed defaults:**

6. **File naming (decided by Devon):** `IDEA-NNN-<slug>.md`, three-digit zero-padded number, lowercase hyphenated slug, e.g. `.ideas/IDEA-001-retry-policy.md`. Entry citations across files read `CN-3 in IDEA-001`.
7. **Single writer (decided by Devon):** a script the plugin ships does every write, deterministically, so the agent spends no tokens or judgment where none is needed. The agent's judgment is kept for what is actually judged: an entry's type, its wording, and whether an idea is finished. Proposed shape: a command in the plugin's `bin/` folder (for example `idea record IDEA-001 < report.md`) that the skill calls; a `PreToolUse` hook refuses direct `Edit`/`Write` on files under the ideas folder, so the rule is enforced rather than requested. Moves are allowed only from a caller holding the whole file (the main session), not from a subagent that never read it, matching SPEC-014's `--reconcile` rule.
8. **Settings and their defaults:**
   * `ideas_dir` (string, default `.ideas`). Decided by Devon: read from plugin settings for now, accepting that they are per user (Analysis item 1). A committed config file is revisited later, when ideas may be written somewhere other than a GitHub repository.
   * The defaults for the remaining keys are **[PROPOSED — needs Devon]**:
   * `creation` (string, options `off` / `suggest` / `auto`). ADR-011's default is `auto`; for a standalone plugin a user did not design, `suggest` is proposed so the plugin does not open files nobody asked for.
   * `summaries` (boolean, default `true`): report what moved in the idea each turn.
   * `budget_lines` (number, default `1000`): project-wide default, overridable in each idea's header.
9. **Registry [PROPOSED — needs Devon]:** no `index.yml` in v1. Open ideas are listed by reading the headers of files in the ideas folder; archived ideas are listed by filename only (ID and slug are in the name), so archives are still never opened to be listed. Next number = highest number seen in either folder plus one.

**Fresh-reader check, explained for Devon's decision:** In SPEC-014 this is a separate reviewer agent, the "inquiry verifier", that reads only the idea file — none of the conversation that produced it — and reports whether it stands on its own. It checks that a newcomer could answer "what is the next open question?" from the file alone, that each entry has earned its type under the evidence and confirmation rules, and that links between entries make sense. It cannot tell whether the problem was carved into the right concepts; it checks coherence, not correctness. It writes nothing; it returns findings a person acts on.

**Showing the selected idea (decided by Devon):** a `UserPromptSubmit` hook runs the plugin's script on each user message and returns a `systemMessage`, which Claude Code shows the user directly, e.g. "Active idea: IDEA-003 — retry policy". The script writes it, so it is deterministic and costs no model tokens. It appears once per user message as a notice, not inside the agent's reply; it is to be prototyped to confirm how it renders. Fallback, if the idea must appear inside the reply: the same hook adds context asking the model to open its reply with the banner. A plugin mod band and a user-installed status line were considered and not chosen.

**Carry into `/egm-draft`:** settle items 8–9 and the fresh-reader decision, choose the runtime for the writer and hooks (Analysis item 5).
