# Codebase details review: `idea-hostile-review.md` (stage 9, implementation readiness)

*   **Reviewer:** EGM Codebase Details Goldfish, Mode: REVIEW
*   **Document:** `docs/designs/idea-hostile-review.md`, mainly "Detailed Implementation Plan" (Phases 0–5), checked against "Technical Plan"
*   **Standard:** `.claude/skills/egm/resources/document_standards/implementation-readiness-standard.md`
*   **Code read:** `plugins/idea/` (identical to `0b9fead`, the commit the plan names: `git diff 0b9fead HEAD -- plugins tests` is empty) and `tests/` at the repository root.

## Summary

The plan names the right modules, and most functions it cites exist where it says: `parse_tail`, `Provenance`, `Entry`, `parse`, `render`, `open_conflicts`, `_parse_directive`, `conflict_message`, `other_linking`, `writing`, `diff`, `staging_diff`, `_quick_parts`, `copy_reviewer_files`, `write_counts`, `prunable`. `tests/` is at the repository root, so paths like `tests/test_record.py` are correct.

The gaps are of four kinds:

1.  The migration hook in `store.writing()` cannot work as written. It also leaves undecided what happens to files changed outside the writer, to invalid files and to check records.
2.  Hard-coded prefix lists outside `grammar.py`, and the strict header parser in `frontmatter.py`, are not in the file list. Without changes there, `FL` and the new staging header keys cannot be parsed.
3.  Code that reads every `pruned` History row as a question is not listed. A pruned Flaw would be re-added as a question.
4.  The phases, and the release 2 tests named as changing, do not match what the code needs: the alias removal crosses phases, Phase 1 changes behaviour, and test files and helpers are missing.

Count: 1 Blocker, 9 Major, 15 Minor.

---

## Blocker

### B1. The migration hook in `store.writing()` cannot work as described, and is undefined for outside changes, invalid files and check records

*   **Location:** Detailed Implementation Plan, step 7; Technical Plan, "Migrating release 2's contradictions", **When**.
*   **Code evidence:**
    *   `store.py:writing()` takes the lock with `open(d / ".lock", "a")` plus `fcntl.flock(LOCK_EX)`. `review.py:locked()` does the same. In one process, a second `open` and `flock` on the same file blocks, because each `open` is a separate open file description. Step 7 says `migrate_folder` runs "as one `writing()` session of its own" and that "`store.writing()` calls it before every writing command". Calling `writing()` from inside `writing()` deadlocks.
    *   `store.py:Session.load()` refuses a file that `digests.OutsideChecker.changed()` reports ("was changed outside the writer"), and a file that does not parse (`SchemaError`).
    *   `store.py:adopt()`, the only remedy for an outside change, runs inside `writing()`. So does `reindex()`.
    *   With `--session`, `review.py:summary()` marks an idea `uncovered` whenever `counts.json`'s `digest` differs from the file. `hooks.py:prompt()` hides counts on a digest mismatch.
*   **Problem:**
    *   The plan does not say how the migration shares the command's lock. It must commit separately ("saved even if the command is then refused"), so it needs its own `index.write` and `digests.record` before the command's session starts.
    *   The plan does not say what migration does with an idea file changed outside the writer, or one that does not parse. If migration loads files through `Session.load`, one such file makes every writing command refuse, `adopt` and `reindex` included, and the folder cannot be repaired with the writer. If migration bypasses the check, it adopts outside edits without telling anyone.
    *   The plan does not say whether migration calls `review.write_counts` or `review.bring_up_to_date`. Without them, after a migration every idea with a check record shows "changes not yet checked" in status and session start, and the prompt notice shows no counts, because every `counts.json` digest is stale.
*   **Fix:** In step 7, state the mechanism. For example: "`writing()` takes the lock, then calls `_migrate_if_needed(store)` with its own `Session`, which saves, runs `index.write` and `digests.record`, and calls `review.write_counts` for each migrated idea with a record, before it creates the command's `Session`." Decide and state the rules:
    *   a file changed outside the writer is skipped, or blocks migration, and either way `adopt`, `reindex` and `check` still run;
    *   an invalid file is skipped and reported;
    *   whether `migrate_folder` runs `check_idea` on what it writes.

    Add a test for each rule to step 9.

