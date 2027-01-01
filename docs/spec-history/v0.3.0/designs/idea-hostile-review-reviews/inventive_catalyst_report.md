# Stage 5: Inventive catalyst review

Target: `docs/designs/idea-hostile-review.md` (draft of 2026-12-16). Reviewed within Devon's fixed decisions in the brief. Severity: Blocker / Major / Minor.

False compromises were found, so the verdict is not "No false compromise detected". There are 1 Blocker, 7 Major and 3 Minor findings.

---

## B1. The confirm gate does nothing for the release's main use, because imported conclusions are already confirmed

*   **Severity:** Blocker
*   **Affected scope:** Overview; Goals ("Open Flaws gate"); Gates; CUJ 13 step 1 and CUJ 14 step 3; "The import matching table".
*   **False compromise:** The release's purpose is reviewing rushed documents that were *imported first* (CUJ 13). Under release 2, every imported conclusion is confirmed at the import's merge, by the approver (import OQ1, invariant 10: "There is no unconfirmed state for conclusions"). So by the time the hostile review's Flaws arrive, the document's decisions are already confirmed conclusions. Devon's gate ("an open Flaw blocks promoting a targeted entry to a conclusion") never fires on them. The only thing that holds back is `resolve`, plus an `idea check` warning ("CN-2 stands with an open Flaw"). CUJ 14 step 3 ("Confirm CN-2", refused) is only possible because CUJ 13's import left CN-2 confirmed, and the refused `confirm` would re-confirm a conclusion that is already confirmed. The CUJ hides the problem. In effect, the design accepts "import first, review second" together with "imports confirm decisions" as fixed, and so ends up with a gate that guards nothing the review is about.
*   **Proposed resolution (Preliminary action):** Add an **import for review** mode, which is the default when the person says the documents are to be reviewed or asks for "import and review". In this mode the import stages the document's decisions as options, or as insights ("the document decides X"), never as conclusions. Release 2's matching table already does this when the merged idea would have an open conflict ("an option instead…"), so it is one more condition on an existing row. After the review, the person confirms each decision, and only then do the review's Flaws and the full check bite, exactly as Devon described. Rewrite CUJ 13 step 1 and CUJ 14 step 3 to match. Then state plainly what holds back an idea imported in the ordinary way before the review: only `resolve`, and a warning on each standing conclusion targeted by an open Flaw. Alternatively, put that case to Devon as an open question. The alternative that suspends a confirmation while a Flaw targets it was rejected, because it adds a conclusion state, which release 2 refused.
*   **Secondary liabilities:** Each decision needs one more confirmation, and each confirmation needs a full check (cost and wait). The skill must know the person's intent at import time. An idea imported in the ordinary way and reviewed later keeps the weaker protection.

## M1. A contradiction stays open after one side is taken down, unless the agent also sends a fix directive

*   **Severity:** Major
*   **Affected scope:** "Fixing a Flaw"; G§5 *fix*; CUJ 14 step 2; CUJ 16 step 3; Migrating release 2's contradictions.
*   **False compromise:** Release 2 settled a conflict automatically when one side stopped standing. Release 3 requires a separate `flaw FL-n → fixed by <side>` directive, which the agent must remember to send. If someone invalidates I-3 without it, FL-1 stays open. It then blocks `resolve` over a contradiction that no longer exists, and it targets an entry that is gone. The design trades release 2's automatic settlement for "every close is an explicit directive", but for a contradiction the take-down *is* the person's decision. A second directive adds no judgment, only a way to forget.
*   **Proposed resolution (Self-service):** When the result of a write leaves an open contradiction Flaw with one target that no longer stands, the writer fixes it in the same write. It adds `*fixed by:* <that side>`, a kind (b) fix, and lists the Flaw in the result under `fixed_flaws`. For the other four types, kind (b) applies only when *every* target is gone. In that case the writer does not close the Flaw; it lists it in the result ("FL-4: every target gone; fix or reject?"), because whether the problem went with its targets is the person's judgment (G§3, as for risks). An explicit `fixed by` stays valid and is still required for kind (a) fixes.
*   **Secondary liabilities:** A Flaw changes state without a directive in the report. The result field and the agent's message must make that visible. The writer runs one more pass per write over open contradictions, which are few.

## M2. The "demotion limit" is a gap in Devon's gate that one rule would close

*   **Severity:** Major
*   **Affected scope:** "Fixing a Flaw", Limit; Risks row "A fix of kind (a) is undone…"; Future Improvements ("Re-promotion as undoing a fix").
*   **False compromise:** The design accepts that an `unsupported` conclusion can be fixed by demoting it, then re-promoted with no new evidence, and the gate does not notice. That is the "passing off" the release exists to stop. It is deferred to the next hostile review, as though catching it needed semantic judgment. It does not: the writer can see that the fix is the target itself.
*   **Proposed resolution (Self-service, reusing the reopen mechanism):** Add a clause to "A fix stands": *when E, followed forward, is one of the Flaw's targets, the fix stands only while E is not a conclusion.* Re-promoting E then reopens the Flaw (item 8) in the same write. The Flaw condition is checked on the result, so the confirmation is refused, naming the reopened Flaw. A re-promotion backed by real evidence fixes the Flaw again in the same report, with a kind (a) fix. Remove the limit, its row in Risks, and its line in Future Improvements.
*   **Secondary liabilities:** A demote, re-promote cycle always takes two directives. One more rule for invariant 14 and the tests.

