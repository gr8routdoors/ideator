# Roadmap

Where the `idea` plugin is going after release 0.2 (v0.2.0), its code-quality release 0.2.1 (v0.2.1), release 3 (v0.3.0), release 4 (v0.4.0), and release 5 (v0.5.0). The specs each release was built from are kept in [`spec-history/`](spec-history/). Release notes are in [`releases/`](releases/). How the plugin fits the larger plan (Team Mind) is in [`team-mind-brief.md`](team-mind-brief.md). The v1 design is [`designs/idea-plugin.md`](designs/idea-plugin.md); its grammar is [`designs/idea-grammar.md`](designs/idea-grammar.md).

## Release 2 (released in v0.2.0)

Built from [`designs/idea-import.md`](designs/idea-import.md).

*   **Keep every idea consistent:** a quick consistency check in the background after every change and every import (on Sonnet by default; a setting turns it off, and the gates then check in full), with the idea's requirements, conclusions and insights always in view; the full fresh-reader check before confirming a conclusion and before resolving an idea; open findings block merging an import, confirming a conclusion and resolving an idea (a confirmation waits only on the findings about the conclusion and everything it depends on, transitively and across ideas, and the quick checks of the fixes stand in for another full check), and recorded contradictions between standing entries block confirming and resolving until one side is settled; a contradiction with a resolved idea is settled from the active idea by taking the old entry down (invalidating, killing or closing it, by its kind) ([`designs/idea-import.md`](designs/idea-import.md), "Keeping an idea consistent").
*   **Import existing documents into an idea** ([`designs/idea-import.md`](designs/idea-import.md)). An import is staged in a file the person reviews item by item and approves before it is merged. Imports may create any kind of entry, conclusions included; an imported conclusion is confirmed by the person who approved the import.

## Release 2.1 (released in v0.2.1)

No change in behaviour: the writer's code, held to stricter checks. Release notes: [`releases/v0.2.1.md`](releases/v0.2.1.md).

*   **Strict code quality checks in the build** (done). The writer and its tests are held to Pyright in strict mode, Ruff for linting and formatting, and the tests, on every push and pull request, on Python 3.9 and 3.13 ([`.github/workflows/checks.yml`](../.github/workflows/checks.yml)). Ruff enforces readability by default: complexity limits (cyclomatic complexity, branches and returns at most 15, statements at most 50, with no exceptions), no unused arguments, keyword-only boolean flags, spelled-out module names, and no reaching into another module's private helpers. The settings are in [`pyproject.toml`](../pyproject.toml); the release process runs the same commands ([`releases/README.md`](releases/README.md)).

## Release 3 (released in v0.3.0)

Designed in [`designs/idea-hostile-review.md`](designs/idea-hostile-review.md) (brief: [`designs/idea-hostile-review-brief.md`](designs/idea-hostile-review-brief.md)); build notes in [`designs/idea-hostile-review-build-notes.md`](designs/idea-hostile-review-build-notes.md). Devon decided the design's open questions OQ1–OQ12 on 2026-12-17; Phase 0's rerun chose the plugin's own persona, round 3b. All phases are done; Phase 5's end-to-end runs are in the design's "Phase 5 results". Release notes: [`releases/v0.3.0.md`](releases/v0.3.0.md).

*   **Hostile reviews of ideas**, for reviewing rushed, synthetic design documents. The person imports one or more documents as an idea, then runs a hostile review as its own import: a reviewer agent proposes Flaws in the staging file, and the person keeps, drops, accepts or rejects each one before the merge. How the review is resolved is tracked in the idea grammar, in place of document comments.
*   **A new kind, Flaw**, with a type (`contradiction`, `inconsistency`, `error`, `gap`, `unsupported`), the reviewer's name, and links to zero or more target entries. An open Flaw blocks promoting a targeted entry to a conclusion, through the confirm gate, and any open Flaw blocks resolving the idea; questions stay non-blocking. A Flaw closes as fixed (prunable like an answered question; it comes back open if the fix is undone), accepted (kept, with a reason, like an accepted risk) or rejected (a History row with the reason, like a closed risk).
*   **Contradictions become a Flaw type** with two targets, replacing release 2's `contradicts` handling and open conflicts, so there is one gate and one way to close. Release 2's open conflicts migrate to contradiction Flaws.
*   **Consistency-check findings can be kept as lasting Flaws.**
*   **Rejecting a contradiction** with a reason (for example, drafts that may differ for now) removes it and unblocks both sides, in both ideas when it spans two.
*   **Importing documents for review**, with their decisions staged as options, so that a hostile review's Flaws hold them back until the person chooses them.
*   **The per-message notice reads "Selected idea"** instead of "Active idea", since "active" is also a status; the user guide already says "selected".
*   **A setting for the hostile reviewer's model** (`hostile_model`), defaulting to the session's model.
*   **A hostile reviewer persona of the plugin's own** (`standards/hostile-reviewer.md`): a stated choice is not a Flaw, options are not judged for being unchosen, and only the bundle is evidence. A review reads only the sources the person names.

