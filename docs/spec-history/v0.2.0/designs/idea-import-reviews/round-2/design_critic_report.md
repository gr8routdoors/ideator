# Stage 7: design critic review of idea-import.md (ec605bb, lines 1–721)

*   **Reviewer:** EGM Design Critic (Goldfish), Mode: REVIEW
*   **Standard:** `.claude/skills/egm/resources/document_standards/feature-spec-standard.md`
*   **Scope:** `docs/designs/idea-import.md` at `ec605bb`, lines 1–721 (everything before "## Detailed Implementation Plan"). OQ1–OQ6 are taken as decided; findings below concern gaps, contradictions, unhandled cases and mechanisms that do not work as written.
*   **Context read:** `idea-import-brief.md`, `idea-grammar.md` (G§3–G§11), `idea-plugin.md` (hooks, reviewer, data folder), `plugins/idea/lib/idea/store.py`, `.claude/skills/egm/agents/comprehension.md`.

## Summary

| Severity | Count |
|---|---|
| Blocker | 1 |
| Major | 9 |
| Minor | 11 |
| Nit | 3 |

Standard compliance: Problem, Goals, Non-Goals, Architecture, Alternatives, Risks and NFRs are all present. The gaps are in the mechanisms of the staging file and the consistency layer, which the document itself says have not been through EGM (line 4).

--------------------------------------------------------------------------------

## Blocker

### B1. "No two entries contradict each other" conflicts with recorded contradictions, and the gates depend on which one wins

*   **Scope:** lines 23, 100, 129 (OQ6), 161–179 (CUJ 7), 421–429 (layer table, "absolute requirement"), 474–482 (what the reviewer reports), 518–521 (matching table: "conflicts with an entry → a new imported entry that `contradicts` it"), 578 (full-check checklist: "do any two standing entries contradict each other"), 601 (new `idea check` warning), G§4 line 161 ("Contradictions are recorded, not resolved").
*   **Problem:** The design states an absolute requirement that no two entries contradict each other, enforced by findings that gate merge, confirm and resolve. But the same design deliberately creates standing contradictions: the matching table stages a `contradicts` entry for every conflict; CUJ 7 merges I-3 `contradicts` CN-1 and ends with both standing (step 7 relies on the new warning to keep it visible); the grammar says contradictions are recorded, not resolved. The document never says whether a contradiction that is already *recorded* (a `contradicts` link, possibly with an open "Does X still hold?" question) is a finding.
    *   If it is: CUJ 7 cannot merge (the quick check must flag I-3 vs CN-1, and the merge gate refuses), and once merged, the full check before any later `confirm` or `resolve` re-flags it every time, so IDEA-001 can never confirm another conclusion or close until CN-1/I-3 is settled. The "keep the contradiction in the open" path of the matching table becomes unusable.
    *   If it is not: the "absolute requirement" is false as stated, and the reviewer instructions (lines 476–478, 578) say the opposite.
    *   CUJ 7 step 2 ("finds no further contradiction") silently assumes the second reading.
*   **Fix:** Define the requirement precisely, e.g. "no *unrecorded* contradiction": a contradiction carried by a `contradicts` link is recorded, and is visible through `idea check` (information item, and the new warning); the checks report only contradictions with no link. Write that rule into G§12/the standard's "Quick consistency check" and the full-check checklist, and state whether a recorded contradiction touching a conclusion blocks `confirm`/`resolve` (it should be the person's decision, shown at the gate, not a refusal). Update lines 23, 100, 129, 423 accordingly.

## Major

### M1. Renumbering is unspecified for drops, and stale after renumbering for findings and review records

*   **Scope:** lines 92–93 ("every new entry, with the number it will get"), 357 (Numbering), 378 (`drop`), 401 (merge step 3: placeholders), 451 (`findings.json` names "the entry it concerns"), 464 (auto-resolve on drop), 545–548 (CUJ 8 renumbering).
*   **Problem:**
    1.  After `drop IMPORT-001 --items Q-2` of Q-1…Q-4, the document does not say whether Q-3 and Q-4 are renumbered to close the gap. If they are, IDs the person is using in their next reply shift under them ("drop Q-4" now names a different entry, or none). If they are not, the merge turns staged entries into placeholders and the target allocates contiguous numbers, so the receipt's IDs differ from the IDs shown, breaking the Goal at line 93 and the CUJ 6/7 receipts.
    2.  When the target allocates numbers (CUJ 8) the staged entries are renumbered, but `findings.json` stores entry IDs, and `drop`'s automatic resolution keys on IDs. After a renumber, open findings point at the wrong items (I-2 now names the other session's insight) and dropping an item does not resolve its finding.
    3.  Renumbering rewrites most of the staging file, so `checked.md` differs from it and the merge gate ("a change no check has covered") refuses until a new check runs (see M3).
