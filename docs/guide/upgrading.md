# Upgrading from 0.1 to 0.2

Release 0.2 adds [importing](importing.md) and [consistency checks](consistency-checks.md). This page is everything that changes for someone who used 0.1. The release notes are in [`../releases/v0.2.0.md`](../releases/v0.2.0.md).

## Upgrade the whole team together

Release 0.1 cannot read every file 0.2 writes (it refuses the new `also in`, `invalidates` and `invalidated by` lines; see [grammar §4](../designs/idea-grammar.md#4-links)), and it applies none of 0.2's rules, so a teammate on 0.1 could confirm a conclusion 0.2 would refuse. Every file 0.1 wrote is valid in 0.2 as it stands.

## Upgrade

```bash
claude plugin update idea@ideator
```

Then start a new session. If you loaded EGM with `--plugin-dir`, install it from its marketplace instead, so checks use its reviewer.

## Right after upgrading

**Ask Claude to check every idea.** Release 0.1 accepted `contradicts` links freely, so existing ideas may already have [open conflicts](consistency-checks.md#open-conflicts). Confirming and resolving wait until each is settled.

## What changes

*   **Contradictions are checked.** A quick check runs after every change, and confirming, resolving and merging wait for a check ([What waits for a check](consistency-checks.md#what-waits-for-a-check)). The first check of an existing idea takes it as it stands, so contradictions already in it are looked for at its next confirmation or resolve, which runs a full check.
*   **The fresh-reader check is now the full check.** It also looks for contradictions, keeps its findings until you settle them, and no longer judges whether a `stated` entry says only what you said.
*   **Claims from documents are staged.** In 0.1, Claude could record a quoted claim as an `imported` insight or assumption directly. Now every imported claim goes through a staging file you approve, a single claim in one line. Imported entries can be of any kind.
*   **Checks no longer ask to read files.** The reviewer reads only copies inside your project, and runs complete in `claude -p`.
*   **Session start and the notice under each message** also show imports waiting, open findings and open conflicts.
*   **Two new settings**, `check_model` and `auto_check` ([reference](reference.md#settings)).
*   **New per-checkout folders** in `.ideas/`: `.imports/`, `.review/` and `.scratch/`, never committed ([reference](reference.md#files-and-folders)). Imports waiting and findings are therefore visible only in the checkout that made them.
