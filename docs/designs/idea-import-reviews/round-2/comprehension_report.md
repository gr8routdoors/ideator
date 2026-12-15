# Stage 6: comprehension review of idea-import.md (ec605bb)

Reviewer: Comprehension Goldfish (Mode: REVIEW). Read only the target and the persona.
FeatureRange: lines 1–721. DetailedRange: lines 722–983.

## What this proposes

Release 2 of the idea plugin lets the agent turn a source document (a transcript, a wiki page, a chat record) into idea entries, either opening a new idea or adding to an existing one. The agent never writes into an idea directly: it asks the writer (`bin/idea`) to create an import staging file (`.ideas/.imports/IMPORT-NNN.md`, git-ignored, in idea-file format) holding proposed new entries, proposed `C-n` changes to existing entries, and a writer-computed Effects section. The person keeps, drops or changes items by ID (`drop`, `replace`, `record IMPORT-NNN`), and on a clear yes the agent runs `merge --approved-by NAME --expect DIGEST`, which applies the staging file to the target as a reconciling report in one write (adding `confirmed by` to imported conclusions), refuses if the file shown or the target changed, and returns a receipt. Alongside this, every change to an idea or staging file triggers a background "quick consistency check" by an EGM reviewer over a writer-built review bundle (change, neighbours, core); its findings are stored as `F-n` and gate merging, confirming a conclusion and closing (`resolve`) until resolved. A full fresh-reader check runs, and is waited for, before confirming a conclusion or closing. The grammar widens `imported` to every new-entry kind, adds an `also in` note and `cite` directive, and defines staging files as G§13; `idea check` gains a contradicted-answer warning.

## How the existing system works, per this document

An idea is one Markdown file `.ideas/IDEA-NNN.md` with a problem and numbered, typed entries (R, A, Q, O, I, CN, RK, D), each with a provenance, links and dated notes; entries are never edited, only moved, merged or set aside. All writes go through a Python writer that takes "reports" (new entries with placeholders plus directives); only `--reconcile` reports may change existing entries or record a person's decision. The writer enforces grammar invariants on every write, tracks digests to detect outside edits (`idea adopt`), and hooks list ideas at session start, show the active idea on each prompt, and block direct edits. Release 1 allowed `imported` provenance only on insights and assumptions, and a fresh-reader check (EGM comprehension subagent against the idea standard) ran on request or before closing.

## Findings

### 1. CUJ 6 contradicts skill step 5a on which check runs when a conclusion is staged
*   **Severity:** Major
*   **Affected scope:** CUJ 6 steps 1–2 (lines 145–154); step 5a (line 530); "The full check at the gates" (line 490)
*   **Description:** Step 5a and line 490 say that when a staging file holds a conclusion, the agent uses `--full` and the full check, and waits for it. CUJ 6 stages a conclusion and starts the *quick* check in the background, writing the summary while it runs. One of the two is wrong, and a reader cannot tell whether the full check is required at staging time or only at merge time (line 490 says "before merging").

### 2. CUJ 6 entry count does not add up, and an insight appears from nowhere
*   **Severity:** Major
*   **Affected scope:** CUJ 6 steps 1, 2, 3, 6 (lines 140–159)
*   **Description:** Step 1 stages 3 R + 2 O + 4 Q + 1 RK + 1 CN = 11 entries and lists no insight. Step 2 then reports a finding on "one insight", and step 3 asks to cut it down. With the insight that is 12; dropping Q-4 gives 11; converting the conclusion keeps 11. Step 6 says "the ten entries created". Either the list in step 1 is incomplete or the count is wrong.

### 3. `replace` keeps an item's ID, but CUJ 6 uses it to change a conclusion's kind
*   **Severity:** Major
*   **Affected scope:** Writer table, `replace` row (line 379); CUJ 6 steps 3–4 (lines 156–157)
*   **Description:** `replace` "replaces an item in place, keeping its ID", and the new entry must be "headed with the same ID". IDs carry the kind prefix (CN-1 vs O-n). Turning the conclusion into an option cannot keep its ID. The document does not say whether `replace` may change kind (and so renumber), or whether this needs `drop` plus `record`.