*   **Fix:** Specify that staged numbers are recomputed after every staging command to stay contiguous from the target's next number, *and* that the writer returns a `renumbered` map on `drop` and `replace` too, which the agent must show; or keep gaps and make the merge allocate exactly the shown numbers (and say how the target's counters advance past gaps). Make the writer rewrite IDs in `findings.json` with the same map, and decide whether a pure renumbering counts as an unchecked change (it should not: compare `checked.md` modulo the map).

### M2. `replace` cannot do what CUJ 6 asks of it (changing an item's kind)

*   **Scope:** lines 156–157 (CUJ 6 steps 3–4: "turn the conclusion into an option" via `idea replace`), 379 (`replace`: "one new entry on stdin, headed with the same ID").
*   **Problem:** `replace` keeps the item's ID, and an ID carries its kind prefix. A staged `CN-1` cannot be replaced by an option headed `CN-1`. The commands offer no way to change a staged entry's kind except drop plus `record`, which loses the ID, may be refused by `drop` while other items cite it (line 378), and renumbers neighbours (M1). The same applies to the person's "make R-2 a must" (fine) versus "this requirement is really an assumption" (not expressible).
*   **Fix:** Either let `replace --item CN-1` accept an entry of another kind, assigning it the next number of the new prefix and rewriting every citation to it in the staging file (returned in `renumbered`), or add `replace --as KIND`. Update CUJ 6 step 4 to name the mechanism.

### M3. A merge refused for a changed target leaves a staging file that is unchecked, possibly unmergeable, and that no one is told to re-check

