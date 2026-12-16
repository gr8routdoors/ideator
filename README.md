# ideator

`idea` is a Claude Code plugin that keeps the reasoning behind a decision in a file, so a team can pick a problem back up without rediscussing it. This repository is both the plugin's source (`plugins/idea/`) and its marketplace.

An **idea** is one Markdown file per problem, `.ideas/IDEA-NNN.md`, committed with your repository. It holds the problem and numbered entries:

*   requirements, with a MoSCoW priority;
*   assumptions and questions;
*   options being weighed;
*   insights and conclusions;
*   risks;
*   everything tried and dropped.

Every entry records where it came from, and links show what rests on what. The test the file must pass: delete the conversation that produced it, and a reader with only the file can state the problem, the current conclusions and the next open question.

Claude decides what goes in an idea; a deterministic writer (`bin/idea`, Python standard library only) does all the numbering, dates, history, counters and the index, and refuses any change that would break the format. From release 0.2, Claude can also **import** a meeting transcript, a wiki page or any document it can read into an idea, through a staging file you approve. Every change is **checked for contradictions** by a fresh reviewer in the background.

The current release is **0.2.0**.

## Install

Requires Claude Code, `python3` 3.9 or later and `git`, on macOS or Linux. Add EGM's marketplace first; without it, Claude Code does not load the `idea` plugin at all.

```bash
claude plugin marketplace add google/elephant-goldfish-model
claude plugin marketplace add gr8routdoors/ideator
claude plugin install idea@ideator      # also installs egm@egm
```

Then talk through a problem. Claude offers to open an idea when one looks worth tracking, or ask for one directly ("open an idea for the retry policy"). The skill is also available as `/idea:idea`. Upgrading a team from 0.1? Read [Upgrading from 0.1 to 0.2](docs/guide/upgrading.md) first.

## Documentation

### User guide

| Page | What it covers |
|---|---|
| [User guide](docs/guide/README.md) | Overview of the guide and the words it uses |
| [Getting started](docs/guide/getting-started.md) | Requirements, installing, and your first idea |
| [What's in an idea](docs/guide/ideas.md) | Entries, kinds, provenance, links, notes and History, with an annotated example |
| [Working with ideas](docs/guide/working-with-ideas.md) | Recording, deciding, changing your mind, forking, pruning, closing, picking work back up |
| [Importing sources](docs/guide/importing.md) | Bringing a transcript, page or document into an idea (0.2) |
| [Consistency checks](docs/guide/consistency-checks.md) | Quick and full checks, findings, open conflicts and the gates (0.2) |
| [Settings](docs/guide/settings.md) | The six settings and how to set them |
| [Files and folders](docs/guide/files.md) | What the plugin writes, and what is committed |
| [Command reference](docs/guide/commands.md) | The writer's commands |
| [Upgrading from 0.1 to 0.2](docs/guide/upgrading.md) | What a team must do together |
| [Troubleshooting](docs/guide/troubleshooting.md) | Messages you may see, and what to do |

### Specifications

The specifications are the authority on how the plugin behaves.

| Document | What it specifies |
|---|---|
| [`docs/designs/idea-plugin.md`](docs/designs/idea-plugin.md) | Release 0.1: the writer, hooks, index, settings and skill |
| [`docs/designs/idea-grammar.md`](docs/designs/idea-grammar.md) | The grammar: entries, links, notes, legal changes, the file, report and staging-file formats, and invariants |
| [`docs/designs/idea-import.md`](docs/designs/idea-import.md) | Release 0.2: importing sources and keeping ideas consistent |
| [`plugins/idea/standards/idea-standard.md`](plugins/idea/standards/idea-standard.md) | The judgments the grammar leaves open, and the reviewer's checklist |

Each specification has its design brief and review reports beside it in [`docs/designs/`](docs/designs/). The release 0.2 design also has its build notes, [`idea-import-build-notes.md`](docs/designs/idea-import-build-notes.md), and its prototype and verification results, [`idea-import-phase0/`](docs/designs/idea-import-phase0/) and [`idea-import-phase5/`](docs/designs/idea-import-phase5/).

### Releases and plans

| Document | What it holds |
|---|---|
| [Release notes](docs/releases/) | One file per release: [0.1.0](docs/releases/v0.1.0.md), [0.2.0](docs/releases/v0.2.0.md); and the release process |
| [Roadmap](docs/roadmap.md) | Releases 3 to 5 and the backlog |
| [Spec history](docs/spec-history/) | The specs each release was built from, frozen at its tag: [0.1](docs/spec-history/v0.1.0/), [0.2](docs/spec-history/v0.2.0/) |
| [Team Mind brief](docs/team-mind-brief.md) | How the plugin fits the larger Team Mind plan |

## Development

```bash
python3 -m unittest discover -s tests -t .            # all tests
IDEA_PERF=1 python3 -m unittest discover -s tests -t .   # with the timing tests
claude --plugin-dir ./plugins/idea --plugin-dir .claude/skills/egm   # try it in a session
```

With `--plugin-dir`, Claude Code does not record where EGM is, so session start warns that EGM's persona was not found and checks use the built-in brief. To try checks with the persona, install from marketplaces instead:

1.  Add EGM's marketplace as under "Install".
2.  Add this checkout as a local marketplace: `claude plugin marketplace add <path to this checkout>`.
3.  Run `claude plugin install idea@ideator`, which installs EGM with it.

Releases follow the process in [`docs/releases/README.md`](docs/releases/README.md).

## Licence

Apache 2.0; see [`LICENSE`](LICENSE).
