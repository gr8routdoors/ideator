# Stage 8: Intermediate Zoom Out Review (round 2)

* **Target:** `docs/designs/idea-plugin.md` at a8bab92 (lines 1–721; feature spec 1–505, implementation plan 507–721)
* **Normative companion:** `docs/designs/idea-grammar.md` (cited `G§n`)
* **Prior version diffed:** 6742c19
* **Stage:** 8, Intermediate Zoom Out (after round-2 fixes)
* **Date:** 2026-12-15
* **Reviewer:** egm-zoom-out (standards: zoom-out-standard, feature-spec-standard)
* **Settled, not re-argued:** EGM is a hard dependency; closing is the person's call; branch collisions are only detected; resolved ideas stay in the main folder; the whole grammar ships in release 1.

## Verdict

**Pass with Majors. No Blockers.** The round-2 fixes are real and mostly minimal: grammar rules are now cited instead of restated, the record algorithm is delegated to G§10 with a byte-exact worked-example test, the index holds only stable fields, outside changes are refused rather than absorbed, and the defaults for `--dir`/`--state` are gone. Every Blocker from the four earlier reports is resolved. Five Majors remain, all with one-paragraph fixes: `adopt` as written can never succeed (it runs a check that always fails on the file it is adopting); Phase 2 depends on Phase 3's `check.py`; the grammar's worked example contradicts the grammar's own reopen rule, so the byte-exact test cannot pass; the newly explicit subagent-report path contradicts the "one report per turn" rationale and skews the stalled signal; and G§4's link-target rules have no tests and are outside the coverage requirement.

No code exists in the repository beyond documents and the vendored EGM copy (`git ls-files`), so there is nothing to reuse; the design's reuse choices (EGM reviewer, standard library, JSON-as-YAML) stand.

## Additions audit

| Addition | Assessment |
|---|---|
| Outside-change refusal plus `adopt` (L262–269, Alt O) | Right call: it closes the "next writer call launders a shell edit" gap at the cost of one command. Defect: `adopt` is defined circularly and does not say it rebuilds the index (Major 1). Minor race on `digests.json` (Nit 6). |
| Required `--dir`/`--state`, no defaults (L195, Risks row L365) | Resolves the split-brain. Two leftovers: `--default-budget` is also required on every subcommand though only `open`/`fork` use it (Nit 2); the repository root is taken from `git -C <dir>`, which fails before the ideas folder exists (Nit 3). Subagents never see the session-start prefix (folded into Major 4). |
| `resolves-into` subcommand rename (L203) | Clean. No stale `link` subcommand references remain; `set_resolves_into` and its tests match. |
| Reduced index fields; "the writer never reads the index" (L252–260) | Good simplification; closes the catalyst's index-conflict Major. The "never reads" claim is true only of writing commands: `check`, `status` and the session-start hook read it (Nit 4). Because the next number comes from files only, a hand-deleted highest idea's number is reused, against G§2 (Nit 5). |
| JSON result shapes (L219–238) | Proportionate and needed. Small inconsistencies: "every success has `id`" is false for `status`, `check`, `reindex`; `check` with failures exits 1 but its `ok` value is not stated; `left_open` drops the fork target that G§8 records (Nit 7). |
| "Who implements each part of the grammar" table (L145–161) | Valuable and at the right altitude. Missing a row for G§2 (statuses, folders, lifecycle) and invariant 2 appears nowhere in it (Nit 8). |
| CUJ 5 (L110–114) | Checked against G§5/G§10: confirm and answer follow O-1 forward to CN-1 within the report, step 5 stores `answered by: CN-1`, the earlier `threatens: O-1` resolves forward, progress is counted. Correct and needed; it is the only end-to-end path for options and risks. |
| Skill bullets on person-owned decisions (L340–346) | Resolves the critic's M3. Wording slip: a priority note has no person field, so "records the name they give" does not apply to it; and every requirement recorded without asking silently gets the strongest priority, `must` (Nit 9). |
| Phase 1–6 plan: `grammar.py`, `apply.py`, `clock.py`, `tests/helpers.py`, fixtures, byte-exact test | Resolves readiness B1, M1, M2, M8, M9. Not over-engineered: `clock.py` is one function, helpers are the minimum the CUJ and CLI tests share. Problems: phase dependency on `check.py` (Major 2); byte-exact test hits a grammar contradiction (Major 3); the test that `LEGAL_MOVES`/`LINKS` "match G§4/G§5" compares one hand-typed table with another (Nit 10); `example-day2.md` is not a grammar block, so "the fixtures equal the grammar document's example blocks" holds for two of three (Nit 10); `tests/perf.py` is not a `test_*` file and "run by the timing tests" names nothing (Nit 11). |
| Subagent reports made an explicit skill feature (L242, L340) | New scope, and it contradicts Alternative H (Major 4). |

