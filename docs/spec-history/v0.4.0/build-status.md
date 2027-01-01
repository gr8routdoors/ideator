# Idea plugin release 4: build status

Written on 2027-01-01, when `v0.4.0` was published, from the specs and release notes as they stood.

Release 4 was built from `designs/idea-undo-and-reviewers.md` and merged to `trunk` on 2026-12-21 at `9047b4f`, the commit `v0.4.0` tags. The copies in this folder are from the day it was published. The designs and the plugin are as at that commit, except that the release 4 design and the roadmap say what has happened to Phase 5 since.

*   **Phase 0** found that the check reviewer meets the bar on every set, on Opus.
*   **Phases 1 to 4** are built: the reviewers and their agents, EGM removed, the merge record and the quick undo, withdraw and correcting imports, the skill, the guide and packaging.
*   **Phase 5 has not run.** Devon decided on 2027-01-01 to release without waiting for it. It is an automated suite now (`e2e/phase5.py`), which the release workflow runs on later releases once the repository has a Claude token. A free part of it, that the plugin, its skill, both agents and the SessionStart hook load in real Claude Code, runs on every push and passes.
*   **Tests:** 583, 9 skipped without `IDEA_PERF=1`, passing on Python 3.9 and 3.13.

## Links in this folder

Links to the briefs, build notes and reviews of earlier releases point at files kept in [`../v0.3.0/designs/`](../v0.3.0/designs/) and [`../v0.2.0/designs/`](../v0.2.0/designs/). Links to the Phase 0 and Phase 5 folders, `idea-hostile-review-r4/`, `e2e/`, `releases/`, `team-mind-brief.md`, `spec-history/` and the repository's own files are to the living tree.
