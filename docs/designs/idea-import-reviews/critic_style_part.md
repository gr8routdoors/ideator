# Style Goldfish review: `idea-import.md`, lines 1–359

Mode: REVIEW. Scope: everything before "## Detailed Implementation Plan". No external style standard; the review uses the persona's audit vectors only.

Overall: the prose is mostly dry, direct and concrete. The findings below are calibration gaps, where a claim states more than the mechanism enforces, plus some count and wording inconsistencies and a few slogans and filler phrases.

---

## 🟡 Major

### M1. Overview: "Nothing is written until the person has reviewed it." (line 22)
**Vector:** Uncalibrated claim. **Action:** CALIBRATE.
The writer enforces that a preview exists. It does not enforce that the person reviewed or approved it. Q4 (line 75) and the Risks table residual (line 305: "The writer cannot prove the person approved") both say so. Stated as a flat guarantee in the Overview, the sentence claims more than the design provides.
**Rewrite:** "The writer applies an import only after it has been previewed, and the skill applies it only after the person approves it. The writer enforces the preview; the person's approval is a skill rule (Q4)."

### M2. Goals: "The person approves every import before it is written." (line 52)
**Vector:** Uncalibrated claim. **Action:** CALIBRATE.
This is the same gap as M1. The goal's own body then describes only the token check, which proves the import was previewed, not that the person approved it.
**Rewrite heading:** "**Every import is previewed, and applied only against that preview.**" Then add: "The skill asks the person to approve the preview before applying it; the writer cannot verify the approval (Q4)."

### M3. Risks table, row 2: "Imported CN refused (invariant 10)" (line 303); Who-implements table: "refuses imported CN and D" (line 284)
**Vector:** Uncalibrated or inaccurate claim. **Action:** CALIBRATE.
Invariant 10 (G§11) does not refuse imported conclusions. It requires every imported conclusion to carry `confirmed by`. The new G§3 text (line 153) and CUJ 6 step 7 (line 95) both produce a conclusion with `imported` provenance. "Imported CN refused" contradicts the design. In the table, it is also unclear whether "D" means a new discarded entry. A fresh reader does not see `D` in the kind list on line 136.
**Rewrite (Risks):** "New entries may not be imported as CN; an imported CN reached by promotion must carry `confirmed by` (invariant 10); priorities and confirms only as the person's decisions; the standard."
**Rewrite (table):** "refuses a new entry of kind CN or D with `imported` provenance; refuses an imported CN without `confirmed by`".

### M4. Changes to the grammar, G§3 paragraph: "never as a conclusion. It can earn its way up, but a conclusion with `imported` provenance must carry a `confirmed by` note: a person has to have agreed to it." (line 153)
**Vector:** Jargon/metaphor in normative text; wordiness.
This is the normative grammar text. "Never as a conclusion" followed by "a conclusion with `imported` provenance" reads as a contradiction until the reader works out that "enters" means creation. "Earn its way up" is a metaphor and does not name the mechanism. "A person has to have agreed to it" is wordy.
**Rewrite:** "A new entry with `imported` provenance may be a requirement, an assumption, a question, an option, an insight or a risk, never a conclusion. It may later be promoted to a conclusion by a move (G§5); that conclusion must carry a `confirmed by` note (invariant 10)."

### M5. Non-Functional Requirements: "**No source content outside the idea.** The writer stores only the report's entries; preview files hold the would-be idea, not the source." (line 357)
**Vector:** Uncalibrated claim. **Action:** CALIBRATE.
The heading claims no source content exists outside the idea. That is false in two ways:
*   imported entries are source content;
*   preview files, which hold those entries, live outside the idea, in the data folder.

The real requirement is narrower: the writer never stores the source document itself.
**Rewrite:** "**The writer never stores the source.** It stores only the report's entries, in the idea file and in preview files; it never receives or writes the source text."

---

## 🟢 Nit

### N1. Previewing and applying: "Three changes to `bin/idea`" (line 181)
**Vector:** Precision (count mismatch).
The section then lists four bold items that change the writer: `preview`, `--expect` on `record`, `open --report … --expect`, and imports must be previewed. Preview files make a fifth. The Overview (line 29) lists three and leaves out `open --report`, which the "What changes" diagram (line 139) includes.
**Fix:** Write "Four changes to `bin/idea`". List `open --report` in the Overview bullet as well: "It gets a `preview` command; `record` and `open` get `--expect`; `open` gets `--report`; and a report that imports must be previewed."

### N2. The Problem: "Retyping a one-hour transcript into entries is enough work that nobody does it." (line 38)
**Vector:** Hyperbole (an unverifiable absolute).
**Rewrite:** "Retyping a one-hour transcript into entries takes long enough that it is rarely done."

