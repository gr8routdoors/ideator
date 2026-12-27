# Troubleshooting

Messages you may see, and what to do about each. A heading in code is a message, quoted as the code writes it, with `…` for the part that varies; other headings describe a symptom.

## Installing and loading

### Claude Code lists `idea` as failed to load

Release 0.3 and earlier needed EGM's marketplace; since 0.4 no other plugin is needed. Update the plugin (`claude plugin update idea@ideator`) and start a new session ([Upgrading from 0.3 to 0.4](upgrading.md#upgrading-from-03-to-04)).

### `idea plugin inactive: python3 3.9 or later not found`

Install Python 3.9 or later, and make sure `python3` is on the `PATH` Claude Code sees. Until then the plugin does nothing, and direct edits to idea files are not refused.

### The plugin will not install on claude.ai

Use Claude Code ([Known limits](reference.md#known-limits)).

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

### `… cannot confirm … as a conclusion: …` or `… open Flaws: …`

An open Flaw targets what you are confirming, or the idea still has open Flaws when you resolve it. Fix, accept or reject each one named (a contradiction can only be fixed or rejected), and Claude tries again ([What a Flaw holds up](hostile-reviews.md#what-a-flaw-holds-up)). If the message says `settle it there`, the Flaw belongs to another idea. For a contradiction with a resolved idea, see [When a resolved idea turns out wrong](consistency-checks.md#when-a-resolved-idea-turns-out-wrong).

### `… is a hostile review of … not yet merged; merge or discard it first`

An idea has one hostile review waiting at a time. Finish that one (approve it, or ask Claude to discard it), then ask for the new review.

### `… is an import for review: stage the decision as an option`

The import is [for review](importing.md#importing-documents-to-review-them), so it holds no conclusions. Claude stages the decision as an option; you choose it after the import.

### `… stages a contradicts link (…), retired in release 3: …`

A staging file from release 2 records a contradiction the old way. Claude drops or replaces that item and stages the contradiction as a Flaw.

### `… not yet migrated …; the next change migrates the folder, or run idea migrate`

Session start found idea files from release 0.4 or earlier. Nothing is wrong: the next change upgrades the whole folder ([Upgrading from 0.4 to 0.5](upgrading.md#upgrading-from-04-to-05)).

### Claude says checks cost more until the plugin is reinstalled

Claude Code could not start the plugin's own reviewer agent (`idea:check-reviewer` or `idea:hostile-reviewer`), for example because the plugin's agents did not load, so Claude ran a general-purpose subagent with the same instructions. The check or review is the same, but costs more. Reinstall or update the plugin, and start a new session.

### Claude says checks are unavailable in this session

Session start received no session ID, so nothing is checked. Start a new session.

### `… could not be written after … was: …`

A take-down wrote the resolved idea but not the active one. Claude repairs it (`idea record --repair`) and sends the rest of the report again.

## Imports

### `an imported claim cannot be recorded in … directly`

Claims from a document are staged for your approval ([Importing sources](importing.md)). Claude stages them instead.

### `… and the import's effects changed; the staging file was refreshed`

The idea changed after you saw the import, for example in another session. Claude shows you what changed; approve again.

### `… has changed since it was shown`

The staging file changed after you saw it. Claude shows it again.

### `… is not active; discard …`

The import's target idea was closed. Discard the import, or restore the idea and approve the import again.

### Claude cannot open the source

The plugin fetches nothing. Paste the text, save it to a file, or connect the tool that reaches it. If Claude can reach the page but the writer says `the writer cannot open it: give its text`, nothing is wrong: Claude saves the text to a file and stages the import again.

### `… has no "…". Cite a heading by its text, or lines`

Claude named a passage that is not in the source as it wrote it, for example a heading it shortened. It looks again and stages the import with the right name. The same goes for `… is there again on …. Cite more lines, or the heading`: the lines it chose appear twice in the document, so they would not say which place was meant.

### `… cites … with no reason: say why it rests on this passage`

Every new citation carries a reason. Claude adds it and stages the import again.

### `… was staged before sources were pinned. Import …`

The import was waiting when you upgraded from release 0.4. It can only be read, in its file, and discarded. Ask Claude to import the document again with this file's items as a draft, then to discard the old one ([Upgrading from 0.4 to 0.5](upgrading.md#upgrading-from-04-to-05)).

### A `claude -p` run stops before a merge or a confirmation

Both need a person ([Known limits](reference.md#known-limits)).

## Sources

### `Sources of … changed: …`

A passage in a file of the repository differs from what was imported. Nothing is blocked. Ask Claude what changed under the entry, and say whether the entry still holds ([When a source has changed](importing.md#when-a-source-has-changed)). Each change is said once; `idea check` keeps listing it.

### `text not in this checkout`

Claude cannot show what a changed passage said before, because this checkout has no copy: a teammate made the import, or the copy was forgotten ([Copies of sources](importing.md#source-text-is-treated-as-data)). The passage as it is now, the reason and the hash are still there. For a file in git, its history has the old text.

### `the address has a password in it`, or `the address has a signature or a token in it (…): give the plain address`

Ideas are committed, so the writer refuses an address that would let a reader in. Give the address without it. If a password was real, change it.

### `a link does not say where its branch ends`

A link to a file in another repository does not show where the branch's name stops and the path begins. Tell Claude the branch.

### `the clone is on no branch, and nothing shows that the file is as on the default one`

The file came from your own clone of another repository, with a single commit checked out, so the writer cannot say on which branch a teammate would find it. Tell Claude the branch, or check it out in that clone.

### `there is no file … in this repository`

The path is wrong, or the file is not in this checkout, for example because it is on another branch.

### `the writer reads this file itself: leave --source and --file out`

For a file in the repository the writer needs nothing but its path. Claude runs the command again without the text.

### `… is waiting and uses the text of …`

You asked to forget a source's text while an import that uses it is still waiting. Merge or discard that import, then ask again.

## Taking an import back

### `… can no longer be quickly undone here: …`

The merge cannot be quickly undone in this checkout: either the idea was written after it (the upgrade to 0.5 counts), or this checkout has no record of it (it was merged in another checkout, before release 0.4, or forgotten). Take it back with a correcting import; the message's hint gives the command Claude runs ([Later: a correcting import](importing.md#later-a-correcting-import)).

### `… was changed outside the writer since the merge`

The idea no longer reads as the merge wrote it. Claude runs `idea check` and shows you the change; a correcting import still works.

### A quick undo is refused because something `cites` the import

Another idea or another import cites an entry the merge created, for example `IDEA-006 cites I-8 in IDEA-004 (Q-1 is answered by it)`. An undo would hand that number to another entry later. Take the import back with a correcting import, which leaves a `withdrawn` row for the citation to follow.

### `… is staged against …; merge or discard it first`

Another import is waiting against the idea, staged against the merged file. Approve or discard it, then ask for the undo again.

### `… as merged is committed; if it was pushed, teammates may have its new numbers, and a correcting import is safer`

A warning, not a refusal: the writer cannot tell whether the commit was pushed. If it was, prefer a correcting import.

### `… links to …, which this import withdraws`

A correction either keeps the old entry in view, with a new entry that `supersedes` it, or withdraws it; not both. Tell Claude which.

### `… is a Flaw; a Flaw is rejected instead`

Flaws are not withdrawn. Reject the Flaw, with your reason ([Flaws](hostile-reviews.md#flaws)).

### `nothing in … to withdraw from …`

Nothing the import created, or nothing imported from that source, is still in the idea to withdraw. Claude shows you what it found and why each is not staged. For a source, check that its number (`S-2`) or name is one that the idea's `## Sources` lists.

### A teammate's Claude Code cannot read an idea

The teammate is on an earlier release. Release 0.4 cannot read a file with a `## Sources` section, which every idea has since 0.5; the team upgrades together ([Upgrading from 0.4 to 0.5](upgrading.md#upgrading-from-04-to-05)). Release 0.3 also refuses a file with a `withdrawn` History row (`line …: '| I-8 | - | withdrawn | …' is not a History row`).

## The index, branches and size

### The index differs from a rebuild, or `index.yml` has merge-conflict markers

The next write replaces it. To fix it now, ask Claude to run `idea reindex`.

### `idea check` reports two files with one ID, or two entries with one identifier

Two branches were merged ([Branches and merges](reference.md#branches-and-merges)).

### Claude says the idea is over its budget

Prune, fork or close ([Keeping an idea small](working-with-ideas.md#keeping-an-idea-small)).

**Back to:** [the guide](README.md).
