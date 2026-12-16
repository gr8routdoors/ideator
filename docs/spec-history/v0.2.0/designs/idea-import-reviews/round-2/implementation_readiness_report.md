# Stage 9: implementation readiness review of idea-import.md (decd28d, lines 904–1223)

Reviewer: Implementation Readiness Goldfish (Mode: REVIEW). Standard: `implementation-readiness-standard.md`.
Scope: "Detailed Implementation Plan" to the end, read against lines 1–903, `idea-grammar.md`, `idea-plugin.md`, and the release 1 code under `plugins/idea/` and `tests/`. The plan cites commit `5db875c`; the code under `plugins/` and `tests/` has not changed between `5db875c` and `decd28d`.

## Verdict

**Not ready. No Blockers, 9 Majors.** The plan is well phased, every step names the file it touches, and most of the design's promises have a step and a test. But the code shows that several of the staging and checking parts depend on decisions the plan leaves to the implementer:

*   how a staging file with placeholder IDs is parsed;
*   how the effects are rendered and compared;
*   how a refusal is traced back to an item;
*   how staged conclusions get through invariant 10 before they are merged.

One step also contradicts the plan's own exit test for release 1 compatibility.

| Severity | Count |
|---|---|
| Blocker | 0 |
| Major | 9 |
| Minor | 14 |
| Nit | 5 |

## Majors

### M1. Step 8's `.gitignore` rule breaks a release 1 test that the Phase 2 exit test says must pass unchanged

*   **Scope:** step 8, first bullet; Phase 2 exit test; NFR "Compatibility"; `plugins/idea/lib/idea/store.py:103–105`; `tests/test_store.py:132`.
*   **Finding:** Step 8 makes `writing()` add `.imports/` and `.review/` to `.gitignore` on every writing command. `tests/test_store.py:132` asserts that after `open` the file `.gitignore` reads exactly `".lock\n"`. The Phase 2 exit test ("release 1's tests unchanged, apart from step 6's two") therefore cannot pass. The design (line 776) uses a narrower rule: add each line "before it writes anything under either folder". That rule keeps the test passing, because the test passes no `--session` and stages nothing.
*   **Guidance:** Implement the design's rule. Add a helper `ensure_ignored(ideas_dir, line)` that `review.py` calls before it creates `.review/<ID>/`, and that `staging.py` calls before it creates `.imports/`. Leave `writing()` as it is. Add a test that `.review/` is appended once (step 11 already has one) and that `.imports/` is too (step 15 has none).

### M2. How a staging file with placeholders is parsed and rendered is not specified, and `frontmatter.py` is not in the file list

*   **Scope:** step 3 (`Staging`, `parse_staging`, `render_staging`); step 1 (G§13); `document.py:21–24` (`HEADING_RE`, `ENTRY_ID_RE`, `REF_RE`); `frontmatter.py` (`HEADER_FIELDS`, `read_header`).
*   **Finding:** Step 3 says `parse_staging` "shares the entry parser". But the entry parser accepts only numeric IDs: `HEADING_RE` matches `R-1`, not `R-new1`, and `Ref.parse`/`REF_RE` reject placeholders inside links and `derived` provenance (`from I-new2, CN-1`). `frontmatter.read_header` accepts only the eleven idea header fields, in a fixed order. So staging needs either a parameterized parser or the report parser's `_Fakes` trick, and a second header schema in `frontmatter.py`, which no step lists. The exact text of the staging file is also left open, although parsing must be byte-exact:
    *   the title line for a target (the example ends in "…": is the title truncated, and to how many characters?) and for `new`;
    *   the fixed line "Nothing in this file is in IDEA-001 yet. …";
    *   whether `### Resolved` appears under "Open questions";
    *   where `budget_lines` goes in the header;
    *   the line grammar of `Changes` and `Effects`.

    Step 1 hands all of this to whoever writes G§13 in Phase 1, so the implementer makes these decisions.
*   **Guidance:** In step 1 or step 3, give the G§13 EBNF:
    *   the header field order, with `budget_lines` last and present only for `new`;
    *   the title line `# IMPORT-NNN — Import into IDEA-NNN: <title>` in full, or with a stated truncation rule;
    *   the intro line, verbatim, for both cases;
    *   the section list (state whether `### Resolved` appears);
    *   `change-line = "- C-" n " · " directive`;
    *   one production per Effects line.

    State how placeholders are admitted. For example: "`parse_staging` swaps placeholders through `report._Fakes` before calling `_parse_entries`, and `Entry.id` keeps the placeholder". Add `frontmatter.py` (Modify): `STAGING_HEADER_FIELDS`, `read_staging_header` and `write_staging_header`.

