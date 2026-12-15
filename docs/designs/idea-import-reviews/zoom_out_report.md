# Stage 5: initial zoom-out review of idea-import.md

Reviewers: egm-zoom-out (zoom-out-standard) and egm-inventive-catalyst (Mode: REVIEW), run in parallel on e053540.

## Zoom-out

## Zoom-Out review: `idea-import.md` (release 2)

*   **Reviewer:** Skeptical Architect (Zoom Out Goldfish), Mode: REVIEW
*   **Target:** `docs/designs/idea-import.md` (full file)
*   **Standard:** `zoom-out-standard.md`
*   **Baseline read:** `idea-import-brief.md`, `idea-plugin.md`, `idea-grammar.md`, `docs/roadmap.md`, and the release 0.1 writer code (`plugins/idea/lib/idea/store.py`, `apply.py`, `digests.py`, `bin/idea`).

### Context sufficiency (§0)

Passes. The objective (turn transcripts and wiki pages into idea entries, with source provenance, after the person reviews) and the motivation (retyping does not happen; noisy bulk input damages an append-only file) are clear and match the brief. The design stays inside the brief's scope (importing only, storage-agnostic, no fetching, never an imported conclusion without a person).

### Overall verdict

The core architecture is sound and simple: the agent does judgment, the writer does mechanics, an import is an ordinary report, and the new writer surface is small. The findings cluster around the **approval machinery** (mandatory preview gate, token, preview files on disk, a second `open` path), which is more machinery than the root problem needs and, as written, breaks a stated goal and one of its own CUJs.

---

### Findings

#### 🟡 Major 1: The mandatory-preview gate breaks the "Release 0.1 keeps working" goal

*   **Scope:** "Imports must be previewed" (Technical Plan, writer); Q3; Goals: "Every release 0.1 command, report and file stays valid"; NFR "Release 0.1 compatibility".
*   **Discrepancy:** Release 0.1 accepts a plain `record` of a report with an `imported` insight or assumption and no preview (the skill uses it for a single quoted claim; Q3 admits this). Release 2 makes the writer refuse that same report without `--expect`. So a release 0.1 report no longer stays valid, contradicting the Goal; and the NFR only carves out tests about *kinds* (Q1), not this behaviour change, so either release 0.1 tests break or none cover it.
*   **Simplicity rationale:** The gate buys little. Q4 already concedes the writer cannot prove the person approved: the same agent runs `preview` and then `record --expect` back to back. Release 0.1 handles the analogous case (`--reconcile`) as "a guard against accidents, not a security boundary" (P"Recording a report") and keeps the decision rules in the skill. Forcing the writer to detect "is this an import" couples the writer to a workflow rule.
*   **Fix:** Pick one and state it. Preferred (simplest): keep `--expect` as an *optional* staleness guard (refuse on mismatch when given), and make "an import is previewed and approved first" a skill rule, like confirm/priority in release 0.1 (Q3's spirit without the size threshold). If Devon keeps the gate, rewrite the Goal and NFR to say honestly that single-claim imports without a preview are no longer accepted, and add a test for it.

#### 🟡 Major 2: `open --report` has no `--reconcile`, so CUJ 6 cannot be applied as written

*   **Scope:** "`open --report - --expect TOKEN`"; Phase 2 item 7; CUJ 6 steps 4–6; skill step 9.
*   **Discrepancy:** CUJ 6's approved report carries a `priority` note (Devon's "really a must" change) and a `confirm` promoting the decision to a conclusion. G§10 "Who may send what" accepts both only in a reconciling report. `preview --new` takes `[--reconcile]` and the token hashes `reconcile`/`plain`, but `open --report` is specified with only `--report -` and `--expect`. Either the report is refused, or the token never matches a `--reconcile` preview.
*   **Simplicity rationale:** For a brand-new idea there is nothing in the file to have "not read"; the reconcile distinction is meaningless there. Exposing it as a flag on both `preview --new` and `open` is surface with no value.
*   **Fix:** State that a report given to `open --report` (and to `preview --new`) is always treated as reconciling; drop `--reconcile` from `preview --new` and from its token. Add a CUJ 6 writer test that includes the `priority` note and the `confirm`.

