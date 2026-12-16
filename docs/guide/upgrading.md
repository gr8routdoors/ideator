# Upgrading from 0.1 to 0.2

## Before you upgrade

**Upgrade the whole team together.** Release 0.1 cannot read every file 0.2 writes, and it does not enforce 0.2's rules:

*   0.1 refuses idea files with the new notes and links (`also in`, `invalidates`, `invalidated by`), so a teammate on 0.1 cannot work on an idea that holds them.
*   0.1 applies neither the open-conflict rule nor the gates. A teammate on 0.1 could confirm a conclusion or resolve an idea that 0.2 would refuse.

Every idea file 0.1 wrote is valid in 0.2, and needs no change.

## Upgrade

```bash
claude plugin update idea@ideator
```

Then start a new session. Session start now gives Claude a command prefix with `--session`, so checks are kept, and it reads the two new settings, `check_model` and `auto_check` ([Settings](settings.md)).

If you loaded EGM with `--plugin-dir`, install it from its marketplace instead. Session start finds EGM's reviewer persona through Claude Code's record of installed plugins. Without it, checks use a built-in brief, are marked "persona missing", and session start warns.

## Right after upgrading

**Run a check on every idea.** Ask Claude to check your ideas. Release 0.1 accepted `contradicts` links of any age, including links into ideas that were later resolved. Existing ideas may therefore already have **open conflicts**. Confirming a conclusion and resolving are refused in those ideas until each conflict is settled ([Consistency checks](consistency-checks.md#open-conflicts)).

## What changes for existing ideas

*   **The first check is a baseline.** The first command with checks on an existing idea takes the file as it stands as checked. Your next change is the first thing a quick check reads.
*   **The first confirmation or resolve runs a full check.** A baseline is not a full check, so contradictions already in an idea are looked for at its next confirmation or resolve.
*   **Imported claims must be staged.** In 0.1, Claude could record a single claim from a document as an `imported` insight or assumption. In 0.2, `record` refuses imported claims: they go through a staging file you approve ([Importing sources](importing.md)). A single quoted claim is shown in one line.
*   **The fresh-reader check is now the full check.** It reads the same file, also looks for contradictions, and no longer judges whether a `stated` entry says only what you said. Its findings are kept until you settle or dismiss them.
*   **No more read prompts for checks.** The reviewer reads only copies inside your project, so it no longer asks permission to read files in the plugin's or EGM's folders, and it runs complete in `claude -p`.
*   **New lines at session start and under each message:** imports waiting, open findings and open conflicts.

## What a team shares, and what it does not

*   **Shared through git:** ideas and the index, including any change that settles a finding.
*   **Per checkout:** imports waiting, findings and dismissals, and check records. A teammate's checkout runs its own checks.

See [Files and folders](files.md).

The release notes are in [`../releases/v0.2.0.md`](../releases/v0.2.0.md).