Scope creep check: nothing added is speculative except the subagent-report path. `fork --repair`, the per-idea `--budget` flag and the `budget` subcommand remain from before (earlier Nits, still open, acceptable).

## Earlier findings status

Blockers and Majors from the four round-2 reports.

| Finding | Status | Evidence |
|---|---|---|
| ZO M1: outside change erased by next writer call | Resolved, with a new defect | L190, L269, Alt O; refusal plus `adopt`. See Major 1. |
| ZO M2: defaults for `--dir`/`--state` | Resolved | L195: required, absolute, exit 2 with hint; Risks L365. |
| Catalyst M1: volatile fields in `index.yml` | Resolved | L256–260: title, status, opened, resolves_into only. |
| Comp M1: directive vocabulary incomplete | Resolved | L240 cites G§10; table L145–161; tests L590–602 cover all eight directives. |
| Comp M2: "close" means two things | Resolved | Terms L30 ("close a risk"). |
| Comp M3: `resolves_into` undefined | Resolved | Terms L34. |
| Comp M4: header fields never listed | Resolved | L181 lists all eleven and cites G§7. |
| Comp M5: writer behaviour on outside change | Resolved | L269. |
| Comp M6: closed-idea command contradiction | Resolved | L217; Phase 3 test L621. |
| Comp M7: template section count | Resolved | Step 6, L545. |
| Comp M8: who sends non-reconciling reports | Resolved, but the answer adds a contradiction | L242, L340. See Major 4. |
| Comp M9: `--dir` absolute vs relative | Resolved | L195. |
| Comp M10: when the fresh-reader check runs | Resolved | L345: before closing and on request. |
| Comp M11: merged `index.yml` workflow | Resolved | L260. |
| Critic B1: `idea check` lists fewer checks than G§11 | Resolved | L277: "every invariant of G§11"; Phase 3 test "one fixture per invariant" (L627). |
| Critic M1: directive set incomplete | Resolved | As Comp M1. |
| Critic M2: skill and standard silent on new kinds | Resolved | Skill L341; standard headings L668. |
| Critic M3: person-owned decisions unguarded | Resolved | L342, Risks L372, fresh-reader L352. Wording nit (Nit 9). |
| Critic M4: resolve listings stated three ways | Resolved | Goals L58, Closing L248, skill L344 all name the three lists. |
| Critic M5: result lacks reopen / re-add | Resolved | `reopened`, `readded` in result (L224–225); skill L343. |
| Critic M6: fresh-reader omits G§12 judgments | Resolved | L352 matches G§12. |
| Critic M7: risks table predates full grammar | Resolved | Rows L370–372; cross-idea read under lock stated at L240. |
| Critic S-M1: partial restatements | Resolved | Terms L26; sections cite G§n; duplicate state diagram removed. |
| Critic S-M2: no per-construct implementation map | Resolved, one row short | Table L145–161 (Nit 8). |
| Critic ST-M1: "close" | Resolved | Terms L30. |
| Critic ST-M2: `link` subcommand | Resolved | Renamed `resolves-into` (L203). |
| Readiness B1: record algorithm unspecified | Resolved in the spec; one grammar defect remains | L240 and step 10 follow G§10's eight steps; byte-exact test L589. Where a moved entry is filed is still unstated, and the example contradicts the reopen rule (Major 3). |
| Readiness M1: no home for rule tables and queries | Resolved | `grammar.py` (step 4), queries in `document.py` (step 5). |
| Readiness M2: notes missing from model | Resolved | Step 5 `Entry.tail`, `Note`; G§4 citations now include `reopened` and `from`. |
| Readiness M3: phase split of `record` tests; `state.py` too late | Partly resolved | Record tests and `state.py` now in Phase 2; but `apply.py` and `adopt` in Phase 2 need `check.check_idea` from Phase 3 (Major 2). |
| Readiness M4: JSON shapes undefined | Resolved | L219–238 (Nit 7). |
| Readiness M5: merge counted as a move | Resolved | G§5 "not counted"; `MOVE_OPERATIONS` (L527); test L595. |
| Readiness M6: invariant 8 with repeated answers | Resolved | G§11.8 now "the last of its `answered by` and `reopened` lines"; tail lines in added order; test L596. |
| Readiness M7: points-to for moved, pruned, cross-idea targets | Resolved | Step 10 "as it is now, after following it forward"; cross-idea via `load`; test "risk whose only target was pruned" (L627). Uncovered: a target that follows to `-` (a closed risk), e.g. `mitigates RK-1` after RK-1 closed (part of Major 5). |
| Readiness M8: template stale | Resolved | Step 6. |
| Readiness M9: test infrastructure | Resolved | Steps 2 and 7; `tests/perf.py` (Nit 11). |
| Codebase M1: missing modules | Resolved | `grammar.py`, `apply.py`, `test_grammar.py`, `test_record.py`. |
| Codebase M2: shared helpers | Resolved | `tests/helpers.py`, step 7. |
| Style M1: 330-word test bullet | Resolved | Sub-bullets L590–602, L612–618. |
| Style M2: "nine sections" | Resolved | Step 6. |

