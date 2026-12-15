# Stage 5: inventive catalyst review of idea-import.md (ec605bb)

*   **Reviewer:** EGM Inventive Catalyst (Goldfish), Mode: REVIEW
*   **Target:** `docs/designs/idea-import.md`, whole file, commit ec605bb (the staging-file design, first EGM pass)
*   **Context read:** `idea-import-brief.md`, `idea-plugin.md` (writer, outside changes, skill), `idea-grammar.md` (G§10 placeholders), `roadmap.md`, `idea-import-reviews/consolidated_review_report.md`
*   **Constraint honoured:** OQ1–OQ6 are the product owner's decisions. No suggestion below reverses one. Where a suggestion touches a decided rule or an NFR, it says so.

## Contradiction check

Real contradictions exist, so this report is not "No false compromise detected". Three of them drive the design:

1.  **Staged IDs the person can use vs. the numbers entries will get in the target.** The design makes staged IDs equal the final numbers. It then pays for that with renumbering, rewriting citations, and refusing a merge when only the numbers changed.
2.  **The person never waits vs. an idea never holds a contradiction.** OQ6 settles this as "write first, check in the background, gate the important moments". That is a sound resolution, and this report does not reopen it. But the loop that keeps the guarantee lives almost entirely in the agent's diligence. The writer is only a backstop at the gates.
3.  **Findings kept outside the file vs. an idea that records its own reasoning.** Findings and their resolutions are per checkout and are never committed. So the reasoning that settles a contradiction leaves the idea, even though keeping that reasoning is what the plugin is for.

The rest of the architecture is balanced: one writer, one lock, staging in idea format, and `--expect` on a digest. The findings below are advisory.

## Summary

| # | Suggestion | Value | Cost | Touches a decision? |
|---|---|---|---|---|
| 1 | Stage with G§10 placeholders (`I-new1`) as the stable item IDs; show final numbers only in Effects | **High** | Medium | No |
| 2 | Every writing command prepares the review bundle itself and returns it; the agent only launches the reviewer | **High** | Low | No |
| 3 | A finding settled by the person's decision is written into the idea, not only into `findings.json` | **High** | Low | No (within OQ6) |
| 4 | A merge carries the staging check over to the target, so the merged import is not checked twice | Medium | Low–Medium | No |
| 5 | Staging commands refuse only what makes mergeability worse; `drop` always succeeds | Medium | Low | No |
| 6 | Define the baseline when `checked.md` is missing (upgrade, fresh clone) | Medium | Low | No |
| 7 | A lease on a running check instead of a manual `--restart` | Medium | Low | No |
| 8 | Quick checks while a staged conclusion is iterated; one full check at approval | Medium | Low | No (OQ6 already puts the full check at confirmation) |
| 9 | Route an imported claim sent to `record IDEA-NNN` into a new staging file instead of refusing it | Low–Medium | Low | No (OQ3 holds: still staged and approved) |
| 10 | Switch to `--full` when the quick bundle approaches the size of the file | Low | Low | No |
| 11 | (Considered, not recommended) A reviewer process outside the agent, started by the writer or a hook | Low | High | Conflicts with the "No network" NFR |

## Findings

### 1. Stage with placeholders, not with final numbers (High value, Medium cost)

*   **Severity:** Major
*   **Affected scope:** "The import staging file" (Numbering), `merge` step 2, CUJ 8, "What the writer keeps" (findings keyed by entry ID), Phase 2 step 7 renumbering
*   **False compromise:** The staged entries are numbered "as they would be in the target if merged now". Any number allocated in the target then forces the writer to renumber and to rewrite every citation in the staging file. That changes the staging file's digest, so the merge refuses and the person is asked again (CUJ 8). In CUJ 8 the import's meaning did not change at all: only I-2 became I-3. The design treats "the person sees final numbers" and "approval survives unrelated target activity" as if they could not both hold.

    There is also an unhandled consequence. `findings.json` records "the entry it concerns" by ID. When a staging file is renumbered, a finding filed against staged I-2 now points at the wrong item, or at nothing. The person's keep and drop replies, given against the IDs last shown, go stale in the same way.
*   **Proposed resolution (Intermediary):** G§10 already has the intermediary: placeholders (`I-new1`, `RK-new2`) that the writer numbers at application time. Staged entries keep their placeholder as their item ID for their whole life in the staging file. Links between staged entries use those placeholders, as a report would. The `Effects` section shows the mapping ("I-new1 → I-2 as of today"), and `Result.added`, which step 4 already adds, turns it into the receipt. Then:
    *   the staging file never needs renumbering, and the "rewrite every citation" code goes away;
    *   a target change alters only `Effects`. Merge step 2 can then refuse only when the *meaning* of the effects changed (reopens, set-asides, warnings, refusals), not when the numbers shift. To do that, compute `--expect` over the staged items and changes, or compare the effects with the numbers removed;
    *   finding IDs and the person's item references stay valid across target changes;
    *   "merge turns it into a report" (G§13) becomes almost the identity, because the staged body already *is* a report's new entries.