## Release 4 (released in v0.4.0)

Designed in [`designs/idea-undo-and-reviewers.md`](designs/idea-undo-and-reviewers.md) (brief: [`designs/idea-undo-and-reviewers-brief.md`](designs/idea-undo-and-reviewers-brief.md)); no open questions. Phase 0 ([`designs/idea-undo-and-reviewers-phase0/results.md`](designs/idea-undo-and-reviewers-phase0/results.md)) found the check reviewer meets the bar on every set, on Opus. Phases 1–4 are built (the reviewers and their agents, EGM removed, the merge record and the quick undo, withdraw and correcting imports, the skill, the guide and packaging); Phase 5's end-to-end runs passed on 2027-01-02, on release 5's commit `6d81fa9`, which holds release 4's code too. They are an automated suite ([`e2e/`](../e2e/README.md)) that Claude runs from a signed-in session before each release, from 0.5.0 on. Two measurements against the bar remain: the check reviewer on Sonnet, and the hostile reviewer's accuracy through its agent. Release notes: [`releases/v0.4.0.md`](releases/v0.4.0.md).

*   **A sharper hostile reviewer** (done). Round 4d of the plugin's persona, built from EGM's reviewer definitions, replaces round 3b (Devon, 2026-12-19): on the held-out draft it catches 12.0 of 27 recorded problems with 6.0 false Flaws per review, against EGM's design critic at 7.3 and 15.0 ([`designs/idea-hostile-review-r4/results.md`](designs/idea-hostile-review-r4/results.md)).
*   **A check reviewer of the plugin's own, kept hostile** (done; Devon, 2026-12-18). `standards/check-reviewer.md`, written from round 4d for consistency checks, held to equal or better than EGM's comprehension persona on check bundles. Replaces release 3's items "an EGM reviewer or standard made for idea files" and "a check reviewer of the plugin's own, only if EGM no longer fits".
*   **No EGM dependency** (done; Devon, 2026-12-18). The plugin no longer requires or reads the EGM plugin; the repository's vendored copy stays for spec reviews.
*   **The plugin's own lightweight reviewer agents, to cut the quick check's fixed cost** (done; a quick check of a 1,000-line idea read 25,320 tokens through them on 2027-01-02). `idea:check-reviewer` and `idea:hostile-reviewer`, with only `Read`, in place of the general-purpose subagent, aiming at release 2's target of about 25,000 tokens per quick check (Devon, 2026-12-18). In release 2 a quick check cost about 34,500 tokens on a 1,000-line idea, about 17,000 of it the general-purpose agent's own prompt and tools ([`designs/idea-import.md`](designs/idea-import.md), OQ22 and "Phase 5 results").
*   **Taking back a merged import** (done; moved from release 3, redesigned by Devon, 2026-12-21). A quick local undo that puts the idea back exactly as it was before its latest merge and hands the staging file back to fix, with no History row; and correcting imports, staged and approved like any import, with a new `withdraw` directive that keeps withdrawn entries in History. `idea stage --withdraw-from` stages one that withdraws everything an import created. The full rewind undo and the "as if undone" revise are dropped.
*   **Two hostile reviewers per review, their Flaws merged.** Dropped (Devon, 2026-12-18): one better reviewer instead, which round 4d is. Release 3's Phase 0 found that combining two independent reviews catches more of a hard real draft's problems (10–12 against 8–10 for one), at twice the cost and about twice the false Flaws; release 3 runs one ([`designs/idea-hostile-review.md`](designs/idea-hostile-review.md), OQ12).

## Release 5 (v0.5.0): pinned sources, and the passage beside each item

Specified in [`designs/idea-sources.md`](designs/idea-sources.md) (brief: [`designs/idea-sources-brief.md`](designs/idea-sources-brief.md)). Devon settled the scope on 2026-12-26 and keeps it narrow for this plugin. On 2027-01-01 Devon took its third part, drafting an import from Team Mind, out of the plugin ("Later: Team Mind deliverables"). Devon has answered its open questions; the picks that are still the author's are listed in it. Everything is built on the release branch. Its runs in real Claude Code are eight scenarios in the automated suite ([`e2e/`](../e2e/README.md)), which Claude runs from a signed-in session before the release; the full run passed on 2027-01-02. Draft release notes: [`releases/v0.5.0.md`](releases/v0.5.0.md).

