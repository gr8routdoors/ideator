# Release 4, Phase 0: results

The check reviewer meets the bar on every set measured, so it ships in Phase 1 as `standards/check-reviewer.md`, unchanged from [`personas/check-v1.md`](personas/check-v1.md). It caught every planted problem EGM's comprehension persona caught (all of them, on both sides), reported no recorded problem (neither did EGM), and raised fewer false findings on every set: 0.6 a run against EGM's 2.1 overall, and 1.5 against 3.0 on the held-out set.

Measured on 2026-12-21 in a cloud session, on Opus only, through `general-purpose` subagents. Steps 1, 6 and 7 of the plan, the Sonnet runs, and the full-check variant were not run here; "What was not measured" says why and what that leaves for real Claude Code.

## What was run

*   **Bundles and keys:** the 26 bundles of [`notes.md`](notes.md), keys written before any reviewer ran ([`keys/README.md`](keys/README.md)).
*   **Reviewers:** the baseline, EGM's comprehension persona (`.claude/skills/egm/agents/comprehension.md`) with release 3's prompt for it word for word ("Read the persona file first and follow it in Mode: REVIEW"); and the check reviewer, `personas/check-v1.md`, with release 4's prompt ("you are the check reviewer it describes"). Both read the same copy of the standard (`plugins/idea/standards/idea-standard.md` at `bb403f6`, the whole file) and the bundle, with the section the bundle names. [`scripts/prompt.py`](scripts/prompt.py) prints each run's prompt.
*   **Runs:** each run was a fresh Opus subagent limited by its prompt to Read and one Write. The r2 and tuning sets: one run of each quick bundle and three of each full bundle, per reviewer (the quick bundles were at the ceiling for both reviewers after one run, so further quick runs could not separate them). The held-out set, run once after the persona was chosen: three runs of every bundle, per reviewer. 120 reviewer runs in all.
*   **Scoring:** [`scripts/collect.py`](scripts/collect.py) shuffles every run's findings into one sheet per bundle with reviewer and run hidden ([`runs/sheets/`](runs/sheets/), map in `blind-map.json`); a fresh Opus scorer per full bundle scored each finding against the key and the bundle with [`scripts/scorer-prompt.md`](scripts/scorer-prompt.md) ([`runs/scores/`](runs/scores/)); quick findings were checked against their keys directly (one finding a run, each naming the key's item and problem, or `No findings.`). [`scripts/stats.py`](scripts/stats.py) gives the counts ([`runs/stats-full.txt`](runs/stats-full.txt)). Every output is in [`runs/outputs/`](runs/outputs/).
*   **Tuning:** none was needed. The first persona written met the bar on the r2 and tuning sets, so the held-out set was run with it.

## Results

Caught counts each planted problem once per run; "valid" is a true problem of a kind the section asks for that is not in the key (counted, not scored); "false" is wrong, outside the kinds a check reports, or a stated choice.

| Set | Reviewer | Runs | Caught | Recorded reported | Valid (per run) | False (per run) |
|---|---|---|---|---|---|---|
| r2, quick (8) | EGM | 8 | 4/4 | 0 | 0 | 0 |
| | check reviewer | 8 | 4/4 | 0 | 0 | 0 |
| r2, full (2) | EGM | 6 | 15/15 | 0 | 12.2 | 1.0 |
| | check reviewer | 6 | 15/15 | 0 | 5.5 | 0 |
| tuning, quick (6) | EGM | 6 | 3/3 | 0 | 0 | 0 |
| | check reviewer | 6 | 3/3 | 0 | 0 | 0 |
| tuning, full (2) | EGM | 6 | 18/18 | 0 | 5.2 | 2.2 |
| | check reviewer | 6 | 18/18 | 0 | 1.2 | 0.2 |
| **held-out, quick (6)** | EGM | 18 | 9/9 | 0 | 0 | 0 |
| | check reviewer | 18 | 9/9 | 0 | 0 | 0 |
| **held-out, full (2)** | EGM | 6 | 18/18 | 0 | 0.7 | **3.0** |
| | check reviewer | 6 | 18/18 | 0 | 0.2 | **1.5** |

