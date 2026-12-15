# Stage 7: Critic Review

* **Target:** design_draft.md, FeatureRange lines 1–387 (commit 18e33d7)
* **Reviewers:** egm-design (standard: feature-spec-standard), egm-structural (standard: feature-spec-standard), egm-style
* **Dispatch:** direct, general-purpose subagents reading the EGM persona files; single pass (uninterrupted mode)

## egm-design (1 Blocker, 13 Major, 7 Nit)

* 🔴 **B1 Identifiers collide across branches and worktrees.** L38, L365, L231, L11, L152. The lock only covers one working copy; two branches allocate the same IDEA or entry numbers; `reindex --accept-edits` rebuilds over the damage and nothing repairs it. Pick a strategy: non-colliding IDs, or post-merge duplicate detection plus a `renumber` repair writing `Retired` forwards; at minimum state the limit.
* 🟡 **M1 No Risks & Mitigations section** (required by the standard). Risks are scattered (L54, L62–63).
* 🟡 **M2 Rejections attributed to "the author" or to unlinked ADRs.** L301–351, L339, L357, L374. State the trade-off directly; D and E give a deferral, not a trade-off.
* 🟡 **M3 Digest scheme gives constant false alarms.** L227, L229. `git pull`, merge, rebase, checkout, `autocrlf` all count as hand edits; `index.yml` changes on every write and conflicts across branches; `--accept-edits` becomes reflex. Keep digests per user, or compare against the git blob.
* 🟡 **M4 No YAML parser in the Python standard library.** L156, L124, L227. Specify the subset and quoting, or use JSON for the index.
* 🟡 **M5 Structure parsed from free Markdown with no escaping rule.** L143–150, L181–186, L141. Body text like `**C-9 — …**` or `## Conclusions` can create phantom entries or directives. Define the grammar; consider "structured store, rendered Markdown" as an alternative.
* 🟡 **M6 Platform claims stated as fact without sources.** L156, L158, L238, L241, L253, L291, L367.
* 🟡 **M7 Stalled ranking flags new and healthy ideas.** L245–249. A new idea trips signals 1 and 2; any later non-progress write trips signal 3; initial `last_progress` undefined; `resolves_into` mixes IDs and paths.
* 🟡 **M8 Without Python the edit guard switches off.** L235, L37, L45. Do the path check in `run.sh`, or state it as an accepted risk.
* 🟡 **M9 Archiving moves the file, breaking predictable paths.** L122, L211, L314–315, L220–222. Keep files in one folder, or state that links are by ID through the index.
* 🟡 **M10 Per-user `ideas_dir` breaks shared idea data.** L261, L257, L55, L317–323. A teammate with a different folder gets a second index and number sequence, and their guard misses the other folder.
* 🟡 **M11 "Defined" mixes "allocated" with "live".** L152, L194. A directive on a retired ID passes validation; use `allocated()` for numbering and `live()` for directive targets, refusing retired targets with the forward named.
* 🟡 **M12 `--reconcile` is advisory but presented as enforcement.** L179. Say so, or require `--reconcile=<digest>` of the current file.
* 🟡 **M13 Token cost of re-entry not estimated.** L61, L264, L275, L364. A 1000-line file is ~15–30k tokens per read.
* 🟢 N1 Closing rule contradicts itself (L204 vs L211, CUJ 4, L164). N2 `update_count` after `open` (L71 vs L134, L246). N3 "Four places" double-counts (L152, L196). N4 `fork` not atomic across two files (L164, L365). N5 Behaviour past IDEA-999; bare `IDEA-001` gives false "landed" hits. N6 `.lock` and git. N7 Merge drops the duplicate's text (L188).

## egm-structural (1 Blocker, 5 Major, 10 Nit)

* 🔴 **Missing "Risks & Mitigations" section** required by the standard. Risks scattered (L54, L62, L231, L235, L238, L291, L366); some unmitigated (stale digest after an interrupted write, lock left after a crash).
* 🟡 Additional Resources (L371) and Future Improvements (L378) are H3s that fall under NFRs; make them H2.
* 🟡 Unlinked references used as rejection authority (L339, L357, L373–376).
* 🟡 Open Questions (L59–61) leave defaults open while the Settings table (L262–264) and CUJ 1 (L69) present them as settled.
* 🟡 Open Question L62 says the Technical Plan should not rely on cross-plugin reviewer access, but L289 already does.
* 🟡 `Resolved` subsection layout inconsistent (L152, L188, L196–199): table, entries or one-liners.
* 🟢 Heading names differ from the standard (Problem Statement, Proposed Architecture). Alternatives laid out inconsistently; B bundles two alternatives. "Rejected by author:" label is noise. EGM, TinkerBuild, SPEC-014, ADR-011 used before definition. Component count (L95) does not match the tree. Subcommand table misses `--accept-edits`, `--dir`, `--state`, `verify`. Header "Changed by" column and state diagram incomplete (`fork`, `retitle`, `budget`). Horizontal rules inconsistent. Same material repeated in Non-Goals, Alternative D and Future Improvements. `Retired` table columns never specified.

## egm-style (8 Major, 9 Nit)

* 🟡 Absolute guarantees the spec contradicts: "always right" (L32), "never drifts" (L39), "can never be handed out twice" (L152), "no way to change an idea's body without updating its header" (L177), given shell writes (L54, L229).
* 🟡 "The plugin stands alone" (L17) vs the EGM dependency (L101, L289).
* 🟡 TinkerBuild evidence described differently: "about a week" moved from registry rows (L27) to counters (L300); collision cause given as concurrent writes (L29) and as counter/checker disagreement (L152).
* 🟡 Unsupported effectiveness claims: "showed that the practice works", "would otherwise have been … shipped", "often" (L21, L23).
* 🟡 Token claims inconsistent: L15 overstates; L364 contradicts L238.
* 🟡 CUJ 2 uses "several updates" (L75) while L247 defines a date comparison.
* 🟡 Lifecycle verbs "close", "resolve", "archive" overlap (L40, L122, L168, L87–89).
* 🟡 "Reverses an earlier move" defined to include first moves (L188).
* 🟢 Unmeasurable goal wording ("full quality", "useful and quiet", "obvious and harmless"); "stays fast" (L245); comparative judgments in Alternatives (L314, L322, L344); fallback trigger "does not work in practice" untestable (L238); repeated statements (L62/L291, L112/L266, L42/L211); filler words (L32, L211, L237); platform behaviour without sources (L156, L158, L241, L253, L289, L367); data-flow label (L117); several names for one thing (script / `bin/idea` / writer / `idea` command; fresh-reader review / check / `verify`).
