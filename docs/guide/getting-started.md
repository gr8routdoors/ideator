# Getting started

Install the plugin, open your first idea, and know what to expect when you come back.

## What you need

*   **Claude Code** on macOS or Linux ([Known limits](reference.md#known-limits)).
*   **`python3` 3.9 or later** on your `PATH`.
*   **A git repository.** Ideas are files committed with your code.

No other plugin is needed: the reviewers the checks and hostile reviews use ship with `idea`.

## Install

Add this repository's marketplace, then install the plugin:

```bash
claude plugin marketplace add gr8routdoors/ideator
claude plugin install idea@ideator
```

To try the plugin from a checkout of this repository instead, load it alone with `claude --plugin-dir ./plugins/idea`. A plugin loaded this way keeps its own data folder, apart from an installed copy's ([Files and folders](reference.md#files-and-folders)).

Every setting has a default, so there is nothing to configure ([Settings](reference.md#settings)).

## Your first idea

1.  **Start a Claude Code session in your repository and talk through a problem.** When the discussion looks worth keeping (several requirements or options, a decision someone will later ask "why" about), Claude proposes opening an idea. Say yes. Or ask directly: "open an idea for the retry policy". The skill is also available as `/idea:idea`.
2.  **Claude opens the idea**, `.ideas/IDEA-001.md`, with a title and the problem in your words, and selects it. The **selected idea** is the one Claude records into; ask Claude to switch to another whenever you like.
3.  **Keep talking.** After each turn that changes the idea, Claude records what was learned and says in a line or two what moved.
4.  **Commit the `.ideas/` folder** with the rest of your work, so your team has it: the idea, `index.yml` and `.gitignore`. That `.gitignore` keeps the folder's per-checkout files out of git ([Files and folders](reference.md#files-and-folders)).

From then on, a notice under each message you send shows the selected idea:

```text
Selected idea: IDEA-001 — Retry policy for batch jobs
```

It is shown to you only. When the idea has open findings or open Flaws, which you meet on the [Consistency checks](consistency-checks.md) and [Flaws and hostile reviews](hostile-reviews.md) pages, the notice counts them too, naming up to five Flaws: `· 2 open Flaws (FL-1 contradiction, FL-4 gap)`.

## Coming back later

Each new session starts with a one-line summary of your ideas, for example:

```text
idea: 2 active, 1 stalled, 0 changed outside the writer, 1 import waiting, 1 open finding
```

Claude offers to deal with anything that needs you, and to pick up the idea your work concerns. What each count means is in [Session start](reference.md#session-start).

**Next:** [What's in an idea](ideas.md).
