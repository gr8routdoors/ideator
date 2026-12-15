# Intermediate Zoom Out Report: The idea grammar

*   **Target:** `docs/designs/idea-grammar.md` (full file, as of commit 7d9479c; unchanged at HEAD)
*   **Stage:** EGM Stage 8, intermediate zoom-out after fixes (Skeptical Architect, Mode: REVIEW)
*   **Date:** 2026-12-15
*   **Diffed against:** 6742c19 (the version the Stage 5–7 reports reviewed, plus the critic report)
*   **Context read:** `docs/designs/idea-plugin.md` (HEAD, a8bab92), the three earlier reports

--------------------------------------------------------------------------------

## Verdict

**Not yet ready; close.** The fixes resolved all three critic Blockers in substance and nearly every Major from the three reports. The document is better bounded than before: the "Who owns what" paragraph, the event-based counter table and the "Words from the plugin design" glossary remove most of the duplication with `idea-plugin.md`. The additions are mostly proportionate. Two of them have defects that a literal implementer will hit at once:

1.  The worked Example contradicts the new application algorithm on the order of `Open questions`. The plugin design makes that Example a byte-for-byte test fixture, so this is a Blocker.
2.  The algorithm checks the invariants (step 7) before it updates the header (step 8), so invariant 6 (`movements`) fails on every report that contains a move.

The pruned-question re-add rule also needs one sentence to stop it from firing again on every later report. One earlier Major is still open: a question can be settled in two ways. The new `as "headline"` makes the second way easier to take.

## Additions audit

