# Stage 9: codebase details review of idea-import.md (decd28d)

Reviewer: EGM Codebase Details Goldfish, Mode: REVIEW.

Scope: the whole of `docs/designs/idea-import.md` at decd28d, with the Detailed Implementation Plan (lines 904–1223) read closely. Every claim about release 1 was checked against `plugins/idea/` and `tests/`. `git diff 5db875c HEAD -- plugins tests` is empty, so the plan's statement that the code has not changed since `5db875c` holds.

Counts: **1 Blocker, 8 Major, 9 Minor, 5 Nit.**

## References verified as correct

These were checked and need no change: `apply.py:18` (`Result`), `apply.py:70` (`where_now`), `report.py:17` (`DIRECTIVE_START_RE`), `report.py:227` (the risk fall-through), `store.py:97` (`writing()`), `status.py:19` (the warnings count), `tests/test_grammar.py:76` (`test_notes_match_grammar`), SKILL.md line 65 (the `imported` bullet) and line 142 ("Closing is the person's decision; nothing blocks it"), and idea-standard.md line 36.

The release 1 test names also match: `test_record.py::test_imported_only_insight_or_assumption` (line 339) and the "never as a conclusion" assertion at `test_report.py:80`.

These behaviours match the code:

*   the pre-tool hook denies edits anywhere under the ideas folder, and its matcher is Edit, Write, MultiEdit and NotebookEdit only, so the reviewer's Read of `.review/` is not blocked;
*   `index.idea_files` matches only `IDEA-NNN.md`, so release 1 ignores `.imports/` and `.review/`;
*   `test_hooks.py:49` uses `assertIn`, so a `--session` appended after `--default-budget` passes;
*   `test_hooks.py:62` and `:92` compare whole messages exactly, but they still pass if zero counts are left out;
*   `test_cli.py:14` and `:26` compare result key sets exactly, but they still pass if `review` is absent without `--session`;
*   no release 1 test sends an imported claim through `store.record`/CLI, because `test_record.py` calls `apply_report` directly;
*   no release 1 test confirms a conclusion or resolves an idea that has a `contradicts` link;
*   the G§ sections named (3, 4, 5 with its Preconditions paragraph, 7, 8, 9, 10 with its eight steps, 11, 12), invariants 1, 4, 8 and 10, and the P"…" headings all exist;
*   `README.md`, `docs/roadmap.md`, `docs/spec-history/README.md`, `docs/releases/README.md` and `docs/spec-history/v0.1.0/` exist.

## Blocker

### B1. Release 1 does not refuse an imported entry of a new kind

*   **Affected scope:** Risks & Mitigations, row "A teammate on release 1 opens a release 2 file": "Their writer refuses the file (unknown note, imported question)". NFR "Rollout & Rollback": "A file with an `also in` note or an imported entry of a new kind is refused by release 1's writer, so a team upgrades together".
*   **Discrepancy:** Release 1 checks imported kinds only when it parses a report (`report.py:321`). Neither the file parser nor `check_idea` checks them:
    *   `Provenance.parse` (`document.py:246–270`) accepts `imported` on any kind.
    *   `_parse_entries` (`document.py:668`) does not look at the kind.
    *   `check_idea` checks imported provenance only for invariant 10 (`check.py:169–172`). Release 2 always writes `confirmed by` on imported conclusions, so that check passes.

    A release 2 file holding an imported `Q`, `R`, `O` or `RK` therefore loads, records and passes `idea check` under release 1 without complaint. Only an `*also in:*` line is refused (`parse_tail` raises "unknown link or note 'also in'", `document.py:235`).

    The "upgrade together" argument and the Detection column ("`idea check` on release 1 names the unknown line") hold only for files that carry `also in`.
*   **Fix:** State what release 1 really does. It refuses files with `also in` notes. It accepts imported entries of the new kinds silently, so a release 1 writer can keep adding to such a file, and `record` there refuses only new imported claims of those kinds. Then decide whether that is acceptable, or whether release 2 needs a marker that release 1 refuses.

## Major

### M1. Placeholders are numbered by first appearance, not by placeholder number, so the plan's Effects and receipts come out wrong

