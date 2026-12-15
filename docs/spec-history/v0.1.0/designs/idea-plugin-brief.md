# Idea: a Claude Code plugin for tracking a thought and the reasoning through it

* **Author:** Devon
* **Date:** 2026-12-12

> Source: this brief carries forward the decisions in TinkerBuild's SPEC-014 ("Inquiry End to End") and ADR-011 ("The inquiry as durable knowledge substrate"), on branch `claude/spec-14-inquiry-support-kzlasm` of `gr8routdoors/tinkerbuild`. It keeps their ideas and drops their process: there is no TinkerBuild workflow, orchestrator, story breakdown or per-story acceptance criteria here. Items marked **[PROPOSED — needs Devon]** are defaults Claude chose because no answer exists yet.

## Overview

Teams keep rediscussing the same topics because the reasoning behind a decision lives in a conversation, and the conversation is gone the next time someone asks. An **idea** is one Markdown file per problem that holds that reasoning: the constraints, assumptions, open questions, insights, conclusions, and the options that were tried and rejected, each with where it came from. The test is the one ADR-011 set: delete the transcript, and an agent or person reading only the idea file can carry on at full quality.

The product is a standalone Claude Code plugin named `idea`. It gives an idea file a fixed shape, does every write to it through one program so the header and numbering stay correct, flags ideas that have gone quiet at session start, and closes an idea when the person confirms it is finished, recording their summary.

The target user is a developer or small team using Claude Code on a repository where design thinking spans more than one session.

## Analysis

**What carries over from TinkerBuild unchanged.**

- One file per problem, never split. If a file outgrows its size budget, the problem is split instead, because a reader who has to ask "which file?" has lost the re-entry guarantee.
- A YAML header with a fixed field set: `id`, `title`, `status`, `opened`, `updated`, `last_progress`, `update_count`, `movements`, `resolves_into`, `budget_lines`. Unknown fields are rejected. Dates live in the file, not in git, because squash-merging erases history.
- Statuses: `active`, `resolved`, `abandoned`, `superseded`. `abandoned` and `superseded` move the file into the `.archive/` subfolder inside the ideas folder; `resolved` ideas stay in the ideas folder (decided by Devon, 2026-12-15), keeping its filename. Archiving can always be undone.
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

**Risks found while carrying this over, and how each is answered.**

1. **Plugin settings are per user, not per project.** Claude Code stores a plugin's `userConfig` answers in the user's own `settings.json`. A folder setting of `.ideas` therefore applies to every repository that user opens, and two teammates can disagree about where a repository's ideas live. This conflicts with "the idea tree belongs to the project". Answered: accepted for now (Key Decision 8); revisit a committed config file when ideas may live outside a repository.
2. **"Show the open idea at the start of every response" has no direct hook.** Claude Code has no per-response hook. Answered: a per-message notice written by the script (see "Showing the selected idea").
3. **A hook cannot ask the user to pick from a list.** A `SessionStart` hook can only add context for the model (`additionalContext`) and show the user a short message (`systemMessage`). The pick itself has to be asked by the model, for example with its question tool, after the hook supplies the list. Answered: the hook supplies the list; the model asks.
4. **The single-writer rule is only as strong as its enforcement.** If the skill merely asked the model to use the plugin's command, the model could still edit the file directly and the header would go stale, which is the exact failure TinkerBuild documented. Answered: a `PreToolUse` hook refuses the file-editing tools (`Edit`, `Write`, `MultiEdit`) on any path under the ideas folder (Key Decision 7). One gap remains: a shell command run through `Bash` (`sed -i`, `echo >>`) can still write the file, and parsing arbitrary shell to catch that is unreliable. The integrity check covers it after the fact: a header that disagrees with the body is reported as a hand edit.
5. **Runtime dependency.** Hooks and the writer need an interpreter, and Python is not guaranteed on every machine running Claude Code. Answered: Python 3, standard library only, with a check at session start (Key Decision 10). Every hook, not only the session-start one, must start with that check, because a hook that fails on a missing interpreter would otherwise print an error on every message.

## Goals vs. Non-Goals