Earlier Nits still open: ZO 6 (the budget is set in four places: setting, `--default-budget`, `--budget`, `budget` subcommand); catalyst Nit 2 (`fork --repair` as a user-facing command); readiness N3 (G§9 `failure = entry-id " fails " entry-id` cannot express a conclusion failing a `must` requirement in another idea, although `fails` may point across ideas); readiness N1 (an explicit `*priority:* must` on a new requirement: accepted or refused?). None blocks.

## Grammar coverage gaps

Owner in the spec, and a test in the plan, for each part of `idea-grammar.md`:

* **Kinds** (R, A, Q, O, I, CN, RK, D): owned (table L150–153) and tested (L590–602). Gap: G§3 "an imported claim enters as an insight or an assumption, never as a conclusion" has no owner. Invariant 10 only requires `confirmed by` on an imported conclusion; whether the writer refuses an imported `R`, `Q`, `O`, `RK` or a new imported `CN` is unstated, and it is not a G§12 judgment either.
* **Links** (14): owned by the writer at write time (L154). Tested: `addresses`, `meets`, `fails`, `contradicts`, `threatens`, `answered by`, `forked to`/`from`, cross-idea targets. **Not tested:** the Points-to refusals of `kills` (only Q, O, I), `supersedes` (same kind, same idea, so no cross-idea target), `mitigates` (only risks), and the Allowed-on refusals of `threatens` (only on risks) and `addresses` (only on options) through a `link` directive. A link whose target follows to `-` is not specified. See Major 5.
* **Notes** (`confirmed by`, `priority`, `reopened`, `state`): owned and tested. Refusal of `confirm` on a non-standing conclusion is not listed (covered in principle by the coverage requirement).
* **Directives** (8): all owned and tested.
* **Changes** (G§5, 13 rows): all owned. Small test gaps: merge with a discarded or non-standing entry refused; `answer` on a question already resolved; counters unchanged by `resolve`/`archive`/`restore` (G§7 last row).
* **Invariants 1–10:** owned by `check.py` and enforced on `record` through `apply.py`. "Enforced on every write" (Goal L52) is not stated for the other writing commands (`retitle`, `prune`, `resolve`, `archive`, `restore`, `fork`); say `store.save` runs `check_idea`. Invariant 2 has no row in the ownership table (Nit 8).
* **G§2 lifecycle:** owned in the subcommand table and refusals (L217) and tested (L615–621); missing from the ownership table. "Numbers are not reused" is not guaranteed after a hand deletion (Nit 5).
* **G§6 cross-idea following:** "followed forward through that idea's History" and G "Limits" ("`idea check` reports a citation it cannot resolve") have no explicit test; add one `check` fixture citing a moved entry in another idea, and one citing a missing idea.
* **G§12 judgments:** owned by the standard (L668). The heading list has no heading for "whether the links make sense", though the reviewer checks it (L352).

## New findings

### Major 1. `adopt` can never succeed as written, and does not say it rebuilds the index

