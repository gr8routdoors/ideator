# Consolidated review: idea-plugin.md (EGM round 2, full grammar)

*   **Document:** `docs/designs/idea-plugin.md`
*   **Stages:** 5 (zoom-out and catalyst), 6 (comprehension), 7 (design, structural and style critics), 8 (intermediate zoom-out on the fixes), 9 (implementation readiness, codebase details and style)
*   **Reports:** `zoom_out_report.md`, `comprehension_report.md`, `critic_report.md`, `implementation_readiness_report.md`, `intermediate_zoom_out_report.md`
*   **Fix commits:** a8bab92 (stages 5–7 and 9), then the stage-8 fixes in the commit that adds this report

## Outcome

Every Blocker is resolved. Stage 8 confirmed that every earlier Major was resolved except one (readiness M3, phase dependencies). That Major and stage 8's five new Majors are fixed in the final commit. Stage 8 found no Blocker, so no re-audit was run.

## Blockers

| # | Source | Finding | Resolution |
|---|---|---|---|
| B1 | Critic | `idea check` listed fewer checks than the grammar's invariants | `idea check` reports every invariant of G§11, plus the plugin's own checks |
| B2 | Readiness | The `record` algorithm was unspecified | It follows G§10's eight steps; `apply.py`; a byte-exact test of the grammar's worked example |

## Majors (resolved)

| Source | Finding | Resolution |
|---|---|---|
| Critic M1, comprehension 1 | Directive list partial | The spec cites G§10; the skill covers every directive |
| Critic M2 | Skill silent on R/O/RK, meets/fails, contradicts, confirm | Skill bullet on each kind |
| Critic M3 | Person-owned decisions not guarded | The skill asks before `confirm`, `accepted` and any priority |
| Critic M4 | Resolve listings stated three ways | Goals and the skill show open questions, open risks and failing musts before closing |
| Critic M5 | The result omitted reopened questions | `record` returns `reopened`, `readded` and `progress` |
| Critic M6 | Fresh-reader check omitted grammar judgments | It now checks the judgments of G§12 |
| Critic M7 | Risks table predated the grammar | Rows for refused reports, reopen cascades, unasked decisions and a dropped prefix |
| Structural | Partial restatements; no per-component ownership | Cites G§n; "Who implements each part of the grammar" table |
| Style, zoom-out | "close" and "link" each named two things | "Close a risk" always qualified; the `link` subcommand renamed `resolves-into` |
| Zoom-out 1, comprehension 5 | The next writer call accepted outside edits silently | Writers refuse a file changed outside the writer; new `adopt` command (Alternative O) |
| Zoom-out 2, comprehension 9 | Defaults for `--dir` and `--state` could split state | No defaults; exit 2 with a hint |
| Comprehension 3, 4, 7, 10, 11 | `resolves_into` undefined; header fields scattered; template stale; fresh-reader trigger; index merge repair | Terms section; field list citing G§7; body-only template; check offered before closing; index stable fields, rebuilt by the next writer call |
| Readiness M1–M9, codebase M1–M2 | Rule tables, notes model, phase split, JSON shapes, merge counting, multiple answers, link targets, template, test infrastructure | `grammar.py`, a `document.py` model with tail and notes, `clock.py`, `tests/helpers.py`, fixtures, JSON result examples, `check_idea` in Phase 2, `state.py` in Phase 2, step 14 split by grammar part |
| Stage 8 M1 | `adopt` could never succeed | It checks only the invariants of G§11, then records the digest and rebuilds the index |
| Stage 8 M2 | Phase 2 depended on Phase 3's `check.py` | `check_idea` is created in Phase 2 (step 10a) |
| Stage 8 M3 | The grammar's example contradicted the reopen rule | Fixed in the grammar: entries are in number order |
| Stage 8 M4 | Subagent reports contradicted one report per turn | Subagents return findings to the main agent; one report per turn |
| Stage 8 M5 | G§4 link rules untested | G§3 and G§4 are in the coverage requirement; one test line per link |

## Declined or deferred

*   **One budget setting instead of four places (zoom-out 6).** Kept: the setting, `--default-budget`, per-idea `--budget` and the `budget` subcommand. They cost little, and the grammar fixes the header field.
*   **Lock in the plugin data folder (zoom-out 9).** Kept in the ideas folder, so that two users sharing a checkout share the lock.

## Open Nits

The ten remaining stage-8 Nits are in `intermediate_zoom_out_report.md`. Among them: `digests.json` has no lock; an idea number can be reused after a file is deleted by hand; a few inconsistencies in the JSON results; `fork --repair` is exposed as a user command; and Resolution lines cannot name a cross-idea failing must.
