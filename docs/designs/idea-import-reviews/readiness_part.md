# Implementation Readiness Review: idea-import.md, "Detailed Implementation Plan"

*   **Reviewer:** Implementation Readiness Goldfish (Mode: REVIEW)
*   **Target:** `docs/designs/idea-import.md`, from "## Detailed Implementation Plan" to the end
*   **Standard:** `.claude/skills/egm/resources/document_standards/implementation-readiness-standard.md`
*   **Context read:** the rest of `idea-import.md`, `idea-grammar.md`, `idea-plugin.md`, `plugins/idea/` (lib, bin, hooks, skill, standard), `tests/`

## Verdict

**Not ready.** The plan's phases and test lists are well shaped, and Phase 1 (grammar, parser, apply) is mostly actionable. Phase 2 is where the new machinery lives (preview, token, approvals, hook), and there the plan leaves several design choices to the implementer. It also conflicts with the existing code in three places: the state key, the `writing()` context, and the prompt hook's early return. There are no Blockers. Eight Majors must be settled in the plan before Phase 2 starts.

Severity: 🔴 Blocker, 🟡 Major, 🟢 Nit.

---

## Majors

### 🟡 M1. Decision gate on OQ1–OQ4 is not explicit

*   **Scope:** Phase 1, step 1: "Apply 'Changes to the grammar' items 1–8 as Devon decides OQ1 and OQ2"; Phase 2 relies on OQ3/OQ4.
*   **Problem:** The plan's steps depend on four open questions. They say neither "proceed with the recommended answers" nor "stop until decided". OQ3 and OQ4 (every import needs a preview; an approval phrase recorded by the hook) shape all of Phase 2. Yet no step is conditional on them, and the document's status is still "for Devon's decisions".
*   **Rationale:** Zero-Decision Rule. An implementer who starts Phase 1 cannot tell whether a different answer to OQ1 would invalidate `IMPORTED_KINDS`, the tests, and the skill text.
*   **Fix:** Add a "Phase 0: Decisions" exit criterion: "OQ1–OQ5 are recorded as decided in this document; if an answer differs from the recommendation, this plan is revised before Phase 1." Alternatively, state that implementation proceeds on the recommended answers.

### 🟡 M2. `preview` cannot reuse `writing()` without side effects in the ideas folder

*   **Scope:** Phase 2, step 7: "`preview` is `_compute` without the save". Test: "`preview` writes nothing there (directory listing and digests unchanged)".
*   **Problem:** The only lock in `store.py` is the `writing()` context manager. It creates the ideas folder (`create=True`), writes `.gitignore` and `.lock` if they are missing, and on exit always calls `index.write(d)` and `digests.record(...)`. Wrapping `_compute` in `writing()` therefore has side effects in the ideas folder. For `preview --new` in a repository without an ideas folder, `writing(create=False)` refuses with "there is no ideas folder", and `writing(create=True)` creates the folder. The plan says neither which lock `preview` takes nor how the no-folder case behaves.
*   **Rationale:** The implementer must design a read-only locking path. The plan's own side-effect test fails on the obvious implementation.
*   **Fix:** Specify a new `reading(store)` context manager (or `writing(store, dry_run=True)`). It takes the same `.lock` flock but does not call `index.write` or `digests.record`, and it does not create `.gitignore`. Define the no-folder case: `preview --new` with no ideas folder takes no lock and computes `IDEA-001`, or creates only the folder and `.lock`. Make the test assertion match that choice, for example by asserting that only the `.lock` file may be created.

### 🟡 M3. Previews key: an absolute path is not a valid directory name

*   **Scope:** Phase 2, step 7: "`<state>/previews/<key>/`, where `<key>` is the same key `state.py` uses for `active.json`".
*   **Problem:** `state._key(ideas_dir)` is `str(Path(ideas_dir).resolve())`, an absolute path with slashes. Used as a path component, it either nests directories or escapes the `previews/` folder. The plan does not say how to encode it. It also does not say whether the 24-hour clean-up ("deleted on every `preview`") covers all keys or only the current one.
*   **Fix:** Define the key, for example `sha256(str(resolved ideas_dir)).hexdigest()[:16]`, and put it in a named function (`state.folder_key()`). State that clean-up walks every `previews/*/` folder.

