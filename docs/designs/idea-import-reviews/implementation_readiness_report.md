# Stage 9: implementation readiness review of idea-import.md (DetailedRange, at 5db875c)

Reviewers: egm-implementation-readiness and egm-codebase-details (implementation-readiness-standard), egm-style; run in parallel, single pass.

## readiness

## Implementation Readiness Review: idea-import.md, "Detailed Implementation Plan"

*   **Reviewer:** Implementation Readiness Goldfish (Mode: REVIEW)
*   **Target:** `docs/designs/idea-import.md`, from "## Detailed Implementation Plan" to the end
*   **Standard:** `.claude/skills/egm/resources/document_standards/implementation-readiness-standard.md`
*   **Context read:** the rest of `idea-import.md`, `idea-grammar.md`, `idea-plugin.md`, `plugins/idea/` (lib, bin, hooks, skill, standard), `tests/`

### Verdict

**Not ready.** The plan's phases and test lists are well shaped, and Phase 1 (grammar, parser, apply) is mostly actionable. Phase 2 is where the new machinery lives (preview, token, approvals, hook), and there the plan leaves several design choices to the implementer. It also conflicts with the existing code in three places: the state key, the `writing()` context, and the prompt hook's early return. There are no Blockers. Eight Majors must be settled in the plan before Phase 2 starts.

Severity: 🔴 Blocker, 🟡 Major, 🟢 Nit.

---

### Majors

#### 🟡 M1. Decision gate on OQ1–OQ4 is not explicit

*   **Scope:** Phase 1, step 1: "Apply 'Changes to the grammar' items 1–8 as Devon decides OQ1 and OQ2"; Phase 2 relies on OQ3/OQ4.
*   **Problem:** The plan's steps depend on four open questions. They say neither "proceed with the recommended answers" nor "stop until decided". OQ3 and OQ4 (every import needs a preview; an approval phrase recorded by the hook) shape all of Phase 2. Yet no step is conditional on them, and the document's status is still "for Devon's decisions".
*   **Rationale:** Zero-Decision Rule. An implementer who starts Phase 1 cannot tell whether a different answer to OQ1 would invalidate `IMPORTED_KINDS`, the tests, and the skill text.
*   **Fix:** Add a "Phase 0: Decisions" exit criterion: "OQ1–OQ5 are recorded as decided in this document; if an answer differs from the recommendation, this plan is revised before Phase 1." Alternatively, state that implementation proceeds on the recommended answers.

#### 🟡 M2. `preview` cannot reuse `writing()` without side effects in the ideas folder

*   **Scope:** Phase 2, step 7: "`preview` is `_compute` without the save". Test: "`preview` writes nothing there (directory listing and digests unchanged)".
*   **Problem:** The only lock in `store.py` is the `writing()` context manager. It creates the ideas folder (`create=True`), writes `.gitignore` and `.lock` if they are missing, and on exit always calls `index.write(d)` and `digests.record(...)`. Wrapping `_compute` in `writing()` therefore has side effects in the ideas folder. For `preview --new` in a repository without an ideas folder, `writing(create=False)` refuses with "there is no ideas folder", and `writing(create=True)` creates the folder. The plan says neither which lock `preview` takes nor how the no-folder case behaves.
*   **Rationale:** The implementer must design a read-only locking path. The plan's own side-effect test fails on the obvious implementation.
*   **Fix:** Specify a new `reading(store)` context manager (or `writing(store, dry_run=True)`). It takes the same `.lock` flock but does not call `index.write` or `digests.record`, and it does not create `.gitignore`. Define the no-folder case: `preview --new` with no ideas folder takes no lock and computes `IDEA-001`, or creates only the folder and `.lock`. Make the test assertion match that choice, for example by asserting that only the `.lock` file may be created.

#### 🟡 M3. Previews key: an absolute path is not a valid directory name

*   **Scope:** Phase 2, step 7: "`<state>/previews/<key>/`, where `<key>` is the same key `state.py` uses for `active.json`".
*   **Problem:** `state._key(ideas_dir)` is `str(Path(ideas_dir).resolve())`, an absolute path with slashes. Used as a path component, it either nests directories or escapes the `previews/` folder. The plan does not say how to encode it. It also does not say whether the 24-hour clean-up ("deleted on every `preview`") covers all keys or only the current one.
*   **Fix:** Define the key, for example `sha256(str(resolved ideas_dir)).hexdigest()[:16]`, and put it in a named function (`state.folder_key()`). State that clean-up walks every `previews/*/` folder.

