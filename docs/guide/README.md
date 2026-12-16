# The `idea` user guide

`idea` is a Claude Code plugin that keeps the reasoning behind a decision in a file, so a team can pick a problem back up without discussing it all again. This guide is for people who use the plugin. It covers release 0.1 (v0.1.0) and release 0.2 (v0.2.0).

Each idea is a Markdown file in your repository. You talk the problem through with Claude, and Claude records what you work out: requirements, options, questions, what you decided, and what you tried and dropped. Release 0.2 adds two things. Claude can import a meeting transcript or a wiki page into an idea, through a staging file you approve. Every change is also checked for contradictions.

## Pages

| Page | What it covers | Release |
|---|---|---|
| [Getting started](getting-started.md) | Requirements, installing, and your first idea | 0.1 |
| [What's in an idea](ideas.md) | The idea file: entries, kinds, provenance, links, notes, History, with an annotated example | 0.1, with 0.2 additions |
| [Working with ideas](working-with-ideas.md) | Recording, deciding, changing your mind, forking, pruning, closing, and picking work back up | 0.1 |
| [Importing sources](importing.md) | Bringing a transcript, page or document into an idea through a staging file | 0.2 |
| [Consistency checks](consistency-checks.md) | Quick and full checks, findings, open conflicts, the gates, and conflicts with a resolved idea | 0.2 |
| [Settings](settings.md) | The six settings and how to set them | 0.1 and 0.2 |
| [Files and folders](files.md) | What the plugin writes, where, and what is committed | 0.1 and 0.2 |
| [Command reference](commands.md) | The writer's commands, for reading Claude's work or running them yourself | 0.1 and 0.2 |
| [Upgrading from 0.1 to 0.2](upgrading.md) | What a team must do together, and what changes for existing ideas | 0.2 |
| [Troubleshooting](troubleshooting.md) | Messages you may see, and what to do about each | 0.1 and 0.2 |

## Where to start

*   **New to the plugin:** read [Getting started](getting-started.md), then [Working with ideas](working-with-ideas.md).
*   **You have meeting notes or a wiki page to bring in:** read [Importing sources](importing.md).
*   **Claude says a check flagged something, or refused to confirm or resolve:** read [Consistency checks](consistency-checks.md).
*   **Your team is on 0.1:** read [Upgrading from 0.1 to 0.2](upgrading.md) before anyone upgrades.

## Words used in this guide

*   **Idea**: one problem being thought through, kept in one file, `.ideas/IDEA-NNN.md`.
*   **Entry**: one numbered claim in an idea, such as `R-1` (a requirement) or `CN-2` (a conclusion).
*   **The writer**: `bin/idea`, the plugin's script. It makes every change to an idea file. Claude decides what to write and the writer writes it, so numbers, dates and counters are never typed by hand.
*   **Report**: what Claude sends the writer for one turn: new entries and one-line changes to existing ones. The writer applies all of it, or none of it.
*   **The person**: you, the human working on the idea. Decisions such as confirming a conclusion are yours, and Claude asks before recording them.
*   **Staging file** (0.2): a proposed import, `.ideas/.imports/IMPORT-NNN.md`. Nothing in it is in an idea until you approve it.
*   **Finding** (0.2): a problem a consistency check reported, numbered `F-1`, `F-2`, and so on. It stays open until you settle it or dismiss it.
*   **Open conflict** (0.2): two standing entries joined by a `contradicts` link. While an idea has one, no conclusion can be confirmed in it and it cannot be resolved.

## The design documents

This guide describes how to use the plugin. The specifications are the authority on exact behaviour:

*   [`../designs/idea-plugin.md`](../designs/idea-plugin.md): the release 0.1 design (the writer, hooks, settings and skill).
*   [`../designs/idea-grammar.md`](../designs/idea-grammar.md): the grammar, meaning the exact rules for idea files, reports and staging files.
*   [`../designs/idea-import.md`](../designs/idea-import.md): the release 0.2 design (importing and consistency checks).

Where this guide and a specification differ, the specification is right; please report the difference.