*   **Secondary liabilities:** The person reads `I-new1` in the file and the summary, not the final `I-2`. The summary can show both ("I-new1 (will be I-2)"). The staging parser must accept placeholder headings, which differs from the idea parser, so `parse_staging` is not a pure reuse. If the person already speaks in final numbers, the agent must translate. G§13 changes before Phase 1 is written.

### 2. The writer prepares the check; the agent only runs the reviewer (High value, Low cost)

*   **Severity:** Major
*   **Affected scope:** "One pattern: write first, check in the background", `review-bundle`, the skill's "Consistency checks", Risks "A background check is lost"
*   **False compromise:** Consistency is an "absolute requirement". Yet keeping the loop going is left to the agent. After every write it must remember to:
    1.  check whether a check is already running;
    2.  call `review-bundle`;
    3.  launch the reviewer;
    4.  on completion, call `findings --record`;
    5.  decide whether changes came in meanwhile, and start the next check.

    Every step it forgets weakens the guarantee silently until a gate refuses. Long sessions and context compaction are when such a protocol is most likely to slip. The design accepts "agent diligence plus a gate at the end" as the only way to get "no waiting".
*   **Proposed resolution (Self-Service + Inversion):** Make the writer own the bookkeeping, and leave only the one thing it cannot do, running a subagent, to the agent.
    *   Every writing command (`record`, `stage`, the staging commands, `merge`) ends by doing what `review-bundle` does when no check is running. It returns `"check": {"number": N, "bundle": "<path>", "model": …}` in its JSON. When a check is already running, it returns `"check": {"pending": true}`.
    *   `findings --record N` likewise returns the next `check` if changes arrived meanwhile.
    *   The skill rule shrinks to: "whenever a writer result has `check.bundle`, launch the reviewer on it in the background; when it returns, pass its output to `findings --record`".
    *   `review-bundle` stays for `--full`, `--restart` and manual use.
*   **Secondary liabilities:**
    *   Every write now also writes `.review/`, so it does more I/O, and the 1-second staging budget must include building the bundle.
    *   A bundle gets prepared even when the agent never launches it. The gate already treats that as "not covered", so this is safe, but a stale `running.md` becomes more common. See finding 7.
    *   `record` gains a side effect, which release 1's tests of `record`'s result must tolerate as an extra field.

### 3. Settle a finding in the idea, not only in `findings.json` (High value, Low cost)

*   **Severity:** Major
*   **Affected scope:** `findings --resolve`, "What the agent does with findings", "What the writer keeps" (per checkout), CUJ 11 step 5
*   **False compromise:** A finding can be resolved "by the person's decision": "Devon: O-5 stands; I-1 is about the old client". That decision is stored only in `findings.json`, which is git-ignored, per checkout, and deleted with a staging file. It is the very reasoning the plugin exists to keep. Once it is gone:
    *   a teammate or a later fresh-reader check sees O-5 and I-1 side by side, with nothing saying why they do not conflict;
    *   the full check, which "checks for contradictions anywhere", will raise the same finding again in every checkout;
    *   the per-checkout split forces the design to accept that "a teammate's checkout does not see them".
*   **Proposed resolution (Blessing in Disguise):** Turn every resolution into idea content. Writer support for a finding that is "left as is" already exists:
    *   **Resolved by a change:** as designed. The follow-up entry is already in the idea.
    *   **Resolved by the person's decision:** the agent records a small report that says it. For example:
        *   a `stated` insight ("I-1 concerns the old client; O-5 concerns the new one") that `narrows` one of the pair;
        *   or a `contradicts` link the person accepts, which `idea check` already lists as information and, for answers, warns about.

        `findings --resolve --how` then names that entry ("see I-7").
    *   Optionally, the writer refuses `--resolve` by decision unless `--how` cites an entry created or changed after the finding.

    The full check then sees the settlement in the file and does not raise the finding again. A fresh clone inherits the reasoning, not the finding. This is the same move CUJ 7 already makes for a declined move, which leaves a question behind, so it is consistent with the design's own pattern. OQ6's gates and findings lifecycle are unchanged.
*   **Secondary liabilities:**
    *   A few more entries and History rows per idea, which count against the budget.
    *   One more step for the person, though it is one sentence the agent drafts.
    *   The optional writer rule needs the finding's creation point recorded, which `checked.md` order already gives.

### 4. Carry the staging check over at merge (Medium value, Low–Medium cost)

