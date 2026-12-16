# Brief: importing into ideas (release 2)

*   **Author:** Devon
*   **Date:** 2026-12-15
*   **Status:** Aligned with Devon on 2026-12-15; Devon decided the design's open questions OQ10–OQ21 on 2026-12-16, and OQ22 and OQ23 after Phase 5. The design is [`idea-import.md`](idea-import.md)

## What release 2 is for

Release 2 is about importing, and, since Devon's decision on consistency (OQ6, 2026-12-15), about keeping ideas consistent. Teams already produce the material an idea is made of: meeting transcripts, team discussions, and solutioning sessions whose output is a wiki page. Today that material has to be retyped into an idea one claim at a time. Release 2 lets the agent read such a source and turn it into idea entries.

Importing makes the plugin useful beyond one person typing into it: the reasoning a team already wrote down can be carried into an idea and kept current.

## Agreed shape

1.  **A new idea from a source.** The agent reads a transcript, a wiki page or notes and proposes an idea with its entries.
2.  **Facts into an existing idea.** The agent matches what the source says against the entries already in the idea:
    *   it files what is new;
    *   it marks where the source supports or contradicts an existing entry;
    *   it reopens questions whose answers the source undercuts.
3.  **Every imported entry carries its source.** The grammar already has `imported` provenance (document and passage), so a reader can go back to the source.
4.  **The person reviews before the writer writes.** A transcript is noisy, so the person sees the proposed changes and approves them before anything is written.
5.  **Storage-agnostic.** The agent reads any source it can open: a file in the repository, pasted text, or a page through a connector. The plugin itself fetches nothing.

## Decisions already made

*   **EGM stays a required dependency** (decided 2026-12-15, carried from release 0.1).
*   **`bin/` stays;** a claude.ai build is in the roadmap's Backlog.
*   **The release 2 spec goes through an EGM review,** as release 0.1's did, and its specs and reviews are kept in `docs/spec-history/` when the release is tagged.
*   **Imports may create conclusions** (decided 2026-12-15, replacing the rule carried from ADR-011 that an imported claim never enters as a conclusion). The staging file and the person's approval are the validation; an imported conclusion is confirmed by the person who approved the import. No unconfirmed state for conclusions.
*   **Every import is staged and approved before it is written** (decided 2026-12-15, replacing an earlier same-day decision that allowed approval in advance). The proposed import is a staging file in idea-file format, with a section for changes to entries already in the target. The person approves it all, or keeps, drops or changes items by ID; each change rewrites the staging file through the writer, with no history. Approval merges it. Auto-approval is on the roadmap's Backlog.
*   **The merge returns a receipt** listing the IDs of every entry created or changed, for revising them one at a time with release 1's commands. Revising a merged import as one unit is for release 3.
*   **Approval is whatever is lowest friction** (decided 2026-12-15): the agent judges a clear yes.
*   **Consistency within an idea is an absolute requirement** (decided 2026-12-15, OQ6). Three layers: the writer on every write; a quick fresh-reader consistency check in the background after every change and every import staging file (findings mentioned in one line, kept open and shown on every message; merging, confirming a conclusion and resolving an idea refused while any is open, narrowed by OQ23 on 2026-12-16 so that a merge or a confirmation waits only on the findings about what it gates and everything that depends on, while resolving still waits on every finding; archiving is not gated, OQ8), reading the change, its linked entries, and the idea's problem, requirements, conclusions and live insights; and the full fresh-reader check on request, before resolving an idea and before confirming a conclusion, checking for contradictions too. This applies to ordinary changes as well as imports.
*   **Recorded contradictions block confirming and resolving** (decided 2026-12-15, OQ7). A contradiction recorded with a `contradicts` link is not a finding, but while an idea has one between standing entries (an open conflict), no conclusion can be confirmed in it and it cannot be resolved; one side must be invalidated, killed or superseded. Devon: "I do not want people to try to pass off ideas that have contradictions in them." Archiving is not blocked (OQ8).
*   **Conflicts between requirements and with resolved ideas** (decided 2026-12-15, OQ9). Competing requirements, `won't` included, conflict like any other entries. A contradiction with a resolved idea is an open conflict of the active idea; it is settled by recording, in the active idea, what changed, which takes the old entry down in the way its kind allows (invalidated, killed, or for a risk closed) and adds a line saying what and why to the old idea's record. The old idea stays resolved if only part of it is overturned, and is superseded if its main conclusion falls. Adding a conclusion counts as confirming one, with or without a `confirmed by` note.
*   **Speaker names in passages** (decided 2026-12-15): yes, for finer-grained provenance.
*   **OQ10–OQ21** (decided 2026-12-16): the design's recommendations, plus checks on Sonnet by default (`check_model` setting; the session's model if a rerun shows Sonnet gives false findings), an `auto_check` setting to turn off background checks (the gates still check in full), `--report PATH` as a temporary file, a 25K-token target that testing measures but never enforces, and the standard and EGM's persona copied into the project so checks need no permission and run headless.

## Out of scope

*   Anything other than importing and consistency checking (the roadmap's other release 2 item, an EGM reviewer made for idea files, moves to a later release).
*   Fetching sources: the plugin has no connectors of its own.
*   Watching a source and importing again when it changes.
*   Audio or video: a transcript is text by the time it reaches the agent.
