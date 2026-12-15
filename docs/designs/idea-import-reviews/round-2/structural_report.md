# Stage 7: structural review of idea-import.md (ec605bb, lines 1–721)

*   **Reviewer:** EGM Structural Goldfish, Mode: REVIEW
*   **Standard:** `.claude/skills/egm/resources/document_standards/feature-spec-standard.md`
*   **Target:** `docs/designs/idea-import.md` at commit `ec605bb`, lines 1–721 (everything before "Detailed Implementation Plan")

## Summary

| Severity | Count |
|---|---|
| Blocker | 0 |
| Major | 2 |
| Minor | 9 |
| Nit | 6 |

The document carries every section the standard names (Problem Statement as "The Problem", Goals, Non-Goals, Proposed Architecture as "Technical Plan (Architecture)", Alternatives Considered, Risks & Mitigations). The heading hierarchy has no skipped levels (H1 → H2 → H3 → H4 only under "Keeping an idea consistent"); the `#`/`##` lines at 306–344 are inside a fenced `text` block and are not document headings. All five fenced blocks in range are closed, and every table has a consistent column count. The findings below are about the Alternatives Rule, cross-reference notation, list formatting and internal consistency between sections.

## Structure map

```text
# Idea release 2: importing sources into ideas            (1)
  metadata list                                           (3–8)
## Overview                                               (12)
   ### Background: release 1 in brief                     (38)
   ### Terms                                              (56)
## The Problem                                            (72)
## Goals                                                  (80)
## Non-Goals                                              (106)
## Open Questions                                         (120)   all six decided
## Critical User Journeys (CUJs)                          (131)
   ### CUJ 6 … CUJ 11                                     (135–208)
## Technical Plan (Architecture)                          (220)
   ### What changes / Changes to the grammar / The import staging file /
       The writer: staging, changing and merging          (222–371)
   ### Keeping an idea consistent                         (421)
       #### One pattern / What the writer keeps / The commands /
            The reviewer / The full check at the gates    (433–488)
   ### The import, step by step (the skill)               (492)
   ### Security and privacy / The idea standard / Who implements each part /
       Changes to `idea check` / The session-start hook / Data   (553–609)
## Risks & Mitigations                                    (619)
## Alternatives Considered                                (644)
   ### Alternative A … F                                  (646–684)
## Non-Functional Requirements                            (692)
## Additional Resources                                   (702)
## Future Improvements                                    (710)
```

## Findings

### Major

**M1. Rejection rationales attributed to Devon without a linked decision (Alternatives Rule).**
*Scope:* Alternative A (line 652), Alternative E (line 682), Alternative F (line 690).
The standard says rejection rationales "must state concrete technical or scope trade-offs and must not attribute a rejection to a maintainer without linking their issue, discussion, or PR." Alternative E's "Reason for Rejection" is only "Devon's call (OQ3). On the roadmap's Backlog." The trade-offs are in OQ3 (line 126) and in E's own Cons, but the rejection field itself names a person instead. A and F open with "Devon's call:" / "Deferred by Devon (2026-12-15)" and then do give a trade-off, so they are weaker cases. Fix: state the trade-off in each "Reason for Rejection" field (for E: writing without review invites unchecked synthetic content and adds unconfirmed-conclusion and undo states), and either drop the attribution or link the record of the decision.

**M2. The `idea-plugin.md` cross-reference notation is malformed, and two of its references resolve to nothing.**
*Scope:* line 7 (definition); lines 415, 482, 486, 617, 666, 695 (uses).
Line 7 defines the notation as `"P"…""`, which is garbled quoting; a reader cannot tell what the notation is (it is `P"<section title>"`, judging by its uses). Of its uses:
*   `P"Data"` (line 617): `idea-plugin.md` has no section called "Data". The nearest is "What is shared and what is local".
*   `P"Recording a report"` (line 415): not a heading. It is a bold paragraph label inside "The writer: `bin/idea`".
*   `P"Skill"` (line 482): the heading is "The skill".
*   `P2` (lines 486, 695) means Phase 0 prototype P2 of *this* document, but it reads as the same P-prefix, so it looks like a reference to `idea-plugin.md`. Line 695's "P2's rule" also points forward to a section outside this range without saying where.
Fix: define the notation clearly, for example "P"title" names a section of `idea-plugin.md`". Point each use at a real heading, or name the heading and its paragraph. Write the prototype as "Phase 0, P2" or rename it so it cannot be confused with the P-prefix.

### Minor

**m1. Stale conditional on OQ2.** *Scope:* line 31. "If OQ2 is accepted, a new `also in` note …" contradicts OQ2 (line 125), Goals (line 85) and line 246 ("all eight items, as decided"). Drop the condition.

**m2. "Closing" and `resolve` are used for the same gate without being linked, and "resolve" also names resolving a finding.** *Scope:* lines 23, 35, 100, 232, 440, 597. The prose says "closing an idea". The gate list (line 440) and the "What changes" block (line 232: "merge, confirm and resolve refused with open findings") say `resolve`. `findings --resolve` (line 461) uses the same word for clearing a finding, so line 232 can be read as "resolving findings is refused while findings are open". Add the release 1 term to "Background" or "Terms" (closing = `resolve`) and write "close (`resolve`)" at the gates.

