# Stage 9 re-audit: idea-import.md, "Detailed Implementation Plan" (at bfaae22)

Reviewer: Codebase Details Goldfish (Mode: REVIEW). Standard: implementation-readiness-standard.md. One round.
Scope: from "## Detailed Implementation Plan" to the end, checked against the design above it, the stage 9 findings in `implementation_readiness_report.md`, and the code in `plugins/idea/` and `tests/`. The code has not changed since `5db875c`, so the plan's line references apply to the current tree.

Only Blockers and Majors are reported. Severity: 🔴 Blocker, 🟡 Major.

## Verdict

There are no Blockers. Every Blocker and Major from stage 9 is resolved. Every file, function and line the plan cites exists as described: `apply.py:18`, `apply.py:70`, `report.py:17`, `report.py:227`, `document.py:156`, `hooks.py:131`, `status.py:19`, `test_record.py:339`, `test_report.py:80`, `test_grammar.py:76`, SKILL.md lines 65 and 67, standard line 36 and lines 83–96, `.claude-plugin/plugin.json`, `docs/roadmap.md` and `docs/spec-history/README.md`.

Three new Majors remain. Two are conflicts between the plan's new code and how the existing code behaves. The third is a test that refers to fixtures that do not exist.

---

## New findings

### 🟡 N-M1. Rewriting `get_active` on `locked_json` breaks the hook's failure notice and changes its behaviour

*   **Plan:** Step 7: "`set_active` and `get_active` are rewritten on it, with no change in behaviour." Step 12, hook tests: "an unwritable data folder gives the failure notice and exits 0."
*   **Code:** `state.get_active` (`state.py:33-52`) reads `active.json` without a lock, and `_read` returns `{}` on `OSError`. It takes `_locked` only in the branch that clears a closed or missing idea. `_locked` (`state.py:26-30`) runs `mkdir` on the state folder and opens `active.lock` for append. `hooks.main` (`hooks.py:158-168`) swallows any exception from `prompt` and prints nothing.
*   **Problem:**
    *   A `get_active` built on `locked_json` (step 7: "takes `<state>/<name>.lock`, yields …") takes the lock on every call. On every prompt and every `status`, it creates the state folder and `active.lock`. That is a change in behaviour.
    *   With an unwritable data folder, step 10's order runs like this:
        1.  `record_approval` fails, and the hook builds the notice "could not be recorded".
        2.  `get_active` then raises while taking the lock.
        3.  The exception leaves `prompt`, and `main` swallows it.
    *   So the hook prints nothing, and the step 12 test fails. Under release 1's lock-free read, the same folder gives no error.
*   **Fix:**
    *   In step 7, rewrite only `set_active` and the clearing branch of `get_active` on `locked_json`, and keep the plain read (`_read`) for the lookup. Alternatively, add a `read_json(state_dir, name)` that takes no lock and returns `{}` on `OSError`/`ValueError`, and use it in `get_active`.
    *   In step 10, catch errors from the active-idea lookup, so that the approval notice is still returned.
    *   In step 12, say how the test makes the folder unwritable. The suite runs as root (uid 0 here), where `chmod` has no effect, so point `CLAUDE_PLUGIN_DATA` at a path under a regular file.

### 🟡 N-M2. `reading()` must "take the same flock" and "create nothing", but `.lock` is not in git

*   **Plan:** Step 8, `reading(store)`: "takes the same `flock` on `<ideas folder>/.lock` as `writing()`. Unlike `writing()` it creates nothing". Step 12: "`preview` leaves the ideas folder unchanged (directory listing …)".
*   **Code:** `writing()` (`store.py:96-111`) writes `.gitignore` containing `.lock`, then runs `open(d / ".lock", "a")`, which creates the file. Because `.lock` is ignored by git, a fresh clone has an ideas folder but no `.lock`.
*   **Problem:** In that case, `reading()` cannot both take the flock and create nothing. The plan defines only the case where the folder is missing. The implementer must decide between three behaviours:
    *   create `.lock`, which changes the directory listing;
    *   skip the lock, which loses the guarantee that the preview matches a concurrent `record`;
    *   lock something else.
*   **Fix:** State the rule. For example: "if `.lock` is missing, `reading()` creates it (the only file it may create; it is ignored by git)". Make the step 12 assertion "the listing is unchanged apart from `.lock`". Add a case: `preview` on an ideas folder with no `.lock`.

### 🟡 N-M3. "Release 1's refusal fixtures" do not exist

