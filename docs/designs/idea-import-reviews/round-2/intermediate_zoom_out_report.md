# Stage 8: intermediate zoom-out review of idea-import.md (decd28d)

*   **Reviewer:** Skeptical Architect (zoom-out goldfish), Mode: REVIEW, stage 8 intermediate zoom-out
*   **Standard:** `.claude/skills/egm/resources/document_standards/zoom-out-standard.md`
*   **Target:** `docs/designs/idea-import.md`, whole file, commit decd28d
*   **Also read:** `round-2/stage_5_7_resolution.md`, `round-2/zoom_out_report.md` (stage 5), `idea-import-brief.md`, `plugins/idea/lib/idea/hooks.py`, `tests/test_hooks.py`, `tests/` (for the compatibility claims)
*   **Not re-argued:** OQ1–OQ8. The brief (line 33) makes the full check before confirming a conclusion and before resolving Devon's decision, so its cost is not questioned here. Only how the design carries it out is.

## Context sufficiency (§0)

Passes. The Overview, "Background: release 1 in brief", Terms and The Problem let a new reader see the objective (bring sources into ideas through a reviewed staging step) and the second objective (no unrecorded contradiction, and no idea with an open conflict passed off as settled).

## Overall verdict

The revision did not grow the scope. Most of what it added specifies behaviour the stage 5–7 reviews found implicit: the hooks, the gates table, missing records and lost checks. Two changes make the design simpler:

*   Placeholders as item IDs remove renumbering, stale finding IDs and the byte-comparison problem in one move.
*   The single "Gates" table replaces seven drifting restatements.

The import half is now about as small as the problem allows.

The consistency half is where the remaining weight is. It now has seven per-file artefacts (`checked.md`, `check.json`, `running.md`, `bundle-N.md`, `findings.json`, `counts.json`, `sources/`) and these mechanisms:

*   baselines;
*   lost checks;
*   `--restart` with session ownership;
*   `--incomplete`;
*   carry-over at merge;
*   finding migration;
*   the 60% and 400-line switches.

Most of these earn their place. Two of the reviser's own decisions do not hold up:

*   The check record of a staging file ignores changes to its target. This makes "One check per import" unsound and contradicts CUJ 8.
*   Requiring `--entry` on every resolution pushes every dismissed finding into the shared idea as a permanent insight.

A third Major concerns `--session`, which is a sound switch, but whose boundary is described in three places that disagree. A few mechanisms can be removed outright (`--restart` and session ownership, moving findings at merge).

**Counts:** 0 Blocker, 3 Major, 7 Minor, 3 Nit.

## The reviser's decisions, judged

| Decision | Verdict |
|---|---|
| `--session ID` turns the record on; the hook adds it | Sound as a switch: it keeps release 1's tests unchanged at the cost of one flag the hook already controls. Its boundary is under-specified (Major 3). Its second role, owning a running check, exists only for `--restart`, which is redundant (Minor 1). |
| Baselines for a missing record and for a pulled change | Sound and simple: no re-checking of history, and the full-check gate backstops it. One hole: a pull can swallow a local uncovered change (Minor 4). |
| A baseline is not a full check | Sound: the brief's full check before confirming then covers release 1 content too. |
| The writer enforces "last finished check was full" | Sound: it costs one `kind` field and makes the brief's rule deterministic. A quick check promoted to a full bundle by the 60% rule must then run the full checklist, which the design does not say (Minor 5). |
| Above 400 lines, the bundle names the source copy | Sound and simple. |
| `findings --resolve` requires `--entry` | Unsound as a universal rule (Major 2). |
| CUJ 6 stages two conclusions | Fine. |
| Alternatives G and H | Fine. They record real trade-offs. |

## Findings

### Major 1: A staging file's check never sees changes to its target, so "One check per import" can mark unchecked content as checked, and CUJ 8 contradicts the uncovered-change rule