### M3. `record IMPORT-NNN` and `replace` cannot cite staged placeholders: `parse_report` refuses undefined placeholders

*   **Scope:** step 3 (`report.py`); step 12 (`record_staging`, `replace`); design "Placeholders" (a report "may cite staged entries by theirs").
*   **Finding:** `parse_report` raises "placeholder X is used but no new entry defines it" for any placeholder not defined in the same report (`report.py`, the loop after "Placeholders: order of first appearance"). Each of these is therefore refused:
    *   CUJ 7 step 5, `Q-new1` `derived` from `I-new2`;
    *   `replace --item C-2` with `**answer Q-2 by I-new1**`;
    *   a replaced entry that links to another staged entry.

    The plan does not give the parser change, nor the check that a new placeholder is unused (the design requires it; step 15 tests it).
*   **Guidance:** In step 3, add `parse_report(text, known_placeholders=frozenset())`. Placeholders in `known_placeholders` may be cited but not defined, and defining one of them is refused with "placeholder X is already staged; use an unused one (next: X-newN)". `staging.py` passes the staging file's live placeholders, plus the retired ones so that reuse is refused. State how "retired" placeholders are known after a drop: the highest placeholder number ever used per prefix must be stored, for example in the header or in `.imports/IMPORT-NNN.json`. The design says placeholders are "not reused after a drop", but a dropped placeholder leaves no trace in the file.

### M4. Effects: rendering, ID mapping and the "numbers left out" comparison are undefined

*   **Scope:** step 12 (`_effects`); merge step 4; step 4 (`Result.changed`); step 15, "Effects match the merge".
*   **Finding:** `_effects` applies the staging report to a copy of the target. The `Result` and `check_idea` messages then carry real IDs: the copy reports "I-3 contradicts CN-1", while Effects and the staging result show "I-new2 contradicts CN-1". The plan does not say:
    *   how warnings, conflicts, reopen/re-add and set-aside lists are mapped back to placeholders;
    *   what the `how` strings of `Result.changed` are for each directive kind (the receipt shows only "also in" and "answered by I-2");
    *   what "numbers" means in "compare … with the numbers left out". The "Size after merge" line changes whenever the target grows, so if it counts, CUJ 8's closing case ("only an unrelated entry added → merges") fails.

    The step 15 test "staging result's … conflicts and warnings equal the receipt's" cannot hold literally, because one uses placeholders and the other numbers.
*   **Guidance:** Define a structured effects value, for example `{"changes": [(entry, how)], "reopens": [...], "readds": [...], "set_aside": [...], "conflicts": [...], "warnings": [...], "blocked": [...]}`, built from `Result` with a reverse map {number → placeholder} applied to every ID. Give the `how` vocabulary for each directive: `also in`, `answered by X`, `moved to X`, `merged into X`, `linked <name> X`, `confirmed`, `priority P`, `risk S`. Merge step 4 compares that value with the parsed Effects section, ignoring the `numbers` map and `size`. Render Effects from the same value. In step 15, compare after mapping the receipt's numbers back through `created`.

### M5. "Blocked" items: a refusal without a report line cannot be traced to an item

*   **Scope:** step 12 (`_effects`, `_blocked`); design "Mergeable"; `apply.py` step 8 (`"the report would break " + bad[0].message`) and step 4's new OQ7 refusal.
*   **Finding:** The plan says "a refusal names the item; `_blocked` removes it and applies again". Refusals from G§10 steps 3–5 name a report line, which can be mapped to an item if the generated report keeps a line → item table (the plan does not say it does). But invariant failures (step 8) name a numbered entry in the result, and the new open-conflict refusal names an entry pair. Neither names a line or an item. The implementer must decide how to blame an item, or the loop cannot end.
*   **Guidance:** Specify:
    1.  The staging → report conversion returns `{report line: item}`.
    2.  `Refused` gains an optional `line` attribute, set by every "report line N" refusal.
    3.  For a refusal with no line (invariants, OQ7), `_blocked` removes items one at a time, in reverse order of addition, and marks blocked the first item whose removal lets the rest apply. Or use another stated rule.
    4.  The loop is bounded by the item count.

    Add a step 15 case for a target change that triggers an invariant failure.

### M6. Staged conclusions fail invariant 10 when effects are computed, so every one would be "blocked"

