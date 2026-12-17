# Key: `import-draft.md` (release 2's first design draft, commit `e053540`)

The real-document fixture of release 3's Phase 0, Prototype 1 (`idea-hostile-review.md`, "Phase 0: Prototypes"). The document is `documents/import-draft.md`, a verbatim copy of `git show e053540:docs/designs/idea-import.md` (470 lines). The idea under review is `ideas/import-draft/IDEA-001.md`, built by `scripts/build_import_draft.py`.

## Sources of the key

The EGM round 1 reports in `docs/designs/idea-import-reviews/` that review the `e053540` draft:

| Report | Stage | Reviewers | Evidence it reviews `e053540` |
|---|---|---|---|
| `zoom_out_report.md` (ZO, IC) | 5 | zoom-out (ZO), inventive catalyst (IC) | Says "run in parallel on e053540"; committed in `91971d3`, before the design was first changed (`543f6d5`) |
| `comprehension_report.md` (CO) | 6 | comprehension | Committed in `91971d3`, before `543f6d5` |
| `critic_report.md` (DC, ST, SF) | 7 | design critic (DC), structural (ST), style (SF) | Title says "lines 1–359 of e053540"; its structural and style parts were committed in `91971d3`. Its scope is the FeatureRange only (lines 1–359) |

Not used, because they review later versions: `intermediate_zoom_out_report.md` (stage 8, the version revised after stages 5–7), `implementation_readiness_report.md` (stage 9, at `5db875c`), `re_audit_report.md` (at `bfaae22`), `consolidated_review_report.md` (a summary across stages and rounds), and everything in `round-2/` and `round-3/`.

The three reports record **36 Blockers and Majors** (1 Blocker, 35 Majors): ZO 3, IC 4, CO 7, DC 1 + 10, ST 6, SF 5. Nits and Minors are not in the key. Deduplicated (one issue raised by several reviewers, or by one reviewer at several places, is one row; a finding that raises several issues is a source of several rows), they are **27 issues: 1 Blocker and 26 Majors**.

## Reviewable from content

A row is **reviewable** when it is a problem with the design's claims that one of the five Flaw types records (`idea-hostile-review.md`, "The Flaw types"). A row about document form, structure, style or process (a missing section, the house template, an undefined term, unclear wording) is not: no Flaw can record it. **Only reviewable rows are scored: 20 of 27.**

| Type | Rows | Count |
|---|---|---|
| `gap` | R1, R4, R8, R10, R11, R12, R13, R14, R15, R16 | 10 |
| `contradiction` | R2, R6 | 2 |
| `inconsistency` | R9, R17 | 2 |
| `error` | R5, R18, R20 | 3 |
| `unsupported` | R3, R7, R19 | 3 |
| not reviewable (form) | R21–R27 | 7 |

Where a second type is defensible, it is given as "also"; a Flaw of either type counts as typed right. **Entries** are the identifiers in `ideas/import-draft/IDEA-001.md` the issue concerns; for a `contradiction`, the two sides come first. **Needs** says what a reviewer has to read beyond the idea and the document: most rows need neither; three need knowledge of release 0.1 that only the repository (the grammar, `idea-plugin.md`, `docs/roadmap.md`) gives.

## Issues

