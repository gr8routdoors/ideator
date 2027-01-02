# Brief: pinned sources, and the passage beside each item (release 5)

*   **Author:** Devon
*   **Date:** 2026-12-26
*   **Status:** From Devon's direction of 2026-12-15 to 2027-01-01. The design is [`idea-sources.md`](idea-sources.md), and it is built. Drafting an import from Team Mind was part of this brief until 2027-01-01, and has its own document now ([`team-mind-import.md`](team-mind-import.md)).

## What release 5 is for

An imported entry is only as good as the document it came from, and today the idea does not say which document that was, only what someone called it. Release 5 gives a source an identifier, an address, and a pin on the passage that was read, so that anyone can go back to it and see whether it still says what the idea says it says.

It then uses that in the review of an import: each proposed item is shown beside the passage it came from, so the person checks the claim against the source and not against the agent's retelling.

## Agreed shape

1.  **Pinning comes first** (Devon, 2026-12-22), because the passage view rests on it.
2.  **The passage view is for every import**, whatever its source (Devon, 2026-12-24 and 2026-12-26). It lives in this plugin. An import often has some things right and a few wrong; the person tunes it item by item, as release 2 already allows, and is not left to take or drop the whole (Devon, 2026-12-23).
3.  **The release is kept narrow for this plugin** (Devon, 2026-12-26).

## Decisions already made

*   **2026-12-15:** a source should borrow TinkerBuild's hash pinning and Team Mind's semantic and media types. Team Mind is to become a source for imports.
*   **2026-12-22:** pinning is tackled before the Team Mind work. ADRs can be their own separate unit of functionality.
*   **2026-12-23:** the Team Mind plugin gets its own package.
*   **2026-12-26:** the review queue is a function to build on Team Mind, as a separate deliverable, when it is about to be used.
*   **2026-12-26:** for ideas, no sidecar files: the idea holds the references, so it is the sidecar.
*   **2026-12-26:** a pin is an optional branch and a content hash, with no commit, because commits can land without touching the file. With no branch it means the other repository's default branch. The hash covers what the pin points at: the file, or only the range.
*   **2026-12-26:** no quotes. Each citation carries a short reason why the entry rests on the source instead. A quote short enough to keep loses something of a complex source, and makes a change look harmless when a detail beside the quoted words has changed. The reason is on the citation because one source can be used by several entries, for different reasons.
*   **2026-12-26:** Devon also raised binary files, generated documents and the address of a file in another repository. The spec's answers were proposals then; Devon settled the address the same day (one string), and the rest is under "Settled" and "Picks you can overrule" in the spec.
*   **2027-01-01:** drafting an import from Team Mind is taken out of this release and of this plugin. It becomes a separate Claude Code plugin that hands its draft to the normal import review. The `idea` plugin does not need to know about Team Mind, and the import format is all the two share. Until then it was the third part of this release: drafted when the person asks for it, staged in the local checkout, and never on its own.

The other design picks for pinning (identifiers per idea, SHA-256, a change that warns and never blocks) come from the design of 2026-12-17. Devon has not answered that design's questions one by one, so the spec carries them as **proposed, not decided**.

## Out of scope

*   Drafting an import from Team Mind, the Team Mind review queue, and any other change to Team Mind.
*   ADRs.
*   The `ideator` plugin for Team Mind and its package, and publishing ideas into Team Mind. These come later (Devon, 2026-12-26).
