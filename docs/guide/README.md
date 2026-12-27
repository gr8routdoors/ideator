# The `idea` user guide

This guide is for people using the `idea` plugin in Claude Code: what an idea is, and how to work with one. Use the plugin when a decision will be asked about later: the idea file keeps why it was made, what was ruled out, and what is still open, so anyone, including Claude in a later session, can pick it up from the file alone. It describes the current release, v0.5.0, as tested with Claude Code 2.1.351; Claude Code's own menus and messages may differ in later versions. For an older release, read the guide at that release's git tag. What the plugin is for, and the specifications behind it, are in the [project README](../../README.md).

## Read it in this order

| Page | What you learn |
|---|---|
| 1. [Getting started](getting-started.md) | Install the plugin and open your first idea |
| 2. [What's in an idea](ideas.md) | How to read an idea file: its entries, where each came from, and how they link |
| 3. [Working with ideas](working-with-ideas.md) | The everyday loop: recording, deciding, changing your mind, closing, coming back |
| 4. [Consistency checks](consistency-checks.md) | How Claude catches contradictions, and what waits for them |
| 5. [Importing sources](importing.md) | Bringing a meeting transcript, a wiki page or a document into an idea, seeing when one has changed, and taking an import back |
| 6. [Flaws and hostile reviews](hostile-reviews.md) | Having an idea torn apart by a reviewer, and working through what it finds |
| [Reference](reference.md) | Settings, files, the writer's commands, and known limits |
| [Troubleshooting](troubleshooting.md) | Messages you may see, and what to do |
| [Upgrading](upgrading.md) | For teams that used an earlier release |

## Words used on several pages

Each is defined once, where the link points.

*   **Idea:** one problem being thought through, in one file, `.ideas/IDEA-NNN.md` ([What's in an idea](ideas.md)).
*   **Entry:** one numbered claim in an idea, such as `R-1` (a requirement) or `CN-2` (a conclusion) ([Entries](ideas.md#entries)).
*   **Standing:** an entry that still counts: not moved to Discarded, set aside or taken down ([How an idea changes](ideas.md#how-an-idea-changes)).
*   **The writer:** the plugin's script, which makes every change to an idea; Claude decides what to write. Its commands are written `idea check`, `idea adopt` and so on: you ask Claude to run them; they are not on your `PATH` ([Running the writer yourself](reference.md#running-the-writer-yourself)).
*   **Report:** what Claude sends the writer for one turn ([An example](ideas.md#an-example)).
*   **Selected idea:** the idea Claude records into ([Getting started](getting-started.md#your-first-idea)).
*   **`idea check`:** the writer's check of a file's structure ([The structural check](working-with-ideas.md#the-structural-check-idea-check)).
*   **Quick and full check:** the two consistency checks, which look for contradictions in meaning ([Two checks](consistency-checks.md#two-checks)).
*   **Finding:** a problem a consistency check reported ([Findings](consistency-checks.md#findings)).
*   **Flaw:** a problem a reviewer found in an idea, kept in the idea until you fix, accept or reject it ([Flaws](hostile-reviews.md#flaws)).
*   **Hostile review:** a reviewer reading a whole idea, and its sources, to find its Flaws ([A hostile review](hostile-reviews.md#a-hostile-review)).
*   **Source:** a document an idea draws on, listed in it with its address ([Sources and citations](ideas.md#sources-and-citations)).
*   **Citation:** the passage of a source an entry rests on, with its hash, the day it was read, and the reason ([Sources and citations](ideas.md#sources-and-citations)).
*   **Staging file:** a proposed import, waiting for your approval ([Importing sources](importing.md)).
*   **Quick undo** and **correcting import:** the two ways to take a merged import back ([Taking an import back](importing.md#taking-an-import-back)).

Maintainers: how this guide is kept current is in the [release process](../releases/README.md#keeping-the-user-guide-current).
