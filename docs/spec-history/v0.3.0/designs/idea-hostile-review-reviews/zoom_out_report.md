# Stage 5: Zoom-out review

*   **Target:** `docs/designs/idea-hostile-review.md` (release 3: hostile reviews and Flaws), whole file.
*   **Standard:** `zoom-out-standard.md`. **Persona:** Skeptical Architect, Mode: REVIEW.
*   **Baseline read:** the brief, `idea-import.md` (Terms, Gates, OQ1, OQ7, the matching table, Reviewer files), `idea-grammar.md` (G§3, G§5, G§11), `docs/roadmap.md`, and the repository state (release 2 is tagged as v0.2.0 at `0b9fead`).

## Verdict

Context passes: the objective (track a review of a rushed document in the idea grammar, with gates) is clear, and the design follows the brief's fixed decisions. The design reuses release 2's import, staging, reviewer-copy and subagent machinery rather than building new pipelines. That is the right call.

There are three Major findings and no Blocker. (1) For the release's own main workflow, the per-target confirm gate rarely applies. (2) The lazy, per-idea migration keeps a second "legacy conflict" regime alive across gates, status, staging and check. A one-shot, store-wide migration would remove that regime. (3) The Flaw grammar adds operations that the brief does not ask for (merging Flaws, superseding to retype, cross-idea targets for every type).

No false compromise detected.

## Findings

### Major 1: For imported documents the confirm gate rarely applies, because their conclusions are confirmed before the review runs

*   **Scope:** Overview; Goals ("Open Flaws gate"); CUJ 13 and CUJ 14 step 3; Gates; Changes to `idea check` (warning "a standing conclusion targeted by an open Flaw").
*   **Rationale:** The release exists to review rushed documents that are first imported as an idea (CUJ 13). Under release 2's import OQ1 and invariant 10, every imported conclusion is confirmed at merge by the approver, and conclusions have no unconfirmed state. So when the hostile review runs, the document's decisions are already `CN` entries with `confirmed by`. The Flaw condition only refuses *confirming* (a `confirm`, a move to `CN`, a new conclusion). A Flaw on an already-confirmed conclusion produces an `idea check` warning ("CN-2 stands with an open Flaw") and nothing more, apart from the resolve gate. This is the main case of the release, and The Problem names it directly: "A document whose central claim has an open comment against it is approved anyway". CUJ 14 step 3 ("Confirm CN-2", refused) hides the issue. CN-2 was imported, so it is already confirmed, and the step reads as a re-confirmation that no real person would ask for. The only gate that does real work for the target use case is `resolve`, and the document does not say so.
*   **Fix:** State plainly in Gates and the Overview that, for an imported document, a Flaw holds back the idea's resolution and any new or re-confirmed conclusion it targets, but leaves an imported conclusion in place. Rewrite CUJ 14 step 3 on a conclusion the person adds *after* the review (or on an option being chosen). Then put the real choice to Devon as a new OQ (see "Questions for Devon"). The cheapest option inside the brief is a skill rule: when the person says they are importing a document *to review it*, the import stages the document's decisions as options rather than conclusions. Release 2's matching table already stages "an option instead" when a conclusion could not be confirmed, so this needs no grammar change. The hostile review's Flaws then gate the choice of those options through the existing gate.

### Major 2: Lazy per-idea migration keeps a second "legacy conflict" regime alive everywhere; migrate the whole store in one write instead