### N3. Goals: "**Noise stays out, visibly.**" (line 54)
**Vector:** Slogan; overclaim.
Nothing guarantees that noise stays out. The mechanism is a visible list of what the agent left out.
**Rewrite:** "**What the agent leaves out is listed.** The review lists each item the agent left out of the source, with its reason, so the person can bring it back."

### N4. Goals: "**The person sees what an import does, not only what it says.**" (line 53)
**Vector:** Slogan heading.
**Rewrite:** "**The preview shows an import's effects.**"

### N5. Goals: "a passage precise enough for a reader to find the words in the source" (line 51)
**Vector:** Unmeasurable term.
"Precise enough" is defined only later, in the standard (line 274: timestamp and speaker, heading, or line range).
**Fix:** Add "(a timestamp and speaker, a heading or a line range; see 'The idea standard')".

### N6. Open Questions lead: "These need Devon." (line 70)
**Vector:** Terse, ambiguous wording.
**Rewrite:** "Each question needs Devon's decision."

### N7. Q4: "it puts a Python start on every Bash call" (line 75)
**Vector:** Imprecise phrasing; the cost is not quantified.
**Rewrite:** "it starts a Python process on every Bash call (about N ms each)". Give a measured value, or drop the figure.

### N8. CUJ 6 step 7: "or similar" (line 95)
**Vector:** Filler or hedge. **Action:** DROP.
**Rewrite:** "For example, R-1's provenance reads …".

### N9. CUJ 7 Given and step 1: "covers the same ground"; "`supports` to A-1" (lines 99, 104)
**Vector:** Idiom; undefined reference.
A-1 is not introduced in the Given.
**Fix:** Write "covers the same problem". Add A-1 to the Given, for example "an assumption A-1 that the vendor client does not retry".

### N10. Changes to the grammar, items 3 and 5: "Unlike the other notes it does not record a decision, so it is accepted in any report." / "`cite` is not in 'Who may send what', so any report may send it." (lines 161, 171)
**Vector:** Redundancy.
Both items state the same rule.
**Fix:** Keep the rule in item 5 and drop the sentence from item 3, or keep it in item 3 and have item 5 refer back to it.

### N11. Previewing: "checks for outside changes" (line 190)
**Vector:** Vague phrasing.
**Rewrite:** "checks that the file has not been edited outside the writer (as `record` does)".

### N12. Previewing: "`budget` is always present here, unlike in `record`, so that the person sees the size an import adds." (line 207)
**Vector:** Inaccurate claim. **Action:** CALIBRATE.
`budget.lines` is the total size of the file after the import, not the size the import adds.
**Rewrite:** "… so that the person sees the idea's size after the import against its budget."

### N13. The token: "It binds an approval to one report against one state of the idea on one day: dates in the report's notes and History rows come from the day it is applied." (line 216)
**Vector:** Compressed reasoning.
The colon clause is a rationale, but it reads as a restatement.
**Rewrite:** "The date is included because the writer stamps notes and History rows with the day of applying; a preview from an earlier day would show different dates."

### N14. `--expect`: "It then applies exactly as it does without `--expect`." (line 218)
**Vector:** Ambiguity.
"Then" can be read as "after refusing".
**Rewrite:** "If the token matches, it applies the report exactly as it does without `--expect`."

### N15. Skill step 5 and step 7: "so each review stays short"; "saying so plainly" (lines 255, 260)
**Vector:** Filler; unsupported threshold.
"Plainly" adds nothing. The 25-entry limit has no stated rationale.
**Fix:** Write "saying so when the move would overturn a confirmed conclusion". Either give a reason for 25 entries or mark the number as a tunable default.

### N16. Risks table, row 7: "Two standing entries disagree for long" (line 308)
**Vector:** Vague phrasing.
**Rewrite:** "Two standing entries disagree with no move to settle them".

### N17. Alternative C: "The effects of a reconciling report are what the person most needs to see." (line 335)
**Vector:** Subjective claim.
**Rewrite:** "Only a preview shows reopened questions, set-aside entries and warnings before the write, and only a token detects a stale approval."

### N18. Alternative E: "Revisit if names prove long or inconsistent." (line 351)
**Vector:** Caveat with no decision trigger. **Action:** CALIBRATE.
**Rewrite:** "Revisit if `idea check` or a review finds one source under two document names."

### N19. NFR: "finishes in under 1 second" (line 356)
**Vector:** Unmeasurable without a reference environment.
**Fix:** Name the reference environment, for example "on the CI runner".
