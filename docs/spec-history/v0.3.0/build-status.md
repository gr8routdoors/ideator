# Idea plugin release 3: build status

Written on 2027-01-01, when `v0.3.0` was published, from the specs, build notes and release notes as they stood at the end of the build.

Release 3 was built from `designs/idea-hostile-review.md`, and merged to `trunk` on 2026-12-17 at `d6f1bd6`, the commit `v0.3.0` tags. The copies in this folder are from `6cec5cc`, the next commits on `trunk`: they change documents only, and bring the design in line with what was built for a hostile review of a resolved idea (OQ13).

*   **Phase 0** chose the plugin's own reviewer persona, round 3b (OQ10 to OQ12).
*   **Phases 1 to 4** are built: grammar, gates, migration, staging, the hostile review, the skill, the standard and packaging. What was built, and where it differs from the first design, is in [`designs/idea-hostile-review-build-notes.md`](designs/idea-hostile-review-build-notes.md).
*   **Phase 5** ran every new journey once in real Claude Code 2.1.351 on Linux. Results, and what was not tried, are in the design's "Phase 5 results".
*   **Tests:** 503, 8 skipped without `IDEA_PERF=1`, passing on Python 3.9 and 3.13.

## Links in this folder

Links to release 2's brief, build notes and reviews point at files kept in [`../v0.2.0/designs/`](../v0.2.0/designs/). Links to the Phase 0 and Phase 5 folders, `releases/`, `team-mind-brief.md`, `spec-history/` and the repository's own files are to the living tree.
