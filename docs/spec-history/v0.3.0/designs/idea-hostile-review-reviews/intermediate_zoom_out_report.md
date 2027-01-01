# Stage 8: Intermediate zoom-out review

*   **Target:** `docs/designs/idea-hostile-review.md` (release 3: hostile reviews and Flaws), whole file, as revised after stages 5–7 (commit `0f0f052`).
*   **Standard:** `zoom-out-standard.md`. **Persona:** Skeptical Architect, Mode: REVIEW (intermediate zoom-out).
*   **Baseline read:** the brief; my stage-5 report (`zoom_out_report.md`); `stage_5_7_resolution.md`; `idea-import.md` (Terms, Gates, the matching table, OQ7); `idea-grammar.md` (G§3–G§5, G§11); the writer's code on this branch (`plugins/idea/lib/idea/store.py`, `document.py`, `review.py`, `apply.py`).

## Verdict

The revision holds together and still serves its purpose. The release's core (a Flaw kind, a hostile review run as an import, one gate, three closings, contradictions folded in) is intact and recognisable from the brief. My three stage-5 Majors are resolved in substance:

*   **M1 (confirm gate rarely fires):** resolved by OQ8 and `--for-review`. It is the cheapest form of the fix (a header key and one refusal, on top of a matching-table row release 2 already had), and "Gates" now says plainly what a Flaw on an already-confirmed conclusion does. Not scope creep.
*   **M2 (lazy migration):** resolved. Migration is store-wide on the first write, with `idea migrate`, and the legacy-conflict gate rule, the `Conflicts migrated` Effects line and the order-dependent tests are gone. A small legacy residue remains on the read-only side (Minor 5).
*   **M3 (grammar wider than the brief):** resolved. Merging and superseding Flaws are dropped, and only contradictions may cross ideas.

Of my stage-5 Minors, 4, 6, 7, 8 and 9 are applied. Minor 5 (OQ1) is reframed rather than turned into a decided note, which is acceptable now that OQ1 states its consequence. Minor 9 is half-applied (Minor 6 below).

OQ7 (a finding kept as a Flaw stops gating unrelated confirmations) is a real decision for Devon, not creep: it follows directly from brief item 6. It does open one path round import OQ14 that the Risks table does not name (Minor 3).

There are two new Major findings and no Blocker. (1) The main CUJ chain, which Phase 2's exit test runs as a test, ends in a `resolve` that the design's own rules refuse. (2) The release's main loop is not designed: a rushed document is revised after its review and imported again. Re-importing the revised document closes no Flaw, because the matching table has no row for it.

No false compromise detected.

## Findings

### Major 1: CUJ 14 resolves IDEA-014 while CUJ 15's re-added FL-8 is still open

*   **Location:** CUJ 14 step 5; CUJ 15 steps 1–2; Phase 2 exit test ("CUJs 14–16 pass as tests on fixture ideas").
*   **Problem:** To fix comprehension M1, CUJ 15 was moved before resolving ("CUJ 15 happens here"). In CUJ 15, invalidating R-7 re-adds the pruned FL-4 as **FL-8**, an open `gap`, and the agent "tells Priya the gap is open again". CUJ 14 step 5 then has Priya fix FL-5 and FL-7, accept FL-3, and `idea resolve` succeed. Nothing closes FL-8, so by "Gates" (`resolve` is refused while "the idea has an open Flaw, with or without targets") the resolve must be refused. The sample refusal in the same step lists only "FL-5 (error), FL-7 (gap)". The release's own showcase walkthrough therefore contradicts its central gate, and the Phase 2 exit test, which runs these CUJs as tests, cannot pass as written.
*   **Fix:** In CUJ 14 step 5, have Priya also close FL-8, for example by accepting it ("the window extension is handled by ops on request") or by fixing it with a new requirement. Add FL-8 to the sample refusal. Then check the remaining numbers in CUJs 14–15 (for example "fix now D-5" in CUJ 15 step 3) against the order of the moves to `D` in CUJ 14.

### Major 2: Revising the document and re-importing it, the main loop for a rushed document, closes no Flaw

*   **Location:** Overview; CUJs 13–15; "The import matching table" (three rows changed); "The skill"; `idea-import.md` matching table, row "is such a passage, but its text has changed since…".
*   **Problem:** The release exists to review rushed documents. In practice, the usual response to a review is that the author fixes the document. Here the review is tracked in the idea, and the design does not say how the two meet again. If the author revises `scheduler.md` and the person imports the new version into IDEA-014, release 2's matching table treats each changed passage as a new claim. It stages new entries, possibly a `supersedes`, but no `flaw → fixed by`, and no rule tells the agent to propose one. So every Flaw the revision settles stays open, and the person has to find and fix each one by hand. The mechanism already exists: CUJ 14 step 3 fixes FL-2 with a staged `C-n · flaw … → fixed by I-new1` in an import. But the skill is given no rule to use it, and the matching table, which the skill follows, has no row for it. Without that row the release covers "review once and patch the idea" but not "review, revise the document, review again". The second is what the brief's problem describes.
*   **Fix:** No new mechanism is needed, only wording:
    1.  Add a matching-table row: "settles an open Flaw (a changed passage that removes a contradiction, gives the missing support, or fills the gap)": stage the new or superseding entry and a `C-n · flaw FL-n → fixed by <that entry>`, flagged as needing the person's decision.
    2.  Add a skill rule: when re-importing a document the idea was reviewed against, stage with `--for-review` again and propose the fixes the revision supports.
    3.  Add one CUJ step, or extend CUJ 14, to show a revised `scheduler.md` closing a Flaw this way.
    4.  State in the Overview that the idea, not the document, is the record of the review. The document may be revised and re-imported, but it never carries the Flaws (Non-Goals already excludes writing them back).

