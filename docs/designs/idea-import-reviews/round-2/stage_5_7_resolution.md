# EGM round 2, stages 5–7: how each finding was resolved

*   **Target:** `docs/designs/idea-import.md`, reviewed at `ec605bb`
*   **Reports:** `zoom_out_report.md` (ZO), `inventive_catalyst_report.md` (IC), `comprehension_report.md` (CO), `design_critic_report.md` (DC), `structural_report.md` (ST), `style_feature_report.md` (SF)
*   **Date:** 2026-12-15

Section names below are those of the revised design. OQ7 and OQ8 are new questions that Devon decided on 2026-12-15 after the reviews.

## Blockers, Majors and Minors

| Report | ID | Finding | Resolution |
|---|---|---|---|
| ZO | B1 | Whether a recorded `contradicts` link is an inconsistency is undefined | Decided by Devon as OQ7 (2026-12-15): a recorded contradiction is not a finding, but while an idea has an open conflict (two standing entries joined by `contradicts`, followed forward) the writer refuses `confirm`, any move to `CN`, a new conclusion with `confirmed by`, and `resolve`, until one side is invalidated, killed or superseded. Conflicts are counted at session start, in the prompt notice and by `idea check`; checks report only unrecorded contradictions. Carried through grammar items 3–4, "Gates", CUJ 7 (steps 3, 7–9), the matching table, Risks ("Ideas stall with unsettled conflicts") and plan steps 4–8, 11, 16–18. |
| ZO | M1 | Archiving ungated, but text says closing is gated | Decided by Devon as OQ8 (2026-12-15): only `resolve` is gated; archiving is never refused for findings or conflicts. "Resolving" used wherever the gate is described, defined in Terms; step 16 rewrites SKILL.md's "nothing blocks it". |
| ZO | M2 | Files with no review record undefined; breaks release 1 tests and the compatibility goal | "What the writer keeps": records are kept only with `--session` (which the hook's prefix adds); no record counts as checked; a missing record becomes a baseline of the file as it stands; a pulled change becomes the baseline. Goals list the gates as deliberate changes; Compatibility NFR updated. |
| ZO | M3 | Hooks never implement findings on every message / at session start | New section "The hooks" (summary line, context, prompt notice, status fields, `counts.json` for the 200 ms budget); step 10 builds it; step 11 tests it. |
| ZO | M4 | Consistency subsystem buried inside the staging phase | New Phase 2, "Consistency checking" (steps 7–11, `review.py`, its own exit test), before staging (Phase 3). Non-Goals and roadmap say release 2 is importing and consistency checking. |
| ZO | Minor 1 | Step 5a and CUJ 6 disagree on which check runs | Quick checks while a staging file changes; one full check at approval when the merge confirms a conclusion ("The full check at the gates", skill step 8). CUJ 6 now shows both. |
| ZO | Minor 2 | Core for a `new` staging file undefined | Bundle part 3: the staging file's own problem and staged requirements, conclusions and insights. |
| ZO | Minor 3 | Refusing a merge on pure renumbering | Staged entries use placeholders; the merge refuses only when the effects differ in more than numbers (Alternative G records the old design). |
| ZO | Minor 4 | Every import checked twice; whole source in every check | "One check per import" carries the staging check to the target; `drop` creates no uncovered change; bundle holds cited passages with their paragraphs (whole source under 400 lines; above, a path to the copy). Prototype 2 includes a bundle with source passages. |
| ZO | Minor 5 | OQ2 conditionals remain | Removed from the Overview, Phase 1 step 1 and the decision gate. |
| ZO | Minor 6 | Gate rule restated in seven places, drifting | Stated once in "Gates" (table: command, record consulted, conditions, exemptions); other sections point to it. |
| ZO | Minor 7 | Which file's findings gate a merge | "Gates": the staging file's record only; the target's own state gates the target's own commands. Tested in step 15. |
| ZO | Minor 8 | Staging header field `status` carries nothing | Dropped from the header and `STAGING_HEADER_FIELDS`. |
| IC | 1 (Major) | Stage with placeholders, not final numbers | Adopted: placeholders are item IDs; numbers only in Effects and the receipt; `replace` may change kind with a new placeholder; findings follow it. |
| IC | 2 (Major) | Writer prepares the check; agent only launches the reviewer | Adopted: every writing command with `--session` returns `review`; `findings --record` returns the next one; `review-bundle` kept for `--full`, `--restart` and manual use. |
| IC | 3 (Major) | Settle a finding in the idea, not only in `findings.json` | Adopted: the agent records a `stated` insight with the person's reasoning, `--resolve --entry` names it; the reviewer does not raise a finding such an insight settles. Findings stay local (Devon's decision; Alternative H). |
| IC | 5 (Major) | Mergeability must not get worse; `drop` always works | Adopted: "Mergeable" refuses only a command that adds a refusal; `drop`/`discard` never refused; blocked items listed in Effects and the result. |
| IC | 6 (Major) | Baseline when `checked.md` is missing | Adopted, as Devon chose: baseline from the file as it stands; a pulled change is the baseline; a baseline does not count as a full check. |
| CO | 1 | CUJ 6 contradicts step 5a | As ZO Minor 1. |
| CO | 2 | CUJ 6 counts do not add up | Step 1 lists all thirteen staged entries (insight included); after the person's changes twelve remain; the receipt says twelve. |
| CO | 3 | `replace` cannot change kind | `replace` accepts an entry of another kind headed by an unused placeholder of its prefix; citations rewritten, findings moved, `replaced` returned. CUJ 6 uses it. |
| CO | 4 | Gates change release 1 commands; no `checked.md` unstated | As ZO M2. |
| CO | 5 | "resolve", "close" undefined and overloaded | Background defines closing (`resolve` or `archive`); Terms define "resolving an idea"; findings use "resolve a finding" with `--resolve F-n`, and the gate text says "resolving an idea". |
| CO | 6 | Where directives between staged entries live for `new` | The `Changes` section exists for `new`, headed `Changes`, holding only directives between staged entries. |
| CO | 7 | Merge step 2 compares a file whose header always changes | Merge step 4 compares the recomputed effects with the Effects shown, numbers left out; not bytes. Test reworded. |
| CO | 8 | After CUJ 8's refresh, the uncovered-change gate is not addressed | The refusal returns `review` for the refreshed file; CUJ 8 starts the check and waits for it; the target's uncovered change does not gate the merge, and the merge then does not count as checked. |
| CO | 9 | Hooks display of findings has no step | As ZO M3. |
| CO | 10 | `review-bundle` result specified two ways | One `review` shape everywhere (`check`, `kind`, `bundle`, `lines`) or `{"running": N}` or `nothing_to_check`. |
| CO | 11 | Stale cross-references in the decision gate | Decision gate rewritten for OQ7/OQ8 with checked step numbers; OQ2 counterfactual removed. |
| DC | B1 | "No two entries contradict" vs recorded contradictions | As ZO B1 (OQ7, decided). |
| DC | M1 | Renumbering unspecified for drops; findings go stale | Placeholders: no renumbering ever; drops leave unused placeholders; findings keyed by placeholder and moved on kind change. |
| DC | M2 | `replace` cannot change kind | As CO 3. |
| DC | M3 | Refused merge leaves an unchecked, possibly unmergeable file | Merge outcomes specified (gates, target closed, effects changed or items blocked, numbers only); blocked items listed and droppable; refusal returns `review`; CUJ 8 shows the blocked path. |
| DC | M4 | Gates make every release 1 idea and fresh checkout unchecked | As ZO M2; `adopt` leaves the adopted change uncovered. |
| DC | M5 | Check liveness and ownership undefined; `--restart` can corrupt | `check.json` records number, kind, session and start time; a check older than 30 minutes is lost; `--record` refuses any N but the running check; `--restart` only for the same session or a lost check. |
| DC | M6 | Permission prompts and output format of the reviewer | "Permissions and output": the skill warns once per session and suggests allowing the two reads; the agent passes only lines in the findings form; the writer refuses malformed lines; `--incomplete` outcome; print mode keeps the gates closed and the agent says so. Prototype 2 measures prompts and format adherence. |
| DC | M7 | Imports checked twice; decisions on findings lost | As ZO Minor 4 and IC 3; a staging file's findings move to the target's record at merge. |
| DC | M8 | Quick check cost and context unbounded | Bundle bound: parts 1–3 bounded by the idea's budget, source part at most 400 lines (else a path to the copy); full bundle above 60% of the file; Prototype 2 measures 300- and 1,000-line ideas; NFR target: a fifth of a full check. |
| DC | M9 | Gates' scope ambiguous | As ZO Minor 7; the "Gates" table names the record consulted per command. |
| DC | m1 | CUJ 6 contradicts 5a and its counts | As CO 1 and CO 2. |
| DC | m2 | "Never waits" untrue at merge | Goal recalibrated: no wait during discussion; waits at the gates named. |
| DC | m3 | Merge step 2 condition always true | As CO 7. |
| DC | m4 | Staging numbers reused | `.imports/counter`; never reused; digest and check record deleted on merge and discard. |
| DC | m5 | Hooks section omits findings | As ZO M3. |
| DC | m6 | Staged `confirmed by` can name someone other than the approver | `confirmed by` on staged entries refused; the merge writes the approver's name into every confirmation (conclusions, `confirm`, accepted risks). |
| DC | m7 | Gate exemptions and new conclusions with `confirmed by` | "Gates" lists confirming exhaustively (including a new conclusion with `confirmed by`) and the exemptions (`archive`, `restore`, ordinary `record`). |
| DC | m8 | Source text reaches the reviewer without the safety rule | Bundle marks passages as data; the standard's quick-check section says so; abandoned staging files listed at session start and by `idea check`. |
| DC | m9 | Concurrent staging files against one target | New paragraph "Several staging files against one target" and a risk row. |
| DC | m10 | Alternatives attributed to Devon | Each "Reason for Rejection" states the trade-off, with "(decided 2026-12-15)". |
| DC | m11 | `.gitignore` handling under-specified | Every writing command ensures `.imports/` and `.review/` are listed, appending once, before writing under them (Data; step 8). |
| ST | M1 | Rejections attributed to Devon | As DC m10. |
| ST | M2 | Malformed P-notation; references to non-headings; P2 clash | Notation defined as `P"<heading>"`; every use names a real heading of `idea-plugin.md` ("The skill", "What is shared and what is local", "The writer: `bin/idea`" with its paragraph); Phase 0 items renamed Prototype 1 and 2. |
| ST | m1 | Stale OQ2 conditional | As ZO Minor 5. |
| ST | m2 | "Closing" vs `resolve` | As CO 5. |
| ST | m3 | CUJ 6 counts | As CO 2. |
| ST | m4 | Step "5a" improvised | Folded into skill step 5; references checked. |
| ST | m5 | Broken list in skill step 6 | One list of five groups; findings next to the entries. |
| ST | m6 | Ambiguous "step n" references | Qualified as "skill step n", "Phase n, step n" or "grammar item n". |
| ST | m7 | Effects example vs specification | Example and specification list the same lines (re-adds, set aside, open conflicts, blocked added). |
| ST | m8 | "Open Questions" holds only decided questions | Kept the heading for the OQ labels; the intro says all eight are decided, and when. |
| ST | m9 | Status and resources say not through EGM | Status line and Additional Resources updated, pointing at `round-2/`. |
| SF | M1 | "Nobody waits" overstated | Calibrated in the Overview, Goals and NFR. |
| SF | M2 | "Never inconsistent unnoticed", "enforce" overclaim | Goal reworded; layers "check"; the section says layers 2 and 3 detect, not guarantee. |
| SF | M3 | "Closing" gated vs archive not | As ZO M1. |
| SF | M4 | "Nothing reaches an idea until approved" | Calibrated to the writer's mechanism and the skill's rule; the bypass stays in Limits. |
| SF | M5 | "Importing only" | Title, Non-Goals, brief and roadmap say importing and consistency checking. |
| SF | M6 | "Two deliberate changes" undercounts | Goals list every deliberate change. |
| SF | M7 | Stale OQ2 conditional | As ZO Minor 5. |
| SF | M8 | CUJ 6 vs the conclusion rule; counts | As CO 1 and CO 2. |
| SF | M9 | Garbled notation | As ST M2. |
| SF | M10 | Consistency model restated in seven places | One normative section; the Overview, Goals, OQ6, Risks and NFR are short pointers. |