*   **Scope:** "What the writer keeps" (line 541); "One check per import" (lines 590–597); `merge` step 4 (around line 459); CUJ 8 steps 2–4 (lines 213–215); the Gates table merge row (line 523).
*   **Discrepancy:** A staging file's uncovered change is a difference between `checked.md`, a copy of the staging file, and the staging file. The header and the numbers in Effects are left out of the comparison. A change to the target is therefore never an uncovered change for the staging record. Three things follow:
    1.  **The CUJ is inconsistent with the rule.** In CUJ 8 the merge refuses, refreshes the staging file and "returns … a review bundle for the refreshed file", and the agent "starts the check" and waits for it. The refresh changes only the header and Effects, both excluded, so there is nothing uncovered and no check to return. Either the CUJ is wrong or the rule is.
    2.  **Carry-over is unsound.** Suppose another session adds an entry to the target, and that entry's own check finishes before the merge. Then the carry-over conditions hold: the staging check covered the staging file's final state, and the target has no uncovered change and no running check. The merge sets the target's `checked.md` to the merged result, although no check ever read the staged entries together with the new target entry. A contradiction between them is invisible to layer 2. Only the next full check finds it.
    3.  **The full check can be outrun.** For a merge that confirms a conclusion, the full check reads "the target as it would read after the merge". If the target then changes in a way that shifts only numbers, the merge goes ahead on a full check of a target that no longer exists.
*   **Fix:** Make the staging record cover the pair (staging file, target digest). Record the target's digest in `check.json` when a staging check starts. Treat a different target digest as an uncovered change of the staging file, with the target entries that changed added to the bundle's part 1 as `CHANGED`. This one rule makes CUJ 8 correct as written, makes carry-over sound without a new condition, and makes the merge's full-check gate apply to the target the merge will actually write. It also removes the need for the second carry-over condition's subtle reading.

### Major 2: Requiring `--entry` on every resolution writes every dismissed finding into the shared idea as a permanent insight that sits in every future bundle

*   **Scope:** `findings --resolve` (line 574); "What the agent does with findings" (around lines 612–617); bundle part 3 ("Insights that record a person's decision … are always in the core", around line 583); CUJ 11 step 5; resolution file, "Decisions beyond the editor's instructions" (fifth bullet).
*   **Discrepancy:** The reviewer reports four kinds of finding: an unrecorded contradiction, a contradicted insight, an entry its source does not back, and an entry a reader could not follow. Only a contradiction that the person accepts naturally becomes an entry: a `narrows` insight or a `contradicts` link. For the others, a dismissal has no honest entry to name:
    *   For a false positive ("I-new1 says more than its passage" when it does not, or "a reader could not follow R-4" when they can), the design forces a `stated` insight such as "Devon: R-4 is readable" into the idea.
    *   Entries are never deleted (G§10). Such insights count against the size budget. Because they are live insights, part 3 puts them in every future quick bundle.

    Over a long-lived idea, review bookkeeping accumulates in the very file whose third assurance is "a reader without background can follow it". The two other properties of `--entry` are already met another way:
    *   The resolution is recorded: `--how` already records it locally.
    *   Re-raising is suppressed only for findings that a live insight settles, which is the contradiction case anyway.
*   **Fix:** Make `--entry` required only when the finding was settled by a change: a follow-up entry, or an insight that records an accepted contradiction. Allow `--how` alone for a dismissed false positive. To stop a dismissed finding being raised again in this checkout, list the dismissed findings on the bundle's entries in the bundle itself (from `findings.json`, which is local). Accept that a teammate's checkout may raise it once more, which is what "findings are local" (Alternative H) already accepts.

### Major 3: The `--session` boundary is described three ways, and the readings disagree on whether the agent can resolve a release 1 idea without a full check

*   **Scope:** Goals (line 116); Gates (line 531); "What the writer keeps" (line 537); "The commands" (line 562); Phase 2, step 8 (line 1030); step 11 test "No record" (line 1051).
*   **Discrepancy:** The three descriptions are:
    *   **Line 537:** without `--session`, "release 1's tests and direct uses of the writer … behave as in release 1". The gate (line 531, step 7 `gate()`) is keyed on whether a record *exists*, not on `--session`. So a person running `idea resolve` directly on a file that an agent session already gave a record is gated, contrary to line 537. Whether `write_counts` and the uncovered-change bookkeeping run without `--session` ("after every write", step 8) is also unclear.
    *   **Step 8:** "calls `bring_up_to_date` before writing and `prepare` after, except for `resolve`, `archive` and `discard`". This sentence can be read with the exception covering both calls or only `prepare`. Line 562 lists the same exceptions for preparing checks only.
    *   **Two readings for the agent's first `resolve` on a release 1 idea with no record:**
        *   If `resolve` skips `bring_up_to_date`, there is no record, and "a file with no check record is not gated" (line 531). The idea resolves with no full check. This defeats the reviser's own stated aim that "release 1 content is examined before the first confirmation".
        *   If `resolve` calls it, a baseline is created, and the gate demands a full check.

    The design's most important gate thus depends on an ambiguous clause.