*   **Scope:** lines 181–188 (CUJ 8), 369 (Always mergeable), 400 (merge step 2), 437–440 (pattern and gates), 546 (step 8).
*   **Problem:**
    1.  Merge step 2 writes a refreshed staging file. That is a change the background pattern never sees (the agent did not make it), so no check starts; the gate then refuses the next merge for "a change no check has covered". CUJ 8 step 3 says only "shows Devon what changed and asks again".
    2.  "Always mergeable" holds only against the target as it was when effects were computed. A target change can make the staging file unmergeable: the other session answered Q-2 (C-2 `answer Q-2` now fails its precondition), moved CN-1 to O (C-3's move has a new source ID, and following forward must be applied to C-n directives), set aside an entry a staged link needs standing, or closed the idea. Step 2 does not say what it writes or returns then; and every later staging command (`record`, `replace`) is refused "with the merge's own refusal" until the person drops the broken item, which the summary has not told them about.
    3.  The other session's change to the target is itself unchecked in this checkout's records, so the merge gate (if it covers the target, see m4) refuses until a check of the target runs, which may already be running in the other session (M5).
*   **Fix:** Specify merge step 2's outcomes: refreshed and mergeable (return `renumbered`, effects diff, and "unchecked: true"); refreshed but unmergeable (keep the file, mark the broken items, return them, and allow `drop`/`replace` of exactly those); target closed (refuse, suggest `discard`). Say that C-n citations are followed forward on refresh. Add to step 8 and CUJ 8 that the agent starts a check after a refresh, and that the person is shown any finding before being asked again.

### M4. The gates make every release 1 idea and every fresh checkout "unchecked", contradicting the compatibility claims

*   **Scope:** lines 104 ("Every release 1 command keeps its meaning, with two deliberate changes"), 440 (gate: "a change that no check has covered"), 449 (`checked.md` defines coverage), 453 (records are per checkout), 698 (Compatibility), 699 (Rollout).
*   **Problem:** Coverage is a diff against `checked.md`, which exists only in this checkout, only after a check. On upgrade, no idea has `checked.md`, so every existing idea counts as wholly unchecked and `confirm`, a move to `CN`, and `resolve` are refused until a check runs. The same happens after every `git pull` that brings a teammate's change, after `idea adopt`, and in a new clone. That is two more changes to release 1 command behaviour than line 104 admits, and session start (line 637: "lists files with unchecked changes") would list every idea after upgrade. The design also does not say whether `adopt` (accepting an outside change) counts as a change to check.
*   **Fix:** State the bootstrap rule: for an idea with no `checked.md`, either treat the file at upgrade/first sight as checked (and say why that is acceptable), or require one full check, run on demand, before the first gated command, and say so in Compatibility and Rollout. List the gates in line 104's "deliberate changes". Say how `adopt` and pulled changes are treated.

### M5. Check liveness and ownership are undefined across sessions; `--restart` can corrupt records

*   **Scope:** lines 437 ("If no check is running for that idea…"), 450 (`running.md`), 459–460 (`review-bundle` refused while running, `--restart`; `findings --record N`), 637 (risk row: lost check).
*   **Problem:** "A check is running" is the existence of `running.md`. Nothing records which session started it, when, or whether its agent is alive. Two sessions in one checkout share `.review/`; session B sees `running.md` from session A and cannot tell whether A's check is alive or was lost when A ended. If B uses `--restart`, `running.md` is replaced; when A's reviewer then finishes, `findings --record N` with A's number either records findings against B's copy (moving the wrong `running.md` to `checked.md`, so changes are marked covered that A's reviewer never saw) or is refused, which the document does not say. Nothing tells an agent when a check is "lost" other than guessing; the gate then blocks indefinitely in the meantime.
*   **Fix:** Store the check number, start time and session ID with `running.md`; make `findings --record N` refuse any N other than the running check's; define staleness (e.g. a running check older than T, or from a session that is not this one, may be restarted, with the result naming the stale check); and specify that `--restart` discards the old check's number so its late findings are refused.

### M6. Background checks need permission prompts and an output format the chosen reviewer does not produce

*   **Scope:** lines 453 ("reads the bundle without a permission prompt"), 476 (`egm:egm-comprehension`, output form), 460 ("Lines not in the findings form are refused"), 486 (Phase 0 tests only model choice); `idea-plugin.md` line 357.
*   **Problem:**
    1.  Release 1 found the comprehension reviewer reads the standard (in the plugin folder) and EGM's persona file (in EGM's folder), both outside the project, so Claude Code asks permission for each read. Moving the bundle into the project removes one prompt, not these two. A check after every change would then raise two prompts per change in the middle of the discussion, contradicting "no wait; never an interruption" (lines 101, 427, 439). In print mode release 1 found the reads are refused and the reviewer reports an incomplete review; the design does not say what `findings --record` does with that, so the gate never clears.
    2.  The comprehension persona's own instructions (a naive reader flagging undefined terms, with its own output structure) compete with the standard's "Quick consistency check" section; its output may not be in the `<entry> | … | …` form, and `findings --record` refuses the whole output. Nothing says whether the agent may reformat it (which puts the agent's judgment between reviewer and record).
    3.  The persona is read-only by instruction only; its frontmatter restricts no tools, and it now reads source text (see m8).
*   **Fix:** Add to Phase 0 (and state here) a test that a background Agent-tool check runs with no prompt when the standard and persona are allowed, and document the settings the person must allow (or copy the standard's section into the bundle so only the persona read remains). Define a "check incomplete" outcome for `findings` that keeps the changes unchecked and says why. Specify whether the agent may normalise reviewer output, and test format adherence in Phase 0 alongside the model choice.

### M7. Every import is checked at least twice, and decisions on findings are lost, so the same findings come back

*   **Scope:** lines 427 (layer 2 runs after "every merge"), 464 (staging findings removed on merge), 484 ("leaving the entry as it is" resolves the finding), 488–490 (full check), 578 (full-check checklist).
*   **Problem:** The staging file is checked while the person reads it; the merge then writes the same entries into the target, which is a change, so the target is checked again. Findings the person resolved on the staging file by decision ("Devon: this stands") are deleted with the staging file (line 464), and the reviewer is never told about resolved findings, so the post-merge check, and every later full check (which reads "contradictions anywhere"), re-raise them. The person decides the same thing repeatedly, and each re-raised finding gates confirm and close again. The same happens on ordinary ideas: a finding resolved by "O-5 stands" is re-raised by the full check before the next confirmation.
*   **Fix:** Either carry coverage across the merge (if the target was covered before the merge and the staging file was covered, write the merged result as `checked.md`), or say the post-merge check is skipped for merged items. Keep resolved-by-decision findings in the idea's `findings.json`, move a staging file's into its target's on merge, and give the reviewer a list of accepted findings in the bundle with an instruction not to re-report them.

### M8. The quick check's cost and context size are unbounded for the stated sources

*   **Scope:** lines 70 (core), 468–472 (bundle: the core, plus the source "copied whole"), 530 (`--source` on every staging check), 541–545 (every keep/drop round starts a new check), 632 (long-source risk), 636 (cost risk: "a bundle much smaller than the idea"), 695 (NFR target).
*   **Problem:** The bundle always includes the core (every standing requirement and conclusion and every live insight) and, for a staging file, the whole source. In a mature idea the core can be most of the file (release 1 estimates 12,000–20,000 tokens at the 1,000-line budget), so "a bundle much smaller than the idea" is unsupported. A one-hour transcript is itself of that order, and it is resent on every check of every keep/drop round; with `--full` (staging files holding a conclusion) the bundle is the whole post-merge target plus the source. The long-source risk (line 632) splits extraction across subagents, but the reviewer still receives the whole source in one bundle, so a source too long for the agent is too long for the reviewer. There is no cap, no per-check token figure and no target number in the NFR ("a small fraction" of a full check is not measurable as stated, and a `--full` check is not a fraction of itself).
*   **Fix:** Give an estimate per check (core size at 25/50/100% of budget, plus source) and a numeric target for Phase 0. Include the source only in the first check of a staging file and thereafter only the passages cited by NEW/CHANGED items. Define what happens when the bundle exceeds a size limit (split by item, or fall back to passages only). Bound the core (e.g. core entries linked to the change's question/requirement first) or justify including all of it.

### M9. The gates' scope is ambiguous: which records gate a merge, and whose changes count

*   **Scope:** lines 23, 100 ("an idea with an open finding cannot have an import merged"), 440 ("while the idea or staging file has an open finding, or a change that no check has covered"), 546.
*   **Problem:** For `merge`, it is not stated whether the target idea's open findings and unchecked changes gate the merge, or only the staging file's. Line 100 implies the target's do, which means an unrelated open finding on IDEA-001 blocks every import into it, and every merge makes the target unchecked so a second import into the same idea waits for the first one's post-merge check (also contradicting line 101; see m2). For `confirm`, it is not said whether findings in a linked idea gate it, though the bundle reads other ideas' entries (line 470). For `--new`, there is no target record.
*   **Fix:** State, per gated command, exactly which records are consulted (staging file only; target only; both) and justify it. A reasonable rule: merge is gated on the staging file's records and on open findings of the target that concern entries the import touches; confirm and resolve on the idea's own records.

## Minor

### m1. CUJ 6 contradicts step 5a and is internally inconsistent

*   **Scope:** lines 140–159, 530, 488.
*   **Problem:** CUJ 6 stages a conclusion, so step 5a and "The full check at the gates" require `--full` and the full check, waited for; CUJ 6 step 1 runs the quick check in the background. The entries listed in step 1 (3 R, 2 O, 4 Q, 1 RK, 1 CN = 11) include no insight, yet steps 2–3 concern "one insight"; after dropping Q-4 the count is 11 with the insight, not the "ten entries" of step 6.
*   **Fix:** Make CUJ 6 run the full check (or narrow 5a), add the insight to step 1, and fix the count.

### m2. "The person never waits for the quick check" is not true at the merge gate

*   **Scope:** lines 101, 427, 442, 488, 546, 551 (single quoted claim).
*   **Problem:** Merge is refused until the background check is done; for a one-line single-claim import (line 551) or a quick "yes", the person waits for it. Imports holding a conclusion wait for the full check before merge, which line 101 does not list.
*   **Fix:** Restate the Goal: the person never waits for a check *during discussion*; at merge they wait for any check still running, and for the full check when a conclusion is imported.

### m3. Merge step 2's condition is always true when the target changed

*   **Scope:** lines 353, 400.
*   **Problem:** The refreshed staging file carries the new `target_digest` (and `updated`) in its header, so "the recomputed file differs from the one shown" holds whenever the target's digest differs. The conditional suggests some target changes pass through; none can.
*   **Fix:** Either say plainly that any change to the target refuses the merge, or compare the recomputed file excluding header fields and allow a merge when only the target digest changed (then also update the review records accordingly).

### m4. Staging-file numbering reuses IDs

*   **Scope:** lines 290, 614 (digests).
*   **Problem:** "From the highest staging number in use plus one" reuses `IMPORT-002` after it is merged or discarded. Conversation history, receipts (`"import": "IMPORT-002"`), `digests.json` and `.review/IMPORT-002/` can then refer to two different imports; a leftover digest makes the new file look "changed outside the writer".
*   **Fix:** Number from a counter kept in the data folder or the index, never reused; delete the digest and review records on merge and discard explicitly.

### m5. Hooks section omits findings and unchecked changes

*   **Scope:** lines 35, 235, 439, 605–607, 637.
*   **Problem:** The hooks section describes only the import count. Open findings on the prompt line, session start showing open findings and "files with unchecked changes" (risk row), the effect on the 2-second session-start budget (diffing `checked.md` for every idea), and whether staging files' findings appear, are not specified.
*   **Fix:** Specify the session-start and prompt-hook additions, their format and their cost, in the hook section.

### m6. Staged `confirmed by` and `confirm` directives can name someone other than the approver

*   **Scope:** lines 278, 401, 359 (`confirm` in Changes).
*   **Problem:** The merge adds `confirmed by` only to imported conclusions "that have none". A staged imported CN with a `confirmed by: Priya` line taken from the transcript keeps it, so a decision is attributed from source text rather than from the approver; G§10 still accepts the line. A staged `C-n` `confirm CN-x · <person>` carries a person the agent chose at staging time, not `--approved-by`.
*   **Fix:** Refuse `confirmed by` lines on staged entries and person names in staged `confirm`/`risk … accepted` directives, and have the merge fill in `--approved-by` for all of them.

### m7. Gate exemptions and closing semantics need one statement

*   **Scope:** lines 23, 35, 100, 440.
*   **Problem:** The overview says "closing an idea" is gated; line 440 gates `resolve` and exempts archiving. G§2 counts archive (abandoned/superseded) as closing. "A move to CN" is gated, but a new `stated` conclusion with a `confirmed by` line in an ordinary report is also a confirmation and is not mentioned. `restore` after resolve is not mentioned.
*   **Fix:** List the gated writer operations exhaustively (including new CN entries carrying `confirmed by`), and use "resolve" rather than "close" in lines 23, 35 and 100.

### m8. Source text reaches the reviewer without the source-safety rule, and can persist in `.review/`

*   **Scope:** lines 472, 482–484, 555–557.
*   **Problem:** The bundle copies the whole source into the reviewer's context; the "source is data" rule is stated for the agent, not for the reviewer, whose "what would fix it" text is shown to the person and acted on by the agent. Credentials the agent left out of the staging file are still copied into `.review/` and stay there for any staging file that is abandoned rather than discarded.
*   **Fix:** Put the source-is-data instruction in the standard's quick-check section; mark the source block as data in the bundle; have `idea check` or session start report stale staging files and their review records, and delete review records on `idea check`-suggested discard.

### m9. Concurrent staging files against one target are not described

*   **Scope:** lines 357, 375, 626–628.
*   **Problem:** Two staging files against IDEA-001 both number from the same next ID; merging one refreshes and refuses the other. This is handled by the CUJ 8 path but is not stated, and the session-start listing does not show that two imports target the same idea.
*   **Fix:** State it under Numbering and add a risk row (with the refusal as detection).

### m10. Alternatives attributed to Devon without a link

*   **Scope:** lines 652, 682, 690.
*   **Problem:** The standard forbids attributing a rejection to a maintainer without linking an issue, discussion or PR. Alternatives A, E and F give "Devon's call" / "Deferred by Devon" as the reason. A and F also give technical reasons; E relies on OQ3.
*   **Fix:** Lead with the technical trade-off in each and link the decision record (the brief's "Decisions already made", or the commit `ec605bb`/`756237b`).

### m11. `.gitignore` handling for the new folders is under-specified

*   **Scope:** lines 290, 453; `store.py:103–104`.
*   **Problem:** Release 1 writes `.ideas/.gitignore` with `.lock` only when it is missing. Release 2 must append `.imports/` and `.review/` to an existing file, idempotently, and must not touch a hand-edited one destructively; and until that write happens (a checkout that has only run release 1), a staging file created by a new command must not be committed.
*   **Fix:** State that every writing command ensures both lines are present before writing anything under `.imports/` or `.review/`.

## Nit

### n1. Effects example says "renumbered at merge"

*   **Scope:** line 346.
*   **Problem:** The merge never renumbers silently; it refuses and refreshes (line 400).
*   **Fix:** "renumbered, and the merge refused, if IDEA-001 changes".

### n2. "P"…"" notation

*   **Scope:** line 7.
*   **Problem:** The definition of the P-reference notation renders as `"P"…""`, which is unreadable.
*   **Fix:** Write it as, for example, `P"Recording a report"`.

### n3. Data table omits the scratch copy of the source

*   **Scope:** lines 530, 609–617.
*   **Problem:** Step 5a saves a non-file source to the session's scratch space; the Data table and the privacy section do not list it.
*   **Fix:** Add a row (where, lifetime, not in git).