* **In-Scope Goals (v1, bare-bones but working):**
  * Open an idea: allocate the next number, write the fixed skeleton and header.
  * Record entries into an idea, numbered correctly, with the header updated in the same write.
  * Move an entry (promote, demote, invalidate, merge, kill) with its `Retired` row, counter bump, and thrash-log line for reversals.
  * Close an idea when the person confirms it is finished (decided by Devon): no rule forces entries into a final state; conclusions can stand while the problem is unfinished, and an insight no conclusion used is still true and stays. The person's summary and any questions still open are recorded in `Resolution`; status becomes `resolved`; the file moves to `<ideas folder>/.archive/`.
  * Archive as `abandoned` or `superseded` (the latter naming its replacement), and restore any archived idea.
  * A session-start hook that (a) flags stalled ideas ranked by the three signals, and (b) lists open ideas so the model can offer the user a choice of which one to work on.
  * Show the selected idea on each response, as a notice the script writes.
  * Fork: open a new idea from an entry in an existing one, writing the link in both files in the same operation (decided by Devon).
  * Prune answered questions to stay under budget, only when the answer has been captured in another entry (Key Decision 11).
  * A fresh-reader check of an idea file, using the Elephant-Goldfish Model plugin (Key Decision 12).
  * A Python check at session start.
  * Settings through Claude Code plugin settings: ideas folder (default `.ideas`), creation eagerness, per-turn summaries, size budget.
  * A person-facing skill that drives all of the above without the person hand-editing the file.
* **Out-of-Scope Non-Goals:**
  * Importing existing material into an idea (version 2).
  * Routing conclusions into other artifacts, or a role-to-artifact destination map. `Conclusions` is the output.
  * Any TinkerBuild workflow, orchestrator, spec index, or story/acceptance-criteria process.
  * A calibrated threshold for the movement signal (ADR-011 leaves it deliberately uncalibrated).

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

1. **Folder:** configurable; default `.ideas/`. The archive is always a subfolder inside the ideas folder (`.ideas/.archive/` by default), never a folder at the repository root, so the plugin takes exactly one name in the root.
2. **Configuration:** Claude Code plugin settings (`userConfig`), no custom config file.
3. **Closing:** conclusions stay in the idea file's `Conclusions` section; no destination map in v1.
4. **Startup hook:** yes. It flags stalled ideas and offers open ideas for selection; the selected idea is then shown on each response (see below).
5. **Scope:** import is version 2; v1 is a bare-bones working plugin.

**Further decisions and proposed defaults:**

6. **File naming (decided by Devon):** `IDEA-NNN.md`, a three-digit zero-padded number and no slug, e.g. `.ideas/IDEA-001.md`; archived ideas keep the same name under `.archive/`. See item 9 for why. Entry citations across files read `CN-3 in IDEA-001`.
7. **Single writer (decided by Devon):** a script the plugin ships does every write, deterministically, so the agent spends no tokens or judgment where none is needed. The agent's judgment is kept for what is actually judged: an entry's type, its wording, and whether an idea is finished. Proposed shape: a command in the plugin's `bin/` folder (for example `idea record IDEA-001 < report.md`) that the skill calls; a `PreToolUse` hook refuses direct `Edit`/`Write` on files under the ideas folder, so the rule is enforced rather than requested. Moves are allowed only from a caller holding the whole file (the main session), not from a subagent that never read it, matching SPEC-014's `--reconcile` rule.
8. **Settings and their defaults:**
   * `ideas_dir` (string, default `.ideas`). Decided by Devon: read from plugin settings for now, accepting that they are per user (Analysis item 1). A committed config file is revisited later, when ideas may be written somewhere other than a GitHub repository.
   * The defaults for the remaining keys are **[PROPOSED — needs Devon]**:
   * `creation` (string, options `off` / `suggest` / `auto`). ADR-011's default is `auto`; for a standalone plugin a user did not design, `suggest` is proposed so the plugin does not open files nobody asked for.
   * `summaries` (boolean, default `true`): report what moved in the idea each turn.
   * `budget_lines` (number, default `1000`): project-wide default, overridable in each idea's header.