*   **Scope:** Terms ("Migrated", "Legacy conflict"); OQ5; Gates ("Ideas not yet migrated", legacy-conflict refusal); Migrating release 2's contradictions ("When", "Which pairs"); Changes to staging files (`Conflicts migrated`); Changes to `idea check` (legacy warnings); Hooks and status (`migrated`, legacy counts in `open_flaws`, the `counts.json` fallback); Phase 0 Prototype 2 ("in both orders"); step 9 tests ("across two ideas in both orders", "an idea not yet migrated gating the other side").
*   **Rationale:** Migration happens one idea at a time, on that idea's first write. So for an unbounded period a store mixes migrated and unmigrated ideas. Every consumer must then handle both: the gate counts "a legacy conflict in another idea that is not yet migrated" as an open Flaw, `status` adds legacy conflicts to `open_flaws`, staging Effects gains a `Conflicts migrated` line, `idea check` gains legacy warnings, session start counts unmigrated ideas, and the cross-idea pair rule depends on which side is migrated first, which needs order-dependent tests and a prototype. All of this exists only because migration is lazy. The design itself says the upgrade is all-or-nothing: release 2 refuses a migrated file, and "a team upgrades together". The population is also small. Release 2 was only just tagged (v0.2.0), and `contradicts` links exist in few real files. Lazy migration buys nothing a team wants and leaves permanent code paths behind.
*   **Fix:** On any release 3 write, the writer migrates **every** unmigrated active or resolved idea in the ideas folder in that same write. It already holds the folder's lock and already writes several files for take-downs. It repeats this on any later write that finds an unmigrated file, which covers a release 2 file arriving through a branch merge. Keep `idea migrate --all` as the explicit, single-commit path. The legacy conflict then exists only between reading a release 2 file and the next write. Gates, status, staging Effects and hooks can treat "unmigrated" as "will be migrated by this write" and need no legacy branch. Delete the "legacy conflict elsewhere" gate rule and refusal, `Conflicts migrated`, the legacy part of `open_flaws`, the `counts.json` fallback, and the order-dependent tests and prototype. The cross-idea pair rule becomes order-free: the pair goes into the idea that carries the link if active, otherwise the active side, decided once with both files in hand. Keep `idea check`'s single warning for an unmigrated file, which can then only appear in a read-only command.

### Major 3: The Flaw grammar is wider than the brief asks for

*   **Scope:** Changes to the grammar item 6 (**merge** of Flaws with union of targets; **`supersedes`** of a Flaw "to correct its type"); item 5 and "The Flaw entry" (targets "in another active or resolved idea" for every type); OQ6; Decided by the lead ("a mistyped Flaw is rejected, or superseded").
*   **Rationale:** The brief asks for a Flaw with a type, a reviewer, targets, and three ways to close. The design adds:
    *   **Merging two Flaws,** with a special case for contradictions. This brings target-union rules, a precondition, and tests. Duplicates are already prevented at staging: the reviewer and the agent leave out anything the idea holds. A late duplicate can be rejected with the reason "duplicate of FL-n", which also keeps it out of later reviews.
    *   **Superseding a Flaw to retype it.** Rejecting the mistyped Flaw ("mistyped; restated as FL-m") and raising the correct one does the same job with the operations already defined, and leaves a clearer History. Superseding also brings Flaws into set-aside and following-forward rules for one rare case.
    *   **Cross-idea targets for all five types.** The hostile reviewer reads one idea, and its bundle holds only that idea, so it cannot target another idea's entries anyway. The only source of cross-idea Flaws is release 2's cross-idea contradictions and the take-down path. Allowing every type to cross ideas puts the OQ6 machinery (`other_linking` on `targets`, refusals saying "settle it there", counting a Flaw across ideas once) on all five types instead of one.
*   **Fix:** Drop **merge** and **`supersedes`** for Flaws (item 6), and tell the skill to reject with a reason instead. Restrict targets in another idea to the `contradiction` type, which carries release 2's cross-idea conflicts and the take-down precondition. All other types target entries of their own idea. OQ6 then covers contradictions only, which is exactly the parity with release 2 that OQ6 argues for. If Devon later wants cross-idea `error` or `unsupported` Flaws, the restriction can be lifted without breaking any file.

### Minor 4: Invariant 14 contradicts the *fix* operation on an accepted Flaw

*   **Scope:** Changes to the grammar item 6 ("An open or accepted Flaw moves into `### Fixed`"); Invariants, 14 ("Its latest `state` note is not `accepted` while it is under `### Fixed`").
*   **Rationale:** Fixing an accepted Flaw leaves its latest `state` note as `accepted`, which invariant 14 then fails.
*   **Fix:** Either have *fix* refuse an accepted Flaw (the person sends `→ open` first, in the same report), or drop the `state` clause from invariant 14 for Fixed Flaws. The first option is simpler.

### Minor 5: OQ1 is already answered by the brief

