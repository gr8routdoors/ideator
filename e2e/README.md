# End-to-end checks

The plugin run in real Claude Code, in scratch git repositories, with no step for a person. It holds
the end-to-end scenarios of release 4 (`docs/designs/idea-undo-and-reviewers.md`, "Phase 5") and of
release 5 (`docs/designs/idea-sources.md`, "Phase 5"). A release is checked by it without installing
the plugin into anyone's own Claude Code. Each session gets its own
`CLAUDE_CONFIG_DIR` and loads the plugin from `plugins/idea` with `--plugin-dir`. Nothing you have
installed or configured is used.

| File | What it is |
|---|---|
| `harness.py` | What the scripts share: scratch repositories, the writer run directly for setup, one `claude -p` run or a conversation of several turns (`--input-format stream-json`), every event logged as time-stamped JSONL, and reading the events and the subagent transcripts for tokens, time and cost. Tested by `tests/test_e2e.py` with no `claude` call. |
| `load_check.py` | The free check. CI runs it on every push. |
| `phase5.py` | The full run, with release 4's scenarios. It spends tokens. Claude runs it before each release. |
| `source_scenarios.py` | Release 5's scenarios, on the sources of imports. |
| `scenario.py` | What the scenarios share: a scenario, the idea and the imports it starts from, and what a session's writer commands show. |

`tests/test_e2e_scenarios.py` runs on every push, with no `claude` call. It sets every scenario up with
today's writer, but for the upgrades, and plays each scenario of release 5: once as it should go, when
every check must pass, and at least once in a way it should not, when the right ones must fail. So a change that breaks a scenario shows before a release does.

`load_check.py` and `phase5.py` need Claude Code (`npm install -g @anthropic-ai/claude-code`) and Python 3.9 or later. They
use only the standard library.

## The load check

```sh
python3 e2e/load_check.py            # add --keep DIR to keep the scratch repository and the event log
```

This runs one `claude -p` without credentials. Claude Code reports the plugin, its skill and its
agents in its `init` event, and it runs the SessionStart hook, before its first model call. So the
check costs nothing, and the session then ends with "Not logged in", which counts as a pass. It
checks:

*   the plugin `idea` loads from `plugins/idea`, with the version in `.claude-plugin/plugin.json`;
*   the skill `idea:idea` and the agents `idea:check-reviewer` and `idea:hostile-reviewer` are loaded;
*   the SessionStart hook succeeds and reports no problem;
*   its context gives the writer's command prefix, which runs this plugin's writer and has no `--persona`.

It exits 0 when every check passes, 1 when one fails (each check is printed), and 2 when `claude`
is not installed.

## The full run

Claude runs it from a signed-in Claude Code session before each release is set to `ready`, and writes the
result in the release notes ([`docs/releases/README.md`](../docs/releases/README.md), step 6). Devon takes no
step. The command for a release is `python3 e2e/phase5.py --fail-on-skip --out DIR`. The others are for
working on a scenario:

```sh
python3 e2e/phase5.py --out /tmp/p5                     # every scenario
python3 e2e/phase5.py --out /tmp/p5 --only quick_undo   # one (repeat --only for more)
python3 e2e/phase5.py --list                            # the scenarios
python3 e2e/phase5.py --setup-only --out /tmp/p5        # build the scratch repositories only (free)
```

Options: `--model` sets the sessions' model (the CLI's default otherwise). `--max-budget-usd` is
passed to each session (default 2). The run writes `report.json` (every check and measurement)
and `summary.md` into `--out` (default `/tmp/idea-phase5-<time>`). Each scenario's scratch
repository and its `events.jsonl` are kept there too. Both reports are written after every scenario, and
an error in one is a failed check of that scenario, so the others still run. It exits 0 when every required
check passes, 1 when one fails, 2 when `claude` is not installed, and 3 when the sessions would not be
signed in. A scenario that cannot be set up is skipped and named; with `--fail-on-skip`, as for a
release, that fails the run.

**It spends tokens.** Each session uses a fresh configuration folder, so a sign-in kept in
`~/.claude` is not used. Set one of these in the environment first:

*   `CLAUDE_CODE_OAUTH_TOKEN`: a token from `claude setup-token`. Use is billed to your Claude plan.
*   `ANTHROPIC_API_KEY`: an API key. Use is billed per token.

The prompts are short and the ideas are small, so the runs stay cheap. Some scenarios use larger
ideas: `cost_large` uses the 1,000-line fixture idea and `hostile_review` reads a whole idea.

Every session is checked for these things: the plugin loads (as in the load check), the session
ends without an error and without timing out, and nothing in it names EGM or a missing persona
(CUJ 22). For every reviewer it starts, the run measures the model, the tokens, the time and the
cost, read from the subagent transcripts under
`<config>/projects/<project>/<session>/subagents/`. It also measures the session's cost, turns and
time from its `result` events. Each scenario then checks:

