# Consolidated review: idea-grammar.md (EGM round 2)

*   **Document:** `docs/designs/idea-grammar.md`
*   **Stages run:** 5 (zoom-out and inventive catalyst), 6 (comprehension), 7 (design, structural and style critics), 8 (intermediate zoom-out on the fixes). Stage 9 was run on the companion spec, whose implementation plan carries the grammar.
*   **Reports:** `zoom_out_report.md`, `comprehension_report.md`, `critic_report.md`, `intermediate_zoom_out_report.md`
*   **Fix commits:** 7d9479c (stages 5–7), then the stage-8 fixes in the commit that adds this report

## Outcome

Every Blocker from stages 5–8 is resolved, and so is every Major except one that was declined (below). The open Nits are listed at the end. Since stage 8 found only one Blocker and three Majors, each with a small fix, no re-audit was run.

## Blockers

| # | Source | Finding | Resolution |
|---|---|---|---|
| B1 | Critic | An imported conclusion was allowed by one rule and forbidden by invariant 10 | An imported conclusion must carry `confirmed by` (§3, invariant 10) |
| B2 | Critic | A merge counted as a move, but invariant 6 required every move row to be a legal pair | A merge is not a move and is not counted in `movements` (§5, §7, invariant 6) |
| B3 | Critic | The order in which a report is applied was undefined, and changes the file produced | An 8-step algorithm (§10) |
| B4 | Stage 8 | The example's question order contradicted the reopen rule | Entries in each section are in number order (§9 "Order"); a reopened question goes back to its place |

## Majors (resolved)

| Source | Finding | Resolution |
|---|---|---|
| Comprehension | Placeholders used in prose; citations undefined | Placeholders are replaced everywhere (§10 step 2); "citation" is defined (§4) |
| Comprehension | `answered by` on reopened questions; tail ordering | Tail lines are kept in the order added; invariant 8 uses the last of `answered by` and `reopened` |
| Critic | Free-text delimiters; escaping did not round-trip | Free-text rules and a one-extra-backslash escaping rule (§9) |
| Critic | Preconditions of each change unstated | "Preconditions" paragraph (§5) |
| Critic | Risk state notes of several kinds; "close" and "reopen" overloaded | One `state` note; directives written `risk RK-n → state` (§3, §10) |
| Critic | "Gone" risk targets undefined | Defined in §3 |
| Critic / structural | No Alternatives or Limits; ownership split with the spec unclear | "Choices made in this grammar", "Limits", and "Who owns what" |
| Comprehension | A demoted conclusion kept a statement headline | A move may give a new headline (`as "…"`), kept in History as `(was: …)` |
| Critic | A pruned question was lost when its answer fell | It is re-added, once, as a new question (§5) |
| Stage 8 | The invariant check ran before the header update, so every move would fail invariant 6 | The header is updated in step 7 and checked in step 8 |
| Stage 8 | The re-add trigger was a condition that stays true forever | It fires only when the answer stood before the report and does not after it |
| Stage 8 / zoom-out | Two ways to settle a question (`Q`→`I`/`CN` moves, and *answer*) | Questions are no longer promoted; they are settled only by *answer* (§5) |

## Contested

*   **YAGNI on requirements, options and risks (zoom-out).** Devon decided that the full grammar is in release 1. The finding is recorded and was not acted on.

## Open Nits

*   `kills` next to the `killed` operation, and `supersedes` next to the `superseded` status: the names are related but not identical.
*   `json-date` is not defined in the EBNF, and `IDEA-0001` is allowed.
*   It is only implicit that a forked question can still be answered.
*   The extra invariants critic m9 suggested.
*   The overlap with MADR-style decision records.
*   Six new stage-8 Nits (N5–N10 in `intermediate_zoom_out_report.md`).
