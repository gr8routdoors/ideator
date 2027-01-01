# Consolidated review: `idea-undo-and-reviewers.md` (release 4)

Date: 2026-12-19. Three reviews of the first draft, run in parallel:

*   [`design_critic_and_zoom_out_report.md`](design_critic_and_zoom_out_report.md): EGM's design critic, then zoom-out (17 findings).
*   [`implementation_readiness_and_codebase_report.md`](implementation_readiness_and_codebase_report.md): EGM's implementation readiness, then codebase details (14 findings).
*   [`hostile_report.md`](hostile_report.md): the plugin's round 4d hostile reviewer, applied to the spec (17 Flaws).

48 findings in all, many the same problem seen twice. Every one was fixed in the spec, or answered below. The first draft was not committed on its own; the spec as committed has the fixes applied.

## Fixed: the larger changes

| Problem (reports) | Fix in the spec |
|---|---|
| The core/hostile/check part markers cannot be cut from round 4d's text: its opening, Stance and first rule are hostile-only, and the passages a check needs sit between hostile-only passes (DC 9, IR 1, H 1, ZO 13) | Two persona files: `hostile-reviewer.md` stays round 4d byte for byte (a test keeps it equal to `rounds/r4d.md`), and a new `check-reviewer.md` restates for checks what round 4d keeps (Stance, the rules that apply, the fresh reader's and comparison passes, pass 9's drop rules, the not-Flaws list, "already recorded"). Alternative G records the rejected markers |
| The check reviewer drops the passes that made round 4d catch more (H 3) | Said plainly: it cannot assume round 4d's catch rate; it keeps what cut false Flaws; Phase 0 measures, with a full-check variant that adds round 4d's Goals pass; a new risk row |
| Blockers were permanent: links, answers, `reopened` notes and History are never removed, so CUJ 19's ways forward could not clear them (DC 1, H 2) | Only standing citations block (live, not discarded); earlier answers, `reopened` notes and History never block; a later answer or fix by an imported entry reopens, as for any answer that stops standing; every blocker carries a `clear`; later work in other ideas never blocks and becomes warnings, as an ordinary take-down already behaves (OQ2 rewritten, "Other ideas", CUJ 19 rewritten) |
| Later lines on imported entries were lost without notice, and rule 1 contradicted its example (DC 2) | Rule 1 now: an entry the undo puts back from `before` must be unchanged; a grown entry keeps later lines; a created entry's later lines go with it and are listed under `dropped`; a later `forked to` blocks |
| Citation list incomplete: `derived`, `reopened`, `forked from`, `happened as`; `invalidated by` mis-named (DC 3, IR 10, H 5) | Rule 3 uses every reference the parser yields; invariants 9 and 12 checked in other ideas the result names |
| An undo could reopen a Flaw past the confirmation gate; the open-Flaw rule is not an invariant (DC 4, H 6) | New blocker 4 |
| The per-entry record missed entries created and changed in the same merge, other ideas' digests, the `index.yml` line; `apply.py` does not return what the record needed (DC 5, IR 4, H 8, ZO 14) | The record keeps the target's text before and after the merge; "What the merge changed" is computed by parsing both. `apply.py` needs no change |
| Counters contradicted the round-trip test, and the reason for keeping `last_progress` was wrong (DC 6, IR 11, H 7, H 13) | Header rule restated (update_count +1 as a write, movements recomputed, progress fields restored when nothing was written since); the round-trip test names exactly which header fields differ; a risk row for `last_progress` |
| Sequential imports, open staging files, running checks (DC 7) | "Imports merged one after another" and "Open staging files"; late check results on withdrawn entries recorded as withdrawn |
| Revision underspecified: number reuse broke G§6 and G§10, blocker 5 refused its own merge, the check baseline, the reviewer seeing merged twins, new-idea imports, undo after revision could reuse numbers (DC 8, IR 2, IR 3, H 12, ZO 15) | Number reuse dropped (Alternative H); the revision base is read by every staging command and bundle builder; the revision's record keeps the original `before` and `allocated_earlier`; check record starts with every item uncovered; revising a new-idea import refused; "changes nothing" claim corrected |
| Findings resolved with no entry become `dismissed` and are shown to reviewers (IR 5) | New finding status `withdrawn` |
| The bar: three different readings, release 3's misquoted, saturated test set, held-out set seen by round 4d's author, different agent types, valid extras ignored (DC 10, H 4, H 10) | One bar, quoted from Devon: catches at least EGM's, fewer false findings, recorded problems no more often; both personas through the same agent; valid extras counted and reported; new sets written by a session that has not seen the check persona; held-out on a fresh idea; two full bundles per set |
| Cost target had no arithmetic and likely needs a smaller standard (DC 11, IR 8) | Rough count given; the standard's extract (`check-standard.md`, by heading) is the plan, measured against the whole standard |
| EGM-removal list incomplete and two claims false (IR 6, DC 12) | Table rewritten with line numbers: `persona` parameters, `_check_line`, `test_gates.py`, `test_hostile.py`, `SKILL.md:244, 251, 258, 406`, "Mode: REVIEW"; the false rows on `idea-standard.md` and the skill's EGM install note removed |
| Plugin agents: what Phase 0 must confirm (IR 7) | `model: inherit` in frontmatter, no `agents` key in `plugin.json`, precedence of the call's model, background reads, the fallback's error |
| No scorer for check findings (IR 9) | Phase 0 step 3 |
| Round 4d not re-measured on the new agent (H 11) | Phase 0 step 6 and the NFR |
| Crash order (DC 12) | "Order of writes" for merge and undo |

## Fixed: small corrections

The Status line's missing report link; CUJ 18's item count and its result example (H 17); "about $0.65" called an estimate (H 15); hostile OQ11 cited for no more than it shows (H 16); "Phase 5" for the hostile agent's cost corrected to Phase 6; `revises` is an optional key after `review` and the Withdrawn line's place in Effects is given (IR 14); `idea imports` renamed `idea merged`, apart from `idea status`'s `imports` (IR 14); `--forget` refuses while a revision is staged; `_next_import` counts merge records (IR 12); `reviewer.json`'s entry shape given (IR 13); source copies are copied, not moved, into a revision, so `discard` keeps the record's (H 14); a new-idea undo is blocked by entries written after the merge (DC 12); CUJs added for undoing a new-idea import (CUJ 21) and covered for sequential imports in Phase 3's tests; Part B no longer waits on Phase 0 (ZO 17).

## Answered, not changed

*   **The `general-purpose` fallback may not be needed** (ZO 16). Kept as a guard; Phase 0 decides whether it is tested end to end.
*   **Several stops have no clear but keeping the import** (a later line on an entry the undo puts back; a later `forked to`). By design: the grammar removes no line, and OQ2 offers no partial undo. The risk row says so.
