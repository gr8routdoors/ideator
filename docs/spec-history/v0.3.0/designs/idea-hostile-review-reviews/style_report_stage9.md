# Stage 9: Style review

Reviewer: Style Goldfish (EGM), Mode: REVIEW, stage 9. Target: `docs/designs/idea-hostile-review.md`, whole document (lines 1–819), with attention to the Detailed Implementation Plan (l. 671–811) and the passages rewritten after stage 7. Standards: the house style of `idea-import.md`; `implementation-readiness-standard.md` (zero-decision rule) for the plan.

Counts: 0 Blocker, 9 Major, 27 Minor.

## Stage 7 issues: status

| Stage 7 issue | Status |
|---|---|
| M1 reopen vs re-add (Overview) | Resolved (l. 22) |
| M2 one verb for the gate | Resolved (l. 16, 170, 378) |
| M3 "fixed" meaning "does not change" | Resolved (l. 48, 615) |
| M4 bare "target" for the target idea | Mostly resolved; one left (m5 below) |
| M5 three senses of "reviewer" | Terms resolved (l. 49–50); bare "reviewer" for the hostile reviewer remains in several places (m6) |
| M6 Goals claim about repeats | Rewritten, still overclaims (Major 8) |
| M7 item 9 last sentence | Resolved, but see Major 3 (the new wording conflicts with "Fixing a Flaw") |
| M8 fix kind (b) and "as cited" | Resolved (l. 350, 150) |
| M9 refusal names closings a contradiction lacks | Resolved for one Flaw and for `resolve`; the mixed-type text is elided (m10) |
| m1, m2, m3, m4, m8, m9, m10, m12, m13, m14, m15, m16, m17 | Resolved |
| m5 "the lead" undefined | Not resolved (m1) |
| m6 "closed" for Flaws | Not resolved, and now wider (m2) |
| m7 "never moved" | Not resolved (m3) |
| m11 "the two never meet in one place" | Not resolved (m4) |
| Unnumbered: "simply ignored", "a reviewer's voice … every gate treats alike", OQ4 "needs deep reasoning" | Not resolved (m7) |

## Blocker

None.

## Major

**Major 1. CUJ 14 step 5 resolves IDEA-014 while CUJ 15's re-added FL-8 is open.**
Location: CUJ 14 step 5 (l. 153); CUJ 15 step 2 (l. 158).
Problem: step 5 says "CUJ 15 happens here", then "Priya fixes FL-5 and FL-7, and accepts FL-3 … `idea resolve` succeeds". CUJ 15 has just re-added FL-4 as FL-8, an open gap. By the Gates table (l. 376) the resolve must be refused. The counterfactual refusal in the same step ("FL-5 (error), FL-7 (gap)") also omits FL-8. A reader cannot tell whether FL-8 blocks resolving; a test written from these CUJs (Phase 2 exit test) fails one way or the other.
Fix: in step 5, "Over the next session Priya fixes FL-5, FL-7 and FL-8 (a new requirement for an extended window), and accepts FL-3 …", and make the counterfactual refusal "IDEA-014 has open Flaws: FL-5 (error), FL-7 (gap), FL-8 (gap); fix, accept or reject each first".

**Major 2. "Already confirmed" contradicts release 2's meaning of confirming, and CUJs 16 and 17.**
Location: Overview "Importing to review" (l. 18); OQ8 (l. 115); Gates, "Conclusions confirmed before the Flaw" (l. 379); Risks row 4 (l. 567); against CUJ 16 step 3 (l. 165) and CUJ 17 step 2 (l. 170).
Problem: release 2 defines confirming as an act (a `confirm` directive, a move to `CN`, or adding a conclusion; I"Terms") and has no unconfirmed state for conclusions (import OQ1). This document uses "confirmed" in two senses: "is already a conclusion" (l. 18: "a Flaw raised against one afterwards could hold back only the idea's resolving"; l. 379: "blocks no confirmation, because none is pending") and "a `confirm` directive on an existing conclusion is gated" (CUJ 16: CN-1 already exists and "confirm CN-1" is refused by FL-1; CUJ 17: "confirming CN-2"). Read with CUJ 16, a Flaw on an existing conclusion does block a later `confirm` on it; read with l. 379, it blocks nothing but resolving. The implementer must decide whether `confirm CN-n` on an imported, already-`confirmed by` conclusion is checked.
Fix: state one rule in "Gates" and use it in all four places, for example: "A Flaw raised against an existing conclusion (imported without `--for-review`, or added before the review) holds back resolving, and any later `confirm` of that conclusion; nothing else is pending for it, so in practice it holds back resolving. `idea check` warns …". Change l. 18 "could hold back only the idea's resolving" to "could in practice hold back only the idea's resolving". Add to Background (l. 39): "A `confirm` directive confirms an existing conclusion again, adding a `confirmed by` note; every conclusion is confirmed when it is added (import OQ1)."