## M3. OQ1 tells Devon only unrelated conclusions get through; conclusions resting on a contradicted side get through too

*   **Severity:** Major
*   **Affected scope:** OQ1; Risks row "Narrowing the open-conflict rule"; Non-Goals ("Gating on what a conclusion depends on").
*   **False compromise:** OQ1 presents a choice between two options: the strict rule for contradictions only, which is non-uniform, and the narrow rule, which lets "a conclusion unrelated to the contradiction" be confirmed. But the narrow rule also lets through a new conclusion that `rests on` I-3, where I-3 is one side of an open contradiction. That conclusion is not unrelated: it is the case Devon reaffirmed against ("pass off ideas that have contradictions in them"). Devon would decide OQ1 on a description that understates what changes.
*   **Proposed resolution:** Rewrite OQ1 to name the dependent case with an example. Offer a third option that resolves the conflict between uniformity and strictness. For *every* type, the Flaw condition follows the deterministic links of "Proposal for OQ23", item 2 (`derived`, `rests on`, `supports`, `narrows`, `meets`/`fails`) from the conclusion being confirmed to a target. This uses only the dependency relation, not the findings part of OQ23. It is layer 1, deterministic, and avoids the noise problem behind OQ23, which concerned findings, not Flaws. If Devon declines, the narrow rule stands, now described accurately.
*   **Secondary liabilities:** More refusals. A closure computed per confirmation (cheap at Flaw counts, but cross-idea). It brings forward part of OQ23 that Devon has not decided, so it must be put to him as an option, not assumed.

## M4. Migrating one idea at a time creates a lasting "not yet migrated" state that the rest of the design must support everywhere

*   **Severity:** Major
*   **Affected scope:** OQ5; "Migrating release 2's contradictions" (When, Which pairs); Gates ("Ideas not yet migrated"); Changes to staging files (`Conflicts migrated`); Hooks and status (`migrated`, the `open_conflicts` fallback); `idea check` warnings; Risks row "A migration misses or duplicates a cross-idea pair"; Phase 0 prototype 2; step 9's "both orders" tests.
*   **False compromise:** Migrating each idea at its first write means a store can stay half-migrated indefinitely. That is why the design needs legacy conflicts that count as Flaws in *another* idea's gate, a rule for which side owns a pair, tests for migrating in each order, a status flag, a staging Effects line, a refusal message that names `idea migrate`, and a hook that reads release 2's `counts.json`. All of this exists only to support the half-migrated state. Each team upgrades together anyway (Non-Goals), so the half-migrated period has no purpose.
*   **Proposed resolution (Preliminary action):** At the first release 3 write in a store, migrate every active idea that holds a legacy conflict, in that one write, under the lock. Release 2's take-downs already write a second idea in one command, so the writer already does multi-file writes. A resolved idea needs nothing (it owns no conflicts). An archived idea is migrated when restored, as drafted. An idea with no legacy conflict can gain `## Flaws` lazily, since an empty section changes nothing. With this, "legacy conflict elsewhere" cannot exist, and its gate rule, refusal message, Effects line and ordering tests can be deleted. `migrated` only means "has `## Flaws`". `idea migrate --all` stays, for teams that want the migration as a commit of its own.
*   **Secondary liabilities:** One person's ordinary write changes several idea files, which shows as an unexpected diff (the result and the agent must say so). The write touching several files must be atomic across them, or able to resume. The work at the first write grows with the number of ideas that have conflicts (normally a handful).

## M5. Sources are optional by default, so the review cannot find two of its five types

*   **Severity:** Major
*   **Affected scope:** "The hostile review, step by step", step 2; "The hostile bundle", part 3; "The Flaw types" (`unsupported`: "an imported entry its passage does not say"; `error`: "against … a source"); CUJ 13.
*   **False compromise:** The release targets rushed documents, but the review defaults to reading only the idea. Sources are passed only if the person gives them or the import happened in this session, and release 2 deletes the source copies at merge. Release 2's import is itself a lossy summary of the document. Without the sources, the reviewer cannot see what the import smoothed over or left out, or a passage that does not say what its entry claims. So the cheap path, which is what people will usually take, quietly drops the types that most need the document.
*   **Proposed resolution:** List in the bundle every document named in the idea's `imported` provenances (the document name before `, `), each marked "given" or "not given". In the skill, for each named document, look for it at its path or name before staging, and ask the person for any it cannot find. Tell the reviewer, in "Hostile review", not to raise `unsupported`-by-passage or `error`-against-source for a document marked "not given". The summary then says "not reviewed against: X". Pinned source identifiers (release 4) would later make the lookup exact.
*   **Secondary liabilities:** More tokens per review when sources are found. Lookup by document name is approximate until release 4. The person is asked one more question.

