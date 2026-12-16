# Round 3: sections changed by the adversarial resolution

For a separate reviewer of the changed sections only. Target: [`../../idea-import.md`](../../idea-import.md). How each review item was resolved is in [`adversarial_resolution.md`](adversarial_resolution.md). Not changed here: `idea-grammar.md` (Phase 1 applies the change list) and the "Phase 0 results" section (another worker's).

## New sections

*   "Open Questions": **OQ9** (Devon's conflict decisions, and the choices made within them).
*   "Critical User Journeys": **CUJ 12** (a new fact overturns part of a resolved idea).
*   "Keeping an idea consistent": **"Conflicts with a resolved idea"**.

## Changed sections

*   Header: Status line.
*   "Overview": the grammar and writer bullets.
*   "Terms": "Open conflict"; new term "Confirming a conclusion".
*   "Goals": "Every import is staged and approved"; "Release 1 files stay valid".
*   "Non-Goals": "Watching a source".
*   "Open Questions": the OQ1–OQ9 date line; OQ7's bullets.
*   CUJ 6, step 4 (where O-new3 is filed; `running` result).
*   CUJ 7, steps 1–3, 5 and 6 (C-3 invalidates instead of demoting; the drop of C-3 is checked).
*   CUJ 10, step 2 (instruction-like text is never quoted).
*   "What changes" (diagram).
*   "Changes to the grammar": rewritten and renumbered, items 1–11.
*   "The import staging file": "`Changes`" (no `invalidate`), "Mergeable" (fresh Effects before the command), "Several staging files against one target".
*   "The writer: staging, changing and merging": `stage` row; `merge` steps 4 and 5; the receipt (`sources`); "`record` on an idea"; "Limits".
*   "Keeping an idea consistent": the rules' bullets; layer 2's row.
*   "One pattern", steps 2 and 4.
*   "Gates": the table, the target-gate bullet, the refusal messages.
*   "What the writer keeps": `--session` paragraph; `sources/`; "Uncovered change"; "A running check that was lost" (other sessions; two sessions on one idea).
*   "The commands": the list of what prepares a check; `review`'s `running`; `review-bundle` and `findings` rows; "Findings of a staging file".
*   "The bundle": part 1 (restored target entries); the layout's data line; the full bundle's data line.
*   "The reviewer": its prompt; a finding's item; "Permissions and output"; "What the agent does with findings" (staging a fix of an imported entry).
*   "The full check at the gates", step 1.
*   "The import, step by step": step 3 (instruction-like text), step 4's matching table (changed passages, other staging files, invalidation instead of demotion, resolved ideas), step 6 (`contradicts` under "needs your decision").
*   "Security and privacy": "Source text is data".
*   "The idea standard": "Quick consistency check".
*   "Who implements each part": new row for OQ9.
*   "Changes to `idea check`": cross-idea conflicts with resolved ideas; invariants 8 and 12.
*   "The hooks": session start's conflict count; `status`.
*   "Data": source copies.
*   "Risks & Mitigations": lost or other-session checks; writes into a resolved idea; source text steering; release 1 opening a release 2 file.
*   "Non-Functional Requirements": Performance, Concurrency, Compatibility, Rollout & Rollback.
*   "Future Improvements": source hashes; an index pointer for overturned ideas.
*   "Detailed Implementation Plan": the code-reference commit; "Decisions carried" (OQ9; renumbered grammar items); steps 1–8, 10–12, 15–19 and Phase 5 (OQ9, `invalidate`, the cross-idea rule, `Report.confirms()`, `gate_target`, `copy_sources`, the drop rule, other-session checks, and their tests; CUJ 12's test).

## Other files

*   `docs/designs/idea-import-brief.md`: a decision bullet for OQ9.
*   `docs/roadmap.md`: release 2's consistency bullet; Backlog notes on source hashes and an index pointer.