**Major 3. Fix kind (b) is said to stand "always", but an archived target comes back on restore.**
Location: Fixing a Flaw (b) (l. 350) and "A fix stands", (b) (l. 357); grammar item 9, last sentence (l. 238); CUJ 14 step 2 (l. 150: "that fix never comes undone").
Problem: (b) accepts as a fix a target "in an idea that has been archived". l. 357 says (b) stands "always", then adds that "an archived idea's entries do not count until it is restored, when its own writes are checked again", which implies the fix is re-checked, and may fail, after a restore. Item 9 ("never stops standing") and CUJ 14 repeat "always". "Its own writes" is also ambiguous: the restored idea's writes, or the Flaw's idea's writes. The implementer must decide whether restoring an archived idea reopens contradictions fixed by its entries.
Fix: pick one. Either (i) "for (b): always, including a target in an archived idea that is later restored: the Flaw stays fixed, and `idea check` warns when a fix's target stands again", or (ii) "for (b): while the target, followed forward, does not stand; only a restore of an archived idea brings one back, and the writer re-checks the Flaws targeting a restored idea's entries on the restore." Then make item 9 and CUJ 14 step 2 match (under (ii): "A contradiction is never re-added: it can be pruned only by a fix of kind (b), …" needs restating).

**Major 4. The import matching table adds a condition that OQ8 says does not exist.**
Location: The import matching table, row 3 (l. 486); OQ8 (l. 115, "Without the flag, imports work as in release 2").
Problem: row 3 stages an option instead of a conclusion "with `--for-review`, or when the merged idea would hold an open Flaw targeting it". The second condition changes imports without the flag, which OQ8 says behave as in release 2. "It" can be read as the new conclusion or the decision's existing counterpart. OQ8, Overview and "The skill" (l. 538) do not mention the second condition.
Fix: either drop the second condition, or state it in OQ8 and "The skill": "Without the flag, a decision that a Flaw staged in the same import would target (for example, a contradiction from row 1) is staged as an option, because the merge would refuse the conclusion; every other decision is imported as in release 2." Replace "it" with "the staged conclusion".

**Major 5. Five places give five different sets of Flaws that suppress a reported problem.**
Location: Overview (l. 25: "a problem a Flaw already records"); migration table (l. 423: "an open or accepted Flaw"); quick bundles (l. 492: "every open or accepted Flaw, and every fixed contradiction"); full check (l. 493: "an open, accepted or rejected Flaw"); "Hostile review" standard (l. 530: "a Flaw the idea holds or one under 'Rejected Flaws'").
Problem: whether a fixed non-contradiction Flaw, or a rejected Flaw, suppresses a quick-check finding is answered differently in each place. Step 14 writes the standard from these passages; the implementer has to choose.
Fix: define once in "Consistency checks and Flaws", for example: "**Recorded by a Flaw**: a problem that an open, accepted or fixed Flaw of the idea, or a rejected Flaw in History, states. Quick checks see only the open and accepted Flaws and fixed contradictions on the changed entries; the full check and the hostile review see all four." Then cite the term at l. 25, l. 423, l. 492, l. 493 and l. 530.

