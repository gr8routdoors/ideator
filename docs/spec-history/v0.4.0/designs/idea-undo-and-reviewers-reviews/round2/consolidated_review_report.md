# Consolidated review, round 2: `idea-undo-and-reviewers.md` (release 4, revised 2026-12-21)

Date: 2026-12-21. Four reviews of the spec as revised for Devon's undo decision (a quick local undo and correcting imports), run in parallel on commit `84d0f42`:

*   [`design_critic_and_zoom_out_report.md`](design_critic_and_zoom_out_report.md): EGM's design critic (DC 1–15), then zoom-out (ZO 16–20). 20 findings.
*   [`implementation_readiness_and_codebase_report.md`](implementation_readiness_and_codebase_report.md): EGM's implementation readiness (IR 1–15), then codebase details (CD 16–23). 23 findings. The suite ran green: 495 passed, 8 skipped.
*   [`hostile_report.md`](hostile_report.md): the plugin's round 4d hostile reviewer applied to the spec (H 1–29). 29 findings.
*   [`structural_and_comprehension_report.md`](structural_and_comprehension_report.md): EGM's structural and comprehension personas (SC 1–20). 20 findings.

92 findings, many the same problem seen by two or three reviewers. Each is fixed in the spec or answered below.

## Fixed

| Problem (reports) | Fix in the spec |
|---|---|
| Withdrawing an entry whose `kills` or `supersedes` link set another aside breaks invariant 11, which the design said it did not (DC 1, IR 1, H 1, SC 1) | Invariant 11 accepts a `set aside` note whose entry ends at a `withdrawn` row; the set-aside entry stays set aside; grammar change 9 |
| Withdrawing an entry taken down from another idea leaves that idea failing invariant 12 (DC 1, IR 2) | Refused: an entry carrying an `invalidated by` note or a cross-idea `set aside` note cannot be withdrawn ("Preconditions") |
| A quick undo frees numbers a staging file may still cite, and a re-merge gives them to new content; two hostile reviews for one idea (DC 2, DC 10, IR 3, IR 7, H 2, H 10, H 12) | Refusal 3 reads staging files too; new refusal 4: another staging file targets the idea; the "another staging file" warning is gone, as the refusals cover it |
| The merge's write order and `.tmp` rename could lose the only copy, a check record, or allow a merge twice; the quick undo had no order or recovery; where the copies are taken was unsettled (DC 5, DC 9, IR 4, IR 5, H 3, H 4, ZO 18, SC 16) | The merge writes its whole record (copies, `before_sha256`, `after_sha256`) after the gates and just before the target, then deletes the staging file; every writing session finishes a merge or a quick undo cut short; the undo marks `undoing: true` first and applies in a fixed order; `.tmp` dropped |
| Restoring the target's check record rewinds counters and can bring back a running check (DC 4, IR 6, H 9, SC 3) | Counters carry forward (the larger of restored and current), `running` null, so a late result is refused by `_running_check` (checked in `review.py`) |
| An undo could reopen a contradiction another idea was confirmed or resolved on (H 8) | New refusal 5, from `closed_contradictions` in `record.json` |
| A quick undo of a new idea contradicts G§2 (H 11) | Grammar change 1 |
| `withdrawn` missing from G§3's "gone" lists; a Flaw on a withdrawn target could only be rejected (DC 3, H 5, SC 2) | Grammar change 2: a withdrawn target or threatened entry is gone; a fix of kind (b) may be the withdrawn target; `flaw FL-n → fixed by` a target the same report withdraws; the generator suggests it; CUJ 21 shows it |
| The `reopened` note has no identifier to name (H 6, SC 2) | `answer now -` and `fix now -` (grammar changes 4 and 7) |
| A correcting import cannot answer again a question its withdraw reopens (DC 6) | `answer` accepts a resolved question whose answer stopped standing earlier in the same report |
| What a correcting import cannot take back is wider than stated: links, `also in` notes, priorities, confirmations on older entries (DC 7, H 13) | Non-Goals and "Correcting imports" say so; the generator lists each |
| `withdraw` in an ordinary report skips the preview; findings status defined only at a merge; `withdraw` in a hostile review's staging file unstated (H 7, ZO 16, IR 11, IR 14, SC 7) | `withdraw` only from a staging file's merge; refused in `idea record` and in a hostile review's staging file; the lead decision reversed |
| Dependents miss `derived` from-lists; CUJ 19 omitted one (DC 8) | Dependents are every citation, `derived` included |
| Committed History notes named per-checkout import numbers (DC 11, SC 17) | The generated reason names sources: `taken back: <sources>` |
| CUJ 19's change numbers did not follow staging-file order (DC 12) | Renumbered: R-6 is C-1, I-8 is C-3 |
| The by-document generator was underspecified: merged entries, dates, `also in`, live against standing (DC 13, H 14, H 15, SC 4, SC 5) | Skips entries no longer live, merged entries, entries that absorbed an older one, refused entries; lists Flaws with a suggested fix, dependents, `derived` entries and `also in` notes; "live" throughout; `record.json` sources fall back to provenance documents without `--session` |
| `--session` and `--expect` on `undo` unclear or redundant (DC 14, IR 12, ZO 20, SC 3) | Both dropped; `--approved-by` kept and its use stated |
| `idea status`'s `undo`, the receipt flag and refusal 1's reasons had no exact form; refusal 2's message (IR 13, CD 20) | Shapes and messages given |
| Dependency-set warning had no meaning in the current closure code (IR 8) | `closure.py` keeps a `withdrawn` end; Phase 3 |
| A link or `supersedes` to an entry withdrawn in the same import; the "closed risk" message (IR 9, SC 20) | Refused, with its own message; "Correct" says the two are alternatives |
| `--withdraw-from`'s result undefined (IR 10) | `skipped` and `changes` lists |
| Who-implements and Phase 3 named wrong or missing files: `_with_approver`, the staging bundle, `_changed_how`, `_ENDING_OPERATIONS`, `closure.py`, `grammar.py` constants, `bin/idea`, stand-in counts (CD 16, H 28, CD 21) | Tables and phases corrected; stand-in counts leave `withdrawn` out; grammar change 10 adds G§13's "Merging" and "Changes" sentences, G§10's "Who may send what" and the import spec's merge step 6 |
| `store.writing` needs to know which record it wrote (CD 18) | `Session` gains a field |
| Line references for `persona_missing` and `hooks.py` (DC 15, CD 19) | Corrected: written at `review.py:758` and `:966`; `hooks.py` 246–263 and 362–384 added |
| Dangling and inexact references: H"Staging the review", I"`merge`", I"Reviewer files", the stale OQ1 sentence, CUJ 11 (CD 22, SC 12) | Fixed; "OQ1" sentence removed; "CUJ 11 (release 2's)" |
| "Withdraw" already means something in release 3 (CD 23) | Noted in Terms |
| Undefined terms: live and standing, reconciling report, Effects, EGM, take-down, `recorded-contra` (SC 8, SC 13) | Added to Terms, or glossed where used |
| Overview's "Links stay add-only" against what a quick undo removes; a withdraw removes the entry's own links (H 18, SC 14) | "In every write but a quick undo"; grammar change 4 says the entry's own links and notes go with it |
| Goal "nothing changes" against Part B's changes to merges (H 17) | "Apart from the `withdraw` directive and the merge record" |
| The standard's extract is about 18 KB, not 14, and leaves out "Importing", which the check sections cite (H 19) | Measured: 18 KB, 23 KB with "Importing"; "Importing" included, with a fallback Phase 0 measures |
| The "Full check" part is read by every quick check (H 20) | Said, and counted in Phase 0's cost |
| Phase 0's baseline prompt for EGM's persona unstated (H 21) | Release 3's prompt word for word, "Mode: REVIEW" kept |
| The brief named release 3's bar (H 22) | Brief corrected |
| Round-trip tests missing for a correcting import and many cases above (H 23, IR 15) | Added to Phases 2 and 3 |
| The restored staging file's target digest and its own digest (H 24, H 25) | Applying step 2 |
| `record.json` "a few hundred bytes" (H 26) | "A few kilobytes at most" |
| `approved_by` kept with nothing to read it (H 27) | Dropped |
| Freed-numbers risk row claimed a residual the writer cannot detect (H 29) | Residual restated: a teammate's copy is invisible to the writer |
| Invariant 9 is not what refuses withdrawing a forked question (H 16) | Stated as an explicit precondition |
| `allocated` defined wrongly (DC/ZO 19, SC 15) | Dropped from `record.json`; computed at undo time from the file and `before.md`, as G§6 defines allocation |
| No size estimate for Part B (ZO 20) | About 500 lines, against 1,000 to 1,200 for the rewind |
| Skill step 3 and CUJ 20 disagreed on when to quick-undo (SC 6) | Step 3 reworded: a correcting import when no quick undo is open |
| "Reviewer files" and "The reviewer agents" disagreed on what a full check reads (SC 9) | A full check reads the whole standard |
| "Active idea" used for the selected idea (SC 18) | "Selected idea" |
| Files in Phases 2 and 3 not marked new, and test files not named (CD 17, SC 11) | New files marked; test files named |

## Answered, not changed

*   **Drop `--withdraw-from IMPORT-NNN` and keep only the document form (ZO 17).** Devon asked for a tool that generates a correcting import withdrawing everything an import added (2026-12-21). The document form cannot tell two imports of one document apart, and cannot list what the import changed in older entries; the import form can, from `record.json`. Both stay.
*   **Refusal 3 re-lists what `Idea.citations()` yields (ZO 19).** The list stays as the reader's definition, now naming `Idea.citations()` and the fork lines as where the code finds them.
*   **The architecture sits outside "Technical Plan (Architecture)"; "Data" and "Security and privacy" sit under Part B (SC 10, SC 19).** The two parts are long and independent, so each has its own top-level section, as release 3 split its design; "Data" and "Security and privacy" stay at the end of Part B and cover both parts, which their rows say.
*   **Link the release 4 prep doc (SC 12).** It is a claude.ai page, not in the repository; the Open Questions now say the brief summarizes it.
*   **Gloss round 4d's internal names in Part A (SC 13).** Part A already links `results.md` and the persona's rounds; the names are those of the persona file the check reviewer is written from.

No question for Devon came out of this round.
