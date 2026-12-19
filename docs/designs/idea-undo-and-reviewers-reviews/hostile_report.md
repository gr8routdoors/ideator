# Hostile review: `idea-undo-and-reviewers.md` (release 4)

Reviewer stance: `plugins/idea/standards/hostile-reviewer.md` (round 4d), applied to a design document. Settled decisions under "Open Questions" are treated as choices. Claims, plans, measurements and the lead's reasons are treated as targets. Evidence comes from the spec, its brief, `idea-grammar.md` (G§), `idea-import.md` (I), `idea-hostile-review.md` (H), `idea-hostile-review-r4/results.md` and the persona file.

**Figures checked and found correct:** 17,000 of a 34,500-token quick check (I OQ22: 34,494 to 34,652); the 25,000 target (I OQ12); about 4,300 tokens for EGM's agent (I OQ22); 55,188 tokens and 3 minutes for a full check, and 3.6 to 6.4 s for a quick check (I "Phase 5 results"); the 996-line fixture; round 4d at 19 KB (19,131 bytes) and the standard at 30 KB (30,322 bytes); the round 4d, 3b and critic figures in H OQ12's superseding note, which match `results.md`. Flaw 15 covers the $0.65 figure.

---

## 1. contradiction · critical · The core/hostile/check split cannot be made from round 4d's actual sections

**Where:** "The check reviewer", "One source".
**Quote:** "Taken from round 4d, unchanged: the opening paragraphs …, Stance …, Three rules …, and the citation rule" / "Left out of checks: the architect's three lists …, walking the phases, and the alternatives rule" / "The markers are the only change to round 4d's text".
**Why wrong:** The sections the spec puts in `core` already contain the hostile-only material it says checks leave out:
- **Three rules.** Rule 1's fourth bullet is the alternatives rule ("the idea weighs alternatives … and gives no concrete reason … `unsupported` … check every open question and every listed alternative for this"). Its fifth bullet is the Accepted-costs list in rule form ("accepts a cost as unavoidable … a `gap` naming the option").
- **Stance.** It casts the reviewer as "an architect who asks whether it solves its own problem … and the engineer who has to build it", which are the very passes checks drop.
- **Opening paragraph.** It reads "You review one idea, given as a hostile bundle (`# Hostile review of <ID>`), and report its Flaws". A check bundle is not a hostile bundle, and the check part asks for "findings, not Flaws".
- **The citation rule.** It sits inside Method pass 9, after the hostile-only passes 1 to 8. A `core` part that has to be word-for-word round 4d can only hold it if markers alternate core/hostile/core. The spec never says this, and the order of the assembled copy is left undefined.

As specified, the check reviewer either carries the alternatives rule and the architect's question, against "Left out of checks", or needs round 4d edited, against "the only change".
**Fix:** Name, for each section and each numbered pass and bullet of the persona, which part it goes in. Allow repeated markers and define the order of assembly. Or allow `core` to differ from round 4d and test `core`+`hostile` against `r4d.md` some other way. Then re-check that the hostile copy is still round 4d word for word.

## 2. error · critical · The ways forward offered for blockers cannot clear them

**Where:** CUJ 19 step 3; OQ2's reason; Blockers rule 2.
**Quote:** "take each blocker back first (kill O-5, or move its `meets` onto another requirement by restating it; answer Q-1 in IDEA-006 some other way)" / OQ2: "the blockers tell the person what to take back first, with release 1's commands".
**Why wrong:** Rule 2 blocks on "Any citation … that names an identifier in `allocated`". G§4 says "Links are only ever added, never edited or removed", and a G§5 move keeps "Provenance, body and tail … unchanged". So:
- Killing O-5 leaves `meets R-6` on the new `D` entry.
- Restating supersedes O-5, which only gains a `set aside` note and keeps its link.
- Answering Q-1 again adds a second `answered by` line, and the first one "keeps … as a record" (G§5).

