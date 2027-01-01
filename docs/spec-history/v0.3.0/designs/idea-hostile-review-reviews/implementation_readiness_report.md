# Implementation Readiness Review: `idea-hostile-review.md` (stage 9)

*   **Persona:** Implementation Readiness (Mode: REVIEW)
*   **Standard:** `.claude/skills/egm/resources/document_standards/implementation-readiness-standard.md`
*   **Scope:** "Changes to the grammar" (items 1–16, EBNF, Invariants), "The Flaw entry" (fixing, accepting, rejecting), "Gates", "Migrating release 2's contradictions", "Changes to staging files", "The hostile review, step by step", "Consistency checks and Flaws", "Hooks and status", and the Detailed Implementation Plan (Decision gate, Phases 0–5, steps 1–15, exit tests).
*   **Checked against:** `idea-grammar.md` (G§10 report steps, G§11 invariants, G§13 staging), `idea-import.md`, and the release 2 code in `plugins/idea/lib/idea/` (`apply.py`, `store.py`, `staging.py`, `stagingfile.py`, `review.py`, `document.py`, `grammar.py`, `check.py`, `hooks.py`, `status.py`), `plugins/idea/bin/idea`, `plugins/idea/templates/idea.md` and `tests/`.

## Verdict

**Not ready to build.** The design covers its ground thoroughly. Two problems stop an engineer from coding it without making design decisions:

*   how the entry in a `fixed by` directive is resolved and stored;
*   how the folder-wide migration runs inside `store.writing()`.

Beyond those two, there are eleven Majors. Some are phase-ordering problems, where steps and exit tests cannot pass in the order given. Others are rules that are undefined or contradict each other: pruned and re-added Flaws, deterministic migration numbering, and links to and from Flaws. The rest are files the plan leaves out: the idea template, `tests/perf.py`, and several test files.

Counts: 2 Blockers, 11 Majors, 18 Minors.

---

## Blockers

### B1. Which entry a `fixed by` directive names, how it is resolved, and what is stored, is undefined, and the spec contradicts G§10

*   **Location:** "Fixing a Flaw" (kinds (a) and (b)); "Changes to the grammar" item 6 (*fix*); CUJ 14 step 2; CUJ 16 step 3; Phase 2 step 5, first bullet.
*   **Problem:** G§10 step 4 says: "Every identifier in the report means the entry as it stood when the report began…; the writer follows it through moves made earlier in the same report." CUJ 14 step 2 sends `move I-9 → D` and then `flaw FL-1 → fixed by I-9`. Under G§10, `I-9` in the second directive resolves to the new `D-n`. Kind (b) requires E to be "one of the Flaw's targets, *as cited* in its `targets` link". `D-n` is not `I-9`, so the writer refuses the fix CUJ 14 shows. The writer cannot simply skip following forward for `flaw` directives either. Kind (a) allows "the entry a move in the report produced (a demoted or corrected entry)", and a report can name that entry only through the moved entry's old identifier, because a move gets no placeholder. So the same text, `fixed by I-3` after `move I-3 → A`, must be followed forward for (a) and must not be for (b). The spec gives no rule for this. Three things are left undecided:
    1.  How the writer resolves E: as written, followed forward through this report's moves, or both, and in which order the kinds are tried.
    2.  What the `*fixed by:*` note stores: E as written (CUJ 14 stores `I-9`) or E followed forward (`A-5` for a demotion).
    3.  How a later write tells the kinds apart. "A fix stands" depends on the kind, and the (a) clause "when E is the entry a move of a target produced… E is not a conclusion" must be recomputed on every report from the stored note alone.

    These choices decide the on-disk format of `fixed by` notes and the outcome of every reopen check. An implementer would have to invent them.
