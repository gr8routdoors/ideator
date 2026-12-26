# Brief: pinned sources, the passage beside each item, and imports drafted from Team Mind (release 5)

*   **Author:** Devon
*   **Date:** 2026-12-26
*   **Status:** Draft from Devon's direction of 2026-12-15 to 2026-12-26. The design is [`idea-sources.md`](idea-sources.md). Release 4 is merged to trunk. Nothing in this release is built.

## What release 5 is for

An imported entry is only as good as the document it came from, and today the idea does not say which document that was, only what someone called it. Release 5 gives a source an identifier, an address, and a pin on the passage that was read, so that anyone can go back to it and see whether it still says what the idea says it says.

It then uses that in two places. In an import's review, each proposed item is shown beside the passage it came from, so the person checks the claim against the source and not against the agent's retelling. And Team Mind becomes a place to import from: the person asks for an import in Claude Code, the agent reads what Team Mind holds, and drafts one.

## Agreed shape

1.  **Pinning comes first** (Devon, 2026-12-22), because the other two rest on it.
2.  **The passage view is for every import**, whatever its source (Devon, 2026-12-24 and 2026-12-26). It lives in this plugin. An import often has some things right and a few wrong; the person tunes it item by item, as release 2 already allows, and is not left to take or drop the whole (Devon, 2026-12-23).
3.  **An import is drafted from Team Mind when the person asks for one** (Devon, 2026-12-26). It is staged in the local checkout and goes through the review that exists today. Nothing is drafted on its own.
4.  **The release is kept narrow for this plugin** (Devon, 2026-12-26).

## Decisions already made

*   **2026-12-15:** a source should borrow TinkerBuild's hash pinning and Team Mind's semantic and media types. Team Mind is to become a source for imports.
*   **2026-12-22:** pinning is tackled before the Team Mind work. ADRs can be their own separate unit of functionality.
*   **2026-12-23:** the Team Mind plugin gets its own package.
*   **2026-12-26:** the review queue is a function to build on Team Mind, as a separate deliverable, when it is about to be used.
*   **2026-12-26:** for ideas, no sidecar files: the idea holds the references, so it is the sidecar.
*   **2026-12-26:** a pin is an optional branch and a content hash, with no commit, because commits can land without touching the file. With no branch it means the other repository's default branch. The hash covers what the pin points at: the file, or only the range.
*   **2026-12-26:** no quotes. Each citation carries a short reason why the entry rests on the source instead. A quote short enough to keep loses something of a complex source, and makes a change look harmless when a detail beside the quoted words has changed. The reason is on the citation because one source can be used by several entries, for different reasons.
*   **2026-12-26:** Devon also raised binary files, generated documents and the address of a file in another repository. The spec's answers were proposals then; Devon settled the address the same day (one string), and the rest is under "Settled" and "Picks you can overrule" in the spec.

The other design picks for pinning (identifiers per idea, SHA-256, a change that warns and never blocks) come from the design of 2026-12-17. Devon has not answered that design's questions one by one, so the spec carries them as **proposed, not decided**.

## Out of scope

*   The Team Mind review queue, and any other change to Team Mind.
*   ADRs.
*   The `ideator` plugin for Team Mind and its package, and publishing ideas into Team Mind. That these come later is read from the narrow scope; Devon has not said it in words, and the spec asks.
*   Building any of this, until Devon has read the spec.
