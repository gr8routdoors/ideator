# Stage 7: critic review of idea-import.md (FeatureRange, lines 1–359 of e053540)

Reviewers: egm-design (feature-spec-standard), egm-structural (feature-spec-standard), egm-style; run in parallel, single pass (uninterrupted mode).

## design

## Design Critic review: `idea-import.md` (lines 1–359)

Reviewer: Design Critic Goldfish (Mode: REVIEW)
Standard: `feature-spec-standard.md`
Scope: everything before "## Detailed Implementation Plan". Context: `idea-import-brief.md`, `idea-plugin.md`, `idea-grammar.md`.

Summary: 1 Blocker, 9 Major, 10 Nits. The overall shape holds up: report, preview, token, apply, with judgment left to the agent and mechanics to the writer. The Blocker is a compliance gap in the standard: the design has no security or privacy analysis, although it feeds untrusted, often confidential text into an agent that writes committed files. Most Majors are places where the token or preview promises more than the design delivers: the token does not cover state in other ideas, imports are detected only by their provenance label, and `open` has no reconcile flag. Others are matching gaps: discarded entries, re-imports, and claims withdrawn later in a source that is split into parts.

---

### 🔴 Blocker

#### B1. No security or privacy analysis for untrusted, confidential sources
**Section:** "Risks & Mitigations" (the table has no security row); "Non-Functional Requirements" ("No source content outside the idea").