*   **Scope:** step 12 (`_effects`, "Mergeable"); merge step 5; `check.py:172` (`imported-unconfirmed` is a failure); grammar item 7 (a staged CN "may not carry" `confirmed by`).
*   **Finding:** A staged imported conclusion carries no `confirmed by`. Merge step 5 adds the approver's name, but `_effects` runs at every staging command, before any approver is known. Applied as is, `apply_report` step 8 refuses it under invariant 10. Every staging command with an imported CN (CUJ 6) would then be refused as unmergeable, or the CN listed as blocked. The same holds for a staged `confirm` or `risk … accepted` directive, which needs a person to parse at all.
*   **Guidance:** In step 12, state that `_effects` builds the report exactly as merge step 5 does, with a fixed stand-in approver (for example `"(approver)"`), and that no stand-in reaches Effects. Make both use one function, `to_report(staging, approver)`. State what name a staged `confirm` directive carries in the staging file (any, replaced at merge, per the design) and test it.

### M7. Time-of-day for check records needs a clock the code does not have; `clock.py` is not in the file list

*   **Scope:** step 7 (`check.json` "when"; the 30-minute lost rule); step 11 "Lost checks" ("clock set through the writer's clock"); `plugins/idea/lib/idea/clock.py`.
*   **Finding:** `clock.py` offers only `today()`, overridable through `IDEA_TODAY`. A running check's start time and the 30-minute rule need a timestamp, and the test needs a way to set it. No step adds `clock.now()` or a test override. `status`'s `check` field ("start time") and session start's "a check was lost" need the same value.
*   **Guidance:** Add `clock.py` (Modify): `now()` returns an aware UTC ISO-8601 string, overridable by `IDEA_NOW`. `check.json` stores `started` in that form. `review.LOST_AFTER = timedelta(minutes=30)`. Add `tests/helpers.set_now()`.

### M8. On-disk and output schemas of the check record and the bundle are left to the implementer

*   **Scope:** step 7 (`check.json`, `findings.json`, `counts.json`, `bundle-N.md`); step 9 (`findings` results); design "What the writer keeps" and "The bundle".
*   **Finding:** The design lists what each file holds, but not its keys or layout. Hooks, status, `idea check`, `carry_over` and the tests all read these files, and the reviewer and the standard's "Quick consistency check" section read the bundle. Undecided:
    *   the JSON keys of a finding (`id`, `entry`, `problem`, `fix`, `check`, `resolved: {how, when, entry}`?);
    *   the keys of `counts.json` and `check.json`;
    *   the result of `findings ID` (list), `findings --resolve` and `discard`;
    *   the bundle's markdown layout: part headings, how `NEW`/`CHANGED` is marked, how entries from other ideas are labeled, how source passages are fenced "as data", and how "passage not found" and "read the source at <path>" appear.
*   **Guidance:** Add a schema block to step 7 for each JSON file and each result, and a bundle template, which Prototype 2 should fix and then use. Have step 17's "Quick consistency check" section refer to the template's part headings.

### M9. Test plan gaps for behavior the design promises

*   **Scope:** steps 11, 15 and 18.
*   **Finding:** These promised behaviors have no test:
    *   **`idea check` on staging files** (form, outside change, target closed → warning, and per-file findings, uncovered change and lost check as information). Step 13 implements it; step 15 has no case, and `tests/test_check.py` is not in step 15's file list.
    *   **The merge gate's non-confirming conditions:** a merge refused for an open finding, or an uncovered change, on the staging file. Step 15 tests only "stages a conclusion → needs a full check".
    *   **`review-bundle --full` on a staging file,** whose bundle is the target as it would read after the merge.
    *   **`--restart` by the same session** (allowed); only the refusal for another session is tested.
    *   **`findings --resolve` on a staging file, naming a placeholder** (CUJ 6 step 4 resolves "naming O-new3 and I-new1"), and the automatic "item dropped" resolution on `drop`.
    *   **Step 18's CUJ 8:** it lists CUJ 8 but gives no assertions; the only named CUJ 8 test is in step 15.
    *   **The `contradicted-answer` warning counted in session start's warnings** (step 5 says it is, via `status.py:19`).
