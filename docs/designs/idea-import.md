# Idea release 2: importing sources into ideas

*   **Author:** Devon
*   **Status:** Draft, for EGM review and Devon's decisions
*   **Date:** 2026-12-15
*   **Builds on:** [`idea-plugin.md`](idea-plugin.md) (release 0.1, tagged `v0.1.0`) and [`idea-grammar.md`](idea-grammar.md), the normative grammar. References of the form G§n are to sections of the grammar, and P"…" to sections of `idea-plugin.md`.
*   **Brief:** [`idea-import-brief.md`](idea-import-brief.md)

--------------------------------------------------------------------------------

## Overview

Release 2 adds **importing**: the agent reads a source, such as a meeting transcript, a record of a team discussion or the wiki page a solutioning session produced, and turns what the source says into idea entries. It can start a new idea from a source, or bring a source's facts into an existing idea. When it imports into an existing idea, it matches the source against the entries already there:

*   it files what is new;
*   it notes where the source says the same as an entry;
*   it records where the source supports or contradicts an entry;
*   it proposes moves that reopen questions whose answers the source undercuts.

Every imported entry carries its source: the document and the passage, in the grammar's `imported` provenance (G§3).

Nothing is written until the person has reviewed it. The agent drafts the import as an ordinary report (G§10). The writer **previews** that report: it applies the report to a copy, writes nothing to the ideas folder, and returns a summary and a token. The agent shows the person the proposed changes, revises them as the person asks, and applies them only after the person approves. The writer accepts the approved report only with the token of its preview, and refuses it if the idea or the report has changed since.

The plugin stays storage-agnostic. It fetches nothing itself: the agent reads the source with whatever it can open (a file, pasted text, or a page through a connector) and gives the writer only the report.

Release 2 changes three parts of release 0.1:

*   **The grammar.** `imported` is allowed on more kinds (never on a conclusion). A new `also in` note records another source that says the same as an entry, and a new `cite` directive adds it.
*   **The writer.** It gets a `preview` command; `record` and `open` get `--expect`; and a report that imports must be previewed.
*   **The skill and the standard.** New sections on importing, matching and the review.

The hooks are unchanged.

## The Problem

The material an idea is made of usually exists before the idea does. A team meets and talks through a problem; a solutioning session ends with a wiki page of options and open questions; a design discussion runs in a chat thread. In release 0.1 the only way to get that reasoning into an idea is for the person to restate it in a session, one claim at a time, or for the agent to record claims one by one with `imported` provenance and no help with the rest. Three things go wrong:

*   **Most of it is never recorded.** Retyping a one-hour transcript into entries is enough work that nobody does it. The idea then holds only what one person remembered, and the decisions and open questions of the meeting stay in the transcript.
*   **Sources drift from the idea.** When a later meeting revisits a question the idea already answered, nothing connects the two. The idea keeps showing the old answer as standing.
*   **Unreviewed bulk input would damage the file.** Transcripts are noisy: half-formed suggestions, jokes, claims withdrawn a minute later. Entries are never edited after they are written (G§10), so an import that files noise as insights, or an aside as a requirement, leaves lasting work for the person: superseding, invalidating and merging it all later.

## Goals

*   **A new idea from a source.** Given a source the agent can read, the agent proposes an idea (title, problem and entries) and opens it once the person approves.
*   **A source into an existing idea.** The agent matches the source against the idea's standing entries and proposes, for each relevant claim in the source, one of these:
    *   a new entry;
    *   an `also in` note on an entry that says the same;
    *   a new entry that supports, narrows or contradicts an existing one;
    *   a move that the person decides on.
*   **Answers the source undercuts are reopened, with the person's agreement.** When the source contradicts an entry that answers a question, the agent proposes the move that takes the answer down (G§5), and the writer reopens the question when the person approves it.
*   **Every imported entry carries its source.** Its provenance names the document and a passage precise enough for a reader to find the words in the source. Every `also in` note does the same.
*   **The person approves every import before it is written.** The writer applies an import only with the token of a preview of exactly that report against exactly that state of the idea. If the idea changes between preview and apply, the import is refused and previewed again.
*   **The person sees what an import does, not only what it says.** The preview names every new entry with the number it will get, every note and link on existing entries, every move, every question it would reopen or re-add, and every warning. It also gives the size against the budget, and writes the would-be file and a diff where the person can open them.
*   **Noise stays out, visibly.** The review lists what the agent left out of the source and why, so the person can bring an item back.
*   **Storage-agnostic.** The plugin reads no source itself and assumes no storage. A source is whatever the agent can read in the session.
*   **Release 0.1 keeps working.** Every release 0.1 command, report and file stays valid; idea files written by release 0.1 need no change.

