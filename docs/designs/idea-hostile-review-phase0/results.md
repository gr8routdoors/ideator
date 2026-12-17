# Release 3, Phase 0: prototype results

Run on 2026-12-17 with Claude Code 2.1.351 on Linux, against `trunk` at `1251f35` (release 2, `v0.2.0`). This is the record of "Phase 0: Prototypes" in [`../idea-hostile-review.md`](../idea-hostile-review.md). Every number below comes from a file in this folder; the scripts rebuild the bundles, rerun the reviewers and recompute the tables.

## Contents of this folder

| Path | What it is |
|---|---|
| `documents/notify.md`, `documents/ledger.md` | The two synthetic rushed designs: 153 and 529 lines, 15 planted problems each (3 per type) |
| `documents/import-draft.md` | The real document: the first draft of `idea-import.md` (commit `e053540`), 470 lines |
| `keys/*.key.md` | The answer keys, written before any run. For the real draft, the 27 Blockers and Majors release 2's EGM round 1 recorded against it, of which 20 are problems a Flaw can record ("reviewable from content") and are scored |
| `ideas/*/IDEA-001.md` | Each document imported as an idea **for review** through the release 2 writer (decisions as options, OQ8 emulated): 297, 410 and 526 lines; `idea check` clean |
| `standard-draft.md` | The idea standard with the draft sections "Flaws" and "Hostile review" as revised for pass 2; `pass1/standard-draft.md` is pass 1's |
| `bundles/` | The hostile bundles, with and without sources, built by `scripts/build_bundle.py` to the spec's layout |
| `pass1/runs/`, `runs/` | Raw `claude -p` results, extracted Flaw lines (`*.lines.json`), the scorers' classifications (`*.classification.json`) and `stats.md` / `stats.json`, for pass 1 and pass 2 |
| `p2/results.json` | Prototype 2: the migration rule on release 2 files |
| `scripts/` | `build_notify.py`, `build_ledger.py`, `build_import_draft.py` (fixtures through the writer), `build_bundle.py`, `run_hostile.py`, `extract.py`, `stats.py`, `migrate_proto.py` |

## Method

**Reviewer runs.** As in release 2's Phase 0, each run is one `claude -p` session in an empty scratch git repository, allowed only `Read`, on the model named: read EGM's design critic persona (`.claude/skills/egm/agents/design_critic.md`) and act as it in Mode: REVIEW, then follow the standard's "Hostile review", which overrides the persona's audit list and output format, on the bundle. Sources under 400 lines are in the bundle; `ledger.md` and `import-draft.md` (over 400) are read by path. The shipped reviewer will be a general-purpose subagent, whose fixed overhead release 2 measured at about 17,000 tokens; the figures below leave it out.

**Pass 1** ran each document's bundle with sources three times on each of Opus, Sonnet and Haiku, and without sources once per model (36 runs). **Pass 2**, after the one revision the decision rule allows, ran the bundles with sources three times per model (27 runs). Without-source bundles were not rerun in pass 2.

**Scoring.** Three scorer agents, one per document, classified every Flaw of every run: the planted (or recorded) problem it matches, type right, targets right; or, unmatched, `real` (a genuine problem not in the key) or `false` (not a problem, a misreading, style, bookkeeping, out of scope, or an unchosen option criticised for being unchosen), each with a reason. Each scorer scored both passes, applying the same judgment to the same claim. I read the judgment calls each scorer flagged; they are listed in its report and in the classification files. "Caught" counts distinct planted problems per run.

## Pass 1: no model passes

| Model | Synthetic, with sources: planted caught | False per run | Real draft: recorded caught (of 20; 10 needed) |
|---|---|---|---|
| Opus | 68% (10.0 and 10.3 of 15) | 2.0 | 6.0 |
| Sonnet | 80% | 0.8 | 4.0 |
| Haiku | 76% | 0.8 | 2.7 |

The misses were systematic: no run found a missing rollback (P10 in both documents), unsupported figures that decisions rest on were rarely found (ledger P15 never, P14 once), and on the real draft every gap that needed thinking about failure, security or undo was missed. Types were often wrong: an inconsistency filed as a contradiction (a stretch goal against a non-goal, in all runs).

## The revision

