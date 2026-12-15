---
name: idea
description: Track a hard problem and the reasoning through it in an idea file (.ideas/IDEA-NNN.md) - requirements, assumptions, questions, options, insights, conclusions and risks, each with where it came from. Use when a design discussion, decision or trade-off is worth keeping; when weighing options against requirements; when returning to earlier reasoning ("why did we decide…", "pick up IDEA-003"); and to fork, prune, close, restore or check an idea.
---

# Ideas

An **idea** is one Markdown file per problem, written only by the idea writer. You decide what goes in it; the writer does all the numbering, dating, History, counters and the index. The grammar is `docs/designs/idea-grammar.md` in the plugin's repository; the judgments are in `${CLAUDE_PLUGIN_ROOT}/standards/idea-standard.md`. Read the standard before writing your first report in a session.

## Ground rules

*   Run every writer command with the **command prefix from the session-start context** (`python3 …/bin/idea --dir … --state … --default-budget …`). Below, `idea <command>` means that prefix followed by the command. Without the prefix the writer exits 2. Write the prefix out in full in each command; do not put it in a shell variable, because the permission check refuses a command it cannot read.
*   **Never edit an idea file or `index.yml` directly**, not with Edit/Write and not with shell commands. Edits to the ideas folder are refused; shell edits are detected and block the next write.
*   The writer prints one JSON object. `"ok": false` means nothing was written: read `error` and `hint`, fix the report, and send it again.
*   Read **only the selected idea's file**. Read another idea only to follow a citation (`CN-3 in IDEA-004`).
*   Subagents never call the writer. They return findings to you; you send one report.

## When to open an idea

Follow the `creation` setting from the session-start context:

*   `off`: open an idea only when the person asks.
*   `suggest`: when a problem looks worth tracking (several requirements or options, a decision someone will later ask "why" about, reasoning that spans sessions), propose it in one line and wait for a yes.
*   `auto`: open one without asking, and say that you did.

Open with `idea open --title "<one line>" --problem "<the problem in the person's words>"` (add `--resolves-into <doc or spec>` when the thinking is for something). The new idea is selected.

When no idea is selected and the session-start context lists active ones, and the work concerns one of them, offer them with the AskUserQuestion tool. `idea select IDEA-NNN` selects one; then read its file once. You do not need to re-read it each turn: the writer's result says what changed. Re-read after the conversation is compacted.

## Writing a report

Send one report per turn that changed the idea: `idea record IDEA-NNN` with the report on stdin (use a heredoc with a quoted delimiter so nothing is expanded):

```bash
python3 …/bin/idea --dir … --state … --default-budget 1000 record IDEA-001 <<'REPORT'
**I-new1 — The vendor client already retries 429 responses three times.**
`discovered` · vendor/client.py · 2026-12-15
The retry happens inside the client library, before our code sees the error.
*narrows:* CN-1

**O-new1 — Add no retry of our own; rely on the vendor client.**
`derived` · from I-new1 · 2026-12-15
*addresses:* Q-1
*meets:* R-1
REPORT
```

### New entries

```text
**<P>-new<n> — <headline>**
<provenance line>
<body lines, optional>
<link and note lines, optional>
```

*   `<P>` is `R`, `A`, `Q`, `O`, `I`, `CN` or `RK` (never `D`; discarding is a move). Placeholders `I-new1`, `Q-new2`… get real numbers in order of first appearance; use them anywhere in the report, prose included.
*   A heading with a real number is refused: you cannot rewrite an entry. Correct one with a new entry that `supersedes` it, or a move.
*   Headlines are one line, without ` · `, not ending in `*`. Questions are written as questions.
*   Provenance, with today's date:
    *   `` `stated` · <person> · <date> `` for what a person said (only what they said)
    *   `` `discovered` · <file, command or place> · <date> ``
    *   `` `derived` · from <entries> · <date> ``
    *   `` `assumed` · - · <date> ``
    *   `` `imported` · <document>, <passage> · <date> `` (only for an insight or an assumption)
