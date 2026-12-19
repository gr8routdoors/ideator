# Brief: the plugin's own reviewers, and undoing an import (release 4)

*   **Author:** Devon
*   **Date:** 2026-12-19
*   **Status:** Draft from Devon's direction of 2026-12-17 to 2026-12-19. The design is [`idea-undo-and-reviewers.md`](idea-undo-and-reviewers.md). Release 3 (`v0.3.0`) is merged to trunk. The sharper hostile reviewer, round 4d, is on branch `claude/sharper-critic-r4` and ships with release 4.

## What release 4 is for

Release 4 makes the plugin stand on its own. Releases 1 to 3 borrow EGM's comprehension persona for every consistency check and require the EGM plugin to be installed; release 3 already ships a hostile reviewer of its own. Release 4 gives the consistency checks a reviewer of the plugin's own, built from the hostile reviewer, runs every reviewer as a light agent the plugin defines, and drops the EGM dependency.

It also closes the last gap release 2 left in imports: a merged import can only be revised one entry at a time. Release 4 lets the person undo a whole import, or revise it and merge it again, as one unit.

## Agreed shape

1.  **A reviewer of the plugin's own for ideas.** Consistency checks stop using EGM's persona. They use the plugin's hostile reviewer (round 4d), kept hostile, with a section for checks. The bar is the release 3 rule: equal to or better than EGM, on the same bundles, one reviewer per run.
2.  **Round 4d replaces round 3b** as the hostile reviewer the plugin ships (Devon, 2026-12-19), folded into release 4 rather than merged on its own.
3.  **No EGM dependency.** The plugin no longer depends on or looks for the EGM plugin. The repository's vendored copy under `.claude/skills/egm/`, used to review this project's own specs, stays.
4.  **Light reviewer agents.** The plugin defines its own reviewer agents, with only `Read`, in place of the general-purpose subagent, to bring a quick check near its cost target of about 25,000 tokens.
5.  **Undo and revise a merged import as one unit.** Undo is a full undo: it reverses every change the merge made, including reopening questions its answers closed.
6.  **Items 4 and 5 ship together**, in release 4.

## Decisions already made

*   **2026-12-17:** release 4 is purely the plugin's own reviewer for ideas, plus light reviewer agents and undo or revise of a merged import. Source identifiers come out, to be designed with Devon.
*   **2026-12-18:** keep the reviewer hostile, with the same bar as release 3 (equal to or better than EGM). Remove the EGM dependency. The cost target of about 25,000 tokens per check is fine. Undoing an import truly undoes its changes. No dual-reviewer runs: one better critic, built by studying EGM's definitions.
*   **2026-12-19:** round 4d replaces round 3b as the shipped hostile reviewer; it is merged with release 4.

## Out of scope

*   Source identifiers and pinned sources (waiting on a design talk with Devon).
*   Two reviewers per review, or several personas in one review.
*   Undoing ordinary reports, or any change that is not a merged import.
*   Team Mind integration (release 5).