*   **Plan:** Step 12, "Preview matches the result": "`preview` refuses everything `record` refuses, with the same message (run over release 1's refusal fixtures)."
*   **Code:** `tests/fixtures/` holds only `example-day2.md`, `example-day3.md` and `example-day3-report.md`. The release 1 refusal cases are inline calls to the `refusal()` and `rec()` helpers in `tests/test_record.py:12-27`, and to `err()` in `tests/test_report.py:7`. All of these call `apply_report` or `parse_report` directly, not the CLI.
*   **Problem:** The test names a corpus that does not exist, so the implementer must choose which refusals to cover and how to reach them through `preview`.
*   **Fix:** List the cases in step 12, with the message each must share with `record`:
    *   a report parse error;
    *   a reconciling item without `--reconcile`;
    *   an inactive idea;
    *   an outside change;
    *   an invariant failure at G§10 step 8;
    *   an import refusal such as an imported CN.

    Alternatively, name a shared table to factor out of `test_record.py`/`test_report.py`, which would add `tests/helpers.py` content, already in the file list.

---

## Earlier Blockers and Majors

R = readiness section, C = codebase section, S = style section of `implementation_readiness_report.md`.

| Earlier finding | Status | Where resolved |
|---|---|---|
| R-M1 Decision gate on OQ1–OQ4 | Resolved | "Decision gate", with the sections each answer affects |
| R-M2 `preview` cannot reuse `writing()` | Resolved | Step 8 `reading()`; no-folder case defined (see N-M2 for the missing-`.lock` case) |
| R-M3 Previews key is an absolute path | Resolved | Step 7 `state.folder_key`; clean-up walks every folder under `previews/` |
| R-M4 Preview `.json` lacks the digest | Resolved | Step 8 `.json` schema with `current_digest`; `new.json`; `--new` cause defined |
| R-M5 Preview summary assigned to no file | Resolved | Step 4 `Result` fields; step 8 `summary(before, after, result, report)` |
| R-M6 Prompt hook early return and output channel | Resolved | Step 10: order, `prompt` field, `systemMessage` join, failure notice, test with no idea selected (see N-M1 for the remaining conflict) |
| R-M7 `approvals.py` API and file boundary | Resolved | Step 9 signatures, matching rule, lowercase, consume-all; `state.py` in step 7 |
| R-M8 Cross-idea `check` warning | Resolved | Step 5 algorithm, code and message; `status.py` needs no change (confirmed: `status.py:10,19` counts `check_idea` warnings) |
| R-M9 Skill and standard keep release 1 text | Resolved | Steps 13–14 replace SKILL.md line 65 (and 67) and standard line 36, add command rows and a reviewer item |
| R-M10 Test plan gaps | Resolved | Step 12 covers each listed case |
| C-B1 Preview folder key would overwrite idea files | Resolved | Step 7 `folder_key`; step 12 asserts paths are under `<state>/previews/<16 hex>/` |
| C-B2 No directive table in `grammar.py` | Resolved | Step 3 names `DIRECTIVE_START_RE` and a `cite` branch before the risk fall-through |
| C-M1 `_compute` and the lock and session | Resolved | Step 8 `_compute(session, …)`, `_compute_new`, `reading()` |
| C-M2 `state.py` not in the file list | Resolved | Step 7 (see N-M1) |
| C-M3 Hook early return for a new idea | Resolved | Step 10 |
| C-M4 `Result` fields for `preview` | Resolved | Step 4 |
| C-M5 Warning from another idea | Resolved | Step 5, matching the design's scope (a third idea is not seen) |
| C-M6 Preview `.json` digest | Resolved | Step 8 |
| C-M7 SKILL.md lines that forbid release 2 | Resolved | Step 13 |
| C-M8 Standard line 36 and reviewer checklist | Resolved | Step 14 |
| C-M9 Grammar items numbering | Resolved | Items are now 1–7, and step 1 says 1–7 |
| C-M10 Wrong release 1 test references | Resolved | Step 6 names `test_record.py:339` and `test_report.py:80` |
| S-1 Prompt-hook budget vs NFR | Resolved | Step 12 Performance: "adds under 10 ms … stays under 200 ms" |
| S-2 Ambiguous "step 4" | Resolved | Step 4 says "G§10 step 4" |
| S-3 "the right cause" | Resolved | Step 12 lists each cause message |
| S-4 P1 measures and decision | Resolved | Phase 0 P1 decision rule |
| S-5 Fallback misstates OQ4 alternative 1 | Resolved | P2: "a preview with that token was made" |

Earlier Blockers and Majors not resolved: none.
