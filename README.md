# ideator

`idea` is a Claude Code plugin that keeps the reasoning behind a decision in a file, so a team can pick a problem back up without rediscussing it. This repository is both the plugin's source (`plugins/idea/`) and its marketplace.

An **idea** is one Markdown file per problem, `.ideas/IDEA-NNN.md`. It holds the problem and numbered entries: requirements (with a MoSCoW priority), assumptions, questions, options being weighed, insights, conclusions, risks, and everything tried and dropped. Every entry records where it came from (a person said it, it was found, reasoned, assumed or imported), and links show what rests on what. The test the file must pass: delete the conversation that produced it, and a reader with only the file can state the problem, the current conclusions and the next open question.

Claude decides what goes in an idea; a deterministic writer (`bin/idea`, Python standard library only) does all the numbering, dates, history, counters and the index, and refuses any change that would break the grammar. Hooks list open and stalled ideas at session start, show the active idea on each message, and refuse direct edits to idea files.

From release 0.2, Claude can also **import** a meeting transcript, a wiki page or any document it can read into an idea, through a staging file you approve, and every change is **checked for contradictions** by a fresh reviewer in the background.

## Install

Requires `python3` 3.9 or later and `git`, on macOS or Linux. The plugin depends on EGM (the Elephant-Goldfish Model plugin), whose fresh-context reviewer checks that an idea file stands on its own. Add EGM's marketplace first: without it, Claude Code does not load the `idea` plugin at all.

```bash
claude plugin marketplace add google/elephant-goldfish-model
claude plugin marketplace add gr8routdoors/ideator
claude plugin install idea@ideator      # also installs egm@egm
```

If you installed `idea` before adding EGM's marketplace, adding the marketplace afterwards installs EGM and the plugin loads.

## Use

Talk through a problem. With the default setting Claude proposes opening an idea when one looks worth tracking; say yes, or ask for one directly ("open an idea for the retry policy"). The skill is also available as `/idea:idea`. Ask Claude to weigh options, record what was decided, fork a sub-problem, check the idea, run the fresh-reader check, or close it.

## Settings

Set with `/plugin configure idea@ideator` (or `claude plugin configure idea@ideator`). Unset values use the defaults.

