# Troubleshooting

Messages you may see, and what to do about each. A heading in code is a message, quoted as the code writes it, with `…` for the part that varies; other headings describe a symptom.

## Installing and loading

### Claude Code lists `idea` as failed to load

EGM's marketplace was not added before installing. Run `claude plugin marketplace add google/elephant-goldfish-model`, then start a new session ([Install](getting-started.md#install)).

### `idea plugin inactive: python3 3.9 or later not found`

Install Python 3.9 or later, and make sure `python3` is on the `PATH` Claude Code sees. Until then the plugin does nothing, and direct edits to idea files are not refused.

### `EGM persona not found; checks use the built-in reviewer brief`

Checks still run, with a short brief that ships with the plugin. To use EGM's reviewer, install EGM from its marketplace rather than loading it with `--plugin-dir`, and start a new session.

### The plugin will not install on claude.ai

claude.ai refuses plugins that ship a `bin/` folder. Use Claude Code.

## Editing

### `Idea files are written only by the idea writer.`

Claude tried to edit a file in the ideas folder directly. It records the change through the writer instead; nothing for you to do.

### `edit guard failed; this edit was not checked`

The hook that refuses direct edits hit an error. If the edit was to an idea file, the next session start reports it as changed outside the writer.

### `changed outside the writer`, or `if the change is wanted, run`

An idea file was changed by something other than the writer. Claude shows you the change and asks whether you want it ([Direct edits are refused](working-with-ideas.md#direct-edits-are-refused)). If every idea changed since the last commit is reported, the writer was run with a different `--state` folder from the plugin's data folder; use the command prefix from session start ([Running the writer yourself](reference.md#running-the-writer-yourself)).

## Checks

### `… has an open finding on what … depends on: …`, or `… open findings: …`

Confirming, resolving or merging is waiting for findings ([What waits for a check](consistency-checks.md#what-waits-for-a-check)). Ask Claude to show them, then resolve or dismiss each ([Findings](consistency-checks.md#findings)). If the message ends `settle it there`, the finding is in another idea, and is resolved or dismissed there.

### `… do not block confirming …`

Not an error: these findings are about entries the confirmation does not depend on. Resolve or dismiss them before resolving the idea.

### `… has changes no consistency check has covered`, or `… needs a full check …`

Claude runs the check and tries again. This is common after `auto_check` was turned off, or after changes made by running the writer yourself without `--session`.

### `… the quick checks since check … cannot stand in for one (…)`

Something other than fixes changed since the last full check; the parenthesis says what. Claude runs the full check again. To avoid it, make only the fixes between a full check and the confirmation.

### `check … is running (session …, started …)`

Claude waits for its own check, and ends another session's check rather than make you wait.

### `… has an open conflict: … settle one side first (invalidate, kill or supersede it)`

Decide which side no longer holds, and Claude settles it ([Open conflicts](consistency-checks.md#open-conflicts)). If the message adds `is in a resolved idea: take it down from here`, see [When a resolved idea turns out wrong](consistency-checks.md#when-a-resolved-idea-turns-out-wrong).

### Claude says checks are unavailable in this session

Session start received no session ID, so nothing is checked. Start a new session.

### `… could not be written after … was: …`

A take-down wrote the resolved idea but not the active one. Claude repairs it (`idea record --repair`) and sends the rest of the report again.

## Imports

### `an imported claim cannot be recorded`

Claims from a document are staged for your approval ([Importing sources](importing.md)). Claude stages them instead.

### `… and the import's effects changed; the staging file was refreshed`

The idea changed after you saw the import, for example in another session. Claude shows you what changed; approve again.

### `… has changed since it was shown`

The staging file changed after you saw it. Claude shows it again.

### `… is not active; discard …`

The import's target idea was closed. Discard the import, or restore the idea and approve the import again.

### Claude cannot open the source

The plugin fetches nothing. Paste the text, save it to a file, or connect the tool that reaches it.

### A `claude -p` run stops before a merge or a confirmation

Both need a person. Finish them in an interactive session.

## The index, branches and size

### The index differs from a rebuild, or `index.yml` has merge-conflict markers

The next write replaces it. To fix it now, ask Claude to run `idea reindex`.

### `idea check` reports two files with one ID, or two entries with one identifier

Two branches were merged ([Branches and merges](reference.md#branches-and-merges)).

### Claude says the idea is over its budget

Prune, fork or close ([Keeping an idea small](working-with-ideas.md#keeping-an-idea-small)).

**Back to:** [the guide](README.md).
