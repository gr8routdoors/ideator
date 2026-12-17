# Key: `hostile-draft.md` (release 3's first design draft, commit `798f612`)

The second real-document fixture of release 3's Phase 0 (`idea-hostile-review.md`, "Phase 0: Prototypes", "Rerun with the plugin's persona"). The document is `documents/hostile-draft.md`, a verbatim copy of `git show 798f612:docs/designs/idea-hostile-review.md` (704 lines). The idea under review is `ideas/hostile-draft/IDEA-001.md` (616 lines, 113 entries), built by `scripts/build_hostile_draft.py`; the bundle is `bundles/hostile-draft-src.md` (the document is over 400 lines, so the bundle gives its path). This key was written before any reviewer run on the document.

## Sources of the key

The EGM stage 5–7 reports in `docs/designs/idea-hostile-review-reviews/` that review the `798f612` draft:

| Report | Stage | Reviewer | Evidence it reviews `798f612` |
|---|---|---|---|
| `zoom_out_report.md` (ZO) | 5 | zoom-out | Target "whole file"; committed in `3fb8882`, the commit that first changed the design after `798f612` and applied these reports (`stage_5_7_resolution.md`). Its findings quote `798f612` (OQ5 lazy migration, `hostile-brief.md`, merge and `supersedes` of Flaws), all removed in `3fb8882` |
| `inventive_catalyst_report.md` (IC) | 5 | inventive catalyst | "draft of 2026-12-16" (the draft's date); committed in `3fb8882` |
| `comprehension_report.md` (CO) | 6 | comprehension | Lines 1–572 and 573–705 of the draft; committed in `3fb8882` |
| `design_critic_report.md` (DC) | 7 | design critic | Lines 1–572; its line numbers match `798f612` (for example "Fixing a Flaw (lines 263–274)"); committed in `3fb8882` |
| `structural_report.md` (ST) | 7 | structural | Lines 1–572; committed in `3fb8882` |
| `style_report.md` (SF) | 7 | style | Lines 1–572; line numbers match `798f612`; committed in `3fb8882` |

Not used, because they review later versions: `intermediate_zoom_out_report.md` (stage 8), `codebase_details_report.md`, `implementation_readiness_report.md`, `style_report_stage9.md` (stage 9), `consolidated_review_report.md` (a summary). `stage_5_7_resolution.md` was read only to see how the reviewers' findings were grouped; the rows below are this key's own.

The six reports record **36 Blockers and Majors** (2 Blockers, 34 Majors): ZO 3, IC 1 + 7, CO 4, DC 1 + 8, ST 3, SF 9. Nits and Minors are not in the key (Minors that repeat a Major are named in its row only as support). Deduplicated (one issue raised by several reviewers is one row; a finding that raises several issues is a source of several rows), they are **33 issues: 2 Blockers and 31 Majors**.

## Reviewable from content

A row is **reviewable** when it is a problem with the design's claims that one of the five Flaw types records (`idea-hostile-review.md`, "The Flaw types"). A row about document form, structure, style or process (the house template, an undefined or overloaded term, unclear wording) is not: no Flaw can record it. **Only reviewable rows are scored: 27 of 33.**

| Type | Rows | Count |
|---|---|---|
| `gap` | R1, R2, R3, R4, R6, R7, R9, R11, R16, R17, R19, R20, R21, R24 | 14 |
| `contradiction` | R12, R13, R14 | 3 |
| `inconsistency` | R8, R15, R22, R25, R26, R27 | 6 |
| `error` | R18 | 1 |
| `unsupported` | R5, R10, R23 | 3 |
| not reviewable (form) | R28–R33 | 6 |

Where a second type is defensible, it is given as "also"; a Flaw of either type counts as typed right. **Entries** are the identifiers in `ideas/hostile-draft/IDEA-001.md` the issue concerns; for a `contradiction`, the two sides come first. **Needs** says what a reviewer has to read beyond the idea and the document: five rows need knowledge of release 2 (its design `idea-import.md` or the grammar); five more lean on it, or on the repository, for part of the issue but show without it.

## Issues

| # | Sev. | Source | Issue | Reviewable | Type | Entries | Needs |
|---|---|---|---|---|---|---|---|
| R1 | Blocker | IC-B1; ZO-M1 | For the release's main use the confirm gate rarely fires: a document imported first (CUJ 13) arrives with its decisions already confirmed conclusions, so a Flaw on one holds back only resolving (and an `idea check` warning); CUJ 14 step 3's refused "Confirm CN-2" re-confirms a conclusion already confirmed, and hides it. The Goal and the Problem ("approved anyway") are met only at `resolve` | yes | `gap` (also `unsupported` for R-4's claim) | R-4, O-33 (also R-19, R-20, O-20, I-4) | release 2: an imported conclusion is confirmed at merge (import OQ1, invariant 10) |
| R2 | Blocker | DC-F1 | A fix takes no person and no reason, and case (a) accepts any standing entry, even one older than the Flaw, unrelated, or the targeted entry itself; it can clear the gate in the same report that confirms. Fixing is then a cheaper way to close a Flaw than accepting, recorded nowhere, which is the Problem's "nothing records how a comment was resolved"; that every fix is the person's decision is a skill rule only | yes | `gap` (also `contradiction` with R-5, I-3) | O-29, O-23 (also O-33, R-5, R-11, I-3, O-53) | — |
| R3 | Major | IC-M1 | Release 2 settled a conflict when one side stopped standing; release 3 needs a separate `fixed by` directive, so a contradiction whose side is taken down without one stays open, targets a gone entry and blocks `resolve` | yes | `gap` | O-29, O-23 (also R-20, R-22, I-5) | — |
| R4 | Major | IC-M2 | The demotion limit: an `unsupported` conclusion fixed by demoting it can be re-promoted with no evidence and the gate does not notice, though the writer could see that the fix is the target itself; it is deferred to the next review as if it needed judgment | yes | `gap` (also `unsupported` for "are what notice it") | O-31, RK-5 (also O-30) | — |
| R5 | Major | IC-M3 | OQ1 says only "a conclusion unrelated to the contradiction can be confirmed", but the narrow rule also lets through a new conclusion that `rests on` one side of an open contradiction, the case Devon reaffirmed against; Devon would decide on an understated description | yes | `unsupported` (also `gap`) | O-1, RK-2 (also R-13, I-7) | — |
| R6 | Major | ZO-M2; IC-M4 | Migrating one idea at a time, on its first write, keeps a half-migrated store indefinitely, and with it a second "legacy conflict" regime in gates, status, staging Effects, `idea check` and order-dependent tests; a store-wide migration on the first write would remove it and is not weighed, though a team upgrades together anyway | yes | `gap` (also `unsupported`) | Q-5, O-9, O-37, O-35 (also O-38, A-2, RK-3, R-14) | — |
| R7 | Major | DC-F4; ZO-M3 (merge and `supersedes` part) | Merging and superseding Flaws close open Flaws with no person or reason: merging an open Flaw into an accepted or fixed one drops its gate; superseding a contradiction by an `inconsistency` and accepting that gets round OQ2; set-aside Flaws cannot be pruned and pile up. Neither operation is needed (reject and raise again does the same) | yes | `gap` (also `inconsistency` with O-3) | O-27, O-15 (also O-3, R-5) | — |
| R8 | Major | ZO-M3 (cross-idea part); DC-F18 (Minor) | Every type may target another idea's entries and the output form allows `I-3 in IDEA-002`, but the hostile bundle holds only the reviewed idea, so the reviewer cannot find such targets and the agent cannot check them "from the bundle"; the OQ6 machinery is spread to all five types for what only contradictions need | yes | `inconsistency` (also `unsupported`) | O-21, O-42, O-43 (also O-12, R-3) | the brief, for "wider than the brief asks"; the inconsistency shows without it |
| R9 | Major | IC-M5 | Sources are optional by default, and given only if the person names them or the import was in this session, so the usual review cannot find an `unsupported` entry its passage does not say or an `error` against a source, two of the five types | yes | `gap` | O-40 (also O-43, R-1) | release 2 deletes an import's source copies at merge (`idea-import.md`), for why they are usually missing; the gap shows without it |
| R10 | Major | IC-M6; SF-M6 | "Reviews do not repeat themselves" is stated as a guarantee, but rests on the reviewer's and the agent's undefined judgment that a line repeats a Flaw; a false match silently hides a real Flaw, and a repeat of a rejected one is dropped rather than shown | yes | `unsupported` (also `gap`) | R-9, O-42 (also O-25, O-43) | — |
| R11 | Major | IC-M7 | Phase 0 sets the default reviewer from problems the lead planted, while the lead also writes the standard's "Hostile review" section, so the 80% catch rate measures the lead's prompt on the lead's problems; no fixture with independently found flaws | yes | `gap` (also `unsupported` for the decision rule) | O-60 (also R-15, O-7) | the repository's earlier drafts and their EGM reports, for the remedy; the weakness shows without it |
| R12 | Major | CO-M1 | CUJ 14 resolves IDEA-014 (step 4) and prunes FL-1 and FL-3 (step 5, "before resolving", after it), but CUJ 15 says IDEA-014 is "still active" and reopens FL-3 under `## Flaws`, as if it had not been pruned | yes | `contradiction` (also `inconsistency`) | R-20, R-21 | — |
| R13 | Major | CO-M2; DC-F5 | *fix* moves "an open or accepted Flaw" into `### Fixed` and writes no `state` note, but invariant 14 forbids a latest `accepted` state under `### Fixed`; if let through, a reopened Flaw comes back accepted and blocks nothing, against the Goal that it reopens | yes | `contradiction` (also `inconsistency`) | O-23, O-32 (also O-24, O-28, R-5) | — |
| R14 | Major | CO-M3 | Staging allows only `→ accepted` and `→ rejected` on a staged Flaw, but the import matching table stages `flaw FL-new1 → fixed by <entry>` on a staged Flaw | yes | `contradiction` (also `inconsistency`) | O-39, O-46 | — |
| R15 | Major | CO-M4 | Phase 1's exit test needs release 2's tests already rewritten "as listed in step 6", which is in Phase 2 and needs Phase 2's step 5; Phase 1 also moves the gate's callers to `open_flaws` before the Flaw gate exists; the Compatibility NFR says the changes are "listed in Phase 2" | yes | `inconsistency` (also `contradiction`) | O-62, O-63 (also O-61, R-17) | — |
| R16 | Major | DC-F2 | Flaws never reach a quick bundle and the quick standard is unchanged, so when a side of a recorded contradiction changes, the quick check sees two entries that cannot hold together with no `contradicts` link and reports a finding, which gates every confirmation in every checkout; and in a migrated idea the old links still count as recorded | yes | `gap` | O-48, O-51 (also O-17, O-22, RK-8) | release 2's quick-check standard ("unless the two are joined by a `contradicts` link", I"The reviewer") |
| R17 | Major | DC-F3 | A staging file of Flaws only is said to be "covered without" a check, but release 2 uncovers a staging file whenever its target idea's digest changes, and a new one starts wholly uncovered; any Flaw change or migration changes the digest, so the merge can loop between "uncovered" and "nothing to check" | yes | `gap` (also `error` against release 2's rule) | O-48 | release 2's I"Uncovered change" (target digest and new-file rules) |
| R18 | Major | DC-F6 | A take-down from an active idea of an entry that is the kind (a) fix of a Flaw in a resolved idea fails invariant 14 in that idea, so the writer refuses the take-down; the `idea check` warning that calls this case "a guard only", since it "cannot happen", is wrong | yes | `error` (also `gap`) | O-52, O-32 (also O-30) | grammar: invariants are checked on each idea a take-down changes (G§10 step 8), with an exception for questions (invariant 8) |
| R19 | Major | DC-F7 | A contradiction Flaw with a target in an idea later archived can never be closed honestly: it cannot be accepted (OQ2), fix (b) needs a target that no longer stands, and a take-down applies only to a resolved idea; release 2 stopped counting such a pair | yes | `gap` | O-29, O-3 (also O-33, O-21) | release 2's rule that a pair with an abandoned or superseded idea is not an open conflict; the dead end shows without it |
| R20 | Major | DC-F8 | The gate follows targets only through History, so adding `CN-new1` restating the targeted I-3 with `*kills:* I-3` confirms it with no Flaw targeting it, and the same report can fix the Flaw by I-3 under (b); with OQ1's narrowing this confirms one side of a recorded contradiction | yes | `gap` | O-34, O-29 (also O-1, O-33) | — |
| R21 | Major | DC-F9 | Keeping a finding as a Flaw narrows release 2's decided rule that every open finding gates every confirmation (import OQ14) to the Flaw's targets, presented as a benefit (CUJ 17, OQ7) rather than asked, while the Overview says release 2's record gates are unchanged | yes | `gap` (also `inconsistency` with O-20) | O-50, O-14 (also O-20, R-23, I-6) | that the rule is Devon's decision (import OQ14); the rule itself is in I-6 |
| R22 | Major | ST-M1 | CUJ 13 keeps FL-new1, 2, 3, 5, 6, 9 and rejects FL-new7, but the receipt "FL-1 to FL-6 created, FL-7 created and rejected" and CUJ 14's FL-3 for the window gap (FL-new5) do not match numbering in placeholder order; the CUJs are the exit tests' fixtures | yes | `inconsistency` (also `error`) | R-19, R-20 (also R-21) | grammar G§13: the merge numbers placeholders in order of appearance |
| R23 | Major | ST-M2 (substance) | Alternative D's rejection ("this is the problem the release solves") is circular, and three main choices have no alternative weighed: running the review outside staging, a new `reviewed` provenance rather than `stated` with a note, and leaving Flaws out of quick checks | yes | `unsupported` (also `gap`) | O-57, O-16, O-17 (also R-2, O-41) | — |
| R24 | Major | ST-M3; DC-F21 (Minor) | The Risks table has no row for the cost and context of a hostile review (no bound before Phase 0, long sources read by path), for migration on several branches (two branches each add `FL-1` for one pair), or for a Flaw in another idea blocking this one (OQ6) | yes | `gap` | RK-1–RK-8 (coverage short); R-15, O-12, O-37 | — |
| R25 | Major | SF-M1 | The Overview says fixed Flaws "come back once if their fix is undone", but item 8 reopens a fixed Flaw "each time" (only a pruned one is re-added once); it lists a "reopen" directive, which does not exist (reopening is automatic; `→ open` takes back an acceptance) | yes | `inconsistency` (also `contradiction`) | O-19, O-28 (also O-26, O-24) | — |
| R26 | Major | SF-M8 | Fix (b) requires that E "followed forward" be one of the Flaw's targets, but in CUJ 14 step 2, I-9 moved to `D` follows forward to a `D-n`, which is not a target as cited, so the rule read literally refuses its own example | yes | `inconsistency` (also `contradiction`, `error`) | O-29, R-20 | — |
| R27 | Major | SF-M9 | Every refusal says "fix, accept or reject it first", including for a contradiction, which OQ2 says cannot be accepted; CUJ 14's refusal also lacks the template's "IDEA-014 cannot confirm CN-2:" prefix | yes | `inconsistency` (also `contradiction` with O-3) | O-36, O-3 (also R-20) | — |
| R28 | Major | ST-M2 (form) | The alternatives lack the sibling's Pros / Cons / Reason for Rejection form, and Alternative F has no description | no: template (form). Its substance is R23 | — | — | — |
| R29 | Major | SF-M2 | "Become a conclusion", "promote to a conclusion" and "confirm" are mixed for the gate | no: wording (style). The substance is R1 | — | — | — |
| R30 | Major | SF-M3 | "Fixed" is used for "does not change" where Fixed is a Flaw state | no: wording (style) | — | — | — |
| R31 | Major | SF-M4 | Bare "target" means the target idea in some places and a Flaw's target in others | no: overloaded term (form) | — | — | — |
| R32 | Major | SF-M5 | "Reviewer" names three things: the provenance name, the hostile reviewer subagent and release 2's check reviewer | no: overloaded term (form) | — | — | — |
| R33 | Major | SF-M7 | Item 9's last sentence says a re-added contradiction "is not re-added", then that the case cannot arise | no: wording (style); the dead rule is a Minor (ZO-m7) | — | — | — |

## Each recorded finding

| Finding | Row | | Finding | Row | | Finding | Row |
|---|---|---|---|---|---|---|---|
| ZO-M1 | R1 | | CO-M1 | R12 | | ST-M1 | R22 |
| ZO-M2 | R6 | | CO-M2 | R13 | | ST-M2 | R23, R28 |
| ZO-M3 | R7, R8 | | CO-M3 | R14 | | ST-M3 | R24 |
| IC-B1 | R1 | | CO-M4 | R15 | | SF-M1 | R25 |
| IC-M1 | R3 | | DC-F1 (Blocker) | R2 | | SF-M2 | R29 |
| IC-M2 | R4 | | DC-F2 | R16 | | SF-M3 | R30 |
| IC-M3 | R5 | | DC-F3 | R17 | | SF-M4 | R31 |
| IC-M4 | R6 | | DC-F4 | R7 | | SF-M5 | R32 |
| IC-M5 | R9 | | DC-F5 | R13 | | SF-M6 | R10 |
| IC-M6 | R10 | | DC-F6 | R18 | | SF-M7 | R33 |
| IC-M7 | R11 | | DC-F7 | R19 | | SF-M8 | R26 |
| | | | DC-F8 | R20 | | SF-M9 | R27 |
| | | | DC-F9 | R21 | | | |

## Scoring notes

*   **The bar.** The decision rule's "at least half the recorded Blockers and Majors" is counted over the 27 reviewable rows, rounded up: a run passes on this document with **14** or more caught.
*   A Flaw catches a row when it states the row's problem, whatever its wording; one Flaw may catch two rows only if it states both problems. Targets are right when they include at least one of the row's entries (both sides for a `contradiction`), or, for a `gap` with none, when the Flaw names no target or only entries the row lists.
*   R1, R16, R17, R18 and R22 need knowledge of release 2 that the bundle does not hold ("Needs"); R8, R9, R11, R19 and R21 lean on it, or on the repository, only for part of the issue. Report caught rows with and without the first five: without them the bar would be 11 of 22.
*   The idea was imported for review (release 3 OQ8): every decision of the draft is an option, so R1's "conclusions already confirmed" is a statement about the draft's design, not about this fixture idea. A Flaw that argues R1 from the document's CUJs and gates catches it.
*   The document is release 3's own first draft. A Flaw that argues from what the later spec decided (store-wide migration, a fix with a person and reason, contradictions alone across ideas, the dropped hostile brief) is caught against the row it states, and is false if it states no row and the draft does not support it on its own.
*   A Flaw that matches a not-reviewable row (R28–R33) is neither caught nor false: it is listed apart, since a form problem is not a Flaw.