*   **Scope:** Open Questions, OQ1; Risks row 2.
*   **Rationale:** The brief's fixed decisions say "one gate and one way to close" and "an open Flaw blocks promoting a targeted entry". OQ1's alternative (contradictions alone block every confirmation) breaks the first decision, as OQ1 itself admits. Asking it as open invites Devon to reopen a fixed decision.
*   **Fix:** Turn OQ1 into a "Decided by the brief" note. It should still state plainly the one thing Devon has to know: the brief narrows import OQ7, which Devon reaffirmed, so an unrelated conclusion can now be confirmed beside an open contradiction. Keep the risk row.

### Minor 6: The built-in hostile brief is a fallback for a required dependency

*   **Scope:** OQ4; The hostile review, step by step ("Reviewer files", `persona_missing`); The idea standard (`hostile-brief.md`); Phase 0 Prototype 1 (the third arm, on the brief); step 14.
*   **Rationale:** EGM is a required dependency (brief, "Decisions already made"). Release 2's `reviewer-brief.md` exists because background checks must run and gate without stopping the person. A hostile review runs only on request, with the person present. If the persona is missing, the right response is to say so and point to the fix, not to run a weaker reviewer whose Flaws are then committed under a different reviewer name.
*   **Fix:** When the design critic persona is missing, `stage --hostile` refuses with "EGM's design critic persona not found; reinstall EGM". Drop `hostile-brief.md`, the `persona_missing` field of the hostile result, and Phase 0's brief arm. Keep the fallback only if Phase 0 shows the persona failing and a brief passing, which the decision rule already handles as a revisit with Devon.

### Minor 7: Dead rules stated as rules

*   **Scope:** Changes to `idea check` ("a fixed Flaw whose fix, in another idea, no longer stands … a guard only"); grammar item 9 ("A contradiction re-added with fewer than two standing targets is not re-added … a fix of a contradiction never stops standing in any case").
*   **Rationale:** By the document's own reasoning, neither case can occur. Each is still a rule to build, test and read.
*   **Fix:** Delete both. Keep a single sentence in "Fixing a Flaw" saying that a fix of kind (b) never stops standing.

### Minor 8: A rejected Flaw's History note drops its targets

*   **Scope:** Accepting and rejecting (History note `(was: "<type>: <headline>")`); the hostile bundle's "Rejected Flaws".
*   **Rationale:** The goal "reviews do not repeat themselves" rests on the reviewer recognising a rejected Flaw from its History note. Without targets, two different gaps or errors with similar headlines cannot be told apart, and the reviewer can only match on wording. The pruned note already records targets.
*   **Fix:** Write the rejected note as the pruned one is: `<person>: <reason> (was: "<type> of <targets>: <headline>")`.

### Minor 9: Code-level detail in the plan will go stale before the build

*   **Scope:** Detailed Implementation Plan, steps 2, 3, 5, 8 and 11 (`apply.py:459–464`, `store.py:577–579`, constant names such as `READ_ONLY_LINKS` and `LinkRule(...)` arguments).
*   **Rationale:** The plan was written against a branch that is still changing, and the build waits on release 2's merge and Devon's decisions. Line numbers and constant signatures will drift. The plan already budgets a re-check into build notes. This follows release 2's convention, so it is only a Minor finding.
*   **Fix:** Name functions and responsibilities. Drop line numbers and the arguments of internal constants, and leave the concrete references to the build notes.

## False compromise check

No false compromise detected. OQ2 (no accepted contradiction) makes one type behave differently, which is the reason OQ1 gives for rejecting its own alternative. Here, though, the difference is justified by a guarantee Devon set in release 2 (never resolve with a standing contradiction) and is stated openly as a question.

## Questions for Devon (raised by this review)

1.  **Imported decisions and the gate (Major 1).** When a person imports a document in order to review it, should its decisions be staged as options, so that the hostile review's Flaws gate the choice, or stay conclusions, confirmed at import, which only the resolve gate holds back? *Pick: options, through a skill rule for "import to review"; no grammar change.*
2.  **Migration (Major 2).** Should the first release 3 write migrate every idea in the folder at once, rather than each idea on its own first write? *Pick: yes, store-wide, with `idea migrate --all` kept.*
3.  **Cross-idea Flaws (Major 3).** Should only contradictions be allowed to target another idea's entries? *Pick: yes.*