#### 🟡 M4. Preview `.json` contents contradict the cause-naming design

*   **Scope:** Phase 2, step 7: "the `.json` records token, date and idea". Design, "`--expect TOKEN` on `record`": "it reads the preview's `.json` (token, date, and the digest of the file previewed)".
*   **Problem:** The plan omits the digest of the file previewed, which the first refusal cause ("IDEA-001 has changed since the preview") needs. The test list requires "the right cause". The plan also does not say how `open --expect` finds the `--new` preview (`new.json`), or which cause it names when another idea took the number in between.
*   **Fix:** List the `.json` schema exactly: `{"token", "date", "idea", "current_sha256"}`, plus `"new": true` for `new.json`. State that `open --expect` reads `new.json`. Add a fourth cause or a mapping for the `--new` case ("the next idea number has changed since the preview"), with a test.

#### 🟡 M5. Building the preview summary is assigned to no file

*   **Scope:** Phase 2, step 7 (`_compute` → "(current bytes, new idea, result)") and Phase 1, step 4 ("`Result` records every note and link written, and set-aside entries").
*   **Problem:** The `preview` JSON in the design has `added[]` (with `placeholder`, `kind`, `headline`, `provenance`, `source`), `moved[]` as a list with `operation` and `confirmed_by`, `notes[]`, `links[]`, `answered[]`, `set_aside[]`, `sources[]` (counts over the whole idea after import), `size`, `phrase`, `new` and `preview`. Today `Result` has `assigned` (a dict), `moved` (a dict), `reopened`, `readded`, `progress` and `warnings`. Step 4 adds notes, links and set-aside, but nothing in the plan assigns `answered`, the `added` details, `moved.confirmed_by`, `sources` or `size`. The shapes of the new `Result` fields are not given, and neither is whether `record`'s release 1 result changes.
*   **Rationale:** This is the core user-visible output of the feature. The implementer would choose its structure and where to compute it.
*   **Fix:** In step 4, give the new `Result` attributes and their element shapes. In step 7, name a function `summary(before, after, result, report) -> dict` in `store.py`, which builds the preview JSON field by field. State that `sources` is computed from `after`'s provenance and `also in` notes, and that `record`'s result is unchanged.

#### 🟡 M6. Prompt hook: the early return and the output channel are not addressed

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

#### 🟡 M7. `approvals.py` API, matching rule and file boundary are underspecified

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

#### 🟡 M8. The new `idea check` warning is a one-line step for a cross-idea feature

*   **Scope:** Phase 1, step 5: "The new warning: a standing entry `contradicts` the entry that answers a resolved question."
*   **Problem:** The design says "followed forward, in this idea or another", and the test list includes "from another idea". `check_idea(idea, load)` can load an idea by ID but cannot enumerate other ideas. Store-wide checks (for example `threatened_here`) live in `store.check`, and `status._summary` (the session-start counts that CUJ 7 step 7 relies on) calls only `check_idea`. The plan does not specify:
    *   which idea the warning is reported on;
    *   how other ideas are enumerated in `check`, in `status`, and in `apply_report` step 8;
    *   the warning code and message text;
    *   whether the existing `contradiction` info for the same pair is still emitted;
    *   what "followed forward" applies to: the `contradicts` reference, the answer, or both.
*   **Fix:** Write the algorithm. The warning goes on the question's idea, with code `contradicted-answer` and the message "Q-1's answer CN-1 is contradicted by I-3 (in IDEA-00N)". Within an idea it comes from `check_idea`. Across ideas it comes from a new `Idea.contradicted_answers(other, load)`, called from `store.check` and `status.status`, like `threatened_here`. State that both `contradicts` refs and answers are followed through History, and say whether the `contradiction` info is suppressed for that pair. Add `status.py (Modify)` if needed.

#### 🟡 M9. The skill and standard steps leave release 1 text that now contradicts release 2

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

#### 🟡 M10. Test plan gaps for behavior the design specifies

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

### Nits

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

### Standard checklist

| Requirement | Status |
|---|---|
| Phasing with stable checkpoints | Met: each phase has an exit test |
| Exact file list | Partly met: `state.py`, possibly `status.py` and `tests/helpers.py` are missing (M7, M8, N11) |
| Actionable steps per file | Partly met: Phase 1 is close; Phase 2 is underspecified (M2–M7) |
| Zero design decisions | Not met: M1–M8 |
| Test plan, happy path and edge cases | Partly met: M10 |

