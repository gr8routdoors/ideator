# Command reference

Claude runs these commands for you. This page is for reading what Claude did, for scripts, and for running the writer yourself. The exact arguments, results and refusals of each command are in the design documents: [`../designs/idea-plugin.md`](../designs/idea-plugin.md), "The writer: `bin/idea`", and [`../designs/idea-import.md`](../designs/idea-import.md), "The writer: staging, changing and merging" and "The commands".

## The command prefix

Every command needs global options naming the folders. The session-start hook gives Claude the full prefix, with absolute paths:

```text
python3 <plugin root>/bin/idea --dir <ideas folder> --state <plugin data folder> --default-budget <budget_lines> [--session <id>] [--persona <path>] [--no-auto-check]
```

| Option | Meaning | Since |
|---|---|---|
| `--dir` | The ideas folder, absolute | 0.1 |
| `--state` | The plugin's data folder, absolute. Use the same one Claude Code gives the hooks, or every idea looks changed outside the writer | 0.1 |
| `--default-budget` | The size budget for new ideas | 0.1 |
| `--session` | Keep check records, and apply the record gates | 0.2 |
| `--persona` | The path of EGM's persona file, for the reviewer | 0.2 |
| `--no-auto-check` | Prepare no quick check after ordinary changes (`auto_check` off) | 0.2 |

There are no defaults. A missing or relative `--dir` or `--state` exits with code 2.

**Running commands yourself.** Without `--session`, the writer keeps no check records and applies no record gates, as in release 0.1. A change made this way is an uncovered change at the next command run with `--session`. The open-conflict rule applies either way.

Every command prints one JSON object. `"ok": true` with exit code 0 means it worked. `"ok": false` with an `error` and a `hint`, and exit code 1, means it was refused and nothing was written. Exit code 2 is a usage error.

## Ideas

| Command | What it does | Since |
|---|---|---|
| `open --title T --problem TEXT [--resolves-into R]… [--budget N]` | Opens a new idea and selects it | 0.1 |
| `record IDEA-NNN [--reconcile] [--report PATH]` | Applies a report (on stdin, or from `PATH`). From 0.2, refuses imported claims, which must be staged | 0.1 |
| `record --repair IDEA-NNN` | Adds the link a take-down cut short left missing | 0.2 |
| `fork IDEA-NNN --from Q-n --title T [--problem TEXT] [--budget N]` | Makes an open question its own idea, and selects it | 0.1 |
| `fork --repair IDEA-MMM` | Adds a missing `forked to` line to the source of a fork | 0.1 |
| `retitle IDEA-NNN [--title T] [--problem TEXT]` | Changes the title or replaces the problem | 0.1 |
| `resolves-into IDEA-NNN --add VALUE` / `--drop VALUE` | Changes what the idea's thinking is for | 0.1 |
| `budget IDEA-NNN --lines N` | Changes the size budget (100 or more) | 0.1 |
| `prune IDEA-NNN --entries Q-a,Q-b` | Removes answered questions into History | 0.1 |
| `resolve IDEA-NNN --summary TEXT` | Closes as resolved. Gated from 0.2 | 0.1 |
| `archive IDEA-NNN --status abandoned --reason TEXT` | Closes as abandoned | 0.1 |
| `archive IDEA-NNN --status superseded --by IDEA-MMM --reason TEXT` | Closes as superseded by another idea | 0.1 |
| `restore IDEA-NNN` | Makes a closed idea active again | 0.1 |
| `adopt IDEA-NNN` | Accepts a file changed outside the writer, if it is valid | 0.1 |
| `select IDEA-NNN` / `select --none` | Sets or clears the selected idea for this repository | 0.1 |

`--reconcile` marks a report sent after reading the whole idea. Only such a report may change entries already in the file (moves, merges, answers, closing a risk, `kills` and `supersedes` links, take-downs) or record your decisions (confirmations, priorities, accepted risks). A report without it can only add.

`--report PATH` (0.2) reads the report from a file instead of stdin, because Claude Code refuses very long commands. Claude writes that file in `.ideas/.scratch/`, and the writer deletes it once the command has run.

## Imports (0.2)

| Command | What it does |
|---|---|
| `stage IDEA-NNN [--source NAME PATH]… [--report PATH]` | Stages an import into an idea |
| `stage --new --title T --problem TEXT [--resolves-into R]… [--budget N] [--source NAME PATH]… [--report PATH]` | Stages an import that opens a new idea |
| `record IMPORT-NNN [--source NAME PATH]… [--report PATH]` | Adds staged entries and changes |
| `drop IMPORT-NNN --items I-new3,C-2` | Removes items from a staging file |
| `replace IMPORT-NNN --item R-new2` | Replaces one item; the new entry or change is on stdin |
| `merge IMPORT-NNN --approved-by NAME --expect DIGEST` | Merges an approved staging file, and returns the receipt. Gated |
| `discard IMPORT-NNN` | Deletes a staging file and its records |

Each `--source` gives a document name and a file holding the text Claude read. With `--session`, the writer keeps a copy for the reviewer and returns its SHA-256 in the receipt.

`--expect` is the digest of the staging file as you were last shown it. The merge is refused if the file changed since.

## Checks (0.2)

These need `--session`.

| Command | What it does |
|---|---|
| `review-bundle ID [--full]` | Prepares a check of an idea or staging file by hand; `--full` for a full check |
| `review-bundle IDEA-NNN --full --confirming [--report PATH]` | Prepares the full check before a confirmation, with the confirming report on stdin or in `PATH`. The report is not applied; the bundle lists the entries the confirmation depends on |
| `findings ID --record N` | Records check N's findings, one line each on stdin as `<item> \| <what is wrong> \| <what would fix it>`, or `No findings.` |
| `findings ID --record N --incomplete REASON` | Ends check N without findings |
| `findings ID --resolve F-n --how TEXT --entry E` | Resolves a finding, naming the entry that settled it |
| `findings ID --resolve F-n --how TEXT` | Dismisses a finding |
| `findings ID` | Lists findings, open first |

A running check older than 30 minutes counts as lost, and the next command prepares a new one.

The result of a gated command may carry `not_blocking`, the open findings that did not block it, and `stand_in`, when the quick checks of fixes stood in for another full check.

## Looking

| Command | What it does | Since |
|---|---|---|
| `status` | Active ideas, the stalled ranking and files changed outside the writer; from 0.2 also imports waiting, open findings and open conflicts. Writes nothing | 0.1 |
| `check [IDEA-NNN or IMPORT-NNN]` | Failures, warnings and information. Exits 1 if there is any failure. Writes nothing | 0.1; staging files from 0.2 |
| `reindex` | Rebuilds `index.yml` | 0.1 |
| `hook session-start` / `prompt` / `pre-tool` | The hooks' entry points | 0.1 |