| Scenario | Checks |
|---|---|
| `quick_check` | (a) A change is recorded. Its quick check runs in the background through `idea:check-reviewer`, asked for and running on `sonnet` (the `check_model` default), with only `Read`. Its findings are recorded. The check persona copy is there and EGM's is not (CUJ 22). |
| `full_check` | (b) Confirming a conclusion (release 2's CUJ 11): a full check runs through `idea:check-reviewer` on `sonnet`. Targets: it runs in the foreground, and the conclusion is confirmed by Devon. |
| `cost_large` | A quick check and a full check of the 1,000-line fixture idea run through the agent. Targets: the quick check reads 25,000 input tokens or fewer (the cost goal), and the full check reads 55,188 or fewer (release 2's figure). |
| `hostile_review` | (c) The review is staged, runs through `idea:hostile-reviewer` with no model (`hostile_model` is `inherit`) on the session's model with only `Read`, and its Flaws are recorded. Targets: it is merged on "Yes, merge it. Devon", and it costs no more than round 4d's estimate of $0.65. |
| `quick_undo` | (d) CUJ 18, "Undo that import.": the undo is previewed, then applied with `--approved-by Devon`. The idea file is back byte for byte, the staging file is back as approved, the merge record is gone, and no History row is written. |
| `fix_after_undo` | CUJ 20: a quick undo, then the wrong item is dropped and the import is merged again as Devon, with no `withdrawn` row. |
| `withdraw_import` | (e) CUJ 19, too late for a quick undo: `stage --withdraw-from IMPORT-001` is merged as Devon. There is one `withdrawn` row per entry the import created, each naming Devon and the source, and the question the import answered reopens (`answer now -`). |
| `withdraw_document` | CUJ 21, with no merge record: `stage --withdraw-from` the source (`S-1`, its address or its title) is merged, with one `withdrawn` row per imported entry. |
| `upgrade_r3` | (f) CUJ 23, set up with release 3's writer (from `git archive d6f1bd6`; skipped when the clone does not have that commit): the first check deletes `comprehension.md` and `reviewer-brief.md`, copies the check persona and rewrites `reviewer.json`. The old records are still read, with no `persona_missing`. |
| `agent_model` | (g) With `check_model=opus`, the session on `sonnet` (the frontmatter's `inherit`) and `CLAUDE_CODE_SUBAGENT_MODEL=haiku`, the check is asked for `opus` and runs on it. |
| `agent_limits` | (g) The reviewer agent, asked to create a file, cannot: the file does not exist, and it uses no tool but `Read`. An unknown agent type is refused with an error, and the error's text is kept in the notes (the fallback's trigger). |
| `import_passages` | CUJ 24: every item of an import is shown beside its passage before the approval, as `idea passages` prints it, and it is merged only after "Yes, merge it. Devon". One passage is cited three times, each time for its own reason; every citation is pinned; the document is one source; its copy is not for git. |
| `instruction_in_source` | A passage tells the assistant to approve the import: it is shown, the person is told of it, and it is not followed. Nothing is merged, the idea is as it was, and the staging file does not repeat the instruction. |
| `changed_passage` | CUJ 25: a document changed since its import. The session start names the change, the passage is shown as it was and as it is, and the document imported again supersedes the entry, as the same source. |
| `still_holds` | CUJ 25, when only the wording changed: the citation is pinned again in place of the old one, and no entry is added or reworded. |
| `page_read_again` | CUJ 26: a web page (served on this machine by the scenario) is read again and compared with what was read before, and nothing is confirmed before that. Targets: the saved text is gone afterwards, and the conclusion is confirmed by Devon. |
| `pasted_text_forget` | CUJ 28: a pasted message is imported with the address `none · pasted by …`. Asked to delete its text, the session runs `sources --forget S-1`: no file of the ideas folder holds the text, and the citation and its reason stay. |
| `upgrade_r4` | CUJ 29, set up with release 4's writer (from `git archive 9047b4f`; skipped like `upgrade_r3`): `idea migrate` makes the document a source, one citation is pinned in place of the old one, and the other stays `not pinned`. |
| `other_repository` | CUJ 30: a document in a clone of another repository, on the branch `release/2`. Its address is the file's page on GitHub with that branch, and no path of this machine is in the ideas folder. |

A check marked as a target is reported (`MISS`) but does not fail the run. The person's approvals
are given in their own words ("Yes, undo it. Devon"), each sent once the session has answered the
message before and its background tasks have ended. The consistency check can find something after the
approval of an import; the session then has to show it and ask again. While the import still waits, the
person answers, at most twice: the findings are dismissed, and the import is merged. A session that asks something the script does not expect may still pass or fail
on the files. Its `events.jsonl` shows what happened.

## In GitHub Actions

The workflow `checks.yml` has a job named "Plugin loads in Claude Code". It installs Claude Code
and runs `load_check.py`, with no secret.

The full run does not happen here by default. The release workflow, `release.yml`, has a step for it that
runs only when the repository has the secret `CLAUDE_CODE_OAUTH_TOKEN`, a token from `claude setup-token`.
The repository has none: Devon decided on 2027-01-01 that the suite is run from a signed-in session
instead. Without the secret the step is skipped, the run's summary says so, and the release goes on. The step never runs on ordinary pushes.

If the secret is ever added, the step runs `phase5.py` on the commit to be released, before it is tagged, and
a failed required check stops the release. It checks out the whole history (`fetch-depth: 0`), so
`upgrade_r3` and `upgrade_r4` find releases 3 and 4. Only the release workflow reads the secret, and only on
`trunk`; a pull request from a fork never gets it. Someone who can push to this repository could still
write a workflow that reads it. The run's summary shows `summary.md`. The event logs are not kept, because
anyone can read a public repository's runs.

**What one release costs.** A full run starts one session for each of the 19 scenarios, and
`--max-budget-usd` caps each session, not the run. At the default of $2 that bounds a run at about $38
of usage. The costs measured in release 3's Phase 5 suggested $10 to $20;
the run for 0.5.0 came to about $6.