Each blocker in CUJ 19 survives every remedy offered. In practice, once anything cites an imported entry, the import can never be undone. That defeats the Goal "A full undo of a merged import", and it defeats OQ2's case for refusing.
**Fix:** Either make rule 2 count only citations from standing entries (and say how History *New* and `answered by` records are treated), or admit in OQ2 and Risks that a single citation makes an undo permanently impossible. Then re-weigh OQ2's alternative.

## 3. unsupported · major · "What makes it hostile and accurate" is not what the check reviewer keeps

**Where:** "The check reviewer", first bullet.
**Quote:** "So the check reviewer takes from round 4d what makes it hostile and accurate … These are what cut round 4d's false Flaws".
**Why wrong:** `results.md` says round 4 "keeps round 3b's stance, three rules and output". Round 3b, with those rules, raised 10.7 false Flaws on the held-out draft. The later cuts came from parts the spec drops or never assigns:
- 4b: "previews and summaries the agent can explain are not Flaws", which is "Targets and what not to raise" → "Not Flaws".
- 4c: "absolute claims checked against the idea's own risks", which is pass 1, dropped.
- 4c: "reread both passages before calling a contradiction", which is pass 9's drop list and goes beyond the one citation sentence kept.

The catch gains (9.7 → 12.0) are credited to "Several reviewers in turn", "Goals against the mechanism" and "Walk the phases", all dropped. The spec also leaves unassigned the passes 3 (errors), 5 (lifecycles), 6 (escape paths), 7 (unsupported claims) and 8 (gaps), "Targets and what not to raise" (including "Already recorded", which the Goal "does not report a problem the bundle records" needs), "Choosing the type" and "Output". Phase 1 would have to decide what the reviewer sees.
**Fix:** List every section and pass as kept, adapted or dropped, with a reason. Keep pass 9 whole and "Targets and what not to raise" in `core`. State the claim as a hypothesis for Phase 0 to test, not a finding.

## 4. inconsistency · major · Three different "EGM bars", and "release 3's" is misquoted

**Where:** Overview bullet 2; settled OQ "The bar"; Goals; NFR "Check accuracy".
**Quote:** "holds it to the release 3 bar …: at least as many planted problems caught …, and no more false findings" / "as release 3 held the hostile reviewer to it".
**Why wrong:**
- H OQ12 says release 3's bar was "at least the critic's catches minus one, with fewer false Flaws".
- `results.md` used a bar "stricter than release 3's: at least as many catches … with fewer false Flaws".
- The spec uses ≥ catches and ≤ false, which matches neither and is looser on false findings than both.

Separately, the Goal says the reviewer "does not report a problem the bundle records" (never). The NFR says "no more often than EGM", which allows it.
**Fix:** State the bar as the lead's own reading, not release 3's. Give a reason for "no more" over "fewer" (for example, ties at zero on clean bundles). Make the Goal and the NFR agree on recorded problems.

## 5. gap · major · Blocker rule 2's list of citations leaves out two the grammar defines

**Where:** Blockers, rule 2.
**Quote:** "Citations are links, `answered by`, `fixed by`, `targets`, `forked to`, `invalidated by`, `set aside`, `also in` … and History *New*."
**Why wrong:** G§4 "Citations" also includes "the `from` list of a `derived` provenance" and "the identifier in a `reopened` note". Take a later entry `derived · from I-8`, or a Flaw re-added `derived` from a pruned imported Flaw. Neither blocks, so the undo withdraws I-8 under it. That is the "citation to a withdrawn entry" which OQ2 calls "a partial undo by another name". Invariant 4 still passes, because I-8 stays allocated, so step 4 does not catch it either.
**Fix:** Define rule 2's citations as G§4's list plus *Old*, and add a test with a `derived` entry.

## 6. gap · major · An undo can bypass the open-Flaw confirmation gate

