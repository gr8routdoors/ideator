# EGM round 2, stages 8–9: how each finding was resolved

*   **Target:** `docs/designs/idea-import.md`, reviewed at `decd28d`; resolved on top of `2ed4603`
*   **Reports:** `intermediate_zoom_out_report.md` (ZO8, stage 8), `implementation_readiness_report.md` (IR), `codebase_details_report.md` (CD), `style_detailed_report.md` (SD) (stage 9)
*   **Date:** 2026-12-15

Section names below are those of the revised design. Code references were checked against the code at `2ed4603`, which is unchanged under `plugins/` and `tests/` since `5db875c`. OQ1–OQ8 are unchanged.

## Blockers, Majors and Minors

| Report | ID | Finding | Resolution |
|---|---|---|---|
| CD | B1 | Release 1 does not refuse imported entries of new kinds | Corrected. Release 1 refuses only the `*also in:*` note (`document.py:235`); it checks imported kinds only when parsing a report (`report.py:321`), so it reads and keeps writing such files, and applies neither the open-conflict rule nor the gates. Risks row, Rollout NFR and README note (step 19) rewritten. No marker added: it would need a header field, and the entries are valid release 1 text; upgrading together stays the mitigation. |
| ZO8 | M1 | A staging file's check ignores target changes; CUJ 8 inconsistent | A staging file's check record holds the target's digest (`check.json`); a different target digest is an uncovered change of the staging file, and its next bundle holds every staged item. Merge reordered: refresh (step 4) before the gates (step 5); a numbers-only target change refuses once with `"effects_changed": false`, the new digest and `review`, and the agent merges after the check without asking again. CUJ 8 (steps 2, 4 and the closing paragraph), "One check per import", the Gates table and Risks updated; tests in steps 15 and 18. |
| ZO8 | M2 | `--entry` required on every resolution | `findings --resolve F-n --how TEXT [--entry E]`: `--entry` when a change settled the finding (status `resolved`); `--how` alone is a dismissal (status `dismissed`), kept only in the local findings record. Every later bundle has a "Dismissed findings" part, and the reviewer does not raise those. The "every resolution leaves an entry" rule and the core sentence about decision insights removed; "What the agent does with findings", CUJ 11 step 5, Non-Goals and Alternative H updated. |
| ZO8 | M3 | `--session` boundary described three ways | One statement in "What the writer keeps" (`--session` paragraph): with it, every writing command (`resolve`, `archive`, `merge`, `discard` included) first brings its records up to date, then applies the record gates, then writes, updates counts and prepares checks (except after `resolve`, `archive`, `discard`); without it, no record is read or written and release 1 behaviour holds except the open-conflict rule. So the first `resolve --session` on a release 1 idea makes a baseline and is refused for want of a full check (test in step 11). Goals, Gates and step 8 point to it. |
| ZO8 | Minor 1 | `--restart` and session ownership duplicate `--incomplete` and the lost rule | Dropped. A session ends its own failed check with `--incomplete`; otherwise a check is lost after 30 minutes. The session ID stays in `check.json` for diagnosis only. |
| ZO8 | Minor 2 | Moving staging findings into the target at merge serves no reader | Mostly dropped: the staging record is deleted at merge. Only dismissed findings are copied into the target's record (placeholders mapped through `created`), because with M2 a dismissal is no longer in the idea and the target's checks would otherwise raise it again. |
| ZO8 | Minor 3 | `counts.json` stale after a pull | `counts.json` holds the digest of the file it counted; the prompt hook shows counts only when it matches. After a write, the writer also updates the conflict count of every idea the written idea's `contradicts` links point into. |
| ZO8 | Minor 4 | A pulled-change baseline can swallow a local uncovered change | A pulled change becomes the baseline only when the record had no uncovered change and no running check (per `counts.json`); otherwise it stays uncovered, like an adopted change. |
| ZO8 | Minor 5 | A quick check promoted to full must run the full checklist | A check of kind `full` is a full check whoever prepared it: the bundle names "For the reviewer", and the gates accept it. "The full check at the gates" skips a second full check when the last one is full and nothing is uncovered. CUJ 6 steps 1, 4 and 5 rewritten (its checks are full by the 60% rule). |
| ZO8 | Minor 6 | The full check does not cover the confirming report's own content | Accepted and stated in Gates; the skill sends a confirmation as a report of its own (confirmation and settling directives only). CUJ 11 step 6 and step 16 say so. |
| ZO8 | Minor 7 | The full check's wait is not measured | Prototype 2 runs full bundles on both ideas and records time and tokens; new NFR "Wait for the full check" (target: 3 minutes on a 1,000-line idea) with a decision-rule bullet. |
| IR | M1 | `.gitignore` rule breaks `test_store.py:132` | `review.ensure_ignored(ideas_dir, line)` before the first file under `.review/` or `.imports/`; `writing()` unchanged. Data section, Compatibility NFR, tests in steps 11 and 15. |
| IR | M2 | Staging file parsing and exact text unspecified; `frontmatter.py` not listed | "The import staging file" gives the header fields in order (with new `last_used`, `budget_lines` last and only for `new`), the full title line (no truncation), both intro lines verbatim, the section list (no `### Resolved`), and an EBNF for `Changes` and `Effects` lines. Step 3 lists `frontmatter.py` (field list as an argument, staging header schemas), `document.py` (`Fakes` moved from `report.py`, `PLACEHOLDER_HEADING_RE`, `_parse_entries(…, placeholders=True)`), and a new `stagingfile.py`. "The same parser and renderer" reworded. |
| IR | M3 | `record IMPORT-NNN`/`replace` cannot cite staged placeholders | `parse_report(text, known=…)`; staging refuses a defined placeholder whose number is not above `last_used`, which records every placeholder ever used. |
| IR | M4 | Effects rendering, ID mapping, comparison undefined | Effects value defined (step 3); reverse map {number → placeholder} (step 12); `how` vocabulary per directive ("`Effects`"); "Same but for numbers" leaves out the new-entries and size lines and replaces move and re-add IDs with `#`. Staging result gains `changes`; receipt gains `set_aside`; the step 15 comparison maps receipt numbers back through `created`. |
| IR | M5 | Blocked items cannot be traced | Step 12, "Blocked items": a refusal's `line` maps through `to_report`'s line map; an invariant refusal's `problem.entry` maps through `Result.assigned` or `Result.changed`; otherwise the whole file is blocked (a staging command is refused with the merge's message; at merge, `Blocked: the whole file`). The loop is bounded. `Refused` gains `line` and `problem`. Tests added. |
| IR | M6 | Staged conclusions fail invariant 10 during Effects | `to_report(staging, approver)` is shared by Effects (stand-in `the approver`) and merge (the real name); no name appears in Effects. Test added. |
| IR | M7 | No time-of-day clock | `clock.now()` with `IDEA_NOW`; `tests/helpers.set_now()`; `LOST_AFTER`. |
| IR | M8 | Schemas left to the implementer | Step 7 gives `check.json`, `findings.json`, `counts.json` and the `findings` results; `discard`'s result is in the command table; "The bundle" gives the layout and headings that step 17's standard sections name. |
| IR | M9 | Test gaps | Added: `idea check` on staging files (`tests/test_check.py` listed); merge refused for an open finding and an uncovered change; `review-bundle IMPORT-NNN --full`; `--resolve` with a placeholder and "item dropped"; CUJ 8 assertions (and CUJ 11) in step 18; the contradicted-answer warning in the context line. The `--restart` case went with `--restart`. |
| IR | Minor 1 | `Result.added` duplicates `assigned` | Dropped; `assigned` is used. |
| IR | Minor 2 | A new staging file's baseline | Starts with an empty `checked.md`, so `stage` returns `review`. |
| IR | Minor 3 | `counts.json` without `--session` | Written only with `--session`; with no `counts.json` the prompt notice is release 1's; session start and `idea check` always show conflicts. |
| IR | Minor 4 | `hooks.prefix` signature | `prefix(ideas, data, cfg, session_id=None)`; no `--session` when the input has no `session_id`. |
| IR | Minor 5 | Findings line validation | Three non-empty ` | ` parts; the item is an allocated identifier, `file`, or (staging) a placeholder or `C-n`; `--entry` accepts staged placeholders. |
| IR | Minor 6 | `--source` semantics | No copy → "passage not found" (a finding); header `sources` computed from the file; a NAME twice in one command is exit 2, in a later command replaces the copy; ignored without `--session`. |
| IR | Minor 7 | Staging uncovered-change comparison | Header and the whole Effects section left out ("Uncovered change"). |
| IR | Minor 8 | Equivalence test cannot use `record` | Uses `apply_report` directly, as `tests/test_record.py:12` does. |
| IR | Minor 9 | Which file other writing commands check | "The commands" lists each command's file; commands whose change holds no claim prepare nothing; a changed problem appears as `CHANGED PROBLEM`. |
| IR | Minor 10 | CLI edge cases | Exit 2 for `record IMPORT-NNN --reconcile`, `--source` on `record IDEA-NNN`, and `review-bundle`/`findings` without `--session`; `adopt IMPORT-NNN` refused with the discard hint. |
| IR | Minor 11 | G§13 example vs `grammar_blocks()` | G§13 sits before `## Example`, and its example is fenced `text` (grammar item 8). |
| IR | Minor 12 | Release paperwork files | Phase 5 adds the `docs/releases/README.md` row and `docs/spec-history/v0.2.0/build-status.md`. |
| IR | Minor 13 | Plugin unusable between Phases 2 and 4 | Noted at step 10: not released or used for real work in between. |
| IR | Minor 14 | Missing `.imports/counter` | Next number from the larger of the counter and the highest file. |
| CD | M1 | Placeholders numbered by first appearance | Staging-file order (section order, then position) is specified; `to_report` sets `Report.placeholders` to it. Example, staging result, receipt and CUJ 7 numbers checked against it (they match; the new-entries line and the JSON maps now list entries in that order). Test added. |
| CD | M2 | As IR M3 | As IR M3. |
| CD | M3 | Staging file cannot be read by the same parser | As IR M2. |
| CD | M4 | As IR M6 | As IR M6. |
| CD | M5 | As IR M7 | As IR M7. |
| CD | M6 | As IR M1 | As IR M1. |
| CD | M7 | `open_conflicts` vs the information item | `Idea.open_conflicts(load, others)`: the pairs of `contradicting_pairs` (`document.py:595`) plus links from other active ideas into this one. Found by scanning files (`index.yml` holds only headers, `index.py:48–49`), parsing only files with a matching `*contradicts:*` line; `store.other_active`. `idea check` lists incoming conflicts; grammar item 3 says a cross-idea conflict belongs to both ideas. Tests in step 6. |
| CD | M8 | CUJ 11 invalidates an option | `move O-5 → D` · `killed`. Every move in the document checked against `grammar.py:20–26`: CN → O `demoted`, CN → D `invalidated`, O → D `killed`. |
| CD | Minor 1 | Step 13 names `check.py` | `store.check`. |
| CD | Minor 2 | `hooks.prefix` input | As IR Minor 4. |
| CD | Minor 3 | `Result.added` | As IR Minor 1. |
| CD | Minor 4 | No warnings count in the summary line | "the warning count in each active idea's context line". |
| CD | Minor 5 | The cap is not "summarized" | New lines join the tiered block; the summary line is never cut. |
| CD | Minor 6 | Pulled-change detection | `bring_up_to_date` reads `OutsideChecker.stored` and `head()` itself. |
| CD | Minor 7 | No `run` helper | `Repo.prefix` and `Repo.run`. |
| CD | Minor 8 | Perf fixtures | `tests/perf.py` gains `big_idea` and `big_staging`. |
| CD | Minor 9 | `Session` cannot write staging files | `Session.save_text` and `Session.remove`. |
| SD | S-1 | "Held up" unmeasurable | Defined in Prototype 2: a reply that starts only after the running check returns; Phase 5 checks that none is. |
| SD | S-2 | Prototype 2 rule uncalibrated | 20% of mean tokens; "more than one run"; the outcome (narrow the bundle and rerun). |
| SD | S-3 | Prototype 1 rule | Reworded as suggested, naming "The import, step by step"; page size stated as a choice (20). |
| SD | S-4 | "Never refused" | "not refused by the gates (or the open-conflict rule)". |
| SD | S-5 | "Clear yes" | Approval defined once in Terms; every use points there. |