#### 🟡 Major 3: Preview files on disk, with a retention policy, are speculative

*   **Scope:** "On success it writes two files to `<data folder>/previews/`"; "Preview files … deletes preview files older than 7 days, and keeps at most the 20 newest"; Data table; Phase 2 items 6 and 8 ("Preview folder pruning").
*   **Discrepancy / rationale:** The person reviews in chat (skill step 7: the agent shows the numbered review). The files land in the hidden plugin data folder, are "not needed to apply", and require a new folder, atomic writes, a diff format, and a pruning policy with two magic numbers plus tests. Nothing in the brief or the Problem asks for files the person opens outside the conversation. This is a second output channel added for a speculative need, and it duplicates the structured summary the JSON already returns.
*   **Fix:** Drop the files and pruning for release 2. If the person needs the full text, return the unified diff in the JSON result (or behind a `--diff` flag) and let the agent show it on request. Revisit files only if Phase 4 shows that reviews in chat are not enough. If kept, drop the retention numbers from the design (an implementation detail) and say only "bounded and pruned".

#### 🟢 Nit 4: Two parallel new-idea paths (`preview --new` and `open --report`) double the writer surface

*   **Scope:** `preview` table second row; "`open --report - --expect TOKEN`"; token rules for `--new` (next idea ID, title, problem, resolves_into, budget).
*   **Rationale:** Every `open` argument is repeated on `preview --new` and fed into a second token recipe. The goal "opens it once the person approves" justifies an atomic open-with-report, so this is defensible, but the design does not weigh the simpler path (open an empty idea on approval of title/problem, then import into it as an existing idea, `record --expect`), whose only cost is an empty idea when the person walks away (which `archive` already handles).
*   **Fix:** Add this as an alternative considered with its reason for rejection, or adopt it and remove `preview --new`, `open --report` and the second token recipe.

#### 🟢 Nit 5: `preview`/`preview_new` should share `record`'s code path, not sit beside it

*   **Scope:** Phase 2 item 6 (`preview(…)`, `preview_new(…)`, `token(parts)`); "does everything `record` does except write".
*   **Reuse check:** `store.record` is already parse → `writing()`/`Session.load` (outside-change check) → `apply.apply_report` (pure, returns a new idea and a `Result`) → `Session.save`. `digests.sha256` already exists. Separate `preview` functions recreate that sequence, and Phase 2's test "its summary matches what `record --expect` then writes" exists only to catch the drift this split invites.
*   **Fix:** Describe preview as `record` with the save skipped (one internal function with a `write` switch), and build the token with `digests.sha256`. The equality test then becomes a cheap regression check rather than the only guard.

#### 🟢 Nit 6: Altitude drops in the Technical Plan

*   **Scope:** "The token is the SHA-256, in hex, of these parts, each followed by a newline"; the full `preview` JSON example with every field; G§9/G§10 EBNF fragments; Phase 1 `IMPORTED_KINDS = {…}`, `NOTES["also in"]`, `difflib.unified_diff`.
*   **Rationale:** The architecture section needs "the token binds the report, the idea's exact state, the reconcile mode and the date"; the byte recipe and the exhaustive JSON belong in the implementation plan or the code. The EBNF is fine because the grammar is normative, but the hash recipe is not an interface anyone else implements.
*   **Fix:** Keep the token's *meaning* in the Technical Plan; move the byte layout and the full JSON example to Phase 2 item 6 (or the code). Keep only the fields the skill's review groups actually consume.

#### 🟢 Nit 7: `also in` accumulating contradicts G§3's general note rule