## codebase

## Codebase Details review: idea-import.md, "Detailed Implementation Plan"

Reviewer: Codebase Details Goldfish (Mode: REVIEW). Standard: implementation-readiness-standard.md.
Scope: from "## Detailed Implementation Plan" to the end, read against the Technical Plan of the same file and the code under `plugins/idea/` and `tests/`.

Severity: 🔴 Blocker, 🟡 Major, 🟢 Nit.

---

### 🔴 B1. The preview folder key is an absolute path: previews would overwrite the real idea files

*   **Plan:** Step 7, "Preview files: atomic writes under `<state>/previews/<key>/`, where `<key>` is the same key `state.py` uses for `active.json`". The Technical Plan says the same ("The key identifies the ideas folder, as `active.json` does").
*   **Code:** `plugins/idea/lib/idea/state.py:10-11`: `_key(ideas_dir)` returns `str(Path(ideas_dir).resolve())`, an absolute path such as `/home/u/repo/.ideas`. It works as a JSON key, not as a path component.
*   **Problem:** `Path(state) / "previews" / "/home/u/repo/.ideas"` evaluates to `/home/u/repo/.ideas`, because pathlib drops the earlier parts when it meets an absolute part. I checked this. The would-be file `<key>/IDEA-001.md` would then be written to `.ideas/IDEA-001.md`, the real idea file, without the lock, the digest update or the index. The no-side-effects promise and the outside-change check would both break. Even a relative variant of the key would nest the repository's whole directory tree under `previews/`.
*   **Fix:** Define the folder name as a fixed encoding of the key, for example `digests.sha256(state._key(ideas_dir).encode())[:16]`, and name the helper (for example `state.folder_key(ideas_dir)`). Add `state.py` to the file list (see M2). Add a test asserting that the preview path lies under `<state>/previews/`, and that the ideas folder listing and file bytes are unchanged.

### 🔴 B2. `grammar.py` has no directive table; `cite` belongs in `report.py`

*   **Plan:** Step 2, "The `cite` directive in the directive table, not in `RECONCILING`."
*   **Code:** `plugins/idea/lib/idea/grammar.py` (whole file, 99 lines) has no directive table. It has `RECONCILING["directives"]` (line 78) and nothing that lists all directives. The directive list is `DIRECTIVE_START_RE` at `plugins/idea/lib/idea/report.py:17`, and the per-directive parsing is `_parse_directive` (`report.py:173-245`). `_parse_directive` treats any kind not matched before it as `risk` (`report.py:227`, the `# risk` fall-through). If `cite` is added to the regex alone, every `cite` line fails with "a risk directive must be …".
*   **Problem:** The plan describes current code that does not exist, and leaves out the two places that must change.
*   **Fix:** In Step 3, replace the bullet with: "`report.py`: add `cite` to `DIRECTIVE_START_RE`; add an explicit `if kind == "cite":` branch in `_parse_directive` before the risk fall-through, returning `Directive(n, "cite", entry=…, document=…, passage=…)`, with the document checked by `free_text_error(comma=False)` and the passage by `free_text_error`." Drop the grammar.py bullet, or state that grammar.py gains nothing for `cite`.

---

### 🟡 M1. `_compute` does not fit `record`'s lock and session, and `writing()` has side effects that `preview` must not have

*   **Plan:** Step 7: "Factor `record` into `_compute(store, idea_id, report_text, reconcile)` → (current bytes, new idea, result), used by `record`, `preview` and `open`. `preview` is `_compute` without the save". Step 11: "`preview` writes nothing there (directory listing and digests unchanged)".
*   **Code:** `store.py:177-192`: `record` parses, then does `with writing(store) as s: idea, path = s.load(...); apply_report(...); s.save(...)`. `writing()` (`store.py:96-111`) does all of the following:
    *   with `create=True`, creates the ideas folder;
    *   writes `.gitignore` when it is missing;
    *   creates `.lock`;
    *   on exit, always runs `index.write(d)`, which rewrites `index.yml` (`index.py:67-68`) and so silently repairs a stale index;
    *   on exit, runs `digests.record`, which rewrites `digests.json`.

    `Session.load` (`store.py:69-80`) is where the outside-change check and the `Reader` overrides live.