9. **Registry (decided by Devon): derived index.** The idea file's header is the truth. The script regenerates `<ideas folder>/index.yml` from every header, live and archived, on every write, and the integrity check fails if the file on disk differs from a fresh regeneration. One file shows every idea with its title and status. TinkerBuild's index drifted only because people maintained it by hand; with the script as the only writer, regeneration is free and deterministic. A merge conflict on `index.yml` is resolved by regenerating it, because it holds nothing that is not in the files. Rejected: no index (no single file shows every idea, and archived ideas' status is invisible without opening them); the index as the source of truth (an idea file would no longer stand alone, and the index could not be regenerated). Two branches allocating the same number is not a reason for or against any shape: the files collide either way and one must be renumbered.

   **No slug in the filename (decided by Devon).** Files are named by ID alone. With the index in place, the slug's one job, showing what a file holds when someone browses the folder, is done better by the index, which carries every idea's current title and status. A bare ID gives three things the slug cannot:
   * **Anyone can build the path from the ID.** An agent or person following `IDEA-004` opens `<ideas folder>/IDEA-004.md` directly, with no search and no index lookup, and without the plugin installed.
   * **Links are stable, even before the file exists.** A document can link `[IDEA-004](.ideas/IDEA-004.md)` and the link resolves on GitHub once the idea is opened. This is the case TinkerBuild hit when ADRs and specs were referenced before they were drafted.
   * **No stale names.** A slug is fixed at opening, but ideas get reframed; the title in the header and the index can change, and the filename never claims anything that can go out of date.
   The cost is that a plain folder listing shows only numbers; each file's first line and the index carry the title. References are still written by ID (`IDEA-004`, `CN-3 in IDEA-004`), and when one idea inspires another, the script opens the new idea and writes the link in the same operation.

10. **Runtime (decided by Devon):** Python 3, standard library only. A `SessionStart` hook checks for a usable `python3` first; if it is missing, it shows the user one message saying the plugin is inactive and why, and every other hook exits quietly instead of erroring.
11. **Pruning (decided by Devon, with a condition):** an answered question may be pruned only if its row in the `Resolved` table names the entry that captured the answer (an insight or a conclusion), and that entry exists and has not been discarded. Otherwise the prune is refused. The pruned question collapses to an index row that keeps its ID resolvable, as in SPEC-014. This guarantees an answer never disappears with its question.
12. **Fresh-reader check (decided by Devon: in v1, via EGM).** The plugin declares a dependency on EGM (`{"name": "egm", "marketplace": "egm"}` in its `plugin.json`). Claude Code installs a declared dependency automatically, but a dependency in another marketplace is allowed only if this plugin's marketplace lists it under `allowCrossMarketplaceDependenciesOn`. The plugin ships its own standard for what an idea must satisfy, and the check sends a fresh EGM reviewer the idea file and that standard. **To verify in a prototype:** Claude Code does not document whether one plugin's skill can start another plugin's registered reviewer (for example `egm:egm-comprehension`), or read another plugin's files. If it cannot, the result goes to Devon. No reviewer of this plugin's own is planned for v1 (decided by Devon: build on EGM, for example idea-specific reviewers or standards, rather than beside it).

**What the fresh-reader check is:** In SPEC-014 this is a separate reviewer agent, the "inquiry verifier", that reads only the idea file — none of the conversation that produced it — and reports whether it stands on its own. It checks that a newcomer could answer "what is the next open question?" from the file alone, that each entry has earned its type under the evidence and confirmation rules, and that links between entries make sense. It cannot tell whether the problem was carved into the right concepts; it checks coherence, not correctness. It writes nothing; it returns findings a person acts on.

**Showing the selected idea (decided by Devon):** a `UserPromptSubmit` hook runs the plugin's script on each user message and returns a `systemMessage`, which Claude Code shows the user directly, e.g. "Active idea: IDEA-003 — retry policy". The script writes it, so it is deterministic and costs no model tokens. It appears once per user message as a notice, not inside the agent's reply; it is to be prototyped to confirm how it renders. Fallback, if the idea must appear inside the reply: the same hook adds context asking the model to open its reply with the banner. A plugin mod band and a user-installed status line were considered and not chosen.

**Carry into `/egm-draft`:** settle the default values for the remaining settings (item 8) (forking is in v1, decided by Devon); prototype the per-message notice and cross-plugin access to EGM's reviewers.