*   **Affected scope:** "The import staging file" example (Effects: `I-new1 → I-2, I-new2 → I-3, …`); the stage-result JSON `numbers`; the receipt `created`; CUJ 7 step 6; Phase 3 step 12 (`_effects`: "turn the staging file into a report"); step 18 (CUJ 7 receipt asserted).
*   **Discrepancy:** `apply_report` step 2 numbers placeholders in `report.placeholders` order (`apply.py:52–60`). `parse_report` builds that list in order of first textual appearance (`report.py:288–291`), and G§10 step 2 says the same. `test_record.py:52` pins this down: `{"I-new2": "I-2", "I-new1": "I-3"}`.

    In the example staging file, `Q-new1` sits in `## Open questions` before `## Insights`, and its provenance reads `from I-new2, CN-1`. A report rendered in section order therefore mentions `I-new2` first, which gives `I-new2 → I-2` and `I-new1 → I-3`. That is the reverse of the Effects, the stage JSON, the receipt and CUJ 7 step 6.

    The plan never says how the staging file becomes a report, or that the placeholder order must be imposed.
*   **Fix:** In step 12, require `_effects` and `merge` to build the `Report` with `placeholders` sorted by (prefix, placeholder number), or by order of addition, rather than by re-parsing rendered text. Add a test for a staged entry that cites a later placeholder.

### M2. `record IMPORT-NNN` and `replace` cannot cite placeholders already staged, because the existing parser refuses them

*   **Affected scope:** "Placeholders" ("a report to `record IMPORT-NNN` … may cite staged entries by theirs"); CUJ 7 step 5 (`Q-new1` derived from `I-new2`, sent with `idea record IMPORT-002`); `replace … --item C-2`, one directive line on stdin (for example `answer Q-2 by I-new1`); step 15 ("`record IMPORT-NNN` with unused ones accepted").
*   **Discrepancy:** `parse_report` refuses any placeholder used but not defined in the same report: "placeholder X is used but no new entry defines it" (`report.py:297–300`, G§10 step 1).

    `_Fakes` and `parse_tail` rely on every placeholder being defined. `apply_report` step 2 numbers only `report.placeholders`, so a staged placeholder cited in a later report would never be mapped.

    No step in the plan changes `report.py` for this. Step 3 lists only the `cite`, imported-kind, priority and `also in` changes.
*   **Fix:** Add to step 3 a `parse_report(text, known_placeholders=…)` mode that accepts placeholders already staged. In step 12, merge the staged entries into the report before numbering. Test both cases in step 15.

### M3. The staging file cannot be read by "the same parser and renderer"

*   **Affected scope:** "The import staging file" ("It is written in idea-file format, so the same parser and renderer read it"); step 3 (`parse_staging` and `render_staging`, "sharing the entry parser and renderer").
*   **Discrepancy:** Every layer of the release 1 parser rejects a staging file:
    *   `frontmatter.read_header` accepts exactly the 11 idea fields, in order (`frontmatter.py:21–33, 36–72`).
    *   `parse` hard-codes a 13-line header, the re-entry contract, and the exact section list including `Discarded`, `Resolution` and `History` (`document.py:716–760`).
    *   `HEADING_RE` accepts only numeric IDs (`document.py:21`).
    *   `Ref.parse`, `Provenance.parse` (`derived · from I-new2, CN-1`) and `parse_tail` (`*supports:* I-new1`) reject placeholders. `report.py` gets around this only with `_Fakes`.

    The plan does not list `frontmatter.py`, and does not say how placeholder references in provenance and tail lines are parsed. Step 3's "sharing the entry parser" would raise `SchemaError` on the staging example in this document.
*   **Fix:** Add `frontmatter.py (Modify)` for a staging header schema, including `sources` (a list) and `target_digest`. Say that `_parse_entries`, `Ref.parse`, `Provenance.parse` and `parse_tail` gain a placeholder-tolerant mode, or that staging reuses `_Fakes`. Reword "the same parser and renderer".

### M4. Computing Effects runs invariant 10, which refuses every staged imported conclusion

*   **Affected scope:** "Mergeable" and "Effects" ("applying the staging file to a copy of the target, exactly as a merge would"); step 12 `_effects`; CUJ 6 (`CN-new1` and `CN-new2` staged).
*   **Discrepancy:** `apply_report` ends with `check_idea`, and refuses on any failure (`apply.py:298–303`). That includes invariant 10, "imported conclusion with no 'confirmed by' note" (`check.py:169–172`).

    Staged conclusions may not carry `confirmed by`; only the merge adds the approver's name (merge step 5). A literal "exactly as a merge would" at staging time has no approver name. Every staging command for CUJ 6 would then be refused as unmergeable, and every imported conclusion listed as blocked.