---

## Major

### M1. Hard-coded prefix lists outside `grammar.py` are not in the plan

*   **Location:** steps 2 and 3. Step 2 says "Prefixes, kind names, section keys … gain Flaws" in `grammar.py` only.
*   **Code evidence:** these lists do not read `grammar.py`:
    *   `document.py`: `PREFIX`, `PLACEHOLDER_RE`, `PLACEHOLDER_HEADING_RE`, and the regex in `Fakes.show_text` (`(?:CN|RK|R|A|Q|O|I|D)-\d+`). `HEADING_RE`, `ENTRY_ID`, `HISTORY_RE`, `REF_RE` and `ENTRY_ID_RE` derive from `PREFIX`.
    *   `report.py`: `PREFIX` and `NEW_HEADING_RE`. Also `DIRECTIVE_START_RE`, which has no `flaw`.
    *   `stagingfile.py`: `_PH` and `_EID`.
    *   `staging.py`: `ID_OUT_RE`, the regexes at `merged_text` (line 969) and `classify_findings` (line 1302), and the `last_used` key list in `_new_header`.
    *   `frontmatter.py`: `LAST_USED_KEYS` (see M2).
    *   `review.py:resolve_finding` checks `--entry` with `document.ENTRY_ID_RE`, so `--entry FL-4` (CUJ 17) is refused until `PREFIX` includes `FL`.
*   **Problem:** An implementer who follows steps 2–3 gets `FL-1` headings that do not parse as headings, `FL-new1` placeholders that `Fakes` does not restore, History rows for `FL-n` that do not match, and staging Effects that refuse `FL-new` items.
*   **Fix:** List each constant in steps 2–3, with the file, or change step 2 to "derive every prefix regex in `document.py`, `report.py`, `stagingfile.py` and `staging.py` from `grammar.PREFIXES` / `NEW_PREFIXES`". Add `flaw` to `DIRECTIVE_START_RE`. Add a `RESOLUTION_RES` pattern for `- <date> · flaws accepted · FL-2, FL-5` to step 3 (`document.py`). Today it accepts only the eight release 2 forms, and `parse` refuses any other Resolution line.

### M2. `frontmatter.py` is not listed, and its strict header parsing breaks `last_used` with `FL` and the optional `review` and `for_review` keys

*   **Location:** steps 3 and 10; "Changes to staging files" (`last_used` gains `FL`; `review` and `for_review` present only on some files; release 2 staging files are read).
*   **Code evidence:**
    *   `frontmatter.py:_is_last_used` requires `sorted(v) == sorted(LAST_USED_KEYS)`, the exact key set `R A Q O I CN RK C`.
    *   `read_header` refuses any key not in `fields` ("unknown header field"), any missing key ("is missing"), and keys out of order.
    *   `STAGING_HEADER_FIELDS` and `STAGING_NEW_HEADER_FIELDS` are fixed lists.
    *   `staging.py:_new_header` hard-codes the `last_used` keys. `staging.py:_add_report` indexes `last[p]`, which raises `KeyError` for `FL` on a release 2 file.
    *   `tests/test_frontmatter.py` (lines 49–89) and `tests/test_stagingfile.py` (line 16) assert the exact key set.
*   **Problem:**
    *   If `FL` is added to `LAST_USED_KEYS`, every release 2 staging file fails to parse. That contradicts "A release 2 staging file is read".
    *   An optional key (`review` only on hostile files, `for_review` only with the flag) cannot be expressed with the current field lists.
    *   The plan puts these in `stagingfile.py`, which only calls `read_staging_header`.
*   **Fix:** Add `plugins/idea/lib/idea/frontmatter.py` (Modify) to step 3. Decide:
    *   whether `last_used` accepts the release 2 key set and the reader fills in `FL: 0`;
    *   how optional trailing keys are parsed and kept in order, for `target: "new"` and target files.

    Add `tests/test_frontmatter.py` to step 4b.