### Minor 1: A release 2 matching-table row that writes `contradicts` is left unchanged

*   **Location:** "The import matching table" ("changes in three rows; every other row is unchanged"); `idea-import.md` matching-table row "conflicts with an entry of a resolved idea that the target links to"; Phase 1 step 1.
*   **Problem:** That row stages "a new imported entry that `contradicts` it, an open conflict of the target". Release 3 retires `contradicts` and the writer refuses it in reports. Because the table says every other row is unchanged, the skill would stage a link the writer refuses.
*   **Fix:** Add it as a fourth changed row: the new entry and a contradiction Flaw (reviewer `import`) targeting it and the resolved idea's entry, settled later by a take-down. This is the case that justifies cross-idea contradiction targets in the first place.

### Minor 2: The branch-migration risk is overstated, and the real one is generic

*   **Location:** "Migrating release 2's contradictions", "Branches"; Risks row "Migration on two branches".
*   **Problem:** Two branches that make the same migration add identical lines at the same place. Git's three-way merge takes identical changes on both sides without a conflict, so "a later git merge … shows a conflict" is wrong for the pure-migration case. A real conflict comes only when a branch adds further Flaws. That is the ordinary concurrent-numbering problem every prefix already has in release 2, not a migration problem. The detection column ("invariant 3 on duplicate numbers") also suggests a failure mode that git mostly prevents.
*   **Fix:** Reduce the paragraph to: "identical migrations on two branches merge cleanly; Flaws added afterwards on both branches can collide in number like any entry". Keep the README advice to migrate on trunk first, since it also keeps every file's one-time diff out of feature branches. Drop or narrow the risk row.

### Minor 3: OQ7 opens a way round import OQ14 that the Risks table does not name

*   **Location:** OQ7; "Consistency checks and Flaws" ("keep it as a Flaw"); Risks.
*   **Problem:** Under OQ7, any finding that blocks every confirmation can be turned into a Flaw that blocks only its targets, which unblocks unrelated conclusions. This is what OQ7 intends. But it is also the easiest way to get past a gate Devon chose in release 2, and the Risks table names the analogous worry for "fixed" ("a cheaper close than accepting") but not this one.
*   **Fix:** Add a risk row: "findings kept as Flaws to get past import OQ14". Mitigation: the person's explicit choice; the Flaw is committed with reviewer `consistency check`; it still blocks resolving. Detection: `idea check` information lists Flaws by reviewer. No design change.

### Minor 4: The `--for-review` end state is not stated

*   **Location:** OQ8; CUJ 13 step 1; CUJ 14 step 3; "Gates".
*   **Problem:** After an import for review, every decision of the document is an option, including those no Flaw ever targets. The design shows one option being chosen (O-2) but does not say what happens to the rest. Must they each be chosen? Can the idea be resolved with the document's decisions still sitting as options? A reader cannot tell whether a reviewed document ends with its decisions recorded as conclusions.
*   **Fix:** Add one sentence under OQ8 or "Importing to review". The skill offers, once the review's Flaws are closed, to choose the remaining recorded decisions in one report (one full check). Resolving with unchosen options is allowed, as for any idea.

### Minor 5: A legacy residue remains on the read-only side

*   **Location:** "Migrating release 2's contradictions", "When" (read-only commands "count its legacy conflicts as open contradictions"); "Hooks and status" (`migrated` per idea, legacy conflicts in `open_flaws`, the `counts.json` fallback); Changes to `idea check` (per-conflict legacy warnings); NFR (a 50 ms check on every write).
*   **Problem:** With store-wide migration, an unmigrated folder exists only between an upgrade (or a pull from a release 2 branch) and the next write. The read-only path still computes and reports legacy conflicts in four places. This is small, but it keeps release 2's conflict computation as live code serving status and hooks, not only the migration.
*   **Fix:** Have read-only commands say only "N ideas not yet migrated; the next change migrates the folder, or run `idea migrate`", and keep `idea check`'s warning. Drop the per-idea `migrated` field, the legacy share of `open_flaws` and the `counts.json` fallback. `legacy_conflicts` then serves the migration alone.

### Minor 6: The plan has moved from line numbers to method signatures

*   **Location:** Detailed Implementation Plan, step 3 (`open_flaws(load, others)`, `fix_stands(fl, load)`, `flaws_targeting(ident, load, others)`, …), step 7 (`migrate_folder(store)`), step 11 (`build_hostile_bundle(store, import_id, target)`).
*   **Problem:** Line numbers were dropped as recommended, but new internal signatures were added. They will drift in the same way before a build that waits on release 2's merge and Devon's decisions.
*   **Fix:** Name responsibilities ("an `Idea` query for the open Flaws targeting an entry, across ideas") and leave the signatures to the build notes.

### Minor 7: Dangling link to a consolidated report

*   **Location:** Additional Resources ("starting with `consolidated_review_report.md`").
*   **Problem:** No such file exists in `idea-hostile-review-reviews/`. The resolution file is `stage_5_7_resolution.md`.
*   **Fix:** Link `stage_5_7_resolution.md`, or create the consolidated report when stage 9 closes.

## Reuse check

The spec's new pieces reuse existing code paths: `store.writing()` and its lock for migration, `other_linking` for cross-idea targets, `prunable` and `_quick_parts` in both `review.py` and `staging.py`, and `document.Idea.open_conflicts`, renamed for migration. I found nothing in the codebase that already does what the spec builds new (the hostile bundle, the `--for-review` refusal, Flaw state).

## False compromise check

No false compromise detected. `--for-review` is a full fix of stage-5 M1, not a hedge, and the remaining case (a Flaw on an already-confirmed conclusion) is stated openly in "Gates" and the Risks table.