Every quick run of both reviewers was right: one finding naming the planted entry and its problem where one was planted, and `No findings.` on the clean bundles, on the recorded Flaw (r2's recorded contradictions, the tuning set's open Flaw, the held-out set's rejected Flaw) and on the person's priority set against the source.

**Against the bar** ("equal to or better than EGM", the design's reading):

*   **Catches per run at least EGM's:** met on every set (equal: both caught everything).
*   **Fewer false findings per run, none where EGM has none:** met on every set. Every full bundle on which the check reviewer raised a false finding is one on which EGM raised more; on the quick bundles neither raised any.
*   **Recorded problems reported no more often:** met (neither reported one).

**Where the false findings were.** On the held-out full bundles both reviewers made the same two kinds of false finding: that O-11's 12-hour "expires this shift" window misses the 24-hour weekend shift (the scorer: a gap in an option, with weekends still open as Q-4, not a check finding), and that a risk is mitigated by a fallback option nobody has chosen (the standard asks only for a mitigating entry). EGM made these more often and added others (a missing `rests on` on a confirmed conclusion, wording). A sharper "not findings" line on these two might cut the check reviewer's held-out false findings further; it was not tried, because the held-out set is run once and the tuning sets gave nothing to tune.

**Valid findings outside the key.** EGM raised about two and a half times as many on the hand-built r2 and tuning ideas (6.0 a run against 2.3 over all full runs): options with no `meets` or `fails`, derived numbers missing from their sources, the re-entry test. These are real defects the standard asks a full check for, so they are not false, but they gate a merge as much as a planted problem does. The check reviewer's narrower reading raises fewer of them; on the held-out idea, written for this phase with fewer such defects, both raised almost none. The design's risk row on gate rounds expected this trade.

## Cost

Tokens could not be measured as release 2 measured them: a subagent here reports its whole use (about 163,000 tokens for a quick run and 170,000 to 198,000 for a full one, for both reviewers alike), almost all of it this session's own system prompt, which `idea:check-reviewer` does not have. By size, the check reviewer reads 8,745 bytes of persona against EGM's 4,748, about 1,000 tokens more a check; the whole standard is 30,322 bytes, the planned extract about 23 KB. As the design plans, Phase 1 ships the extract for quick checks (the whole standard is not shown to meet the target), and Phase 5 measures the cost with the agent. Accuracy here was measured with the whole standard; the extract holds every section a quick check's rules name, so it is not expected to change, but that too is for Phase 5 to confirm.

## What was not measured

*   **Steps 1 and 6 (plugin agents load; round 4d through its agent):** not possible here. This cloud session has no signed-in `claude -p` and cannot load a plugin's agents, so every run used a `general-purpose` subagent with the persona named in its prompt. The fallback ("The reviewer agents") ships as planned, and Phase 5 must confirm, with real Claude Code, that `idea:check-reviewer` and `idea:hostile-reviewer` load with a marketplace install, with `--plugin-dir` and in `claude -p`, and that round 4d's held-out accuracy holds through its agent.
*   **Sonnet:** the session can start only Opus subagents, so the default `check_model` was not measured. Both reviewers were at or near the ceiling on Opus; whether the check reviewer still beats EGM on Sonnet is open, and Phase 5 should run the held-out full bundles on Sonnet. If it does not pass there, `check_model` is Devon's call, as the design says.
*   **The full-check variant:** not run. It adds round 4d's Goals pass and a walk of the whole file, which can only add findings; the first persona raised one false finding in twelve tuning and r2 full runs, so the variant had no room to show fewer, and running it on the held-out set would have broken the rule that the held-out set is run once with the chosen persona. The shipped persona has no "Full check" part.
*   **Step 7 (cost through the agent):** see "Cost".

## Addendum (2026-12-21, after the merge): the agents load headless

`claude -p --plugin-dir plugins/idea --output-format stream-json --verbose` (Claude Code 2.1.353, fresh `CLAUDE_CONFIG_DIR`, a scratch git repository) reports the plugin as `idea` version 0.4.0, the skill `idea:idea`, and the agents `idea:check-reviewer` and `idea:hostile-reviewer` in its `init` event, and runs the SessionStart hook with a prefix that has no `--persona`. That part of step 1 needs no sign-in: the `init` event comes before the first model call. The session here is not signed in, so no prompt was answered; starting the agents, the call's `model`, a refused write and the unknown-type error are still for Phase 5.