### M3. Every `pruned` History row is read as a pruned question; a pruned Flaw would be re-added as a question

*   **Location:** step 5 ("After reopening and re-adding questions, reopen and re-add Flaws") and step 8 (`prune`). Neither says to restrict the question code to questions.
*   **Code evidence:**
    *   `apply.py:_apply_report`, step 6: `for row in [r for r in before.history if r.op == "pruned"]` calls `answer_entity_stands(Ref(row.new))`. If the entry `row.new` stood before and not after, it creates `Q-n` with `row.note` as its headline. For a pruned Flaw, `row.new` is its fix, which can be an insight (CUJ 14: FL-2 is fixed by I-12 and then pruned). When I-12 is later invalidated, this loop re-adds a **question** whose headline is the Flaw's History note, beside the Flaw re-add the plan adds.
    *   `check.py:check_idea` emits `pruned-answer-gone` for any `pruned` row whose `row.new` was taken down from another idea.
    *   `apply.py:_take_down` adds every `pruned` row whose `row.new` is the taken-down entry to `answers` (`answers += [row.old for row in c.history if row.op == "pruned" …]`).
    *   The `readded_from` sets in `apply.py` and `check.py` collect every single-source `derived` entry. Re-added Flaws join them; that is harmless but should be stated.
*   **Fix:** In step 5 (`apply.py`) and step 8 (`check.py`), filter these three uses to `prefix_of(row.old) == "Q"`. Run the new Flaw logic over `prefix_of(row.old) == "FL"` rows. Add a test to step 9: a pruned Flaw whose fix is an insight, then invalidated, re-adds one Flaw and no question.

### M4. `templates/idea.md` is not listed, so every idea opened by release 3 would be "not yet migrated"

*   **Location:** the plan's file list. Step 3 says "`render` writes the section when it is [migrated]".
*   **Code evidence:** `store.py:open_idea()` and `staging.py:new_target()` build new ideas with `new_idea(..., template=_template())`, which parses `plugins/idea/templates/idea.md`. The template has no `## Flaws` or `### Fixed`.
*   **Problem:** A new idea, opened directly or by `stage --new`, parses as not migrated. The next write migrates the folder again, session start says "1 idea not yet migrated", and `merge` of a `--for-review` import produces an idea without the section, while CUJ 13 needs Flaws merged into it.
*   **Fix:** Add `plugins/idea/templates/idea.md` (Modify) to step 3: add `## Flaws` / `*(none yet)*` / `### Fixed` / `*(none yet)*` between `## Risks` and `## Discarded`. Add a test that `idea open` and `stage --new` produce a migrated file.

### M5. The phases do not leave the suite passing as the plan claims: the `open_conflicts` alias crosses phases, and Phase 1 changes behaviour

*   **Location:** step 2 versus step 3 and Phase 1's exit test; step 6 ("the alias is removed") versus steps 10–12; Phase 2's exit test.
*   **Code evidence:**
    *   Step 2 removes `contradicts` from `grammar.REPORT_LINKS`. `report.py:parse_report` then refuses it on new entries ("written by the writer, not in a report"), and `_parse_directive` refuses `**link … · contradicts`. Step 3 says "A `contradicts` link is still accepted in this phase", which contradicts step 2. Phase 1's exit test says "release 2's tests are unchanged … no behaviour changes yet". `tests/test_record.py`, `tests/test_import_cujs.py` and `tests/test_staging.py` write `contradicts` through reports.
    *   `open_conflicts` is called in `staging.py:compute()` and `staging.py:merge()`, `review.py:write_counts()`, `status.py:_summary()`, `store.py:resolve()` and `store.py:check()`, and `apply.py:_apply_report()`. Step 6 (Phase 2) removes the alias. `staging.py`, `review.py` and `status.py` are not changed until steps 10–12 (Phase 3), so Phase 2 ends with `AttributeError`.
    *   Phase 2's exit test requires CUJ 14 to pass. CUJ 14 step 3 merges a staged `C-1 · **flaw FL-2 → fixed by I-new1**`, and staged `flaw` directives are built in step 10 (Phase 3).
