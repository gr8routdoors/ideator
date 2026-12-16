# Files and folders

Everything the plugin writes into your repository is in the ideas folder, `.ideas/` by default (the `ideas_dir` setting). Ideas and the index are committed and shared through git. Everything else there is per checkout and ignored by git.

## In the ideas folder

```text
.ideas/
  IDEA-001.md          an active or resolved idea                committed
  IDEA-002.md
  .archive/
    IDEA-003.md        an abandoned or superseded idea           committed
  index.yml            one line per idea, rebuilt by the writer  committed
  .gitignore           written by the writer                     committed
  .lock                the writer's lock                         ignored
  .imports/            staging files (0.2)                       ignored
    IMPORT-002.md
    counter
  .review/             check records (0.2)                       ignored
    reviewer/          copies of the standard and EGM's persona
    IDEA-001/          one folder per idea or staging file with checks
    IMPORT-002/
  .scratch/            Claude's temporary files (0.2)            ignored
```

| Path | What it is | In git |
|---|---|---|
| `IDEA-NNN.md` | An active or resolved idea | yes |
| `.archive/IDEA-NNN.md` | An abandoned or superseded idea | yes |
| `index.yml` | One line per idea: title, status, date opened, `resolves_into`. Rebuilt from the idea files by every writing command | yes |
| `.gitignore` | Ignores `.lock`, and from 0.2 `.imports/` and `.review/` | yes |
| `.lock` | Held while the writer writes, so two writes never interleave | no |
| `.imports/IMPORT-NNN.md`, `.imports/counter` | Imports waiting for approval, and the counter that numbers them | no |
| `.review/<ID>/` | For each idea and staging file with checks: the copy of the file as last checked, the running check and its bundle, the findings, and the counts the prompt notice shows | no |
| `.review/IMPORT-NNN/sources/` | The writer's copies of an import's sources, with their SHA-256. Deleted on merge or discard | no |
| `.review/reviewer/` | Copies of the idea standard and EGM's persona (or the built-in reviewer brief), which the reviewer reads | no |
| `.scratch/` | Temporary files Claude writes: a long report, a pasted source. Has its own `.gitignore` holding `*`. The writer deletes each file once used | no |

Because `.imports/` and `.review/` are not committed:

*   **imports waiting** are visible only in the checkout where they were staged;
*   **findings and dismissals** are per checkout. A teammate's checkout runs its own checks, and its gates rely on its own records.

## Outside the repository

The plugin keeps two small files in Claude Code's per-user plugin data folder (`~/.claude/plugins/data/idea-<marketplace>/` for an installed plugin):

| File | What it is |
|---|---|
| `digests.json` | The hash of each idea and staging file as the writer last wrote or adopted it, used to notice changes made outside the writer |
| `active.json` | The selected idea for each repository |

Claude Code deletes this folder when you uninstall the plugin. Your ideas and index stay in the repository as plain Markdown and YAML.

A plugin loaded with `--plugin-dir` uses a different data folder (`idea-inline`). It therefore does not share the selected idea, or the record of what it wrote, with an installed copy.

## What you may edit

Nothing in the ideas folder is meant to be edited by hand. Claude's edit tools are refused there, except in `.scratch/`. If you do edit an idea file yourself, the writer notices, and refuses to write that idea until you accept the change with `idea adopt` or undo it (see [Working with ideas](working-with-ideas.md#direct-edits-are-refused)). A staging file cannot be adopted: discard it and stage again.

`index.yml` never needs a hand edit, even after a merge conflict in it. The writer does not read the index when writing, so the next writing command, or `idea reindex`, replaces it.

## Branches

Numbers are allocated within one checkout, and an idea is meant to be worked by one session at a time. If two branches both add an idea, or both add entries to one idea, merging them can produce two files with one ID or one identifier on two entries. `idea check` reports this. Fix the file by hand, then run `idea adopt`. Automatic renumbering is on the roadmap's backlog.
