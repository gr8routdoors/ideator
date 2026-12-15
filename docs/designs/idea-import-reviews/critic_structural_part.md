# Structural Goldfish review: `idea-import.md`, lines 1–359

*   **Reviewer:** Structural Goldfish (EGM), mode REVIEW
*   **Target:** `docs/designs/idea-import.md`, FeatureRange lines 1–359 (everything before "## Detailed Implementation Plan")
*   **Standard:** `.claude/skills/egm/resources/document_standards/feature-spec-standard.md`
*   **Structural reference:** the release 0.1 design `docs/designs/idea-plugin.md` (the house template this document follows)

## Structure map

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

## Findings

### 🟡 Major 1: Non-Goals cite a roadmap change that the roadmap does not contain

*   **Where:** Non-Goals, "**An EGM reviewer made for idea files.** … the roadmap moves the item to release 3." Also Open Questions Q1.
*   **Problem:** `docs/roadmap.md` still lists "An EGM reviewer or standard made for idea files" under **Release 2**. Its Release 3 holds a different item ("A reviewer of the plugin's own, only if EGM no longer fits"). The same Release 2 roadmap entry also says "Imported claims enter as insights or assumptions, never conclusions", which is the rule that Q1's recommended answer replaces. The brief only says the reviewer "moves to a later release".
*   **Rationale:** A fresh reader who follows the reference finds the opposite of what the document says, and the roadmap still states the rule that Q1 overturns. The design and its companion documents disagree about scope.
*   **Fix:** Reword to "this design moves the item to release 3; the roadmap is updated in Phase N", and add that roadmap edit to the implementation plan. Include the Release 2 bullet's "insights or assumptions" wording, which depends on Q1. Alternatively, update the roadmap before review.

### 🟡 Major 2: The Additional Resources and Future Improvements sections are missing; ADR-011 is cited without a location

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

### 🟡 Major 3: Non-Functional Requirements leave out security, rollback and mixed-version categories

*   **Where:** "## Non-Functional Requirements"
*   **Problem:** The release 0.1 NFRs cover Security & Privacy, Performance, Concurrency, Platforms, and Rollout & Rollback. This section has only four bullets: backward test compatibility, preview cost, "no source content outside the idea" and Python version. Missing:
    *   **Forward compatibility and rollback.** Release 2 writes things a release 0.1 writer rejects under G§11 invariant 1 or the G§3 rule: `also in` notes, and imported `R`, `Q`, `O` and `RK` entries. On a shared repository, a teammate still on v0.1.0 fails `idea check` on, or refuses to write to, any idea that release 2 has touched. Downgrading the plugin leaves files it cannot read.
    *   **Security & Privacy.** Passages, speaker names and quoted claims from connector-read sources, which may be private, are written into committed idea files. Preview files hold the would-be idea in the data folder.
    *   **Concurrency.** `preview` "takes the lock only to read", and `--expect` recomputes the token under the lock. This needs stating here, as release 0.1 states its lock rule.
*   **Rationale:** The standard requires the spec to "explicitly call out its own constraints … security implications". The release 0.1 template sets a labelled checklist that this section drops.
*   **Fix:** Add labelled bullets for Security & Privacy, Concurrency, Platforms, and Rollout & Rollback / Compatibility. State the forward-compatibility rule explicitly, for example "files touched by release 2 need release 2 to write; release 0.1 reports invariant 1 errors". Use the release 0.1 label style (`**Label**:`).

### 🟡 Major 4: The Risks table has no security row and no mixed-version row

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

### 🟡 Major 5: The Risks mitigations cite a rejected alternative and attribute a rule to the wrong invariant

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

### 🟡 Major 6: Two Open Question alternatives have no stated reason for rejection

*   **Where:**
    *   Open Questions **Q2**: "*Alternative:* a new supporting entry each time, merged later."
    *   **Q3**: "*Alternative:* require the preview only above a size … and leave smaller imports to the skill."
*   **Problem:** Q1 and Q4 give a concrete cost for their alternatives. Q2 and Q3 state the alternative and then stop. Q2's rationale is only implied by its lead-in ("duplicates the claim"). Q3 gives no reason at all for preferring universal preview over a size threshold, such as the token's role as the only enforcement that a review happened, or the cost of the extra round trip for one-claim imports.
*   **Rationale:** The standard's Alternatives Rule requires that rejected options carry "specific, documented reasons" with "concrete technical or scope trade-offs". Open Questions are where these alternatives live in this document, so the rule applies there.
*   **Fix:** Add a "*Rejected because:*" clause to Q2 and Q3, for example:
    *   Q2: "duplicate entries inflate the file against the budget and need a `merge` per repeat; a merge drops the passage of the removed entry".
    *   Q3: "below the threshold nothing mechanical shows the person saw the import; a single quoted claim can still be a mis-kinded requirement".

    Optionally give all four Q items the same three-part shape: Question / Recommended / Alternative and why rejected.