* **Quote:** L269: "`adopt` runs `idea check` on the file and, if there are no failures, records its digest". L277: `idea check` reports as failures "... a file changed outside the writer".
* **Rationale:** the file being adopted is by definition changed outside the writer, so `idea check` on it always reports at least one failure, and `adopt` always refuses. Separately, an outside edit to the header (title, status, `resolves_into`) leaves `index.yml` out of step, and the Goal (L55) requires the index to equal a rebuild after every writing command; `adopt` is not said to rebuild it.
* **Simplest fix:** "`adopt` runs the per-idea checks (`check_idea`, every invariant of G§11) and, if none fails, records the digest and rebuilds the index." Add a Phase 2 test: an outside edit to the title is adopted and the index changes.

### Major 2. Phase 2 depends on `check.py`, which Phase 3 creates

* **Quote:** Step 10 (Phase 2): "then the invariants of G§11 for this idea (by calling `check.check_idea`, step 15)". Step 11 (Phase 2): `adopt` in `store.py`. Step 14 test (Phase 2): "`adopt` of a malformed file refused". Step 15 (Phase 3): "`plugins/idea/lib/idea/check.py` (Create)".
* **Rationale:** Phase 2's exit test, "all tests pass", cannot pass without a module that Phase 3 creates. G§10 step 7 is part of applying a report, so the per-idea invariant checks belong with `record`.
* **Simplest fix:** create `check.py` with `check_idea` in Phase 2 (before `apply.py`), with its per-invariant fixture tests. Phase 3 then modifies `check.py` to add `check(...)`: cross-idea, outside-change and index checks.

### Major 3. The grammar's worked example contradicts its reopen rule, so the byte-exact test cannot pass

* **Quote:** G§5: a reopened question "returns to the end of `Open questions`"; G§10 step 6 reopens after step 4 applies moves. Example: on day 2 Q-1 is in `Resolved`; the day-3 report moves CN-1 to Q-2; the resulting file lists Q-1 *before* Q-2 under `Open questions`. Plan, step 14: "`record` of `example-day3-report.md` on `example-day2.md` produces `example-day3.md` byte for byte".
* **Rationale:** if the moved Q-2 is filed at the end of `Open questions` (the only position the grammar gives for anything), and Q-1 is then reopened to the end, the order is Q-2, Q-1. The grammar never says where a moved entry is filed, and no ordering rule gives Q-1 first while the reopen rule holds. The implementer has to guess, and either the test or the grammar is wrong. This is a grammar defect, but the spec's main conformance test depends on it, so it has to be settled before Phase 2.
* **Simplest fix (in the grammar, cited by the spec):** state in G§5 that a moved entry is filed at the end of its new section, and correct the example to list Q-2 before Q-1. The alternative is to state "entries in a section are kept in number order", which makes the example right but changes "end of section" in `add`, reopen and re-add.

### Major 4. Subagent reports contradict "one report per turn" and skew the stalled signal

* **Quote:** L242: "The skill lets subagents ... send what they found as reports, so findings are not lost when their context ends". L340: "to send one report per turn ... and that subagents send their findings without it". Alt H (L434): "One report per turn keeps `update_count` meaning 'turns that changed the idea'". Stalled signal 3 (L309): `reports_since_progress` ≥ 3.
* **Rationale:** this path became an explicit feature in this round. One exploration turn with three subagents writes three non-progress reports and trips "questions frozen" on its own. That is the distortion Alternative H gives as its reason for rejecting separate commands. It is also speculative: a subagent returns its result to the main agent anyway, so findings are not lost when its context ends. It also adds an unsolved plumbing problem: a subagent does not get the session-start context, so it has no command prefix, and with no defaults its calls exit 2.
* **Simplest fix:** the skill has subagents return their findings to the main agent, which sends them in its one report for the turn. Keep `--reconcile` as G§10 requires, with the guard described as protecting against any non-reconciling caller. If subagent writes are kept, state that `update_count` counts reports rather than turns, correct Alternative H, and tell the skill to pass the prefix into the subagent's prompt.

### Major 5. G§4's link rules have no tests and are outside the coverage requirement

