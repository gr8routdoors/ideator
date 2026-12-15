# Stage 9: Implementation Readiness Test (round 2)

* **Target:** `docs/designs/idea-plugin.md`, DetailedRange lines 460–630 ("Detailed Implementation Plan" to end)
* **Context:** `docs/designs/idea-grammar.md` (normative; release 1 implements all of it); target lines 1–459 (feature spec)
* **Stage:** 9 (Implementation Readiness), single pass
* **Date:** 2026-12-15
* **Commit:** 72ad7bf (target and grammar unchanged at HEAD)
* **Reviewers:** egm-implementation-readiness and egm-codebase-details (standard: `implementation-readiness-standard.md`), egm-style

**Verdict: NOT READY.** The plan covers the old grammar well (phases, file list, hooks, lifecycle) but was not brought up to the full grammar. An engineer could not implement `record` for requirements, options, risks, notes and auto-reopen without making output-visible design decisions. No module owns the grammar's semantic rules, notes are missing from the data model, and the Phase 3 tests exercise `record` behaviour that no step implements.

Severity key: 🔴 Blocker, 🟡 Major, 🟢 Minor.

---

## 1. egm-implementation-readiness: NOT READY (1 Blocker, 9 Major, 9 Minor)

### 🔴 B1. The `record` algorithm is unspecified, and its choices change the file the writer produces

*Step 7, `store.py`: "One function per writing subcommand: `open_idea`, `record`, … Each follows the four steps under 'The writer'."* The four steps cover locking and atomic writes. They do not say how a report is applied. `record` is the core of the full grammar, and the worked example (grammar, "Example") depends on choices the plan leaves open:

* **Order of application.** Are placeholders numbered before directives run, or after? If a report adds `Q-new1` and also moves `CN-1 → Q`, which of the two becomes `Q-2`? The order (all new entries, then directives in report order, then link rewriting, then reopen) has to be fixed, because numbers are permanent and CUJ 3 asserts specific numbers (`D-3`, `Q-9`).
* **Placeholder substitution outside link lines.** In the example the stored `D-1` body and History note read `(I-1)` where the report said `(I-new1)`, and the provenance `derived · from I-new1` became `from I-1`. The grammar's provenance and reason productions do not allow placeholders, and §4 says identifiers in body text are prose. The plan has to say whether placeholders are substituted in provenance, in body text, and in directive reasons.
* **Discard body text.** §5 says "the reason becomes the first body line", but the example writes `Invalidated: the client retries…`: the operation is added as a capitalised prefix, and the reason's first letter is lowercased. The exact rule needs to be stated.
* **Where each change goes.** Moved entries go to the end of their new section. Reopened questions go to the end of `Open questions`, after this report's moves. New links on an entry that already has notes go after its existing links and before its notes. A note goes after any existing notes. A question that is answered again gets its second `answered by` line placed somewhere. Only some of these follow from the EBNF; the plan should state all of them.
* **Progress and counters.** Which directives count as progress (`answer`; a new `CN`; a promotion to `CN`). Whether a merge counts toward `movements` (see M5). That an answer given by a placeholder is resolved before the reopen pass.

**Guidance:** add a numbered "record algorithm" under step 7, or a new `apply.py`, that gives the passes in order. Add a test that feeds the grammar's day-3 report to the day-2 file and asserts that the output is byte-identical to the worked example. That test would catch every item above.

### 🟡 M1. No module owns the grammar's rule tables or semantic queries

*Steps 3 and 7.* `document.py` lists `allocated`, `live`, `next_number`, `citations`, `lineage`, `thrash_count` and `render`. The newer grammar needs these as well, and the plan does not say where they live:

* `follow(doc, ident)`: follow History forward to a live identifier, `-` (closed), or a dead end. Prune, reopen, `check`, `resolve` and risk reporting all use it.
* `answer_stands(doc, q)`.
* `effective_priority(entry)`: the latest `priority` note, or `must` if there is none.
* `risk_state(entry)`: the latest state note, or `open` if there is none.
* `fails_must(doc, ideas)`, shared by `check` (warning) and `resolve` (resolution line).
* `threatened_all_gone(doc, rk)`.
* The constant tables: legal moves (§5), "Allowed on" and "Points to" for each link (§4), notes allowed on each kind (§3), and the directives that need `--reconcile`.

Without one home, `report.py`, `store.py` and `check.py` will each hold their own copy. **Guidance:** add `plugins/idea/lib/idea/grammar.py` (Create) for the tables and queries, and `tests/test_grammar.py` for them.

### 🟡 M2. The data model in `document.py` has no notes

*Step 3: "entries (identifier, headline, provenance, body lines, link lines)".* Notes (`confirmed by`, `priority`, `reopened` (question and risk), `mitigated`, `accepted by`) are a separate block in the EBNF (`{ link-line } { note-line }`) and carry state. The entry record also needs:

* its section: open, or the `Resolved` subsection;
* a parsed form of each link (name, then a list of `(entry-id, idea-id | None)`);
* a parsed form of each note (kind, person, date, reason, `answer now` identifier).

The Resolution lines (§9 `resolution-line`) need a parsed form too. The `citations` definition ("link lines, including `*forked from:*`, and History") leaves out the `reopened … answer now Q-2` note, which §4 counts as a citation. It also does not say whether `derived · from` provenance is checked. §4 does not list provenance as a citation, but the example's provenance cites `I-1`.

### 🟡 M3. The Phase 2 and Phase 3 split puts `record` features in Phase 3 tests with no step implementing them

*Step 12 adds only "`prune`, `resolve`, `archive`, `restore`, `fork --repair`".* The step 14 test list exercises `confirm`, `contradicts`, option moves, `addresses`, `prioritize`, `meets`/`fails`, risk `mitigate`/`accept`/`reopen`/`close`, and question auto-reopen. All of these are `record` behaviour, which step 7 (Phase 2) owns. So the Phase 2 exit test ("all tests pass") passes without them, and Phase 3 has no implementation step for them. There is a second dependency problem: `open` and `fork` "select" the new idea, but `state.py` does not appear until Phase 4 (step 16). **Guidance:** either move all `record` directive tests into Phase 2's `test_store.py` (or a new `tests/test_record.py`), or add a Phase 3 step "`store.py` (Modify): requirements, options, risks, notes, reopen". Move `state.py` into Phase 2, or say that `open` and `fork` select only from Phase 4 on.

### 🟡 M4. The JSON result shapes are not defined

*Writer table; step 10: "prints the JSON result"; step 11: "CLI: JSON output shape for success and refusal".* The only fields named are `id`, `assigned` and `warnings`. Each of these is undefined, and the hooks and the skill both consume them:

* the `record` field that lists reopened questions and pruned questions whose answer stopped standing (§5, "Pruning");
* the budget-warning payload and its prunable list;
* the `resolve` result (left open, risks not closed, failing musts);
* the `status` output (the active list with open-question counts, and the stalled ranking with signals, `movements` and thrash);
* the `Problem` record from `check` (idea, entry, code, message, and a severity of failure, warning or info) and how `check` serialises it.

Under the zero-decision rule these are API signatures. **Guidance:** add one JSON example per subcommand.

### 🟡 M5. The grammar leaves open whether a merge is a "move row", and the plan inherits that

§5 says a merge "Counts as a move: yes". §11 invariant 6 says "Every move row is a legal pair from §5, and `movements` equals the number of move rows", and a merge (same prefix) is not one of the legal pairs. `check.py` cannot satisfy both statements. **Guidance:** define a move row as `promoted | demoted | invalidated | killed | merged` and limit the legal-pair check to the first four, or decide that merges do not count. Then fix the grammar.

### 🟡 M6. Invariant 8 cannot be checked for questions answered more than once

§11.8: "every open question with an `answered by` line also has a later `reopened` note". §5: "If the question is answered again, it gains a second `answered by` line, and the latest one counts." `answered by` lines have no date, and the EBNF places every link line before every note line, so neither position nor date can show what "later" means. `check.py` and the reopen logic need a rule, for example: "an open question has as many `reopened` notes as `answered by` lines; a resolved one has exactly one more `answered by` line than `reopened` notes". No test covers answer, reopen, answer again, reopen again.

### 🟡 M7. The check on what a link may point to is ambiguous for moved, pruned and cross-idea targets

*Grammar §10: "Link targets are checked against §4's 'Points to' column when written".* Citations may name any allocated identifier, so `meets R-3` is legal after `R-3` became `D-2`. The plan does not say whether the target's kind is taken from its prefix or from where it now is after following History. For `… in IDEA-004`, it does not say whether `record` opens the other idea to confirm that the identifier is allocated, or leaves that to `check` (invariant 4), or how a missing or archived idea is handled. A test exists ("link to an unallocated identifier refused"), but only for the same idea. Also, a pruned threatened entry follows forward to its answering insight, so a risk "whose threatened entries have all been discarded or pruned" cannot be found from the end point alone. The rule has to look at the operations along the chain. The step 14 test covers only "all discarded".

### 🟡 M8. The template step is stale against the grammar