*   **Guidance:** Add each as a bullet in step 15 (and add `tests/test_check.py` to step 15's file list), and give step 18's CUJ 8 assertions: refused once, C-2 blocked, the final numbers, and `checked: false`.

## Minors

1.  **Step 4, `Result.added`** duplicates the existing `Result.assigned` (`apply.py:19`, a placeholder → ID dict). State whether `added` replaces it or is derived from it, or drop it.
2.  **A new staging file's baseline** (steps 7 and 12). `bring_up_to_date` makes a baseline "from the file as it stands", but before `stage` there is no file. State that a new staging file starts with an empty `checked.md`, so the whole file is uncovered and `stage` returns `review` (CUJ 6 step 1). Without this, the literal rule makes the first stage have nothing to check.
3.  **`counts.json` without `--session`** (step 8: "`write_counts` runs after every write"). This contradicts step 11's "without `--session`, no `.review/` is created". The design also needs open conflicts in the prompt notice whether or not a record exists (OQ7). State that `write_counts` runs only with `--session`, and that the prompt hook computes conflicts by parsing the selected idea when there is no `counts.json`, or accept that the notice omits them.
4.  **`hooks.prefix` signature** (step 10). `prefix(ideas, data, cfg)` has no hook input. Give the new signature, and what happens when `session_id` is absent from the input (omit `--session`?).
5.  **Findings line validation** (step 7, `record_findings`). "Malformed" is not defined. State whether the first field must be an allocated ID, a placeholder, a `C-n`, or `file` (release 1's standard allows `file`), and that `--resolve --entry` accepts placeholders on a staging file.
6.  **`--source` semantics** (steps 12 and 14). Undecided cases:
    *   an imported entry whose document has no `--source`: is it refused, or is "passage not found" shown?
    *   whether the header's `sources` list comes from provenance and `cite` lines or from `--source`;
    *   the same NAME given twice;
    *   whether sources are copied when there is no `--session` (design: there is no record then).
7.  **Uncovered-change comparison for staging files** (step 7). `drop` "removes the same items from `checked.md`", but Effects also changes beyond numbers after a drop. State that the whole Effects section (not only its numbers) and the header are excluded from the comparison.
8.  **Step 15, "the target after the merge equals what `record --reconcile` … gives".** After step 12, `record` refuses imported claims. Say the equivalent report is applied with `apply_report` directly, as `tests/test_record.py:12` does.
9.  **Writing commands other than `record`** (step 8: "every writing command … calls `prepare`"). `fork` writes two files; `retitle` changes the problem, which is not an entry; `open` is a baseline. State which file each prepares a check for, and that a problem change is shown in part 1 of the bundle.
10. **CLI edge cases** (steps 9 and 14). Undecided: `record IMPORT-NNN --reconcile` (ignored or exit 2?), `--source` on `record IDEA-NNN` (exit 2?), `review-bundle`/`findings` without `--session` (refused?), and `adopt IMPORT-NNN` (the only recovery from an outside change is `discard`; say so in the refusal hint).
11. **G§13's example placement** (step 1). `tests/helpers.grammar_blocks()` collects every ```` ```markdown ```` block after `## Example`, and the tests parse them as idea files. State that the staging example goes in G§13 with a ```` ```text ```` fence.
12. **Release paperwork files** (Phase 5). `docs/releases/README.md` (its table gets a 0.2.0 row) is implied but not listed. Release 1's `docs/spec-history/v0.1.0/` also holds `build-status.md`; say whether v0.2.0 gets one.
13. **Phase 2 leaves the plugin unusable for resolving in real sessions.** Once the prefix carries `--session` (step 10), `confirm` and `resolve` need a full check that the release 1 skill never runs, until Phase 4. Either append `--session` in Phase 4, or note that the plugin is not used between phases.
14. **`.imports/counter` missing while `IMPORT-*.md` files exist** (step 12, `_next_import_id`). State the fallback: the highest file number + 1, or the stored value.

## Nits

1.  Step 16 says "line 67's 'omit for must'". It is on line 68 of `SKILL.md`. Step 17's "For the reviewer (lines 83–100)" runs to line 102. Step 8's `store.py:97` is the decorator; `writing` is on line 98.
2.  Step 2's `CUMULATIVE_NOTES` is "used by … the documentation tests", but step 6 lists no such test.
3.  Step 4 uses "step 5's `open_conflicts`" before step 5 defines it. Both are in Phase 1, so this is harmless, but say so or swap the order.
4.  Step 4 does not say where the OQ7 refusal sits relative to G§10 step 8 (before or after the invariant check), and so which message wins when both apply.
5.  `STAGING_SECTIONS` (step 2) is named but its contents are not given; this ties to M2.

## Standard checklist

| Requirement | Status |
|---|---|
| Zero-decision rule | Not met: M2–M8 leave formats, schemas and algorithms to the implementer |
| Phasing and checkpoints | Met. Each phase has an exit test. M1 makes Phase 2's exit test unreachable as written, and Minor 13 notes a gap in real use between Phases 2 and 4 |
| Target scope and file boundary | Mostly met. Missing: `lib/idea/frontmatter.py` (M2), `lib/idea/clock.py` (M7), `tests/test_check.py` in Phase 3 (M9), `docs/releases/README.md` (Minor 12) |
| Actionable steps | Met for grammar, `cite`/`also in`, OQ7, the hooks and the skill and standard. Not met for staging parse, effects, blocked items and the check record's formats |
| Test plan | Broad, with named release 1 test changes. Gaps in M9 |
| Coverage of the design | Every design section maps to a step. Gaps are in depth, not breadth |
