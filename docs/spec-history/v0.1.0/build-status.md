# Idea plugin release 1: build status (2026-12-15)

Branch `claude/vigilant-davinci-7eedzn`, built from `docs/designs/idea-plugin.md` and `idea-grammar.md` at 63ac74a. Phases 0 to 6 are done.

## What works

*   **The writer** (`plugins/idea/bin/idea`, Python 3.9+, standard library only) handles every subcommand in the spec: `open`, `record` (all eight steps of the grammar's record algorithm, placeholders, reconciling reports, moves, History), `fork`, `fork-repair`, `resolves-into`, `retitle`, `budget`, `prune`, `open-items`, `resolve`, `archive`, `restore`, `adopt`, `select`, `status`, `reindex`, `check` (invariants 1–11 plus warnings), and `hook`.
*   **The hooks**:
    *   session start shows the summary line, the command prefix and the active ideas;
    *   each prompt shows the active-idea notice;
    *   PreToolUse refuses direct edits to idea files;
    *   edits made outside the writer are detected by digest and `HEAD` comparison.
*   **The skill and the standard** are in place, and the fresh-reader check calls EGM's `egm:egm-comprehension` reviewer.
*   **Packaging**: `plugin.json` (with the dependency on EGM and four settings), `marketplace.json`, and an install README. `claude plugin validate` passes.

## What was tested

*   **Unit and CUJ tests**: 143 tests, all passing on Python 3.13 and 3.9: `python3 -m unittest discover -s tests -t .`. The grammar's worked example reproduces byte for byte.
*   **Timing** (`IDEA_PERF=1`): the prompt hook takes 77 ms (limit 200 ms) and session start takes 555 ms (limit 2 s), measured with 100 ideas and 100,000 files.
*   **Phase 0 prototypes**: results are in the spec's "Phase 0 results" section, and the spec was corrected where the platform differed.
*   **End to end with real Claude Code**: every check passed. Results are in the spec's "Phase 6 results" section:
    *   the agent offers an idea, then opens it and records the first report;
    *   the active-idea notice appears on each prompt;
    *   a direct Edit is refused;
    *   a `sed` edit is reported at the next session start, and `record` is refused until `adopt`, which the agent asked before running;
    *   the person's confirmation is recorded as a conclusion;
    *   the fresh-reader check flags an unconfirmed discovered conclusion.

## Blockers and decisions for you

*   **EGM as a hard dependency**: Devon decided it stays required. In Phase 0, if EGM's marketplace is not added first, the idea plugin fails to load entirely, so the README adds EGM's marketplace first.
*   **Permissions in the end-to-end run**: auto mode refused `--dangerously-skip-permissions` for the nested `claude` runs, so the end-to-end run used `--permission-mode acceptEdits` with an allow-list instead. Interactive display was checked in Phase 0 only.
*   **The fresh-reader check needs read permission** for files outside the project. Without it, the reviewer reports an incomplete review, and in `-p` mode it cannot ask for permission.
*   **claude.ai**: `claude plugin validate` warns that claude.ai refuses plugins with files in `bin/`. The plugin loads in Claude Code; Devon decided to keep `bin/`, and the issue is in the roadmap's Backlog.
*   **The standard's source**: I had no access to TinkerBuild, so the standard is written from the grammar and the spec alone.
