# Reference

The settings, the files the plugin keeps, the writer's commands, and known limits.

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

## Files and folders

Everything the plugin writes into your repository is in the ideas folder, `.ideas/` unless `ideas_dir` says otherwise. Ideas and the index are committed and shared through git; everything else is per checkout.

| Path | What it is | Committed |
|---|---|---|
| `IDEA-NNN.md` | An active or resolved idea | yes |
| `.archive/IDEA-NNN.md` | An abandoned or superseded idea | yes |
| `index.yml` | One line per idea, rebuilt by the writer. It never needs a hand edit, even after a merge conflict: the next write, or `idea reindex`, replaces it | yes |
| `.gitignore` | Written by the writer | yes |
| `.lock` | Held while the writer writes | no |
| `.imports/` | Imports waiting for approval | no |
| `.review/` | Check records, findings and bundles; the reviewer's copies of the idea standard and EGM's persona; the writer's copies of import sources | no |
| `.scratch/` | Claude's temporary files, deleted once used | no |

Because `.imports/` and `.review/` are not committed, imports waiting, findings and dismissals are visible only in the checkout that made them.

Outside the repository, in **the plugin's data folder** (Claude Code's per-user folder for the plugin), the plugin keeps the selected idea for each checkout, and a hash of each file as the writer last wrote it, to notice changes made outside the writer. A plugin loaded with `--plugin-dir` uses a different data folder from an installed copy.

## Branches and merges

Numbers are allocated within one checkout, and an idea is meant to be worked by one session at a time. If two branches both add an idea, or entries to one idea, merging them can give two files one ID, or two entries one identifier, and `idea check` reports it. Fix it in your own editor: give the later idea or entry the next free number, and change the citations of it (links, `from` lists, History rows) that came from the same branch. Then ask Claude to run `idea adopt` on each idea you changed, and `idea reindex`. The writer does not renumber automatically.

## Running the writer yourself

Claude runs the writer for you. To run it yourself, for a script or to look at your ideas, ask Claude to show you the command prefix it was given at session start ("show me the idea writer's command prefix"). It has this form, with absolute paths:

```text
python3 <plugin root>/bin/idea --dir <ideas folder> --state <the plugin's data folder> --default-budget <budget_lines> …
```

`--state` must be the plugin's data folder, or every idea changed since the last commit looks changed outside the writer. Without `--session`, which Claude's prefix includes, the writer keeps no check records, and a change you make counts as unchecked at the next command that has one.

Every command prints one JSON object. Exit code 0 with `"ok": true` means it worked. Exit code 1 with `"ok": false`, an `error` and a `hint` means it was refused, and nothing was written (except when a take-down was cut short; see [Troubleshooting](troubleshooting.md)). `check` also exits 1, with `"ok": true`, when it finds a failure. Exit code 2 is a usage error.

The commands you are most likely to want:

| Command | What it does |
|---|---|
| `status` | Active ideas, stalled ideas, imports waiting, open findings and conflicts. Writes nothing |
| `check [IDEA-NNN or IMPORT-NNN]` | Failures, warnings and information. Exits 1 on any failure. Writes nothing |
| `findings IDEA-NNN` | The idea's findings, open first |
| `adopt IDEA-NNN` | Accepts a file changed outside the writer, if it still follows the grammar |
| `reindex` | Rebuilds `index.yml` |
| `select IDEA-NNN` / `select --none` | Sets or clears the selected idea |

The others open, record, fork, close and restore ideas, and stage, change, merge and discard imports. Each is specified, with its arguments, results and refusals, in the plugin design ([The writer](../designs/idea-plugin.md#the-writer-binidea)) and the import design ([The commands](../designs/idea-import.md#the-commands)).

## Known limits

*   **Claude Code only, on macOS and Linux.** claude.ai refuses plugins that ship a `bin/` folder.
*   **One selected idea per checkout,** shared by every session in it.
*   **Findings, dismissals and waiting imports are per checkout** ([Files and folders](#files-and-folders)).
*   **Headless runs cannot approve:** in `claude -p`, Claude stops before confirming a conclusion or merging an import.
*   **Numbers can collide across branches** ([Branches and merges](#branches-and-merges)).
*   **Checks cost tokens** ([What checks cost](consistency-checks.md#what-checks-cost)).

Measurements and newer limits are in the [release notes](../releases/), and planned work in the [roadmap](../roadmap.md).

**Back to:** [the guide](README.md).