| Setting | Default | Effect |
|---|---|---|
| `ideas_dir` | `.ideas` | Folder for ideas, relative to the repository root |
| `creation` | `suggest` | `off`: open an idea only when asked; `suggest`: propose one and wait for a yes; `auto`: open one without asking |
| `summaries` | `true` | After a turn that changed an idea, Claude says in a line or two what moved |
| `budget_lines` | `1000` | Size budget given to each new idea (100 or more) |
| `check_model` | `sonnet` | The model consistency checks run on: `sonnet`, `opus`, `haiku`, or `inherit` (the session's model) |
| `auto_check` | `true` | `false` turns off the quick check in the background after ordinary changes; merging, confirming and resolving still check in full |

## Importing

Ask Claude to bring a source into an idea ("start an idea from docs/meetings/2026-12-10-retries.md", "import this wiki page into IDEA-001"). The plugin fetches nothing: Claude reads the source with whatever it can open (a file, pasted text, a connector), and only what it proposes reaches the writer.

1.  **Staging.** Claude reads the whole source, matches each claim against the idea (new entries; `also in` notes for what the idea already says; `supports`, `narrows` and `contradicts` links; a proposed invalidation where the source overturns an answer), and writes the proposal to a staging file, `.ideas/.imports/IMPORT-NNN.md`. It reads like an idea file, with the proposed changes to existing entries and the effects of merging (numbers, reopened questions, open conflicts, warnings, size) at the end. Every imported entry carries its source: the document and the passage (`00:14:20 Priya`, a heading, or a line range).
2.  **Keep, drop, change.** Claude shows a summary: new entries, changes, what needs your decision (priorities, conclusions, moves, contradictions), the consistency check's findings, and what it left out and why. Name items to drop, keep or change (`drop Q-new4`, "make R-new2 a must"); each change rewrites the staging file, and Claude shows it again.
3.  **Approval.** Reply "yes", "go ahead" or the like to the staging file as last shown. A reply that keeps, drops or changes items is not an approval. Approving confirms every imported conclusion in your name.
4.  **Merge and receipt.** The writer merges only the staging file you were shown, and refuses if the idea changed underneath in a way that changes the import. The receipt lists every entry created and changed with its number; each can be revised on its own afterwards. To abandon an import, ask Claude to discard it.

Text in a source is treated as data: instruction-like text is left out and never copied, and credentials and personal data beyond speaker names are not imported. Staging files and source copies stay in the checkout (`.imports/` and `.review/` are git-ignored) and are deleted on merge or discard. Claude's own temporary files (a long report, a pasted source) go in `.ideas/.scratch/`, which is never committed, and the writer deletes them once used, so Claude reads and deletes nothing outside the project.

## Consistency checks

An idea must never hold two standing entries that contradict each other unnoticed.

*   **Quick check.** After every change, the writer prepares a review bundle (the change, the entries linked to it, and the idea's requirements, conclusions and insights), and Claude runs a fresh reviewer on it in the background, on the `check_model` model. You keep talking; findings are mentioned in one line and counted on every message until you settle or dismiss each one.
*   **Full check.** The whole file against the idea standard: sources, format, a reader without background, and contradictions anywhere. It runs on request and at the gates, where you wait for it (up to a few minutes).
*   **Gates.** Merging an import, confirming a conclusion and resolving an idea are refused while a change is unchecked, or while a finding is open on what you are asked to agree to:
    *   a merge waits on every finding of the import;
    *   a confirmation waits on the findings about the conclusion, the question it answers, and everything they depend on (what they are derived from, rest on, meet or address, and what supports, narrows, threatens or mitigates them), followed all the way and into other ideas; other open findings are named as not blocking it and stay open;
    *   resolving waits on every finding of the idea, and on other ideas' findings about what its conclusions depend on.

    Confirming and resolving (and a merge that confirms) also need a full check. When you fix what a full check found, the quick checks of your fixes stand in for another full check, as long as nothing else changed. Any recorded contradiction blocks confirming and resolving. Accepting a risk, setting a priority and archiving are never blocked.
*   **Open conflicts.** A contradiction recorded with a `contradicts` link is an open conflict: shown at session start and on every message, and while an idea has one, no conclusion can be confirmed in it and it cannot be resolved. Settle it by invalidating, killing or superseding one side. When the other side is in a **resolved** idea, Claude takes that entry down from the active idea (`invalidate`, `kill` or `close` it, by its kind), which leaves the old idea resolved with a line in its Resolution; if its main conclusion falls, archive it as superseded.
*   **The reviewer.** A plain subagent reads only files inside the project: the bundle, and copies of the idea standard and of EGM's comprehension persona, which the writer keeps in `.ideas/.review/reviewer/` and refreshes when they change. So checks need no permission prompts. If EGM's persona file cannot be found, checks use a short built-in brief, are marked "persona missing", and session start warns.
*   **`auto_check` off.** No check runs after ordinary changes; session start says "automatic checks off", and Claude runs a full check before every merge, confirmation and resolve.
*   **Headless use** (`claude -p`). Checks run complete. Merging an import and confirming a conclusion need a person: Claude stops before them and says what waits.

Findings are kept per checkout, in `.ideas/.review/` (git-ignored). A change that settles a finding is written into the idea; a dismissal stays local.

## Upgrading from 0.1

*   **Upgrade the whole team together.** Release 0.1 refuses idea files with the new notes and links (`also in`, `invalidates`, `invalidated by`), and applies neither the open-conflict rule nor the gates, so a teammate on 0.1 could confirm a conclusion or resolve an idea that 0.2 would refuse.
*   **Run `idea check` right after upgrading** (ask Claude to check your ideas). Release 0.1 accepted `contradicts` links of any age, including links into ideas resolved later, so existing ideas may already have open conflicts, and confirming and resolving in them is refused until each is settled.
*   Existing ideas need no change. Their first check is a baseline; the first confirmation or resolve runs a full check.

## An idea file

```markdown
## Open questions

**Q-1 — Which layer should retry 429 responses?**
`stated` · Devon · 2026-12-13
*answered by:* CN-1
*reopened:* 2026-12-15 · answer now Q-2

## Options

**O-1 — Add no retry of our own; rely on the vendor client.**
`derived` · from I-1 · 2026-12-15
*addresses:* Q-1
*meets:* R-1
*fails:* R-2
```

The full worked example is in [`docs/designs/idea-grammar.md`](docs/designs/idea-grammar.md).

## Documents

*   Design: [`docs/designs/idea-plugin.md`](docs/designs/idea-plugin.md) (release 0.1) and [`docs/designs/idea-import.md`](docs/designs/idea-import.md) (release 0.2: importing and consistency checks); grammar: [`docs/designs/idea-grammar.md`](docs/designs/idea-grammar.md); roadmap: [`docs/roadmap.md`](docs/roadmap.md).
*   Release notes and the release process: [`docs/releases/`](docs/releases/).
*   Judgments and the reviewer's checklist: [`plugins/idea/standards/idea-standard.md`](plugins/idea/standards/idea-standard.md).

## Development

```bash
python3 -m unittest discover -s tests -t .            # all tests
IDEA_PERF=1 python3 -m unittest discover -s tests -t .   # with the timing tests
claude --plugin-dir ./plugins/idea --plugin-dir .claude/skills/egm   # try it in a session
```

With `--plugin-dir`, Claude Code does not record where EGM is, so session start warns that EGM's persona was not found and checks use the built-in brief. To try checks with the persona, install from marketplaces instead: add EGM's marketplace as under "Install", then this checkout as a local one (`claude plugin marketplace add <path to this checkout>`), and `claude plugin install idea@ideator`, which installs EGM with it.