*   **Scope:** "Changes to the grammar" item 2 ("Several may accumulate; each is a record, and none replaces the provenance").
*   **Rationale:** G§3 says "Each note kind on an entry is a history of its own: the latest one counts, and earlier ones stay as a record." `also in` is the first note where every instance counts. Small, but an unstated exception in the normative grammar.
*   **Fix:** Add a sentence to the G§3 Notes paragraph in the grammar change: "except `also in`, where every note counts".

#### 🟢 Nit 8: Roadmap update is incomplete

*   **Scope:** Phase 3 item 12 ("The roadmap: release 2 is importing; the EGM reviewer for idea files moves to release 3"); Non-Goals last bullet.
*   **Discrepancy:** The roadmap's release 2 line says "Imported claims enter as insights or assumptions, never conclusions", which Q1's recommended answer changes. And the roadmap's release 3 is "a reviewer of the plugin's own, only if EGM no longer fits"; the brief says the EGM reviewer "moves to a later release", not specifically release 3.
*   **Fix:** In item 12, also rewrite the release 2 line to match Q1 as decided, and either say "a later release" (as the brief does) or state how the moved item relates to the existing release 3 item.

#### 🟢 Nit 9: The 25-entry split is a fixed number before Phase 0 has run

*   **Scope:** Skill step 5 ("more than 25 entries"); Risks table; Phase 0 P1 ("calibrates … the 25-entry split").
*   **Rationale:** Fine as a placeholder, but the design presents it as settled in the skill and risk table while P1 is the thing that will set it.
*   **Fix:** Mark it "to be set by P1" where it appears, so the Phase 0 results correction is not missed.

---

### Not flagged (checked and judged proportionate)

*   **Q1 widening `imported` kinds:** addresses a real loss of structure; keeps the brief's one hard rule (never a conclusion without a person).
*   **`cite` / `also in`:** a real need for repeated sources; small, additive, no new identifiers. Alternative E (Sources section) is correctly deferred.
*   **Q4 hook alternative:** correctly not recommended; P2 is conditional.
*   **Alternatives A–D:** correctly rejected; reuse of the report format is the right call.
*   **Subagent rule:** consistent with release 0.1.

## Inventive catalyst

## Inventive Catalyst review: idea-import.md (release 2)

Mode: REVIEW. Persona: Inventive Catalyst Goldfish (TRIZ). Target: `docs/designs/idea-import.md`, read against the brief, `idea-plugin.md` and `idea-grammar.md`.

### Contradiction check

There are real contradictions in the design, so a "No false compromise detected" verdict does not apply. The core architecture holds up: the agent judges, the writer does the mechanics, a preview runs before apply, and a token guards against stale approvals. It avoids the obvious false compromises that Alternatives A to D name. The findings below cover the places where the design accepts a trade-off as a fixed law when a known pattern removes it, or treats a failure signal as something to record rather than act on.

---

### 🟡 Major 1: Q4, approval is "asked for, not enforced", because a hook "puts a Python start on every Bash call"

*   **Affected scope:** Open Questions Q4; Risks row "The agent applies without asking" (residual: "The writer cannot prove the person approved").
*   **False compromise:** Q4 treats enforcement and cost as a fixed trade-off. Enforcement needs a PreToolUse `ask` hook on every Bash call; without that hook there is no proof of approval. The only channel considered is the agent's tool call. But release 0.1 already runs a **UserPromptSubmit** hook on every message the person sends (P"Hooks"). It is the one channel that only the person can drive.
*   **Proposed resolution (Inversion + Intermediary):** turn the flow around, so that approval arrives through the person's own message instead of the agent's command:
    *   The review ends with a short approval phrase that includes a token prefix, for example `approve 3f9a`.
    *   The existing `prompt` hook spots that phrase in the person's message and writes `<data folder>/approvals/<token>`.
    *   `record --expect` and `open --report` refuse a token that has no approval file.
    *   The agent cannot type the person's message, so the writer can now prove that the person approved. Q4's residual risk is gone, and no PreToolUse hook on Bash is needed. P2 in Phase 0 shrinks to checking that the prompt hook sees the text exactly as the person typed it.