*   **Fix:** State the boundary once, in "What the writer keeps":
    *   gates apply whenever a record exists, whatever the flags;
    *   with `--session`, every writing command, `resolve` included, first brings the record up to date (so a missing record becomes a baseline and `resolve` then needs a full check), and every writing command except `resolve`, `archive` and `discard` then prepares a check;
    *   without `--session`, the writer creates no record and prepares nothing, but still updates an existing record's `counts.json`.

    Change line 537's "behave as in release 1" to "on files with no record". Add a step 11 test that the first `resolve` with `--session` on a release 1 idea is refused for want of a full check.

### Minor 1: `--restart` and session ownership of a running check duplicate `--incomplete` and the 30-minute rule

*   **Scope:** "A running check that was lost" (line 556); `review-bundle --restart` (line 572); `check.json`'s session field; NFR Concurrency; Risks (line 798); step 11 "Lost checks".
*   **Discrepancy:** A check that failed in the current session can already be ended with `findings --record N --incomplete REASON`, after which the next write or `review-bundle` prepares a new one. A check abandoned by a dead session is lost after 30 minutes. `--restart` adds a third way to end a check. The only reason `check.json` records the starting session is to restrict `--restart`, and that restriction then needs its own rule and test. This is also the only use of `--session`'s value beyond being a switch.
*   **Fix:** Drop `--restart`. A session ends its own failed check with `--incomplete`; another session waits for the 30-minute rule. `check.json` then needs no session, and `--session` can be a plain switch (or keep the ID only for diagnostics).

### Minor 2: Moving a staging file's findings into the target's `findings.json` at merge serves no reader

*   **Scope:** line 577 ("At merge, the staging file's findings are moved into the target's `findings.json`, with placeholders replaced by numbers"); `merge` step 7; `carry_over` in step 7 of the plan; the step 15 test "resolved findings move into the target's record".
*   **Discrepancy:** The merge gate guarantees that no staging finding is open at merge. Every resolved one names an entry (Major 2) or an item that was dropped. What was decided is in the idea, which the design itself says is what matters (Alternative H). Moving local, resolved bookkeeping into another local file, with placeholder rewriting, is YAGNI.
*   **Fix:** Delete the staging file's findings with its check record, as for everything else under `.review/IMPORT-NNN/`.

### Minor 3: `counts.json` goes stale after a pull or a branch switch, so the prompt notice and session start can disagree on open conflicts

*   **Scope:** `counts.json` (line 545); "The hooks" (lines 753–761); step 10.
*   **Discrepancy:** Session start computes open conflicts from the parsed ideas. The prompt notice reads them from `counts.json`, which only the writer updates. After `git pull` brings a conflict in or settles one, the notice shows the old count on every message until the next write to that idea. Session start, meanwhile, shows the new one.
*   **Fix:** Let session start, which already parses every idea, rewrite each idea's `counts.json` conflict count. Alternatively, store the idea's digest in `counts.json` and have the prompt hook omit the conflict count when the digest no longer matches.

### Minor 4: A pulled-change baseline can swallow a local change that no check covered

*   **Scope:** "When the record is missing or behind", second bullet (around line 151); step 11 "Pulled change".
*   **Discrepancy:** Suppose a person records a change and commits it before its check finishes, or with an open uncovered change, and then pulls. The file now matches `HEAD` and differs from the stored digest, so the writer makes it the baseline. The local unchecked change is now counted as checked. The full-check gate still catches it before a confirmation, so this is not a hole in the gates, but it silently skips layer 2 for that change.
*   **Fix:** Make a pulled change a baseline only when the record had no uncovered change and no running check. Otherwise treat it like an adopted change, uncovered until the next check.