**Major 6. "Not yet migrated" counts every release 2 idea, but CUJ 16 counts only the one with a conflict.**
Location: Terms, "Migrated" (l. 59); CUJ 16 step 1 (l. 163); Hooks and status, session start (l. 511); `idea check` warnings (l. 504).
Problem: by Terms, every release 2 file lacks `## Flaws` and is not yet migrated, and CUJ 16 step 2 confirms the writer adds the section "to every idea". Yet CUJ 16's session-start line says "1 idea not yet migrated (IDEA-001: 1 contradiction from release 2)". Either the folder holds one idea (not stated) or the hook counts only ideas with legacy conflicts. The CUJ's line also differs in form from l. 511 ("N ideas not yet migrated; the next change migrates the folder, or run idea migrate", no parenthesis).
Fix: decide what the hook counts and write it at l. 511 with the exact format, for example: "N ideas not yet migrated (IDEA-001: 1 contradiction from release 2, …); the next change migrates the folder, or run idea migrate", listing in the parenthesis only ideas with legacy conflicts. Make CUJ 16 step 1 a literal instance (state the folder's idea count).

**Major 7. The Flaw types table requires targets that the grammar does not.**
Location: The Flaw types, column "Targets" (l. 325–328); Terms, "Targets" (l. 51); grammar item 5 (l. 224); hostile review step 5 (l. 455).
Problem: the table says `inconsistency`, `error` and `unsupported` have "One or more" targets. Item 5 says any type but a contradiction "may have no `targets` link", invariant 13 enforces only the contradiction's two, and step 5 checks only the contradiction's count. Whether the writer (and the agent in step 5) refuses an `error` with no target is left to the implementer.
Fix: either add to item 5 and invariant 13 "an `inconsistency`, `error` or `unsupported` Flaw has a `targets` link with at least one entry" (and the check to step 5), or rename the column "Usual targets" and add under the table: "Only the contradiction's count is enforced."

**Major 8. Goals: "Repeats are caught" still claims more than the rule delivers.**
Location: Goals, last bullet (l. 89); hostile review step 5 (l. 455).
Problem: a likely repeat is "the same type and a target in common". A Flaw with no targets (most gaps) never has a target in common, so a re-raised gap is always shown as new. Retyped repeats are also missed. The headline "Repeats are caught before the person sees them as new" is an absolute claim about a heuristic. Action: CALIBRATE.
Fix: "**Likely repeats are flagged.** The hostile reviewer is shown the idea's Flaws and the rejected ones and told not to raise them again; the agent marks a proposed Flaw with the same type and a target in common with one of them as a likely repeat. A repeat with no targets, or a different type, is shown as new." If targetless repeats should be caught, add a rule to step 5 (for example, same type and no targets on both: compare headlines, shown as a likely repeat).

**Major 9. Phase 2's exit test cannot pass: CUJ 14 needs Phase 3's staging.**
Location: Phase 2 exit test (l. 764); CUJ 14 step 3 (l. 151); step 10 (l. 770).
Problem: CUJ 14 step 3 stages an import carrying a `flaw FL-2 → fixed by I-new1` change, and the merge writes the approver into it. Staged `flaw` changes and the approver at merge are built in step 10 (Phase 3). The exit test "CUJs 14–16 pass as tests" therefore fails at the end of Phase 2, breaking the "stable, testable checkpoint" rule.
Fix: "**Exit test:** CUJ 14 steps 1, 2, 4 and 5, and CUJs 15 and 16, pass as tests on fixture ideas …; CUJ 14 step 3 joins the Phase 3 exit test." Then Phase 3's exit test: "CUJs 13, 14 (step 3) and 17 …".

## Minor

**m1. "The lead" is still undefined** (stage 7 m5). Location: l. 106, 118, 675, 692, 696, 698, 747. Fix: at l. 106, "the lead (the agent drafting this design and leading the build)", or name the role in the header.

**m2. "Closed" for Flaws, and now for ideas, is not defined** (stage 7 m6). Location: l. 16, 82, 85, 383 ("closings"); hostile review step 1 (l. 451, "A closed idea is restored first"). A closed risk leaves the file; an accepted Flaw stays; ideas are resolved or archived, not closed. Fix: add to Terms "**Closing** a Flaw: fixing, accepting or rejecting it; unlike closing a risk, accepting keeps it in the file." At l. 451 write "A resolved or archived idea".

**m3. "They are never moved" collides with Flaws moving into and out of `### Fixed`** (stage 7 m7). Location: item 1 (l. 216), against item 6 (l. 229), item 8 (l. 237), CUJ 14 step 1. Fix: "no `move` changes their kind, and they are never merged as entries or set aside."

**m4. "The two never meet in one place" is false** (stage 7 m11). Location: l. 315. CUJ 17 resolves F-3 with `--entry FL-4`. Action: CALIBRATE. Fix: "the prefixes differ, so `F-3` and `FL-3` are not confused."

**m5. One bare "target" for the target idea remains.** Location: l. 491, "release 2's rule that a change to the target uncovers every staging file". Fix: "a change to the target idea". In the same bullet, "its record needs no check" is ambiguous (check record, or the staging file's record): write "the staging file needs no check".

**m6. Bare "reviewer" still means the hostile reviewer in places where Terms defines "Reviewer" as a Flaw's provenance name.** Location: l. 317 ("when the reviewer gave one"), l. 452, 455 ("The reviewer's lines"), 465, 466, 474, 574 ("the reviewer's prompt"); and l. 43, where it means the check reviewer. Fix: write "hostile reviewer" or "check reviewer" in each; l. 317: "when the Flaw's reviewer gave one".

**m7. Unresolved stage 7 wording.** l. 73 "simply ignored": drop "simply". l. 76 "What it lacks is a reviewer's voice … which every gate treats alike": rewrite as "What it lacks is a lasting record of a review: a consistency check's findings are local and uncommitted, and each one blocks every confirmation, whatever entry it concerns". OQ4 (l. 111) "needs deep reasoning": CALIBRATE to "is a larger task than a check; Phase 0 measures it".

**m8. Fix kind (a) lists "a corrected entry" and repeats itself.** Location: l. 349. No move produces a "corrected" entry (moves re-file by kind; correction is by superseding, which the next clause covers). "A new entry that `supersedes` a target" is already "a new entry of the report". Fix: "E is a new entry of the report (including one that `supersedes` a target), or the entry a move in the report produced (a demoted target)".

**m9. "A fix stands" (a) and the list after it disagree.** Location: l. 356 says "E is not a conclusion", but E is cited, and it is E *followed forward* that is re-promoted. l. 359's parenthesis ("invalidated, killed, set aside by `kills`, or a closed risk") omits re-promotion and a superseder that stops standing. Fix: l. 356 "E, followed forward, is not a conclusion"; l. 359 "When a fix of kind (a) stops standing (as defined above: for example, its entry is invalidated, killed, set aside by `kills`, closed as a risk, or re-promoted to a conclusion)".

**m10. The refusal for several Flaws of mixed types is elided.** Location: Gates, "Refusals" (l. 383): "…by open Flaws: FL-1 (contradiction), FL-2 (unsupported); …" and "with ideas elsewhere named the same way". The implementer must write the closing phrase. Fix: give the full text, for example "…by open Flaws: FL-1 (contradiction), FL-2 (unsupported); fix or reject each (contradictions cannot be accepted)"; and for `resolve` across ideas, "IDEA-014 has open Flaws: FL-5 (error); and FL-3 in IDEA-002 (contradiction), settle it there".

**m11. "Only confirming conclusions is gated" contradicts the table's `resolve` row.** Location: l. 380. Fix: "Among changes to entries, only confirming a conclusion is gated."

**m12. "The fix is then read only by the quick check" reads two ways.** Location: l. 370 ("read only" vs "only read"; "the fix" as the entry or as the `flaw` directive, which l. 490 says quick checks do not see). Fix: "The entry that fixes the Flaw is then reviewed only by the quick check that follows, as release 2 says of a confirming report's own content."

**m13. `for_review` placement and its combination with `--hostile`.** Location: l. 430–431. `review` is "last"; `for_review` is "last, before `review`", which reads two ways, and whether `--for-review` and `--hostile` can be combined is not stated. Fix: "`for_review: true`, after the release 2 keys and before `review` when both are present"; and add "`--for-review` with `--hostile` is refused (a hostile review stages no decisions)", or state that it is allowed.

**m14. The flag is named three ways.** Location: l. 115 ("`stage --new --for-review`"), l. 194 ("`stage --for-review`"), l. 431 (on `stage --new` and `stage IDEA-NNN`). Fix: in OQ8 and the Part table write "`--for-review` (on `stage --new` and `stage IDEA-NNN`)".

**m15. "In the order its link first appears in the file" is ambiguous for cross-idea pairs.** Location: Migrating, "The Flaw" (l. 398). The link may be in the other idea, or in both. Fix: "in the order of the first `contradicts` line naming the pair, reading the receiving idea's file first, then the other idea's".

**m16. "Every writing command" is an open list.** Location: l. 387 ("a report, a staging command, a merge, `prune`, … ,"). Whether `idea findings --resolve` (writes only the check record) migrates is left open. Fix: "Every command that takes the store's write lock (`store.writing()`, step 7)", and say whether check-record writes count.

**m17. Step 7 reads as recursive.** Location: l. 751: `migrate_folder` runs "as one `writing()` session of its own", and "`store.writing()` calls it before every writing command". Fix: "`store.writing()`, after taking the lock, calls `migrate_folder` and saves its result as a write of its own before yielding to the command."

**m18. Decision-gate map: OQ7 "the gate rule is step 5's".** Location: l. 683. Under the recommendation no gate rule changes: the finding is resolved by release 2's `--entry`, and the Flaw gates as every Flaw does. Fix: "OQ7: step 14 (skill wording); the alternative would add a rule to step 5." Similarly OQ5 omits step 12 (session-start line) and step 15 (README): add them.

**m19. Non-goals: "would widen gates".** Location: l. 101. For findings, import OQ23's proposal narrows gates; it widens only what a Flaw would hold back. Fix: "Import OQ23's proposal would make a gate wait on what a confirmation depends on; if Devon adopts it, a Flaw targeting any of those entries joins that rule (OQ9)."

**m20. OQ7 "import OQ23's rounds of findings at gates" is jargon.** Location: l. 114. Fix: "a partial answer to import OQ23 (gates that take several rounds of findings)".

**m21. Step 2 names kinds by count.** Location: l. 714 ("`state` and `reopened` allowed on two kinds each"); l. 712 ("the Fixed subsection after it": after what). Fix: "`state` on `RK` and `FL`; `reopened` on `Q` and `FL`"; "(`FL` after `RK`, with `### Fixed` inside `## Flaws`)".

**m22. Step 5: `others` is undefined.** Location: l. 740 ("the open contradictions of the `others` the caller passes"). Fix: "the other active ideas whose contradiction Flaws target this idea, found by `other_linking` (step 8)", and move the `other_linking` change before step 5 or reference it.

**m23. Plan heading forms differ.** Location: "#### 4." (l. 723) vs "#### Step 4b." (l. 727). Fix: "#### 4b. Tests (Modify) …".

**m24. Files outside the step list.** Location: decision gate (l. 675) creates `docs/designs/idea-hostile-review-build-notes.md`; Phase 0 creates `docs/designs/idea-hostile-review-phase0/scripts/build_bundle.py`, fixtures and a key file without paths; step 15 says "(Modify/Create)" without saying which file is created. Fix: list each path with its action (for example, "`docs/releases/v0.3.0.md` (Create)"; "`docs/designs/idea-hostile-review-phase0/fixtures/…`, `…/key.md` (Create)").

**m25. Phase 0 decision rule: "If the persona fails".** Location: l. 698. The rule passes a persona *and a model*; failing on one model and passing on the other is not covered, and `haiku`, an allowed setting, is never measured (l. 694, l. 644). Fix: "If no tested model passes with the persona, …"; and either add Haiku runs or state "`haiku` is allowed but not measured; the default is chosen from Opus and Sonnet".

**m26. Hostile review step 2 cites a bundle that does not exist yet.** Location: l. 452 ("The writer's bundle lists every document …"), before step 3 builds it. Fix: "The agent reads the documents named in the idea's `imported` provenances and `also in` notes (which the bundle will list) and asks …".

**m27. Broken link.** Location: Additional Resources (l. 656): `idea-hostile-review-reviews/consolidated_review_report.md` does not exist. Fix: link `stage_5_7_resolution.md`, or create the consolidated report before publishing.