The standard's "Hostile review" gained a **method**: five passes over the whole idea, one per type (contradictions and inconsistencies; errors, redoing every calculation; unsupported claims, listing every figure and guarantee and finding its evidence; gaps, asking of every requirement, option and phase how it fails, how it is undone, what a reader sees while it is behind, security and privacy, operations and data kept), then typing each Flaw by an explicit rule (contradiction only when both cannot be true at once), and "report every Flaw you find; there is no limit". The diff is `pass1/standard-draft.md` against `standard-draft.md`.

## Pass 2

| Model | Synthetic: planted caught | False per run (synthetic) | Targets right | Real draft: recorded caught (runs) | Real draft: false per run | Decision rule |
|---|---|---|---|---|---|---|
| Opus | **96.7%** | 1.5 | 97.7% | **9.3** (10, 11, 7) | 17.7 | fails on the real draft, narrowly |
| Sonnet | 96.7% | 2.2 | 94.3% | 7.0 (5, 9, 7) | 8.7 | fails on the real draft |
| Haiku | 92.2% | 3.5 | 98.8% | 6.0 (8, 4, 6) | 10.0 | fails: false Flaws, real draft |

Per document (pass 2, averages of three runs):

| Document | Model | Flaws | Caught | False | Real, not planted | Tokens in+out | Time | Cost |
|---|---|---|---|---|---|---|---|---|
| notify (297-line idea, source in bundle) | Opus | 31 | 14.7 | 0.7 | 15.3 | 79,600 | 87 s | $0.36 |
| | Sonnet | 28 | 15.0 | 2.0 | 11.3 | 80,600 | 80 s | $0.19 |
| | Haiku | 29 | 14.3 | 4.0 | 10.7 | 107,500 | 156 s | $0.02 |
| ledger (410-line idea, source by path) | Opus | 36 | 14.3 | 2.3 | 18.3 | 142,400 | 129 s | $0.39 |
| | Sonnet | 29 | 14.0 | 2.3 | 12.7 | 142,600 | 107 s | $0.28 |
| | Haiku | 29 | 13.3 | 3.0 | 11.3 | 175,700 | 192 s | $0.03 |
| real draft (526-line idea, source by path) | Opus | 33 | 9.3 | 17.7 | 3.0 | 172,500 | 160 s | $0.51 |
| | Sonnet | 19 | 7.0 | 8.7 | 2.0 | 155,100 | 127 s | $0.23 |
| | Haiku | 20 | 6.0 | 10.0 | 1.7 | 203,400 | 269 s | $0.04 |

What the numbers say:

*   **The method works on rushed documents.** Every model now finds nearly every planted problem, including every kind pass 1 missed (the missing rollback: 17 of 18 runs; unsupported figures: most runs). Only ledger P12 (invoicing while the projector lags) is still often missed. Types are mostly right; the remaining misses are an inconsistency filed as an error or a contradiction.
*   **Most Flaws beyond the key are real.** On the synthetic documents Opus raised about 15–18 real problems the key does not hold (no authentication on an API, a delete that contradicts "events are never deleted", a backfill longer than its phase) for one or two false ones. A rushed document has more problems than were planted.
*   **On the real draft, the reviewer is weaker and noisier.** Opus finds about half of what release 2's whole round 1 found (three reviewers and five personas), and two of three runs reach the bar; but about half its Flaws there are false (17.7 per run). The scorer's largest block of false Flaws (9) is "no undo after an applied import", which the draft rules out on purpose; others argue from rules a later design adopted. Five of the 20 scored issues need knowledge of release 1's files, which the bundle does not hold; without them the bar would be 7.5 of 15, and Opus averages 7.3. Never caught: R6, R7, R8, R11, R12, R13, R19.
*   **Without sources** (pass 1 only, one run per model per document), runs raised fewer Flaws (9–23) and caught 9–11 planted problems on the synthetic documents and 3–6 on the real draft; this was not rerun with the revised method.
*   **Form.** Of about 1,300 Flaw lines over both passes, 4 were left out by the extraction rules (a target that is not an entry, or not four fields); `No flaws.` never occurred.
*   **Cost.** A review costs 80,000–200,000 tokens and 1.5–4.5 minutes, plus a subagent's fixed overhead: $0.36–0.51 on Opus, $0.19–0.28 on Sonnet, $0.02–0.04 on Haiku. Haiku is the slowest and uses the most tokens (long reasoning), but is the cheapest. No 1,000-line idea was measured: the largest was 526 lines.

