# Stage 5: Initial Zoom Out Review (round 2)

* **Target:** `docs/designs/idea-plugin.md` (full file, lines 1–630; feature spec 1–459, implementation plan 460–630)
* **Stage:** 5, Initial Zoom Out
* **Date:** 2026-12-15
* **Commit:** 72ad7bf
* **Reviewers:** egm-zoom-out (standard: zoom-out-standard), egm-inventive-catalyst (Mode: REVIEW)
* **GoldfishContext:** `docs/designs/idea-grammar.md`, `docs/roadmap.md`, `docs/designs/idea-plugin-brief.md`
* **Settled, not re-argued:** EGM is a hard dependency; closing is the person's call; branch collisions are only detected; resolved ideas stay in the main folder; the whole grammar ships in release 1.

## egm-zoom-out

**Context sufficiency:** passes. The Overview, The Problem and Goals state what is built and why (four failures of hand-kept TinkerBuild inquiry files), and the grammar is cleanly separated as the normative source.

**Verdict:** the core architecture is sound and minimal for what it promises: one deterministic writer, a derived index, a PreToolUse guard, judgment left to the agent and the fresh-reader check, EGM reused instead of a home-grown reviewer. No Blockers. Two Majors, both about the single-writer guarantee leaking at its edges.

**Code search:** the repository holds only documents and the vendored EGM skill (`.claude/skills/egm/`); there is no existing code to reuse. The design already reuses EGM's comprehension reviewer and the standard library (JSON-as-YAML front matter avoids a YAML dependency). No reinvention found.

### Major

1. **Outside-change detection is erased by the next writer call or by a commit.**
   *Scope:* "Changes made outside the writer"; "Branches" ("reported as an outside change until the next writer call"); Goals ("A change made by any other means ... is reported at the next session start and by `idea check`").
   *Rationale:* the writer updates `digests.json` after every write, and nothing says it compares the file with the stored digest before writing. So an agent that edits an idea with `sed` and then calls `idea record` in the same turn, which is the normal sequence, has its edit silently accepted: the new digest covers the shell edit, and nothing is reported at the next session start. The same happens across users: a hand edit that is committed matches `HEAD` for every teammate who pulls it. Hand-typed header counters drifting was the failure TinkerBuild documented, and the Goal says this case is detected. As written, it is detected only if the next thing that happens is a session start. *Simplest fix:* the writer runs `changed_outside` on each file before it writes it, and either refuses (hint: run `idea check`, then pass `--accept-outside-change`) or writes anyway and returns a warning in its JSON. One check in step 2 of "The writer", no new state. The commit case can stay a stated limitation.

2. **Built-in defaults for `--dir` and `--state` can create a second ideas folder and a second state folder without saying so.**
   *Scope:* Phase 2 item 10 ("defaults `.ideas`, `~/.claude/plugins/data/idea` and 1000 if absent"); "The writer: `bin/idea`" (the session-start hook gives the command prefix).
   *Rationale:* the design makes the session-start prefix the only route by which the writer learns the settings, because the agent's Bash calls do not get `CLAUDE_PLUGIN_OPTION_*` or `CLAUDE_PLUGIN_DATA`. Then the plan adds defaults that differ from what the hooks use. `~/.claude/plugins/data/idea` is a guess at `${CLAUDE_PLUGIN_DATA}`, which Claude Code names by plugin and marketplace. `.ideas` is wrong for any user who changed `ideas_dir`. If the agent drops the prefix once (for example after a partial compaction or in a subagent), writes go to the wrong folder, `select` writes an `active.json` the hooks never read, and every later write looks like an outside change. This is the split-brain the "same root rule" paragraph under Hooks is meant to rule out. *Simplest fix:* no defaults. A writing command without `--dir` and `--state` exits 2 with a hint to use the prefix from the session-start context. This also removes a question for Phase 0.

### Nit

