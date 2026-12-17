# Stages 5–7: how each Blocker and Major was resolved

Reports: [`zoom_out_report.md`](zoom_out_report.md), [`inventive_catalyst_report.md`](inventive_catalyst_report.md) (stage 5); [`comprehension_report.md`](comprehension_report.md) (stage 6); [`design_critic_report.md`](design_critic_report.md), [`structural_report.md`](structural_report.md), [`style_report.md`](style_report.md) (stage 7). Applied to [`../idea-hostile-review.md`](../idea-hostile-review.md) in one revision.

## Blockers

| Issue | Resolution |
|---|---|
| Catalyst B1 / Zoom-out M1: imported decisions arrive already confirmed (import OQ1), so the confirm gate rarely fires in the release's main flow | New **OQ8** (recommended yes): `stage --new --for-review` stages a document's decisions as options; the writer refuses staged conclusions, `confirm` and moves to `CN`. "Gates" now says plainly that a Flaw on an already-confirmed conclusion holds back only resolving, with an `idea check` warning. CUJ 13 step 1 imports for review; CUJ 14 step 3 shows choosing an option refused by an open Flaw |
| Design critic F-1: a fix carried no person or reason, and any entry could be named | `flaw FL-n → fixed by E · person · reason`, stored as `*fixed by:* date · E · person · reason`. Kind (a) now requires E to be new or moved in the same report; an unchanged target is never a fix. A staged fix takes the approver's name at merge |

## Majors

| Issue | Resolution |
|---|---|
| Comprehension M1: CUJ 15 undid a fix in an idea CUJ 14 had resolved | CUJ 15 placed before resolving (CUJ 14 step 5); pruning moved before resolving |
| Comprehension M2 / Critic F-5: fixing an accepted Flaw was undefined | Only open Flaws can be fixed; `→ open` first, allowed earlier in the same report |
| Comprehension M3: which flaw directives may be staged | All four forms, on staged Flaws or Flaws of the target idea |
| Comprehension M4: Phase 1 exit test contradicted caller renames | Phase 1 only parses and renders (alias kept); renames and test rewrites in Phase 2, step 6 |
| Zoom-out M2 / Catalyst M4 / Critic F-10, F-11: per-idea migration left mixed states and duplicate pairs | Store-wide migration on the first write of any command, saved even if the command is then refused; pairs deduplicated as unordered pairs; one placement rule; `idea migrate`; legacy-conflict gate rule and "Conflicts migrated" Effects line removed (OQ5 restated) |
| Zoom-out M3 / Critic F-4, F-16, F-18: merging and superseding Flaws, cross-idea targets | Flaws cannot be merged or superseded (reject and raise again); only contradictions may target another idea; a hostile review targets only the reviewed idea |
| Style M1–M9: wording conflicts (reopen vs re-add, "fixed", "target", terms, refusal messages) | Applied throughout: Overview restates reopen-each-time and re-add-once; "confirmed as a conclusion"; "target idea" always; "hostile reviewer" and "check reviewer" in Terms; refusals name only the closings each type allows |
| Structural M1: CUJ numbering at merge was unstated and wrong | "Numbering at merge" added; CUJ 13 renumbered (rejected-at-staging Flaws take a number) |
| Structural M2: Alternatives not in Pros/Cons/Reason form; missing alternatives | All alternatives rewritten; G (review outside staging) and H (no new provenance) added |
| Structural M3 / Critic F-21: missing risks | Rows for review cost and context, migration across branches, cross-idea blocking, conclusions confirmed before their Flaw |
| Catalyst M1: fixes easy to forget after a take-down | Writer's result lists `fixable` contradictions; the skill offers the fix in the same report |
| Catalyst M2: a demoted target re-promoted silently kept its fix | A fix that is a moved target stands only while it is not a conclusion; re-promotion reopens the Flaw and the gate refuses |
| Catalyst M3: OQ1's consequence unclear | OQ1 states what stays blocked and what is newly allowed |
| Catalyst M5: reviewer raised source-dependent Flaws without the source | The bundle lists documents as given or not given; the standard forbids `unsupported`/`error` against a document not given |
| Catalyst M6: repeats dropped silently | Likely repeats (same type, a common target) are shown beside the earlier record |
| Catalyst M7: Phase 0 tuned only to planted problems | Phase 0 adds the first draft of `idea-import.md` scored against its recorded EGM review |
| Critic F-2: quick checks would re-report recorded problems | Quick bundles show Flaws on the changed entries; standard says not to report them |
| Critic F-3: a hostile staging file became uncovered when its target changed | A staging file of Flaws only is always covered |
| Critic F-6: invariant 14 after a take-down from another idea | A warning, as invariant 8 for questions |
| Critic F-7: targets in archived ideas | Count as not standing for fix (b) and for gates |
| Critic F-8: kill-and-restate loophole around the gate | Gate follows set-aside notes written in the same report |
| Critic F-9: findings kept as Flaws and import OQ14 | New **OQ7** (recommended: narrow) |

## Minors

Applied as listed in the reports, including: reviewer in the pruned note and re-added body; EBNF for pruned and rejected notes; targets through a pruned row are gone; take-down with an open contradiction; "No flaws." discards the staging file; one hostile staging file per target idea; standard overrides the persona's output format; migration sets `updated` only; counts refreshed for ideas targets point into; staging grammar completeness (`FL` after `RK`, `flaw` in G§13, `last_used`); rejected Flaws in the full bundle; unfit findings not kept as Flaws; "consistent" restated; the hostile-brief fallback dropped (refused without the persona); line numbers dropped from the plan; the comprehension terms defined; "Who implements each part"; "Phase 0 results" and "Phase 5 results" placeholders; Future Improvements tracked on the roadmap; roadmap Backlog items reworded and added; "Sources with their own identifiers" moved to release 4 as Devon asked.
