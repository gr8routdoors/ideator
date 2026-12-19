# A sharper hostile reviewer, from EGM's definitions (release 4 prep)

Status: measured, 2026-12-18. Shipped: Devon chose round 4d to replace round 3b on 2026-12-19, and `plugins/idea/standards/hostile-reviewer.md` is now round 4d (branch `claude/sharper-critic-r4`, not yet on trunk).

## The ask

Devon (2026-12-18): keep the reviewer hostile; the bar is equal to or better than EGM; no two-run setup, "defining a better critic is the key", using EGM's definitions (vendored at `.claude/skills/egm/`). The bar used here is stricter than release 3's: on the same drafts, **at least as many catches as EGM's design critic, with fewer false Flaws**, one reviewer per run.

## Result

Round 4d (`rounds/r4d.md`) meets the bar on every document, the held-out draft included.

| Draft (role) | Reviewer | Runs | Caught per run | False per run |
|---|---|---|---|---|
| hostile-draft (held out, 27 rows) | EGM critic | 3 | 7.3 (8, 8, 6) | 15.0 (19, 14, 12) |
| | round 3b (shipped) | 3 | 9.7 (10, 9, 10) | 10.7 (10, 14, 8) |
| | **round 4d** | 3 | **12.0** (13, 11, 12) | **6.0** (8, 8, 2) |
| import-draft (tuning, 20 rows) | EGM critic | 3 | 10.3 (11, 9, 11) | 13.3 (16, 12, 12) |
| | round 4a | 3 | 13.7 | 8.3 |
| | round 4b | 3 | 12.7 | 5.7 |
| | round 4c | 3 | 11.7 | 2.0 |
| | **round 4d** | 3 | **14.7** (15, 14, 15) | **2.7** (2, 2, 4) |
| notify, ledger (synthetic, 15 planted each) | round 4d | 1 each | 15 and 14 | 1 and 0 |

On the held-out draft every round 4d run catches more than the best critic run (11 or more against 8) and has fewer false Flaws than the best critic run (8 or fewer against 12). Earlier release 3 measurements of the critic on the same draft, by the older `claude -p` method, were 10.3 caught and 16.7 false; round 4d beats those too.

No reviewer reaches release 3's original fixed bar on the held-out draft (14 of 27); that bar was replaced by the relative one (OQ12) and is not the bar of this task.

Synthetic drafts, all rounds (1 or 2 runs each): 14 or 15 of 15 caught, 0 to 3 false. Round 3b on notify, same method: 15 caught, 2 false.

## What was taken from EGM, and why

EGM's design critic on its own is thin (a senior engineer stress-testing assumptions); its strength is its other reviewers, each with one question. Round 4 keeps round 3b's stance, three rules and output, and adds, with attribution in the persona (Apache-2.0):

