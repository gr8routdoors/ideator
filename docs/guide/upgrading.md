# Upgrading from 0.1 to 0.2

Only for teams that used release 0.1. The [release notes](../releases/v0.2.0.md) list every change.

## What changes

*   **Contradictions are checked.** A quick check runs after changes, and confirming, resolving and merging wait for a check ([What waits for a check](consistency-checks.md#what-waits-for-a-check)). The first check of an existing idea takes it as it stands, so contradictions already in it are looked for the next time a conclusion in it is confirmed or it is resolved, which runs a full check.
*   **The fresh-reader check is now the full check.** It also looks for contradictions, keeps its findings until they are resolved or dismissed, and no longer judges whether a `stated` entry says only what you said.
*   **Claims from documents are staged.** In 0.1, Claude could record a quoted claim as an `imported` insight or assumption directly. Now every imported claim goes through a staging file you approve, and imported entries can be of any kind ([Importing sources](importing.md)).
*   **Checks no longer ask to read files,** and they now run to the end in `claude -p` runs ([Known limits](reference.md#known-limits)).
*   **[Session start](reference.md#session-start) and the notice under each message** also show imports waiting, open findings and open conflicts.
*   **Two new settings**, `check_model` and `auto_check` ([Settings](reference.md#settings)), and **new per-checkout folders** in `.ideas/` ([Files and folders](reference.md#files-and-folders)).

## Upgrade the whole team together

Release 0.1 cannot read every file 0.2 writes: it refuses the new notes, links and Resolution lines that imports and take-downs add. It also applies none of 0.2's rules, so a teammate on 0.1 could confirm a conclusion 0.2 would refuse. Every file 0.1 wrote is valid in 0.2 as it stands. The details are in the import design ([Non-Functional Requirements](../designs/idea-import.md#non-functional-requirements), "Rollout & Rollback").

## Steps

1.  Update the plugin:

    ```bash
    claude plugin update idea@ideator
    ```

2.  Start a new session. If you loaded EGM with `--plugin-dir`, install it from its marketplace instead, so checks use its reviewer.
3.  Ask Claude to "check all ideas" (`idea check`, which costs no tokens). Release 0.1 accepted `contradicts` links freely, so existing ideas may already have [open conflicts](consistency-checks.md#open-conflicts), and confirming and resolving wait until each is settled.

**Back to:** [the guide](README.md).