*Step 4: "the nine sections each holding `*(none yet)*`".* The grammar has eleven `##` sections plus `### Resolved`. Following step 4 produces files that fail the step 3 parser and invariant 1. `Problem` cannot be empty (`problem = "## Problem" NL text-line { text-line }`), so the template needs a `$problem` placeholder, which is not listed. `resolves_into` (from `open --resolves-into`) and the optional `*forked from:*` line need placeholders or must be written in code. In addition, `$title` appears both in the JSON header (where it must be quoted) and in the `#` line (raw), so one `string.Template` value cannot fill both. **Guidance:** build the header with `write_header` and use the template only for the body, with `$id`, `$title`, `$forked_from` and `$problem`.

### 🟡 M9. The test infrastructure is not specified

Phases 2 to 4 need the following, and none is described:

* a clock that tests can set ("today", "`opened` before today", the dates on notes and History rows): for example a `today()` in one module that tests patch, or an `IDEA_TODAY` variable;
* a helper that builds a temporary git repository, for CUJs, `HEAD` comparison and `git grep`;
* a fixture builder or fixture files for "merged branch", "shell edit" and "teammate's pulled change";
* a generator for the "100 ideas / 100,000 tracked files" timing tests.

The readiness standard asks for these where they apply, and the Phase 4 timing assertions cannot be written without them.

### 🟢 Minor

* N1. Step 6 (`report.py`) lists errors only for prefixes, provenance, operations, move pairs and placeholders. It also needs: a `new-note-line` that is not allowed on the new entry's kind; an explicit `*priority:* must` (allowed, or refused?); a directive that names an identifier only in History (§10: "refused with a message saying where its content went"); `answer` naming a target that is not an insight or conclusion; `answer` on a question that is already resolved or has been forked. `refs-or-placeholders` is used in the EBNF and never defined.
* N2. Merge scope is undefined. Can risks, `D` entries, resolved questions or requirements be merged? What happens to the removed entry's links and notes?
* N3. `resolution-line` "fails a must" uses a bare `entry-id`, so a conclusion that fails a `must` requirement in another idea cannot be written.
* N4. `archive --by` should say whether the replacing idea may be the same idea, or a closed one.
* N5. Thrash is computed (`thrash_count`), but no output that shows it is named (status? session start?).
* N6. The coverage requirement is limited to refusals "named in the Technical Plan". Most refusals are in the grammar (§5, §10, §11). Extend it to the grammar.
* N7. `bin/idea` in Phase 2 defines every subcommand, but `prune`, `resolve`, `status`, `check`, `select` and `hook` do not exist until Phases 3 and 4. Say what they do until then (for example, not registered yet).
* N8. Step 20 adapts `idea-standard.md` from a file in another repository and branch. List the required headings, or inline the source rules, so the deliverable does not depend on access to TinkerBuild.
* N9. The Phase 6 check "at least one finding for … a conclusion with no `*rests on:*` line and no `stated` provenance" assumes that this is a violation. A `discovered` conclusion with `confirmed by` may be valid under the standard. State the expected finding.

---

## 2. egm-codebase-details (0 Blocker, 2 Major, 6 Minor)

**Verified against the repository at 72ad7bf:**

* The repository holds only `README.md` (a 9-byte placeholder), `LICENSE`, `docs/` and the vendored `.claude/skills/egm/`.
* There is no `.gitignore`, `.claude-plugin/`, `plugins/` or `tests/`, so every Create marker in steps 1–24 is correct.
* `README.md` is correctly marked Modify.
* `.claude/skills/egm/.claude-plugin/plugin.json` has `"name": "egm"` and registers `agents/comprehension.md`, whose front matter is `name: egm-comprehension` (giving `egm:egm-comprehension`).
* The EGM README uses `claude plugin marketplace add google/elephant-goldfish-model`, which matches step 24.
* `docs/designs/idea-grammar.md` and `docs/roadmap.md` exist at the cited paths.
* Every file the plan proposes is marked Create, Modify or mode 755.

### 🟡 M1. The two modules where the new rules belong are missing from the file list

