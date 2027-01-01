# Stage 7: Style review

Reviewer: Style Goldfish (EGM), Mode: REVIEW. Target: `docs/designs/idea-hostile-review.md`, lines 1–572. Standard: the house style of `docs/designs/idea-import.md`.

Counts: 0 Blocker, 9 Major, 17 Minor.

## Blocker

None.

## Major

**M1. Overview: the Flaws are said to come back "once", which contradicts the rule.**
Scope: Overview, "The grammar" bullet (l. 20). Rationale: the bullet says "Fixed Flaws can be pruned, like answered questions, and come back once if their fix is undone." Grammar item 8 (l. 211) reopens a fixed Flaw "each time"; only a *pruned* Flaw is re-added once (item 9). The same bullet lists "directives that fix, accept, reopen and reject a Flaw", but there is no reopen directive: reopening is automatic, and the directive is `→ open`, which takes back an acceptance.
Rewrite: "…and directives that fix, accept, un-accept (`→ open`) and reject a Flaw. A fixed Flaw reopens whenever its fix is undone; a pruned one is re-added once. Rejected Flaws leave the file as History rows."

**M2. "Become a conclusion", "promote to a conclusion" and "confirm" are mixed for the gate.**
Scope: Overview (l. 16), CUJ 17 step 2 (l. 158), Gates, "Following forward" (l. 345). Rationale: the gate is on *confirming* (I"Terms": a `confirm` directive, a move to `CN`, or a new conclusion). "No entry it targets can become a conclusion" (l. 16) does not cover CUJ 14 step 3, where CN-2 is already a conclusion and its `confirm` is refused. Use one verb throughout.
Rewrite l. 16: "no entry it targets can be confirmed as a conclusion, and the idea cannot be resolved." L. 158: "FL-4 still blocks confirming O-5 or I-1 as a conclusion…". L. 345: "a Flaw raised on I-3 blocks the move that confirms I-3 as CN-4".

**M3. "Fixed" is used for "does not change", in a document where Fixed is a Flaw state.**
Scope: "Decided by the lead while drafting", second bullet (l. 111); "The Flaw types" (l. 248). Rationale: "It is fixed for the Flaw's life" and "a fixed vocabulary" read as the `### Fixed` state.
Rewrite l. 111: "The type does not change during the Flaw's life; a mistyped Flaw is rejected, or superseded by a restated one." L. 248: "…the types give them a set vocabulary."

**M4. Bare "target" means the target idea in some places and a Flaw's target in others.**
Scope: Changes to staging files (l. 387, l. 390); The hostile review, step by step (l. 411, l. 421); Changes to `idea check`, "Staging files" (l. 452). Rationale: release 2's term is "target idea" (l. 37); this document adds "targets" of a Flaw. "On a Flaw of the target", "when the target is not yet migrated", "reads the target as it is" and "targets in the target idea" all make the reader work out which one is meant. The header field "Target: plugin version 0.3.0" (l. 6) adds a third sense, but it follows the house template and can stay.
Rewrite: always write "target idea" in full for the idea; keep "target(s)" for a Flaw's entries only. L. 387: "on a Flaw of the target idea"; l. 390: "when the target idea is not yet migrated"; l. 421: "reads the target idea as it is"; l. 452: "(type, provenance, and targets that are entries of the target idea or staged entries)".

**M5. "Reviewer" names three different things.**
Scope: Terms (l. 46), "Who the reviewer is", The hostile review step 4 (l. 402), Consistency checks and Flaws (l. 445), The idea standard (l. 476). Rationale: "reviewer" is (1) the name in a Flaw's `reviewed` provenance, (2) the hostile reviewer subagent, and (3) release 2's check reviewer (I"The reviewer"). "The reviewer does not raise Flaws itself. A consistency check reports findings" (l. 445) means (3) but sits beside text where it means (2). "As release 2's reviewer does not" (l. 476) needs the same care.
Rewrite: define in Terms "**Hostile reviewer**: the subagent that runs a hostile review" and "**Check reviewer**: release 2's consistency-check subagent"; keep "Reviewer (of a Flaw)" for the provenance name. L. 445: "**The check reviewer does not raise Flaws.** A consistency check reports findings; only the person turns one into a Flaw."

