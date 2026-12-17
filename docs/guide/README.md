# The `idea` user guide

This guide is for people using the `idea` plugin in Claude Code: what an idea is, and how to work with one. It describes the current release, v0.2.0, as tested with Claude Code 2.1.348; Claude Code's own menus and messages may differ in later versions. For an older release, read the guide at that release's git tag. What the plugin is for, and the specifications behind it, are in the [project README](../../README.md).

## Read it in this order

| Page | What you learn |
|---|---|
| 1. [Getting started](getting-started.md) | Install the plugin and open your first idea |
| 2. [What's in an idea](ideas.md) | How to read an idea file: its entries, where each came from, and how they link |
| 3. [Working with ideas](working-with-ideas.md) | The everyday loop: recording, deciding, changing your mind, closing, coming back |
| 4. [Consistency checks](consistency-checks.md) | How Claude catches contradictions, and what waits for them |
| 5. [Importing sources](importing.md) | Bringing a meeting transcript, a wiki page or a document into an idea |
| [Reference](reference.md) | Settings, files, the writer's commands, and known limits |
| [Troubleshooting](troubleshooting.md) | Messages you may see, and what to do |
| [Upgrading from 0.1](upgrading.md) | Only for teams that used release 0.1 |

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
*   **Open conflict:** two standing entries recorded as contradicting each other ([Open conflicts](consistency-checks.md#open-conflicts)).
*   **Staging file:** a proposed import, waiting for your approval ([Importing sources](importing.md)).

## For maintainers: keeping this guide current

For whoever changes the plugin; readers can stop above.

*   **Describe the current release only,** in the present tense. What a team must change between releases goes in [`upgrading.md`](upgrading.md); plans go only in the [roadmap](../roadmap.md); measurements go only in the [release notes](../releases/).
*   **Explain and link; do not copy rules.** A list of conditions, flags or thresholds lives in a spec, and the guide links to its section. Keep a rule here only when the reader can see it happen or act on it.
*   **One home per fact.** Other pages link to it. The glossary above defines and links; it states no rules.
*   **Say what is enforced.** Distinguish what the writer refuses from what Claude is instructed to do.
*   **When the import design's "Gates" changes,** reread "What waits for a check" in [Consistency checks](consistency-checks.md); no test can check it.
*   `tests/test_guide.py` checks that every link and anchor in the guide and the project README resolves, that the example in [What's in an idea](ideas.md) is a valid idea and report and its vocabulary tables match the grammar, that the install commands in the project README and [Getting started](getting-started.md) agree, that the settings table matches the plugin manifest, that the version above matches it, and that the messages quoted in [Troubleshooting](troubleshooting.md) and the example notices in Getting started still exist in the code.