**Where:** "Checks, findings and gates"; Undo step 4.
**Quote:** "The open-Flaw rule still holds through the invariants: the result is checked like any write." / "this should not happen when step 3 found nothing".
**Why wrong:** The open-Flaw rule is a G§5 precondition on *confirm*, not a G§11 invariant. Invariants 1 to 14 do not mention it, and G§4 lists "a standing conclusion targeted by an open Flaw" only as an `idea check` warning. Sequence: the merge fixes or rejects FL-3, which targets CN-1. Afterwards the person confirms CN-1. The undo then restores FL-3 as open. No blocker fires: CN-1 was not written by the merge, and a `confirmed by` note is not a citation. The result has a confirmed conclusion under an open Flaw, which no write could reach.
**Fix:** Add a blocker for a later confirmation, or a later resolve after a restore, whose gate the merge's Flaw or question changes satisfied. Or reword the claim and accept the state as a warning.

## 7. contradiction · major · The round-trip exit test contradicts the counter rule

**Where:** Phase 3 tests; "What the result looks like"; lead decision 5.
**Quote:** Phase 3: "merge then undo with nothing in between gives the before file but for the `withdrawn` rows and the date" / "`update_count`, `reports_since_progress` and `last_progress` left as they are".
**Why wrong:** By G§7, the merge's report set `update_count` to +1, `reports_since_progress` to 0 or +1, and possibly `last_progress` to today. The undo leaves these values as they are, so the file can never match the before file, and the test fails as written. The test in "Questions and Flaws the undo affects" ("apart from the rows and dates above") has the same problem.
**Fix:** List the three counters among the expected differences in both tests and in the Goal.

## 8. gap · major · The shortcut for other ideas relies on digests the record never stores

**Where:** Blockers, last paragraph; "The merge record".
**Quote:** "no other idea has changed since the merge (each other idea's file digest is in the record)".
**Why wrong:** The fields of the record are `import`, `target`, `merged`, `approved_by`, `staging`, `before_digest`, `after_digest`, `header_*`, `entries`, `history`, `allocated`, `created`/`moved`, `sources`, `undone` and `revised`. None of them holds other ideas' digests. Even with such a field, an idea opened (or forked) after the merge has no digest to compare, so its citations of imported entries would be skipped and the undo would be partial.
**Fix:** Add the field, covering archived ideas too, and treat any idea missing from it as changed.

## 9. gap · major · Phase 0 can choose a full-check persona that the reviewer files cannot hold

**Where:** "The check reviewer", last paragraph; "Reviewer files".
**Quote:** "Phase 0 measures this assembly against the whole of round 4d plus the same added part, for the full check only, and ships the one that meets the bar with fewer false findings".
**Why wrong:** `.review/reviewer/` holds one `check-reviewer.md` ("the core and check parts"), and the parts scheme defines no "whole of 4d + check" assembly. If the whole persona wins for full checks, quick and full checks need different copies. Neither `reviewer.json`, the skill's `<review.persona>`, nor the Phase 1 test provides for that.
**Fix:** Say which copy and which digest entry a full check uses in that outcome, or restrict the choice to one persona for both checks.

## 10. unsupported · major · The full-check comparison rests on almost no data

**Where:** Phase 0 steps 2 and 4; Risks row "test sets are small and near saturation".
**Why wrong:** The full bundles are release 2's two, where "every planted problem [was] caught in every run" (I "Phase 0 results"), plus "one full bundle with three planted problems" in tuning and the same in the held-out set. On the held-out set, the bar and the choice in Flaw 9 come down to one bundle with three keys and three runs. The Risks row's mitigation ("harder cases") does not cover full checks.
**Fix:** Plan enough full bundles and planted problems for catches and false findings to separate, or state the residual risk for full checks.

## 11. gap · major · The hostile reviewer's accuracy is never measured on the new agent

