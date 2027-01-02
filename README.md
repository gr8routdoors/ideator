# ideator

`idea` is a Claude Code plugin that keeps the reasoning behind a decision in a file, so a team can pick a problem back up without discussing it all again. Each problem is one Markdown file, `.ideas/IDEA-NNN.md`, committed with your code: its requirements, questions, options, insights, conclusions and risks, each saying where it came from, and everything tried and dropped. Claude can import a meeting transcript or a document into an idea, showing you each proposed entry beside the passage it came from, and take an import back; the idea keeps where each source is and says when a passage it rests on has changed; changes are checked for contradictions, and a hostile review finds an idea's Flaws for you to work through. The reviewers are the plugin's own.

This repository is both the plugin's source (`plugins/idea/`) and its marketplace.

## Install

```bash
claude plugin marketplace add gr8routdoors/ideator
claude plugin install idea@ideator
```

No other plugin is needed. Requirements and your first idea: [Getting started](docs/guide/getting-started.md). Upgrading a team from an earlier release: [Upgrading](docs/guide/upgrading.md). The team upgrades together, and one person runs `idea migrate` on `trunk` and commits it before anyone branches.

## Documentation

**Using it:** the [user guide](docs/guide/README.md).

**How it works:** the specifications are the authority on how the plugin behaves:

*   [The grammar](docs/designs/idea-grammar.md): entries, links, notes, legal changes, and the file, report and staging-file formats.
*   [The plugin](docs/designs/idea-plugin.md): the writer, hooks, index, settings and skill.
*   [Importing and consistency](docs/designs/idea-import.md): imports, consistency checks, findings and gates.
*   [Hostile reviews and Flaws](docs/designs/idea-hostile-review.md): Flaws, the hostile review, importing for review, and the migration from release 2.
*   [The plugin's own reviewers, and taking back an import](docs/designs/idea-undo-and-reviewers.md): the check and hostile reviewers and their agents, the quick undo, and correcting imports.
*   [Sources](docs/designs/idea-sources.md): the sources an idea cites, the hash and the reason on each citation, what became of a passage, and the review beside the passages.
*   [The idea standard](plugins/idea/standards/idea-standard.md): the judgments the grammar leaves open, and the reviewer's checklist.

Each design's brief and review reports are beside it in [`docs/designs/`](docs/designs/).

**The project:**

*   [Release notes and the release process](docs/releases/README.md).
*   [Roadmap](docs/roadmap.md).
*   [Spec history](docs/spec-history/): the specifications each release was built from.
*   [Team Mind brief](docs/team-mind-brief.md): how the plugin fits the larger plan.

## Development

```bash
python3 -m unittest discover -s tests -t .            # all tests
IDEA_PERF=1 python3 -m unittest discover -s tests -t .   # with the timing tests
claude --plugin-dir ./plugins/idea                    # try it in a session
```

Every push and pull request runs Ruff, Pyright (strict) and the tests on Python 3.9 and 3.13 ([`.github/workflows/checks.yml`](.github/workflows/checks.yml)); the settings are in [`pyproject.toml`](pyproject.toml). Run the same checks before you push:

```bash
python3 -m pip install -r requirements-dev.txt   # the pinned Ruff and Pyright
ruff check                                       # lint
ruff format --check                              # formatting (`ruff format` fixes it)
pyright                                          # types, strict
python3 -m unittest discover -s tests -t .       # tests
```

End to end, [`e2e/`](e2e/README.md) runs the plugin in real Claude Code: `python3 e2e/load_check.py` checks, for free and in CI, that it loads with its skill, agents and hook; `python3 e2e/phase5.py --out DIR` runs the journeys of releases 4 and 5 in scratch repositories and spends tokens. Claude runs the second from a signed-in session before each release ([Release process](docs/releases/README.md)).

The writer, the tests and the harness are fully typed, and the rules aim at code that reads like the domain: functions stay under the complexity limits, flags are passed by name, and modules use each other only through public names. Prefer a real fix to an ignore; an ignore names its rule (`# pyright: ignore[rule]`, `# noqa: RULE`) and gives a one-line reason. The complexity limits take no ignores.

`--plugin-dir` loads the plugin alone; it needs no other plugin. The repository's vendored copy of the Elephant-Goldfish Model (`.claude/skills/egm/`) is for reviewing this project's own specs; the plugin does not use it.

## Licence

Apache 2.0; see [`LICENSE`](LICENSE).
