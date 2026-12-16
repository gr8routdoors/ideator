# Troubleshooting

Messages you may see, and what to do about each. The plugin's own messages start with `idea:` or come from the writer through Claude.

## Installing and loading

**`claude plugin list` shows `idea` as failed to load, and there are no hooks or skill.**
EGM is not installed, usually because its marketplace was not added. Run `claude plugin marketplace add google/elephant-goldfish-model`. Claude Code then installs EGM, and `idea` loads. See [Getting started](getting-started.md#install).

**`idea plugin inactive: python3 3.9 or later not found`**
Session start found no `python3`, or one older than 3.9. Install Python 3.9 or later and make sure `python3` is on the `PATH` Claude Code sees. Until then the plugin does nothing, and the edit guard is off.

**`… · EGM persona not found; checks use the built-in reviewer brief`** (0.2)
Session start could not find EGM's reviewer persona in Claude Code's record of installed plugins. Checks still run, using a short brief that ships with the plugin, and are marked "persona missing". To fix it, install EGM from its marketplace (`claude plugin install egm@egm`, after adding its marketplace) rather than loading it with `--plugin-dir`, and start a new session.

**The plugin will not install on claude.ai.**
claude.ai refuses plugins that ship a `bin/` folder. Use Claude Code.

## Editing

**`Idea files are written only by the idea writer. Use idea record (or another idea subcommand) …`**
Claude tried to edit a file in the ideas folder directly. Claude records the change through the writer instead; no action is needed.

**`idea: edit guard failed; this edit was not checked`**
The hook that refuses direct edits hit an error, so an edit went through unchecked. If the edit was to an idea file, the next session start reports it as changed outside the writer.

**Session start says `1 changed outside the writer`, or the writer refuses with "run `idea check IDEA-NNN`; if the change is wanted, run `idea adopt IDEA-NNN`, otherwise undo it".**
An idea file was changed by something other than the writer, such as a shell command or your editor. Claude shows you what `idea check` reports and asks whether you want the change. If yes, Claude runs `idea adopt`; if not, undo it (for example `git checkout -- .ideas/IDEA-NNN.md`). A staging file changed this way cannot be adopted: discard it and stage again.

**Every idea is reported as changed outside the writer.**
The writer was run with a different `--state` folder from the one Claude Code gives the hooks, for example by hand or from a `--plugin-dir` session. Use the command prefix from session start.

## Checks and gates (0.2)

**`IDEA-001 has an open finding on what CN-2 depends on: F-4 (CN-2)`, `IMPORT-002 has an open finding: F-1`, or `IDEA-001 has open findings: F-1, F-2`.**
A gate is waiting on findings about what you are agreeing to: a confirmation on the findings about the conclusion and what it depends on, a merge on every finding of the import, and resolving on every finding of the idea. Ask Claude to show them, then fix, record or dismiss each one ([Consistency checks](consistency-checks.md#findings)). If the message ends `settle it there`, the finding is in another idea, and is settled in that idea.

**`3 more open findings do not block confirming CN-2: F-7, F-8, F-9. They block resolving IDEA-001.`**
Not an error. These findings are about entries the confirmation does not depend on. They stay open and counted, and you settle them before resolving, or whenever you like.

**`IDEA-001 has changes no consistency check has covered`, or `IDEA-001 needs a full check before a conclusion is confirmed` (or `before it is resolved`).**
The gate needs a check, usually a full one, that read the idea as it stands. Claude runs it and tries again. This happens most after an upgrade, after `auto_check` was turned off, or after changes made without `--session`.

**`… needs a full check …: the quick checks since check 6 cannot stand in for one (…)`**
You fixed what a gate's full check found, but the quick checks of the fixes cannot replace another full check. The parenthesis says why: for example, another change was made besides the fixes, a new entry entered what the conclusion depends on, or a quick check raised a finding that blocks. Claude runs the full check again ([Consistency checks](consistency-checks.md#fixes-dont-start-the-checking-over)).

**`check 4 is running (session …, started …)`**
A check is still running. If it is this session's, Claude waits for it. If another session started it, Claude ends it at a gate rather than make you wait. A check older than 30 minutes counts as lost, and the next command starts a new one.

**`IDEA-001 has an open conflict: I-3 contradicts CN-1; settle one side first (invalidate, kill or supersede it)`**
Two standing entries are recorded as contradicting each other, which blocks confirming and resolving. Decide which side no longer holds, and Claude settles it ([Consistency checks](consistency-checks.md#open-conflicts)). If the message goes on `A-2 in IDEA-003 is in a resolved idea: take it down from here with invalidate`, see [Conflicts with a resolved idea](consistency-checks.md#conflicts-with-a-resolved-idea).

**The gate keeps raising new findings.**
Each full check reads the whole idea. Only findings about what you are agreeing to block a confirmation; the rest are named as not blocking. To avoid another full check after fixing what one found, make only the fixes before confirming, so their quick checks can stand in. A dismissed finding, or one already open, is not raised again in this checkout.

**Claude says checks are unavailable in this session.**
Session start received no session ID, so Claude's commands keep no check records. This is a fallback that should not normally happen. Start a new session.

**`IDEA-012 could not be written after IDEA-003 was: …`**
A take-down wrote the resolved idea, but writing the active idea failed. Claude runs `idea record --repair IDEA-003` to add the missing half, then sends the rest of the report again.

## Imports (0.2)

**`an imported claim cannot be recorded in IDEA-001 directly`**
Claims from a document must be staged and approved. Claude stages them instead ([Importing sources](importing.md)).

**`IDEA-001 has changed since IMPORT-002 was shown, and the import's effects changed; the staging file was refreshed`**
The idea changed after you saw the import, for example in another session, and some items now work out differently or cannot apply. Claude shows you what changed. Drop or replace any blocked item, and approve again.

**`IMPORT-002 has changed since it was shown`**
The staging file changed after Claude showed it to you. Claude shows it again and asks for your approval of the current version.

**`IDEA-001 is not active; discard IMPORT-002`**
The import's target was closed. Discard the import, or restore the idea and stage again.

**Claude cannot open the source.**
The plugin fetches nothing. Paste the text, save it to a file, or connect the tool that reaches it.

**A headless run (`claude -p`) stops before merging or confirming.**
Approving a merge and confirming a conclusion need a person. Finish them in an interactive session.

## The index and branches

**Session start or `idea check` says the index differs from a rebuild, or `index.yml` has merge-conflict markers.**
The next writing command replaces it. To fix it now, ask Claude to reindex.

**`idea check` reports two files with one ID, or one identifier on two entries.**
Two branches added the same numbers and were merged. Fix the file by hand, then have Claude run `idea adopt`.

## Size

**Claude says the idea is over its budget.**
Prune answered questions, fork a sub-problem, or close the idea. You can also raise the idea's budget ([Working with ideas](working-with-ideas.md#keeping-an-idea-small)).