*   **Severity:** Nit
*   **Affected scope:** Layer 2's "Runs" column ("every merge"), `merge`, "The full check at the gates"
*   **False compromise:** An import is checked while it is staged, against the target's core. With `--full`, it is checked against the target as it would read after the merge. Then the merge writes the target, the target no longer matches its `checked.md`, and the pattern starts another quick check of the same entries. The cost of checks is a listed risk, yet each import pays for at least two.
*   **Proposed resolution (Preliminary Action):** Record, with each staging check, the target digest it was computed against and the would-be text it read.
    *   If the merge's result equals that would-be text, the writer sets the target's `checked.md` to the merged file. `confirmed by` lines can be part of the would-be text, with the approver filled in at merge, or ignored in the comparison.
    *   That is allowed only when the target's own `checked.md` equaled the target at that time, so no unchecked edits of its own are pending.
    *   Otherwise, a check of the merged file runs as now.
*   **Secondary liabilities:** An exact-equality condition that will often fail when the target is active, which falls back to today's behaviour. One more file per staging check. The quick staging bundle covers only the target's *core*, not the whole would-be file, so the hand-over is only as strong as that check was. That is the same strength a post-merge quick check would have, so nothing is lost.

### 5. Mergeability must not get worse, and `drop` always works (Medium value, Low cost)

*   **Severity:** Major
*   **Affected scope:** "Always mergeable", `drop`, `replace`, Phase 2 `REFUSAL_CASES`
*   **False compromise:** Every staging command recomputes `Effects` against the *current* target and refuses if the result could not merge. The target can change between commands: an answered question, a set-aside entry, a closed idea. When it does, the staging file can become unmergeable without anyone touching it. From then on, every command that leaves *any* refusal is refused. That includes a `drop` of one of two now-broken items, and a `replace` that fixes one of them. The person can get out only by dropping everything broken in one command, or by discarding. "Always mergeable" is treated as an invariant of the file, when it can only be an invariant of the writer's own actions.
*   **Proposed resolution (Beforehand Cushioning):**
    *   A staging command is refused only if it *adds* a merge refusal that was not there before it, compared by refusal code and item.
    *   `drop` and `discard` are never refused for mergeability.
    *   The result returns the refusals that remain (`"blocked": […]`), so the agent can show them as items needing the person's decision.
    *   `merge` still refuses while any remain.
*   **Secondary liabilities:**
    *   The writer must compute refusals before and after each command, which means applying the staging file twice.
    *   A staging file can now sit in a known-unmergeable state, which `status`, the session-start line and the summary must show.
    *   The current `apply_report` stops at the first refusal, so "added a refusal" needs either collecting all refusals or comparing first refusals. The latter is cheaper but coarser.

### 6. A baseline when `checked.md` is missing (Medium value, Low cost)

*   **Severity:** Major
*   **Affected scope:** "What the writer keeps", the gates, Compatibility, Phase 2 `review.py`
*   **False compromise:** A change counts as covered if it is in `checked.md`. `.review/` is git-ignored and per checkout, so `checked.md` is missing in three cases:
    *   every release 1 idea after the upgrade;
    *   every idea in a fresh clone;
    *   every idea after `git pull` brings a teammate's idea.

    In each case the gate says the file "has changes no consistency check has covered". The first `review-bundle` would treat every entry as NEW, which is a full check under a quick check's name and prompt. The design does not say which behaviour is intended. The cost lands at the worst moment: the first confirmation after an upgrade.
*   **Proposed resolution (Beforehand Cushioning):** Define the baseline explicitly. Either:
    *   (a) when `checked.md` is missing, the next check is a `--full` check, named as such and returned by finding 2's `check` field;
    *   or (b) the first writer command on an idea without one adopts the committed `HEAD` version as the baseline, "trusted as committed", so only local changes are checked.

    Option (a) keeps the absolute guarantee. Option (b) keeps cost down but trusts history. Choosing (a) and saying so is the conservative reading of OQ6.
*   **Secondary liabilities:** Under (a), one full check per idea per checkout, paid once. Under (b), contradictions already committed in release 1 ideas go unexamined until the next full check before a confirmation or a close. Under OQ6 that happens anyway before anything is confirmed, so the exposure is bounded.

### 7. A lease on running checks (Medium value, Low cost)

*   **Severity:** Nit
*   **Affected scope:** `review-bundle --restart`, Risks "A background check is lost"
*   **False compromise:** A lost check is cleared only when the agent passes `--restart`. But an agent in another session, or after compaction, cannot tell a lost check from a slow one. So either the gate stays shut, or the agent learns to pass `--restart` routinely, which makes the guard meaningless. Because records are per checkout and shared by every session in it, two sessions on one idea will meet this.
*   **Proposed resolution (Self-Service):**
    *   `running.md` carries its start time.
    *   `review-bundle` treats a running check older than a lease, for example 10 minutes or a multiple of Phase 0's measured time, as lost, and starts a new one with a new number.
    *   `findings --record N` refuses a check number that has been superseded ("check 4 was replaced by check 5"), so a late reviewer cannot overwrite a newer baseline.
    *   `--restart` remains for an impatient person.
