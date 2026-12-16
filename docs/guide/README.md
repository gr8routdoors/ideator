# The `idea` user guide

`idea` is a Claude Code plugin that keeps the reasoning behind a decision in a file, so a team can pick a problem back up without discussing it all again. You talk a problem through with Claude. Claude records what you work out in an **idea**: one Markdown file in your repository, holding the requirements, the options, the open questions, what was decided, and what was tried and dropped.

This guide describes the current release, v0.2.0. For an older release, read the guide at that release's git tag.

## Read it in this order

| Page | What you learn |
|---|---|
| 1. [Getting started](getting-started.md) | Install the plugin and open your first idea |
| 2. [What's in an idea](ideas.md) | How to read an idea file: its entries, where each came from, and how they link |
| 3. [Working with ideas](working-with-ideas.md) | The everyday loop: recording, deciding, changing your mind, closing, coming back |
| 4. [Consistency checks](consistency-checks.md) | How Claude catches contradictions, and why it sometimes asks you to settle one before confirming |
| 5. [Importing sources](importing.md) | Bringing a meeting transcript, a wiki page or a document into an idea |
| [Reference](reference.md) | Settings, the files the plugin writes, and the writer's commands |
| [Upgrading from 0.1](upgrading.md) | What a team on 0.1 must do together |
| [Troubleshooting](troubleshooting.md) | Messages you may see, and what to do |

## Words used on several pages

*   **Idea:** one problem being thought through, in one file, `.ideas/IDEA-NNN.md`.
*   **Entry:** one numbered claim in an idea, such as `R-1` (a requirement) or `CN-2` (a conclusion).
*   **Selected idea:** the idea Claude records into, shown in the notice under each message. One per repository; ask Claude to switch.
*   **Standing:** an entry that still counts. It stops standing when it is moved to Discarded, **set aside** by a `kills` or `supersedes` link, or **taken down** by an entry of another idea ([When a resolved idea turns out wrong](consistency-checks.md#when-a-resolved-idea-turns-out-wrong)).
*   **The writer:** the plugin's script, `bin/idea`. Claude decides what to write; the writer writes it, numbering, dating and checking everything, and refuses any change that would break the file's rules. The guide names its commands as `idea check`, `idea adopt` and so on: you ask Claude to run them ("check the idea"); they are not commands on your `PATH` ([Running the writer yourself](reference.md#running-the-writer-yourself)).
*   **Report:** what Claude sends the writer for one turn. The writer applies all of it, or none of it.
*   **Staging file:** a proposed import, `.ideas/.imports/IMPORT-NNN.md`. Nothing in it reaches an idea until you approve it.
*   **Quick and full check:** the two consistency checks. A quick check reads each change in the background; a full check reads the whole idea, and runs before you confirm a conclusion or resolve an idea.
*   **Finding:** a problem a consistency check reported, numbered `F-1`, `F-2`, … It stays open until you settle or dismiss it.
*   **Open conflict:** two standing entries recorded as contradicting each other. While an idea has one, no conclusion can be confirmed in it and it cannot be resolved.

Each page defines its other terms where they first appear.

## The specifications

The guide explains what to do and why. The exact rules live in the specifications, and the guide links to them rather than copying them:

*   [`idea-grammar.md`](../designs/idea-grammar.md): what an idea file is made of, every legal change, and the exact file formats.
*   [`idea-plugin.md`](../designs/idea-plugin.md): the writer, the hooks, the index and the settings.
*   [`idea-import.md`](../designs/idea-import.md): importing, consistency checks and the gates.
*   [`idea-standard.md`](../../plugins/idea/standards/idea-standard.md): the judgments the grammar leaves open, such as when an insight has enough evidence.

## For maintainers: keeping this guide current

For whoever changes the plugin; readers can stop above.

*   **Describe the current release only,** in the present tense. What changed between releases goes in [`upgrading.md`](upgrading.md) and the [release notes](../releases/); plans go only in the [roadmap](../roadmap.md).
*   **Explain and link; don't copy rules.** A list of conditions, flags or legal transitions lives in a spec, and the guide links to its section. Keep a rule here only when the reader can see it happen or act on it.
*   **One home per fact.** Other pages link to it.
*   `tests/test_guide.py` checks that every link and anchor in the guide and the project README resolves, that the example idea in [What's in an idea](ideas.md) is a valid idea file, that the settings table matches the plugin manifest, and that the messages quoted in [Troubleshooting](troubleshooting.md) still exist in the code.