## The decision rule

The rule ("Phase 0: Prototypes"): a model passes when, on the synthetic documents, at least 80% of planted problems are caught, at most three false Flaws are raised per run and at least 90% of caught Flaws have the right targets; and on the real document at least half the recorded Blockers and Majors are caught. If the persona fails on the session's model after one revision, the lead goes back to Devon with the results and a draft brief of the plugin's own reviewer.

**No model passes.** Opus and Sonnet pass every synthetic test; Opus misses the real-draft test by 0.7 of an issue on average (two runs of three pass), Sonnet by 3. Haiku also fails the false-Flaw limit. So, as the rule says, the results go to Devon, with [`../idea-hostile-reviewer-brief-draft.md`](../idea-hostile-reviewer-brief-draft.md). The default model stays `inherit` (OQ4); were it to be judged on the synthetic tests alone, Sonnet would be the cheapest model that passes.

## Prototype 2: migration

`scripts/migrate_proto.py` builds release 2 idea files with release 2's test helper, computes release 2's own open conflicts (`Idea.open_conflicts`), and applies the release 3 migration rule. **All 11 cases pass**: within one idea; both sides linked in one idea; across two active ideas with one link and with both linked; active and resolved, link on the resolved side; two resolved ideas (not migrated); active and abandoned (not migrated); a side no longer standing (not migrated); a side moved, followed forward; two pairs in one idea; both linked where file order differs from identifier order. Every conflict release 2 counts becomes exactly one Flaw, in the idea the rule names, and the output is the same when the ideas are read in another order. Two points the spec should state, found while writing it: a migrated Flaw's targets are the entries followed forward (`I-5`, not the moved `O-1` the link names), and when both sides carry a link, "first" is the side earlier in the file.

## What the spec should change

1.  "The idea standard", "Hostile review": the method and type rule of pass 2 (as in `standard-draft.md`).
2.  "Migrating release 2's contradictions", "The Flaw": the two points of Prototype 2.
3.  NFR "Cost of a hostile review": the figures above; no 1,000-line idea measured.
4.  Whatever Devon decides on the reviewer (below).

## Rerun with the plugin's own persona (OQ11), rounds 1 to 3b

Devon decided on 2026-12-17 that the plugin ships its own hostile reviewer persona (OQ11) and asked that it be iterated until it clearly beats the EGM design critic. Each round is the persona file in its folder (`pass3/persona.md`, `pass4/persona.md`, `pass5/persona.md`; round 3b is `persona.md`), run by `scripts/run_hostile.py` with `REVIEWER=plugin`: the persona alone, with the idea standard for the format. Scoring is as above; every scorer was told to give a claim judged in an earlier round the same verdict, and did.

**A second real document, held out.** Tuning on the release 2 draft that pass 2 failed on risks fitting the persona to that one draft. So a second real document was added before round 1 and never used to tune: release 3's own first draft (`documents/hostile-draft.md`, commit `798f612`, 704 lines), imported for review (`ideas/hostile-draft/`, 616 lines, 113 entries), with a key of the Blockers and Majors its EGM stages 5–7 recorded (`keys/hostile-draft.key.md`: 33 rows, 27 reviewable, bar 14; five need release 2's files). Every change from round to round was taken from the scorers' findings on the three tuning documents only. The held-out draft was also run with the EGM design critic as a baseline (`runs/hostile-draft.*`).

**What each round changed.**

