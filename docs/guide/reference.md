# Reference

Things to ask Claude, the settings, the files the plugin keeps, what session start shows, the writer's commands, and known limits.

## Things to ask

You work with ideas by asking Claude in your own words. Some everyday requests:

| Ask | See |
|---|---|
| "open an idea for the retry policy" | [Opening an idea](working-with-ideas.md#opening-an-idea) |
| "switch to IDEA-002" | [Your first idea](getting-started.md#your-first-idea) |
| "we're going with O-2" | [Weighing options and deciding](working-with-ideas.md#weighing-options-and-deciding) |
| "A-3 turned out to be wrong" | [Changing your mind](working-with-ideas.md#changing-your-mind) |
| "fork Q-7 into its own idea" | [Forking a sub-problem](working-with-ideas.md#forking-a-sub-problem) |
| "check the idea" | [The structural check](working-with-ideas.md#the-structural-check-idea-check) |
| "run the full check on IDEA-001" | [Two checks](consistency-checks.md#two-checks) |
| "show me the open findings" | [Findings](consistency-checks.md#findings) |
| "import this page into IDEA-001" | [Importing sources](importing.md) |
| "drop Q-new4" | [Keep, drop, change](importing.md#keep-drop-change) |
| "what changed under I-4?" | [When a source has changed](importing.md#when-a-source-has-changed) |
| "are the sources of IDEA-001 still as they were?" | [When a source has changed](importing.md#when-a-source-has-changed) |
| "undo that import" | [Right after the merge: a quick undo](importing.md#right-after-the-merge-a-quick-undo) |
| "take out everything from the vendor SLA draft" | [Later: a correcting import](importing.md#later-a-correcting-import) |
| "forget the pasted chat" | [Copies of sources](importing.md#source-text-is-treated-as-data) |
| "resolve the idea" | [Closing an idea](working-with-ideas.md#closing-an-idea) |
| "show me the idea writer's command prefix" | [Running the writer yourself](#running-the-writer-yourself) |

## Settings

Settings are per person and not committed, so teammates may set them differently. Set them with `/plugin configure idea@ideator` in a session, or `claude plugin configure idea@ideator --values-stdin` in a terminal, then start a new session: Claude learns them at session start.

| Setting | Default | Values | Effect |
|---|---|---|---|
| `ideas_dir` | `.ideas` | a folder, relative to the repository root | Where ideas are kept. A team should agree on one: the plugin does not notice a second folder. |
| `creation` | `suggest` | `off`, `suggest`, `auto` | Whether Claude opens ideas only when asked (`off`), proposes one and waits for your yes (`suggest`), or opens one and says so (`auto`). |
| `summaries` | `true` | `true`, `false` | Whether Claude says what moved after each change. Reopened questions and warnings are always reported. |
| `budget_lines` | `1000` | 100 or more | The size budget given to each new idea. Existing ideas keep theirs. |
| `check_model` | `sonnet` | `sonnet`, `opus`, `haiku`, `inherit` | The model consistency checks run on; `inherit` uses your session's model. |
| `auto_check` | `true` | `true`, `false` | Whether the quick check runs after ordinary changes ([What checks cost](consistency-checks.md#what-checks-cost)). |
| `hostile_model` | `inherit` | `inherit`, `opus`, `sonnet`, `haiku` | The model hostile reviews run on; `inherit` uses your session's model ([A hostile review](hostile-reviews.md#a-hostile-review)). |

## Files and folders

Everything the plugin writes into your repository is in the ideas folder, `.ideas/` unless `ideas_dir` says otherwise. Ideas and the index are committed and shared through git; everything else is per checkout ([Known limits](#known-limits)).

| Path | What it is | Committed |
|---|---|---|
| `IDEA-NNN.md` | An active or resolved idea | yes |
| `.archive/IDEA-NNN.md` | An abandoned or superseded idea | yes |
| `index.yml` | One line per idea, rebuilt by the writer. It never needs a hand edit, even after a merge conflict: the next write, or `idea reindex`, replaces it | yes |
| `.gitignore` | Written by the writer | yes |
| `.lock` | Held while the writer writes | no |
| `.imports/` | Imports waiting for approval; in `merged/`, a record of each merge, and until the idea is next written the copies a [quick undo](importing.md#right-after-the-merge-a-quick-undo) restores | no |
| `.review/` | Check records, findings and bundles; the reviewer's copies of the idea standard (and the extract of it quick checks read), the check reviewer's persona and the hostile reviewer's persona; the texts a hostile review was given | no |
| `.sources/` | The text of each imported source as it was read, kept until you [forget it](importing.md#source-text-is-treated-as-data), or discard the only import that read it | no |
| `.scratch/` | Claude's temporary files, deleted once used | no |

Outside the repository, in **the plugin's data folder** (Claude Code's per-user folder for the plugin), the plugin keeps the selected idea for each checkout, and a hash of each file as the writer last wrote it, to notice changes made outside the writer. A plugin loaded with `--plugin-dir` uses a different data folder from an installed copy.

## Session start

At the start of each session, and after Claude Code compacts a conversation, you see a one-line summary ([example](getting-started.md#coming-back-later)), and Claude is given the detail behind it:

*   the selected idea;
*   the active ideas, with their open questions, open risks and warnings;
*   [stalled](working-with-ideas.md#when-an-idea-is-stalled) ideas, with the reasons;
*   idea files [changed outside the writer](working-with-ideas.md#direct-edits-are-refused);
*   imports waiting for your approval;
*   each idea's open findings and open Flaws;
*   passages that the selected idea rests on and that have [changed](importing.md#when-a-source-has-changed) in a file of the repository, each change once;
*   ideas not yet [migrated](upgrading.md#upgrading-from-04-to-05) from an earlier release, if any.

Long lists are shortened to fit. The exact contents are in the plugin design ([Hooks](../designs/idea-plugin.md#hooks)).

## Branches and merges

Numbers are allocated within one checkout, and an idea is meant to be worked by one session at a time. If two branches both add an idea, or entries to one idea, merging them can give two files one ID, or two entries one identifier, and `idea check` reports it. Fix it in your own editor: give the later idea or entry the next free number, and change the citations of it (links, `from` lists, History rows) that came from the same branch. Then ask Claude to run `idea adopt` on each idea you changed, and `idea reindex`. The writer does not renumber automatically.

## Running the writer yourself

Claude runs the writer for you. To run it yourself, for a script or to look at your ideas, ask Claude to show you the command prefix it was given at session start ("show me the idea writer's command prefix"), and use it exactly: with another data folder, ideas look changed outside the writer. Every command prints one JSON object, except `passages`, which prints text to read. The designs specify each command's arguments, results, refusals and exit codes ([The writer](../designs/idea-plugin.md#the-writer-binidea); for imports and checks, [The commands](../designs/idea-import.md#the-commands); for sources, [The commands](../designs/idea-sources.md#the-commands)).

The commands you are most likely to want:

| Command | What it does |
|---|---|
| `status` | Active ideas, stalled ideas, imports waiting, open findings and Flaws, and merges that can be quickly undone. Writes nothing |
| `check [IDEA-NNN or IMPORT-NNN]` | Failures, warnings and information. Exits 1 on any failure. Writes nothing |
| `findings IDEA-NNN` | The idea's findings, open first |
| `sources IDEA-NNN` | The idea's sources, and whether each passage it cites is still as it was read. Writes nothing |
| `passages IDEA-NNN I-4` / `passages IMPORT-NNN` | Prints entries, or the items of a waiting import, beside the passages they rest on. Writes nothing |
| `adopt IDEA-NNN` | Accepts a file changed outside the writer, if it still follows the grammar |
| `reindex` | Rebuilds `index.yml` |
| `migrate` | Brings every idea into this release's form now; any change does it anyway |
| `undo IMPORT-NNN --forget` | Deletes a merge's record and its copies |
| `sources IDEA-NNN --forget S-n` | Deletes this checkout's copies of a source's text |
| `select IDEA-NNN` / `select --none` | Sets or clears the selected idea |

The others open, record, fork, close and restore ideas, and stage, change, merge, discard and undo imports.

## Known limits

*   **Claude Code only, on macOS and Linux.** It does not run on Windows, and claude.ai refuses plugins that ship a `bin/` folder.
*   **One selected idea per checkout,** shared by every session in it.
*   **Findings, dismissals and waiting imports are per checkout,** because `.imports/` and `.review/` are not committed. A teammate's checkout runs its own checks, and may raise a finding you dismissed.
*   **Headless runs cannot approve:** in `claude -p`, checks and hostile reviews run to the end, but Claude stops before confirming a conclusion, merging an import or settling a Flaw, and says what waits.
*   **Only files of the repository are watched.** A page, or a file in another repository, is compared when Claude reads it again, not before. Files over 2 MB are left out at session start; `idea check` compares them.
*   **A changed passage is any changed text,** a comma too. You judge whether it matters.
*   **Copies of sources are per checkout.** A teammate sees that a passage changed, but not always what it said before.
*   **Numbers can collide across branches** ([Branches and merges](#branches-and-merges)).
*   **A quick undo works only in the checkout that merged,** for the latest merge into an idea, until the idea is next written; anything else is taken back by a correcting import ([Taking an import back](importing.md#taking-an-import-back)).
*   **Checks cost tokens** ([What checks cost](consistency-checks.md#what-checks-cost)), and a hostile review more ([A hostile review](hostile-reviews.md#a-hostile-review)).
*   **A hostile review finds many problems, not all,** and raises some that are not real: you judge each one.

Measurements and newer limits are in the [release notes](../releases/), and planned work in the [roadmap](../roadmap.md).

**Back to:** [the guide](README.md).