## M6. "Reviews do not repeat themselves" depends on an undefined judgment, and repeats are dropped silently

*   **Severity:** Major
*   **Affected scope:** Goals (last item); step 5 ("A line that repeats a Flaw … is left out as 'already recorded'"); hostile bundle part 4; OQ3.
*   **False compromise:** The goal is stated as a guarantee, but the mechanism is two semantic guesses: the reviewer's and then the agent's. Neither is defined. A false match silently removes a real Flaw from the person's view. A true repeat of a rejected Flaw is treated as noise, when it may be evidence that the rejection was weak.
*   **Proposed resolution (Blessing in disguise, with a deterministic key):** Give a proposed Flaw a match key: its type plus its set of targets followed forward. Put the targets in the `rejected` History note, as the `pruned` note already has them. A proposed line whose key equals that of a live or rejected Flaw is **not dropped**. It is shown under "may repeat" with the earlier Flaw and, if that Flaw was rejected, the person's reason; dropping it takes one reply. Restate the goal as "a review does not re-propose a recorded Flaw without saying so".
*   **Secondary liabilities:** Matching on the key misses repeats that are reworded with different targets, and catches distinct Flaws on the same pair. The summary gets a little longer. The `rejected` note grows by its targets.

## M7. Phase 0 sets the default reviewer from problems the lead planted, while real ground truth sits in the repository

*   **Severity:** Major
*   **Affected scope:** Phase 0, Prototype 1 and its decision rule; NFR "Cost of a hostile review"; OQ4.
*   **False compromise:** The design accepts synthetic documents with planted problems as the only affordable ground truth. But the lead who plants the problems also writes the standard's "Hostile review" section, so the 80% catch rate measures how well the lead's prompt finds the lead's own problems. The repository already holds real, rushed design drafts with independently found flaws: the pre-review drafts of `idea-plugin.md` and `idea-import.md` in git history, and their EGM reports (`idea-import-reviews/consolidated_review_report.md` and round reports; `docs/spec-history/v0.1.0`, `v0.2.0`).
*   **Proposed resolution (Blessing in disguise):** Add a third Phase 0 fixture. Take a pre-review draft of `idea-import.md` (or one section of it), import it as an idea, review it, and score the review against the issues its EGM review recorded. Keep the planted documents for per-type coverage. Include in the decision rule a minimum recall on the real fixture, and judge false Flaws against the later, accepted spec.
*   **Secondary liabilities:** These drafts are long (thousands of lines), so cost is higher and a slice may be needed. EGM issues do not map one to one onto the five types, so the lead must classify them, which is some judgment. The fixture is about this project, not a stranger's document.

## m1. A Flaw's state is recorded in three places

*   **Severity:** Minor
*   **Affected scope:** Terms (Open, Fixed, Accepted Flaw); invariant 14; item 8.
*   **False compromise:** Fixed is shown by position (`### Fixed`) and by the order of `fixed by` and `reopened` lines. Accepted is shown by a `state` note. Invariant 14 exists mainly to keep these three consistent. The design copies questions for one state and risks for the other, and keeps both.
*   **Proposed resolution:** Keep `### Fixed`, which matches `### Resolved` and is needed for pruning. Derive "fixed" from the section alone, and treat the `fixed by` and `reopened` lines as history only. Invariant 14 then reduces to "a Flaw under `### Fixed` has a standing fix and no `accepted` state".
*   **Secondary liabilities:** A hand-edited file that moves an entry between sections changes its state; `idea check` must explain this.

## m2. Retired `contradicts` links keep appearing in `idea check` output

*   **Severity:** Minor
*   **Affected scope:** "What else uses `contradicts`" (the information row); Changes to `idea check` (Information).
*   **False compromise:** Each migrated idea reports every old `contradicts` link as "release 2 link, no longer in effect" on every check, permanently. This is noise, kept for the sake of traceability.
*   **Proposed resolution:** Report these links once, in the migration's result. The migrated Flaw's body already names the link ("Recorded in release 2 by the contradicts link on I-3"). Drop the standing information line.
*   **Secondary liabilities:** A reader who later opens the file and sees a `*contradicts:*` line gets no explanation from `idea check`; the Flaw's body must carry it.

## m3. Keeping a finding as a Flaw can narrow which confirmations it blocks

*   **Severity:** Minor
*   **Affected scope:** "Findings kept as Flaws"; OQ7.
*   **False compromise:** Turning a finding into a Flaw moves it from "blocks every confirmation" to "blocks its targets". The agent writes the targets, so a Flaw that targets less than the finding's item would let a confirmation through without anyone deciding that.
*   **Proposed resolution:** Have the writer check `findings --resolve F-n --entry FL-n`: the Flaw must target the finding's item, followed forward, and for a contradiction, also the other entry if the finding names one. Otherwise refuse.
*   **Secondary liabilities:** Finding items must be in a form the writer can compare. For release 2 this is the case, since a finding's item is always an entry of the file under check.