*   **Several reviewers in turn, in one run** (EGM's panel, without a second run): a fresh reader (comprehension: build the picture first, and parts that do not connect are where problems are), an architect (zoom-out), a critic (design critic), an engineer (implementation readiness). Round 3b had one voice.
*   **Goals against the mechanism, as three lists** (zoom-out and inventive catalyst): Goals (does the main journey reach each goal; does an absolute claim like "nothing is written until approved" rest on a mechanism or on judgment), Additions (what need each added file, state or command serves; YAGNI), Accepted costs (would something the idea already has remove a cost it accepts; TRIZ "false compromise", with EGM's own "do not manufacture a compromise").
*   **Walk the phases** (implementation readiness): can each phase be built and tested with only what came before; decisions left to the implementer; exams that could pass while the goal fails.
*   **Alternatives need concrete reasons** (EGM's feature-spec "Alternatives rule"): a choice between weighed options with no stated reason is `unsupported`.
*   **Every Flaw carries a checkable citation** (EGM's synthesizer): a Flaw whose wrong outcome cannot be pointed to in the idea's or source's text is dropped. This, with rule 3's tightening (an outside-the-bundle worry needs a case from the idea's own text), is what cut false Flaws.

What was not taken: EGM's style and structure lenses (wording and template findings are not Flaws here), its severity scale, and its multi-agent synthesis.

## Rounds (all tuned on the release 2 draft and the synthetic drafts only)

*   **4a**: the panel, the passes above, the citation check. More catches, still about 8 false per run (speculative "check this outside rule", presentation details, "no way back" against stated permanence).
*   **4b**: Goals/Additions/Accepted-costs lists; permanence on purpose is a choice; an outside-bundle Flaw needs a case from the idea's text; previews and summaries the agent can explain are not Flaws. False down to 5.7; catches 12.7.
*   **4c**: absolute claims checked against the idea's own risks and open questions; additions the idea calls optional; reread both passages before calling a contradiction; a rejected option's loosely worded cons are not Flaws. False 2.0, but catches 11.7: the last rule also suppressed "alternatives with no reason" (row R19, caught 3 of 3 by 4b, 0 of 3 by 4c).
*   **4d**: 4c with that rule split: a rejection or preference with no reason at all is still `unsupported`; only loose wording of a stated con is not a Flaw. 14.7 caught, 2.7 false. Chosen on the tuning results, then run on the held-out draft once.

Round 3 of release 3 (`../idea-hostile-review-phase0/pass5`) showed that asking the reviewer to write out working notes stops some runs; round 4 asks for the picture but says not to write it out, and no run stopped.

## Method, and what differs from release 3

*   **Runs.** Release 3 ran each review as a `claude -p` session; that CLI is not signed in in this environment, so each run here is an Opus general-purpose subagent allowed only Read and one Write, reading the same bundles (`scripts/prompt.py`). Because the method changed, the critic and round 3b were re-measured the same way rather than compared with release 3's numbers. The critic scored lower here than in release 3 (held-out 7.3 against 10.3 caught); round 4d beats both.
*   **Scoring.** Each batch is collected under neutral ids (`scripts/collect.py`; the map is `runs/blind-map.json`) and scored by a separate Opus agent against release 3's keys, told to follow earlier verdicts on the same claim (`scorer-prompt.md`). The held-out batch mixed all nine runs (critic, 3b, 4d) in one blind batch. A Flaw matching a not-reviewable key row ("form row") counts as neither caught nor false; duplicates count as neither. `scripts/stats.py` gives `runs/stats.json`.
*   **Held-out discipline.** No persona change used the held-out draft's runs or results. In fairness: the author of these rounds had seen the held-out key and release 3's per-row results on it while studying why earlier reviewers missed rows. The changes come from EGM's definitions and the tuning drafts' misses, and the held-out draft was run once, after 4d was chosen.
*   **Spread.** Three runs per reviewer on the two real drafts; one or two on each synthetic draft, which every round nearly saturates.

## Cost

Measured as subagent tokens (which include the subagent's own overhead), round 4d uses about the same as round 3b: 2% more on notify, 5% more on the held-out draft (265,000 against 253,000), and the same as the critic on the release 2 draft. Release 3 measured round 3b at about $0.63 a review on Opus; round 4d is therefore about $0.65 (an estimate from the token ratio, not a billed figure). A held-out review takes about 8 minutes on Opus here, against 5.5 for the critic and 6.5 for round 3b; the persona is longer (about 3,300 words against 1,900).

## Files

*   `rounds/r4a.md` … `rounds/r4d.md`: the personas, each with EGM attribution.
*   `runs/<doc>.<batch>.lines.json`, `.classification.json`: what scorers saw and decided; `runs/<run>.json`: each run's full output, tokens and time; `runs/usage.tsv`.
*   `scripts/`: `prompt.py` (run prompt), `collect.py`, `stats.py`; `scorer-prompt.md`.
*   Inputs: bundles, keys, ideas and documents are release 3's (`../idea-hostile-review-phase0/`); the critic's persona is `.claude/skills/egm/agents/design_critic.md`.

## Next

Round 4d ships: `rounds/r4d.md` is copied over `plugins/idea/standards/hostile-reviewer.md` (the plugin refreshes reviewer copies by digest, so existing projects pick it up at the next review), and `idea-hostile-review.md` (OQ12, step 13b) and the roadmap say so. Rows no reviewer caught on the held-out draft are mostly from EGM's inventive catalyst and style lenses; a further round would start there, on tuning drafts only.
