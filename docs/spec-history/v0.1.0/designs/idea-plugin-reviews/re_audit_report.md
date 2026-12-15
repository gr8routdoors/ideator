# Re-audit (implementation readiness + design critic)

* **Target:** design_draft.md revision 3 (commit 6a3bffd), now `docs/designs/idea-plugin.md`
* **Reviewer:** fresh-context subagent applying `implementation_readiness` and `design_critic` personas
* **Outcome:** all findings below were addressed in the next commit, except where noted.

## Status of earlier actions (R1–R19)

* Resolved: R1, R5, R6, R7, R8, R11, R12, R14, R15, R16, R17, R18.
* Superseded by Devon's decisions: R2 (branch collisions only detected), R4 (closing is the person's decision).
* Partly resolved, then completed after re-audit: R3 (placeholder heading grammar, Problem text, fork-origin line, History pipe escaping), R9 (resolved questions cannot be moved or forked; prune follows History forward), R10 (`fork --repair` in the subcommand table; exit codes), R13 (Phase 0 step 4 confirms platform names), R19 (escaping is now the agent's job in the report, stored unchanged).

## New problems found, and their fixes

1. The Problem section could not be written. Fix: `open --problem`, `retitle --problem`.
2. Placeholder headings had no grammar, and there was no way to add a link to an existing entry. Fix: a `-newK` heading pattern; headings with real numbers are refused; a `link` directive.
3. Escaping could not be decided. Fix: the agent escapes in the report; the writer stores lines unchanged; the parser unescapes.
4. Global flags and argparse disagreed. Fix: `--dir`, `--state` and `--default-budget` are top-level and come before the subcommand.
5. `budget_lines` never reached the writer. Fix: `--default-budget` is in the command prefix.
6. The fork link lived in prose, so it was not a citation. Fix: a `*forked from:*` link line; `citations()` no longer includes `Resolution`.
7. Prune did not follow moves. Fix: `*answered by:*` is followed forward through History.
8. The spec disagreed with the brief on thrash. Fix: the definition now counts only reversals, and the count is shown in `status` and in the session-start context; the rename of `resolve` to `answered by` is explained.

Nits fixed: the History definition; python3 and git named as dependencies, with behaviour outside a git repository; the empty `Resolved` placeholder; `.gitignore` written whenever it is missing; `--dir` is absolute; `resolves_into` values that are not paths are not checked; exit codes in one place; the dependency is declared only in `plugin.json`; a question can be forked only once; `fork`/`prune` do not count as reports; session-start output when no ideas folder exists.
