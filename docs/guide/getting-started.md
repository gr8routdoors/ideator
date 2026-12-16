# Getting started

## What you need

*   **Claude Code** on macOS or Linux. The plugin does not run on claude.ai, or on Windows yet.
*   **`python3` 3.9 or later** on your `PATH`.
*   **A git repository.** Ideas are files committed with your code.
*   **EGM**, the Elephant-Goldfish Model plugin. It is a required dependency: its reviewer persona is what checks an idea from a fresh point of view. Installing `idea` installs it, provided its marketplace has been added.

## Install

Add EGM's marketplace first, then this one, then install the plugin:

```bash
claude plugin marketplace add google/elephant-goldfish-model
claude plugin marketplace add gr8routdoors/ideator
claude plugin install idea@ideator      # also installs egm@egm
```

**The order matters.** Without EGM's marketplace, Claude Code installs `idea` with a warning but does not load it at all: no hooks, no skill. Adding EGM's marketplace afterwards installs EGM, and `idea` loads.

Every setting has a default, so there is nothing to configure. To change one, see [Reference: settings](reference.md#settings).

## Your first idea

1.  **Start a Claude Code session in your repository and talk through a problem.** When the discussion looks worth keeping (several requirements or options, a decision someone will later ask "why" about), Claude proposes opening an idea. Say yes. Or ask directly: "open an idea for the retry policy". The skill is also available as `/idea:idea`.
2.  **Claude opens the idea**, `.ideas/IDEA-001.md`, with a title and the problem in your words, and selects it. The **selected idea** is the one Claude records into; ask Claude to switch to another idea whenever you like.
3.  **Keep talking.** After each turn that changes the idea, Claude records what was learned and says in a line or two what moved.
4.  **Commit the `.ideas/` folder** with the rest of your work, so your team has it: the idea, `index.yml` and `.gitignore`. That `.gitignore` keeps the folder's per-checkout files out of git ([Files and folders](reference.md#files-and-folders)).

From then on, a notice under each message you send shows the idea you are working in:

```text
Active idea: IDEA-001 — Retry policy for batch jobs
```

When the idea has open findings or open conflicts (see [Consistency checks](consistency-checks.md)), the notice counts them too, as in `… · 1 open finding · 1 open conflict`. It is shown to you only; it costs Claude no tokens.

## Coming back later

Each new session starts with a one-line summary of your ideas, for example:

```text
idea: 2 active, 1 stalled, 0 changed outside the writer, 1 import waiting, 1 open finding
```

Claude gets the list behind it, and offers to deal with anything that needs you: a **stalled** idea, a file **changed outside the writer**, an **import waiting** for approval, or an **open finding**. Each is explained in the guide as you reach it. If your work concerns one of the ideas, Claude offers to pick it up and reads that file. The file is written so that it alone tells Claude the problem, the current conclusions and the next open question.

**Next:** [What's in an idea](ideas.md).