*   Body lines that begin with `\`, `*`, `#` or `|` must be escaped with one extra leading backslash.
*   Link lines on new entries: `*rests on:*`, `*supports:*`, `*narrows:*`, `*contradicts:*`, `*mitigates:*` (to risks) on any kind; `*addresses:* Q-1` (or the idea's own ID, for the whole problem) on options; `*meets:*` and `*fails:*` (to requirements) on options and conclusions; `*threatens:*` on risks; `*kills:*` (questions, options, insights) and `*supersedes:*` (same kind) set their targets aside. Cite other ideas as `R-2 in IDEA-004`.
*   Notes on new entries: `*priority:* should · <date> · <reason>` on a requirement (omit for `must`), `*confirmed by:* <person> · <date>` on a conclusion.

### Directives (one line each)

```text
**move <entry> → <A|Q|O|I|CN|D> [as "<new headline>"]** · <operation> · <reason>
**merge <entry> → <entry>** · <reason>
**answer <question> by <entry or entry in IDEA-NNN>**
**link <entry>** · <link name> · <entries>
**confirm <conclusion>** · <person>
**prioritize <requirement>** · <must|should|could|won't> · <reason>
**risk <risk> → <open|mitigated>** · <reason>
**risk <risk> → accepted** · <person> · <reason>
**risk <risk> → closed** · <reason>
**risk <risk> → happened as <entry>** · <reason>
```

`->` works for `→`. Legal moves only:

| Operation | Moves |
|---|---|
| `promoted` | `A`→`I`, `I`→`CN`, `O`→`CN` (choosing an option) |
| `demoted` | `CN`→`I`, `CN`→`Q`, `CN`→`O`, `I`→`Q`, `I`→`A` |
| `invalidated` | `R`, `A`, `I`, `CN` → `D` (shown false; a requirement that does not apply) |
| `killed` | `Q`, `O`, `I` → `D` (not pursued; rejecting an option) |
| `reframed` | `A`→`Q` (should be asked, not assumed), `Q`→`O` (really a candidate answer) |

A question is never promoted: record what settles it as its own insight or conclusion and `answer` the question with it. Risks and discarded entries never move; resolved questions cannot be moved or forked. Identifiers in a report mean the entries as they were when the report began; the writer follows moves made earlier in the same report (so `move O-1 → CN` then `answer Q-1 by O-1` works).

### Reconciling reports

Pass `--reconcile` only after reading the **whole** idea file in this session. It is required for: `move`, `merge`, `answer`, `risk → closed/happened/accepted`, `confirm`, `prioritize`, `kills` and `supersedes` links, and `confirmed by` or `priority` notes on new entries. Everything else only adds and needs no flag. Findings assembled from elsewhere (for example a subagent's notes you have not checked against the file) go without it.

### The person's decisions

`confirm`, any priority (including on a new requirement) and `risk → accepted` record a person's decision. **Ask the person first**, record the name they give, and send it in a reconciling report. Never confirm a conclusion or accept a risk on your own judgment.

## Using the kinds

*   **Requirements:** what any answer must respect. Default priority `must`. To drop one from scope use `won't`; invalidate only when it turns out not to apply.
*   **Options:** record alternatives as options that `address` a question (or the idea's ID). Weigh them with `meets`/`fails`. Choose one by promoting it to a conclusion and answering its question in the same report; reject one by killing it; put a choice back with `CN → O`.
*   **Insights and conclusions:** claim only the kind the entry has earned (see the standard). An unconfirmed conclusion is an insight.
*   **Risks:** attach with `threatens`; set `mitigated` with a reason, `accepted` only with the person's word; close as `closed` or `happened as <entry it caused>`.
*   **Forked questions** can be answered by the conclusion of the idea they were forked to: `answer Q-7 by CN-2 in IDEA-002`.
*   `contradicts` records a conflict; settle it with ordinary reasoning (a move, a superseding entry, or the person's decision).

## After each report

*   If `reopened` or `readded` lists questions, tell the person: an answer they relied on no longer stands.
*   Tell the person every entry in `warnings` (for example a conclusion that fails a `must` requirement).
*   If `budget` is not null, the file is over its size budget: offer `idea prune IDEA-NNN --entries <the prunable questions>`, or, if `prunable` is empty, forking a sub-problem or closing.
*   When `summaries` is `true`, say in one or two lines what moved (new entries, moves, answers).

## Other commands

| Command | Use |
|---|---|
| `idea fork IDEA-NNN --from Q-n --title "<t>" [--problem "<p>"]` | an open question deserves its own idea (it is selected) |
| `idea fork --repair IDEA-MMM` | `idea check` reports a fork without its back link |
| `idea prune IDEA-NNN --entries Q-a,Q-b` | remove answered questions to save space |
| `idea retitle IDEA-NNN [--title T] [--problem P]` | reword the title or problem |
| `idea resolves-into IDEA-NNN --add V` / `--drop V` | what the thinking is for |
| `idea budget IDEA-NNN --lines N` | change the size budget (N ≥ 100) |
| `idea status` | active ideas, stalled ones and their signals |
| `idea check [IDEA-NNN]` | failures, warnings and information |
| `idea reindex` | rebuild `index.yml` (for example after a merge conflict) |
| `idea select IDEA-NNN` / `--none` | change the active idea |

## Changes made outside the writer

If the session-start context or a refusal says a file was **changed outside the writer**, run `idea check IDEA-NNN` and show the person what it reports. Ask whether they want the change. If yes, `idea adopt IDEA-NNN` (refused if the file breaks an invariant); if not, undo it (for example `git checkout -- <file>`, with their agreement).

## Closing and restoring

Closing is the person's decision; nothing blocks it.

1.  Offer the fresh-reader check (below).
2.  Run `idea check IDEA-NNN` and show the person what is still open: open questions (and where they were forked), risks not closed (including risks in other ideas that threaten this one), and conclusions that fail a `must` requirement.
3.  Ask whether the problem is answered. Agree a one-line summary with them.
4.  `idea resolve IDEA-NNN --summary "<summary>"`.

To give up: `idea archive IDEA-NNN --status abandoned --reason "<why>"`. When newer thinking replaces it: `idea archive IDEA-NNN --status superseded --by IDEA-MMM --reason "<why>"`. To reopen any closed idea: `idea restore IDEA-NNN`.

## Fresh-reader check

Offer it before closing an idea and whenever the person asks. It checks the file against the standard with a reviewer that has seen nothing else.

1.  Tell the person Claude Code may ask to allow two reads: EGM's reviewer instructions and this plugin's standard, both outside the project.
2.  Start the reviewer with the Agent tool, `subagent_type: "egm:egm-comprehension"`, and a prompt that contains **only** the two absolute paths and the instruction, nothing from the conversation:

    ```text
    Mode: REVIEW. Review the idea file against the standard. Follow the standard's "For the reviewer" section.
    Idea file: <absolute path of the idea file>
    Standard: ${CLAUDE_PLUGIN_ROOT}/standards/idea-standard.md
    ```

3.  Pass the findings to the person as they are. Do not apply them on your own; if the person agrees with one, make the change in a report. If the reviewer could not read a file, say the check is incomplete rather than reviewing the file yourself.

## Consistency checks

Every change to an idea is checked for contradictions by a fresh reviewer, in the background, so the person never waits for it during a discussion.

1.  When a writing command's result has `"review": {"check": N, "kind": …, "bundle": <path>}`, start the reviewer **in the background** (Agent tool, `run_in_background: true`), and carry on with your reply at once:
    *   `subagent_type: "egm:egm-comprehension"`, `model: "opus"`;
    *   a prompt that contains **only** the two paths and the section, nothing from the conversation:

        ```text
        Mode: REVIEW. Review the bundle against the standard. Follow the standard's section "Quick consistency check" (for a full bundle, "For the reviewer").
        Bundle: <bundle path>
        Standard: ${CLAUDE_PLUGIN_ROOT}/standards/idea-standard.md
        ```
2.  When the result has `"review": {"running": N}`, a check is already running; this change waits for the next check. Do nothing.
3.  When a reviewer ends, pass its finding lines (`<item> | <what is wrong> | <what would fix it>`), unchanged, or `No findings.`, to `idea findings IDEA-NNN --record N` on stdin (heredoc). Pass only lines in that form. If the output holds neither, run `idea findings IDEA-NNN --record N --incomplete "<reason>"`. If the result has `review` again, start that check the same way.
4.  Mention new findings in **one line at the end of your next reply** ("The consistency check flagged O-5 against I-1. Look now or later?"). Do not interrupt what the person is doing, and never apply a finding on your own.
5.  Before the first check of a session, tell the person once that checks read two files outside the project (EGM's reviewer instructions and this plugin's standard).