*   **Problem:**
    *   A `_compute(store, …)` that opens its own `writing()` cannot be followed by `record`'s save under the same lock.
    *   A `preview` that goes through `writing()` rewrites `index.yml`, and for `--new` creates the ideas folder. That breaks the side-effect test and the design's "writes nothing to the ideas folder".
    *   The signature takes `idea_id`, so it cannot express the `--new` form (title, problem, resolves-into, budget, next number).
*   **Fix:** Specify:
    *   `_compute(session, idea_id, rep, reconcile)` for an existing idea and `_compute_new(store, title, problem, resolves_into, budget, rep)` for a new one, each taking an already-open session;
    *   a `locked(store)` context manager that takes `.lock` without the `index.write`/`digests.record` epilogue and without creating the folder, used by `preview`. For `preview --new` with no ideas folder, compute without a lock.

### 🟡 M2. Step 8 refactors `state.py`, but `state.py` is not in the file list, and the "helpers" are hard-wired to `active.json`

*   **Plan:** Step 8: "using the locked atomic JSON helpers `state.py` already has for `active.json` (factored out into a shared function)".
*   **Code:** `state.py:14-29`: `_read`, `_write` and `_locked` are private and hard-code `active.json` and `active.lock`. `atomic_write` lives in `index.py:54-64`, not in `state.py`.
*   **Problem:** The refactor modifies `state.py`, but no step lists `state.py (Modify)`, so a Phase 5 write allowlist would block it. The new function's name, module and signature are left to the implementer. B1's fix also needs `state.py`.
*   **Fix:** Add a step "`plugins/idea/lib/idea/state.py` (Modify)":
    *   `locked_json(state_dir, name, lock_name)` (a context manager yielding the dict and writing it back with `index.atomic_write`);
    *   `active.json` rewritten on top of it;
    *   the folder-key helper from B1.

    Add a regression test to `tests/test_hooks.py::test_prompt` (it already reads `active.json`).

### 🟡 M3. `hooks.prompt` returns early when no idea is selected, so approvals for a new idea (CUJ 6) would never be recorded

*   **Plan:** Step 9: "In `prompt`: if the prompt matches …, record the approval and add the notice … to the active-idea notice. Any other prompt behaves as in release 1."
*   **Code:** `hooks.py:131-136`: `prompt` calls `state.get_active`, and when nothing is selected it does `return None` before anything else. The typed text is `hook_input["prompt"]` (see `tests/test_hooks.py:91`), which the plan does not name.
*   **Problem:** CUJ 6 (importing into a new idea) can run with no idea selected. Implemented literally ("add to the active-idea notice"), the approval is neither recorded nor announced, and `open --report --expect` is always refused. `hooks.main` (`hooks.py:158-168`) also swallows every exception for `prompt`, so an approval write that fails is silent.
*   **Fix:** Specify that the hook:
    *   reads `hook_input.get("prompt", "")`;
    *   checks for the approval phrase before `get_active` and records it whether or not an idea is selected;
    *   returns `{"systemMessage": "Import approval recorded: <hex>"}`, joined with "Active idea: …" by `\n` when one is selected;
    *   on a failure to record, returns a systemMessage "idea: approval not recorded", as `pre-tool` does.

    Add the test: `approve <hex>` with no idea selected records an approval and returns the notice. The existing `test_prompt` assertions (`tests/test_hooks.py:89-94`) must keep passing.

### 🟡 M4. The plan's `Result` changes do not cover the fields `preview` must return

