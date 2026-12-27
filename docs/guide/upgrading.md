# Upgrading

For teams that used an earlier release. The release notes list every change: [0.5.0](../releases/v0.5.0.md), [0.4.0](../releases/v0.4.0.md), [0.3.0](../releases/v0.3.0.md), [0.2.0](../releases/v0.2.0.md). From an older release, follow each section in turn, oldest first.

## Upgrading from 0.4 to 0.5

### What changes

*   **Ideas list their sources.** Every idea gains a `## Sources` section, and an imported entry cites a source by number, with the passage, a hash of it, and the reason ([Sources and citations](ideas.md#sources-and-citations)). The plugin can then say when a passage has changed ([When a source has changed](importing.md#when-a-source-has-changed)).
*   **Imports are shown beside their passages,** printed from the text that was read ([The summary](importing.md#the-summary)).
*   **Your ideas are migrated, once.** The first change made with 0.5 in a folder, or `idea migrate`, rewrites every idea file in it: each document that entries named becomes a source, with its old name as the title, and the entries cite it by number. Nothing is made up: these citations have no hash and no reason, because nobody recorded what was read. They stay valid; `idea sources` calls them `not pinned`, or `not read here` when it cannot open the document. To pin one, import the document again. Until the migration, session start says how many ideas are not yet migrated. The rules are in the design ([Migrating existing ideas](../designs/idea-sources.md#migrating-existing-ideas)).
*   **If an import waiting from 0.4 cites a document,** 0.5 can only discard it. Claude can still read its file, and stage the document again.
*   **0.5 cannot quickly undo a merge made with 0.4,** because every change, the undo included, migrates the idea first. Undo it before you upgrade, or use a correcting import.
*   **Copies of source texts are kept longer,** in the new folder `.ideas/.sources/`, which is not committed: once an import is merged, until you ask Claude to forget them, not until the idea is next written ([Source text is treated as data](importing.md#source-text-is-treated-as-data)).
*   **`--persona` is gone.** A script that still runs the writer with it gets an error; leave the option out.

### Upgrade the whole team together

Release 0.4 cannot read a migrated idea at all, so a teammate still on 0.4 is locked out of every idea once one person has migrated.

### Steps

1.  Before anyone upgrades, finish what is waiting: merge or discard the imports `idea status` lists, quickly undo a merge you want undone, and merge open branches that touch ideas where that is easy.
2.  Agree a moment with your team, and everyone updates the plugin and starts a new session:

    ```bash
    claude plugin update idea@ideator
    ```

3.  **On `trunk`, before anyone branches,** one person asks Claude to run `idea migrate`, and commits the result on its own ("Migrate ideas to release 5").
4.  A branch from before the upgrade still merges: git may show conflicts in lines both sides changed, and the next change converts what the branch brought in.

## Upgrading from 0.3 to 0.4

### What changes

*   **No EGM.** The plugin no longer needs or reads the Elephant-Goldfish Model plugin, and installs without its marketplace ([Install](getting-started.md#install)). If you installed EGM only for `idea`, you no longer need it.
*   **The plugin's own reviewers.** Consistency checks use the plugin's check reviewer persona in place of EGM's comprehension persona, and hostile reviews a sharper version of the plugin's hostile reviewer. Both run as reviewer agents the plugin defines, `idea:check-reviewer` and `idea:hostile-reviewer`, which can only read ([Consistency checks](consistency-checks.md#two-checks)).
*   **Release 0.3's reviewer copies are deleted.** The first check deletes `comprehension.md` and `reviewer-brief.md` from `.ideas/.review/reviewer/` and copies the new persona; there is no "persona missing" state or warning any more. Findings and check records from 0.3 are read as they are.
*   **`--persona` is ignored.** A session started before the upgrade, or a script that runs the writer with `--persona`, keeps working; 0.5 removes the option.
*   **Taking an import back.** A merge can be quickly undone until the idea is next written, and a correcting import can withdraw entries ([Taking an import back](importing.md#taking-an-import-back)). Each merge now keeps a record in `.ideas/.imports/merged/`, which is not committed.

Nothing is migrated: 0.4 reads every file 0.3 wrote as it is.

### Upgrade the whole team together

A correcting import writes a `withdrawn` History row, which 0.3 does not know: a teammate still on 0.3 cannot read that idea at all. The design gives the details ([Changes to the grammar](../designs/idea-undo-and-reviewers.md#changes-to-the-grammar)).

### Steps

1.  Agree a moment with your team, and everyone updates the plugin:

    ```bash
    claude plugin update idea@ideator
    ```

2.  Start a new session.

## Upgrading from 0.2 to 0.3

### What changes

*   **Flaws replace open conflicts.** A contradiction is now a Flaw of type `contradiction`, beside four other types, and every Flaw is fixed, accepted or rejected with a reason ([Flaws and hostile reviews](hostile-reviews.md)). Release 2's `contradicts` links are retired: a report can no longer write one.
*   **Your ideas are migrated, once.** The first change made with 0.3 in a folder, or `idea migrate`, upgrades every idea file in it in one write: each open conflict becomes a contradiction Flaw, raised by `release 2 contradicts link`, and every file gains the empty `## Flaws` and `### Fixed` sections. Until then, session start says how many ideas are not yet migrated. The rules are in the design ([Migrating release 2's contradictions](../designs/idea-hostile-review.md#migrating-release-2s-contradictions)).
*   **The notice under each message** reads `Selected idea: …` (it read `Active idea: …`) and counts open Flaws, naming up to five.
*   **A new setting,** `hostile_model` ([Settings](reference.md#settings)).
*   **A staging file from 0.2** that records a `contradicts` link is refused until Claude restages that item as a Flaw.

### Upgrade the whole team together

Release 0.2 cannot read a file with Flaws in it, and it does not apply the Flaw rules, so a teammate still on 0.2 could confirm a conclusion 0.3 would refuse. The design explains the details ([Non-Functional Requirements](../designs/idea-hostile-review.md#non-functional-requirements)).

### Steps

1.  Agree a moment with your team, and everyone updates the plugin:

    ```bash
    claude plugin update idea@ideator
    ```

2.  **On `trunk`, before anyone branches,** one person asks Claude to run `idea migrate`, and commits the result on its own ("Migrate ideas to release 3"). Every branch then starts from migrated files. Two branches that migrate the same files themselves write the same text, which git merges cleanly; Flaws added later on two branches can still clash, like any new entries ([Branches and merges](reference.md#branches-and-merges)).
3.  Ask Claude to "check all ideas". The open Flaws the migration created hold up confirming and resolving, as the open conflicts did, until each is fixed or rejected.

## Upgrading from 0.1 to 0.2

### What changes

*   **Contradictions are checked.** A quick check runs after changes, and confirming, resolving and merging wait for a check ([What waits for a check](consistency-checks.md#what-waits-for-a-check)). The first check of an existing idea takes it as it stands, so contradictions already in it are looked for the next time a conclusion in it is confirmed or it is resolved, which runs a full check.
*   **The fresh-reader check is now the full check.** It also looks for contradictions, keeps its findings until they are resolved or dismissed, and no longer judges whether a `stated` entry says only what you said.
*   **Claims from documents are staged.** In 0.1, Claude could record a quoted claim as an `imported` insight or assumption directly. Now every imported claim goes through a staging file you approve, and imported entries can be of any kind ([Importing sources](importing.md)).
*   **Checks no longer ask to read files,** and they now run to the end in `claude -p` runs ([Known limits](reference.md#known-limits)).
*   **[Session start](reference.md#session-start) and the notice under each message** also show imports waiting, open findings and open conflicts (open Flaws from 0.3).
*   **Two new settings**, `check_model` and `auto_check` ([Settings](reference.md#settings)), and **new per-checkout folders** in `.ideas/` ([Files and folders](reference.md#files-and-folders)).

### Upgrade the whole team together

Release 0.1 cannot read every file 0.2 writes: it refuses the new notes, links and Resolution lines that imports and take-downs add. It also applies none of 0.2's rules, so a teammate on 0.1 could confirm a conclusion 0.2 would refuse. Every file 0.1 wrote is valid in 0.2 as it stands. The details are in the import design ([Non-Functional Requirements](../designs/idea-import.md#non-functional-requirements), "Rollout & Rollback").

### Steps

1.  Update the plugin:

    ```bash
    claude plugin update idea@ideator
    ```

2.  Start a new session.
3.  Ask Claude to "check all ideas" (`idea check`, which costs no tokens). Release 0.1 accepted `contradicts` links freely, so existing ideas may already have open conflicts, which release 3 turns into contradiction Flaws.

**Back to:** [the guide](README.md).