**M6. Goals: "Reviews do not repeat themselves" claims more than the design guarantees.**
Scope: Goals, last bullet (l. 83). Rationale: the design does not enforce this. It rests on an instruction in the standard (l. 476) and on the agent's judgment that a line "repeats" a Flaw (l. 403). Neither is a check the writer makes. Action: CALIBRATE.
Rewrite: "**Reviews are told not to repeat themselves.** The hostile reviewer is told not to propose a Flaw the idea already holds (open, accepted or fixed) or one the person rejected, and the agent leaves out a proposed Flaw it judges to repeat one."

**M7. Grammar item 9's last sentence contradicts itself.**
Scope: Changes to the grammar, item 9 (l. 212). Rationale: "A contradiction re-added with fewer than two standing targets is not re-added" says a re-added Flaw is not re-added. The parenthesis then says the case cannot arise.
Rewrite: "A contradiction is never re-added: its fix is always of kind (b), which never stops standing ("Fixing a Flaw")."

**M8. Fix kind (b) is defined on E "followed forward", which the examples do not meet.**
Scope: Fixing a Flaw (l. 265–268); CUJ 14 step 2 (l. 138). Rationale: "E followed forward is … (b) one of the Flaw's targets that no longer stands". In CUJ 14, E is I-9. Moved to `D`, I-9 followed forward is a `D-n`, which is not a target as cited. Read literally, the rule refuses the example. L. 272 has a related problem: "stands through supersession as an answer does (… and its superseder's fix stands)". A superseder has no fix, so this does not parse.
Rewrite l. 265–268: "The writer accepts E when, once the report is applied, either (a) E followed forward is a standing entry of this idea, not a Flaw…; or (b) E as cited is one of the Flaw's targets and no longer stands…". L. 272: "A fix stands while (a) its entry, followed forward, still stands, including through `supersedes` as an answer does (G§5); or (b) holds."

**M9. The refusal tells the person to accept a contradiction, which OQ2 forbids.**
Scope: Gates, "Refusals" (l. 350); CUJ 14 step 3 (l. 139). Rationale: the template "fix, accept or reject it first" is shown with FL-1 (contradiction), which cannot be accepted. CUJ 14's message also leaves out the "IDEA-014 cannot confirm CN-2:" prefix that the Gates template has, so the example and the template differ.
Rewrite: "…; fix, accept or reject it first" for other types and "…; fix or reject it first" when every Flaw named is a contradiction (with several: "fix or reject each; contradictions cannot be accepted"). CUJ 14 step 3: "IDEA-014 cannot confirm CN-2: it is targeted by an open Flaw: FL-2 (unsupported); fix, accept or reject it first".

## Minor

**m1. CUJ 13–15 numbering does not match the merge.** Scope: CUJ 13 steps 4–6, CUJ 14, CUJ 15 step 3. FL-new5 is the window gap, but after FL-new4 is dropped it would not merge as FL-3, which CUJ 14 calls the window gap. "FL-7 created and rejected" assumes the rejected item is numbered last; numbered in order, FL-new7 becomes FL-6. FL-9 in CUJ 15 skips FL-8. Rewrite: make the window gap FL-new3, state that rejected items are numbered after kept ones (or renumber), and re-add as FL-8.

**m2. CUJ 14 step 5 happens after the resolve in step 4.** Scope: l. 141. "Before resolving, the agent offers to prune" follows "Then `idea resolve` succeeds". Rewrite: move the prune into step 4, before `idea resolve`.

**m3. Overview leaves out "accept" at staging.** Scope: l. 14. "keeps, drops or rejects each proposed Flaw" does not match Goals (l. 76) or CUJ 13 (l. 131). Rewrite: "keeps, drops, accepts or rejects each proposed Flaw".

**m4. OQ7's owner is unclear.** Scope: Status (l. 4), Open Questions intro (l. 98), Decision gate (l. 577). L. 98 says OQ1–OQ6 need Devon and OQ7 "records how release 3 meets import OQ23"; l. 4 and l. 577 say OQ1–OQ7 await Devon. Rewrite l. 98: "OQ1–OQ7 need Devon; OQ7 depends on import OQ23."