*   **Fix:**
    *   In step 2, keep `contradicts` in `REPORT_LINKS` until step 5, as step 3 says.
    *   Move the alias removal to the end of step 12, or list the `staging.py`, `review.py` and `status.py` call sites in step 6.
    *   Change Phase 2's exit test to "CUJ 14 steps 1–2 and 4–5, CUJ 15, CUJ 16", and add CUJ 14 step 3 to Phase 3's exit test.

### M6. The release 2 tests that must change are under-listed, and test helpers and fixtures are not addressed

*   **Location:** step 6, step 4b, Phase 4's exit test; NFR "Compatibility" ("Release 2's tests pass except those that assert the open-conflict rule, `contradicts` being written by a report, and `open_conflicts` fields").
*   **Code evidence:**
    *   `contradicts`, `conflicts` or "Open conflicts" appear in `tests/test_check.py` (17 lines: `contradiction` information, `contradicted-answer` warnings, take-down fixtures `IDEA12`), `tests/test_document.py` (5: `contradicting_pairs`, round-trips), and `tests/test_stagingfile.py` (6: `- Open conflicts added:` round-trips and `same_but_for_numbers`). None is in step 6. Step 4b lists `test_check.py` and `test_stagingfile.py`, but only for new Flaw cases.
    *   `tests/helpers.py:make_idea` and `tests/perf.py:populate` and `big_idea` write release 2 files with no `## Flaws`. Under release 3 each is "not yet migrated". The first writing command in any test then migrates the whole folder, which rewrites files and their `updated` header and may add a `migrated` result field and a "not yet migrated" warning. That affects:
        *   exact-text assertions, for example `tests/test_record.py:565` (`render(old) == expected`);
        *   exact result dicts in `tests/test_cli.py:19,32`, `tests/test_cujs.py:16`, `tests/test_lifecycle.py:251` and `tests/test_review.py:324,363`;
        *   warning counts in `tests/test_status.py` and `tests/test_hooks.py`;
        *   `tests/test_store.py`, which writes raw and invalid files and expects specific refusals (lines 21–46, 109–110). See B1.
    *   The perf fixtures would time a 100-idea migration inside every timed write.
*   **Fix:**
    *   Add `tests/test_check.py`, `tests/test_document.py`, `tests/test_stagingfile.py`, `tests/test_frontmatter.py`, `tests/test_store.py`, `tests/test_cli.py`, `tests/test_cujs.py` and `tests/perf.py` to the plan, each with a mode.
    *   Decide in step 6 whether `make_idea` writes the `## Flaws` section by default, with a `migrated=False` switch for migration tests. Decide whether `migrated` is always present in results or only when non-empty.
    *   Add the new performance cases from the NFR to `tests/perf.py`: migration of 100 ideas, and `record --session` with 50 Flaws.

### M7. `bin/idea` changes for `stage --hostile`, `--for-review`, `--critic` and the migrate result are in no step; result fields are not wired through `store.py` and `staging.py`

*   **Location:** step 10 (`stage --hostile`, `stage --for-review`) and step 12 (`--critic`); step 5 ("The result gains `fixable`") and step 7 (`migrated`).
*   **Code evidence:**
    *   `bin/idea:build_parser` has no `--hostile` or `--for-review` on `stage`, and no global `--critic`.
    *   `bin/idea:main` always calls `report_text()` for `stage`, which reads stdin when `--report` is absent. With `--hostile`, "no report is read", so the command would block on stdin.
    *   `kw` passes only `session`, `auto_check` and `persona`.
    *   `store.py:record()` builds its output dict field by field (`assigned`, `moved`, `reopened`, `readded`, `progress`, `warnings`, `budget`, `taken_down`). `staging.py:merge()` does the same (`created`, `changed`, … `conflicts`). Neither passes on new `Result` attributes.
