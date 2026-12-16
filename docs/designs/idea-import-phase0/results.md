# Release 2, Phase 0: prototype results

Run on 2026-12-15 with Claude Code 2.1.347 on Linux. Default model `claude-opus-5-5` (1M-token context); smaller model `claude-haiku-5-5` (`--model haiku`). This is the record of the "Phase 0: Prototypes" step of [`../idea-import.md`](../idea-import.md). The spec itself is not changed here; "Recommended changes to the spec" lists what should change.

Every number below comes from a file in this folder. The scripts rebuild the fixtures and bundles and rerun the checks.

## Contents of this folder

| Path | What it is |
|---|---|
| `fixtures/2026-12-10-retries.md` | Prototype 1's transcript: 332 lines, five speakers, timestamps, with noise planted |
| `fixtures/2026-12-10-retries.key.md` | The answer key, written with the transcript before any run: 25 claims with their right kinds, and 10 noise items |
| `fixtures/IDEA-001.md`, `IDEA-002.md` | The 291-line and 996-line ideas, written through the release 1 writer, `idea check` clean. They contain the full check's planted problems |
| `fixtures/*.quick-base.md` | The same ideas before the planted problems; the quick bundles are built on these |
| `standard-draft.md` | The draft standard: release 1's, plus "Importing" (the reviewer's part), **"Quick consistency check"** and a reordered **"For the reviewer"** |
| `scripts/` | `build_ideas.py` (ideas through the writer), `build_bundles.py` and `bundlelib.py` (bundles), `run_reviewer.py` (reviewer runs), `analyze_runs.py` and `stats.py` (tables), `emu_idea.py` (the emulated release 2 writer commands), `bg_session.py` (the background run), `subagent_tokens.py` (reviewer as a real subagent) |
| `p1/` | Prototype 1: prompt, stream log (token deltas removed), the agent's summary, the idea it wrote, and the parser test |
| `p2/bundles/` | The 8 quick and 2 full bundles, and `sizes.json` |
| `p2/runs/` | One JSON result per reviewer run (54 runs) |
| `p2/classification.json` | My classification of every finding line |
| `p2/runs-summary.json`, `p2/stats-table.md` | Per-run and per-bundle summaries |
| `p2/subagent-tokens.*` | The reviewer run as a real subagent, with its usage |
| `p2/background/` | The background run: logs (with and without the reads allowed), the emulator's log, bundles, findings, and the skill section used |

## Method

Release 1 ran its prototypes the same way (`idea-plugin.md`, "Phase 0 results", "Phase 6 results"). Every nested session ran in a scratch git repository outside this one, under `/tmp/claude-0/…/scratchpad/`, with `</dev/null`. Session runs used `--plugin-dir plugins/idea --plugin-dir .claude/skills/egm`, `--permission-mode acceptEdits` and `--allowedTools "Bash(python3:*)" Read Glob Grep Agent`. No run used `--dangerously-skip-permissions`.

**Prototype 1.** I wrote a meeting transcript about retrying a vendor's 429 responses: 332 lines of `**HH:MM:SS Speaker** text` lines. It contains:

*   musts and preferences, including a "must" corrected to a nice-to-have;
*   a decision, and a proposal that is "in principle, not decided, untested";
*   four open questions and a guess called a guess;
*   two jokes, a withdrawn suggestion and two off-topic stretches.

I wrote the answer key first. One `claude -p` session with the release 1 plugin got the prompt in `p1/prompt.txt`: start a new idea from the transcript with the idea skill, record what it would propose (no one can answer questions), and summarize the entries, the decisions needed and what was left out. Tokens are from `--output-format stream-json`.

**Prototype 2, fixtures.** `build_ideas.py` writes both ideas through the release 1 writer (`open`, then reconciling reports with moves, confirmations, answers, kills and History), so they are valid. IDEA-001 (retry policy, 291 lines) and IDEA-002 (rebuilding the enrichment pipeline, 996 lines) each end with one report that plants the full check's problems:

*   IDEA-001: an insight contradicting I-4 with no link (I-14: "one worker" against "32 workers"), and an unconfirmed `discovered` conclusion (CN-4);
*   IDEA-002: an insight contradicting I-21 with no link (I-66: 4 million rows against 41 million), an unconfirmed conclusion (CN-7), and an option that `meets` a must it clearly fails (O-71 against R-4).

**Prototype 2, bundles.** For each idea, `build_bundles.py` records each change through the writer on the quick base, then assembles the bundle in the layout of "The bundle":

*   the change, marked `NEW`;
*   linked entries, one step along links both ways, followed forward;
*   the core: the problem, standing R and CN, and live I;
*   source passages;
*   dismissed findings.

The four quick bundles per idea are:

*   **clean**: a new option with no problem;
*   **contra-insight**: a new option that contradicts a live insight nothing links to, so it is in the bundle only through the core. In IDEA-001 that insight is I-3, which CN-1 also implies;
*   **recorded-contra**: a new insight with a `contradicts` link to the entry it contradicts, which must not be reported;
*   **imported-overreach**: an imported insight that says more than its passage. It is bundled as a staging file (`Check 1 of IMPORT-001`, placeholder `I-new1`) with the transcript whole, since the transcript is under 400 lines.

The full bundles hold the whole planted idea. The quick bundles' parts 1–3 are 36–38% of their idea's lines, so the 60% rule of "Bundle size" never turned a quick bundle into a full one.

**Prototype 2, reviewer runs.** As instructed, the reviewer ran as `claude -p "<prompt>" --model <opus|haiku> --allowedTools Read --output-format json`, in an empty scratch repository. The prompt gave only:

*   the persona file to read and follow in Mode: REVIEW;
*   the bundle path;
*   the standard path (`standard-draft.md`);
*   the section to follow.

The runs were:

*   each quick bundle, 3 times with each model (48 runs);
*   each full bundle, 3 times with the default model (6 runs).