**m5. "The lead" is not defined.** Scope: l. 98, l. 108, l. 577. The Author is Devon. Rewrite: name the role once ("the lead, the agent drafting this design") or write "this draft".

**m6. "Closed" is used for Flaws, and it is release 1's term for risks.** Scope: Goals (l. 79), Fixing a Flaw, "Limit" (l. 274). A closed risk leaves the file; an accepted Flaw stays. Rewrite: add to Terms "**Closing** a Flaw: fixing, accepting or rejecting it (unlike a closed risk, an accepted Flaw stays in the file)", or use "settled".

**m7. "Never moved" collides with Flaws moving between sections.** Scope: grammar item 1 (l. 193), against item 6 ("moves into `### Fixed`", l. 203). Rewrite: "Flaws are off the ladder, like risks: no `move` changes their kind."

**m8. Grammar item 6 Preconditions is one overlong paragraph, and its last sentence is garbled.** Scope: l. 209. "…a contradiction Flaw of this idea, open once the take-down's directive is reached, that targets both…" Rewrite: split into one bullet per change. Last bullet: "*Take-down from another idea*: needs a contradiction Flaw of this idea that targets both the subject and the old entry. The Flaw may be written earlier or in the same report, and must be open when the writer applies the take-down."

**m9. The merge row in item 6 packs three rules into one sentence.** Scope: l. 208. Rewrite: one sentence each for merge, `supersedes` and `kills`.

**m10. Only contradictions are said to need no reconciling report.** Scope: grammar item 13 (l. 216), against l. 444 ("A Flaw needs no reconciling report"). Rewrite l. 216: "a new Flaw of any type needs no reconciling report (it only adds)."

**m11. "The two never meet in one place" is false.** Scope: The Flaw entry, "Prefix `FL`" (l. 233). CUJ 17 resolves F-3 with `--entry FL-4`. Action: CALIBRATE. Rewrite: "the prefixes differ, so `F-3` and `FL-3` are not confused."

**m12. "Limit" paragraph: "a fix that demotes" and "are what notice".** Scope: l. 274. A fix is an entry, not an action, and "are what notice" claims more than the design ensures. Rewrite: "When the fix is a demoted entry, it stands while that entry stands, even if the entry is promoted again later; a later hostile review or full check may notice that the problem is back."

**m13. Redundant words in the definition of undoing a fix.** Scope: l. 272. "invalidated, killed or set aside by `kills`": killed and set aside by `kills` are the same. Rewrite: "invalidated, or set aside by `kills` or `supersedes` with no standing superseder".

**m14. "A side's idea that is active" is garbled.** Scope: Migrating, "When" (l. 354). Rewrite: "it has no legacy conflict of its own: release 2 counts a conflict only against an active side's idea (G§4)."

**m15. "History" is capitalized where it means a record.** Scope: l. 367. "stay in the file, as History of how…" reads as the History section. Rewrite: "as the record of how the contradiction was first recorded".

**m16. Release 2 jargon used without a gloss.** Scope: "layer 1" (l. 337), "part 2" (l. 438), "the re-entry test" (l. 518, l. 544). These terms are not in Background or Terms. Rewrite: gloss each with its I"…" citation, for example "layer 1 (I"Gates": the condition that applies with or without a record)".

**m17. Ambiguous "above that" in the bundle, and the order in step 5.** Scope: l. 412; l. 403. "each source copy under 400 lines whole…; above that, its path" Rewrite: "a source copy of fewer than 400 lines, whole, in a fence (I"The bundle"); a longer one, by its path, for the reviewer to read." In step 5, move the "already recorded" sentence before "It writes a report…", so that repeats are filtered before recording.

Other small items, without separate numbers: "simply ignored" (l. 68: drop "simply"); "What it lacks is a reviewer's voice" and "which every gate treats alike" (l. 71) are vague, so rewrite as "What it lacks is a lasting record of a review: a consistency check's findings are local and uncommitted, and each one blocks every confirmation, whatever entry it concerns"; "this is the problem the release solves" (Alt D, l. 536) claims too much, so CALIBRATE to "this is the practice the release replaces"; "needs deep reasoning" (OQ4, l. 103) is unmeasured, so CALIBRATE to "is a larger task than a check; Phase 0 measures it".
