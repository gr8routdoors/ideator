# Idea plugin release 2: build status (2026-12-16)

Branch `claude/vigilant-davinci-7eedzn`, built from `docs/designs/idea-import.md`, `idea-grammar.md` and `idea-plugin.md` as reconciled at `9ab6578`, then corrected by Phase 5 and by Devon's decisions on it, OQ23 included. Phases 0 to 5 are done; the copies in this folder are the final specs of the release, as they stood after those decisions.

## Each phase's exit test

| Phase | What it built or ran | Exit test | Result |
|---|---|---|---|
| 0 | Prototypes: a transcript import with release 1; quick and full checks on a 291-line and a 996-line idea; a background check in a real session; rerun on Sonnet | The decision rules of "Phase 0" in the spec | Run on 2026-12-15, rerun on Sonnet 2026-12-16; outcomes in the spec's "Phase 0 results", and the sections they contradicted revised |
| 1 | Grammar and the staging file's format: imported kinds, `also in` and `cite`, open conflicts, take-downs across ideas, `record --repair`, `stagingfile.py` | The full suite passes, release 1's tests unchanged apart from step 6's three changes | 219 tests, 1 skipped, all passing (at `0a0a437`) |
| 2 | Consistency checking: check records, bundles, findings, gates, lost checks, `--session`, `--persona`, `--no-auto-check`, `review-bundle`, `findings`, the hooks' counts | The full suite passes | 262 tests, 3 skipped without `IDEA_PERF`, all passing (at `4484484`) |
| 3 | Staging and merging: `stage`, `drop`, `replace`, `merge`, `discard`, Effects, blocked items, `--report`; the reviewer brief for a missing persona | The full suite passes | 322 tests, 5 skipped without `IDEA_PERF`, all passing with it (at `d603c5e`) |
| 4 | The skill, the standard, the CUJ tests, `plugin.json` 0.2.0 with `check_model` and `auto_check`, README and roadmap | The full suite passes; `claude plugin validate plugins/idea` and `claude plugin validate .` pass | 330 tests, 5 skipped without `IDEA_PERF`, all passing with it, on Python 3.13 and 3.9; both validations passed on Claude Code 2.1.348 with one warning (no icon) (at `293c0db`) |
| 5 | End-to-end runs with real Claude Code: CUJs 6–12, the checks the plan lists, reads outside the project, both ways of loading EGM, the targets | Each journey run at least once, and the results recorded | Every journey ran once (CUJ 11 also headless); results in the spec's "Phase 5 results". Three fixes, with 2 new tests: 332 tests, 5 skipped without `IDEA_PERF`, all passing with it, on Python 3.13 and 3.9. After Devon's decisions, one more change (below) with 3 new tests: 335 tests, 5 skipped without `IDEA_PERF`, all passing, on Python 3.13 and 3.9. Then OQ23's gates (below), with 37 new tests: 372 tests, 6 of them timing tests skipped without `IDEA_PERF`, all passing, on Python 3.13 and 3.9; with `IDEA_PERF=1`, all 372 pass on both |

## What works

*   **Importing.** The agent stages a source into a new or existing idea, shows a numbered summary with what it left out, applies keep, drop and change replies to the staging file, and merges only after the person's approval of the file as last shown; the receipt names every entry created and changed. Seen end to end with a 332-line transcript (35 items, merged as 33 entries) and with a wiki page read from a file.
*   **Consistency checks.** A quick check runs in the background after each change and caught every planted contradiction in Phase 5; the full check runs at the gates, in 12.5–26.0 s in the journeys and 69.6 s on a 996-line idea. Findings show in one line and as counts on every prompt; the gates refused merges and confirmations until they were settled. Since OQ23, a gate waits only on the findings about what it gates and everything that depends on, and the quick checks of the fixes stand in for another full check; built and tested, not yet run end to end.
*   **Conflicts and take-downs across ideas.** A new fact contradicting a resolved idea's assumption is recorded as an open conflict, which holds back confirmation; the take-down invalidated the assumption in the resolved idea and named the conclusion that rested on it.
*   **The reviewer** read only files inside the project in every Phase 5 check (126 reads, 42 reviewers), with no permission prompt. The hook found EGM's persona through `installed_plugins.json` when EGM was installed from a marketplace; with `--plugin-dir` it warned that the persona was missing and checks used the built-in brief.
*   **Headless runs** completed their checks and stopped before a confirmation, saying it waits for a person.

## Decisions, and what is not yet done

Devon decided on Phase 5's questions on 2026-12-16:

*   **OQ22, the quick check's cost: a known limit of this release.** As shipped it takes about 34,500 tokens on a 1,000-line idea, against the 25,000 target; 27,000 of that is fixed, mostly the `general-purpose` agent's own system prompt. Release 2 keeps that agent; the plugin's own lightweight reviewer agents are on the roadmap for Release 4.
*   **The lead's two Phase 5 judgment calls are kept:** the reviewer does not judge the person's recorded decisions against a source, and the gate's full check does not hold the conclusion being confirmed against it as unconfirmed.
*   **The main agent reads and deletes nothing outside the project.** The skill no longer asks it to read the standard in the plugin's folder (it carries the writing rules), and its temporary files go in the ideas folder's `.scratch/`, which the edit guard allows, git ignores and the writer clears. Built with tests; not rerun end to end.
*   **OQ23, gate rounds: decided and built.** In Phase 5 a merge or confirmation took three or four full checks, each raising new findings that all gated. Devon decided the rules: merge, confirm and resolve are the gates; each waits on the open findings about what it gates and every entry those items depend on, forward and backward links followed transitively, across ideas, each entry once, including findings recorded in other active ideas; every other open finding, and every open conflict, still blocks resolving, and open conflicts still block confirming; accepting a risk, priorities, take-downs, archiving and restoring stay ungated; and the quick checks of the fixes made after a gate's full check stand in for another full check under exact conditions. All eleven sub-questions are decided ("OQ23's sub-questions, as decided" in the spec). Built with tests (`tests/test_gates.py`); not rerun end to end.

Not yet done:

*   **Not run end to end:** OQ23's gates and the stand-in; resolving an idea; archiving one with an open conflict; the writer's `effects_changed` refusal at merge (the gate's full check saw each outside change first); macOS; `check_model` other than `sonnet`; the agent's use of `.scratch/`. Automated tests cover all but macOS and the model.
*   **Permissions in the end-to-end runs:** `--permission-mode acceptEdits` with `--allowedTools "Bash(python3:*)" Glob Grep Agent`, no `--dangerously-skip-permissions`; interactive permission prompts were not seen.

## Links in this folder

The specs' links to `idea-import-phase0/`, `idea-import-phase5/`, `../team-mind-brief.md` and `../spec-history/v0.1.0/` point at folders not copied here; they are in the living `docs/` tree.