## Nits

Applied: ZO8 Nit 2 ("covered" for the uncovered-change sense; "full check" for the gate) and Nit 3 (the blocked-item method moved to step 12); IR Nits 1–5 (SKILL.md lines 68, 70–83, 121–134; standard lines 83–102; `store.py:98`; `CUMULATIVE_NOTES` used by `merge` only; `open_conflicts` moved to step 4 so step 5 uses it; the OQ7 refusal sits after G§10 step 8; `STAGING_SECTION_KEYS` given); CD Nits 1–5 (`Note` at line 153; SKILL.md references; standard range; the existing invariant 10 test named instead of re-proposed; the `also in` refusal ordered before `report.py:346–347`); SD S-6 to S-25 (anchor commit range; "every prompt"; Phase 5 records run counts; `contradicting_pairs` and code `contradiction` named; the 60% measure; print mode defined; the `aside` local variable named; "Decisions carried" traces all eight OQs; the carry-over condition named; the step 8 sentence split; staging command steps numbered; dense test bullets split; grammar fix; Claude Haiku and "within 60 seconds"; positional references named; stdin in step 14; "when the person asks to see them"; "Once the changes of Phases 0–5 … are merged"; "clock" said once; "quick check", "staging result" used consistently).

ZO8 Nit 1 (private helper names): leading-underscore names removed (`_next_import_id`, `_effects`, `_blocked`); public function names and signatures stay, because the readiness review asks for a plan with no decisions left to the implementer.