3. **The Technical Plan repeats grammar rules that the grammar already owns.** "Forking", "Pruning", "Closing", "Integrity check" and the counter rules in "Recording a report" restate §5, §7, §8 and §11 of `idea-grammar.md`, which says "Where the design document and this one disagree, this one wins, and the design document is corrected." No drift was found at 72ad7bf, but each grammar change now needs two edits. Keep only what the plugin adds (write order, refusals, JSON results) and cite the section for the rule.
4. **The implementation plan lags the full grammar.** Phase 1 item 4 has "the nine sections each holding `*(none yet)*`" and placeholders `$id, $title, $opened, $budget_lines`. The grammar has ten empty-able sections plus `### Resolved`, and `open --problem` needs a `$problem` placeholder. Phase 1 item 3 parses entries as "identifier, headline, provenance, body lines, link lines", with no note lines (`confirmed by`, `priority`, `reopened`, risk states).
5. **"`link`" names two different things.** The `link` subcommand edits `resolves_into`. The `link` directive and operation (grammar §5, §10) add link lines to entries. Grammar §7's counter table and §2's state diagram use "link" for the subcommand. Rename the subcommand (for example `target` or `resolves-into`).
6. **One number is configured in four places.** The `budget_lines` setting, `--default-budget`, `open/fork --budget`, and the `budget` subcommand all set the size budget, and only the setting is needed for v1. Per-idea `--budget` and the `budget` subcommand are speculative until someone needs a different budget for one idea. The header field stays, because the grammar fixes it.
7. **`archived` in `index.yml` can be derived from `status`.** Grammar invariant 2 ties abandoned and superseded to `.archive/`. Drop the field.
8. **`thrash_count` is computed but never shown.** Phase 1 item 3 and the CUJ 3 test compute it, and grammar §6 says thrash is "shown beside the move count". The design's status, session-start context and `check` output never show it. Either show it next to `movements` in the stalled list or leave it out of v1.
9. **The lock and the committed `.gitignore` could live in the plugin data folder,** keyed by repository root, the same way `active.json` already works ("under its own lock file in the same folder"). That removes one committed file and the code that writes it "whenever it is missing". The trade-off is that two OS users sharing one checkout would not share the lock, which is unlikely.
10. **The document header is stale:** "Date: 2026-12-13", "reviewed (EGM stages 5–9 and one re-audit)", but the full-grammar change landed in 72ad7bf.

**Altitude check:** acceptable. Exact shell commands (`git grep` pattern, `run.sh` checks) and hook JSON appear in the Technical Plan, but they are interfaces, not helper internals. Function-level detail stays in the Detailed Implementation Plan.

## egm-inventive-catalyst (Mode: REVIEW)

Balanced areas, with no false compromise: a writer for mechanics and the agent for judgment; the index derived from headers rather than authoritative; one report per turn guarded by `--reconcile`; forking instead of splitting a file; entry kinds as judgment checked by a fresh reader; Python with a single "inactive" message; per-user active idea (deferred in the roadmap).

1. **Severity:** Major
   **Affected Scope:** "The index"; Alternative D ("merges are repaired by rebuilding, so the committed view costs nothing").
   **False Compromise:** the design accepts that `index.yml` changes on almost every write, because each line carries `updated` and `last_progress` and both move on every `record`. It calls the cost zero because a conflict can be fixed by rebuilding. But git treats changes to adjacent lines as one conflicting hunk. Two people on two branches working on *different* ideas (for example IDEA-004 and IDEA-005, which is not excluded by the one-session-per-idea non-goal) get a merge conflict in `index.yml` every time. Each conflict is a manual stop (`idea reindex`, then `git add`), not "nothing".
   **Proposed Resolution:** *Segmentation.* Split the volatile fields from the stable ones. The index keeps only what the one-file view needs and what rarely changes: `title`, `status`, perhaps `opened` and `resolves_into`. `updated` and `last_progress` stay in the headers, which `status` and the session-start hook already read. Ordinary writes then never touch the index; only open, retitle, close and restore do. Optionally add *Self-Service*: on session start, if `index.yml` has conflict markers, rebuild it and say so in the `systemMessage`.
   **Secondary Liabilities:** the GitHub one-file view loses recency, so "what moved lately" needs the plugin or the files. The self-service rebuild still leaves the person to `git add` the resolved file to finish a merge.

2. **Severity:** Nit
   **Affected Scope:** "Forking" ("if the second write fails ... `fork --repair IDEA-MMM` fixes"); Risks row "A crash between the two writes of `fork`".
   **False Compromise:** the design treats the non-atomic two-file write as something to repair by hand, so it adds a user-facing subcommand, a skill instruction and a check message for a crash window of two `rename` calls.
   **Proposed Resolution:** *Preliminary Action* and *Self-Service.* Write both temporary files under the lock before either rename. Then let any writer call on either idea, and `idea check`, add a missing `forked to` back link on its own: it is mechanical and idempotent, because the `forked from` line names the question exactly. `--repair` then leaves the CLI surface.
   **Secondary Liabilities:** a writer call can change a file it was not named for (the source idea), which must be visible in the JSON result and must hold the lock. `check` stops being purely read-only unless the repair stays in writing commands only.

The outside-change gap (egm-zoom-out finding 1) is the third place where the design accepts a passive "detect later" without examining it. The resolution offered there is *Blessing in Disguise*: the writer turns a detected outside edit into a refusal or a warning in its result, instead of absorbing it. Its liability is an extra hash and `git` call per written file, and one more refusal path for the skill to explain.
