# ideator

`idea` is a Claude Code plugin that keeps the reasoning behind a decision in a file, so a team can pick a problem back up without rediscussing it. This repository is both the plugin's source (`plugins/idea/`) and its marketplace.

An **idea** is one Markdown file per problem, `.ideas/IDEA-NNN.md`. It holds the problem and numbered entries: requirements (with a MoSCoW priority), assumptions, questions, options being weighed, insights, conclusions, risks, and everything tried and dropped. Every entry records where it came from (a person said it, it was found, reasoned, assumed or imported), and links show what rests on what. The test the file must pass: delete the conversation that produced it, and a reader with only the file can state the problem, the current conclusions and the next open question.

Claude decides what goes in an idea; a deterministic writer (`bin/idea`, Python standard library only) does all the numbering, dates, history, counters and the index, and refuses any change that would break the grammar. Hooks list open and stalled ideas at session start, show the active idea on each message, and refuse direct edits to idea files.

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

*   Design: [`docs/designs/idea-plugin.md`](docs/designs/idea-plugin.md); grammar: [`docs/designs/idea-grammar.md`](docs/designs/idea-grammar.md); roadmap: [`docs/roadmap.md`](docs/roadmap.md).
*   Release notes and the release process: [`docs/releases/`](docs/releases/).
*   Judgments and the reviewer's checklist: [`plugins/idea/standards/idea-standard.md`](plugins/idea/standards/idea-standard.md).

## Development

```bash
python3 -m unittest discover -s tests -t .            # all tests
IDEA_PERF=1 python3 -m unittest tests.test_hooks      # with the timing tests
claude --plugin-dir ./plugins/idea --plugin-dir .claude/skills/egm   # try it in a session
```