**Where:** Goal "Round 4d is the hostile reviewer"; NFR "Hostile review"; Phase 6.
**Quote:** "Round 4d's measured accuracy and cost … stand; the light agent should lower the cost, which Phase 5 measures."
**Why wrong:** `results.md` measured round 4d as "an Opus general-purpose subagent". Release 4 runs it through `idea:hostile-reviewer`, which has a different system prompt and tools. Phase 6 measures only "tokens and time against round 4d's measurement", so nothing tests whether the accuracy still holds. Also, this spec's Phase 5 measures nothing (it is skill, standard, guide and packaging). The measurement is in Phase 6.
**Fix:** Add a held-out rerun of round 4d through the new agent in Phase 0 or Phase 6, and correct "Phase 5".

## 12. inconsistency · major · "A revision that changes nothing writes nothing but the date"

**Where:** "Revise", after step 5; Phase 4 tests.
**Quote:** "So a revision that changes nothing writes nothing but the date. A conclusion the revision keeps is confirmed again by the approver of the revision".
**Why wrong:** Being confirmed again adds a new `*confirmed by:* <approver> · <date>` note (G§13 "Merging"). A revision's merge is a merge, which is a report, so G§7 moves `update_count` and `reports_since_progress`. The Phase 4 test asserts the false version for any import that holds a conclusion.
**Fix:** Say what an unchanged revision does write (confirmations and counters), or exempt kept conclusions from being confirmed again.

## 13. error · minor · The reason for leaving the progress counters is wrong

**Where:** "What the result looks like", header row; lead decision 5.
**Quote:** "they count reports applied, and the merge's report was applied".
**Why wrong:** Only `update_count` counts reports. G§7 defines `last_progress` as the "Date a conclusion was last added …, a question was last answered, or a Flaw was last fixed". After CUJ 18's undo, CN-3 is withdrawn and Q-2 is open again, yet `last_progress` still shows that progress and `reports_since_progress` stays reset.
**Fix:** Give a reason that holds for each field, or recompute `last_progress` and `reports_since_progress`.

## 14. gap · minor · A revision's source copies can be lost when it is discarded

**Where:** "Revise"; the commands table.
**Quote:** "puts the source copies back under `.review/IMPORT-NNN/sources/`" / "`discard` deletes the revision and leaves the merged import as it is".
**Why wrong:** I "`discard`" deletes the staging file's "check record", which includes `sources/`. If the copies are moved rather than copied, a discarded revision leaves the record without its sources. `idea revise … [--source NAME PATH]` is listed but never explained.
**Fix:** Specify copy, not move, and define when `--source` is needed.

## 15. unsupported · minor · An estimated cost is called measured

**Where:** NFR "Hostile review".
**Quote:** "Round 4d's measured accuracy and cost (about $0.65 a review)".
**Why wrong:** `results.md` says the figure is "an estimate from the token ratio, not a billed figure".
**Fix:** Call it an estimate.

## 16. error · minor · The Problem cites hostile OQ11 for more than it shows

**Where:** The Problem.
**Quote:** "release 3 already found that EGM's design critic did worse on ideas than a persona of the plugin's own (hostile OQ11)".
**Why wrong:** OQ11 records only that the critic failed the bar, before any persona of the plugin's own existed. H OQ12 shows the critic catching more than round 3b on the held-out draft (10.3 against 9.3), with more false Flaws. Only round 4d does better on both counts.
**Fix:** Cite `results.md`, and state the comparison with both numbers.

## 17. inconsistency · minor · CUJ 18 doesn't match its own result example

**Where:** CUJ 18 steps 1 and 3; the result JSON.
**Why wrong:** "The agent stages twelve items, Devon approves, and the merge writes them", but only eight are listed. The JSON for the same import shows `"reverted": [{"entry": "R-2", "how": "also in removed"}]`, which matches no listed change and is missing from the preview in step 3.
**Fix:** Make the CUJ and the example describe the same merge.
