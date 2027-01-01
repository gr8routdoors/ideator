# Consolidated EGM review: idea release 3 (hostile reviews and Flaws)

*   **Document:** [`../idea-hostile-review.md`](../idea-hostile-review.md), with its brief [`../idea-hostile-review-brief.md`](../idea-hostile-review-brief.md)
*   **Mode:** uninterrupted, as for release 2: every stage ran to its end, and the lead resolved each Blocker and Major. Decisions only Devon can make became open questions (OQ1–OQ8), each with a recommendation.
*   **Branch:** `claude/busy-fermi-rw1277`, made from release 2's branch `claude/vigilant-davinci-7eedzn` at `0b9fead`. No spec or roadmap edit was made on release 2's branch.

## Stages and reports

| Stage | Reviewer | Report | Blockers | Majors |
|---|---|---|---|---|
| 5 | Zoom-out | [`zoom_out_report.md`](zoom_out_report.md) | 0 | 3 |
| 5 | Inventive catalyst | [`inventive_catalyst_report.md`](inventive_catalyst_report.md) | 1 | 7 |
| 6 | Comprehension | [`comprehension_report.md`](comprehension_report.md) | 0 | 4 |
| 7 | Design critic | [`design_critic_report.md`](design_critic_report.md) | 1 | 9 |
| 7 | Structural | [`structural_report.md`](structural_report.md) | 0 | 3 |
| 7 | Style | [`style_report.md`](style_report.md) | 0 | 9 |
| 8 | Intermediate zoom-out | [`intermediate_zoom_out_report.md`](intermediate_zoom_out_report.md) | 0 | 2 |
| 9 | Implementation readiness | [`implementation_readiness_report.md`](implementation_readiness_report.md) | 2 | 11 |
| 9 | Codebase details | [`codebase_details_report.md`](codebase_details_report.md) | 1 | 9 |
| 9 | Style | [`style_report_stage9.md`](style_report_stage9.md) | 0 | 9 |

Stages 5–7 resolutions: [`stage_5_7_resolution.md`](stage_5_7_resolution.md). Stages 8–9 are resolved below. Many issues were raised by more than one reviewer; they are listed once.

## Outcome

Every Blocker and Major has been resolved in the spec. Building waits on three things: release 2 merged to trunk, Devon's decisions on OQ1–OQ8, and Phase 0. Per the Verification Plan, the sections a decision changes are reviewed again.

## Stages 8–9: Blockers

| Issue | Resolution |
|---|---|
| IR B1: what a `fixed by` directive names is undefined, and contradicts G§10 | E is followed through earlier moves of the same report, like every identifier; the note stores E as it is after the report. Kind (b) is when E, followed forward, ends where a target does. The kind is computed, not stored |
| IR B2 / CB B1: migration nested in `writing()` would deadlock; outside changes and unparseable files would brick the folder | Migration runs inside the caller's `writing()` session (`migrate.py`, never opening its own). It skips files changed outside the writer, and files that do not parse, listing them under `not_migrated`; `adopt` migrates them. It writes the files, the index, digests and `counts.json` before the command's own work starts. The list of writing commands is given |

## Stages 8–9: Majors

| Issue | Resolution |
|---|---|
| Zoom-out M1 / Style M1: CUJ 14 resolved with FL-8 open | CUJ 14 restructured: FL-8 is fixed before resolving; the sample refusal names it; D numbers corrected |
| Zoom-out M2: re-importing a revised document closed no Flaw | New matching row "settles an open Flaw"; CUJ 14 step 4; the Overview says the idea is the record of the review |
| Style M2 / IR minor 14: "already confirmed" had two meanings | "Entries that are already conclusions": a `confirm` of one is gated; an imported conclusion has nothing pending |
| Style M3 / IR M2: kind (b) through an archived idea | Removed from (b). A target in an archived idea makes the Flaw neither gate nor count; it counts again on restore. (b) always stands |
| Style M4: matching row 3 applied outside `--for-review` | That condition was removed |
| Style M5: five sets of Flaws suppressing reports | One term, **recorded**, in Terms (open, accepted or rejected), used everywhere |
| Style M6: "not yet migrated" counts | Every release 2 file counts; the session-start format is the same in both places |
| Style M7 / IR M8: target counts and links on Flaws | Counts per type, enforced; a Flaw carries only `targets`; no link points to a Flaw; contradiction-target refusals defined |
| Style M8: the repeats goal overclaimed | Reworded as "Fewer repeats"; gaps without targets compared by headline; pruned Flaws shown to the reviewer |
| Style M9 / IR M3, M4 / CB M5: phasing broke the suite | Phase 1 only adds tests, and `contradicts` stays writable until step 5. The alias is kept until step 12. The Phase 2 exit test uses only the CUJ steps that need no staging |
| IR M1 / CB M3: pruned Flaws mixed with pruned questions; re-add holes | Question re-add, `pruned-answer-gone` and take-down answers read only question rows. Kind (b) is never re-added. Taken-down fixes are re-added at the next report. The reviewer is carried forward |
| IR M5: migration not deterministic | Order, numbering, target order, headline and body specified |
| IR M6 / CB M4: new ideas would start unmigrated | `templates/idea.md` and the constructors changed in step 7 |
| IR M7 / CB M6: test changes under-listed | Full list. `make_idea` builds migrated files by default after step 7. `tests/perf.py` gains the NFR cases |
| IR M9 / CB M8: `counts.json` had only a number | It gains `flaws` (identifiers and types) and `migrated` |
| IR M10: release 2 staging files with `contradicts` | Refused at merge and at their next staging command, naming the item; the agent restages a contradiction Flaw |
| IR M11: `move O-2 → CN` breaks invariant 10 | CUJ 14 and OQ8 add `confirm O-2` |
| CB M1: prefix patterns outside `grammar.py` | Listed in step 3, built from `grammar.py` |
| CB M2: strict staging header parsing | `frontmatter.py` in step 3: `last_used` with or without `FL`, and optional `for_review` and `review` keys |
| CB M7: `bin/idea` and result fields | `bin/idea` named in steps 6, 7 and 12. `store.record`, `prune`, `resolve` and `staging.merge` copy the new fields. The receipt gains `flaws` and `open_flaws` |
| CB M9: skill and standard still write `contradicts` | Step 14 lists every passage to rewrite, including a fourth changed matching row (a conflict with an entry of a resolved idea) |

## Stages 8–9: Minors

Applied:

*   the migration-on-branches risk restated; a risk row for OQ7 and one for skipped migrations;
*   the end state of `--for-review`;
*   names, not signatures, are binding;
*   the format of `fixable` and the moves that trigger it;
*   the arguments and empty result of `idea migrate`;
*   kind-aware `state` parsing;
*   EBNF additions (`reviewer`, `empty`, targets as cited);
*   targets superseded in an earlier report followed by the gate;
*   flag combinations of `--hostile`;
*   `--critic` preserved;
*   the edge cases of the hostile bundle;
*   repair of bad reviewer headlines;
*   the approver in staged `flaw` directives, and `line=` on refusals;
*   `last_used` defaults;
*   `prune --entries` syntax;
*   the file list (build notes, Phase 0 layout, root README, `tests/perf.py`);
*   pairs between two resolved ideas, not migrated and listed as information;
*   Phase 0 judges each model on its own and adds Haiku;
*   "the lead", "closing" and "reviewer" defined;
*   loose wording fixed.

Left to the build notes: the remaining code-level details the codebase report lists (helper reuse, exact regex names), which step 3 and the lead's pre-Phase-1 re-check cover.
