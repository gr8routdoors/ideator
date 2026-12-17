# Roadmap

Where the `idea` plugin is going after release 0.2 (v0.2.0) and its code-quality release 0.2.1 (v0.2.1). The specs each release was built from are kept in [`spec-history/`](spec-history/). Release notes are in [`releases/`](releases/). How the plugin fits the larger plan (Team Mind) is in [`team-mind-brief.md`](team-mind-brief.md). The v1 design is [`designs/idea-plugin.md`](designs/idea-plugin.md); its grammar is [`designs/idea-grammar.md`](designs/idea-grammar.md).

## Release 2 (released in v0.2.0)

Built from [`designs/idea-import.md`](designs/idea-import.md).

*   **Keep every idea consistent:** a quick consistency check in the background after every change and every import (on Sonnet by default; a setting turns it off, and the gates then check in full), with the idea's requirements, conclusions and insights always in view; the full fresh-reader check before confirming a conclusion and before resolving an idea; open findings block merging an import, confirming a conclusion and resolving an idea (a confirmation waits only on the findings about the conclusion and everything it depends on, transitively and across ideas, and the quick checks of the fixes stand in for another full check), and recorded contradictions between standing entries block confirming and resolving until one side is settled; a contradiction with a resolved idea is settled from the active idea by taking the old entry down (invalidating, killing or closing it, by its kind) ([`designs/idea-import.md`](designs/idea-import.md), "Keeping an idea consistent").
*   **Import existing documents into an idea** ([`designs/idea-import.md`](designs/idea-import.md)). An import is staged in a file the person reviews item by item and approves before it is merged. Imports may create any kind of entry, conclusions included; an imported conclusion is confirmed by the person who approved the import.

## Release 2.1 (released in v0.2.1)

No change in behaviour: the writer's code, held to stricter checks. Release notes: [`releases/v0.2.1.md`](releases/v0.2.1.md).

*   **Strict code quality checks in the build** (done). The writer and its tests are held to Pyright in strict mode, Ruff for linting and formatting, and the tests, on every push and pull request, on Python 3.9 and 3.13 ([`.github/workflows/checks.yml`](../.github/workflows/checks.yml)). Ruff enforces readability by default: complexity limits (cyclomatic complexity, branches and returns at most 15, statements at most 50, with no exceptions), no unused arguments, keyword-only boolean flags, spelled-out module names, and no reaching into another module's private helpers. The settings are in [`pyproject.toml`](../pyproject.toml); the release process runs the same commands ([`releases/README.md`](releases/README.md)).

## Release 3

*   **Revise or undo a merged import as one unit.** Release 2's receipt lists the entries an import created or changed, for revising them one at a time.
*   **An EGM reviewer or standard made for idea files**, run through EGM's review loop (moved from release 2, which covers importing and consistency checking).
*   **A reviewer of the plugin's own**, only if EGM no longer fits.

## Release 4

*   **The plugin's own lightweight reviewer agents, to cut the quick check's fixed cost.** Agents the plugin defines for the consistency checks, with only `Read`, pointed at the copies of the standard and EGM's persona that the writer keeps inside the project (`.ideas/.review/reviewer/`), in place of the general-purpose subagent release 2 runs. They still follow EGM's persona; a reviewer persona of the plugin's own stays as Release 3 says. The reason is Phase 5's numbers: a quick check as shipped costs about 34,500 tokens on a 1,000-line idea, against release 2's target of 25,000, and 27,330 on an empty bundle. About 27,000 is fixed, and about 17,000 of that is the general-purpose agent's own system prompt and tool definitions, before it reads anything; Phase 0 measured about 4,300 for EGM's own reviewer agent. Release 2 accepts the cost as a known limit ([`designs/idea-import.md`](designs/idea-import.md), OQ22 and "Phase 5 results").

## Release 5 (planned): Team Mind integration

How the plugin fits Team Mind is in [`team-mind-brief.md`](team-mind-brief.md); which release integrates it is still to be decided.

*   **A review queue in Team Mind for approvals that need a person** (merging an import, confirming a conclusion) when the plugin runs headless (`claude -p`). Release 2's checks run complete in headless sessions, but these approvals wait for a person ([`designs/idea-import.md`](designs/idea-import.md), "Headless sessions").

## Backlog

Not prioritized.

*   `idea graph`: export every entry and link across ideas as JSON, as a bridge to using ideas as a knowledge graph.
*   Topics or tags on ideas, to find related ideas once there are many.
*   `idea renumber` to repair duplicate numbers after branches merge, if that turns out to happen. It must never change identifiers already cited from other ideas.
*   An active idea per session instead of per repository.
*   A committed configuration file, once ideas may be stored outside a repository.
*   Storage other than a git repository (a Claude artifact, a wiki).
*   A threshold for repeated movement of one entry, once real use shows what a bad number looks like.
*   A lifetime count of conflicts recorded and settled per idea, shown beside its movement count (thrash). Contradictions do not count as thrash. Whether this is worth tracking at all is to be decided from experiments and usage data.
*   Windows support.
*   A claude.ai build. claude.ai refuses plugins with a `bin/` folder (Claude Code is fine), so the writer would have to move out of `bin/`. Not a blocker while the plugin is installed into Claude Code from a trusted repository.
*   Auto-approval of imports: an import the person approves before it is staged, merged without showing it. Possibly release 3, once staged imports work well.
*   Review context tailored to each kind of entry for the quick consistency check, built by the writer from links: for an option, the question it addresses and the requirements it meets or fails; for a conclusion, its question, the options and the insights it rests on; for a risk, what it threatens. Revisit once use shows where the general check misses contradictions or wastes tokens.
*   Choosing whether a change waits for its consistency check or is checked in the background, by kind of entry or change, and a setting for it. Goes with tailored review context above. Release 2 checks every change in the background, unless the person turns that off with the `auto_check` setting.
*   **Sources with their own identifiers.** A Sources section in each idea, where each source gets an ID (`S-1`) and imported entries and `also in` notes cite `S-1, <passage>` instead of repeating a free-text name. Ideas to explore:
    *   a URL or other address that identifies the source;
    *   the kind of source (meeting transcript, wiki page, local file, pasted text) and the type of information it holds;
    *   binding a citation to a specific version of the source, since pages and files change after they are read;
    *   borrowing from Devon's existing work in this area.

    Release 2 names sources in free text instead (a path, an address or a title, one name per source). It hashes each source copy it is given while an import is staged and returns the SHA-256 in the receipt, but stores no hash in the idea.
*   **Stay compatible with Team Mind.** Source identity (address, content hash, meaning type) and consistency findings should keep a shape Team Mind can use: its documents' URI, content hash, semantic and media types, and its Curator's mark-for-review model. Ideas are to be published into Team Mind, and Team Mind is to become an import source. See [`team-mind-brief.md`](team-mind-brief.md).
*   A pointer for the index, such as "overturned in IDEA-012", on a resolved idea whose entry was taken down from another idea. Release 2 records it in the old idea's Resolution section only ([`designs/idea-import.md`](designs/idea-import.md), OQ9).
*   Remembering what the person left out of an import, so a later import of the same source does not propose it again.