* **Quote:** Verification Plan (L711): "every refusal and check named in this document or in G§5, G§10 and G§11 has a test that triggers it". G§4: "'Allowed on' and 'Points to' are checked when the link is written". Step 14 links tests: "`contradicts`; a cross-idea link ...".
* **Rationale:** G§4's write-time refusals are not invariants (invariant 7 covers only where kind-specific links sit, not what they point to), so neither the G§11 fixtures nor the G§5/G§10 refusals reach them. `kills` → only Q/O/I, `supersedes` → same kind and same idea, `mitigates` → only risks, `threatens` and `addresses` allowed only on risks and options: none has a listed test. A target that follows forward to `-` (a closed risk) is not specified either. This is the gap the coverage audit asked about: a link without a test.
* **Simplest fix:** add G§4 to the coverage requirement, and one line to step 14: "links: for each of the fourteen links, one accepted case and each Allowed-on and Points-to refusal, including `supersedes` across kinds or ideas and a target that follows to `-` (refused)." State the `-` case in step 10.

### Nit

1. **Ownership of the imported-entry rule.** G§3 "an imported claim enters as an insight or an assumption, never as a conclusion" has no owner. *Fix:* say whether `record` refuses other kinds with `imported` provenance (and a new `CN` without `confirmed by`), or assign it to the idea standard's "Each provenance kind".
2. **`--default-budget` required everywhere.** L195 makes it required for `check`, `status`, `select` and the rest, though only `open` and `fork` read it. *Fix:* required only on `open` and `fork`. Better still, close the open ZO Nit 6 and drop per-idea `--budget`.
3. **Repository root before the ideas folder exists.** L195 "`git -C <dir> rev-parse --show-toplevel`" fails on the first `open`, when `<dir>` does not exist. *Fix:* use the nearest existing ancestor of `<dir>`.
4. **"The writer never reads the index"** (L260) is true of writing commands only; `check`, `status` and the session-start hook read it (L277, L292). *Fix:* "No writing command reads the index."
5. **Number reuse after a hand deletion.** The next number comes from files only (L260), so deleting the highest-numbered idea lets `open` reuse its number, against G§2 "numbers are not reused". "Reported by `idea check` when the committed index still lists it" does not say whether "committed" means `HEAD` or the working file, and the next write rebuilds the working file. *Fix:* state that detection reads `HEAD:index.yml`, and accept number reuse after a hand deletion as a limitation in the Risks table.
6. **`digests.json` has no lock.** It is shared by all of a user's repositories (L171) and updated read-modify-write under a lock held per ideas folder. Two repositories written at once can lose a digest, which later shows as a false outside change. *Fix:* guard it with the same lock as `active.json`, or key a file per repository root.
7. **JSON details.** L219 "every success has `id`" is false for `status`, `check` and `reindex`. `check` with failures exits 1, but whether it prints `"ok": true` is unstated. `resolve`'s `left_open` drops the fork target G§8 records. *Fix:* "`id` where the command names an idea"; "`check` always prints `ok: true` with its problems"; `left_open: [{"id": "Q-7", "forked_to": "IDEA-002"}]`.
8. **Ownership table misses G§2.** No row for statuses, folders and lifecycle, and invariant 2 appears nowhere. *Fix:* add a row: "Ideas and statuses (G§2) | `open`, `fork`, `resolve`, `archive`, `restore`, closed-idea refusals | invariants 2, 3 | asks before closing | — | lists active ideas".
9. **Skill bullet on decisions** (L342): "records the name they give" does not fit `priority`, whose note has no person field. Every requirement recorded without asking defaults to `must`, the strongest priority. *Fix:* "records who decided, where the grammar has a field for it"; tell the skill that recording a requirement with no priority asserts `must`.
10. **Low-value grammar-table test and fixture claim.** The test that `LEGAL_MOVES`/`LINKS` "match G§4/G§5" (L557) compares one hand-typed table with another; the behavioural tests in step 14 already cover them. `example-day2.md` has no block in the grammar, so "the fixtures equal the grammar document's example blocks" covers only the day-3 file and report. *Fix:* drop the table test, or derive the expected tables from the grammar's Markdown tables. Reword the fixture claim to name the two blocks.
11. **`tests/perf.py` is never run.** `unittest discover` loads only `test_*.py` files, and "run by the timing tests" names no test. *Fix:* name it `tests/test_perf.py`, or give its run command in the Verification Plan.
12. **Session-start cost of the outside-change check.** `digests.py` runs `git rev-parse` and `git hash-object` per file. With 100 ideas that is about 200 subprocesses on top of `git grep`, against a 2 s budget. *Fix:* one `git ls-tree -r HEAD -- <ideas folder>`, with blob hashes computed in Python.