*   **Round 1** (`pass3/`): the persona of the draft brief: three rules (a stated choice is not a Flaw; options are not decisions; cite only the bundle), the five passes, plus a pass that walks every journey through the commands the idea defines, and gap questions on guards, history and versions.
*   **Round 2** (`pass4/`): from round 1's false Flaws and misses on the tuning set: thresholds, defaults and properties stated on purpose are choices; the idea's import bookkeeping is not a Flaw; the unsupported pass lists claims of fact (measured figures, attributions, guarantees) and leaves out targets and the problem's framing; gap questions on bypassed gates, order and timing, and ownership; a final check that drops a Flaw with no concrete wrong outcome.
*   **Round 3** (`pass5/`, **void**): asked the reviewer to write "working notes" of every candidate before filtering. The model's safeguards stopped 22 of 36 runs as a request for its internal reasoning. A persona must not ask for that; see `pass5/VOID.md`.
*   **Round 3b** (`pass6/`, the current `persona.md`): round 3 without the working notes: cover the idea section by section and the source document too, and keep every Flaw that names a concrete problem however small.

**Results, Opus** (averages of three runs; false = false Flaws per run):

| Reviewer | Synthetic: caught | Synthetic: false | Release 2 draft: caught (10 needed) | Release 2 draft: false | Held out, release 3 draft: caught (14 needed) | Held out: false |
|---|---|---|---|---|---|---|
| EGM design critic (pass 2) | 96.7% | 1.5 | 9.3 | 17.7 | 10.3 | 16.7 |
| Round 1 | 92.2% | 3.0 | 11.7 | 10.3 | 10.0 | 15.7 |
| Round 2 | 97.8% | 0.7 | **12.7** | **3.7** | 8.3 | 9.7 |
| Round 3b | **98.9%** | 1.3 | 11.7 | 6.3 | 9.3 | 10.7 |

**Sonnet and Haiku.**

| Reviewer | Model | Synthetic: caught | Synthetic: false | Release 2 draft: caught | false | Held out: caught | false |
|---|---|---|---|---|---|---|---|
| EGM design critic | Sonnet | 96.7% | 2.2 | 7.0 | 8.7 | 10.0 | 9.0 |
| Round 3b | Sonnet | 95.6% | 2.3 | 9.3 | 1.7 | 8.0 | 5.0 |
| EGM design critic | Haiku | 92.2% | 3.5 | 6.0 | 10.0 | 6.0 | 7.7 |
| Round 3b | Haiku | 95.6% | 3.0 | 6.7 | 3.3 | 4.7 | 3.7 |

Per-run tables are in each folder's `stats.md`; the scorers' judgment calls are in the classification files' reasons.

**What the rounds show.**

*   **On the three tuning documents the persona clearly beats the critic.** Round 3b on Opus passes every part of the decision rule there (98.9% planted, 1.3 false per run, 97.7% targets right, 11.7 of the release 2 draft's 20, all three runs at 11 or 12), and raises a third of the critic's false Flaws on the release 2 draft.
*   **On the held-out draft it does not.** Every reviewer, the critic included, catches 8 to 10 of its 27 recorded problems; the persona catches about one fewer than the critic (9.3 against 10.3, runs 9, 10, 9 against 8, 12, 11) with about 40% fewer false Flaws (10.7 against 16.7). No round moved the held-out catches beyond that band: what the rounds changed is mainly how many false Flaws come with them. That is the plateau.
*   **The held-out bar is not met by any reviewer.** Its key is the union of six EGM reviewers' Blockers and Majors, five of them needing release 2's files. Combining two independent Opus runs of a review reaches 10–12 (round 2) and 13–16 (the critic), with twice the false Flaws.
*   **Sonnet** with round 3b raises very few false Flaws (1.7 and 5.0 on the real drafts) but catches less than Opus. **Haiku** does not pass.
*   **Cost** did not change with the persona: Opus about $0.63 a review, 3 minutes, 150,000 tokens, averaged over the four documents; Sonnet $0.28; Haiku $0.04, and slowest.
*   **A persona must not ask for the reviewer's reasoning** (round 3): it is refused by the model's safeguards.

**Decision rule.** Strictly, no reviewer passes, because no reviewer reaches 14 on the held-out draft. Round 3b on Opus passes every other part, and beats the critic on every measure but held-out catches, where it is about one lower and within the runs' spread.

**Decided (Devon, 2026-12-17, the design's OQ12).** Round 3b ships as the plugin's persona; the held-out draft is judged against the critic's baseline on the same draft (at least its catches minus one, with fewer false Flaws), which round 3b meets; one reviewer per review, with two merged reviewers a later roadmap item. A fourth round (two reviewers splitting the passes) was started and stopped unscored when this was decided.