### 4. Gates change release 1 commands, contradicting the compatibility goal; behaviour with no `checked.md` is unstated
*   **Severity:** Major
*   **Affected scope:** Goals, "Release 1 files stay valid" (line 104); Gates (line 440); "What the writer keeps" (line 449); Compatibility NFR (line 698); step 7 gates (line 835)
*   **Description:** Line 104 says every release 1 command keeps its meaning "with two deliberate changes" (`record` refusing imported claims; one new `idea check` warning). But the gates also make `record` with `confirm` or a move to `CN`, and `resolve`, refuse while a finding is open or a change is unchecked. That is a third change. Also, a change "no check has covered" is "any difference between [`checked.md`] and the file". A release 1 idea has no `checked.md`. The document never says whether such an idea counts as wholly unchecked, so it could not be confirmed or closed until a check has run. If it does, every upgraded idea is gated on first use, and release 1 tests of `confirm` and `resolve` would fail. That contradicts "Release 1's tests pass unchanged".

### 5. "resolve", "close" and "closing" are used without definition and overload "resolve"
*   **Severity:** Major
*   **Affected scope:** Overview (lines 23, 35); Gates (line 440); What changes (line 232); step 7 (line 835); Phase 4 (line 967); line 603
*   **Description:** The Overview and Goals say "closing an idea" is gated. Line 440 and the implementation say `resolve` is gated, and `archive` is not. The Background never explains release 1's `resolve` and `archive` commands, or that "closing" means `resolve`. Line 603's "a staging file whose target was closed" leaves open whether archiving counts. Meanwhile "resolve" also means resolving a finding (`findings --resolve`), a resolved question, and `--resolves-into`. A fresh reader has to guess which is meant in "merge, confirm and resolve refused" (line 232).

### 6. For a `new` import, where do directives between staged entries live?
*   **Severity:** Major
*   **Affected scope:** Writer table, `stage --new` row (line 376); `Changes to IDEA-NNN` (line 359); `stage` row (line 375)
*   **Description:** `stage --new` accepts `answer`, `link` and `move` between staged entries, and `stage` turns directives into `C-n` changes. But the `Changes` section is "absent for `new`". The document does not say where those accepted directives are stored or shown. They might be folded into the entries' tails, or the Changes section might exist after all.

### 7. Merge step 2's "recomputed file differs" is ambiguous, given `target_digest` is in the file
*   **Severity:** Major
*   **Affected scope:** `merge` step 2 (line 400); test bullet line 877
*   **Description:** Whenever the target changes, recomputing the staging file updates its header's `target_digest`, so the recomputed file always differs byte-wise. Then no merge after any target change could succeed, yet line 877 says a target changed "with the same result" merges. The comparison presumably excludes the header or compares only entries and effects, but this is not stated. The test's parenthetical ("an unrelated History row is enough only if the staging file is unchanged") is circular and hard to read.

### 8. After CUJ 8's refresh, the "unchecked change" gate is not addressed
*   **Severity:** Major
*   **Affected scope:** CUJ 8 (lines 181–188); Gates (line 440); merge (lines 398–403)
*   **Description:** When the merge refreshes the staging file (renumbering, new effects), the file now differs from its `checked.md`. By line 440 the next merge is refused until a new check runs. The target IDEA-001 also gained an unchecked change from the other session. CUJ 8 says only "the agent shows Devon what changed and asks again". The document does not say whether a new check is needed before the retry, or whether the target's own unchecked changes gate a merge into it.

### 9. Session start and prompt-hook display of findings is described but has no implementation step
*   **Severity:** Major
*   **Affected scope:** Line 439 ("session start shows it too"); risk row line 637 ("session start lists files with unchecked changes"); "The session-start hook" (lines 605–607); step 8 (lines 837–841); step 10 (line 895)
*   **Description:** The feature text says the prompt hook shows the open-finding count on every message, and session start shows findings and files with unchecked changes. The session-start section mentions only staged imports. Step 8 changes `hooks.session_start` only for staging-file counts and lists no change to the prompt hook, yet step 10 tests "the prompt notice with open findings". The hooks work for findings is unassigned.

### 10. `review-bundle`'s result is specified two ways; the check number is missing
*   **Severity:** Major
*   **Affected scope:** Commands table (line 459); step 9 (line 853); `findings --record N` (line 460)
*   **Description:** Line 459 returns the bundle path, its size and "the check's number" (needed by `findings ID --record N`), or `"nothing_to_check": true`. Step 9 specifies `{"ok": true, "path": …, "lines": N}` with no check number and no `nothing_to_check`. Here `N` is a line count, which clashes with `--record N`.