*   **Problem:** Step 10's file list (`staging.py`, `stagingfile.py`) cannot deliver `stage --hostile` or `--for-review` from the command line. `fixable`, `reopened_flaws`, `readded_flaws` and `migrated` are set on `Result` but never reach the agent. No step says what the merge receipt holds: the spec wants "the Flaws created, those recorded as rejected, and the idea's open Flaw count". No step says whether `merge`'s `conflicts` key is removed.
*   **Fix:**
    *   Add `bin/idea` to step 10: the two `stage` flags; skip `report_text()` with `--hostile`; refuse `--hostile` with `--new`, with a report, and without `--session` or `--critic`; pass `critic` through `kw`.
    *   Add `store.py:record()` to step 5, and `staging.py:merge()` and `staging.py:_result()` to step 10, each with its result keys.
    *   State the hostile result shape exactly. The spec's `{"ok": true, "import": …, "hostile": …}` differs from `staging._result`, which returns `"id"`, `"target"`, `"items"` and `"digest"`.

### M8. `counts.json` holds only numbers, so the prompt notice cannot name Flaws and their types

*   **Location:** step 11 ("`write_counts`: `open_flaws` in place of `open_conflicts`"); "Hooks and status", **The prompt notice** ("· 3 open Flaws (FL-1 contradiction, FL-4 gap, FL-6 error)").
*   **Code evidence:** `hooks.py:prompt()` reads only `.review/<ID>/counts.json`, and only when its `digest` matches the file. It never parses the idea. `review.py:write_counts()` writes `digest`, `open_findings`, `open_conflicts`, `uncovered` and `running`.
*   **Problem:** With only `open_flaws`, the notice can show a count but not the identifiers and types the spec requires. Open contradictions of other ideas (OQ6) need their own idea named ("FL-3 in IDEA-002").
*   **Fix:** In step 11, add a field such as `"flaws": [{"id": "FL-1", "type": "contradiction", "idea": null}, …]` to `counts.json`, written by `write_counts`. Step 12's `hooks.py:prompt()` renders at most five, then "and N more".

### M9. The import matching table and the standard's import rule still write `contradicts`

*   **Location:** "The import matching table" ("changes in three rows; every other row is unchanged"); "The idea standard" ("Importing": only importing for review).
*   **Code evidence:**
    *   `plugins/idea/skills/idea/SKILL.md:170` has a fourth row that writes the retired link: "conflicts with an entry of a resolved idea that the target links to | a new imported entry that `contradicts` it".
    *   `plugins/idea/standards/idea-standard.md:110` (section "Importing") tells the stager to use "`contradicts` whenever the source and an entry cannot both hold".
    *   The standard's "Quick consistency check" (lines 132, 141, 146) and its example (line 166) define a recorded contradiction as a `contradicts` link.
*   **Problem:** If the plan is followed as written, the skill and the standard keep telling the agent to stage `contradicts`, which step 5 makes the writer refuse. The "every other row is unchanged" statement contradicts "No report writes `contradicts`".
*   **Fix:** Add the resolved-idea row to "The import matching table": "a new imported entry, and a contradiction Flaw (reviewer `import`) targeting it and the entry in the resolved idea; settling it is a take-down after the merge". In step 14, list the bullets of `idea-standard.md` to rewrite: line 110 under "Importing"; lines 132, 141, 146 and the example at 166 under "Quick consistency check"; line 73. Also list `SKILL.md` lines 72, 94, 114, 123, 136, 143–144, 168–173, 194, 206, 212, 255, 266, 283, 285–295, 323, 333–340.

---

## Minor

### m1. `prunable` is in `apply.py`, not in the files step 8 names

*   **Location:** step 8, which is headed "`check.py`, `store.py`".
*   **Evidence:** `apply.py:prunable` (imported by `store.py` and `staging.py`). `store.py:prune()` refuses any non-`Q` entry ("is not a question").
*   **Fix:** Name `apply.py:prunable` and `store.py:prune` in step 8.

### m2. Other users of `contradicts` and conflicts that the plan does not list

The "What else uses `contradicts`" table and steps 5–12 leave out:

*   `store.py:_contradicts_targets()`, which picks the ideas whose `counts.json` is refreshed. It is called from `record`, `archive`, `restore`, `adopt` and `staging.merge`, and must become "ideas an open contradiction Flaw targets".
*   `store.py:check()`, which emits cross-idea `contradiction` information (lines 795–804). It is the natural place for "an open contradiction of another active idea that targets an entry here"; step 8 says only `check.py`.
*   `status.py:status()`, whose `into` map is built from `contradicts` links (lines 82–89).
*   `staging.py:classify_findings()`, which splits `val["conflicts"]` on " contradicts " (line 1281).
*   `document.py:contradicted_answers()`, which must read Flaws (step 8 names only the `check.py` warning).
*   `hooks.py:_distinct_conflicts()` and `_check_line()`.
*   `apply.py:_take_down()` refusal texts ("settle the conflict there with a move", "an archived idea holds no open conflict").
*   `conflict_message`'s hint for a side in a resolved idea ("take it down from here with …"). The Flaw message of step 5 should keep it for a contradiction of this idea whose other target is in a resolved idea.

**Fix:** list each in the step that owns its file.

### m3. `grammar.NOTES` maps a note to a single kind

*   **Location:** step 2 ("`state` and `reopened` allowed on two kinds each").
*   **Evidence:** `grammar.py:NOTES` maps each note to one kind. `report.py:parse_report` compares `G.NOTES[t.kind] != prefix`.
*   **Fix:** In step 2, change the value type to a set and update the `report.py` comparison. `document.py:Note.render()` and `parse_tail()` need `fixed by` and the Flaw `reopened` form (`fix now`), and `state: open` with a person (today's `open` form has no person). Say so in step 3.

### m4. Merging and moving Flaws, `supersedes` to a Flaw, and links on or to Flaws

*   **Location:** step 5; "Changes to the grammar", items 1 and 6.
*   **Evidence:** `apply.py`'s `merge` checks only that the two kinds are equal, so two `FL` entries would merge. `move` refuses `RK` explicitly; `FL` falls through to the generic "not a legal move" message. `grammar.LINKS["supersedes"]` is `LinkRule(ANY, ANY, …, same_kind=True)`, which allows a Flaw to supersede a Flaw, and the spec forbids it.
*   **Fix:**
    *   Add explicit refusals to step 5 for merging or moving an `FL`.
    *   Add to step 2 that `supersedes` does not point to `FL`.
    *   Decide whether a Flaw may carry or receive `rests on`, `supports`, `narrows` and `mitigates`. The plan leaves this to the implementer.

### m5. The reviewer's free-text rule (no `; `) has no home in the code

*   **Location:** item 3 ("free text, no `, ` and no `; `").
*   **Evidence:** `document.py:free_text_error` checks only ` · `, line breaks, `, ` and surrounding spaces.
*   **Fix:** In step 3, add a semicolon option to `free_text_error`, or a check in `Provenance.parse` for `reviewed`.

### m6. Fixed Flaws need a section key and an entry flag, like `Qr` and `Entry.resolved`

*   **Location:** step 3.
*   **Evidence:**
    *   `document.py:Idea.section_key` returns `"Qr"` only for questions. `_parse_entries` sets `e.resolved` from the section, and `want = "Q" if key == "Qr"`. `set_resolved()` moves an entry between sections.
    *   `check.py` invariant 1 checks number order per `SECTION_KEYS`.
    *   `stagingfile.py:parse_staging` expects an exact list of headings, so a release 2 staging file (no `## Flaws`) must still parse.
*   **Fix:** Name the new section key (for example `FLf`), the `Entry` flag, a `set_fixed()` helper, and the parsing of staging files without the section.

### m7. Quick bundles would list Flaws twice

*   **Location:** step 11.
*   **Evidence:** both `review.py:_quick_parts` and `staging.py:_quick_parts` already add every entry with a link to a changed entry ("one step along links … both ways"). A Flaw's `targets` link would add it there unmarked.
*   **Fix:** Say which `_quick_parts` gets the change (both). Leave `FL` out of the generic reverse-link pass so Flaws appear only under the `FLAW (not under review)` mark.

### m8. `copy_reviewer_files` would drop the `critic` entry on ordinary checks

*   **Location:** step 11.
*   **Evidence:** `review.py:copy_reviewer_files(store, persona)` rebuilds `reviewer.json` from what it copies in that call (`if out != rj: _write_json`). `start_check` calls it on every check with no critic, so each check would remove `critic`. It returns a 3-tuple that `start_check` unpacks.
*   **Fix:** State the new signature and return value, and that the `critic` key is kept when no critic is passed.

### m9. `store.review_bundle` is missing from step 12

*   **Location:** step 12 (`review-bundle IMPORT-NNN --hostile`).
*   **Evidence:** `store.py:review_bundle()` calls `review.prepare`, and `bin/idea` requires `--session` for `review-bundle`.
*   **Fix:** Add `store.py:review_bundle` (a `hostile` argument that calls `build_hostile_bundle`) to step 12.

### m10. Session-start lines for hostile staging files need `staging.summaries` and `hooks._import_line`

*   **Location:** "The staging file of a review" and "hostile review not finished".
*   **Evidence:** `staging.py:summaries()` returns `id`, `target`, `items` and `blocked`. `hooks.py:_import_line()` renders `- IMPORT-002 → IDEA-001, 7 items`.
*   **Fix:** In step 12, name the new `review` and Flaw-count fields and the line form.

### m11. "Not yet migrated" counts only active ideas

*   **Location:** "Hooks and status".
*   **Evidence:** `status.py:status()` adds only active ideas to `ideas`. Migration covers ideas of any status.
*   **Fix:** Say where the count of unmigrated ideas of every status is computed. A top-level `not_migrated` list in `status` would do.

### m12. A release 2 staging file's merge is not refused just because its Effects are rewritten

*   **Location:** "Changes to staging files", last bullet ("such a file's merge is refused once with `"effects_changed": true`").
*   **Evidence:** `staging.py:merge()` refuses only when `not same_but_for_numbers(shown, view.value)` or something is blocked. A changed rendering alone is refreshed and saved (`refreshed = True`) and the merge goes on. With `Open conflicts added: none` and no Flaw effects, the normalized values can be equal.
*   **Fix:** Either state the rule in `stagingfile.py:same_but_for_numbers` or `_normalized` (for example, a value read from the release 2 form always counts as changed), or drop the claim. Also state what happens to a staged `contradicts` link in a release 2 staging file. After step 5 it becomes a blocked item; say so in that bullet.

### m13. Paths and file modes are not all repository-relative or marked

*   **Location:** steps 3, 4, 7, 8, 10–12 and 15; Phase 0.
*   **Evidence:**
    *   Steps 3, 4, 7, 8 and 10–12 give bare names (`check.py`, `bin/idea`) where the standard asks for repository-relative paths (`plugins/idea/bin/idea`).
    *   Step 15's `README.md` is the root `README.md`; there is no `plugins/idea/README.md`.
    *   Phase 0's `docs/designs/idea-hostile-review-phase0/scripts/build_bundle.py` and the build notes file are not marked Create.
    *   Step 15 leaves out `docs/releases/README.md` (the release table) and `docs/spec-history/`, which `docs/releases/README.md`'s release process requires.
*   **Fix:** Use full paths, mark each file Create or Modify, and add the release-process files.

### m14. The Flaw condition must map the IDs that `report.confirms()` returns

*   **Location:** step 5.
*   **Evidence:** `report.py:Report.confirms()` returns placeholders and pre-move identifiers from the unrenumbered report. Today's check (`apply.py`, after step 8) needs no mapping, because it is idea-wide.
*   **Fix:** In step 5, map each confirmed ID through `mapping` and `local()`/`moved_map`, then follow it forward, before calling `flaws_targeting`.

### m15. Reuse opportunities not named

*   **Location:** step 11 (`build_hostile_bundle`).
*   **Evidence:** `staging.py:SOURCE_LIMIT` (400), `staging.py:_fence`, `staging.py:passages_part` and `review.py:DATA_LINE` already implement "each source under 400 lines whole, in a fence" and the data line. `review.py:_other_ideas_linking` already scans for ` in IDEA-NNN`, which step 8's `other_linking` extension partly duplicates.
*   **Fix:** Name these helpers in step 11 and step 8 so they are reused rather than rewritten.
