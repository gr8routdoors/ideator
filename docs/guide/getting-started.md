# Getting started

## What you need

*   **Claude Code.** The plugin does not run on claude.ai, which refuses plugins that ship a `bin/` folder.
*   **macOS or Linux.** Windows is not supported yet.
*   **`python3` 3.9 or later**, on your `PATH`. The writer uses only Python's standard library.
*   **`git`.** Ideas live in a git repository. Some features need git: finding ideas that changed outside the writer, and the "nothing landed" signal for stalled ideas.
*   **EGM**, the Elephant-Goldfish Model plugin (`google/elephant-goldfish-model`). It is a required dependency, and installing `idea` installs it. Its reviewer persona is what checks an idea file from a fresh point of view.

## Install

Add EGM's marketplace first, then this one, then install the plugin:

```bash
claude plugin marketplace add google/elephant-goldfish-model
claude plugin marketplace add gr8routdoors/ideator
claude plugin install idea@ideator      # also installs egm@egm
```

**The order matters.** If EGM's marketplace has not been added, Claude Code installs `idea` with a warning that `egm@egm` was not installed, and then does not load `idea` at all: no hooks, no skill. `claude plugin list` shows it as failed to load. To fix it, add EGM's marketplace; Claude Code then installs EGM and `idea` loads.

If `python3` 3.9 or later is missing, every new session shows one message, `idea plugin inactive: python3 3.9 or later not found`, and the plugin does nothing else.

Installing does not ask for settings. Every setting has a default; see [Settings](settings.md) to change them.

## Your first idea

1.  **Start a Claude Code session in your repository and talk through a problem.** With the default setting (`creation: suggest`), Claude proposes opening an idea once the discussion looks worth keeping: several requirements or options, a decision someone will later ask "why" about, or reasoning that spans sessions. Say yes. You can also ask directly: "open an idea for the retry policy". The skill is available as `/idea:idea` too.
2.  **Claude opens the idea.** It creates `.ideas/IDEA-001.md` with the title and the problem in your words, and selects it.
3.  **Keep talking.** After each turn that changes the idea, Claude sends the writer one report with what it learned. It might record a requirement you stated, an option you are weighing, or a question still open. With the default `summaries: true` setting, Claude then says in a line or two what moved.
4.  **Look at the file whenever you like.** It is plain Markdown. [What's in an idea](ideas.md) explains how to read it.
5.  **Commit it** with the rest of your work. Ideas are meant to be shared through git, like code.

From your next message on, Claude Code shows the selected idea under each message you send:

```text
UserPromptSubmit says: Active idea: IDEA-001 — Retry policy for batch jobs
```

This notice is for you. It is not added to Claude's context and costs no tokens.

## Coming back later

At the start of each session, a line under the session banner summarizes your ideas:

```text
SessionStart:startup says: idea: 2 active, 1 stalled, 0 changed outside the writer
```

Claude also receives a short list of active and stalled ideas. If none is selected and your work concerns one, Claude offers to pick it up. Once you choose one, Claude reads that file. The file is written so that a reader with nothing else can state the problem, the current conclusions and the next open question.

In release 0.2 the line also counts imports waiting for approval, open findings and open conflicts, for example `1 import waiting, 2 open findings, 1 open conflict`. See [Consistency checks](consistency-checks.md).

## What to read next

*   [Working with ideas](working-with-ideas.md): the everyday work, from recording to closing.
*   [What's in an idea](ideas.md): how an idea file is put together.
*   [Importing sources](importing.md): starting an idea from a document you already have.