*   **Fix:** In step 12, say that `_effects` writes a stand-in approver into staged conclusions, `confirm` and `risk … accepted` before applying (or skips invariant 10 for staged conclusions). Test it with a staged imported CN.

### M5. The writer's clock has no time of day, so lost checks cannot be detected or tested

*   **Affected scope:** "A running check that was lost" (30 minutes); `check.json` ("the session that started it, and when"); `findings.json` ("once resolved, how, when"); `status` `check` ("start time"); step 7 `prepare`; step 11 "Lost checks: a running check started 31 minutes earlier (clock set through the writer's clock)".
*   **Discrepancy:** `clock.py` provides only `today()`, a date taken from `IDEA_TODAY` or `datetime.date.today()` (`clock.py:7–12`). There is no time of day and no way to set one in tests, so "31 minutes earlier … through the writer's clock" assumes a facility that does not exist. No step lists `clock.py` as Modify.
*   **Fix:** Add `plugins/idea/lib/idea/clock.py (Modify)`: `now()` returning an ISO timestamp, overridable by an environment variable (for example `IDEA_NOW`), and use it in `review.py`.

### M6. Step 8's `.gitignore` change breaks a release 1 test the plan says passes unchanged

*   **Affected scope:** step 8 ("`writing()` … ensures the ideas folder's `.gitignore` lists `.imports/` and `.review/` as well as `.lock`"); NFR Compatibility ("Release 1's tests pass unchanged, except …"); Phase 2 exit test ("including release 1's tests unchanged (apart from step 6's two)"); Data ("before it writes anything under either folder").
*   **Discrepancy:** `test_store.py:132` (`SmallCommandsTest.test_open_and_select`) asserts `(r.ideas / ".gitignore").read_text() == ".lock\n"` after `open`. Today `writing()` writes `.lock\n` only when the file is missing (`store.py:103–105`). If `writing()` always adds `.imports/` and `.review/`, as step 8 says, that test fails.

    The Data section says something different: the lines are added only before a write under either folder. Followed literally, step 8 contradicts both the Data section and the compatibility claim.
*   **Fix:** Put the `.gitignore` update where the Data section says, at the first write under `.imports/` or `.review/` (not in `writing()` for every command). Alternatively, list `test_store.py::test_open_and_select` among the release 1 tests that change.

### M7. `open_conflicts` is defined as "the same pairs as the existing information item", but the two differ

*   **Affected scope:** step 5 (`Idea.open_conflicts(load)`: "with at least one side in this idea, the same pairs as the existing information item"); "Changes to `idea check`" ("The existing information item … is the list of open conflicts"); the gates (OQ7).
*   **Discrepancy:** `Idea.contradicting_pairs` (`document.py:595–611`), which feeds the `contradiction` information item (`check.py:193–194`), only looks at `contradicts` links written on this idea's own standing entries. A link written in IDEA-002 against an entry of IDEA-001 has one side in IDEA-001, but IDEA-001's item never sees it.

    The two definitions in step 5 therefore disagree. Following "the same pairs" means a conflict recorded from another idea does not gate `confirm` or `resolve` in the idea it targets. Following "at least one side in this idea" means scanning every idea, which neither the step nor the hook cost estimates account for.
*   **Fix:** Pick one definition. If incoming cross-idea links count, say that `open_conflicts` loads every idea (as `store.open_items` does for risks), and cost it in the session-start budget. If they do not count, drop "at least one side in this idea" and state the limit next to the contradicted-answer warning's "a link written in a third idea is not seen".

### M8. CUJ 11 invalidates an option, which the writer refuses

*   **Affected scope:** CUJ 11 step 5 ("records a report that invalidates O-5 (`move O-5 → D`, "contradicts I-1")", "O-5 invalidated"); "The commands", `findings --resolve` example ("O-5 invalidated in the report of 2026-12-16"); Phase 5 runs CUJ 11.
*   **Discrepancy:** `invalidated` is legal only for `R`, `A`, `I` and `CN` → `D` (`grammar.py:24`; G§5 "Legal moves"). `O` → `D` is `killed`. `apply_report` refuses: "O → D is not a legal 'invalidated' move; O → D is 'killed'" (`apply.py:107–116`).
*   **Fix:** In CUJ 11 and the `--resolve` example, change it to "kills O-5 (`move O-5 → D` · `killed` · …)".

