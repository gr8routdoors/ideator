# Idea plugin release 5: build status

Written on 2027-01-01, before the release, from the specs and release notes as they stood.

Release 5 was built from `designs/idea-sources.md` on a branch of its own. The commit that `v0.5.0` tags is in the header of [`docs/releases/v0.5.0.md`](../../releases/v0.5.0.md).

*   **Phase 0** found that passages are found reliably, and that a reason of one sentence is enough to judge a changed passage by. Two of its measurements are open: a second reading of the web pages, and Devon's look at the passage view on a real import.
*   **Phases 1 to 4** are built: finding, hashing and comparing passages, and addresses; the file format, the migration, staging and merging; `idea sources`, `idea passages` and the session-start notice; the skill, the guide and packaging.
*   **Phase 5**, the end-to-end scenarios in real Claude Code, is written and is part of the automated suite (`e2e/phase5.py`, 19 scenarios, eight of them for this release). The unit tests play the eight without Claude. The full run passed on 2027-01-02: all 19 scenarios at commit `6d81fa9`, none skipped. The results are in the release notes ([`docs/releases/v0.5.0.md`](../../releases/v0.5.0.md), "Quality").
*   **Drafting an import from Team Mind** was Part C of the design until 2027-01-01, when Devon took it out of the plugin. What was designed is in `designs/team-mind-import.md`, the starting point for an add-on.
*   **Tests:** 992, 13 skipped without `IDEA_PERF=1`, passing on Python 3.9 and 3.13.

## Links in this folder

Links to the briefs, build notes and reviews of earlier releases point at files kept in [`../v0.4.0/designs/`](../v0.4.0/designs/), [`../v0.3.0/designs/`](../v0.3.0/designs/) and [`../v0.2.0/designs/`](../v0.2.0/designs/). Links to the Phase 0 and Phase 5 folders, `idea-hostile-review-r4/`, `e2e/`, `releases/`, `team-mind-brief.md`, `spec-history/` and the repository's own files are to the living tree.