*   **Sources with their own identifiers, and a pin on what each entry cites** (done). This part goes first (Devon, 2026-12-22). Each idea gets a Sources section where a source has an ID (`S-1`), an address and a type. Imported entries and `also in` notes cite `S-1`, a passage, a SHA-256 of that passage (or of the whole file when it is not text), and a short reason why the entry rests on it, in place of a quote (Devon, 2026-12-26). One source can be cited many times, by several entries or by one, each time with its own reason. A file in another repository has an address of its own, with its branch when that is not the default one, and no commit (Devon, 2026-12-26). When a cited passage changes, the entry is named, with its reason beside the passage as it is now, for a person to judge; nothing is rewritten or blocked. Existing ideas are migrated.
*   **In import review, each staged item beside the source passage it came from** (done; Devon, 2026-12-24), for every import, wherever its source came from.

## Later: Team Mind deliverables

Separate from this plugin's releases, each designed when it is about to be used. How the plugin fits Team Mind is in [`team-mind-brief.md`](team-mind-brief.md).

*   **An import drafted from Team Mind when the person asks for one in Claude Code, as a plugin of its own** (Devon, 2027-01-01). It searches Team Mind, reads what bears on the idea, and hands the draft to the `idea` plugin's normal import review. It was the third part of release 5 and was taken out, because the `idea` plugin need not know that Team Mind exists; the import format is all the two share. Proposed to live beside the `idea` plugin under `plugins/`. Before it is built, Team Mind's search has to pass a test. The design so far is in [`designs/team-mind-import.md`](designs/team-mind-import.md).
*   **A review queue in Team Mind** (Devon, 2026-12-26: a function to build on Team Mind, as a separate deliverable). Approvals that need a person (merging an import, confirming a conclusion) wait there when nobody is at the session, for example when the plugin runs headless (`claude -p`). Checks already run complete in headless sessions, but these approvals wait for a person ([`designs/idea-import.md`](designs/idea-import.md), "Headless sessions"). Team Mind has nothing for review yet; its own roadmap plans it with the Curator.
*   **An `ideator` plugin for Team Mind, in its own package** (Devon, 2026-12-23: its own package), which stages imports from new documents and answers questions about ideas from inside Team Mind.
*   **Publishing ideas into Team Mind**, so that an idea's entries can be found there. Devon agreed that this and the package come after release 5 ([`designs/idea-sources.md`](designs/idea-sources.md), OQ2).
*   **ADRs as their own unit of functionality** (Devon, 2026-12-22): turning conclusions into architecture decision records, apart from the Team Mind work and from release 5.

## Backlog

Not prioritized.

*   `idea graph`: export every entry and link across ideas as JSON, as a bridge to using ideas as a knowledge graph.
*   Topics or tags on ideas, to find related ideas once there are many.
*   `idea renumber` to repair duplicate numbers after branches merge, if that turns out to happen. It must never change identifiers already cited from other ideas.
*   An active idea per session instead of per repository.
*   A committed configuration file, once ideas may be stored outside a repository.
*   Storage other than a git repository (a Claude artifact, a wiki).
*   A threshold for repeated movement of one entry, once real use shows what a bad number looks like.
*   A lifetime count of contradiction Flaws raised and fixed per idea, shown beside its movement count (thrash). Contradictions do not count as thrash. Whether this is worth tracking at all is to be decided from experiments and usage data.
*   Windows support.
*   A claude.ai build. claude.ai refuses plugins with a `bin/` folder (Claude Code is fine), so the writer would have to move out of `bin/`. Not a blocker while the plugin is installed into Claude Code from a trusted repository.
*   Auto-approval of imports: an import the person approves before it is staged, merged without showing it. Possibly a later release, once staged imports work well.
*   Review context tailored to each kind of entry for the quick consistency check, built by the writer from links: for an option, the question it addresses and the requirements it meets or fails; for a conclusion, its question, the options and the insights it rests on; for a risk, what it threatens. Revisit once use shows where the general check misses contradictions or wastes tokens.
*   Choosing whether a change waits for its consistency check or is checked in the background, by kind of entry or change, and a setting for it. Goes with tailored review context above. Release 2 checks every change in the background, unless the person turns that off with the `auto_check` setting.
*   **Stay compatible with Team Mind.** Consistency findings should keep a shape Team Mind can use: its Curator's mark-for-review model. Source identity (address, content hash, semantic and media types) is release 5's. See [`team-mind-brief.md`](team-mind-brief.md).
*   A pointer for the index, such as "overturned in IDEA-012", on a resolved idea whose entry was taken down from another idea. Release 2 records it in the old idea's Resolution section only ([`designs/idea-import.md`](designs/idea-import.md), OQ9).
*   Remembering what the person left out of an import, so a later import of the same source does not propose it again.
*   Several reviewer personas in one hostile review, each named as the Flaw's reviewer.
*   Counting Flaws proposed, dropped and rejected per reviewer, to judge reviewers.