## Decisions beyond the editor's instructions

*   **`last_used` in the staging header** records the highest placeholder and `C-n` number ever used per prefix, so dropped placeholders are never reused without another file.
*   **Effects format:** warnings are one `- Warning:` line each (a message may contain `; `); blocked items are listed by ID only, with messages in the result; moves are written `<operation> to <new ID>`.
*   **Stand-in approver name** is `the approver`, which also reads correctly in a staging file's full bundle.
*   **Dismissed findings of a staging file are copied to the target at merge** (ZO8 Minor 2, partly kept).
*   **The pulled-change rule reads `counts.json`'s `uncovered` flag** to know whether the record had an uncovered change before the pull.
*   **Commands whose change holds no claim prepare no check**, by defining an uncovered change over entries and the problem only (removals, header, Resolution and History are not compared). This also makes `drop`'s "no uncovered change" follow from the definition rather than from editing `checked.md`.
*   **Without `--session`, `review-bundle` and `findings` exit 2**, and the record gates do not apply even when a record exists (decision 5 of the instructions, which differs from ZO8 M3's suggestion that gates apply whenever a record exists).
*   **A full check over 3 minutes in Prototype 2 goes to Devon** before Phase 2, since the full check at every confirmation is the brief's requirement.
*   **Incoming conflicts count only from active ideas**; an archived idea's links stop counting.
*   **Example title** changed to "Retry policy for batch jobs", the title the prompt-notice example gives IDEA-001; the example's warning now uses the message format step 4 defines.