*   **Secondary liabilities:** A genuinely slow check past the lease costs a duplicate run. The lease needs a number that Phase 0 must supply. The time read from the clock must be the writer's, not `IDEA_TODAY`, which has only day resolution.

### 8. One full check at approval for a staged conclusion (Medium value, Low cost)

*   **Severity:** Nit
*   **Affected scope:** Skill step 5a, "The full check at the gates", CUJ 6 steps 1 and 4
*   **False compromise:** Step 5a uses `--full` and the *waited-for* full check for any staging file that holds a conclusion, and "each change starts a new background check". So while a conclusion stays staged, every keep, drop and change pays a full check. Nothing says whether the person waits for it during iteration.

    CUJ 6 contradicts step 5a. It stages a conclusion and starts the *quick* check (step 1). Later the conclusion is turned into an option (steps 3–4), so no full check ever ran.

    OQ1, which lets conclusions be imported, and OQ6, which runs the full check before confirming, are being combined at the most expensive granularity.
*   **Proposed resolution (Segmentation):** Run the quick check on every staging change, as for any change. Run the full check once, when the person approves, and only if a conclusion is still staged. This mirrors exactly what OQ6 prescribes for an ordinary conclusion: quick checks along the way, one full check before the confirmation. The writer's merge gate can require a `--full` check after the last staging change when a conclusion is staged. CUJ 6 then matches step 5a.
*   **Secondary liabilities:**
    *   The person waits once, after "yes", for the full check.
    *   A finding that appears then means "asking again" after an approval, a case the skill must word carefully.
    *   The gate needs to know whether the last check was full, which is one field in `findings.json`.

### 9. Route an imported `record` into staging instead of refusing it (Low–Medium value, Low cost)

*   **Severity:** Nit
*   **Affected scope:** "`record` on an idea", Risks "The agent labels imported claims `stated` to skip staging"
*   **False compromise:** `record IDEA-NNN` refuses a report with imported claims and returns a hint. The agent must then redo the call as `stage`. Each refusal is friction, and the design itself names friction as the incentive to label imported claims `stated`.
*   **Proposed resolution (Inversion / Blessing in Disguise):** `record IDEA-NNN` with imported claims or `cite` creates the staging file itself. It returns the staging result with `"staged": "IMPORT-004"` and writes nothing to the idea. The whole report is staged, including any non-imported entries in it, so it is approved as one unit. OQ3 still holds: nothing reaches the idea without approval and a merge.
*   **Secondary liabilities:**
    *   An agent that does not read the result may believe it recorded into the idea. Pair this with a non-zero "staged" signal, or a distinct exit code.
    *   A mixed report's non-imported entries now wait for approval as well.
    *   Release 1's `record` result shape gains a variant.

### 10. Size-adaptive bundles (Low value, Low cost)

*   **Severity:** Nit
*   **Affected scope:** "The bundle", Phase 0 P2 decision rule
*   **False compromise:** The core holds every standing requirement and conclusion and every *live insight*, and insights are the most numerous kind. So for a mature idea the "quick" bundle may approach the whole file, while still missing entries outside it. Phase 0 tests a 300-line idea, where this does not show.
*   **Proposed resolution (Dynamics):** `review-bundle` reports the bundle's share of the file. Above a threshold, for example 60%, it builds the full file instead, which is barely larger and has no blind spot. Phase 0 can also run P2 on a 1,000-line idea to set the threshold.
*   **Secondary liabilities:** Check cost becomes less predictable per change. A threshold to tune.

### 11. Considered, not recommended: a reviewer outside the agent (Low value, High cost)

*   **Severity:** Nit
*   **Affected scope:** "The reviewer"
*   **Note:** The fullest form of Extraction would have the writer or a post-tool hook start a headless reviewer process, which records its own findings, so that no agent diligence is involved at all. This conflicts with the NFR that the writer and hooks make no network calls. It also brings authentication, cost control and process lifetime problems into a standard-library Python tool. Finding 2 gets most of the benefit at a fraction of the cost. This is recorded only so the option is known to have been weighed.

## Notes for the editor

*   Finding 1 also answers a gap other reviewers may raise separately: findings keyed by staged IDs that a renumbering silently invalidates.
*   The Goal "Checking does not slow the discussion. The person never waits for the quick check" is slightly overstated. A merge right after the last change waits for that change's check (CUJ 6 step 5 relies on it having finished). Say so, or adopt finding 8's framing, where the wait at approval is the stated one.