### Minor 5: A quick check promoted to a full bundle by the 60% rule counts as a full check, but nothing says it runs the full checklist

*   **Scope:** "Bundle size" (line 586); "The reviewer" (around line 601, the instruction to follow "Quick consistency check" or "For the reviewer"); Gates ("last finished check was … full"); CUJ 6 step 5.
*   **Discrepancy:** With `"kind": "full"` returned from an ordinary write, the gate later accepts that check as the full check. A reviewer that followed the "Quick consistency check" section would not have judged sources, kinds and readability for every entry. Small ideas and `new` staging files will cross 60% on most checks. CUJ 6's first check, for one, holds all thirteen entries as NEW, so the full check CUJ 6 step 5 runs separately may already have happened.
*   **Fix:** State that a check of kind `full` always uses "For the reviewer", whoever prepared it. Have the skill skip the extra full check at a gate when the last finished check is already full and nothing is uncovered. Adjust CUJ 6 step 5, or say why its step 4 check was quick.

### Minor 6: The full check before a confirmation does not cover the confirming report's own content

*   **Scope:** Gates, first bullet (line 527: "The gate looks at the file as it stands before the command's write"); confirming row of the Gates table.
*   **Discrepancy:** A report may add entries and confirm a conclusion in one write. Its new entries are then confirmed past without any check, and only the quick check that follows sees them. The open-conflict rule explicitly looks after the write; the findings rule does not. Devon's rule is to check before confirming, and this leaves a gap the size of one report.
*   **Fix:** Either state that this gap is accepted and that the following quick check covers it, or have the skill send a confirmation as its own report (confirm, move to `CN`, and settling directives only). The second needs no writer change.

### Minor 7: Prototype 2 measures the quick check but not the full check, which is now the wait at every confirmation

*   **Scope:** Phase 0, Prototype 2; Layer table row 3 ("one wait, once per confirmation"); NFR "Cost of the quick check".
*   **Discrepancy:** The design's main wait is now the full check that the writer demands before every confirmation, resolve and confirming merge. Two confirmations in a row cost two full checks, because the first confirmation is itself an uncovered change. Its time on a 300- and a 1,000-line idea is not measured anywhere, although it decides whether the gates feel acceptable. The NFR's quick-check target ("a fifth of a full check") presumes that measurement.
*   **Fix:** Add the full check's time and tokens on both ideas to Prototype 2's record, and a time target to the NFRs.

### Nit 1: The plan drops to private helper names and signatures

*   **Scope:** Phase 2, step 7 (`prepare(store, file_id, session, full=False, restart=False)` and the like); Phase 3, step 12 (`_next_import_id`, `_effects`, `_blocked`).
*   **Fix:** Name the module responsibilities and the public surface; leave the private helpers and their argument lists to the implementation.

### Nit 2: "Counts as checked" means two things

*   **Scope:** Goals (line 116); "What the writer keeps" (line 537); baseline paragraph (around line 154).
*   **Discrepancy:** The phrase means "no uncovered change" in these places. A baseline also "counts as checked", but not for a gate that needs a full check.
*   **Fix:** Say "counts as covered" for the uncovered-change sense, and keep "full check" for the gate.

### Nit 3: The blocked-item algorithm is implementation detail in an architecture section

*   **Scope:** "Mergeable" (around line 417: "it applies the staging file, removes the item a refusal names, and applies again until the rest applies").
*   **Fix:** State the contract ("Effects lists every item the merge would refuse") and move the method to step 12, where `_blocked` already describes it.

## Reuse check

No new utility duplicates existing code:

*   Staging reuses the parser, renderer, `apply_report`, the lock, digests and the pre-tool guard.
*   The `.gitignore` handling extends `writing()`.
*   The prompt hook today reads only `state.get_active` (`hooks.py:131–136`), so a small `counts.json` read keeps it in budget, as claimed.
*   Release 1's prefix test asserts a substring ending in `--default-budget 1000` (`tests/test_hooks.py:49`), so appending `--session` keeps it passing, as the Compatibility NFR says.
*   No release 1 test confirms or resolves while a `contradicts` pair stands. The only conclusion with a `contradicts` link is in `tests/test_check.py:81`, which neither confirms nor resolves.