### 🟢 Nit 1: No `### Terms`; new terms rely on the release 0.1 document without saying so

*   **Where:** Overview.
*   **Problem:** The document introduces or relies on terms that it never defines in one place: *preview*, *token*, *document name*, *passage*, *reconciling report* / `--reconcile`, *placeholder* (`I-new1`), *standing*, and the JSON fields `readded`, `set_aside` and `progress`. The release 0.1 design has a Terms subsection.
*   **Fix:** Add `### Terms` under Overview for the new terms, with one line pointing to P"Terms" for the rest.

### 🟢 Nit 2: Open Question labels collide with entry identifiers

*   **Where:** Open Questions (Q1–Q4) compared with CUJ 7 and the preview JSON (`Q-1`, `Q-2`). The Risks table has "Q4's alternative hook" next to text about reopening questions.
*   **Fix:** Rename the open questions to OQ1–OQ4, or "Decision 1–4".

### 🟢 Nit 3: CUJ numbering starts at 6 without explanation

*   **Where:** "### CUJ 6: A new idea from a meeting transcript"
*   **Fix:** Add one line under the H2: "Numbering continues from CUJ 1–5 in `idea-plugin.md`."

### 🟢 Nit 4: The CUJ "Then" format is inconsistent, and some CUJs are missing

*   **Where:** CUJ 6–7 use numbered steps under **Then**; CUJ 8–9 use a prose paragraph.
*   **Problem:**
    *   The two formats are mixed.
    *   No CUJ covers the newly gated single-claim import (Q3), the 25-entry split (skill step 5), or a refused preview that the agent fixes (step 6).
*   **Fix:** Use one format throughout. Consider adding a short CUJ for a one-claim import and one for a split import.

### 🟢 Nit 5: The "Changes to the grammar" items do not all use the same form

*   **Where:** Technical Plan → Changes to the grammar, items 2, 3 and 6.
*   **Problem:**
    *   Item 2 gives the literal new G§3 table row.
    *   Item 3 adds a row to the four-column G§5 table, but in prose.
    *   Item 6 is a no-op ("adds nothing … unchanged").
*   **Fix:** Give item 3 as a literal four-column table row, as item 2 does. Fold item 6 into a closing sentence, or drop it.

### 🟢 Nit 6: The Risks table columns differ from the release 0.1 template

*   **Where:** "| Risk | Impact | Mitigation | Residual |" compared with release 0.1's "| Risk | Effect | Mitigation | Detection |".
*   **Problem:** The table has no Detection column, and four rows have "—" as Residual.
*   **Fix:** Align the columns with release 0.1, or add a Detection column. Several rows have natural detectors, such as `idea check` and the fresh-reader check.

### 🟢 Nit 7: The bold-label style differs from release 0.1

*   **Where:** The NFR bullets use `**Label.**`; release 0.1 NFRs use `**Label**:`.
*   **Fix:** Match release 0.1 in the NFR section.

### 🟢 Nit 8: No horizontal rule before the implementation plan

*   **Where:** Line 359 / 360 boundary.
*   **Problem:** Release 0.1 separates the spec from "## Detailed Implementation Plan" with a `-----` rule, after Future Improvements. This document goes straight from the NFRs to the plan.
*   **Fix:** Add the rule, after adding the sections from Major 2.

### 🟢 Nit 9: Preview JSON naming

*   **Where:** "Previewing and applying: the writer", the `jsonc` block: `"budget": {"lines": 212, "budget": 1000, "over": false}`.
*   **Problem:** The nested key repeats its parent's name. The fields `readded`, `set_aside` and `progress` are not explained here.
*   **Fix:** Rename the inner key (for example `limit`). Add a sentence saying the remaining fields are as in P"Recording a report".

### 🟢 Nit 10: Release naming and target version

*   **Where:** Title and metadata.
*   **Problem:** The document says "release 0.1" (tagged `v0.1.0`) and "release 2", with no release 1. It never names the target tag of this release.
*   **Fix:** Add a metadata bullet such as "**Target:** release 2 (`v0.2.0`)", with one clause explaining the numbering.

### 🟢 Nit 11: Markdown inside a `text` fence

*   **Where:** "What changes" diagram: `*also in:* note; **cite** directive`.
*   **Problem:** Emphasis markers inside a `text` code block render literally and look like stray syntax.
*   **Fix:** Use plain words (`also in note; cite directive`) or backticks-free text inside the fence.

### 🟢 Nit 12: The "Who implements each part" table is incomplete

*   **Where:** "### Who implements each part"
*   **Problem:** Skill-only rules have no row: the "left out" list, the one-name-per-source document rule, and the 25-entry split. Readers cannot see that these have no writer backstop.
*   **Fix:** Add rows with "—" in the writer columns.