### 🟡 M4. Preview `.json` contents contradict the cause-naming design

*   **Scope:** Phase 2, step 7: "the `.json` records token, date and idea". Design, "`--expect TOKEN` on `record`": "it reads the preview's `.json` (token, date, and the digest of the file previewed)".
*   **Problem:** The plan omits the digest of the file previewed, which the first refusal cause ("IDEA-001 has changed since the preview") needs. The test list requires "the right cause". The plan also does not say how `open --expect` finds the `--new` preview (`new.json`), or which cause it names when another idea took the number in between.
*   **Fix:** List the `.json` schema exactly: `{"token", "date", "idea", "current_sha256"}`, plus `"new": true` for `new.json`. State that `open --expect` reads `new.json`. Add a fourth cause or a mapping for the `--new` case ("the next idea number has changed since the preview"), with a test.

### 🟡 M5. Building the preview summary is assigned to no file

*   **Scope:** Phase 2, step 7 (`_compute` → "(current bytes, new idea, result)") and Phase 1, step 4 ("`Result` records every note and link written, and set-aside entries").
*   **Problem:** The `preview` JSON in the design has `added[]` (with `placeholder`, `kind`, `headline`, `provenance`, `source`), `moved[]` as a list with `operation` and `confirmed_by`, `notes[]`, `links[]`, `answered[]`, `set_aside[]`, `sources[]` (counts over the whole idea after import), `size`, `phrase`, `new` and `preview`. Today `Result` has `assigned` (a dict), `moved` (a dict), `reopened`, `readded`, `progress` and `warnings`. Step 4 adds notes, links and set-aside, but nothing in the plan assigns `answered`, the `added` details, `moved.confirmed_by`, `sources` or `size`. The shapes of the new `Result` fields are not given, and neither is whether `record`'s release 1 result changes.
*   **Rationale:** This is the core user-visible output of the feature. The implementer would choose its structure and where to compute it.
*   **Fix:** In step 4, give the new `Result` attributes and their element shapes. In step 7, name a function `summary(before, after, result, report) -> dict` in `store.py`, which builds the preview JSON field by field. State that `sources` is computed from `after`'s provenance and `also in` notes, and that `record`'s result is unchanged.

### 🟡 M6. Prompt hook: the early return and the output channel are not addressed

*   **Scope:** Phase 2, step 9: "record the approval and add the notice 'Import approval recorded: <hex>' to the active-idea notice".
*   **Problem:** `hooks.prompt` returns `None` when no idea is selected, before anything else runs. In CUJ 6 (a new idea) there may well be no selected idea, so "add to the active-idea notice" has nothing to add to. The plan does not say:
    *   that recording happens before the active-idea lookup;
    *   what the output is with no active idea;
    *   whether the notice goes in `systemMessage` (shown to the person only) or `hookSpecificOutput.additionalContext` (seen by the agent);
    *   which `hook_input` field holds the text (`prompt`).
*   Errors are also silently swallowed by `main()`, so a failed write of `approvals.json` is invisible, and the plan does not say whether that is acceptable.
*   **Fix:**
    *   Spell out the control flow: read `hook_input["prompt"]`, match the regex, record the approval, then look up the active idea.
    *   Give the output for all four combinations (approval or not, active idea or not), naming the JSON key.
    *   Give the behavior on a write failure, for example the notice "Import approval NOT recorded: …".
    *   Add a test for "approve with no selected idea".

### 🟡 M7. `approvals.py` API, matching rule and file boundary are underspecified