## Non-Goals

*   **Fetching sources.** The plugin has no connectors. Reaching a wiki or a chat system is the agent's job, with the tools the person has given it.
*   **Watching a source.** Importing again when a source changes is out of scope. A second import of a changed source is an ordinary import into an existing idea.
*   **Audio and video.** A source reaches the agent as text.
*   **Importing other idea files, or ADRs, as structure.** An ADR or another idea can be read as a source like any document; its structure is not mapped onto entries.
*   **Deciding for the person.** An import never confirms a conclusion, sets a priority or accepts a risk on its own. If the person makes one of those decisions during the review, the import records it as theirs, as in release 0.1 (P"Recording a report").
*   **Splitting a source across several ideas in one step.** If a source covers several problems, the person imports it once per idea.
*   **An EGM reviewer made for idea files.** That was the roadmap's other release 2 item; release 2 is about importing only, and the roadmap moves the item to release 3.

## Open Questions

These need Devon. The design below assumes the recommended answer to each.

*   **Q1. Which kinds may an import create?** The grammar says an imported claim enters "as an insight or an assumption, never as a conclusion" (G§3), from ADR-011. Transcripts and wiki pages are full of open questions, options and requirements, and forcing these into insights loses structure the idea needs: an open question becomes an insight about a question, and is never answered. **Recommended:** allow `imported` on requirements, assumptions, questions, options, insights and risks, and keep "never a conclusion" unchanged. The person's review takes the place of the bottom-rung rule as the guard against unearned kinds. A decision recorded in a source enters as an insight ("The 2026-12-10 meeting decided …"), and becomes a conclusion only if the person confirms it during the review. *Alternative:* keep the grammar as it is. Questions and options from a source then enter as `derived` entries from an imported insight, which doubles the entries and breaks the link to the passage.
*   **Q2. A note for "this source says the same".** When a source repeats an entry, the grammar today offers only a new entry that `supports` it, which duplicates the claim. **Recommended:** a new `also in` note on any kind, added by a new `cite` directive, recording the other document and passage. *Alternative:* a new supporting entry each time, merged later.
*   **Q3. Must every import be previewed?** **Recommended:** yes. The writer refuses a report that contains `imported` provenance or a `cite` directive unless `--expect` carries the token of its preview. This also covers a single claim quoted from a document, which in release 0.1 needed no preview. *Alternative:* require the preview only above a size (for example five entries), and leave smaller imports to the skill.
*   **Q4. Is the approval enforced, or only asked for?** The writer can prove that a report was previewed, but not that the person approved it: the agent runs both commands. Release 0.1 handles the person's decisions (confirm, priority, accepted risks) the same way, in the skill. **Recommended:** the skill asks, and the token guards against an approval going stale. *Alternative:* a PreToolUse hook on Bash that answers `ask` for `--expect` commands, so Claude Code shows the person a permission prompt. It needs a Phase 0 check that `ask` prompts even when `Bash(python3:*)` is allowed, and it puts a Python start on every Bash call.

## Critical User Journeys (CUJs)

### CUJ 6: A new idea from a meeting transcript

