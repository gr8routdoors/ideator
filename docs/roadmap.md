# Roadmap

Where the `idea` plugin is going after v1. The v1 design is [`designs/idea-plugin.md`](designs/idea-plugin.md); its grammar is [`designs/idea-grammar.md`](designs/idea-grammar.md).

## Release 2

*   **Import existing documents into an idea.** Imported claims enter as insights or assumptions, never conclusions.
*   **An EGM reviewer or standard made for idea files**, run through EGM's review loop.
*   **New entry kinds and links, under discussion; not yet designed:**
    *   *Option*: a candidate answer being weighed, so rejected alternatives stay visible.
    *   *Criterion* or prioritized constraints: what makes an answer good, possibly as MoSCoW priority on constraints with `meets` / `fails` links.
    *   *Risk*: a side item pinned to any entry, with open and closed states.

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