*   **Secondary liabilities:**
    *   The person types or pastes a token fragment, which adds friction. A short prefix plus the selected idea is enough to identify the token.
    *   The prompt hook does one more substring test. It already starts Python on every prompt, so there is no new process.
    *   Approval files need the same pruning as previews.
    *   "The hooks are unchanged" stops being true.
    *   In non-interactive or auto modes, the person has to type the phrase. That is the point of the change.

### 🟡 Major 2: An imported requirement defaults to `must`, and the design lists this as a residual risk

*   **Affected scope:** Risks row "The agent upgrades kinds" (residual: "A requirement imported as `must` by default when the source gave no priority"); Matching, step 4 ("a priority other than the one the source states").
*   **False compromise:** Two rules pull against each other:
    *   G§3 makes a missing `priority` note mean `must`, the strongest rung.
    *   G§10 says that every priority records a person's decision.
    *   Together they leave two paths. An import either writes priority notes, which the grammar counts as the person's decisions, or it omits them, which silently upgrades every requirement to `must`.
    *   The design accepts the silent upgrade as residual. It also leaves unsaid whether a priority stated in the source counts as a decision (CUJ 6's "two as preferences" needs `should` notes).
*   **Proposed resolution (Preliminary Action at the writer):** For a new requirement with `imported` provenance, the writer requires an explicit `priority` note: no default.
    *   The note's reason cites the passage ("as stated: 'would be nice', 00:21:05").
    *   The preview puts each imported priority under "your decisions", so G§10 still holds and the person approves it.
    *   This turns a judgment-only risk into a rule the writer enforces, and it settles how source-stated priorities fit the G§10 decision rule.
*   **Secondary liabilities:**
    *   It adds one more line per imported requirement against the budget.
    *   It adds a small grammar exception (a priority note becomes mandatory on one provenance and kind).
    *   It adds more items in the decisions group of the review.

### 🟡 Major 3: The 25-entry split trades atomicity for a short review

*   **Affected scope:** The import step by step, step 5 ("splits the source into parts … imports each part as its own previewed report"); the Risks row on noise.
*   **False compromise:** The design couples the size of a review to the size of a write. Splitting a long source into separately applied reports means:
    *   Part 1 is written before parts 2 and 3 are reviewed. A claim from part 1 that is withdrawn or overturned later in the meeting is already a permanent entry, and entries are never edited.
    *   Questions answered in a later part get reopened or answered in separate passes, with a History trail for each.
    *   The person approves several times, and the "left out" list and the decisions are spread across parts.

    The writer has no limit to work around. The NFR already targets a 50-entry preview in under 1 s.
*   **Proposed resolution (Segmentation of the review, not of the write):** Keep one report, one preview, one token and one apply.
    *   Page the review: the agent presents groups or source sections in turns, and the person approves each page.
    *   Revisions re-preview the whole report.
    *   A split into separate reports stays only for the context limit (the Risks row "A large source exhausts the agent's context"), and the extraction runs over the whole source first, so later withdrawals are known.
*   **Secondary liabilities:**
    *   One token covers more change, so a concurrent edit (CUJ 8) invalidates a longer review.
    *   A larger diff file.
    *   The skill has to track which pages the person has approved.

### 🟡 Major 4: A contradiction is left as passive information when the move is declined

*   **Affected scope:** CUJ 7 step 6 ("shows the contradiction … as information, so it stays visible until someone settles it"); the Risks row "Contradictions pile up unresolved" (residual "—").
*   **False compromise:** The design treats the conflict between an imported claim and a confirmed conclusion like a log line. `idea check` lists it, but nothing carries it forward:
    *   Nothing has an owner.
    *   No stall signal or open count picks it up.
    *   Closing does not list it.

    The residual "—" overstates the mitigation. CUJ 7 even names the open work ("the page's claim is not yet checked"), but the design records nowhere that it is open.
*   **Proposed resolution (Blessing in Disguise):** When the person declines the move, the skill proposes a new open question as a byproduct, for example "Does CN-1 still hold, given I-3 (vendor now sends Retry-After)?", linked to both entries.
    *   The unchecked claim then joins the question workflow the idea already has: open counts, the session-start listing, closing's "questions left open", and stall signals.
    *   The question can be settled later with `answer`, or reopen the conclusion through a normal move.
*   **Secondary liabilities:**
    *   More open questions per import.
    *   The person may decline those as well, so the review has to offer this as an option, not apply it by default.
    *   Slight duplication between the `contradicts` link and the question.

### 🟢 Nit 1: The token includes "today's date", so an approval goes stale at midnight

*   **Affected scope:** Previewing and applying, the token ("It binds an approval to one report against one state of the idea on one day").
*   **False compromise:** The date is in the token only because dates are rendered at apply time. An approval made at 23:58 and applied at 00:01 is refused, even though nothing the person reviewed has changed.
*   **Proposed resolution (Preliminary Action):** Fix the date when the preview is made: `preview` records its date, and `record --expect` renders with that date (it is already part of the token) instead of the clock. The preview file then stays byte-identical to what is written.
*   **Secondary liabilities:** A History date can be a day earlier than the actual write. That is acceptable, because the date means "when decided". The writer also needs a date override path, which tests already have through `IDEA_TODAY`.

### 🟢 Nit 2: A refusal after a concurrent change costs a full round trip

*   **Affected scope:** CUJ 8; `--expect` on `record`.
*   **False compromise:** On a token mismatch the writer only refuses. The agent then previews again and works out the difference from the approved version itself.
*   **Proposed resolution (Blessing in Disguise):** On a mismatch, `record --expect` previews the same report against the new state in the same call and returns:
    *   the new token;
    *   the new summary;
    *   a delta against the approved summary, carried in the preview file (for example, a new number, a reopened question no longer reopened).

    The skill shows the delta to the person and asks for approval again.
*   **Secondary liabilities:** The refusal result gets bigger. The writer must keep the previous summary, which it can read back from the preview folder by the old token, so the preview folder becomes a soft dependency of apply.

### 🟢 Nit 3: Keeping document names consistent is left to the skill alone

*   **Affected scope:** The Risks row "Document names drift between imports" (residual "—"); Alternative E.
*   **False compromise:** The design sees only two choices: Sources-section identifiers, which are too heavy, or the skill's own discipline, which nothing checks.
*   **Proposed resolution (Preliminary Action / Self-Service):**
    *   `preview` returns `"sources"`: the distinct document names already in the idea's provenances and `also in` notes, so the agent reuses one of them.
    *   The preview also warns when a new document name differs from an existing one only by case, a path prefix or punctuation.
    *   This needs no new identifier and no new grammar.
*   **Secondary liabilities:** A false-positive warning for sources that really are distinct but have similar names. Preview also has to scan every note.

### 🟢 Nit 4: "Sources that change or disappear" is accepted with no cushion

*   **Affected scope:** Risks, the row "Passages that cannot be found".
*   **False compromise:** The design treats a timestamp or heading passage as the only possible locator. When a wiki page is edited or a transcript is re-cut, the locator points nowhere.
*   **Proposed resolution (Beforehand Cushioning):** The standard asks the passage to include a short verbatim anchor phrase, a few words in quotes, next to the timestamp or heading. A reader can then still search for the words after the source has moved. This fits the existing free-text `passage` with no grammar change.
*   **Secondary liabilities:**
    *   Slightly longer provenance lines.
    *   It brushes against the NFR "No source content outside the idea". This is a few words, already implied by the entry itself.
    *   The anchor must avoid ` · ` and `, ` in the document part. The passage only forbids ` · `.