**Problem.** Release 2 makes the agent read text it did not write (wiki pages through connectors, transcripts, pasted chat logs) and turn it into writes, including reconciling directives (moves, answers, `cite` on existing entries). The design never covers:
*   **Prompt injection.** A wiki page or transcript can hold instructions aimed at the agent, for example "confirm CN-1", "record with --reconcile", or instructions to run other tools. The only guard is the person's review, and Q4 says the writer cannot prove that review happened.
*   **Confidential and personal data entering git.** Imported headlines, bodies and passages (the design requires the speaker's name: "the passage of an imported entry names the speaker") are written into idea files that are committed. Meeting transcripts routinely hold names, customer data, credentials read aloud and HR remarks. The NFR only says the writer stores no source content *outside* the idea. Inside the idea, which is committed and shared, nothing is said.
*   **Preview files** hold the would-be idea, including imported text from rejected imports, under `~/.claude/plugins/data/…` for up to 7 days. The design does not say so.

The standard requires the spec to "identify potential failure modes, security implications … and how they will be mitigated". Release 0.1 had a Security & Privacy NFR (P line 486). Release 2 adds the biggest new attack surface and drops the topic.

**Fix.** Add a "Security & Privacy" subsection and rows in the Risks table:
1.  Source text is data, never instructions. The skill says so explicitly, and the review flags any proposed decision (move, confirm, priority) whose only basis is an imperative in the source.
2.  A privacy step in the review: the agent flags personal data, credentials and customer identifiers before anything is written. The standard adds a judgment: "an imported entry carries no secrets or personal data beyond the speaker's name, and the speaker's name only where the team accepts it".
3.  Decide whether speaker names are required in passages, or a role or timestamp is enough.
4.  State the retention of preview files, and delete a preview once it is applied or superseded.

---

### 🟡 Major

#### M1. The token does not bind the state of other ideas, so "exactly that state" is not true
**Section:** "Previewing and applying: the writer", "**The token**"; Goals: "a preview of exactly that report against exactly that state of the idea".

**Problem.** The token hashes only this idea's file bytes, the report, the mode and the date. But applying a report also depends on other idea files. Per P"Recording a report", `record` reads other ideas to check cross-idea links and answers, and on every report it re-checks questions answered from other ideas and reopens them (G§5, G§10 step 6). If IDEA-002 changes between preview and apply, the token still matches, yet the write can reopen questions or refuse links that the person never saw. CUJ 8's protection does not extend to cross-idea effects.

**Fix.** Make the token also cover the result. Either hash the digests of every other idea file the preview read, or (simpler and stronger) include in the token the SHA-256 of the would-be file. `record --expect` recomputes the result under the lock and refuses unless its bytes match the preview's. That also covers the date, and any future input the design forgets.

#### M2. "Imports must be previewed" can be bypassed by choosing a different provenance
**Section:** "**Imports must be previewed.**"; Goals: "The writer applies an import only with the token…"; Q3.

**Problem.** The writer recognises an import only by the `imported` label or a `cite` directive. An agent that records transcript claims as `stated` (or `derived`) skips the preview entirely. The new G§3 wording ("A claim taken from a person speaking in a recorded source is `imported`, not `stated`") is a judgment that the writer cannot check. So the Goal, which is phrased as writer-enforced, is enforced only by convention, and the Risks table does not list this bypass.

**Fix.** Reword the Goal to say what is actually enforced: "a report that declares an import must be previewed". Add a Risks row ("source claims recorded as `stated` to skip review") with these mitigations: the standard's judgment, the fresh-reader check, and a skill rule that any report built from a document goes through preview.

#### M3. Q3 breaks the stated release 0.1 compatibility goal
**Section:** Goals: "Every release 0.1 command, report and file stays valid"; Q3; NFR "Release 0.1 compatibility".

**Problem.** In release 0.1, `record` accepts a single `imported` insight without any preview (P line 66: "the agent can still record a single claim from a document with `imported` provenance"). With Q3's recommended answer, that report is refused. The Goal says every release 0.1 report stays valid. The NFR lists only Q1 tests as changing, not tests or workflows hit by Q3.

**Fix.** Either narrow the Goal ("every release 0.1 file stays valid; reports with `imported` provenance now need a preview"), and list the release 0.1 tests and skill text that change with Q3, or take Q3's alternative for single-entry imports.

#### M4. Mixed plugin versions on one team: release 0.1 cannot read release 2 files
**Section:** Goals ("Release 0.1 keeps working"); "Changes to the grammar"; NFR.

**Problem.** Compatibility is covered in one direction only. Idea files are committed and shared. A teammate still on `v0.1.0` who pulls a file holding `*also in:*` notes, or an imported `R`/`Q`/`O`/`RK`, gets failures: invariant 1 (a note-line §9 does not know), and `parse_report` or `check` rules that refuse those imported kinds. Their session-start hook and `idea check` then flag shared files, and their writer refuses to record. The plugin has a version (`0.1.0`), but the design has no rollout or version-skew section.

**Fix.** Add a rollout note covering these points:
*   whether files record a grammar version;
*   whether the release 0.1 writer must be tolerant of unknown note lines, which would mean a 0.1.x patch;
*   or else state plainly that the whole team must upgrade together.

Add a Risks row for it.

#### M5. `open --report` has no `--reconcile`, but CUJ 6 needs reconciling directives
**Section:** "**`open --report - --expect TOKEN`**"; CUJ 6 steps 5–6.

**Problem.** CUJ 6 applies these to a new idea through `open`:
*   a move (I→CN, promoted);
*   `confirm`;
*   a `priority` note on a new requirement.

All three are on G§10's "Who may send what" list and need a reconciling report. `preview --new` takes `[--reconcile]`, and the token includes `reconcile`/`plain`, but `open` is given only `--report` and `--expect`. As specified, either CUJ 6 is refused, or `open --report` silently reconciles (and the token computed "as for `preview --new`" has no flag value to use).

**Fix.** Specify `open --report - [--reconcile] --expect TOKEN`. Alternatively, state that a report given to `open` is always reconciling, since a new idea has no prior content to protect, and that its token uses `reconcile`. Update CUJ 6 to match.

#### M6. Imported requirements default to `must`, and source priorities are recorded as person decisions
**Section:** Q1; matching table row "says something new"; step 4 "a priority other than the one the source states"; Risks row 2 residual.

**Problem.**
*   G§3 says "No [priority] note means `must`". An imported requirement whose source gave no priority therefore enters at the strongest priority. That drives `meets`/`fails` and the "conclusion fails a standing must" warning. The Risks table admits this only as a residual and does not mitigate it.
*   Recording the source's stated priority means a `priority` note, which G§10 treats as "a person's decision". The skill would write person-decisions that the person never made.

Q1 justifies opening `imported` to requirements by "the person's review". But the default for an un-reviewed priority is the most consequential value.

**Fix.** For imported requirements, require an explicit priority line in the report (the writer refuses an imported `R` without one), or default imported requirements to `should`. Separately, define whether a priority taken from a source is a person's decision. If it is not, the note needs a form that says "as stated in source" rather than recording a person's decision.

#### M7. Matching ignores discarded and set-aside entries, so killed options come back silently
**Section:** "The import, step by step", step 4 ("For each claim, against the standing entries"); matching table.

**Problem.** Matching runs only against *standing* entries. A source that re-proposes an option killed into `Discarded`, or restates an invalidated assumption, matches nothing. It is then filed as "something new": a fresh option or assumption with no link to the history that rejected it. In a long-running idea this is the most likely failure, because later meetings re-litigate old ground. It is exactly the drift the Problem section names ("Sources drift from the idea").

**Fix.** Add a row to the table for "says what a discarded or set-aside entry said". The agent proposes it under "your decisions" and shows the original reason for discarding it. If the person wants it back, it becomes a new entry that cites the discarded one, for example with `rests on` or prose. Add a standard judgment for "revives a discarded entry without saying so".

#### M8. A source split into parts loses claims withdrawn later in the source
**Section:** step 5 ("If the report would add more than 25 entries, the agent splits the source into parts … and imports each part as its own previewed report"); Risks row "A large source exhausts the agent's context".

**Problem.** Step 3 leaves out "what was withdrawn in the source". If the source is split by time or section and each part is imported and approved in turn, a suggestion made at minute 10 and withdrawn at minute 50 is filed and approved in part 1 before part 2 is ever read. The same happens to questions answered later in the meeting. Entries are never edited (G§10), so the damage is permanent. This is the noise the design exists to prevent.

**Fix.** Read and extract claims over the whole source first. Subagents can do this per segment, followed by a whole-source reconciliation pass. Split only the *report* into batches of 25 or fewer for review, never the reading. State the order: extract globally, then match, then batch.

#### M9. Re-imports are not idempotent, and rejected items come back
**Section:** Non-Goals ("A second import of a changed source is an ordinary import"); step 4; "Noise stays out, visibly".

**Problem.**
*   Importing the same or an updated source again matches its claims against entries whose own provenance is that source. The table then proposes `cite` on an entry citing the source it came from, or duplicates.
*   The "left out" list and the person's rejections are not stored anywhere, so every re-import asks the person to reject the same jokes, asides and dropped questions again. Each extra round is another chance for noise to slip through.

**Fix.** Add a skill rule: when matching, a claim whose passage is already the provenance or an `also in` of an entry is "already imported" and is skipped. Decide whether rejections are recorded. A minimal option is a line in the review summary noting that an earlier import of this document exists, with the date found in provenance.

#### M10. A declined undercut leaves a contested answer showing as settled
**Section:** CUJ 7 steps 4–6; Risks "Contradictions pile up unresolved" (Residual "—"); Goal "Answers the source undercuts are reopened".

**Problem.** When the person declines the move, Q-1 stays resolved by a conclusion that a standing entry contradicts. The only signal is an *information* item in `idea check` (G§4). Session start shows warnings, not information items (P line 293), and nobody runs `check` routinely. That is exactly "The idea keeps showing the old answer as standing", the Problem the release sets out to solve. The Residual "—" overstates the mitigation.

**Fix.** Promote one case to a *warning* in `idea check` and session start: a standing entry `contradicts` an entry that answers a resolved question. This is a small change to the G§4 list. At minimum, set the Residual to "contradictions visible only on `idea check`".

---

### 🟢 Nits

1.  **Risks table, row 2: "Imported CN refused (invariant 10)".** Invariant 10 requires `confirmed by` on an imported CN; it does not refuse one. The refusal is the parser rule (P line 568). Correct the attribution. Likewise "refuses imported CN and D" in "Who implements": `D` is never addable at all.
2.  **`also in` vs note semantics.** G§3 says "Each note kind … the latest one counts". `also in` is cumulative. Say explicitly that `also in` is the exception, so `check` and readers do not treat only the latest as current.
3.  **`cite` precondition "a live entry".** "Live" includes discarded and set-aside entries. Quietly corroborating a discarded entry hides a revival (see M7). Require *standing*, or route it to "your decisions".
4.  **`cite` in non-reconciling reports.** G§10 reserves for reconciling reports the directives that "change what is already in the file". `cite` changes an existing entry's tail, and judging "says the same" needs the entry read. Either require `--reconcile`, or justify the exception in more words than "does not record a decision".
5.  **`merge` drops `also in`.** G§5 merge drops the removed entry's tail, so its corroborating sources are lost. Either carry `also in` notes over to the kept entry, or note it as a limit.
6.  **Promoting an imported decision is a counted move.** CUJ 6 ("promoted to a conclusion with `confirm`") makes a brand-new idea start with `movements: 1` and a History row, which feeds thrash and stall signals. Note this, or exclude same-report promotions of new entries from `movements`.
7.  **Preview JSON lacks what the review needs.** CUJ 7 step 2 says the preview shows "that CN-1 is confirmed by Devon". `moved` items have no `confirmed` field. Add `"confirmed_by"` to each `moved` item so the agent does not have to infer it.
8.  **Date in the token.** An approval that crosses midnight is refused with "IDEA-001 has changed since the preview", which is misleading. Give a distinct message for a date change.
9.  **Preview retention is global.** "At most the 20 newest" in a per-user data folder shared across repositories means another project's previews can purge the one the person is about to open. Scope the folder by ideas folder, or by retention per idea.
10. **Document names and pasted sources.** Banning `, ` forces rewording of URLs and titles, which hurts findability. And for pasted text (CUJ 9) the source exists nowhere a later reader can find it, so "precise enough for a reader to find the words" cannot be met. State that limit, or suggest saving pasted sources to a file first. The "<1 s for 1,000 lines + 50 entries" NFR is also unbacked, given that preview reads other ideas and writes a diff. Cite a release 0.1 measurement or mark it as a target.

## structural

## Structural Goldfish review: `idea-import.md`, lines 1–359

*   **Reviewer:** Structural Goldfish (EGM), mode REVIEW
*   **Target:** `docs/designs/idea-import.md`, FeatureRange lines 1–359 (everything before "## Detailed Implementation Plan")
*   **Standard:** `.claude/skills/egm/resources/document_standards/feature-spec-standard.md`
*   **Structural reference:** the release 0.1 design `docs/designs/idea-plugin.md` (the house template this document follows)

### Structure map

```text
H1  Idea release 2: importing sources into ideas
    (metadata bullets, horizontal rule)
H2  Overview
H2  The Problem
H2  Goals
H2  Non-Goals
H2  Open Questions               (Q1–Q4)
H2  Critical User Journeys (CUJs)
H3    CUJ 6 … CUJ 9
H2  Technical Plan (Architecture)
H3    What changes / Changes to the grammar / Previewing and applying: the writer /
      The import, step by step (the skill) / The idea standard /
      Who implements each part / Data
H2  Risks & Mitigations
H2  Alternatives Considered
H3    Alternative A … E
H2  Non-Functional Requirements
```

Heading levels nest correctly (H1 → H2 → H3, no skipped levels), sections are in the same order as the release 0.1 design, and every section the standard names is present: Problem Statement, Goals & Non-Goals, Proposed Architecture, Alternatives Considered, Risks & Mitigations. Tables have consistent column counts and code fences are closed. No Blockers. The findings below are about gaps against the standard's Risks & Limits and Alternatives rules, cross-references that point at things that are not there, and drift from the release 0.1 template.

### Findings

#### 🟡 Major 1: Non-Goals cite a roadmap change that the roadmap does not contain

*   **Where:** Non-Goals, "**An EGM reviewer made for idea files.** … the roadmap moves the item to release 3." Also Open Questions Q1.
*   **Problem:** `docs/roadmap.md` still lists "An EGM reviewer or standard made for idea files" under **Release 2**. Its Release 3 holds a different item ("A reviewer of the plugin's own, only if EGM no longer fits"). The same Release 2 roadmap entry also says "Imported claims enter as insights or assumptions, never conclusions", which is the rule that Q1's recommended answer replaces. The brief only says the reviewer "moves to a later release".
*   **Rationale:** A fresh reader who follows the reference finds the opposite of what the document says, and the roadmap still states the rule that Q1 overturns. The design and its companion documents disagree about scope.
*   **Fix:** Reword to "this design moves the item to release 3; the roadmap is updated in Phase N", and add that roadmap edit to the implementation plan. Include the Release 2 bullet's "insights or assumptions" wording, which depends on Q1. Alternatively, update the roadmap before review.

#### 🟡 Major 2: The Additional Resources and Future Improvements sections are missing; ADR-011 is cited without a location

*   **Where:** The end of the FeatureRange (after "## Non-Functional Requirements"). Also Q1: "from ADR-011". Also Alternative E: "Revisit if names prove long or inconsistent."
*   **Problem:** The release 0.1 design ends its spec part with `## Additional Resources` and `## Future Improvements`, followed by a horizontal rule. This document has neither. As a result:
    *   ADR-011 is named with no path or repository.
    *   EGM, the brief's review requirement and the review-report folder are not linked.
    *   Deferred items have no home. Examples are Alternative E's "revisit" and Q4's rejected hook.
*   **Rationale:** The document's own header says it "builds on" `idea-plugin.md`, so readers expect the same skeleton. Cited sources need to be findable. Deferred work needs to be tracked somewhere, or it gets lost.
*   **Fix:**
    *   Add `## Additional Resources`: the grammar, the brief, ADR-011 (with the TinkerBuild path from P"Additional Resources"), EGM, and `docs/designs/idea-import-reviews/`.
    *   Add `## Future Improvements`: a link to the roadmap, plus the deferred items (a Sources section, an approval hook, a source watcher).
    *   Put both before the rule that precedes the implementation plan.

#### 🟡 Major 3: Non-Functional Requirements leave out security, rollback and mixed-version categories

*   **Where:** "## Non-Functional Requirements"
*   **Problem:** The release 0.1 NFRs cover Security & Privacy, Performance, Concurrency, Platforms, and Rollout & Rollback. This section has only four bullets: backward test compatibility, preview cost, "no source content outside the idea" and Python version. Missing:
    *   **Forward compatibility and rollback.** Release 2 writes things a release 0.1 writer rejects under G§11 invariant 1 or the G§3 rule: `also in` notes, and imported `R`, `Q`, `O` and `RK` entries. On a shared repository, a teammate still on v0.1.0 fails `idea check` on, or refuses to write to, any idea that release 2 has touched. Downgrading the plugin leaves files it cannot read.
    *   **Security & Privacy.** Passages, speaker names and quoted claims from connector-read sources, which may be private, are written into committed idea files. Preview files hold the would-be idea in the data folder.
    *   **Concurrency.** `preview` "takes the lock only to read", and `--expect` recomputes the token under the lock. This needs stating here, as release 0.1 states its lock rule.
*   **Rationale:** The standard requires the spec to "explicitly call out its own constraints … security implications". The release 0.1 template sets a labelled checklist that this section drops.
*   **Fix:** Add labelled bullets for Security & Privacy, Concurrency, Platforms, and Rollout & Rollback / Compatibility. State the forward-compatibility rule explicitly, for example "files touched by release 2 need release 2 to write; release 0.1 reports invariant 1 errors". Use the release 0.1 label style (`**Label**:`).

#### 🟡 Major 4: The Risks table has no security row and no mixed-version row

*   **Where:** "## Risks & Mitigations"
*   **Problem:** The eight rows cover agent quality, approval staleness, context size and naming drift. None covers:
    *   confidential or personal content from a source (a transcript's names, a private wiki) being quoted into a git-committed file;
    *   teammates running different plugin versions against the same ideas folder (see Major 3);
    *   a source that the agent misreads as instructions. Transcripts and wiki pages are untrusted text that the agent reads before it drafts writer input.
*   **Rationale:** The standard's Risks & Limits rule names "security implications" and "failure modes" explicitly. A spec that adds an untrusted-input path without a security row does not meet that rule.
*   **Fix:** Add rows for each of the three, with mitigations. Possible mitigations:
    *   the review shows every passage before it is written, and the standard says to quote minimally;
    *   a version floor in the plugin manifest or idea header, or a documented upgrade rule;
    *   the skill treats source text as data, and only the report the person reviewed is applied.

#### 🟡 Major 5: The Risks mitigations cite a rejected alternative and attribute a rule to the wrong invariant

*   **Where:**
    *   Risks & Mitigations, row "The agent applies without asking", mitigation "…; Q4's alternative hook".
    *   Row "The agent upgrades kinds", mitigation "Imported CN refused (invariant 10)".
*   **Problem:**
    *   The Open Questions preamble says "The design below assumes the recommended answer to each". Q4's recommendation is *not* to add the hook, yet the hook is listed as a mitigation in force.
    *   G§11 invariant 10 does not refuse imported conclusions. It requires a `confirmed by` note on them. CUJ 6 ends with exactly such an imported conclusion carrying `confirmed by: Devon`. The "Who implements each part" table ("refuses imported CN and D", "invariants 1, 10") has the same ambiguity.
*   **Rationale:** The mitigation column must describe the design as specified. As written, a reader cannot tell what protects against an unapproved apply, or whether an imported conclusion can exist.
*   **Fix:**
    *   Drop the hook from the mitigation, or move it to Residual as "unless Q4's alternative is chosen".
    *   Reword to "a new entry cannot be an imported CN (G§3); a promoted imported CN needs `confirm` (invariant 10)". Make the "Who implements" row match.

#### 🟡 Major 6: Two Open Question alternatives have no stated reason for rejection

*   **Where:**
    *   Open Questions **Q2**: "*Alternative:* a new supporting entry each time, merged later."
    *   **Q3**: "*Alternative:* require the preview only above a size … and leave smaller imports to the skill."
*   **Problem:** Q1 and Q4 give a concrete cost for their alternatives. Q2 and Q3 state the alternative and then stop. Q2's rationale is only implied by its lead-in ("duplicates the claim"). Q3 gives no reason at all for preferring universal preview over a size threshold, such as the token's role as the only enforcement that a review happened, or the cost of the extra round trip for one-claim imports.
*   **Rationale:** The standard's Alternatives Rule requires that rejected options carry "specific, documented reasons" with "concrete technical or scope trade-offs". Open Questions are where these alternatives live in this document, so the rule applies there.
*   **Fix:** Add a "*Rejected because:*" clause to Q2 and Q3, for example:
    *   Q2: "duplicate entries inflate the file against the budget and need a `merge` per repeat; a merge drops the passage of the removed entry".
    *   Q3: "below the threshold nothing mechanical shows the person saw the import; a single quoted claim can still be a mis-kinded requirement".

    Optionally give all four Q items the same three-part shape: Question / Recommended / Alternative and why rejected.

#### 🟢 Nit 1: No `### Terms`; new terms rely on the release 0.1 document without saying so

*   **Where:** Overview.
*   **Problem:** The document introduces or relies on terms that it never defines in one place: *preview*, *token*, *document name*, *passage*, *reconciling report* / `--reconcile`, *placeholder* (`I-new1`), *standing*, and the JSON fields `readded`, `set_aside` and `progress`. The release 0.1 design has a Terms subsection.
*   **Fix:** Add `### Terms` under Overview for the new terms, with one line pointing to P"Terms" for the rest.

#### 🟢 Nit 2: Open Question labels collide with entry identifiers

*   **Where:** Open Questions (Q1–Q4) compared with CUJ 7 and the preview JSON (`Q-1`, `Q-2`). The Risks table has "Q4's alternative hook" next to text about reopening questions.
*   **Fix:** Rename the open questions to OQ1–OQ4, or "Decision 1–4".

#### 🟢 Nit 3: CUJ numbering starts at 6 without explanation

*   **Where:** "### CUJ 6: A new idea from a meeting transcript"
*   **Fix:** Add one line under the H2: "Numbering continues from CUJ 1–5 in `idea-plugin.md`."

#### 🟢 Nit 4: The CUJ "Then" format is inconsistent, and some CUJs are missing

*   **Where:** CUJ 6–7 use numbered steps under **Then**; CUJ 8–9 use a prose paragraph.
*   **Problem:**
    *   The two formats are mixed.
    *   No CUJ covers the newly gated single-claim import (Q3), the 25-entry split (skill step 5), or a refused preview that the agent fixes (step 6).
*   **Fix:** Use one format throughout. Consider adding a short CUJ for a one-claim import and one for a split import.

#### 🟢 Nit 5: The "Changes to the grammar" items do not all use the same form

*   **Where:** Technical Plan → Changes to the grammar, items 2, 3 and 6.
*   **Problem:**
    *   Item 2 gives the literal new G§3 table row.
    *   Item 3 adds a row to the four-column G§5 table, but in prose.
    *   Item 6 is a no-op ("adds nothing … unchanged").
*   **Fix:** Give item 3 as a literal four-column table row, as item 2 does. Fold item 6 into a closing sentence, or drop it.

#### 🟢 Nit 6: The Risks table columns differ from the release 0.1 template

*   **Where:** "| Risk | Impact | Mitigation | Residual |" compared with release 0.1's "| Risk | Effect | Mitigation | Detection |".
*   **Problem:** The table has no Detection column, and four rows have "—" as Residual.
*   **Fix:** Align the columns with release 0.1, or add a Detection column. Several rows have natural detectors, such as `idea check` and the fresh-reader check.

#### 🟢 Nit 7: The bold-label style differs from release 0.1

*   **Where:** The NFR bullets use `**Label.**`; release 0.1 NFRs use `**Label**:`.
*   **Fix:** Match release 0.1 in the NFR section.

#### 🟢 Nit 8: No horizontal rule before the implementation plan

*   **Where:** Line 359 / 360 boundary.
*   **Problem:** Release 0.1 separates the spec from "## Detailed Implementation Plan" with a `-----` rule, after Future Improvements. This document goes straight from the NFRs to the plan.
*   **Fix:** Add the rule, after adding the sections from Major 2.

#### 🟢 Nit 9: Preview JSON naming

*   **Where:** "Previewing and applying: the writer", the `jsonc` block: `"budget": {"lines": 212, "budget": 1000, "over": false}`.
*   **Problem:** The nested key repeats its parent's name. The fields `readded`, `set_aside` and `progress` are not explained here.
*   **Fix:** Rename the inner key (for example `limit`). Add a sentence saying the remaining fields are as in P"Recording a report".

#### 🟢 Nit 10: Release naming and target version

*   **Where:** Title and metadata.
*   **Problem:** The document says "release 0.1" (tagged `v0.1.0`) and "release 2", with no release 1. It never names the target tag of this release.
*   **Fix:** Add a metadata bullet such as "**Target:** release 2 (`v0.2.0`)", with one clause explaining the numbering.

#### 🟢 Nit 11: Markdown inside a `text` fence

*   **Where:** "What changes" diagram: `*also in:* note; **cite** directive`.
*   **Problem:** Emphasis markers inside a `text` code block render literally and look like stray syntax.
*   **Fix:** Use plain words (`also in note; cite directive`) or backticks-free text inside the fence.

#### 🟢 Nit 12: The "Who implements each part" table is incomplete

*   **Where:** "### Who implements each part"
*   **Problem:** Skill-only rules have no row: the "left out" list, the one-name-per-source document rule, and the 25-entry split. Readers cannot see that these have no writer backstop.
*   **Fix:** Add rows with "—" in the writer columns.

## style

## Style Goldfish review: `idea-import.md`, lines 1–359

Mode: REVIEW. Scope: everything before "## Detailed Implementation Plan". No external style standard; the review uses the persona's audit vectors only.

Overall: the prose is mostly dry, direct and concrete. The findings below are calibration gaps, where a claim states more than the mechanism enforces, plus some count and wording inconsistencies and a few slogans and filler phrases.

---

### 🟡 Major

#### M1. Overview: "Nothing is written until the person has reviewed it." (line 22)
**Vector:** Uncalibrated claim. **Action:** CALIBRATE.
The writer enforces that a preview exists. It does not enforce that the person reviewed or approved it. Q4 (line 75) and the Risks table residual (line 305: "The writer cannot prove the person approved") both say so. Stated as a flat guarantee in the Overview, the sentence claims more than the design provides.
**Rewrite:** "The writer applies an import only after it has been previewed, and the skill applies it only after the person approves it. The writer enforces the preview; the person's approval is a skill rule (Q4)."

#### M2. Goals: "The person approves every import before it is written." (line 52)
**Vector:** Uncalibrated claim. **Action:** CALIBRATE.
This is the same gap as M1. The goal's own body then describes only the token check, which proves the import was previewed, not that the person approved it.
**Rewrite heading:** "**Every import is previewed, and applied only against that preview.**" Then add: "The skill asks the person to approve the preview before applying it; the writer cannot verify the approval (Q4)."

#### M3. Risks table, row 2: "Imported CN refused (invariant 10)" (line 303); Who-implements table: "refuses imported CN and D" (line 284)
**Vector:** Uncalibrated or inaccurate claim. **Action:** CALIBRATE.
Invariant 10 (G§11) does not refuse imported conclusions. It requires every imported conclusion to carry `confirmed by`. The new G§3 text (line 153) and CUJ 6 step 7 (line 95) both produce a conclusion with `imported` provenance. "Imported CN refused" contradicts the design. In the table, it is also unclear whether "D" means a new discarded entry. A fresh reader does not see `D` in the kind list on line 136.
**Rewrite (Risks):** "New entries may not be imported as CN; an imported CN reached by promotion must carry `confirmed by` (invariant 10); priorities and confirms only as the person's decisions; the standard."
**Rewrite (table):** "refuses a new entry of kind CN or D with `imported` provenance; refuses an imported CN without `confirmed by`".

#### M4. Changes to the grammar, G§3 paragraph: "never as a conclusion. It can earn its way up, but a conclusion with `imported` provenance must carry a `confirmed by` note: a person has to have agreed to it." (line 153)
**Vector:** Jargon/metaphor in normative text; wordiness.
This is the normative grammar text. "Never as a conclusion" followed by "a conclusion with `imported` provenance" reads as a contradiction until the reader works out that "enters" means creation. "Earn its way up" is a metaphor and does not name the mechanism. "A person has to have agreed to it" is wordy.
**Rewrite:** "A new entry with `imported` provenance may be a requirement, an assumption, a question, an option, an insight or a risk, never a conclusion. It may later be promoted to a conclusion by a move (G§5); that conclusion must carry a `confirmed by` note (invariant 10)."

#### M5. Non-Functional Requirements: "**No source content outside the idea.** The writer stores only the report's entries; preview files hold the would-be idea, not the source." (line 357)
**Vector:** Uncalibrated claim. **Action:** CALIBRATE.
The heading claims no source content exists outside the idea. That is false in two ways:
*   imported entries are source content;
*   preview files, which hold those entries, live outside the idea, in the data folder.

The real requirement is narrower: the writer never stores the source document itself.
**Rewrite:** "**The writer never stores the source.** It stores only the report's entries, in the idea file and in preview files; it never receives or writes the source text."

---

### 🟢 Nit

#### N1. Previewing and applying: "Three changes to `bin/idea`" (line 181)
**Vector:** Precision (count mismatch).
The section then lists four bold items that change the writer: `preview`, `--expect` on `record`, `open --report … --expect`, and imports must be previewed. Preview files make a fifth. The Overview (line 29) lists three and leaves out `open --report`, which the "What changes" diagram (line 139) includes.
**Fix:** Write "Four changes to `bin/idea`". List `open --report` in the Overview bullet as well: "It gets a `preview` command; `record` and `open` get `--expect`; `open` gets `--report`; and a report that imports must be previewed."

#### N2. The Problem: "Retyping a one-hour transcript into entries is enough work that nobody does it." (line 38)
**Vector:** Hyperbole (an unverifiable absolute).
**Rewrite:** "Retyping a one-hour transcript into entries takes long enough that it is rarely done."

#### N3. Goals: "**Noise stays out, visibly.**" (line 54)
**Vector:** Slogan; overclaim.
Nothing guarantees that noise stays out. The mechanism is a visible list of what the agent left out.
**Rewrite:** "**What the agent leaves out is listed.** The review lists each item the agent left out of the source, with its reason, so the person can bring it back."

#### N4. Goals: "**The person sees what an import does, not only what it says.**" (line 53)
**Vector:** Slogan heading.
**Rewrite:** "**The preview shows an import's effects.**"

#### N5. Goals: "a passage precise enough for a reader to find the words in the source" (line 51)
**Vector:** Unmeasurable term.
"Precise enough" is defined only later, in the standard (line 274: timestamp and speaker, heading, or line range).
**Fix:** Add "(a timestamp and speaker, a heading or a line range; see 'The idea standard')".

#### N6. Open Questions lead: "These need Devon." (line 70)
**Vector:** Terse, ambiguous wording.
**Rewrite:** "Each question needs Devon's decision."

#### N7. Q4: "it puts a Python start on every Bash call" (line 75)
**Vector:** Imprecise phrasing; the cost is not quantified.
**Rewrite:** "it starts a Python process on every Bash call (about N ms each)". Give a measured value, or drop the figure.

#### N8. CUJ 6 step 7: "or similar" (line 95)
**Vector:** Filler or hedge. **Action:** DROP.
**Rewrite:** "For example, R-1's provenance reads …".

#### N9. CUJ 7 Given and step 1: "covers the same ground"; "`supports` to A-1" (lines 99, 104)
**Vector:** Idiom; undefined reference.
A-1 is not introduced in the Given.
**Fix:** Write "covers the same problem". Add A-1 to the Given, for example "an assumption A-1 that the vendor client does not retry".

#### N10. Changes to the grammar, items 3 and 5: "Unlike the other notes it does not record a decision, so it is accepted in any report." / "`cite` is not in 'Who may send what', so any report may send it." (lines 161, 171)
**Vector:** Redundancy.
Both items state the same rule.
**Fix:** Keep the rule in item 5 and drop the sentence from item 3, or keep it in item 3 and have item 5 refer back to it.

#### N11. Previewing: "checks for outside changes" (line 190)
**Vector:** Vague phrasing.
**Rewrite:** "checks that the file has not been edited outside the writer (as `record` does)".

#### N12. Previewing: "`budget` is always present here, unlike in `record`, so that the person sees the size an import adds." (line 207)
**Vector:** Inaccurate claim. **Action:** CALIBRATE.
`budget.lines` is the total size of the file after the import, not the size the import adds.
**Rewrite:** "… so that the person sees the idea's size after the import against its budget."

#### N13. The token: "It binds an approval to one report against one state of the idea on one day: dates in the report's notes and History rows come from the day it is applied." (line 216)
**Vector:** Compressed reasoning.
The colon clause is a rationale, but it reads as a restatement.
**Rewrite:** "The date is included because the writer stamps notes and History rows with the day of applying; a preview from an earlier day would show different dates."

#### N14. `--expect`: "It then applies exactly as it does without `--expect`." (line 218)
**Vector:** Ambiguity.
"Then" can be read as "after refusing".
**Rewrite:** "If the token matches, it applies the report exactly as it does without `--expect`."

#### N15. Skill step 5 and step 7: "so each review stays short"; "saying so plainly" (lines 255, 260)
**Vector:** Filler; unsupported threshold.
"Plainly" adds nothing. The 25-entry limit has no stated rationale.
**Fix:** Write "saying so when the move would overturn a confirmed conclusion". Either give a reason for 25 entries or mark the number as a tunable default.

#### N16. Risks table, row 7: "Two standing entries disagree for long" (line 308)
**Vector:** Vague phrasing.
**Rewrite:** "Two standing entries disagree with no move to settle them".

#### N17. Alternative C: "The effects of a reconciling report are what the person most needs to see." (line 335)
**Vector:** Subjective claim.
**Rewrite:** "Only a preview shows reopened questions, set-aside entries and warnings before the write, and only a token detects a stale approval."

#### N18. Alternative E: "Revisit if names prove long or inconsistent." (line 351)
**Vector:** Caveat with no decision trigger. **Action:** CALIBRATE.
**Rewrite:** "Revisit if `idea check` or a review finds one source under two document names."

#### N19. NFR: "finishes in under 1 second" (line 356)
**Vector:** Unmeasurable without a reference environment.
**Fix:** Name the reference environment, for example "on the CI runner".