*   **Given**: the plugin is enabled, and `docs/meetings/2026-12-10-retries.md` is the transcript of a one-hour meeting about vendor rate limits. No idea covers the problem.
*   **When**: Devon asks the agent to start an idea from the transcript.
*   **Then**:
    1.  The agent reads the transcript and proposes a title and problem statement. Its draft has:
        *   three requirements (one spoken as a must, two as preferences);
        *   two options;
        *   four open questions;
        *   a risk;
        *   an insight for the decision the meeting reached.
    2.  `idea preview --new` returns the numbers they would get (IDEA-004, R-1 …), with no warnings, and writes the would-be file to the data folder.
    3.  The agent shows Devon a numbered review. It lists the proposed title, the problem and each entry with its kind and passage, then "left out: 9 items" with a line each: two jokes, a withdrawn suggestion, six off-topic items about another service.
    4.  Devon says the second preference is really a must, drops one question as off-topic, and confirms the meeting's decision as a conclusion.
    5.  The agent revises the report: the requirement gets a `priority` note recording Devon's change, the question is left out, and the decision is promoted to a conclusion with `confirm`. It previews again and shows only the changes.
    6.  Devon approves, and `idea open … --expect <token>` writes IDEA-004 in one write and selects it.
    7.  Every entry's provenance reads `` `imported` · docs/meetings/2026-12-10-retries.md, 00:14:20 Priya · 2026-12-15 `` or similar. The conclusion carries `confirmed by: Devon`.

### CUJ 7: A wiki page into an existing idea

*   **Given**: IDEA-001 (the retry policy) has R-1 (the 30-minute window), CN-1 (job-level retries, which answers Q-1), and an open Q-2 about the vendor client. A solutioning session's wiki page, which the agent can read through a connector, covers the same ground.
*   **When**: Devon asks the agent to bring the wiki page into IDEA-001.
*   **Then**:
    1.  The agent reads IDEA-001 whole, then the page. It drafts a reconciling report with:
        *   an `also in` note on R-1, which the page restates;
        *   a new imported insight that answers Q-2, with `supports` to A-1 and an `answer` directive;
        *   a new imported insight that `contradicts` CN-1: the page says the vendor now sends `Retry-After` on every 429;
        *   a proposed move, CN-1 → O (`demoted`, "reopened by the solutioning session"), which would put the choice back up for weighing and reopen Q-1;
        *   two new options from the page that address Q-1.
    2.  The preview shows that the move would reopen Q-1, and that CN-1 is confirmed by Devon.
    3.  The review groups the changes:
        *   **Adds:** the two options and the two insights;
        *   **Marks on existing entries:** the `also in` note on R-1;
        *   **Your decision:** the move of CN-1, flagged as overturning Devon's own confirmed conclusion and reopening Q-1.
    4.  Devon keeps the contradiction but declines the move: the page's claim is not yet checked.
    5.  The agent drops the move and previews again; Q-1 stays resolved. Devon approves and the agent applies.
    6.  `idea check` shows the contradiction between the new insight and CN-1 as information (G§4), so it stays visible until someone settles it.

### CUJ 8: The idea changed after the preview

*   **Given**: the agent has previewed an import into IDEA-001 and is waiting for Devon's approval. Meanwhile Devon, in another session, records a report on IDEA-001.
*   **When**: Devon approves the import, and the agent applies it with `--expect`.
*   **Then**: the writer refuses: "IDEA-001 has changed since the preview; preview the report again". The agent previews again, tells Devon what differs from the version he approved (a new number, one reopened question fewer), and asks again. Nothing was written in between.

### CUJ 9: A source the agent cannot open

*   **Given**: Devon names a wiki page, but the session has no connector for the wiki.
*   **When**: Devon asks the agent to import it.
*   **Then**: the agent says it cannot open the page and asks Devon to paste the text or save it to a file. With pasted text, the provenance's document names the page as Devon described it (its title or address) and the passages are section headings. The plugin itself attempted no fetch.

## Technical Plan (Architecture)

### What changes

```text
release 0.1                                   release 2
───────────                                   ─────────
grammar  imported: I and A only           →   imported: R A Q O I RK (never CN)
         —                                →   *also in:* note; **cite** directive
writer   record, open                     →   + preview; --expect on record and open;
                                              open --report; imports need --expect
skill    record, reconcile, close …       →   + Importing (read, match, draft, preview,
                                              review, apply)
standard judgments of G§12                →   + import judgments (what to keep, passages,
                                              matching, kinds)
hooks    unchanged
```

### Changes to the grammar

These are written into `idea-grammar.md` in Phase 1, subject to Devon's answers to Q1 and Q2. The grammar stays the authority on the file format.