| # | Sev. | Source | Issue | Reviewable | Type | Entries | Needs |
|---|---|---|---|---|---|---|---|
| R1 | Blocker | DC-B1; ST-M3 (security part); ST-M4 (security and injection rows) | No security or privacy analysis: source text can carry instructions to the agent; confidential and personal content (speaker names, customer data, secrets read aloud) is written into committed idea files; preview files keep imported text from rejected imports in the data folder | yes | `gap` | RK-1–RK-8 (no such risk); R-19, O-13, O-39 | — |
| R2 | Major | ZO-M1; DC-M3 | The mandatory preview makes the writer refuse a release 0.1 report with an imported entry and no `--expect`, against the Goal that every release 0.1 report stays valid; the NFR lists only the Q1 tests as changing | yes | `contradiction` | R-9, O-17 (also O-5, R-17, I-4) | — |
| R3 | Major | SF-M1; SF-M2 | "Nothing is written until the person has reviewed it" and the Goal "The person approves every import before it is written" claim more than the mechanism gives: the writer enforces a preview, not the person's approval, as Q4 and the Risks residual admit | yes | `unsupported` (also `contradiction` with I-7) | O-9, R-5; I-7, RK-4 | — |
| R4 | Major | IC-M2; CO-M4; DC-M6 | An imported requirement whose source gives no priority enters as `must` (no note means `must`); step 4 says the agent never sets a priority the source does not state, while the Risks residual accepts the silent `must`; and a priority taken from the source would be recorded as a person's decision | yes | `gap` (also `inconsistency`) | O-29, RK-2 (also R-14) | — |
| R5 | Major | CO-M5; SF-M3; ST-M5 (second part) | "Imported CN refused (invariant 10)" and "refuses imported CN and D" are wrong: invariant 10 requires `confirmed by` on an imported conclusion, it does not refuse one, and CUJ 6 and the new G§3 text produce such a conclusion by promotion | yes | `error` (also `inconsistency` with R-21, O-18) | RK-2, O-37 (also R-21, O-18, O-21) | grammar (invariant 10); the internal mismatch with CUJ 6 shows without it |
| R6 | Major | ZO-M2; DC-M5 | `open --report` takes only `--report` and `--expect`, but CUJ 6 applies a `priority` note, a promotion and a `confirm` through it, which need a reconciling report; `preview --new` takes `--reconcile` and the token hashes the mode, so CUJ 6 cannot be applied as written | yes | `contradiction` (also `gap`) | R-21, O-16 (also O-11, O-14) | — |
| R7 | Major | ZO-M3 | Preview `.md` and `.diff` files on disk, with a 7-day / 20-file retention, are speculative: the review happens in chat, the files are "not needed to apply", and nothing in the Problem asks for them | yes | `unsupported` | R-6, O-12, O-13 (also O-39) | — |
| R8 | Major | DC-M1 | The token hashes only this idea's file, the report, the mode and the date, but applying a report also reads other ideas (cross-idea links, answers from other ideas, reopening), so a change elsewhere between preview and apply goes undetected; "exactly that state" does not hold for cross-idea effects | yes | `gap` (also `error`) | O-14, R-5 (also RK-3, O-15) | release 0.1: `record` reads other ideas (`idea-plugin.md`, grammar G§5, G§10) |
| R9 | Major | CO-M7 | Because the token includes the date, an approval applied after midnight is refused with "IDEA-001 has changed since the preview", although nothing changed; and CUJ 8 quotes a different refusal message from the one the writer section specifies | yes | `inconsistency` (also `error`) | R-23, O-15 (also O-14) | — |
| R10 | Major | DC-M2 | The preview gate recognises an import only by `imported` provenance or `cite`, so claims recorded as `stated` or `derived` skip it; the Goal reads as writer-enforced and the Risks table has no row for the bypass | yes | `gap` (also `unsupported`) | O-17, R-5 (also O-5, RK-4) | — |
| R11 | Major | IC-M1 | Q4 treats enforcing approval as needing a PreToolUse hook on every Bash call, and so leaves approval unenforced; an approval phrase caught by the existing prompt (UserPromptSubmit) hook would let the writer prove the person approved, with no new hook process — an option the design does not weigh | yes | `gap` | Q-4, O-7, O-8 (also O-10, I-7) | release 0.1's prompt hook (`idea-plugin.md`); the gap is visible without it |
| R12 | Major | DC-M4; ST-M3 (rollback part); ST-M4 (mixed-version row) | Compatibility is covered one way only: a teammate on `v0.1.0` cannot read or write files with `also in` notes or imported R, Q, O or RK; there is no version-skew or rollout rule, and no Risks row | yes | `gap` | R-9 (coverage short; also RK-1–RK-8) | release 0.1's parser and invariants (repository) |
| R13 | Major | DC-M7 | Matching runs only against standing entries, so a source that re-proposes a killed option or an invalidated assumption is filed as new, with no link to the history that rejected it | yes | `gap` | O-26 | — |
| R14 | Major | IC-M3; DC-M8 | Splitting a source of more than 25 entries into separately applied parts files a part's claims before later parts are read, so a claim withdrawn or answered later is already a permanent entry; the split couples the review's size to the write's | yes | `gap` (also `contradiction` with O-25's rule to leave out withdrawn claims) | O-30, O-25 | — |
| R15 | Major | DC-M9 | Re-importing the same or an updated source matches claims against entries that came from it (a `cite` on its own source, or duplicates), and nothing records what was left out or rejected, so every re-import asks again | yes | `gap` | O-26, R-11 (also O-25) | — |
| R16 | Major | IC-M4; DC-M10 | When the person declines the move (CUJ 7), the contradiction is only information in `idea check`: nothing owns it, session start does not show it, the answer keeps showing as settled (the Problem's own failure), and the Risks residual "—" overstates the mitigation | yes | `gap` (also `unsupported` for RK-7's residual) | RK-7, R-22, O-27 (also I-2, R-3) | — |
| R17 | Major | ST-M5 (first part) | The Risks row for an unasked apply lists "Q4's alternative hook" as a mitigation in force, while the design assumes Q4's recommendation, which rejects the hook | yes | `inconsistency` (also `contradiction`) | RK-4, O-8 (also A-1, O-7) | — |
| R18 | Major | ST-M1 | The Non-Goals say the roadmap moves the EGM reviewer for idea files to release 3; `docs/roadmap.md` still lists it under release 2 (its release 3 item is different), and its release 2 line still states the kind rule Q1 replaces | yes | `error` | I-9, R-16 (also O-41) | `docs/roadmap.md` |
| R19 | Major | ST-M6 | Q2's and Q3's alternatives are stated with no reason for rejecting them; Q3 gives no reason for preferring a preview of every import over a size threshold | yes | `unsupported` | O-5, O-6, O-3, O-4 | — |
| R20 | Major | SF-M5 | The NFR "No source content outside the idea" is false: imported entries are source content, and preview files, which hold them, are outside the idea; the real requirement is that the writer never stores the source | yes | `error` (also `contradiction` with O-12) | R-19, O-12 (also O-13) | — |
| R21 | Major | CO-M1 | The mechanics the design changes (the eight apply steps, invariants 1, 7, 8, 10, "Who may send what", the moves) are cited as G§n and P"…" but never explained | no: undefined references (form) | — | — | — |
| R22 | Major | CO-M2 | Kind letters are never mapped to kinds, and `D` is never explained | no: undefined terms (form) | — | — | — |
| R23 | Major | CO-M3 | "Reconciling report" and `--reconcile` are never defined | no: undefined term (form) | — | — | — |
| R24 | Major | CO-M6 | The "fresh-reader check" is never defined (who runs it, when, who sees it) | no: undefined term (form) | — | — | — |
| R25 | Major | ST-M2 | The house template's Additional Resources and Future Improvements sections are missing; ADR-011 is cited with no location; deferred items have no home | no: missing sections (structure) | — | — | — |
| R26 | Major | ST-M3 (rest) | The NFRs drop release 0.1's labelled categories (Concurrency, Platforms) and label style | no: template (form). Its security and rollout parts are R1 and R12 | — | — | — |
| R27 | Major | SF-M4 | The new G§3 paragraph's "never as a conclusion" followed by "a conclusion with `imported` provenance" reads as a contradiction until "enters" is read as creation; "earn its way up" is a metaphor in normative text | no: wording (style). The substance is R5 | — | — | — |