This is the codebase side of readiness M1 and M3. The file boundary (the Phase 5 write allowlist, in the standard's terms) has no file for the grammar rule tables or semantic queries, and no test file for `record` directives beyond `test_store.py`. As written, an implementer must either break the allowlist or put everything in `store.py`. Add `plugins/idea/lib/idea/grammar.py` (Create), `tests/test_grammar.py` (Create) and `tests/test_record.py` (Create), or state that `store.py` and `test_store.py` take them.

### 🟡 M2. Shared test helpers are missing

This is the codebase side of readiness M9, raised again because the persona treats test infrastructure as production code. The plan names `tests/__init__.py` only as a `sys.path` shim. Add `tests/helpers.py` (Create) with: the temporary git repository builder, the clock patch, the fixture idea builder, and a `run_cli(args, stdin)` wrapper that the CLI and CUJ tests share. List its functions.

### 🟢 Minor

* N1. `python3 -m compileall -q plugins/idea/lib plugins/idea/bin` (Verification Plan) does not compile `bin/idea`: `compileall` only compiles `*.py` files, and the script has no extension. Use `python3 -m py_compile plugins/idea/bin/idea` for the script.
* N2. Step 10's fallback `--state` default `~/.claude/plugins/data/idea` is an unverified guess at `CLAUDE_PLUGIN_DATA`'s path. The real folder name may include the marketplace. Add it to the Phase 0 step 4 list, or drop the default and require `--state`.
* N3. Phase 0 step 4 does not confirm the `userConfig` schema that step 22 relies on (`options`, `min`, `type: "number"`, `title`). Add it to the list of names to confirm.
* N4. Phase 0 and Phase 6 ask for "a checkout of `google/elephant-goldfish-model`" as `<egm>`. The repository already vendors EGM at `.claude/skills/egm/` with a valid `.claude-plugin/plugin.json`. Say whether `--plugin-dir .claude/skills/egm` is acceptable, which removes an external clone.
* N5. Phase 0 writes "Phase 0 results" into `docs/designs/idea-plugin.md`, but that file is not in the file list as Modify.
* N6. Step 8's `index.yml` row carries `archived`, which is not a header field. Grammar §11.11 says "exactly the values in its header", and spec line 227 says the index "holds nothing that is not in the headers". State that `archived` is derived from `status`, or drop it.

---

## 3. egm-style (0 Blocker, 2 Major, 6 Minor)

### 🟡 M1. Step 14's test list is one 330-word bullet

*"Lifecycle: prune refusals … commands refused on closed ideas."* It runs about 35 cases together with semicolons, and mixes `record` directive tests, `check` warnings and lifecycle commands, so it cannot be checked against the coverage requirement. Split it into sub-bullets by feature, matching the grammar's own grouping: questions and answers; options; requirements and priority; risks; notes; closing. The same applies to step 11's "Store:" sentence.

### 🟡 M2. A factual statement in the plan contradicts the normative grammar

*Step 4: "the nine sections".* The count was carried over from the earlier grammar. Because the grammar "wins" by its own rule, a stale number in the plan sends the implementer to rebuild a file that fails the parser. Classify as CALIBRATE: replace the count with "the sections of `idea-grammar.md` §9, in order, each empty section holding `*(none yet)*`; `Problem` holds `$problem`".

### 🟢 Minor

* N1. Step 3: "unescapes `\` lines" is too short to act on. Write "removes the leading backslash from escaped lines (§9 'Escaping'), and `\|` in History notes".
* N2. Step 13: "plus the information list of entries resting on discarded entries" names one of the four §4 report items. This reads as if the others are excluded. Name all four, or drop the phrase, because "every check listed under 'Integrity check'" already covers them.
* N3. Spec line 151 lists notes as "(priority, confirmation, risk state)" and leaves out question `reopened`. Keep it consistent with the grammar's note table.
* N4. Line 3 status "reviewed (EGM stages 5–9 and one re-audit)" describes the review before the full-grammar change (commit 72ad7bf). Classify as CALIBRATE: give the round and the date.
* N5. Phase 6, "returns at least one finding … and no findings for the CUJ 4 file", is an exact pass criterion on a model reviewer's output. Classify as CALIBRATE: name the expected finding, and allow "no findings that name an entry" for the clean file.
* N6. "Work proceeds in phases. Each phase ends with its tests passing and leaves the repository in a working state." Phase 0 has no tests and Phase 6 has no exit test. Classify as CALIBRATE: say "Phases 1–5 end with…", or give Phase 6 its checklist as the exit test.

---

## Answers to the key questions

* **Can an engineer implement the full grammar without guessing?** No. The file format (EBNF) and the lifecycle commands are specified well enough. `record` is not specified: the order in which it applies a report, where placeholders are substituted, the discard body prefix, numbering between new entries and move targets, and its result fields (B1, M4). The merge-counting conflict (M5) and multiple answers on one question (M6) also need decisions.
* **Missing modules and tests for the newer parts:**
  * a rules and semantics module (`grammar.py`) with `follow`, `answer_stands`, `effective_priority`, `risk_state`, `fails_must` and the link and move tables (M1);
  * notes in the `document.py` model (M2);
  * a `record`-directive implementation step and its tests in the right phase (M3);
  * a byte-exact worked-example test;
  * tests for answer, reopen, answer again (M6);
  * tests for risk reporting through pruned entries, and for cross-idea `meets`/`threatens` (M7);
  * shared test helpers (M9, codebase M2).
* **Are the phases and exit tests still right?** The order is sound, but Phase 3 tests `record` features that Phase 2 implements without testing them, and `open`/`fork` selection needs `state.py`, which comes two phases later (M3). The template step (M8) would make the Phase 1 exit test fail against the grammar.