*   **Recommended fix:** State the rule in "Fixing a Flaw" and G§10:
    *   E in a `flaw … → fixed by E` directive is resolved like every report identifier (followed through this report's earlier moves), giving E′.
    *   (b) holds when E as written is a cited target and E′ does not stand.
    *   (a) holds when E′ is a new entry of the report, or the result of a move in the report, and stands.
    *   The note stores E as written for (b) and E′ for (a). Alternatively, add a kind marker to the note, for example `*fixed by:* <date> · <E> (target taken down) · …`.
    *   Give the persisted test the writer uses later: "kind (b) if the note's entry is a cited target; otherwise (a); for (a), E is a moved target if some target, followed forward through History, passes through E."

    Add tests for each case to step 9.

### B2. Migration inside `store.writing()` is unspecified at exactly the points where a naive build deadlocks or bricks the folder

*   **Location:** "Migrating release 2's contradictions", "When"; Phase 2 step 7 ("`migrate_folder(store)`… under the lock, as one `writing()` session of its own. `store.writing()` calls it before every writing command"); NFR Concurrency.
*   **Problem:**
    1.  **Lock re-entry.** `writing()` takes `fcntl.flock` on `.lock`. If it calls something that opens its own `writing()` session, a second `open()` and `flock(LOCK_EX)` on the same file in the same process blocks forever: flock conflicts between separate open file descriptions. The plan's wording ("as one `writing()` session of its own", "`store.writing()` calls it") describes exactly that.
    2.  **Outside changes.** `Session.load` refuses a file whose digest differs from the recorded one ("changed outside the writer"). The spec's own example, "after a `git pull` from a branch still on release 2", produces such files. The spec does not say whether migration checks digests:
        *   If it checks them, every writing command is refused, including `idea adopt`, which itself goes through `writing()`. The folder can then never be repaired.
        *   If it skips them, migration silently adopts outside edits and records new digests, which erases release 2's outside-change signal.
    3.  **Invalid files.** An idea file that fails to parse (`Reader.load` returns `None`) cannot be rewritten. The spec does not say whether migration skips it, refuses every write, or reports it.
    4.  **Sequencing with the command's session.** The spec does not say when migration writes `index.yml` and the digests (`digests.record` runs only at the end of `writing()`). If the command uses the same `Session`, its `s.load` of a file the migration just wrote may see a digest mismatch.
    5.  **The `migrated` field.** The spec does not say how it reaches each command's result (commands build their own `out` dicts after the `with` block), or whether a *refused* command's JSON carries it. The spec relies on the latter: "a refusal always names Flaws that are in the files", and the agent must tell the person.
    6.  **Which commands migrate.** `findings --resolve` and `review-bundle` use `review.locked()`, not `writing()`, so under step 7 they never migrate. The spec says "every writing command".
*   **Recommended fix:** Specify `migrate_folder` as a function that runs *inside* `writing()` after the lock is taken, with its own `Session`, and that writes the index and digests before yielding the command's fresh `Session`. Then decide the rest and state it:
    *   whether migration bypasses the outside-change check (recommended: migrate only files whose digests match, leave changed files not yet migrated, and let `adopt` work, with `adopt` migrating the adopted file);
    *   what happens to files that cannot be parsed (recommended: skip them, list them under `migration_skipped` in the result);
    *   that `Refused` JSON gains `migrated` when the migration ran;
    *   the full list of commands that migrate.

    Add tests to step 9: outside-changed file, invalid file, adopt after upgrade, a refused command's JSON.

---

## Majors

### M1. Pruned Flaws: the fix kind cannot be recovered, a fix taken down from another idea is never re-added, and a re-added Flaw has no reviewer

*   **Location:** Grammar items 6 (*prune*), 8 and 9; invariant 14; "Changes to `idea check`" (warning "a pruned Flaw whose fix no longer stands and that has not been re-added"); Phase 2 step 5, third bullet.
*   **Problem:**
    *   **The kind is lost.** A pruned row stores only `FL-n → <fix followed forward>`. For a kind (b) fix (CUJ 14's FL-1, fixed by `I-9`), the row's *New* is a `D-n`, which never "stands". Item 9 re-adds when "its fix stood before a report and does not after". The writer cannot tell from the row whether the fix was (b) and "always stands", or (a). An implementation that applies (a)'s test re-adds nothing for (b) only by luck: the fix never "stood before". An implementation that recomputes from the note's targets cannot tell a (b) take-down from an (a) demotion that was later invalidated.
    *   **Fixes taken down from another idea.** Item 9 is transition-only ("stood before … and does not after"). Release 2's re-add for questions also fires when the answer was *taken down from another idea* (`apply.py` step 6: `was or taken`). Without that clause, a pruned Flaw in a resolved idea whose fix is taken down is never re-added: at the idea's next report the fix already did not stand "before". `idea check` then warns forever. Invariant 14's "reopens at the idea's next report once it is restored" covers only Flaws that were not pruned.
    *   **No reviewer for a re-added Flaw.** A re-added Flaw has `derived` provenance, so when it is fixed and pruned again, the pruned note's `<reviewer>` has no source. The body text "Raised by X" is prose, not data.
    *   **The question loop reads Flaw rows.** Release 2's step 6 loop treats *every* `pruned` row as a question. Unless it is restricted to `Q` rows, a pruned Flaw whose (a) fix stops standing is re-added as a *question* whose headline is the History note.
*   **Recommended fix:**
    *   Record the kind in the pruned row's note (for example a `fix (b)` marker), or state the exact rule that derives it.
    *   Add release 2's "taken down from another idea" clause to item 9.
    *   Say where a re-added Flaw's reviewer comes from when it is pruned again (recommended: the reviewer of the Flaw it is derived from, read from that Flaw's pruned note).
    *   Have step 5 split release 2's re-add loop by the prefix of `row.old`.
    *   Add tests to step 9.

### M2. A kind (b) fix through an archived idea both "always" stands and stops standing on restore

*   **Location:** "Fixing a Flaw": "for (b): always… and an archived idea's entries do not count until it is restored, when its own writes are checked again"; item 9: "A contradiction is never re-added: its fix is always of kind (b), which never stops standing"; Gates, "Archived ideas".
*   **Problem:** (b) accepts a target "in an idea that has been archived". When that idea is restored, the target stands again. The spec says both that the fix stands "always" and that the archived idea's entries count again after restore. "Its own writes are checked again" names neither the idea nor the check. So the spec leaves three things open:
    *   whether a Flaw fixed this way reopens, and which write reopens it;
    *   whether invariant 14 then fails;
    *   whether a pruned contradiction fixed this way is re-added, which the "never re-added" claim forbids.
*   **Recommended fix:** Pick one rule.
    *   Either: a (b) fix by archiving stands while the idea is archived; on `restore` of that idea, the writer reopens every Flaw elsewhere fixed through it and re-adds any that were pruned, contradictions included.
    *   Or: `restore` does not undo such fixes.

    Then correct item 9's "never re-added" sentence, and add a test.

### M3. Phase 1 step 2 contradicts step 3 and the Phase 1 exit test on `contradicts`

*   **Location:** Phase 1 step 2 ("The links reports may write drop `contradicts`"); step 3 ("A `contradicts` link is still accepted in this phase (refused in step 5)"); Phase 1 exit test ("release 2's tests are unchanged"); Phase 2 step 5 second bullet.
*   **Problem:** `report.py` refuses any link not in `grammar.REPORT_LINKS` at *parse* time (lines 200 and 356). Dropping `contradicts` from `REPORT_LINKS` in step 2 makes every release 2 test that writes `contradicts` fail in Phase 1. It also produces the parser's generic message, not item 5's hint, which step 5 places in `apply.py`.
*   **Recommended fix:** Move the `REPORT_LINKS` change to Phase 2 step 5. Name where the refusal is raised (recommended: `report.py`, with item 5's exact message and hint), and say which test asserts the message.

### M4. Phase 2 cannot reach its exit test: work and test rewrites are split across Phases 2 and 3

*   **Location:** Phase 2 step 6; Phase 2 exit test; Phase 3 steps 10–12.
*   **Problem:**
    *   **Step 6 needs Phase 3 code.** Step 6 is titled "Release 2 tests that change" and lists only test files. Yet it says "Callers of `open_conflicts` move to `legacy_conflicts` or `open_flaws`, and the alias is removed." Those callers are in `staging.py` (Effects, merge), `review.py` (`write_counts`), `status.py`, `hooks.py` (via status) and `store.py` (`check`). Their behaviour changes only in Phase 3 (steps 10–12). Removing the alias in Phase 2 breaks them. Keeping them on `legacy_conflicts` in Phase 2 leaves status, counts and Effects reporting `contradicts` pairs in migrated ideas, where the links "have no effect".
    *   **Step 6 rewrites Phase 3 behaviour.** Step 6 lists `test_hooks.py` and `test_status.py` for rewriting, but `open_flaws`, the hook lines and the session-start messages are built in step 12.
    *   **The exit test needs Phase 3 features.** "CUJs 14–16 pass" needs:
        *   CUJ 14 step 3: a staged `flaw … → fixed by I-new1` change, which needs step 10's staging support for `flaw` directives;
        *   CUJ 16 step 1: the session-start line "1 idea not yet migrated…", which is step 12.
*   **Recommended fix:** Either move the caller changes in `status.py`, `review.py` (`write_counts`) and `staging.py` (Effects) into Phase 2, and list them in step 7 or 8; or keep the alias until Phase 3 and move the `test_hooks.py` and `test_status.py` rewrites to step 13. Narrow the Phase 2 exit test to CUJ 14 steps 1, 2, 4 and 5, CUJ 15, and CUJ 16 steps 2 and 3, and add the rest to the Phase 3 exit test.

### M5. Migration numbering, target order and text are not deterministic

*   **Location:** "Which pairs", "The Flaw", "Branches", Risks row "Migration on two branches".
*   **Problem:**
    *   **Flaw order.** "For each pair, in the order its link first appears in the file" is undefined in two cases. A cross-idea pair can be placed in an idea whose file holds no link: the link is on the resolved side, or the pair is placed in the lower-numbered idea. And an idea's pairs can come from its own links and from other ideas' links pointing in.
    *   **Target order, headline and body.** The order of the two targets, the headline (`I-3 and CN-1 in IDEA-002 cannot both hold`?) and the body ("by the contradicts link on I-3" when both sides carry one, or the link is in another idea) are unspecified.
    *   **Who relies on it.** The spec claims two branches produce "the same `FL-1`" for the same pair, and the risk mitigation relies on that. It holds only if the output is fully determined.
*   **Recommended fix:** Define a total order:
    *   pairs sorted by (number of the idea holding the first link, line of that link, entry order); or simply pairs sorted by their two followed-forward identifiers;
    *   target order: the link-carrying side first; when both sides carry a link, the lower identifier first;
    *   the cross-idea headline written with `in IDEA-NNN`;
    *   the body for each case.

    Add golden-file tests to step 9.

### M6. New ideas would be "not yet migrated": the template and constructors are missing from the plan

*   **Location:** Phase 1 step 3 ("`parse` … records whether it is migrated; `render` writes the section when it is"); no step touches `plugins/idea/templates/idea.md`.
*   **Problem:** `open`, `fork` and `merge` of `stage --new` create ideas from `templates/idea.md` (`store._template`, `document.new_idea`). The template has no `## Flaws`. Every new idea is therefore unmigrated, and the next write (or the same command, depending on order) reports "1 idea not yet migrated" and runs a migration. `Idea(header, …)` built without a template has no defined migrated flag either.
*   **Recommended fix:** Add `plugins/idea/templates/idea.md` (Modify: `## Flaws`, `*(none yet)*`, `### Fixed`, `*(none yet)*`, between Risks and Discarded) and `document.new_idea` / `Idea.__init__` (a new idea is migrated) to a named step and phase. Phase 2 is recommended, because Phase 1 is "no change of behaviour" and new files would change golden outputs. Add a test that `open` and `fork` produce migrated files and no `migrated` result.

### M7. The test-change list is incomplete, and migration's effect on the release 2 suite is not planned

*   **Location:** Step 4b; Phase 1 exit test; step 6; step 9.
*   **Problem:**
    *   **Files the list omits.** Release 2 test files that assert `contradicts` or open-conflict behaviour but are not in step 6: `tests/test_check.py` (14 uses: `contradiction` information, `contradicted-answer` computed from links), `tests/test_document.py` (`contradicting_pairs`), `tests/test_stagingfile.py` (Effects `Open conflicts added`), and `tests/test_grammar.py`. The last parses the grammar's tables against `grammar.py`: its `KIND_WORDS` lacks Flaws, and a type-dependent cross-idea rule for `targets` does not fit `LinkRule`.
    *   **Phase 1 contradicts itself.** Step 4b modifies five release 2 test files while the exit test says "release 2's tests are unchanged".
    *   **Migration touches every fixture.** Once step 7 lands, *every* write in any test migrates every fixture idea in its folder: it adds sections and changes `updated`. That affects tests across `test_cujs.py`, `test_cli.py`, `test_store.py`, `test_index.py` and others that assert other ideas' files, headers or `index.yml`.
    *   **The helper default is undecided.** Should `tests/helpers.make_idea` build migrated files by default (recommended) or release 2 files? It decides how many tests change.
*   **Recommended fix:**
    *   Add the four files to step 6.
    *   Reword the Phase 1 exit test to "existing assertions unchanged; new tests added".
    *   Decide that `make_idea` gains `migrated=True` by default, and that release 2 files are built with `migrated=False` only in migration tests.
    *   Require the build notes to list every test changed by migration side effects.

### M8. Links on and to Flaws are undefined beyond `targets` and `supersedes`

*   **Location:** Grammar items 1 and 5; Invariants 7 and 13; Phase 1 step 2.
*   **Problem:** The spec settles only a few links. It forbids `supersedes` naming a Flaw and `targets` naming `FL`, and `kills` already cannot. It does not say:
    *   whether a Flaw may *carry* `rests on`, `supports`, `narrows`, `mitigates` or `also in`, or receive `cite`;
    *   whether other entries may link *to* a Flaw (`rests on FL-2`, `answered by FL-2` (excluded by kind), `mitigates`, `threatens FL-2`);
    *   whether `link FL-n · targets · …` is allowed on a fixed, accepted or reopened Flaw.

    Each is a grammar decision that changes `grammar.LINKS` and `NOTES`, invariant 7 and the parser.
*   **Recommended fix:** Add a row or sentence to item 5 listing exactly which links and notes a Flaw may carry and which links may name a Flaw (recommended: a Flaw carries only `targets` and its own notes; no link names a Flaw). Add the refusals and their messages, and tests in step 4b and step 9.

### M9. `counts.json` cannot feed the prompt notice the spec describes

*   **Location:** "Hooks and status" (prompt notice "· 3 open Flaws (FL-1 contradiction, FL-4 gap, FL-6 error)", at most five named); step 11 `write_counts`; step 12.
*   **Problem:** The prompt hook reads only `counts.json`, gated by digest (`hooks.prompt`), and must run in under 200 ms. The spec replaces `open_conflicts` with a count, `open_flaws`, so the identifiers and types the notice shows are not in the file. The spec also does not say what `counts.json` of a *staging* file holds now that Effects lose `conflicts` (`write_counts` reads `effects["conflicts"]` for staging files). Separately, migration rewrites every file, so every `counts.json` digest goes stale. "Reads `open_conflicts` as open Flaws until the next write" then never applies.
*   **Recommended fix:** Give the `counts.json` schema, for example `"open_flaws": 3, "flaws": [{"id": "FL-1", "type": "contradiction"}, …]`, including contradictions from other ideas named `FL-3 in IDEA-002`. Give the value for staging files. Say whether migration refreshes `counts.json` for each idea it writes when `--session` is present. Add hook tests to step 13.

### M10. Release 2 staging files that stage `contradicts` links are not handled

*   **Location:** "Changes to staging files", "Release 2 staging files"; "The import matching table".
*   **Problem:** Release 2's matching table staged a new entry carrying `*contradicts:* …`, or a `C-n · link … · contradicts · …` change. After the upgrade, `merge` builds a report from them. Step 5 refuses `contradicts` in a report, so `compute` marks the item Blocked (or the parser refuses the whole file, see M3). The spec covers only the Effects line of a release 2 staging file, not this. The person loses the recorded contradiction or must rework the import by hand, with no guidance from the skill.
*   **Recommended fix:** State the behaviour. Either the next staging command converts a staged `contradicts` link into a staged contradiction Flaw (reviewer `import`) targeting both entries, or the item is Blocked with a specific message and the skill tells the agent to `replace` it with a contradiction Flaw. Add a test in step 13.

### M11. CUJ 14 step 3, used as an exit test, breaks invariant 10

*   **Location:** CUJ 14 step 3 ("sends `move O-2 → CN`; it is accepted, as CN-1"); OQ8 ("choosing it (`move O-2 → CN`) is confirming a conclusion"); Phase 2 exit test.
*   **Problem:** Under `--for-review`, O-2 is an *imported* option. A move keeps provenance. G§11 invariant 10 (`check.py` line 171) requires every imported conclusion to carry `confirmed by`, so a bare move is refused ("promoting an imported insight needs a `confirm` in the same report"). The CUJ as written, and therefore the exit test, fails.
*   **Recommended fix:** Change CUJ 14 step 3 and OQ8 to "`move O-2 → CN` with `confirm` in the same report (invariant 10)". Have the skill section "Importing for review" say so. Include the `confirm` in the step 9 or step 13 test.

---

## Minors

1.  **`fixable` result format** (Phase 2 step 5; "Fixing a Flaw"). The shape is undefined. It could be a list of `FL-n`, or objects with the taken-down side, which is what the agent needs for `fixed by`. Also undefined: whether "takes down" here means any move to `D`, a `kills` or `supersedes` set-aside, closing a risk, or only G§5 take-downs. Give the JSON and the trigger list.
2.  **`idea migrate` CLI** (step 7). Its arguments (none? `--session`?), its output when there is nothing to migrate (`{"ok": true, "migrated": []}`?), and whether it may run on a folder with staging files are all undefined.
3.  **`state` notes on Flaws versus risks** (item 4; EBNF `note-line`; step 2). Risk `state` notes have no person for `open`, and Flaw ones do. `parse_tail` does not know the entry's kind. Say how the parser chooses the form and how `grammar.NOTES` (today one kind per note) becomes a set.
4.  **EBNF gaps.** `reviewer` has no production: add `reviewer = person ;`. `empty` should be named as G§9's `*(none yet)*` production. `rejected-note` should say whether targets are "as cited", as `pruned-flaw-note` does.
5.  **Contradiction targets.** The spec does not cover:
    *   the two targets being the same entry, or the same entry once followed forward;
    *   both targets in other ideas;
    *   a contradiction in an idea neither target belongs to.

    It also does not give the refusal message for `link FL-n · targets` on a contradiction. State the refusals.
6.  **Gate loophole across reports** (Gates, "Following forward"). A target set aside by `supersedes` in an *earlier* report is not mapped to its superseding entry, so promoting the superseding entry to `CN` later passes the gate. Either accept this and say so, or extend the rule, and test it.
7.  **`--hostile` flag combinations** (step 10). Not covered: `stage --new --hostile`, `--hostile --for-review`, `--hostile --report`, and `--hostile` without `--session`. Sources, `hostile.md` and the check record exist only with `--session` (`staging._finish` copies sources only when `session` is not `None`). State that `--hostile` requires `--session`, or where the bundle goes without one, and give the refusals.
8.  **`--critic` plumbing** (steps 11–12). `bin/idea` needs a global `--critic` argument beside `--persona`. `copy_reviewer_files` rewrites `reviewer.json` from what it copied (`if out != rj`), so a quick check without `--critic` would drop the `critic` key. Say that the key is preserved.
9.  **The hostile bundle** ("The hostile bundle"). Unspecified:
    *   what `## Documents` holds when there are none;
    *   whether a source that is given but named nowhere in the idea is listed;
    *   whether *pruned* Flaws, which are not in the idea and not rejected, are shown, since without them the reviewer will re-raise them;
    *   where `## Rejected Flaws` goes in the *full* bundle.
10. **Reviewer output that is in form but invalid as an entry** (hostile step 5). The spec does not say what the agent does with a headline that fails G§9 free-text rules (contains ` · `, ends in `*`) or with a line containing extra `|`. Say whether it is left out or repaired, because one bad entry makes `record` refuse the whole report.
11. **Staged `flaw` directives at merge** (step 10). `staging._with_approver` handles only `confirm` and `risk … accepted`. Give the replacement rule for the four `flaw` forms. The Flaw-condition refusal must carry `line=` so that `compute` can trace it to an item for `- Blocked:`. State both.
12. **`last_used` without `FL`** in release 2 staging files: say that it defaults to 0 on read and is written at the next staging command.
13. **Prune syntax in CUJ 14 step 4.** `idea prune IDEA-014 FL-1 FL-2 FL-4` does not match `bin/idea`, which requires `--entries`.
14. **"Conclusions confirmed before the Flaw"** says a Flaw on an already confirmed conclusion "blocks no confirmation", while CUJ 16 refuses `confirm CN-1` on an existing conclusion. Say that re-confirming an existing conclusion is gated.
15. **File list gaps** (steps 7, 15, Decision gate). The plan does not name:
    *   the file for the performance tests of the NFR (`tests/perf.py`, not in any step), with the migration-of-100-ideas and 50-Flaws cases;
    *   `docs/designs/idea-hostile-review-build-notes.md` (Create);
    *   which `README.md` (repository root; there is no `plugins/idea/README.md`);
    *   where Phase 0's key files live under `docs/designs/idea-hostile-review-phase0/`.
16. **Pairs between two resolved ideas** ("Which pairs"). Pairs between two resolved ideas are not migrated. If either idea is later restored, release 2 would have blocked again and release 3 will not. Say that this is accepted, or migrate such pairs into the lower-numbered idea.
17. **Step naming.** Rename "Step 4b" to "4b" to match the other step headings. Also say what "the whole suite" includes at the Phase 4 exit test.
18. **Dependence on open questions** (Decision gate). The plan follows the recommendation for each of OQ1–OQ8 and has no steps for the alternatives. Phase 0 may also change the default model and the wording of the standard's "Hostile review". The plan is ready only once those decisions are recorded. Re-run this review on the sections they touch, as the Verification Plan already says.

---

## What is ready

*   **Grammar.** The statement of the grammar change is detailed: the kinds, provenance, notes, the `flaw` directive EBNF, History operations and invariants 13–14.
*   **Gates.** The gate table, its refusal messages and their ordering against the record gates fit the existing `apply.py` and `store.py` structure. The Flaw condition sits where release 2's OQ7 check sits.
*   **Staging.** The changes (header keys, section order, Effects EBNF, numbering at merge, rejected-at-staging) fit `staging.compute` and `to_report`.
*   **Hostile review.** The agent's steps are concrete enough to write the skill section and `test_hostile.py`.
*   **Phase 0.** The decision rule is measurable and has a fallback.