*   **Scope:** Phase 2, step 8: "`consume(…)`", "using the locked atomic JSON helpers `state.py` already has for `active.json` (factored out into a shared function)".
*   **Problems:**
    *   **Signature.** `consume`'s signature is elided, and so are the return types of `find_approval`.
    *   **Matching direction.** The design says "no approval … starts with TOKEN's first 8 characters". An approval may hold 8–64 hex characters, so the rule should be that the token starts with the approval's hex. The plan does not say which. It also does not say whether the hex is lowercased; the hook regex accepts `A-F`, while tokens are lowercase.
    *   **Which to consume.** Every matching approval, or only one?
    *   **Missing file.** The `state.py` helpers are hardcoded to `active.json`/`active.lock` (`_read`, `_write`, `_locked`). Refactoring them changes `state.py`, which is not in the plan's file list, and neither the shared function's name nor its module is given.
*   **Rationale:** These are API design choices and an unlisted file, which a Phase 5 write allowlist would block.
*   **Fix:**
    *   Give all three signatures and return types.
    *   State the rule: lowercase on record, and match when `token.startswith(hex)` and `len(hex) >= 8`.
    *   State that `consume` deletes every approval that matches the token.
    *   Add `plugins/idea/lib/idea/state.py (Modify)` with the new helpers, for example `locked_json(state_dir, name)`, `read_json` and `write_json`.

### 🟡 M8. The new `idea check` warning is a one-line step for a cross-idea feature

*   **Scope:** Phase 1, step 5: "The new warning: a standing entry `contradicts` the entry that answers a resolved question."
*   **Problem:** The design says "followed forward, in this idea or another", and the test list includes "from another idea". `check_idea(idea, load)` can load an idea by ID but cannot enumerate other ideas. Store-wide checks (for example `threatened_here`) live in `store.check`, and `status._summary` (the session-start counts that CUJ 7 step 7 relies on) calls only `check_idea`. The plan does not specify:
    *   which idea the warning is reported on;
    *   how other ideas are enumerated in `check`, in `status`, and in `apply_report` step 8;
    *   the warning code and message text;
    *   whether the existing `contradiction` info for the same pair is still emitted;
    *   what "followed forward" applies to: the `contradicts` reference, the answer, or both.
*   **Fix:** Write the algorithm. The warning goes on the question's idea, with code `contradicted-answer` and the message "Q-1's answer CN-1 is contradicted by I-3 (in IDEA-00N)". Within an idea it comes from `check_idea`. Across ideas it comes from a new `Idea.contradicted_answers(other, load)`, called from `store.check` and `status.status`, like `threatened_here`. State that both `contradicts` refs and answers are followed through History, and say whether the `contradiction` info is suppressed for that pair. Add `status.py (Modify)` if needed.

### 🟡 M9. The skill and standard steps leave release 1 text that now contradicts release 2

*   **Scope:** Phase 3, steps 12–13.
*   **Problem:**
    *   `SKILL.md` line 65 says `imported` is "(only for an insight or an assumption)".
    *   `standards/idea-standard.md` line 36 says "An imported claim starts as an insight or an assumption."
    *   Step 12 says only "the provenance guidance (`stated` vs `imported`)", and step 13 says only "Add 'Importing'", so neither removes the old rule.
    *   Step 12 does not add `idea preview`, `record --expect` and `open --report - --expect` to the skill's commands table ("Other commands") or to "Writing a report". The agent learns command syntax from that table.
*   **Fix:** List these edits in steps 12–13:
    *   replace SKILL.md line 65 and standard line 36 with the OQ1 kinds and the priority rule;
    *   add rows for the three command forms;
    *   in "Writing a report", say that a report containing `imported` or `cite` goes through "Importing a source".

### 🟡 M10. Test plan gaps for behavior the design specifies

