# ideator

`idea` is a Claude Code plugin that keeps the reasoning behind a decision in a file, so a team can pick a problem back up without rediscussing it. Each problem is one Markdown file, `.ideas/IDEA-NNN.md`, committed with your code: its requirements, questions, options, insights, conclusions and risks, each saying where it came from, and everything tried and dropped. Claude decides what goes in; a deterministic writer keeps the format. Claude can import a meeting transcript or a document into an idea, with your approval, and every change is checked for contradictions.

This repository is both the plugin's source (`plugins/idea/`) and its marketplace.

## Install

```bash
claude plugin marketplace add google/elephant-goldfish-model
claude plugin marketplace add gr8routdoors/ideator
claude plugin install idea@ideator
```

Add EGM's marketplace first: `idea` depends on EGM (the Elephant-Goldfish Model), whose reviewer checks ideas, and Claude Code does not load `idea` without it. Requirements and your first idea: [Getting started](docs/guide/getting-started.md). Upgrading a team from 0.1: [Upgrading](docs/guide/upgrading.md).

## Documentation

**Using it:** the [user guide](docs/guide/README.md).

**How it works.** The specifications are the authority on how the plugin behaves:

*   [The grammar](docs/designs/idea-grammar.md): entries, links, notes, legal changes, and the file, report and staging-file formats.
*   [The plugin](docs/designs/idea-plugin.md): the writer, hooks, index, settings and skill.
*   [Importing and consistency](docs/designs/idea-import.md): imports, consistency checks, findings and gates.
*   [The idea standard](plugins/idea/standards/idea-standard.md): the judgments the grammar leaves open, and the reviewer's checklist.

Each design's brief and review reports are beside it in [`docs/designs/`](docs/designs/).

**The project:**

*   [Release notes](docs/releases/), and the release process.
*   [Roadmap](docs/roadmap.md).
*   [Spec history](docs/spec-history/): the specifications each release was built from.
*   [Team Mind brief](docs/team-mind-brief.md): how the plugin fits the larger plan.

## Development

```bash
python3 -m unittest discover -s tests -t .            # all tests
IDEA_PERF=1 python3 -m unittest discover -s tests -t .   # with the timing tests
claude --plugin-dir ./plugins/idea --plugin-dir .claude/skills/egm   # try it in a session
```

With `--plugin-dir`, checks use the plugin's built-in reviewer brief instead of EGM's persona. To try them with the persona, add this checkout as a local marketplace (`claude plugin marketplace add <path to this checkout>`) after EGM's, and install `idea@ideator` from it.

## Licence

Apache 2.0; see [`LICENSE`](LICENSE).