| Addition | Needed? | Complexity / scope | New contradictions |
|---|---|---|---|
| §10 eight-step application algorithm | Yes. It answers critic B3, and the outcome depended on order. Ownership is right: the plugin now says "exactly as G§10 describes, in its eight steps". | Proportionate. Step 5 (rewrite this report's links) is the one optional step: it is cosmetic, because links resolve through History anyway. | (a) Steps 7 and 8 are in the wrong order (new Major N2). (b) The Example's question order cannot come out of steps 4 and 6 (new Blocker N1). (c) Step 5 covers only links. It does not cover the other citations a report writes (`derived · from`, `answered by` from an `answer` directive) (Nit N5). (d) Step 6 does not say whether the reopen/re-add condition is a state or a transition (new Major N3). |
| §5 re-adding pruned questions | Yes. It answers Inventive Catalyst 1 (a lost question survived only in stdout), and it reuses the reopen machinery. | Small: one paragraph, one table row, and a `readded` result field in the plugin. | It does not say that re-adding happens once. The §5 wording says "makes that answer stop standing", which is a transition. Step 6 says "whose answer no longer stands", which is a state, and for a pruned question that state stays true forever (N3). The writer must also read the headline back out of a History note whose format §5 does not pin down beyond "note keeps its headline". |
| Move `as "headline"` | Yes. It fixes the statement-shaped "open question" (comprehension F5, Inventive Catalyst 2) at the cost of one optional clause and a `(was: …)` note. | Minimal. | (a) A retitled entry keeps `stated` provenance, so the file attributes words to a person that the person never said. The Example's Q-2 does this, which conflicts with §3's "stated … covers only what they actually said" (Nit N6). (b) It makes the `Q`→`CN` bypass of *answer* a one-liner (earlier ZO-3, still open). (c) The old headline is copied into a History note, where ` · ` is forbidden, but headlines are not on the free-text list (Nit N7). |
| `risk RK-n → state` directive syntax | Yes. It replaces four verb directives with two productions and removes the "reopen" collision (ZO-7). | Simpler than before. | None found. The arrow reads like a move, but the parser refuses `move RK-…`, so this is harmless. |
| Single `state` note for risks | Yes. "The latest `state` note wins" is now well defined (critic M10). | Simpler than before. | None found. It agrees with §3, §9, §8's `risk-item`, invariant 7 and the plugin. |
| §9 escaping rule (one extra leading backslash on body/problem lines that begin with `\ * # \|`) | Yes. It fixes ZO-8 and critic M7, and it round-trips. | Simplest form that works. | (a) It escapes more than it needs to. `\|` at the start of a body line cannot be read as structure, because History has no entries. Escaping `*` breaks Markdown bullet lists in rendered body text (Nit N8). (b) §10 does not say whether report body lines use the same rule, but the plugin's tests assume they do ("escaped lines kept") (Nit N8). |
| §11 invariants (lineage-based invariant 7, invariant 8 rewritten on the last tail line, invariant 10 on imported conclusions, invariant 11 on the index removed) | Yes. They fix critic B1, B2, M4 and M5, and ZO-2. | Proportionate. | Invariant 6 cannot pass at step 7 (N2). No other conflicts found. |
| "Choices made", "Limits", "Companion to", "Words from the plugin design" | Yes. They fix critic M11–M13 and comprehension F1. | Short and on point. | None. |

### Example trace (day 3)

I applied the day-3 report to the day-2 file that the narrative implies. The day-2 file has R-1, A-1, CN-1 (`rests on: A-1, R-1`, `confirmed by: Devon`), and Q-1 under `Resolved` with `answered by: CN-1`. Its counters are `update_count` 2, `reports_since_progress` 0, `last_progress` 2026-12-14.

*   **Step 1, parse.** The report holds moves, so it must be sent as reconciling. It is not marked as such, which is fine because that marking is a plugin flag. All placeholders are defined. **OK.**
*   **Step 2, number placeholders.** `I-new1`→I-1, `R-new1`→R-2, `O-new1`→O-1, `RK-new1`→RK-1. The placeholder in the move reason becomes `(I-1)`. **OK.**
*   **Step 3, file new entries.** `O-new1 addresses: Q-1` is valid: Q-1 is a question, resolved at this point, and §4 allows any question. **OK.**
*   **Step 4, apply directives.**
    *   A-1 → D-1, with the body line `Invalidated: The client … (I-1).` This matches the file.
    *   CN-1 → Q-2 with the new headline, carrying `rests on` and `confirmed by`. The History note ends `(was: "…")`. This matches the file.
    *   **Q-2 is filed in `Open questions`, which is empty at this point** because Q-1 is still in `Resolved`. Where a move files its entry is still unstated (critic m2). Even so, Q-2 is the first entry in `Open questions` whatever the position rule is.
*   **Step 5, rewrite this report's links.** `narrows: CN-1` becomes `Q-2`, and `threatens: CN-1` becomes `Q-2`. This matches the file.
*   **Step 6, reopen.** Q-1's answer CN-1 now leads to Q-2, which is not standing. Q-1 "returns to the **end** of `Open questions`" with `reopened: … answer now Q-2`. The result is **Q-2, then Q-1**. **The file shows Q-1, then Q-2.** MISMATCH (N1).
*   **Step 7, check.** If this runs before step 8, `movements` is still 0 while History holds 2 move rows, so invariant 6 fails. MISMATCH (N2).
*   **Step 8, header.** `update_count` 3, `reports_since_progress` 1, `last_progress` 2026-12-14, `movements` 2, `updated` 2026-12-15. This matches the file.
*   **Check output and re-entry paragraph.** It is consistent with §4: the item "Q-2 rests on discarded D-1" is reported, and no warning arises because R-2 is only `should`.
*   **Tail ordering.** Q-1's `answered by` then `reopened`, and Q-2's `rests on` then `confirmed by`, are in the order added. **OK.**
*   **History notes.** These are consistent with the `(was: …)` rule and the placeholder rule.
*   **Walkthrough numbering.** The walkthrough below the Example numbers its points 1–6, but they do not line up with the algorithm's steps 1–8. Its "1" covers steps 1–2. Nit.

## Earlier findings status

ZO = Stage 5 zoom-out, IC = Inventive Catalyst (in the Stage 5 report), F = comprehension, B/M/m/s/t = critic.

| Finding | Status | Evidence |
|---|---|---|
| ZO-1 YAGNI: R, O, RK in release 1 | **Contested, decided by Devon** (not re-raised) | Decision 10; "Release 1 implements all of this document." |
| ZO-2 Two normative documents restate the rules | Resolved | "Who owns what" paragraph; §7 counter table is by event; `--reconcile` is now "a flag; see `idea-plugin.md`"; index invariant removed; the plugin points to G§ sections and adds a coverage table |
| ZO-3 Ladder mixes kinds; two ways to settle a question | **Open (Major)** | `Q`→`I` and `Q`→`CN` are still legal next to *answer*, and nothing says which to use. `as "headline"` now makes `move Q-3 → CN as "…"` a one-line bypass of *answer*: no `answered by`, no entry in `Resolved`, yet counted as progress |
| ZO-4 Risk close as a second removal path | Resolved by decision | "Choices made" records the rejected `closed` state note and the reason |
| ZO-5 Link vocabulary width and name collisions | Partly open (Nit) | Width is covered by Decision 1. The `kills` link versus the `killed` operation, and `supersedes` versus the `superseded` status, are unchanged |
| ZO-6 Thrash has no consumer | Open (Nit) | §6 "Thrash … No threshold triggers anything"; the plugin shows it in `status` |
| ZO-7 Name collisions (`link` command; risk/question `reopened`) | Resolved | The command was renamed `resolves-into` in the plugin; risk states are one `state` note |
| ZO-8 Escaping list grows with the vocabulary | Resolved | §9 position-based backslash rule (see Nit N8) |
| ZO-9 MADR overlap | Open (Nit) | Not mentioned |
| ZO-10 Prefixes awaiting confirmation | Resolved | Decision 11 |
| IC-1 Pruned answer lost in stdout | Resolved, with a gap | §5 "Pruned questions are not lost" (see N3) |
| IC-2 Unchanged headline on a move | Resolved | Move `as "headline"`; "A move to `Q` should give the entry a question headline" |
| F1 Plugin terms undefined | Resolved | "Words from the plugin design used here" |
| F2 Commands, operations and directives tangled | Resolved | §5 "All but *prune*, *fork* and the closing changes arrive in a report"; §7 by event |
| F3 "Live" conflated with "held" | Resolved | "Standing" defined in §3 and used consistently |
| F4 / B2 Merge counted as a move | Resolved | Merge "Counted in `movements`: no"; invariant 6 names the four operations |
| F5 Demoted conclusion is not a question; which is "next"? | Partly open | The headline problem is fixed. "Next open question" is still undefined, and the Example's order contradicts the rules (N1) |
| F6 / M1 / M17 Writer rewrites text silently | Resolved | §5 `Invalidated: <reason>` template; §10 step 2 replaces placeholders "prose included" |
| F7 / M3 `answered by` allowed only on resolved questions | Resolved | §4 "questions" |
| F8 Consequences of `supersedes`, budget, `resolves_into` | Mostly resolved | Budget: "the plugin warns past it". `resolves_into` is handed to the plugin. A superseded entry still stays standing, and `idea check` says nothing about it (Nit) |
| F9 "Next rung" when `Q`→`CN` and `O`→`CN` skip a rung | Open (Nit) | §5 still says "The entry earned the next rung" |
| F10 / s3 Undefined nonterminals | Mostly resolved | Free text is defined in prose. `json-date`, `json-string-array`, `integer` and `text-line` are still undefined, and `idea-id` still admits `IDEA-0001` (Nit) |
| F11 Small unstated rules | Mostly resolved | Merging risks is allowed by the preconditions; "gone" covers pruned. Answering a forked question is still implicit (Nit) |
| B1 Imported claim promoted to `CN` | Resolved | §3 and invariant 10 require `confirmed by`; step 4's follow-forward lets `confirm I-3` after the move find the new CN |
| B3 Application order undefined | Resolved in substance | §10 steps 1–8. The step-order defect is N2; the position of a moved entry is part of N1 |
| M2 Which identifiers are citations | Resolved | §4 "Citations" |
| M4 Source-kind check; invariant 7 | Resolved | §4 "checked when the link is written"; lineage-based invariant 7 |
| M5 Chronology within an entry | Resolved | Tail lines in the order added; invariant 8 uses the last line |
| M6 Delimiters in free text | Mostly resolved | §9 "Free text". Headlines are not covered (N7) |
| M7 Escaping not reversible | Resolved | §9 "Escaping" |
| M8 Blank lines | Resolved | §9 "Where an entry ends"; §10 "Blank lines between items are ignored" |
| M9 `answered by` / `forked to` allowed on new entries | Resolved | `new-tail-line` excludes them |
| M10 Preconditions and risk state | Resolved | §5 "Preconditions"; single `state` note |
| M11 / M12 / M13 Alternatives, Limits, standard sections | Resolved | "Choices made", "Limits", "Companion to" |
| M14 Plugin summary out of date | Resolved | Plugin "Recording a report" defers to G§10; coverage table |
| M15 `link` names two things | Resolved | `resolves-into` command |
| M16 "Operation" overloaded | Resolved | The §5 column is now "Change"; a move "records one of four operations", a subset of History's operations |
| m2 Where a moved entry is filed | **Open, now load-bearing** | §5 move row still gives no position (part of N1) |
| m9 More invariants (title, status versus last Resolution line) | Open (Nit) | Not added |

## New findings

### N1. Blocker: The Example's `Open questions` order cannot come out of the §10 algorithm

*   **Quote:** §10 step 4 "Apply directives …", then step 6 "Reopen and re-add … (§5)". §5 "it returns to the end of `Open questions`". Example file: `**Q-1 — Which layer should retry 429 responses?**`, then `**Q-2 — Should the job retry …**`.
*   **Rationale:** At step 4 `Open questions` is empty, because Q-1 is in `Resolved`, so the moved CN-1 becomes Q-2 and is the first entry there. At step 6, Q-1 is appended to the end. The rules therefore give Q-2 then Q-1. The Example shows the reverse. The plugin makes the Example a test fixture ("`example-day3.md` round-trips byte for byte; the fixtures equal the grammar document's example blocks"), so a writer built to the rules fails its own fixture test. A writer built to the fixture breaks the rules. Where a move files the entry (critic m2) is also still unstated.
*   **Simplest fix:** Either:
    *   (a) Add to §9: "Within a section, entries are in number order". That one rule fixes the position for add, move, answer, reopen and re-add, and keeps the Example as it is. Or
    *   (b) Say in §5 that a move files at the end of the target section, and swap Q-1 and Q-2 in the Example, including the re-entry paragraph.

    Option (a) is simpler, and `idea check` can verify it.

### N2. Major: Step 7 checks invariant 6 before step 8 updates `movements`

*   **Quote:** "7. **Check** that the result satisfies every invariant in §11 …" / "8. **Update the header** (§7)." Invariant 6: "`movements` equals the number of rows with those four operations." The plugin copies the order: "then the invariants of G§11 … then the counters per G§7."
*   **Rationale:** Read literally, every report that contains a move is refused: the new History rows exist, but `movements` still holds the old count. Invariant 1 (header value types) and any future header invariant have the same problem.
*   **Simplest fix:** Swap steps 7 and 8, and correct the plugin's Phase 2 sentence to match.

### N3. Major: The re-add trigger is a state in one place and a transition in another, and nothing makes it fire once

*   **Quote:** §5 "If a later report **makes** that answer stop standing, the writer re-adds the question". §10 step 6 "Reopen and re-add questions whose answer **no longer stands**".
*   **Rationale:** For a question still in the file, the state reading clears itself, because reopening moves the question out of `Resolved`. For a pruned question it never clears. The `pruned` History row stays, and its answer keeps not standing. A writer that follows step 6 literally therefore re-adds the same question on every later report. A writer that follows §5 has to compare before and after, and neither document says so. Re-adding after the answer stands again and then falls again is also unaddressed.
*   **Simplest fix:** Change step 6 to read: "questions whose answer stood before this report and does not after it". State the format of a `pruned` History note: the note is exactly the headline. The writer then has something defined to copy back.

### N4. Major (carried from ZO-3): Two ways to settle a question; `as "headline"` widens the bypass

*   **Quote:** §5 legal moves `promoted | A→I, Q→I, I→CN, Q→CN, O→CN`; move `[ " as \"" headline "\"" ]`.
*   **Rationale:** `move Q-3 → CN as "We retry in the job"` takes the question out of the file without an `answered by` link and without a `Resolved` entry. It still counts as progress. Two reports with the same meaning can therefore produce different files, different `Resolution` "left open" lists and different reopen behaviour. Before this change, the statement-shaped headline at least discouraged the path; now the bypass costs nothing.
*   **Simplest fix:** Drop `Q`→`I` and `Q`→`CN`. A question is settled only by *answer*: the report adds the I or CN, then answers with it. This removes two legal pairs and makes the F9 "next rung" wording true except for `O`→`CN`.

### N5. Nit: Step 5 rewrites links, but not the other citations the same report writes

*   **Quote:** "Links written by this report (on new entries or by `link` directives) that name an entry this report moved are stored under the entry's new identifier."
*   **Rationale:** These citations stay under the old identifier, so one report can store some citations of the same moved entry under the old identifier and some under the new:
    *   a `derived · from CN-1` provenance on a new entry;
    *   an `answered by` line written by an `answer` directive that precedes a promotion of its answer;
    *   the identifier in a `reopened` note.

    Everything resolves through History anyway, so the step is cosmetic.
*   **Simplest fix:** Either drop step 5 (one rule: "citations are stored as written and resolve through History"), or widen it to "every citation written by this report".

### N6. Nit: A retitled move keeps `stated` provenance

*   **Quote:** Example `**Q-2 — Should the job retry 429 responses itself, up to three times?**` / `` `stated` · Devon · 2026-12-14 ``; §3 "`stated` … covers only what they actually said".
*   **Rationale:** Devon stated the old claim, not the new question. The fresh-reader check, applying §12, would flag the Example itself.
*   **Simplest fix:** Add one sentence to §5: "A new headline given by a move is the agent's wording; the provenance describes the original claim, whose words are kept in the History note." Optionally list this in §12.

### N7. Nit: Headlines are not on the free-text list, but they are copied into History notes

*   **Quote:** §9 "Free text … `note` … None may contain ` · `"; §5 merge, prune and close-risk notes "keep its headline"; move "`(was: "<old headline>")`".
*   **Rationale:** A headline that contains ` · ` is accepted when the entry is added. Merging, pruning or closing that entry later, or retitling it with a move, then produces a note the writer must refuse, and the refusal is far from its cause.
*   **Simplest fix:** Add `headline` to the free-text list. Alternatively, drop the ` · ` ban for History notes, since their delimiter is `|`.

### N8. Nit: The escape set is wider than needed, and its use in reports is unstated

*   **Quote:** §9 "a line that begins with `\`, `*`, `#` or `|` is written with one extra leading backslash".
*   **Rationale:**
    *   A body line that starts with `|` cannot be read as structure: entries end at headings, and History holds no entries. Escaping it breaks Markdown tables in body text.
    *   Escaping `*` turns `*   item` bullet lists into literal asterisks in the rendered file.
    *   §10 does not say whether report body lines are written escaped. A report body line that starts with `**` would otherwise end the entry, and the plugin's tests assume escaping ("escaped lines kept").
*   **Simplest fix:** Drop `|` from the line-start set. Say that bulleted lists in body text use `-`. Add to §10: "Body lines in a report follow §9's escaping."

### N9. Nit: The `move` production accepts every History operation, and the operation is mostly implied by the pair

*   **Quote:** `move = "**move " entry-id arrow move-target … "** · " operation " · " reason`, where `operation` includes `merged | pruned | closed`.
*   **Rationale:** `** · pruned · …` parses and is then refused as an illegal pair. Only `I`→`D` has two legal operations (`invalidated` or `killed`); every other pair implies its operation.
*   **Simplest fix:** Use a `move-op` production limited to the four move operations. Optionally make the operation required only for `→ D`.

### N10. Nit: Small leftovers

*   The status line reads "reviewed (EGM stages 5–8, round 2)" while stage 8 is still in progress.
*   The Example walkthrough's numbering (1–6) does not match the algorithm's steps (1–8).
*   §5 *answer* says the question "moves" into `Resolved`, which collides with *move*, the change that writes History. "Is filed under `Resolved`" would avoid that.
*   The remaining open earlier Nits: ZO-5 names, ZO-6 thrash, ZO-9 MADR, F9, F10, F11 (forked question then answered) and m9.