## Nits

Applied: ZO n1–n7; IC 4, 7, 8, 10 (adopted as described above); CO 12–19; DC n1–n3; ST n1 (grammar items in section order), n2, n3, n4, n6 (n5: new lists have a blank line before them); SF N1–N14.

Not applied:

*   **IC 9** (route an imported `record` into a new staging file): the refusal with a hint stays. A `record` that silently stages would change what `record` means and could be read as recorded.
*   **IC 11**: the reviewer report itself recommends against it.

## Decisions beyond the editor's instructions

*   **`--session ID`** turns the check record on, and the session-start hook adds it to the prefix. Without it, release 1's tests (which open, record and resolve with no check) could not pass unchanged while every write prepares a check. It also identifies the session that owns a running check. Like `--reconcile`, it guards against accidents only.
*   **A baseline does not count as a full check.** Confirming or resolving still needs a full check after an upgrade or a pull, so release 1 content is examined before the first confirmation.
*   **The writer enforces "last check was full"** for confirming, resolving and merges that confirm, rather than leaving the full check to the skill alone.
*   **Above 400 lines of passages, the bundle names the copy of the source** instead of quoting it, so bundles stay bounded without splitting a check into parts.
*   **`findings --resolve` requires `--entry`**, so every resolution leaves an entry in the idea.
*   **CUJ 6 stages two conclusions**, so that it shows both a conclusion changed into an option and the full check at approval.
*   **Alternatives G and H** were added (placeholders instead of final numbers; committing findings).
