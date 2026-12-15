# Roadmap

Where the `idea` plugin is going after release 0.1 (v0.1.0). The specs each release was built from are kept in [`spec-history/`](spec-history/). The v1 design is [`designs/idea-plugin.md`](designs/idea-plugin.md); its grammar is [`designs/idea-grammar.md`](designs/idea-grammar.md).

## Release 2

*   **Import existing documents into an idea.** Imported claims enter as insights or assumptions, never conclusions.
*   **An EGM reviewer or standard made for idea files**, run through EGM's review loop.

## Release 3

*   **A reviewer of the plugin's own**, only if EGM no longer fits.

## Backlog

Not prioritized.

*   `idea graph`: export every entry and link across ideas as JSON, as a bridge to using ideas as a knowledge graph.
*   Topics or tags on ideas, to find related ideas once there are many.
*   `idea renumber` to repair duplicate numbers after branches merge, if that turns out to happen. It must never change identifiers already cited from other ideas.
*   An active idea per session instead of per repository.
*   A committed configuration file, once ideas may be stored outside a repository.
*   Storage other than a git repository (a Claude artifact, a wiki).
*   A threshold for repeated movement of one entry, once real use shows what a bad number looks like.
*   Windows support.
*   A claude.ai build. claude.ai refuses plugins with a `bin/` folder (Claude Code is fine), so the writer would have to move out of `bin/`. Not a blocker while the plugin is installed into Claude Code from a trusted repository.