**m3. CUJ 6's entry counts do not add up, and step 1's list is missing the insight that later steps act on.** *Scope:* lines 141–159. Step 1 stages 3 R, 2 O, 4 Q, 1 RK and 1 CN (11 entries). Steps 2–4 also refer to "one insight" that step 1 never lists. With the insight that makes 12; dropping Q-4 leaves 11. Step 6's receipt says "ten entries created". Add the insight to step 1's list and correct the count.

**m4. Step "5a" is an improvised list item.** *Scope:* line 530. "5a." is a paragraph indented inside item 5, not a list item, so it renders as body text of step 5 and cannot be cited as a step the way "skill step 6" (line 484) is. Fold it into step 5 as a final sentence or paragraph, or renumber the steps. Then check the step references at lines 112, 396, 484 and 595.

**m5. Broken list in skill step 6.** *Scope:* lines 531–537. A blank line divides the "check's findings" bullet from the other four bullets, which makes the list loose and visually separate. It also comes after "left out", although step 6 and CUJ 6 put findings beside their items. Remove the blank line and move the bullet next to the items it annotates.

**m6. "Step n" references are ambiguous between skill steps and implementation-plan steps.** *Scope:* line 112 "(step 4)", line 698 "change with OQ1 (step 6)", and lines 125, 396, 484. The document numbers both the skill's steps (1–9, in "The import, step by step") and the Detailed Implementation Plan's steps (1–14). Line 698's "step 6" means implementation step 6 (Tests), while line 112's "step 4" means skill step 4. Qualify every reference ("skill step 4", "implementation step 6"), as lines 396 and 484 already do.

**m7. The staging-file example's Effects list does not match the Effects specification.** *Scope:* lines 344–350 against 361–367. The specification lists six items: new entries; changes; questions reopened *or re-added*; entries set aside; warnings; size. The example has five lines. It has no "Set aside" line, and "Reopens" does not cover re-added questions. Since the example is the format's only illustration, make the two match: add `- Re-adds: none` and `- Set aside: none`, or say that empty lines are omitted.

**m8. "Open Questions" holds only decided questions.** *Scope:* lines 120–129. All six entries are marked "Decided", so the heading misdescribes the section, and the decisions are where a reader would look for unresolved items. Rename it, for example "Decisions (formerly open questions)", or say in the heading that all six are decided. Keep the OQ labels for the cross-references.

**m9. Status and Additional Resources say the staging design has not been through EGM.** *Scope:* lines 4, 707 (and line 731, outside range). This round-2 review is that review, so these lines will be stale when it lands. Update them once the round-2 consolidated report exists, and point line 707 at `round-2/` as well as the round-1 reports.

### Nit

**n1. Grammar change items are not in grammar-section order.** *Scope:* lines 248–286. The order is G§3, G§3, G§5, G§9, G§10, G§10, G§4, G§13. Item 7 (G§4) sits between G§10 and G§13. Putting it after item 2 would let an implementer walk `idea-grammar.md` top to bottom.

**n2. Alternative B has no description paragraph.** *Scope:* line 654. Alternatives A, C, D, E and F each open with a sentence describing the alternative before Pros/Cons. B goes straight to Pros. Add one sentence for symmetry.

**n3. Column misalignment in the "What changes" block.** *Scope:* line 235. `session-start line, prompt notice ->` pushes the arrow one column right of every other row.

**n4. Inconsistent link style in Additional Resources.** *Scope:* lines 704–708. The design documents are Markdown links, but the EGM URL, the review folder and `docs/spec-history/v0.1.0/` are code spans. Make the URL a link and the in-repo paths relative links, as line 712 does for the roadmap.

**n5. Lists directly after a paragraph with no blank line.** *Scope:* lines 362, 436, 449, 467, 477, 726. CommonMark renders these correctly, but elsewhere the document puts a blank line before a list (for example lines 15, 141, 283). Choose one convention.

**n6. "Invariant 10 is the one this design touches."** *Scope:* line 49. Later sections also rely on invariants 1 and 8 ("Who implements each part", lines 588–594). The sentence is accurate only if "touches" means "changes the wording of". Say "changes" or list all three.

## Compliance against the standard

| Standard requirement | Section | Status |
|---|---|---|
| Problem Statement | The Problem | Present |
| Goals & Non-Goals | Goals; Non-Goals | Present |
| Proposed Architecture | Technical Plan (Architecture) | Present |
| Alternatives Considered | Alternatives Considered (A–F) | Present; rationale wording fails the attribution rule (M1) |
| Risks & Mitigations | Risks & Mitigations | Present, with Effect and Detection columns |
| Risks & Limits (constraints, failure modes, security, scalability) | Risks & Mitigations; Security and privacy; Non-Functional Requirements; "Limits" paragraph (line 419) | Present |