*   **Plan:** Step 4: "`Result` records every note and link written, and set-aside entries, so `preview` can list them." The design's preview JSON has `added` (kind, headline, provenance, source), `moved` (a list with `operation` and `confirmed_by`), `notes`, `links`, `answered`, `reopened`, `readded`, `set_aside`, `progress`, `sources`, `warnings` and `size`.
*   **Code:** `apply.py:18-25`: `Result` has `assigned`, `moved` (a dict old→new id only, `apply.py:135`), `reopened`, `readded`, `progress` and `warnings`. `answer` (`apply.py:152-174`) records nothing in `Result`. The move's `d.op`, and whether the moved CN carried `confirmed by`, are not kept. The set-aside list `aside` (`apply.py:216-262`) is a local variable.
*   **Problem:** `answered`, the move operation, `confirmed_by`, `added` and `sources` are unassigned: the implementer must decide where each is computed and how `notes` is scoped (do the writer's own `reopened` and `set aside` notes count?). Step 11's test "the same numbers, moves, notes, links, reopened and re-added questions" cannot be written without that decision.
*   **Fix:** List the new `Result` attributes with types:
    *   `moves: [(old, new, op, confirmed_by|None)]`;
    *   `answered: [(q, by)]`;
    *   `notes: [(entry, kind, text)]`, saying whether writer-added `reopened`/`set aside` notes are included;
    *   `links: [(entry, name, refs)]`;
    *   `set_aside: [(entry, op, by)]`.

    State that `added`, `sources` and `size` are computed in `store.py` from `res.assigned` and the new idea. Keep `res.moved` as a dict so `record`'s release 1 output is unchanged.

### 🟡 M5. The new `check` warning "from another idea" cannot be produced by `check_idea`, which is what status, apply and the session-start count use

*   **Plan:** Step 5: "The new warning: a standing entry `contradicts` the entry that answers a resolved question." Step 6 tests it "in this idea and from another idea". The Technical Plan says it "counts in the session-start line's warnings".
*   **Code:**
    *   `check.py:25-197`: `check_idea(idea, load, …)` sees one idea and a loader by ID. It cannot enumerate other ideas.
    *   Cross-idea items are found only in `store.check` (`store.py:486-491`, the `threatened_here` loop), and that loop runs only for `idea check`.
    *   `status._summary` (`status.py:9-19`) counts warnings from `check_idea` alone.
    *   `apply_report` step 8 (`apply.py:303-308`) gets warnings from `check_idea` alone.
    *   The existing `contradicting_pairs` (`document.py:595-611`) is reported as `info`, not as a warning.
*   **Problem:** When IDEA-002 holds a `contradicts` link to IDEA-001's answering entry, `check_idea(IDEA-001)` cannot see it. The warning would then show in neither the session-start count nor `record`'s `warnings`. It is also unclear which idea the warning belongs to, and whether the existing `contradiction` info stays.
*   **Fix:** Specify:
    *   a `document.py` query, for example `Idea.contradicted_answers(load)`, run over this idea's own `contradicts` links (including links that point to answers in other ideas), giving the warning on the contradicting entry's idea, with code `contradicted-answer`;
    *   for contradictions written in another idea against this idea's answer, a loop in `store.check` and in `status` like the `threatened_here` one, or a statement that the warning is reported only on the idea that holds the link.

    Then fix the test and the session-start claim to match.

### 🟡 M6. Step 7's preview `.json` omits the digest that `record --expect` needs to name the cause

*   **Plan:** Step 7: "the `.json` records token, date and idea." The Technical Plan ("Previewing and applying") says: "token, date, idea, and the digest of the file previewed", and the cause "IDEA-001 has changed since the preview" needs that digest.
*   **Code:** `digests.sha256` (`digests.py:29-30`) is available for it.
*   **Problem:** The step contradicts the design it implements. Implemented from the step, the first cause can never be named, and Step 11's test "with the right cause … after a report recorded in between" fails.
*   **Fix:** Step 7: "the `.json` records `token`, `date` (`clock.today()`), `idea`, and `digest` (`digests.sha256` of the current bytes; empty for `--new`)."

### 🟡 M7. Step 12 does not update the skill lines that forbid what release 2 allows

*   **Plan:** Step 12: "Update the directives table with `cite`, and the provenance guidance (`stated` vs `imported`)."
*   **Code:** `plugins/idea/skills/idea/SKILL.md`:
    *   line 65: "`imported` … (only for an insight or an assumption)";
    *   line 67: "`*priority:*` … on a requirement (omit for `must`)";
    *   line 76: the `--reconcile` list;
    *   the "Other commands" table (line ~120) has no `idea preview`;
    *   "After each report" (lines ~104-109) does not cover the preview result.
*   **Problem:** If these are left as they are, the agent keeps refusing to import R/Q/O/RK and omits `priority` on imported `must` requirements, which the writer refuses after Phase 1.
*   **Fix:** In Step 12:
    *   replace line 65 with the six kinds;
    *   add "(always on an imported requirement)" to line 67;
    *   add `idea preview`, `record --expect` and `open --report - --expect` to the commands;
    *   say that the import section's step 9 replaces "After each report" for imports only.

### 🟡 M8. Step 13 adds an "Importing" section, but the existing standard contradicts it, and the reviewer checklist would not apply it

*   **Plan:** Step 13: "Add 'Importing', including source safety and the three new fresh-reader flags."
*   **Code:** `plugins/idea/standards/idea-standard.md`:
    *   line 36: "`imported`: … An imported claim starts as an insight or an assumption.";
    *   lines 83-96: "For the reviewer", the numbered checklist the fresh reader follows "in this order" (SKILL.md's fresh-reader prompt points only to that section). It has no step that covers imported entries.
*   **Problem:** The standard would contradict itself. The fresh reader, which follows "For the reviewer", might never apply the three new flags that Phase 4 verifies ("the fresh-reader check flags a planted imported entry").
*   **Fix:** Step 13 also:
    *   rewrites line 36 to match grammar item 1;
    *   adds a checklist item to "For the reviewer": "7. **Imported entries.** Apply 'Importing': findable passage, kind no stronger than the passage, no document claims labelled `stated`/`discovered`".

### 🟡 M9. Step 1 says "items 1–8", but "Changes to the grammar" has no item 6

*   **Plan:** Step 1: "Apply 'Changes to the grammar' items 1–8". The list in "Changes to the grammar" is numbered 1, 2, 3, 4, 5, 7, 8.
*   **Problem:** The implementer cannot tell whether a grammar change was lost (for example a G§11 invariant change) or the list was simply renumbered. Step 1 is the only instruction for the normative grammar.
*   **Fix:** Renumber the list, or restore item 6, and make Step 1 name the items exactly.

### 🟡 M10. Wrong test references for the release 1 imported-kind tests

*   **Plan:** Step 6: "The release 1 test that an imported A is accepted keeps passing; the test that an imported Q is refused changes to accepted."
*   **Code:** No release 1 test records an imported assumption. `tests/test_record.py:339-343` (`test_imported_only_insight_or_assumption`) accepts an imported insight and refuses an imported Q. `tests/test_report.py:80` asserts the substring "never as a conclusion" from the message at `report.py:321-323`, which Step 3 changes.
*   **Fix:** Name the tests:
    *   `test_record.py::test_imported_only_insight_or_assumption`: rename it and turn the Q refusal into an acceptance;
    *   `test_report.py` line 80: keep the substring "never as a conclusion" in the new message, or update the assertion;
    *   if an imported-A test is wanted, list it as new.

---

### 🟢 Nits

*   **N1. Hook regex case.** Step 9's regex `^\s*approve\s+([0-9a-fA-F]{8,64})\s*$` has no `re.IGNORECASE`, but the Technical Plan says "ignoring case". `Approve 3F9A2C71` is refused. Say `re.I` (or `re.fullmatch(..., re.I)`).
*   **N2. Token formula.** "`token(current_bytes, new_bytes)` with `digests.sha256`": `digests.sha256(data)` (`digests.py:29`) takes one bytes argument. Specify the input, for example `sha256(len(cur).to_bytes(8,'big') + cur + new)`.
*   **N3. Approval matching.** `find_approval(state_dir, ideas_dir, token)` matches "starts with TOKEN's first 8 characters". Say whether a typed hex longer than 8 characters must be a prefix of the full token, and that the ideas folder is compared by the resolved path (`state._key`), because `hooks.locate` resolves it (`hooks.py:53`) and `Store` does not (`store.py:22`).
*   **N4. Refusing a set-aside `cite` target.** Step 4 "names where its content went", but `where_now` (`apply.py:70-76`) is for entries that are not live. A set-aside entry is live and not standing (`document.py:424-426`). Give the message, for example "cite needs a standing entry; X is set aside by Y".
*   **N5. `NOTES["also in"]` "cumulative".** `grammar.NOTES` (`grammar.py:66-72`) maps a note to a kind only, and "latest counts" is per-query (`Entry.latest_note`, `document.py:309`). Drop "cumulative" from the grammar.py bullet, or say where it is used. `tests/test_grammar.py:76-81` compares NOTES with the grammar's notes table, so the grammar row must say "any kind".
*   **N6. `Note` model.** Step 3 says parse and render `also in`. `Note.__init__` (`document.py:156`) has no `document`/`passage` fields, and `parse_tail` (`document.py:183-235`) ends in "unknown link or note". Name the fields, for example `Note("also in", date, value=document, reason=passage)` or new attributes.
*   **N7. `preview` usage errors.** Not specified: `preview IDEA-NNN --new`, `--new` without `--title`/`--problem`, `--reconcile` with `--new`, and the budget default (`bin/idea:122-127`). Give the exit-2 cases.
*   **N8. Step 6 labels.** Step 6 marks its test files "(Modify/Create)", but all four exist. Mark them Modify.
*   **N9. README path.** Step 15's `README.md` is the repository root one; `plugins/idea/` has none. Correct as written; this only confirms the path.

## style9

## Style Goldfish review: idea-import.md, Detailed Implementation Plan (lines 524–710)

Mode: REVIEW. No external style standard; persona audit vectors only.
Severity key: 🔴 Blocker, 🟡 Major, 🟢 Nit.

Overall: the section is terse and mostly free of hyperbole, buzzwords and filler. No blockers. Findings are about claims that do not match their evidence elsewhere in the document, ambiguous references, and criteria that cannot be checked.

---

### 🟡 1. Phase 2, item 11 (Performance test): the prompt-hook budget contradicts the NFR

> "the prompt hook still under 200 ms."

The Non-Functional Requirements (line 500) say: "The prompt hook's approval check adds under 10 ms." The plan tests a 200 ms total. "Still" assumes the reader knows a release 1 baseline that this section does not state. The NFR's 1-second preview target also names the machine ("the development container used for release 1's timing tests"), and the plan drops that condition. Action: CALIBRATE.

**Rewrite:** "**Performance** (`IDEA_PERF=1`), on the release 1 timing container: `preview` of a 50-entry report on a 1,000-line idea finishes in under 1 second; the approval check adds under 10 ms to the prompt hook, which stays under release 1's 200 ms budget."

### 🟡 2. Phase 1, item 4: "step 4" is ambiguous

> "Apply `cite` in step 4: a standing entry, after following placeholders …"

Elsewhere in the document "step 4" means the skill's matching step (line 97, "(step 4)"). Here it means step 4 of the writer's eight steps in G§10. A new reader cannot tell which one.

**Rewrite:** "Apply `cite` in G§10 step 4: …"

### 🟡 3. Phase 2, item 11: "with the right cause" names no causes

> "**Token mismatch refused, with the right cause, after:**"

"The right cause" is subjective and cannot be checked. The causes are listed in "`--expect TOKEN` on `record`". Name them, or say the test asserts the message defined there.

**Rewrite:** "**Token mismatch refused, and the message names the cause defined under "`--expect TOKEN` on `record`", after:**"

### 🟡 4. Phase 0, P1: the record items and the stated purpose cannot be measured

> "how long the report is, and whether it stays within context."
> "This calibrates the skill's guidance and the review's page size."

"Stays within context" has no measure (tokens used? whether compaction happened?). "Calibrates" does not say which decision the result drives or what threshold changes it. Without that, P1 produces data with no reader decision. Action: CALIBRATE.

**Rewrite:** "Record: the number of claims found and each item left out; the kind chosen for each claim; the report's length in lines and the session's context use in tokens. Use the results to set the review's page size (currently about 20 items, step 7) and to correct the skill's matching table where the agent chose the wrong kind."

### 🟡 5. Phase 0, P2: the fallback misstates OQ4's alternative 1

> "the design falls back to OQ4's alternative 1 (the skill asks; the writer checks only that the approved token was previewed)"

OQ4 (line 113) says alternative 1 checks "only that a preview was made". "The approved token" implies a recorded approval, which is what the fallback lacks. A claim about another section must match it.

**Rewrite:** "… falls back to OQ4's alternative 1 (the skill asks the person; the writer checks only that a preview with that token was made) …"

### 🟢 6. Phase 1, item 1: "as Devon decides" is ambiguous

> "Apply "Changes to the grammar" items 1–8 as Devon decides OQ1 and OQ2."

"As" can mean "when" or "according to". The text does not say what happens if Devon chooses an alternative.

**Rewrite:** "Apply "Changes to the grammar" items 1–8 according to Devon's decisions on OQ1 and OQ2. If he chooses an alternative, revise those items before Phase 1 starts."

### 🟢 7. Phase 0, closing line and P2: duplicated instruction, unclear "here"

> "If the hook cannot see the typed text, … and this document is corrected."
> "Record the results in a "Phase 0 results" section here, and correct this design where they differ."

The second sentence repeats the first's "correct the document". "Here" could mean this phase or this file. The passive "is corrected" names no actor.

**Rewrite:** Drop ", and this document is corrected" from P2. Final line: "Add a "Phase 0 results" section after this phase, and correct the design where the results differ."

### 🟢 8. Phase 4: "Record the results here"; "the release's specs and reviews"

> "Record the results here. Then copy the release's specs and reviews into `docs/spec-history/v0.2.0/`"

"Here" has no location. "The release's specs and reviews" does not list files.

**Rewrite:** "Add the results to a "Phase 4 results" section after this phase. Then copy `docs/designs/idea-import.md`, `docs/designs/idea-grammar.md` and `docs/designs/idea-import-reviews/` into `docs/spec-history/v0.2.0/`, and tag `v0.2.0`." (Adjust the list to the actual files.)

### 🟢 9. Phase 4: "never" overstates what one manual run per CUJ shows

> "the agent never applies before the person's phrase;"

Five manual runs can show that the agent did not apply early in those runs, not that it never does. Action: CALIBRATE.

**Rewrite:** "in each run, the agent applies only after the person types the phrase;"

### 🟢 10. Phase 1, item 2: bullets have no verbs

> "The `cite` directive in the directive table, not in `RECONCILING`."

Items 3, 4 and 7 use imperative verbs ("parse", "Apply", "Factor"). Item 2 lists nouns, so the reader has to guess the change.

**Rewrite:** "Add `IMPORTED_KINDS = {…}` for the report parser." / "Allow `NOTES["also in"]` on every kind, as a cumulative note." / "Add `cite` to the directive table, not to `RECONCILING`."

### 🟢 11. Phase 1, item 3: `Report.imports()` is listed as a parser behavior

> "`report.py`, `parse_report`: … `Report.imports()` is true when …"

This is a new method, not a parsing rule. Put it in its own bullet with a verb.

**Rewrite:** Add a sibling bullet: "`report.py`: add `Report.imports()`, true when any new entry is imported or any directive is a `cite`."

### 🟢 12. Phase 1, item 4: "and set-aside entries" reads as "written"

> "`Result` records every note and link written, and set-aside entries, so `preview` can list them."

As written, "written" seems to apply to set-aside entries as well.

**Rewrite:** "`Result` records every note and link written and every entry set aside, so `preview` can list them."

### 🟢 13. Phase 2, item 7: "without the save" is redundant

> "`preview` is `_compute` without the save"

`_compute` does not save, so "without the save" adds nothing.

**Rewrite:** "`preview` calls `_compute` and writes only the preview files; `record` calls `_compute` and saves; `open --report` …"

### 🟢 14. Phase 2, item 7: "the `.json`" has no name

> "the `.json` records token, date and idea."

The reader does not know the file's name.

**Rewrite:** "`<key>/preview.json` records the token, the date and the idea identifier." (Use the real file name.)

### 🟢 15. Phase 2, item 11: heading repeats its own body; "Housekeeping" holds a refusal test

> "**Preview has no side effects in the ideas folder:** `preview` writes nothing there"
> "**Housekeeping:** … an outside change refuses `preview` as it refuses `record`."

The first heading says the same thing as its body. An outside-change refusal is a correctness test, not housekeeping.

**Rewrite:** "**No writes to the ideas folder:** directory listing and digests unchanged after `preview`." Move the outside-change test to "**Token mismatch / refusals**", or rename the group "Preview files and refusals".

### 🟢 16. Phase 2 exit test: "CUJ 8 passes as a test" names no test

> "**Exit test:** the full suite passes; CUJ 8 passes as a test."

Item 11 lists no CUJ 8 test or file, so the reader cannot find the test.

**Rewrite:** "… CUJ 8 passes as `tests/test_preview.py` (the "a report recorded in between" case)." Or add the CUJ 8 test to item 11.

### 🟢 17. Phase 1, item 6 heading: "(Modify/Create)" does not say which files are created

> "#### 6. Tests (Modify/Create): `tests/test_grammar.py`, `tests/test_report.py`, `tests/test_record.py`, `tests/test_check.py`"

Item 11 separates Create and Modify, and this heading does not.

**Rewrite:** "Tests (Modify): …", or split it as item 11 does.

### 🟢 18. Verification Plan: "the current Python 3" is not fixed

> "on Python 3.9 and on the current Python 3."

The meaning of "current" changes over time, so the check cannot be repeated.

**Rewrite:** "on Python 3.9 and Python 3.13" (or whichever version the container ships, named).