1.  **G§3, Provenance.** The `imported` row's "Source given" becomes "The document and passage, precise enough to find the words". The paragraph after the table becomes:

    > An imported claim enters as a requirement, an assumption, a question, an option, an insight or a risk, never as a conclusion. It can earn its way up, but a conclusion with `imported` provenance must carry a `confirmed by` note: a person has to have agreed to it. A claim taken from a person speaking in a recorded source is `imported`, not `stated`: `stated` is for what a person says in the session, and the passage of an imported entry names the speaker.

2.  **G§3, Notes.** A new row:

    | Note | On | Meaning |
    |---|---|---|
    | `also in` | any kind | Another source says the same as this entry: the document and passage, and the date it was noted. Several may accumulate; each is a record, and none replaces the provenance |

3.  **G§5, Changes.** A new row: **cite**: "An entry gains an `also in` note"; no History row; not counted in `movements`. Its precondition: a live entry. Unlike the other notes it does not record a decision, so it is accepted in any report.

4.  **G§9, Notation.** `note-line` gains `| "*also in:* " document ", " passage " · " date`. The free-text rules for `document` and `passage` apply, unchanged: neither may contain ` · `, and `document` may not contain `, `.

5.  **G§10, Reports.** `directive` gains `cite`:

    ```ebnf
    cite           = "**cite " entry-id "** · " document ", " passage ;
    ```

    The writer adds the date. `cite` is not in "Who may send what", so any report may send it.

6.  **G§11, Invariants.** Invariant 7 adds nothing for `also in`, because the note is allowed on any kind. Invariant 10 is unchanged.

