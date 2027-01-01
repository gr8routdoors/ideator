# Brief: hostile reviews of ideas (release 3)

*   **Author:** Devon
*   **Date:** 2026-12-16
*   **Status:** Draft from Devon's direction of 2026-12-16. The design is [`idea-hostile-review.md`](idea-hostile-review.md). Release 2 ([`idea-import.md`](idea-import.md)) is merged to trunk (`v0.2.0`). Devon decided the design's open questions on 2026-12-17. Phases 1–3 are being built; the hostile review waits for Phase 0's rerun with the plugin's own reviewer persona.

## What release 3 is for

Teams now produce design documents quickly, often with an agent's help: rushed, synthetic documents that read well and hold contradictions, unsupported claims and gaps. Reviewing one today means leaving comments in the document. The comments are not tied to the reasoning, nothing says which are settled, and nothing stops the document being treated as decided while a serious comment is still open.

Release 3 turns a review into part of the idea. The person imports one or more documents as an idea (release 2), then runs a **hostile review** of the idea as its own import: a reviewer agent proposes **Flaws** in a staging file, and the person keeps or drops each one before it is merged. From then on, how each Flaw is resolved is tracked in the idea grammar, in place of document comments, and open Flaws hold back what they bear on.

## Agreed shape

1.  **A new kind, Flaw**, with a type: `contradiction`, `inconsistency`, `error`, `gap` or `unsupported`. A Flaw records the reviewer's name and links to zero, one or more target entries.
2.  **A hostile review is an import.** The reviewer reads the idea (and, when given, the documents it came from) and proposes Flaws; the agent stages them; the person keeps or drops each one in the staging preview and approves; the merge writes them. (The design adds, for Devon to decide: accepting or rejecting a proposed Flaw at staging, so that it is recorded; and importing documents for review, with their decisions held as options until their Flaws are closed.)
3.  **Open Flaws gate.** An open Flaw blocks promoting a targeted entry to a conclusion, through the confirm gate every new conclusion already passes. Any open Flaw blocks resolving the idea, including a gap with no target. Questions stay non-blocking.
4.  **Flaws close in one of three ways:**
    *   **fixed**: a change settled it. Fixed Flaws can be pruned like answered questions, and come back open once if the fix is undone;
    *   **accepted**: kept on purpose, with a reason. Accepted Flaws stay in the file, like accepted risks;
    *   **rejected**: the Flaw is wrong, with a reason. A rejected Flaw leaves the file as a History row with the reason, like a closed risk.
5.  **Contradictions become a Flaw type** with two targets, replacing release 2's separate `contradicts` handling, so there is one gate and one way to close. Release 2's `contradicts` links and open conflicts migrate to contradiction Flaws.
6.  **Consistency-check findings can be promoted** into a lasting Flaw. Findings stay local to a checkout; a Flaw is committed with the idea.

## Decisions already made

*   **2026-12-17:** the design's OQ1–OQ8 decided as recommended, except that the hostile reviewer's model setting keeps the default `inherit` (the session's model), which Phase 0 does not change. Rejecting a contradiction with a reason removes it and unblocks both sides. The per-message notice is renamed "Selected idea".
*   **2026-12-17, after Phase 0:** no model passed with EGM's design critic, so the plugin ships a hostile reviewer persona of its own ([`idea-hostile-reviewer-brief-draft.md`](idea-hostile-reviewer-brief-draft.md)), and Phase 0 is rerun with it before the hostile review is built; grammar, gates, migration and staging are built meanwhile. A contradiction blocks a conclusion that rests on one of its sides (OQ10). A review reads only the sources the person names. A choice the document states on purpose is not a Flaw.

*   **EGM stays a required dependency** (carried from releases 1 and 2).
*   **The release 3 spec goes through an EGM review,** as releases 1 and 2 did, and its specs and reviews are kept in `docs/spec-history/` when the release is tagged.
*   **Nothing is built until release 2 is merged to trunk.** The design is drafted on a branch made from release 2's branch; spec and roadmap edits stay off release 2's branch.
*   **The roadmap's current release 3 items move to release 4:** revising or undoing a merged import as one unit, an EGM reviewer or standard made for idea files, and a reviewer of the plugin's own.
*   Devon's decisions of 2026-12-16 listed under "Agreed shape".

## Out of scope

*   Reviewing a document without importing it: the review is always of an idea.
*   Fixing Flaws automatically: every fix, acceptance and rejection is the person's decision.
*   A reviewer persona made for idea files (release 4).
*   Comments threaded on a Flaw: a Flaw has its body, its notes and the entries that fix it.
*   Exporting Flaws back into the source document as comments.