### 11. Stale cross-references in the decision gate
*   **Severity:** Major
*   **Affected scope:** Decision gate (lines 726–728)
*   **Description:** "`cite` in step 8's refusal": step 8 (check/status/hooks) has no refusal. The `record` refusal of `cite` is in step 7 (line 833) and step 10. "The `cite` row … of step 13": step 13 has no `cite` row. "Steps P2, 7, 9, 10, 11, 12 and Phase 4 carry [OQ6]" omits step 8 (hooks show findings) and step 2/3 if any. A reader using this list to scope work would miss parts. Line 752 still says "if Devon accepts OQ2" although OQ2 is decided.

### 12. Scope of the quick check's "core" for a `new` import is undefined
*   **Severity:** Nit
*   **Affected scope:** Bundle item 3 (line 469); Terms "Core of an idea" (line 70)
*   **Description:** "For a staging file, the core is its target's." A `new` staging file has no target idea. The core is presumably the staging file's own problem and entries, but this is not said.

### 13. Full check before merge covers "holds a conclusion" but not a staged `confirm` or move to CN
*   **Severity:** Nit
*   **Affected scope:** Line 490; step 5a (line 530); `Changes` directive list (line 359)
*   **Description:** A staging file can carry a `C-n` `confirm`, or a `move … → CN`, and either confirms a conclusion at merge. The full-check trigger names only a staging file that "holds a conclusion". It is unclear whether these changes also require the full check.

### 14. Summary groups: four or five?
*   **Severity:** Nit
*   **Affected scope:** Step 6 (lines 531–539); step 11 (line 907)
*   **Description:** Step 6 lists five groups (new entries, changes, needs your decision, left out, check's findings; the last is set off by a stray blank line). Step 11 says "the summary's four groups".

### 15. Garbled notation definition for references to `idea-plugin.md`
*   **Severity:** Nit
*   **Affected scope:** Line 7
*   **Description:** `"P"…"" is a section of idea-plugin.md` is malformed. Later usage (`P"Recording a report"`, `P"Skill"`, `P"Data"`) implies `P"<heading>"`. Separately, "P2" in lines 486 and 695 refers to Phase 0 prototype P2, not to a section of `idea-plugin.md`, which makes `P2's rule` (line 695) ambiguous.

### 16. Release 1 terms used but not given in the Background
*   **Severity:** Nit
*   **Affected scope:** Lines 427 (invariants 1, 4), 594 (invariant 8), 78/444/217 ("invalidate", "kill"), 95/364 ("re-added" questions), 607 ("stalled"), 43/453/402 ("active" vs "selected" idea), 846 (`--default-budget`), 4/730 (EGM "stages 5–9")
*   **Description:** These project-specific terms are not defined in the "Background" or "Terms" sections. "Invalidate" appears to mean `move … → D` (CUJ 11) and should say so. "Active idea" means the selected idea on line 453 but a non-closed idea on line 43. Each needs a one-line gloss or a G§/P reference.

### 17. Why "live" insights but "standing" requirements and conclusions?
*   **Severity:** Nit
*   **Affected scope:** Terms "Core of an idea" (line 70); line 578
*   **Description:** By the Background's definitions, a live insight may be set aside (killed or superseded) and still be in the core, whereas requirements and conclusions must be standing. The reason for the difference is not given. The standard's item "a live insight that has not been invalidated" is either redundant (an invalidated, discarded insight is no longer live) or relies on another meaning of "invalidated".

### 18. Example staging file is an inconsistent snapshot
*   **Severity:** Nit
*   **Affected scope:** Example (lines 294–351) vs CUJ 7
*   **Description:** Effects lists new entry I-2 and change C-2 "answer Q-2 by I-2", but the Insights section shows only I-3 (the ellipsis is only under Options). The example also omits Q-5, which CUJ 7 adds, and C-3, without saying which moment in CUJ 7 it depicts.

### 19. Minor implementation-plan inconsistencies
*   **Severity:** Nit
*   **Affected scope:** Step 10 heading (line 855) vs line 885; step 12 (lines 923–924); P1 decision rule (line 740)
*   **Description:** `tests/test_review.py` is created but not listed among step 10's created files. Step 12 both reorders "For the reviewer" and appends "item 7" by its current line numbers, so the numbering after reordering is unclear. P1's rule ties the page size of about 20 items to whether the report fits in half the context, and the connection between those two is not explained.