## Minor

1.  **Step 13 names the wrong file for `idea check`.** It says `plugins/idea/lib/idea/check.py` gains "`check`: check every staging file". `check.py` holds only `check_idea`, `failures` and `parse_problem`. The whole-folder `idea check` is `store.check` (`store.py:453–500`), so the staging-file checks belong in `store.py`.
2.  **`hooks.prefix` has no hook input.** Step 10 says "`hooks.prefix`: append `--session <session_id>` from the hook input", but its signature is `prefix(ideas, data, cfg)` (`hooks.py:58`). The step must change the signature and its call in `session_start`. It must also say what happens when `session_id` is absent. `test_hooks.py:46` and `:70` send hook input without one.
3.  **`Result.added` duplicates `assigned`.** Step 4 adds "`added`: a list of `(placeholder, id)`", but `Result.assigned` already maps each placeholder to its id (`apply.py:20`, `52–60`), and it is returned as `record`'s `assigned`. Either reuse `assigned` or say why a second structure is needed.
4.  **There is no warnings count in the session-start summary line.** "Changes to `idea check`" says the new warning "counts in the session-start line's warnings". The summary line (`systemMessage`, `hooks.py:125–126`) is `N active, N stalled, N changed outside the writer`. Warnings appear only in each idea's context line ("…, N warnings", `hooks.py:109–111`). Reword to "the warning count in each active idea's context line".
5.  **The 2,000-character cap is not "summarized" today.** "The hooks" says lines beyond the cap "are summarized as release 1 does". Release 1 shrinks only the active and stalled blocks through fixed tiers (`hooks.py:119–123`), then cuts the whole context at 2,000 characters (`hooks.py:124`). The `tail` lines (outside changes, index) are never summarized. The plan must say whether the new per-idea and per-staging-file lines join the tiered block or the tail, which is cut without notice.
6.  **Pulled-change detection needs more than `OutsideChecker.changed`.** "When the record is missing or behind" needs to tell "matches HEAD and not the stored digest" apart from "matches the stored digest". `OutsideChecker.changed` (`digests.py:67–81`) returns one boolean for both cases. `bring_up_to_date` (step 7) must read `digests.load` and `gitutil.head_blobs` directly; say so.
7.  **There is no `run` helper to extend.** Step 11 says "`tests/helpers.py`: `run` gains a `session` argument". The helpers have `Repo.run` and `Repo.prefix` (`helpers.py:37–41`) and a module-level `run_cli`. Name `Repo.prefix`/`Repo.run`.
8.  **The performance tests need a fixture that does not exist.** Steps 11 and 15 call for `record --session` on a 1,000-line idea, and a 50-item staging file on a 1,000-line target. `tests/perf.py` `populate` builds 100 small ideas, each about 30 lines. The steps should list `tests/perf.py (Modify)`, or a new fixture builder.
9.  **`Session` cannot write staging files as it stands.** `Session.save` always calls `render(idea)` (`store.py:82–85`). Digests are recorded only for `Session.written` and `Session.removed` when `writing()` exits (`store.py:110–111`). The step that says staging writes and deletes "record the digest" should also say that `Session` gains a staging save and a delete that update `written` and `removed`.

## Nit

1.  **`Note` line number.** "`Note` (`document.py:156`)": the class is at line 153; 156 is `__init__`.
2.  **SKILL.md references.** Step 16 says "line 67's 'omit for must'", but that text is on line 68; line 67 is the link-lines bullet. The step also refers to "the directives table" and "the commands table". The first is a fenced code block under "Directives (one line each)", lines 70–83. The second is the table under "Other commands", lines 121–134.
3.  **idea-standard.md line range.** Step 17 says "For the reviewer" is lines 83–100. It runs to line 102: the output form and the `No findings.` rule are on 96–102 and are part of what is reordered.
4.  **One proposed test already exists.** Step 6, "an imported insight promoted to CN without `confirm` refused (invariant 10)", is already `test_record.py::test_confirmed_by_on_new_conclusion_and_imported` (lines 242–248).
5.  **Two items in step 3 need more detail.**
    *   The "use **cite** on the entry" refusal for `*also in:*` on a new entry must come before the generic check at `report.py:346–347`, or the generic message wins.
    *   `CUMULATIVE_NOTES` is said to be "used by … the documentation tests", but no step names those tests. `test_grammar.py` compares only `NOTES`.