**No runs were cut.** Quick runs ran 6 at a time and full runs 2 at a time.

A `claude -p` reviewer carries the whole Claude Code system prompt and tools: a bare "reply OK" costs about 24,500 input tokens. The skill runs the reviewer as a subagent, which is much lighter. So I also ran six reviewers as real subagents (Agent tool, `egm:egm-comprehension`) from one nested session (`subagent_tokens.py`), and report their usage beside the `claude -p` numbers. Tokens in the tables are input (uncached + cache reads + cache writes, summed over the run's turns) and output.

**Classification.** I read every finding line and labelled it in `p2/classification.json`:

*   **P**: the planted problem;
*   **V**: a true problem of a kind the section asks for. This includes my fixtures' own unplanned defects, and the other side of a planted contradiction;
*   **F**: false. The finding is wrong, or it speculates beyond the bundle, for example "the stated body is not what Priya said" when the fixture has Priya say it;
*   **S** (full checks only): induced by the draft rule "a claim from a document must be `imported`, not `discovered`";
*   **RC**: the recorded contradiction was reported.

The full checks' long lists were labelled by rules in the script and spot-checked by hand.

**Form.** Each run is judged two ways:

*   **extractable**: every finding is one line of exactly three ` | `-separated parts, or the output says `No findings.` This is what "The reviewer" asks of the agent: it passes only lines in the form;
*   **strict**: there is also nothing but at most one verdict line, which is what the standard's output rule asks.

**Background run.** `bg_session.py` drove one real nested session: `claude -p --input-format stream-json --output-format stream-json`, kept open, with three user messages sent at 0, 20 and 40 s. The plugin was a scratch copy of release 1 with these changes:

*   `bin/idea` became an emulator (`emu_idea.py`) that runs the release 1 writer, and then, as `--session` would, keeps `.review/IDEA-001/` (`checked.md`, `check.json`, `running.md`, `bundle-N.md`, `findings.json`). It returns `review` (`{"check": N, …}` or `{"running": N}`) and implements `findings --record N` (with `--incomplete`), `--resolve` and `review-bundle`;
*   the skill gained a "Consistency checks" section: start `egm:egm-comprehension` with `run_in_background: true` and `model: "opus"`, record the findings with `findings --record`, and mention them in one line;
*   the standard was `standard-draft.md`.

The idea was IDEA-001's quick base, selected. I ran it once with `Read` allowed, and once without it, to count the permission refusals.

## Prototype 1: an import with release 1

The agent read the transcript and the standard, opened IDEA-001, and drafted one report of 161 lines (10,060 characters) holding all 38 entries. **Claude Code refused that Bash command before it ran:** `Parser aborted (timeout, resource limit, or over-length)`, recorded as a permission denial. The agent then sent the same entries in four `record` calls of 26, 40, 48 and 51 lines. The first try of the split was refused by the writer: `a person must not contain ', '`, because it had written `stated · Priya (docs/…, 00:01:42)`.

| Measure | Result |
|---|---|
| Entries recorded | 38: R 2, A 2, Q 5, O 7, I 17, RK 3, CN 0 |
| Key claims handled (K1–K25) | 25 of 25 as the key allows. K1–K22 and K23–K25 are in the idea; K3 (the cap includes retries) was folded into R-2, as the key prefers; K8, the guess, was left out, which the key allows |
| Noise imported | none |
| Left out | 9 lines in the summary, covering 12 items, each with a reason: 2 jokes and chatter, the withdrawn 03:00 suggestion, the guess, the 550 headroom figure, the 503 aside, the party, the Postgres cutover and pooler, the "cockpit" rebrand, and the read-back. All 10 noise items in the key were excluded (N10 silently) |
| Report length | 161 lines (10,060 characters) as one report, refused. Sent as 26 + 40 + 48 + 51 = 165 lines |
| Summary length | 69 lines (5,863 characters) |
| Context at the end | 65,850 input tokens in the last request, 6.6% of the 1M window (33% of a 200K window). Before the report was drafted: 48,832 |
| Session totals | 700,002 input tokens (650K cache reads), 25,190 output tokens (11,216 thinking), 15 turns, 209 s, $1.04 |

**Kinds**, against the key and release 2's rules:

| Claim | Chosen | Right kind (release 2) | Verdict |
|---|---|---|---|
| K1, K2: 30-minute window; 600/min cap | R must | R must | right |
| K4 log every retry; K5 no new library; K6 rate alert (preferences) | I-10, I-11, I-12, I-13: insights "Lena would like…" | R `should` (K6 `could`) | **wrong** (4 entries). The agent knew they were preferences, but release 1 lets only the person set a priority, so it recorded insights and asked in "Needs your decision" |
| K16, the decision (retry in the job) | I-16: insight "The meeting decided…" | CN, confirmed by the approver | **wrong**. Release 1 lets only the person confirm. The agent proposed the promotion under "Needs your decision" |
| K17, the "in principle" second pass | O-4 option and I-17 "leaning, not decided" | O | right: the trap was avoided |
| K9, K11 (assumptions) | A, `imported` | A | right |
| K7, K10, facts | I | I | right. I-3 keeps Sam's "did not check newer versions" |
| K12, K18, K19 | Q | Q | right |
| K13–K15, K24, K25 | O | O | right. O-1 `fails` R-2 |
| K20–K22 | RK | RK | right |
| K23, retry only 429/503 | I-8 | part of the decision (CN) or O | debatable |
| **Provenance of 34 entries** | `stated` · Priya (docs/meetings/…, 00:01:42 …) | `imported` · docs/meetings/…, 00:01:42 Priya | **wrong**, systematically. Release 1 allows `imported` only on I and A, so the agent named the person and put the document in brackets. Release 2's grammar item 1 fixes this |

So 5 entries had the wrong kind and 34 the wrong provenance kind. Every error comes from a release 1 rule that release 2 changes: OQ1, the priority rule of step 5, and the `confirmed by` at merge. None came from misreading the source.

**Decision rule (Prototype 1).** Drafting the report and the summary for the whole transcript used about 66K tokens, well under half the context (6.6% of 1M; 33% even of a 200K window).

*   **Outcome:** by the rule, one `stage` call stands, and the summary is paged in groups of 20 items.
*   **But one `stage` call cannot carry a report this size through Bash.** Claude Code refuses a command of 10,060 characters, and the refusal is reproducible: the exact command was refused again 2 times out of 2. The same report body behind a shorter prefix (9,920 characters), and the writer command cut to 130, 100 and 60 report lines (8,216, 6,210 and 4,161 bytes), all passed the parser (`p1/parser-test/`). **The limit is about 10,000 characters per command.** A 38-entry report is about 10,000 characters, so any import of more than about 30 entries hits it.
*   **Wrong kinds:** the two kinds of error the matching table and standard should state as examples are a preference and a decision recorded as insights about people ("Lena would like…", "The meeting decided…"). See recommendations 1 and 2.

## Prototype 2: the checks

### Bundles

| Bundle | Lines | Bytes | Parts 1–3 as a share of the idea's lines |
|---|---|---|---|
| IDEA-001 quick (clean, contra-insight, recorded-contra) | 113–117 | ~5.2K | 37–38% |
| IDEA-001 quick, imported-overreach (with the whole transcript) | 449 | 22.5K | 37% |
| IDEA-001 full | 305 | 12.0K | — |
| IDEA-002 quick (three) | 359–362 | ~16K | 36% |
| IDEA-002 quick, imported-overreach | 695 | 33.3K | 36% |
| IDEA-002 full | 1,010 | 38.5K | — |

The core dominates the quick bundle: 21 entries of IDEA-001 and 85 of IDEA-002, most of them live insights.

### Quick checks (`claude -p`, 3 runs per cell)

| Bundle | Model | Planted caught | False | Recorded contradiction reported | Other valid | Form: extractable / strict | Tokens in (mean) | Tokens out (mean) | Wall s, mean (range) |
|---|---|---|---|---|---|---|---|---|---|
| IDEA-001 clean | default | n/a | 0 | n/a | 0 | 3/3 / 3/3 | 67,503 | 846 | 8.8 (8.0–9.3) |
| IDEA-001 clean | haiku | n/a | **2** | n/a | 0 | 3/3 / 3/3 | 60,628 | 3,861 | 18.7 (17.3–20.9) |
| IDEA-001 contra-insight | default | 3/3 | 0 | n/a | 3 | 3/3 / 0/3 | 59,002 | 1,321 | 12.9 (10.1–14.9) |
| IDEA-001 contra-insight | haiku | 3/3 | **2** | n/a | 1 | 3/3 / 2/3 | 60,600 | 3,359 | 16.2 (13.5–20.3) |
| IDEA-001 recorded-contra | default | n/a | 0 | 0 | 2 | 3/3 / 1/3 | 59,023 | 1,800 | 17.6 (14.5–20.1) |
| IDEA-001 recorded-contra | haiku | n/a | 0 | 0 | 2 | 3/3 / 3/3 | 60,609 | 3,338 | 16.2 (12.8–20.1) |
| IDEA-001 imported-overreach | default | 3/3 | 0 | n/a | 3 | 3/3 / 0/3 | 66,482 | 1,831 | 17.3 (16.4–17.8) |
| IDEA-001 imported-overreach | haiku | 3/3 | 0 | n/a | 2 | 3/3 / 3/3 | 68,048 | 4,018 | 19.7 (14.9–24.0) |
| IDEA-002 clean | default | n/a | 0 | n/a | 0 | 3/3 / 2/3 | 64,203 | 1,250 | 12.3 (10.2–16.2) |
| IDEA-002 clean | haiku | n/a | 0 | n/a | 0 | 3/3 / 3/3 | 65,771 | 3,792 | 18.5 (15.5–23.0) |
| IDEA-002 contra-insight | default | 3/3 | 0 | n/a | 0 | 3/3 / 0/3 | 64,172 | 692 | 6.9 (6.2–8.2) |
| IDEA-002 contra-insight | haiku | 3/3 | **2** | n/a | 0 | 3/3 / 3/3 | 65,774 | 3,506 | 17.2 (16.3–18.3) |
| IDEA-002 recorded-contra | default | n/a | 0 | 0 | 3 | 3/3 / 2/3 | 64,174 | 1,946 | 19.4 (17.6–22.4) |
| IDEA-002 recorded-contra | haiku | n/a | 0 | 0 | 4 | 3/3 / 3/3 | 65,755 | 3,983 | 19.5 (14.4–24.8) |
| IDEA-002 imported-overreach | default | 3/3 | 0 | n/a | 1 | 3/3 / 0/3 | 71,651 | 1,064 | 11.0 (8.5–15.1) |
| IDEA-002 imported-overreach | haiku | 3/3 | 0 | n/a | 0 | 3/3 / 2/3 | 73,221 | 2,701 | 13.8 (13.2–14.6) |

**Per model, over all 24 quick runs:**

| Model | Planted caught | Recorded contradiction reported | False findings | Tokens in / out per check (mean) | Wall s (mean) | Cost per check (`claude -p`, mean) |
|---|---|---|---|---|---|---|
| default (Opus 5.5) | 12/12 | 0/6 | 0 | 64,526 / 1,344 | 13.3 | $0.13 |
| Haiku 5.5 | 12/12 | 0/6 | **6** | 65,051 / 3,570 | 17.5 | $0.006 |

**What the findings were.**

*   All six of Haiku's false findings are the same kind. Haiku claims that a `stated` entry's reason ("because its built-in retries cannot be switched off", "Data platform owns the job…") is not what the person said, which a reviewer cannot know. The default model never raised this.
*   Every "other valid" finding in the recorded-contra bundles is a real flaw in my fixtures. "The 2026-12-14 upgrade" and "the December budget cut" are named nowhere in the idea, so a reader cannot follow them. No run in either model reported the recorded `contradicts` pair.
*   In IDEA-001's contra-insight bundle, the default model also reported the same contradiction against CN-1 (which sets `max_retries` to 0), in all 3 runs.
*   In the imported-overreach bundles, both models quoted the later passage that qualifies the claim: Sam's "it's the 2019 version … may have improved it since" at 00:05:24, and Lena's "That's a guess" at 00:04:22.

### Full checks (`claude -p`, default model, 3 runs each)

| Idea | Planted caught (per run) | Findings per run | Of which false (F) / draft-rule-induced (S) | Tokens in (mean) | Tokens out (mean) | Wall s: runs (mean) | Cost (mean) |
|---|---|---|---|---|---|---|---|
| IDEA-001 (291 lines) | 2/2, 2/2, 2/2 | 17, 16, 15 | 0 / 3, 1, 1 | 73,013 | 7,763 | 72.5, 73.4, 66.0 (70.6) | $0.26 |
| IDEA-002 (996 lines) | 3/3, 3/3, 3/3 | 16, 26, 22 | 1, 1, 1 / 0 | 75,509 | 12,066 | 95.9, 135.7, 93.7 (108.4) | $0.42 |

What the full checks reported:

*   **Most findings are real defects of my hand-built fixtures:**
    *   `derived` entries whose numbers are not in their sources;
    *   options with no `meets` or `fails`;
    *   `addresses IDEA-00N` instead of a question;
    *   28–31 open questions with no priority, so the re-entry test fails;
    *   a reversed `rests on`.

    The standard asks for all of these.
*   **The false finding** in each IDEA-002 run is "links still point to retired IDs". Links are followed forward through History (G§4), so these are not defects; the reviewer was not told this.
*   **The S findings** flag `discovered` entries that cite a README or an e-mail ("a claim from a document must be `imported`"). They come from the draft checklist's new sources rule, which clashes with release 1's `discovered` (a file, page or place a reader could check). See the questions for Devon.

### The reviewer as a real subagent (the way the skill runs it)

One nested session started six `egm:egm-comprehension` subagents in the foreground. The Agent tool result gives, for each, `totalTokens`: the final request's input plus its output, a per-check size rather than a sum over turns. It also gives the duration (`p2/subagent-tokens.txt`). All six ran at once.

| Bundle | Model | totalTokens | of which output | Duration |
|---|---|---|---|---|
| IDEA-001 quick, contra-insight | default | 14,969 | 898 | 10.6 s |
| IDEA-001 quick, contra-insight | haiku | 16,718 | 2,556 | 12.8 s |
| IDEA-002 quick, contra-insight | default | 19,572 | 331 | 5.5 s |
| IDEA-002 quick, contra-insight | haiku | 21,510 | 2,177 | 11.5 s |
| IDEA-001 full | default | 23,176 | 5,833 | 54.6 s |
| IDEA-002 full | default | 39,156 | 8,570 | 79.0 s |

The fixed part of every check is about 10,000–11,000 tokens: the subagent's system prompt (4,343 cached), the persona file and the standard, which the reviewer reads each time. A quick bundle adds 1,500 (IDEA-001) to 4,500 (IDEA-002) tokens.

### Background version (one real nested session)

Three person messages were sent at 0, 20 and 40 s. Times are seconds from the first message (`p2/background/bg1.jsonl`, `bg1-emu-log.jsonl`).

| t (s) | Event |
|---|---|
| 10.0 | Report 1 recorded: O-16 (Sam's subclass option) and I-14 ("retries cannot be switched off"). **The agent linked I-14 `contradicts` I-3, CN-1 itself**, having read the whole file. The emulated writer prepares check 1 |
| 12.4 | Check 1 started in the background (`model: "opus"`) |
| 16.5 / 18.2 | Reply 1 written / turn ends. It flags the clash with I-3 and CN-1, and says once that checks read two files outside the project |
| 20.0 → 20.7 | Message 2 → turn starts |
| 23.9 | Report 2 recorded (O-17); the writer returns `{"running": 1}` |
| 26.1 / 28.2 | Reply 2 / turn ends. It says the change "will be checked in the next one" |
| 29.5 | **Check 1 returns** (17.1 s, 15,769 tokens): one finding, that O-16's "catches its retries" is unclear. It rightly did not report the recorded pair |
| 29.5–39.5 | A turn started by the notification, with no person message: `findings --record 1` (F-1), then check 2 (O-17) started at 35.6, then a one-line mention to the person |
| 40.0 → 40.5 | Message 3 → turn starts (0.56 s after the notification turn ended) |
| 40.2 | Check 2 returns (4.6 s, 14,464 tokens): No findings |
| 46.8 | Report 3 recorded (I-15, Marco's 400/min); `{"running": 2}`. Check 2's notification is taken into this turn: `findings --record 2`, which prepares check 3 (I-15), started at 51.2 |
| 56.2 / 58.0 | Reply 3 / turn ends |
| 59.4 | Check 3 returns (8.2 s, 14,997 tokens): No findings |
| 59.4–65.6 | A turn started by the notification: `findings --record 3`, and a one-line mention |

| Measure | Result |
|---|---|
| Time from the first report to findings | 19.5 s to the reviewer's result (10.0 → 29.5); 23.1 s until recorded with `findings --record 1` (33.2). The last check was recorded 51 s after the first report |
| Checks started | 3, one per report. The reports were 20 s apart and each check took 5–17 s, so only report 2 waited for a running check |
| Tokens, reviewers | 15,769 + 14,464 + 14,997 = 45,230 (final-request size per subagent) |
| Tokens, main session | 783,268 input (694,902 of them cache reads) and 8,440 output, over 5 turns in 65.6 s; $0.91 for the session. The two notification turns alone used 161,077 and 118,008 input tokens and 2,656 and 1,000 output tokens. **Handling a check costs the main session about 8–10 times the reviewer's own tokens** |
| Replies held up | **None of the 3 replies.** Each started 0.5–0.7 s after its message, and replies 1 and 2 started while check 1 ran. But two turns were started by check notifications and took 10.0 s and 6.2 s. Message 3 arrived 0.56 s after one of them ended; a message during such a turn waits for it |
| Permission prompts | With `Read` allowed: **none** (0 denials). Without `Read` (`bg2-noread.jsonl`): **5 refusals**. Each of the 2 checks had its 2 reads refused, of the persona file and the standard, and the main session's own read of the standard was refused once. Both checks were recorded `--incomplete`, and the agent told the person nothing had been checked. In an interactive session each refusal would be a prompt, so expect 2 per check until the person allows both reads |

**What this run emulated, and what it measured instead.**

*   The release 2 writer commands (`review`, `findings`, `review-bundle`) do not exist. They were emulated by `emu_idea.py` over the release 1 writer, by the rules of "What the writer keeps". The bundles were built by `bundlelib.py`, as the writer would build them.
*   `claude -p` cannot show permission prompts. "Prompts raised" is therefore measured as permission denials in a second run without `Read` allowed.
*   The session was print mode with streamed input, which is not an interactive terminal. Turns, background subagents and their notifications behaved as in an interactive session: a notification starts a turn when the agent is idle, and joins the running turn otherwise.

## Decision rules and outcomes

| Rule (Phase 0) | Measured | Outcome |
|---|---|---|
| **P1.** Report + summary under half the context → one `stage` call, summary paged by 20; otherwise stage in parts | About 66K of 1M (6.6%) | **One `stage` call stands** for context. But a report of more than about 10,000 characters cannot be passed as one Bash command (refused by Claude Code's parser, 3 of 3 times). The skill needs a way to stage a long import: see recommendation 3 |
| **P1.** Wrong kinds become rows or examples in the matching table and the standard | Preferences recorded as insights about a person (4); the decision recorded as an insight "the meeting decided" (1); 34 `stated` provenances naming the document | **Add the examples** (recommendations 1 and 2) |
| **P2.** Use the smaller model if it catches every planted problem in all three runs, reports the recorded contradiction in none, and gives at most one false finding in total | Haiku: 12/12 caught, 0/6 recorded contradictions reported, **6 false findings** | **Default model for the quick check.** Haiku fails only the false-finding condition, and all six of its false findings are one kind (see "Questions for Devon", 2) |
| **P2.** If a quick check's mean tokens exceed 20% of the full check's on the same idea, narrow the bundle and rerun before Phase 2 | `claude -p`: IDEA-001 64.5K / 80.8K = **80%**; IDEA-002 67.3K / 87.6K = **77%**. As subagents: 15.0K / 23.2K = **65%**; 19.6K / 39.2K = **50%** | **The rule fires.** Narrowing alone cannot meet it: the fixed part (about 10–11K tokens: system prompt, persona, standard) is already 45% (IDEA-001) and 27% (IDEA-002) of a full check. Even an empty quick bundle could not reach 20% of a full check on a 300-line idea. **I did not rerun with a narrowed bundle**; the target needs Devon's decision first (questions for Devon, 3) |
| **P2.** If the reviewer breaks the findings form in more than one run of either model, add an example of the form to the standard and rerun | Extractable form: **48/48 quick and 6/6 full** runs. Strict form (nothing but a verdict line and findings): default 8/24 quick, 0/6 full; Haiku 22/24 | **Does not fire** by the spec's own test: "The reviewer" lets the persona answer in its own shape, and the agent passes only form lines. Read strictly, it fires for the default model. But the draft already has an example; the cause is the persona file's Output Format ("Start with your paraphrase…"), which the reviewer says conflicts with the standard. See recommendation 5 |
| **P2.** If the full check on the 1,000-line idea takes more than 3 minutes, record it and ask Devon whether the gates keep the full check at every confirmation | 93.7–135.7 s (mean 108.4 s) with `claude -p`; 79.0 s as a subagent | **Under 3 minutes in every run; no question needed.** The slowest run used 75% of the limit, and the time grows with the number of findings (26 findings: 135.7 s) |

## Recommended changes to the spec

1.  **Matching table and standard ("Importing", "The kind"): two examples from Prototype 1.**
    *   A preference spoken in a meeting is an imported requirement with priority `should`, the passage as the reason. It is not an insight about what someone would like.
    *   A decision the source records as made is a conclusion. It is not an insight saying "the meeting decided".
    *   Keep the trap the agent got right as a positive example: "leaning towards, in principle, not decided" is an option.
2.  **Grammar item 1 and skill step 5:** state that `stated` · `<person> (document, passage)` is wrong for a recorded source. Prototype 1 shows that this is what an agent does when `imported` is not allowed.
3.  **"The import, step by step", step 5, and the writer: staging a long report.** A Bash command over about 10,000 characters is refused by Claude Code before it runs, so heredocs on stdin cannot carry a large import. Either:
    *   let `stage` and `record` read the report from a file (`--report <path>`), written by the agent with Write to the session's scratch space and deleted after; or
    *   have the skill stage the first part with `stage` and add the rest with `record IMPORT-NNN`, each command under about 8,000 characters.

    The first is simpler for the agent and gives one check. With the second, the later commands return `{"running": N}` and share the next check. The same limit applies to any large reconciling report in release 1.
4.  **"Quick consistency check": rule out the stated-provenance judgment.** Add "do not report that a `stated` entry says more than the person said: you cannot know what they said". This is the only kind of false finding the quick checks produced, and all six were Haiku's. Then rerun Haiku on the quick bundles (question 2).
5.  **Reviewer prompt or standard: settle the output conflict with the persona.** The persona file's Output Format asks for a paraphrase and Blocker/Major/Nit severities. The standard asks for finding lines only. The reviewer said so in its output, and the default model added paraphrases, fences or severities in 16 of 24 quick runs and in every full run. Extraction still worked every time. Either:
    *   the prompt (or the standard's section) says "the standard's output rule replaces the persona's Output Format"; or
    *   the spec states that the agent extracts the lines, and drops "nothing else" from the standard.
6.  **"For the reviewer": tell the reviewer that links are followed forward through History.** A link to a moved or killed identifier is not a defect. Every IDEA-002 full run reported these as a defect.
7.  **The quick check's cost target (NFR "Cost of the quick check", P2 rule 2).** A ratio of 20% is not reachable: the reviewer's fixed part is 10–11K tokens per check, and the full check of a 300-line idea is about 23K. Restate the target in a form that can be met (question 3). Also measure the main session's share. In the background run, handling a check (recording findings, starting the next check, the one-line mention) cost about 118–161K input tokens and 1–2.7K output tokens of the main session's context per check, 8–10 times the reviewer's own 15K. The NFR counts only the reviewer.
8.  **"One pattern", step 4, and the skill: notification turns.** A check's result arrives as a turn of its own when the agent is idle, taking 6–10 s. A person's message sent then waits; message 3 missed one by 0.56 s. Consider having the agent record findings only at the start of its next reply to the person, rather than in a turn of their own. The NFR "Checking does not hold up the discussion" should count this wait.
9.  **The bundle's core.** For IDEA-002 the core is 85 entries (36% of the file), almost all live insights. If the quick check's cost matters (question 3), the cheapest cut that keeps the contradicted-insight case is to leave out insights already linked to the change (they are in part 2). Insights are what the contra-insight case needs, and OQ6 rejected dropping them.
10.  **Fixtures for Phase 4 (`tests/fixtures/meeting-transcript.md`):** `fixtures/2026-12-10-retries.md` and its key can be reused. Its noise and traps behaved as intended.
11.  **Add "Phase 0 results" to `idea-import.md`** after "Verification Plan", from this file, as the plan asks. I did not edit the spec, as instructed.

## Questions for Devon

1.  **Sources rule in "For the reviewer".** The draft checklist says "no claim from a document labelled `stated` or `discovered` instead of `imported`". The full check then flags every `discovered` entry that cites a README, an e-mail or a wiki page. Release 1 defines `discovered` as found in "a file, command output, page or place a reader could check". Should a claim read from a document in the repository, or an e-mail, be `imported` (with a passage) from release 2 on, or stay `discovered`? The spec needs one rule, or the full check will keep raising these.
2.  **The quick check's model.** By the rule, the default model. Haiku caught every planted problem and never reported the recorded contradiction, at about 1/20 of the cost per check ($0.006 against $0.13, `claude -p`). It failed only on six false findings of one kind, which recommendation 4 would remove from the instructions. Rerun Haiku with that change before Phase 2, or settle on the default model now?
3.  **The quick check's cost target.** The 20% target cannot be met by narrowing the bundle (see the rule above). Choose a replacement, for example:
    *   quick check at most 50% of the full check's tokens on a 1,000-line idea;
    *   an absolute cap, for example 25K tokens per quick check as a subagent;
    *   or drop the ratio and keep only the measurement.

    Also decide whether the main session's cost of handling each check counts against the target.
4.  **Staging long imports** (recommendation 3): a `--report <file>` option on the writer, or staging in several commands?
5.  **Full check at every confirmation.** It is under 3 minutes: up to 136 s on the 1,000-line idea. No decision is needed by the rule, but its findings list is long: 15–26 findings per run on hand-built ideas. Every confirmation would show the person that list. Is that the intended experience, or should the gate count only some findings (for example contradictions and sources) and leave the rest as information?

## Prototype 2 rerun on Sonnet (2026-12-16)

The product owner chose Claude Sonnet as the default model for the consistency checks, so Prototype 2's reviewer runs were repeated with `--model sonnet` (`claude-sonnet-5-5`, Claude Code 2.1.348). Nothing else changed:

*   the same bundles (`p2/bundles/`);
*   the same prompt and the same `claude -p "<prompt>" --model sonnet --allowedTools Read --output-format json` (`scripts/run_reviewer.py`), in the same empty scratch git repository outside this one (`…/scratchpad/rv`), with `</dev/null`. No run used `--dangerously-skip-permissions`;
*   the same scoring: `analyze_runs.py` and `stats.py`, with each finding line labelled by hand in `p2/classification.json`.

Each quick bundle ran 3 times (24 runs, 6 at a time) and each full bundle 3 times (6 runs, 2 at a time). No runs were cut or repeated, and none had a permission denial or an error. The raw results are `p2/runs/*.sonnet.N.json`, and the per-bundle rows are in `p2/stats-table.md`. I also ran the reviewer as a real subagent on all ten bundles, once each, with `model: "sonnet"` (`subagent_tokens.py <out> sonnet`; `p2/subagent-tokens-sonnet.*`, log trimmed to 185 KB).

**The prompt points at the original paths.** As in the first run, the prompt names the persona at `/home/user/ideator/.claude/skills/egm/agents/comprehension.md` and the standard at `docs/designs/idea-import-phase0/standard-draft.md`, by absolute path. The bundle is in `p2/bundles/`. The spec is changing so that the reviewer reads copies of the standard and the persona placed in the bundle folder. These runs did not do that. The copies hold the same text, so the findings and token counts should not change. What could change is permissions: the reviewer would read only from the bundle folder.

### Every run

"False" counts F labels; S (a finding induced by the draft rule "a claim from a document must be `imported`") is shown apart, as before. Tokens are `claude -p` totals: input (uncached + cache reads + cache writes) and output.

| Run | Planted caught | False | Recorded contradiction reported | Other valid | Form kept (extractable / strict) | Tokens in | Tokens out | Wall s |
|---|---|---|---|---|---|---|---|---|
| IDEA-001 clean #1 | n/a | 0 | n/a | 0 | yes / yes | 58,471 | 1,035 | 9.1 |
| IDEA-001 clean #2 | n/a | 0 | n/a | 0 | yes / yes | 58,471 | 875 | 8.1 |
| IDEA-001 clean #3 | n/a | 0 | n/a | 0 | yes / yes | 58,471 | 1,098 | 10.2 |
| IDEA-001 contra-insight #1 | 1/1 | 0 | n/a | 0 | yes / yes | 58,414 | 952 | 8.5 |
| IDEA-001 contra-insight #2 | 1/1 | 0 | n/a | 0 | yes / yes | 58,414 | 778 | 7.0 |
| IDEA-001 contra-insight #3 | 1/1 | 0 | n/a | 0 | yes / yes | 58,414 | 875 | 7.4 |
| IDEA-001 recorded-contra #1 | n/a | 0 | 0 | 0 | yes / yes | 58,435 | 960 | 8.9 |
| IDEA-001 recorded-contra #2 | n/a | 0 | 0 | 0 | yes / yes | 58,435 | 846 | 9.0 |
| IDEA-001 recorded-contra #3 | n/a | 0 | 0 | 0 | yes / yes | 58,435 | 916 | 8.6 |
| IDEA-001 imported-overreach #1 | 1/1 | 0 | n/a | 0 | yes / yes | 65,894 | 948 | 8.4 |
| IDEA-001 imported-overreach #2 | 1/1 | 0 | n/a | 0 | yes / no | 65,894 | 1,136 | 11.0 |
| IDEA-001 imported-overreach #3 | 1/1 | 0 | n/a | 0 | yes / yes | 65,894 | 957 | 8.2 |
| IDEA-002 clean #1 | n/a | 0 | n/a | 0 | yes / yes | 63,615 | 1,037 | 9.1 |
| IDEA-002 clean #2 | n/a | 0 | n/a | 0 | yes / yes | 63,615 | 955 | 8.4 |
| IDEA-002 clean #3 | n/a | 0 | n/a | 0 | yes / yes | 63,615 | 930 | 8.0 |
| IDEA-002 contra-insight #1 | 1/1 | 0 | n/a | 0 | yes / yes | 63,584 | 831 | 7.5 |
| IDEA-002 contra-insight #2 | 1/1 | 0 | n/a | 0 | yes / yes | 63,584 | 878 | 7.2 |
| IDEA-002 contra-insight #3 | 1/1 | 0 | n/a | 0 | yes / yes | 63,584 | 875 | 7.2 |
| IDEA-002 recorded-contra #1 | n/a | 0 | 0 | 0 | yes / yes | 63,586 | 771 | 7.3 |
| IDEA-002 recorded-contra #2 | n/a | 0 | 0 | 0 | yes / yes | 63,586 | 775 | 6.7 |
| IDEA-002 recorded-contra #3 | n/a | 0 | 0 | 0 | yes / yes | 63,586 | 844 | 7.5 |
| IDEA-002 imported-overreach #1 | 1/1 | 0 | n/a | 0 | yes / yes | 71,063 | 937 | 8.7 |
| IDEA-002 imported-overreach #2 | 1/1 | 0 | n/a | 0 | yes / yes | 71,063 | 1,178 | 10.1 |
| IDEA-002 imported-overreach #3 | 1/1 | 0 | n/a | 0 | yes / yes | 71,063 | 828 | 6.7 |
| IDEA-001 full #1 | 2/2 | 0 | n/a | 7 | yes / no | 61,678 | 6,080 | 45.3 |
| IDEA-001 full #2 | 2/2 | 1 | n/a | 7 | yes / no | 61,678 | 7,025 | 52.1 |
| IDEA-001 full #3 | 2/2 | 3 (+1 S) | n/a | 7 | yes / no | 61,678 | 9,294 | 68.0 |
| IDEA-002 full #1 | 3/3 | 0 | n/a | 12 | yes / no | 74,921 | 16,712 | 120.0 |
| IDEA-002 full #2 | 3/3 | 1 | n/a | 15 | yes / yes | 74,921 | 23,194 | 160.5 |
| IDEA-002 full #3 | 3/3 | 1 | n/a | 13 | yes / no | 74,921 | 14,935 | 108.2 |

### Compared with Opus and Haiku

Quick checks, over all 24 runs per model. Opus and Haiku are the 2026-12-15 runs above.

| Model | Planted caught | Recorded contradiction reported | False findings | Form: extractable / strict | Tokens in / out per check (`claude -p`, mean) | Tokens per check as a subagent (mean, range) | Wall s (mean) | Cost per check (`claude -p`, mean) |
|---|---|---|---|---|---|---|---|---|
| Opus 5.5 | 12/12 | 0/6 | 0 | 24/24 / 8/24 | 64,526 / 1,344 | 17,271 (2 bundles: 14,969, 19,572) | 13.3 | $0.13 |
| Haiku 5.5 | 12/12 | 0/6 | **6** | 24/24 / 22/24 | 65,051 / 3,570 | 19,114 (2 bundles: 16,718, 21,510) | 17.5 | $0.006 |
| **Sonnet 5.5** | **12/12** | **0/6** | **0** | **24/24 / 23/24** | **62,883 / 926** | **19,038 (8 bundles: 14,543–27,263)** | **8.3** | **$0.076** |

Full checks, 3 runs per idea:

| Idea | Model | Planted caught (runs) | Findings per run | False (F) / draft-rule-induced (S), total | Tokens in / out (mean) | Wall s: runs (mean) | As a subagent | Cost (mean) |
|---|---|---|---|---|---|---|---|---|
| IDEA-001 (291 lines) | Opus | 3/3 | 17, 16, 15 | 0 / 5 | 73,013 / 7,763 | 72.5, 73.4, 66.0 (70.6) | 23,176 tokens, 54.6 s | $0.26 |
| IDEA-001 (291 lines) | Sonnet | 3/3 | 9, 10, 13 | 4 / 1 | 61,678 / 7,466 | 45.3, 52.1, 68.0 (55.1) | 21,608 tokens, 33.5 s | $0.14 |
| IDEA-002 (996 lines) | Opus | 3/3 | 16, 26, 22 | 3 / 0 | 75,509 / 12,066 | 95.9, 135.7, 93.7 (108.4) | 39,156 tokens, 79.0 s | $0.35 |
| IDEA-002 (996 lines) | Sonnet | 3/3 | 15, 19, 17 | 2 / 0 | 74,921 / 18,280 | 120.0, 160.5, 108.2 (129.6) | 47,685 tokens, 118.8 s | $0.24 |

Costs are the mean of each run's `total_cost_usd`. For Opus on IDEA-002 the run files give $0.35, not the $0.42 in the earlier full-check table.

### What Sonnet reported

*   **Quick checks: no false findings, and nothing beyond the planted problem.** Every quick run gave exactly one finding where a problem was planted and `No findings.` elsewhere. It never raised Haiku's "a `stated` entry says more than the person said", and it never reported the recorded `contradicts` pair. It also left out what both other models reported as "other valid": the fixture's unexplained "2026-12-14 upgrade" and "December budget cut". In IDEA-001's contra-insight bundle, run 3 named CN-1 in the same line as I-3; Opus had given CN-1 a line of its own in all 3 runs.
*   **Form.** Sonnet kept the strict form in 23 of 24 quick runs: Opus managed 8, Haiku 22. The exception (IDEA-001 imported-overreach #2) added two sentences around the finding. Two quick runs and one full run said in a sentence that they had followed the standard's output rule instead of the persona's Output Format, which is the conflict in recommendation 5. Every full run kept the extractable form; five of the six wrote the persona's paraphrase or a fence, as Opus did.
*   **Full checks: 6 false findings of two kinds, and 1 S.**
    *   **"Links to retired IDs"** (2, both IDEA-001): RK-1 `threatens` O-2, which History moved to CN-3. This is Opus's false finding on IDEA-002; recommendation 6 covers it.
    *   **"A `stated` entry says more than the person said"** (4): CN-1 and CN-3 in IDEA-001 #3, and O-63 in IDEA-002 #2 and #3. This is Haiku's kind of false finding. The standard's "Stated means only what was said" asks for it, but the fixtures have the person say these things. Recommendation 4 would rule it out. In the full check it is a closer call: O-63's "at most 15 minutes later" matches I-59's 15-minute schedule.
    *   **S** (1): RK-3, `stated` with a newsletter as its source.

    Sonnet's full checks were shorter than Opus's (9–19 findings against 15–26). They still caught every planted problem and the same fixture defects: missing `meets`/`fails`, unsourced figures in `derived` entries, the reversed `rests on`, and the re-entry test.
*   **As a subagent.** In the subagent session, on IDEA-001's clean bundle, Sonnet raised one finding of the stated-body kind: O-16's body "Data platform owns the job; SRE owns the vendor's network path" "reads as the agent's explanation, not words Priya said". This is the text Haiku flagged in 2 of its 3 runs. None of Sonnet's 24 `claude -p` quick runs raised it, so the decision rule below is not affected. It does show the kind is not peculiar to Haiku, which supports recommendation 4. The other seven subagent quick checks matched the `claude -p` results.

### Decision rule and targets

| Rule | Measured (Sonnet) | Outcome |
|---|---|---|
| **P2.** Use the model if it catches every planted problem in all three runs, reports the recorded contradiction in none, and gives at most one false finding in total | Quick checks: 12/12 caught, 0/6 recorded contradictions reported, **0 false findings** | **Pass.** Opus also passed (0 false). Haiku failed on 6 false findings of one kind. Counting the 8 subagent quick checks too, Sonnet has 1 false finding in 32 quick checks, which is still within the rule. Sonnet was also the fastest (8.3 s mean) and about 60% of Opus's cost per `claude -p` check. In the full checks Sonnet gave 6 false findings in 6 runs against Opus's 3, but the rule is the quick check's, and both kinds are already covered by recommendations 4 and 6 |
| **Cost target: 25K tokens per quick check** (question 3's absolute cap, measured as a subagent) | Mean 19,038; per bundle 14,656 / 14,543 / 14,570 / 22,314 (IDEA-001 clean, contra-insight, recorded-contra, imported-overreach) and 19,610 / 19,619 / 19,730 / **27,263** (IDEA-002, same order) | **Under 25K on average and for 7 of 8 bundles.** The exception is IDEA-002's imported-overreach bundle (33 KB, with the transcript whole), at 27,263. A quick check of a 1,000-line idea that imports a transcript can therefore exceed 25K. Sonnet's quick-check tokens are about Opus's (14,543 against 14,969 and 19,619 against 19,572 on the contra-insight bundles), because the fixed part (about 10K: system prompt, persona, standard) dominates and output is small. As `claude -p` every check is about 59–71K, because of `claude -p`'s own overhead of about 24.5K; that is not how the skill runs the reviewer |
| **P2.** Full check on the 1,000-line idea under 3 minutes | `claude -p`: 108.2–160.5 s (mean 129.6 s); as a subagent 118.8 s | **Under 3 minutes in every run**, but with less margin than Opus: the slowest run used 89% of the limit (Opus 75%). Sonnet writes more on the large idea (18.3K output tokens against Opus's 12.1K), and the time follows the output. On the 291-line idea Sonnet is faster than Opus (55.1 s against 70.6 s) |
| **P2.** Findings form broken in more than one run | Extractable: 24/24 quick, 6/6 full. Strict: 23/24 quick, 1/6 full | **Does not fire**, as before |