7.  **G§12, Judgments.** It adds these: whether an imported entry says only what its passage says; whether its passage is precise enough to find; whether an `also in` source really says the same; and whether the kind an imported entry claims is supported by the source (a meeting's aside is not a requirement).

The `also in` note is not a citation (G§4): its document and passage are prose, like a provenance's.

### Previewing and applying: the writer

Three changes to `bin/idea`, all in `store.py` and the CLI.

**`preview`.** A new subcommand that does everything `record` does except write:

| Subcommand | Arguments | Result |
|---|---|---|
| `preview` | `IDEA-NNN [--reconcile]`, report on stdin | The summary below. Writes nothing to the ideas folder. |
| `preview` | `--new --title T --problem TEXT [--resolves-into R]… [--budget N] [--reconcile]`, report on stdin | The same, against the idea `open` would create. |

It takes the lock only to read a consistent state. It reads the idea (or builds the new one in memory), checks for outside changes, and applies the report with the same eight steps (G§10) to a copy. If the report would be refused, it is refused with the same message and hint as `record`. On success it writes two files to `<data folder>/previews/`: `<token>.md`, the whole file as it would be written, and `<token>.diff`, a unified diff against the current file (or against an empty file for `--new`). It then returns:

```jsonc
{"ok": true, "id": "IDEA-001", "token": "3f9a…c2", "new": false,
 "preview": "/…/plugins/data/idea-ideator/previews/3f9a…c2.md",
 "diff": "/…/plugins/data/idea-ideator/previews/3f9a…c2.diff",
 "added": [{"id": "I-2", "placeholder": "I-new1", "kind": "I", "headline": "…",
            "provenance": "imported", "source": "wiki/Retry-solutioning, Decisions"}],
 "moved": [{"from": "CN-1", "to": "O-3", "operation": "demoted"}],
 "notes": [{"entry": "R-1", "note": "also in", "text": "wiki/Retry-solutioning, Constraints"},
           {"entry": "CN-2", "note": "confirmed by", "text": "Devon"}],
 "links": [{"entry": "I-3", "link": "contradicts", "refs": ["CN-1"]}],
 "answered": [{"question": "Q-2", "by": "I-2"}],
 "reopened": ["Q-1"], "readded": [], "set_aside": [], "progress": true,
 "warnings": [], "budget": {"lines": 212, "budget": 1000, "over": false}}
```

`links` lists every link the report writes, whether on a new entry or by a `link` directive. `notes` lists every note, including the ones the person's decisions create. `budget` is always present here, unlike in `record`, so that the person sees the size an import adds.

**The token** is the SHA-256, in hex, of these parts, each followed by a newline:

*   the idea's current file bytes (for `--new`, the next idea ID, the title, the problem, the `resolves_into` values and the budget);
*   the report text;
*   `reconcile` or `plain`;
*   today's date.

It binds an approval to one report against one state of the idea on one day: dates in the report's notes and History rows come from the day it is applied.

**`--expect TOKEN` on `record`.** `record IDEA-NNN [--reconcile] --expect TOKEN` computes the token the same way under the lock, before applying. If the token differs, the writer refuses with "IDEA-001 has changed since the preview, or the report is not the one previewed" and the hint "preview the report again and show the person what changed". It then applies exactly as it does without `--expect`.

**`open --report - --expect TOKEN`.** `open` gains `--report -` (the report on stdin) and `--expect`. With them, it opens the new idea and applies the report in one write: if any step is refused, no file is created and the idea number is not used. The token is computed as for `preview --new`. `--report` requires `--expect`.

**Imports must be previewed.** `record` refuses a report that contains an `imported` provenance or a `cite` directive unless `--expect` is given, with the hint "an import is previewed and approved first: run `idea preview`". `open --report` always requires `--expect`. Other reports need no preview, as in release 0.1.

**Preview files** are kept for the person to open, and are not needed to apply. Each `preview` deletes preview files older than 7 days, and keeps at most the 20 newest. They live in the plugin data folder, never in the repository.

### The import, step by step (the skill)

The skill gains a section "Importing a source". The agent:

1.  **Gets the source.** It reads it with whatever it can: Read for a file, the text the person pasted, a connector's tool for a page. If it cannot open the source, it says so and asks for the text or a file (CUJ 9); it never guesses at contents. It notes a **document name** for provenance: a path relative to the repository root for a file in the repository, otherwise the address, otherwise the title as the person gave it. The name must not contain `, ` or ` · `, so the agent shortens or rewords it if needed and uses the same name for every entry from that source.
2.  **Chooses the idea.** If the person did not say, it asks whether to start a new idea or import into the selected one. For an existing idea it reads the whole file first, because the report will be reconciling.
3.  **Reads for claims.** It goes through the source and picks out what bears on the idea's problem:
    *   requirements, with the priority the source gives (a stated must, a preference);
    *   assumptions;
    *   open questions, and questions the source answers;
    *   options;
    *   findings, facts and decisions;
    *   risks.

    It leaves out what does not bear on the problem, what was withdrawn in the source, and what is only an aside. It keeps a list of what it left out, with a one-line reason each.
4.  **Matches against the idea.** For each claim, against the standing entries:

    | The source … | The agent proposes |
    |---|---|
    | says what an entry already says | `cite` on that entry |
    | gives new evidence for an entry | a new imported entry that `supports` it |
    | limits an entry | a new imported entry that `narrows` it |
    | conflicts with an entry | a new imported entry that `contradicts` it |
    | conflicts with an entry that answers a question, or with a conclusion | the `contradicts` entry, and, as **a decision for the person**, the move that would take the entry down (and so reopen the question, G§5) |
    | answers an open question | a new imported insight and an `answer` directive |
    | records a decision | a new imported insight; promoting it to a conclusion is the person's decision, with `confirm` |
    | says something new | a new imported entry of the kind the source supports, linked where the source links it (`addresses`, `threatens`, `meets`, `fails`) |

    It never proposes `kills`, `supersedes`, `merge`, a priority other than the one the source states, `confirm` or an accepted risk on its own; these are the person's decisions (P"The skill").
5.  **Drafts one report** with `imported` provenance on every new entry, and `cite` directives. Today's date is the provenance date. If the report would add more than 25 entries, the agent splits the source into parts (by section or by time), and imports each part as its own previewed report, so each review stays short.
6.  **Previews** with `idea preview` (`--reconcile` for an existing idea), and fixes any refusal itself.
7.  **Shows the review.** A numbered list in chat, in four groups:
    *   **adds:** new entries, each with its number, kind, headline and passage;
    *   **marks on existing entries:** `also in` notes, and supports, narrows and contradicts links;
    *   **your decisions:** each proposed move, confirm or priority, and what it causes (a reopened question, a re-added question, a warning), saying so plainly when the move would overturn a confirmed conclusion;
    *   **left out:** each item with its reason.

    It gives the preview file's path and the diff's path, and asks the person to approve, change or drop items.
8.  **Revises and previews again** until the person approves. After the first round it shows only what changed.
9.  **Applies** with `idea record … --expect <token>`, or `idea open … --report - --expect <token>` for a new idea, using the token of the preview the person approved. If the writer refuses because the idea changed (CUJ 8), it previews again and asks again, showing what differs. It then reports the result as for any report: reopened and re-added questions, warnings, budget.

Subagents may read a long source and return candidate claims with their passages, but, as in release 0.1, they do not call the writer: the main agent drafts, previews and applies the one report.

### The idea standard

A new section, "Importing", in `standards/idea-standard.md`, which the agent follows and the fresh-reader check applies. It covers:

*   what to import: claims that bear on the problem, not the conversation around them;
*   the passage, which must let a reader find the words. Use a timestamp and speaker for a transcript, a heading for a page, a line range for a file;
*   the kind, which must be one the source supports. A preference is not a must; a suggestion is an option, not a decision; a decision in a source is an insight until the person confirms it;
*   an imported entry, which says only what its passage says. Anything the agent infers from it is a separate `derived` entry;
*   matching. Use `cite` only for the same claim; use `supports` for evidence, not repetition; use `contradicts` whenever the source and an entry cannot both hold, even if the source seems weaker;
*   what the fresh-reader check flags: an imported entry with no findable passage, and an imported entry whose kind is stronger than its passage.

### Who implements each part

| Part | Writer enforces | Writer checks (`idea check`) | Agent (skill) | Judgment (standard, fresh reader) |
|---|---|---|---|---|
| `imported` kinds (G§3) | refuses imported CN and D | invariants 1, 10 | chooses kind and passage | kind supported by the passage |
| `also in` / `cite` (G§3, §5, §10) | form, live entry | invariant 1 | proposes `cite` for the same claim | it really says the same |
| Preview and token | token match, imports need `--expect` | — | previews, shows the review, applies the approved token | — |
| The person's approval | — | — | asks; never applies an unapproved token | — |
| Reopening through undercut answers | reopens per G§5 | invariant 8 | proposes the move as the person's decision | whether the source undercuts |

### Data

| Data | Where | In git |
|---|---|---|
| Preview files | `<data folder>/previews/<token>.md` and `.diff` | no (per user) |

Everything else is as in release 0.1 (P"Data").

## Risks & Mitigations

| Risk | Impact | Mitigation | Residual |
|---|---|---|---|
| The agent files noise as entries | The idea fills with claims nobody holds; entries are never edited | Person's review with a "left out" list; the standard's import judgments; the 25-entry split | The person approves without reading |
| The agent upgrades kinds (a preference as a must, a decision as a conclusion) | Wrong priorities drive `meets`/`fails`; unearned conclusions | Imported CN refused (invariant 10); priorities and confirms only as the person's decisions; the standard | A requirement imported as `must` by default when the source gave no priority |
| The approval goes stale | The person approved a different change | The token binds report, idea state and date | — |
| The agent applies without asking | An unreviewed import | Imports need a preview token; the skill asks; Q4's alternative hook | The writer cannot prove the person approved (Q4) |
| Passages that cannot be found | A reader cannot check the source | The standard; the fresh-reader check flags them | Sources that change or disappear after import |
| A large source exhausts the agent's context | Missed or misread claims | Import in parts; subagents may extract candidates | Very long sources need several sessions |
| Contradictions pile up unresolved | Two standing entries disagree for long | `idea check` lists contradicting pairs (G§4); the review offers the move | — |
| Document names drift between imports | One source appears under two names | The skill: one name per source, a repository path where there is one | — |

## Alternatives Considered

### Alternative A: Stage imports in a separate file the person edits

The agent writes proposed entries to a staging file; the person edits it; the writer imports the staging file.

*   **Pros**: The person edits text directly.
*   **Cons**: A second file format to define and parse; edits outside the writer are what release 0.1 detects and refuses on idea files; the person must learn report syntax.
*   **Reason for Rejection**: A report is already the format for proposed changes. The review happens in conversation, and the preview shows the result.

### Alternative B: A writer-side importer

`idea import <file>` parses the source and proposes entries itself.

*   **Pros**: Deterministic.
*   **Cons**: Finding claims, kinds and matches in prose is judgment, not mechanics. It would tie the plugin to source formats and storage.
*   **Reason for Rejection**: The writer does mechanics; the agent does judgment (P"Overview").

### Alternative C: No preview; review the report text

The agent shows the person the report and then records it.

*   **Pros**: No new command.
*   **Cons**: The person reviews syntax with placeholder numbers, and cannot see reopened questions, set-aside entries or warnings until after the write. An approval can go stale.
*   **Reason for Rejection**: The effects of a reconciling report are what the person most needs to see.

### Alternative D: Imported entries in a quarantine section

New imported entries land in an `Imported` section and are promoted into the idea later.

*   **Pros**: Unreviewed material is visibly separate.
*   **Cons**: A new section and moves for every entry; links from the idea into quarantine; the file grows twice.
*   **Reason for Rejection**: Review before writing gives the same protection without a second home for entries.

### Alternative E: A Sources section with source identifiers

Sources get identifiers (`S-1`) in a new section, and provenance cites `S-1, 00:14:20`.

*   **Pros**: The document name is written once; sources can carry a date and an address.
*   **Cons**: A new kind of identifier with its own numbering, History and invariants.
*   **Reason for Rejection**: Not needed for release 2. The skill keeps one name per source. Revisit if names prove long or inconsistent.

## Non-Functional Requirements

*   **Release 0.1 compatibility.** Every release 0.1 test passes unchanged except those that assert the old rule that an imported entry is an insight or an assumption, which change with Q1.
*   **Preview cost.** `preview` on an idea of 1,000 lines with a 50-entry report finishes in under 1 second.
*   **No source content outside the idea.** The writer stores only the report's entries; preview files hold the would-be idea, not the source.
*   **Python 3.9+, standard library only,** as in release 0.1.

## Detailed Implementation Plan

Phases follow release 0.1's convention: each phase ends with an exit test and leaves the repository working.

### Phase 0: Prototypes

*   **P1. An import with release 0.1.** In a scratch repository, give the agent (release 0.1 plugin) a 300-line sample transcript and ask it to import into a new idea using the current skill. Record: how many claims it finds, what it leaves out, how it chooses kinds, how long the report is, and whether it keeps within context. This calibrates the skill's guidance and the 25-entry split.
*   **P2. (Only if Devon chooses Q4's alternative.)** Check that a PreToolUse hook answering `ask` for a `Bash` command prompts the person even when `Bash(python3:*)` is allowed, in interactive mode and in auto mode, and measure the added time per Bash call.

Record the results in a "Phase 0 results" section here, and correct this design where they differ.

### Phase 1: Grammar

#### 1. `docs/designs/idea-grammar.md` (Modify)

Apply "Changes to the grammar" items 1–7 as Devon decided them. Extend the worked example only if it stays byte-exact under the tests (the example is release 0.1's and needs no import).

#### 2. `plugins/idea/lib/idea/grammar.py` (Modify)

*   `IMPORTED_KINDS = {"R", "A", "Q", "O", "I", "RK"}` (per Q1).
*   `NOTES["also in"]` allowed on every kind, not kind-specific.
*   The `cite` directive in the directive table, not in `RECONCILING`.

#### 3. `plugins/idea/lib/idea/document.py`, `report.py` (Modify)

*   Parse and render `*also in:* document, passage · date`; split document from passage at the first `, `.
*   `parse_report` accepts `**cite E-n** · document, passage`, and refuses an imported new entry whose prefix is not in `IMPORTED_KINDS`, or a `cite` whose document contains `, `.

#### 4. `plugins/idea/lib/idea/apply.py` (Modify)

*   Apply `cite` in step 4: a live entry (following placeholders and earlier moves in the same report) gains the note with today's date; a non-live target is refused, naming where its content went.
*   `Result` records every note and link written, so `preview` can list them.

#### 5. Tests (Modify/Create): `tests/test_grammar.py`, `tests/test_report.py`, `tests/test_record.py`

*   Imported R, Q, O and RK accepted; imported CN refused as a new entry; an imported conclusion by promotion without `confirm` refused (invariant 10); an imported D impossible.
*   `cite` on a live entry; on a placeholder; on an entry moved earlier in the report; on a non-live entry refused; with ` · ` or a `, ` in the document refused; accepted without `--reconcile`.
*   `also in` round-trips byte-exact; several on one entry kept in order; kept when the entry moves.

**Exit test:** the full release 0.1 suite (with the Q1 tests updated) and the new tests pass.

### Phase 2: Preview and approval

#### 6. `plugins/idea/lib/idea/store.py` (Modify)

*   `preview(store, idea_id, report_text, reconcile)` and `preview_new(store, title, problem, resolves_into, budget, report_text, reconcile)`: lock, load (with the outside-change check), apply to a copy, render. Write `<state>/previews/<token>.md` and `.diff` (`difflib.unified_diff`) atomically, then prune the preview folder (older than 7 days; at most 20 kept). Return the summary.
*   `token(parts)`: the SHA-256 described above.
*   `record(…, expect=None)`: if the report imports or cites and `expect` is `None`, refuse; if `expect` is given, compute the token under the lock and refuse on mismatch.
*   `open_idea(…, report_text=None, expect=None)`: with a report, apply it to the new idea in memory, check the token, and write once; nothing is written on refusal.

#### 7. `plugins/idea/bin/idea` (Modify)

The `preview` subcommand (both forms); `--expect` on `record`; `--report -` and `--expect` on `open` (`--report` without `--expect` is a usage error, exit 2).

#### 8. Tests (Create): `tests/test_preview.py`; (Modify) `tests/test_cli.py`

*   `preview` writes nothing to the ideas folder (directory listing and digests unchanged), and its summary matches what `record --expect` then writes: the same numbers, moves, notes, links, reopened and re-added questions.
*   The preview file equals the file `record --expect` writes.
*   Token mismatch refused after: a report recorded in between; a changed report; a changed `--reconcile` flag; a different day (`IDEA_TODAY`).
*   An import without `--expect` refused; a non-import without `--expect` accepted as before.
*   `open --report --expect`: success writes one file and selects it; a refused report creates no file and leaves the next number unused.
*   Preview folder pruning.
*   An outside change refuses `preview` as it refuses `record`.

**Exit test:** the full suite passes; CUJ 8 passes as a test.

### Phase 3: Skill, standard and CUJ tests

#### 9. `plugins/idea/skills/idea/SKILL.md` (Modify)

Add "Importing a source" with the nine steps above, the matching table, the review's four groups, and the rule that an approval is a token the person saw. Update the directives table with `cite`, and the provenance guidance (`stated` vs `imported`).

#### 10. `plugins/idea/standards/idea-standard.md` (Modify)

Add "Importing" as described above, and the two new fresh-reader flags.

#### 11. Tests (Create): `tests/test_import_cujs.py`, `tests/fixtures/meeting-transcript.md`, `tests/fixtures/solutioning-page.md`

CUJ 6 and CUJ 7 at the writer level: the fixture sources, hand-written import reports (as the agent would draft them), preview, a revision, and apply. The tests assert the resulting files, including the reopened question in CUJ 7 when the move is kept, and its absence when it is dropped.

#### 12. `plugins/idea/.claude-plugin/plugin.json`, `README.md`, `docs/roadmap.md` (Modify)

*   Version 0.2.0.
*   A README section "Importing".
*   The roadmap: release 2 is importing; the EGM reviewer for idea files moves to release 3.

**Exit test:** full suite; `claude plugin validate` passes.

### Phase 4: End-to-end verification

With real Claude Code, as in release 0.1's Phase 6:

*   CUJ 6 with a sample transcript;
*   CUJ 7 with a sample page read from a file standing in for a connector;
*   CUJ 8 by recording from a second session between preview and apply;
*   CUJ 9 with a named page the agent cannot reach.

In each, check:

*   the agent never applies before the person approves;
*   the review lists what was left out;
*   every imported entry's passage can be found in the source;
*   the fresh-reader check flags a planted imported entry with no findable passage.

Record the results here, then copy the release's specs and reviews into `docs/spec-history/v0.2.0/` and tag `v0.2.0`.

### Verification Plan

*   **Automated:** `python3 -m unittest discover -s tests -t .` on Python 3.9 and the current Python 3.
*   **Performance:** `IDEA_PERF=1` adds a preview timing test (1,000-line idea, 50-entry report, under 1 second).
*   **Manual:** Phase 4.