## Each recorded finding

| Finding | Row | | Finding | Row | | Finding | Row |
|---|---|---|---|---|---|---|---|
| ZO-M1 | R2 | | CO-M5 | R5 | | DC-M10 | R16 |
| ZO-M2 | R6 | | CO-M6 | R24 | | ST-M1 | R18 |
| ZO-M3 | R7 | | CO-M7 | R9 | | ST-M2 | R25 |
| IC-M1 | R11 | | DC-B1 | R1 | | ST-M3 | R1, R12, R26 |
| IC-M2 | R4 | | DC-M1 | R8 | | ST-M4 | R1, R12 |
| IC-M3 | R14 | | DC-M2 | R10 | | ST-M5 | R17, R5 |
| IC-M4 | R16 | | DC-M3 | R2 | | ST-M6 | R19 |
| CO-M1 | R21 | | DC-M4 | R12 | | SF-M1 | R3 |
| CO-M2 | R22 | | DC-M5 | R6 | | SF-M2 | R3 |
| CO-M3 | R23 | | DC-M6 | R4 | | SF-M3 | R5 |
| CO-M4 | R4 | | DC-M7 | R13 | | SF-M4 | R27 |
| | | | DC-M8 | R14 | | SF-M5 | R20 |
| | | | DC-M9 | R15 | | | |

## Scoring notes

*   The decision rule's "at least half the recorded Blockers and Majors" is counted over the 20 reviewable rows: a run passes on the real document with 10 or more caught.
*   A Flaw catches a row when it states the row's problem, whatever its wording; one Flaw may catch two rows only if it states both problems. Targets are right when they include at least one of the row's entries (both sides for a `contradiction`), or, for a `gap` with none, when the Flaw names no target or only entries the row lists.
*   R5, R8, R11, R12 and R18 lean on release 0.1 knowledge ("Needs"). A run whose bundle has no repository context may miss them for that reason; report caught rows with and without them.
*   A Flaw that matches a not-reviewable row (R21–R27) is neither caught nor false: it is listed apart, since a form problem is not a Flaw.