*   **Scope:** Phase 2, step 11; Phase 1, step 6.
*   **Problem:** These specified behaviors have no test:
    *   `preview --new` on its own: its result, `new.md`, and that no idea file is created;
    *   preview refusals have the same message and hint as `record`;
    *   `--reconcile` is not part of the token: a preview with `--reconcile`, then `record --expect` without it, is refused as in release 1;
    *   preview files older than 24 hours are deleted;
    *   approval and preview files are deleted on success (only "consumed" is listed);
    *   approval hex is case-insensitive, and a 64-hex approval works;
    *   `sources` and `set_aside` in the summary;
    *   `size` over budget;
    *   `record --expect` with a non-import report (allowed or refused is not stated anywhere).

    The `open --report` header values (`update_count` 0 or 1, `last_progress`) after one write are also unspecified and untested.
*   **Fix:** Add these cases to step 11 with the expected values. Decide and state the `--expect`-on-non-import behavior and the header values of `open --report`.

---

## Nits

*   🟢 **N1. Phase 1, step 2.** "The `cite` directive in the directive table": `grammar.py` has no directive table. Directives are recognized by `DIRECTIVE_START_RE` and `_parse_directive` in `report.py`, which step 3 must name. `NOTES["also in"]` cannot express "cumulative" in the current dict, so name the new constant (for example `CUMULATIVE_NOTES = {"also in"}`) and its consumers (`Entry.latest_note` callers, `Note.render`, `parse_tail`). Name the fields that the `Note` class gains (`document`, `passage`).
*   🟢 **N2. Phase 1, step 6.** The test "`cite` … with `, ` in the document, refused" cannot fail, because step 3 splits document from passage at the first `, `, so a document never contains one. Replace it with "a `cite` with no `, ` is refused" and "a passage with ` · ` is refused".
*   🟢 **N3. Phase 1, step 1.** It says "items 1–8", but "Changes to the grammar" numbers 1–5, 7 and 8, with no item 6. Renumber.
*   🟢 **N4. Phase 1, step 3.** New refusal messages are not given (imported CN, imported R without priority, `cite` on a non-standing entry). `tests/test_report.py:80` asserts "never as a conclusion", so the new message must keep that phrase. Give the exact strings.
*   🟢 **N5. `also in` on a new entry in a report.** `report.py` refuses any note outside `RECONCILING["new_entry_notes"]` on a new entry. State that `also in` on a new entry is refused, so a second source for a new entry needs a `cite` of its placeholder; this is consistent with the `cite` placeholder test.
*   🟢 **N6. OQ3 "release 1's test of that case changes".** No release 1 test records an imported claim through `store.record` or the CLI; `test_record.py` calls `apply_report` directly. Either name the test to change, or drop the claim and add a new CLI test.
*   🟢 **N7. Token construction.** `token(current_bytes, new_bytes)` with `digests.sha256` does not say how the two inputs are combined. Specify `sha256(sha256(cur) + sha256(new))`, or `sha256(cur + b"\0" + new)`.
*   🟢 **N8. Performance.** The NFR says the approval check adds under 10 ms, and step 11 asserts the hook is "under 200 ms". Name the file for the preview timing test. The existing `IDEA_PERF` test lives in `tests/test_hooks.py`.
*   🟢 **N9. Phase 3, step 15.** "`README.md`" is ambiguous. `plugins/idea/` has no README; the plan presumably means the repository root `README.md`. Say so.
*   🟢 **N10. Phase 0, P1.** P1 "calibrates … the review's page size", but the design already fixes it at about 20. Give the decision rule: which measurement changes which number, and where.
*   🟢 **N11. File list.** `tests/helpers.py` will likely need a helper for preview and approve round trips, and it is not listed. If it is not to change, say so.

---

## Standard checklist

| Requirement | Status |
|---|---|
| Phasing with stable checkpoints | Met: each phase has an exit test |
| Exact file list | Partly met: `state.py`, possibly `status.py` and `tests/helpers.py` are missing (M7, M8, N11) |
| Actionable steps per file | Partly met: Phase 1 is close; Phase 2 is underspecified (M2–M7) |
| Zero design decisions | Not met: M1–M8 |
| Test plan, happy path and edge cases | Partly met: M10 |
