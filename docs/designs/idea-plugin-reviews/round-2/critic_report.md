# Stage 7: Critic Review

* **Target:** `docs/designs/idea-plugin.md`, FeatureRange lines 1–459
* **Context (normative):** `docs/designs/idea-grammar.md`
* **Stage:** 7 (Critic Review), single pass
* **Date:** 2026-12-15
* **Commit:** 72ad7bf
* **Reviewers:** egm-design (standard: feature-spec-standard), egm-structural (standard: feature-spec-standard), egm-style
* **Focus:** coverage of the full release-1 grammar (kinds R, A, Q, O, I, CN, RK, D; links incl. `addresses`, `meets`, `fails`, `threatens`, `mitigates`, `contradicts`; notes `confirmed by`, `priority`, `reopened`, risk state; operations incl. `prioritize`, `mitigate`, `accept`, `reopen`, `close`, auto-reopen, resolve listings) by the writer, `idea check`, hooks, session start, stalled signals, the skill and the idea standard.
* **Settled, not re-argued:** EGM is a hard dependency; closing is the person's call; branch collisions are only detected; resolved ideas stay in the main folder.

Line numbers refer to `idea-plugin.md` unless prefixed `G§` (grammar section).

## Coverage matrix (summary)

| Grammar element | Writer (`record` etc.) | `idea check` | Hooks / session start | Stalled signals | Skill | Idea standard | Fresh-reader check |
|---|---|---|---|---|---|---|---|
| R + `priority` note, default `must`, `won't` | Implicit via G§10 only; `prioritize` never named | Failing-`must` warning listed (L244) | Not surfaced | n/a | Not mentioned | Not stated in range (only in Phase 5, L579) | Not mentioned |
| O + `addresses`, choose = promote, reject = kill | Implicit via G§10 | n/a | n/a | O→CN counts as progress (consistent) | Not mentioned | Not stated in range | Not mentioned (G§11 "option really meets") |
| RK + states, `threatens`, `mitigates`, `mitigate`/`accept`/`reopen`/`close` | Only `close` named (L189) | "risks whose threatened entries are all gone" (L244); closed-row rule (inv. 5) missing | Not surfaced | Risk work counts as "no progress" | Not mentioned | Not stated in range | Not mentioned (G§11 "mitigated enough") |
| `meets` / `fails` | Implicit | Warning listed | Not surfaced | n/a | Not mentioned | Not stated | Not mentioned |
| `contradicts` | Implicit | Info listed | n/a | n/a | Not mentioned | — | "links make sense" only |
| `confirmed by` / `confirm` | `confirm` never named | Inv. 7 placement missing | n/a | n/a | Not mentioned | "confirmation rule" (L579, out of range) | "earned its type" |
| Auto-reopen of questions | L190 (yes) | Inv. 8 missing | n/a | Reopen is not progress (consistent by reference) | Not mentioned | — | — |
| Pruned question whose answer stopped standing | Not in result fields (L168) | n/a | n/a | n/a | Not mentioned | — | — |
| Resolve listings (open Qs, risks not closed, failing `must`) | L174, L200 (yes) | n/a | n/a | n/a | Only "questions still open" (L308) | — | — |

## egm-design (1 Blocker, 7 Major, 9 Minor)

### Blocker

* **B1. `idea check` enumerates fewer checks than the grammar's invariants.** *Integrity check* (L244): "`idea check` reports, per idea: a header field missing, … `movements` not equal to the number of move rows in History; a forked question without its back link …". G§11 says `idea check` verifies all eleven invariants. The enumerated list omits: inv. 5 (History *Old* not live; *New* allocated, or `-` only on a `closed` row whose *Old* is a risk); inv. 6 first half (every move row is a legal pair, e.g. a hand-written `R → CN` row or `RK → D` row); inv. 7 (notes and kind-specific links on allowed kinds: `threatens` only on risks, `meets`/`fails` only on O/CN, `addresses` only on options, `priority` only on requirements, risk state notes only on risks, `confirmed by` only on conclusions); inv. 8 (every `Resolved` question's answer stands; every open question with `answered by` has a later `reopened` note); inv. 10 (no `imported` CN); and the cross-idea half of inv. 4 (`in IDEA-NNN` allocated there). These are exactly the invariants the full grammar added or sharpened. Because the Goals promise outside edits are *detected* (L43) and the test plan keys on "every check named in the Technical Plan" (L621), a shell-edited file carrying a risk note on a question, an illegal move row or an imported conclusion would pass `check` and the omission would propagate into tests. **Fix:** replace the enumeration with "every invariant of `idea-grammar.md` §11, plus: a file changed outside the writer, an idea listed in the index with no file", or enumerate all eleven.

### Major

* **M1. The directive set is listed incompletely and inconsistently.** *Recording a report* (L185): "directives (`move`, `merge`, `answer`, `link`)". G§10 defines ten: `move`, `merge`, `answer`, `link`, `confirm`, `prioritize`, `mitigate`, `accept`, `reopen`, `close`. L189 then refuses "`close` directives unless `--reconcile`", a directive the list at L185 never introduced; `confirm`, `prioritize`, `mitigate`, `accept` and `reopen` appear nowhere in lines 1–459. L190 "applies each directive and adds its History row" is also wrong for six directives that add a note and no History row (only `move`, `merge`, `close` add rows). **Fix:** list all ten, say which add notes (dated today, G§10) and which add History rows, and that `**reopen**` is accepted only on a risk (question reopening is never requested, G§5).
* **M2. The skill and the idea standard do not cover the new kinds.** *The skill* (L301–310) and L312 say nothing about requirements and priority (`must` default; `won't` to drop scope vs. invalidating), options (record alternatives as options with `addresses`; choose = promote `O→CN`; reject = kill `O→D`; choosing does not answer the question, so the same report should also `answer` it, G§5), risks (`threatens`; when to `mitigate`, `accept`, `reopen`, `close`; that risks are never moved), `meets`/`fails` weighing, `contradicts`, or `confirm`. "how to write a report (format, placeholders, provenance, links, escaping)" omits directives and notes entirely. Phase 5 (L579) assigns some of this to the standard, but the feature spec's description of both artifacts is the contract and is silent. **Fix:** extend the skill bullets and state what the standard covers per kind.
* **M3. Person-owned decisions inside a report are not guarded by the skill.** G§3: `accept` names "a person [who] decided to live with it"; `confirmed by` records who agreed; requirement priority is the problem-owner's. The spec gives careful person-confirmation flow for closing (L200, L308) but none for `accept`, `confirm` or `prioritize`, which the writer cannot verify and which change what `resolve` lists (an accepted risk is still listed, but a `must` re-prioritized to `should` silently removes a failing-`must` warning and resolution line). **Fix:** the skill must say the agent asks the person before `accept`, before `confirm` on someone's behalf, and before changing a priority; the fresh-reader check should flag priority downgrades that remove a failing-`must`.
* **M4. Resolve listings are stated three different ways.** Writer: "result lists questions left open, risks not closed and conclusions that fail a `must`" (L174, L200, consistent with G§8). Goals: "lists any questions still open so the person closes knowingly" (L48). Skill: "closing (asking the person to confirm the idea is finished, agreeing a one-line summary, and naming any questions still open)" (L308). The person is therefore told only about open questions before agreeing, and learns about open risks and failing `must`s after the idea is already resolved. That defeats "closes knowingly". **Fix:** Goals and skill name all three lists, and the skill shows them before `resolve` (e.g. from `idea check IDEA-NNN` or `status`).
* **M5. The writer's result does not carry auto-reopen or the pruned-question notice.** G§5: "the writer's result names that question … so the agent can ask it again"; auto-reopen changes the file as a side effect of a move. `record`'s result is "`assigned` (placeholder → number), `warnings`" (L168). Nothing says which questions were reopened or which pruned questions lost their answer, and the skill (L301–310, incl. `summaries`, L310) does not tell the agent to report either to the person. Since the agent does not re-read the file per message (L293 "the writer's JSON result tells it what changed"), a silently reopened question is invisible to the agent. **Fix:** add `reopened: [Q-…]` and `pruned_unanswered: [{id, headline}]` (or named warnings) to the result, and a skill rule to surface them.
* **M6. The fresh-reader check omits judgments the grammar assigns to it.** *Fresh-reader check* (L316–320) checks re-entry, "whether each entry has earned its type", and "whether links make sense, and whether any conclusion rests on a discarded entry". G§11 lists judgments "reviewed by the fresh-reader check": whether a `stated` entry says only what the person said, whether an option really meets a requirement, whether a risk is mitigated enough. None is in the list. The last check in L320 is mechanical (`idea check` already reports it). **Fix:** align the list with G§11 and drop the mechanical item or mark it as a cross-check.
* **M7. Risks & Mitigations does not cover failure modes introduced by the full grammar.** The table (L326–339) predates R/O/RK. Unaddressed: (a) whole-report refusal (L187) with ten directive forms and link-shape checks raises the rate of refused reports and token cost of resubmission, with no dry-run or partial-error listing beyond "naming the report line"; (b) link targets of `meets`, `fails`, `threatens`, `mitigates`, `rests on` may be `in IDEA-NNN`, so `record` must read other idea files to check "Points to" (G§10) while holding the lock, including archived ones; (c) auto-reopen cascades (one demotion reopening several questions) surprising the agent (ties to M5). **Fix:** add rows with mitigation and detection.

### Minor

* **m1.** L187 "checks the report against the grammar" should state explicitly the G§10 rules that are refusals: link shape per G§4 "Points to" (including cross-idea targets), directives on non-live identifiers refused with the forward location, a heading with a real number refused, `D` new entries refused, a priority note on a new R omitted for `must`.
* **m2.** Stalled signal "Questions frozen" (L276) counts reports that only weigh options, mitigate/accept risks or prioritize requirements as no progress. Consistent with G§7, but the spec should say so explicitly so the signal is not read as "nothing happened".
* **m3.** Session-start context (L259) lists open-question counts only; it does not surface open risks, failing-`must` warnings or recently reopened questions, which are the items most relevant to re-entry. Consider counts.
* **m4.** Stalled ranking (L272–278) does not say whether resolved ideas are ranked; "Nothing landed" is meaningful for them too, "Seed never grown" is not.
* **m5.** CUJs exercise R and O only in CUJ 1; no CUJ covers choosing/rejecting an option, a risk's life cycle, a priority change or a failing `must`. Phase 6 walks only CUJs 1–4 live, so these paths are never exercised end to end.
* **m6.** Goal L44 "every citation still resolves after an entry is moved, merged or pruned" omits `closed` risks, whose citations resolve to `-` (G§6). Goal L47 "No answer is lost" omits auto-reopen, the grammar's main mechanism for it.
* **m7.** L244 "risks whose threatened entries are all gone" vs G§4 "all been discarded or pruned"; "a conclusion failing a `must` requirement" vs G§4 "a *live* conclusion that fails a *live* `must`" (latest `priority` note counts). Use the grammar's wording.
* **m8.** `idea check IDEA-NNN` (L179) must read other ideas to evaluate cross-idea `threatens` (risk reported when targets gone), `fails` (target priority) and inv. 4/9; say so.
* **m9.** Index (L223) has `"archived": false`, which is not a header field, while L227 says "It holds nothing that is not in the headers" and G§11 inv. 11 says "exactly the values in its header". State that `archived` is derived from `status`, or drop it.

## egm-structural (0 Blocker, 2 Major, 6 Minor)

### Major

* **S-M1. Partial restatements of normative grammar content are the structural cause of drift.** The spec says the grammar "is normative; this one says how the plugin implements it" (L147), but then restates grammar content in partial, enumerated form: directive list (L185), check list (L244), state diagram (L204–215, a relabelled copy of G§2), resolve list in Goals (L48) and skill (L308), reviewer checks (L318–320). Each enumeration is now behind the grammar (see B1, M1, M4, M6). **Fix:** where the spec restates, either reference by section (`idea-grammar.md` §11) or enumerate completely; drop the duplicate state diagram or mark it "per G§2".
* **S-M2. No place in the spec says how each grammar construct is implemented.** The standard requires the Proposed Architecture to cover component layout and data flow. For R/O/RK, notes and the new directives, the architecture section gives one summarizing sentence (L151) and nothing per component. A reader cannot tell from lines 1–459 which component handles priority, risk state or auto-reopen. **Fix:** add a short "Grammar coverage" table (rows = grammar constructs, columns = writer / check / hooks / skill / standard / reviewer), similar to the matrix at the top of this report.

### Minor

* **S-m1.** Header block L4–5: Status "reviewed (EGM stages 5–9 and one re-audit)" and Date 2026-12-13 predate the full-grammar change at this commit; update both.
* **S-m2.** Goals L40 "Terms used here are defined in the Technical Plan" — terms are defined in "Words used in this document" (L23) and in the grammar; "report", "directive", "note", "live", "allocated" are used (L168, L185) before or without definition.
* **S-m3.** "Words used in this document" is a bold run-in paragraph inside Overview rather than a heading; it is the spec's glossary and should be findable (e.g. H3 "Terms").
* **S-m4.** Alternatives Considered contains no alternative for the modelling choices the grammar added (requirement priority vs. a Criterion kind, options as a kind, risks with states vs. risks as insights). They are recorded only as "Decisions made" in the grammar, without rejected alternatives; the standard's Alternatives Rule is not met for them anywhere. Not re-arguing the decisions, only where the rationale lives.
* **S-m5.** Future Improvements (L454–456) is an H2 with only a link; acceptable, but Open Questions (L72) and Alternative K (L413) point to "Future Improvements" by name, which now holds only a link; point to `docs/roadmap.md` directly.
* **S-m6.** Subcommand table (L165–181) uses `\|` inside code spans; renders correctly in GFM but not in all Markdown renderers. Consider "or" in prose.

## egm-style (0 Blocker, 2 Major, 8 Minor)

### Major

* **ST-M1. "Close" means two different things.** The glossary defines *Close* as ending an idea's active life (L23: "*Close*: end an idea's active life, either by *resolving* it … or *archiving* it"), and the spec already renamed TinkerBuild's `resolve` relation because "'resolve' now names closing an idea" (L152). Yet L189 introduces a `close` directive that closes a *risk*, and the resolve listing speaks of "risks not closed" (L174). A reader (or the agent) cannot tell from "close" whether an idea or a risk is meant. **Fix:** always qualify ("close a risk", "the risk `close` directive") or add the risk sense to the glossary; same for "reopen" (risk directive vs. automatic question reopen).
* **ST-M2. "link" names two unrelated operations.** The `link` subcommand updates `resolves_into` (L170 "`link` | `IDEA-NNN (--add R \| --drop R)` | Updates `resolves_into`"), while the `link` directive in a report adds an entry link (L185). With the new link types (`meets`, `threatens`, `mitigates` …) the agent will be told to "link" entries far more often, and `idea link IDEA-001 --add R-2` is a plausible wrong call (`R` is also now the requirement prefix, and the placeholder `R` in the usage column reads as one). **Fix:** rename the subcommand (e.g. `resolves-into --add/--drop`) or rename the argument placeholder and add a note.

### Minor

* **ST-m1.** "entry type(s)"/"earned its type" (L21, L36, L60, L319) vs. the grammar's "kind". Use "kind" throughout.
* **ST-m2.** L17 "the agent does not reason about them or spend tokens on them; it spends tokens only on the content it reports." CALIBRATE: it also spends tokens reading results and the file.
* **ST-m3.** L355 "at no risk"; L369 "costs nothing". CALIBRATE to the specific claim (no data loss, because the index is rebuildable).
* **ST-m4.** L426 "Rebuilds something EGM already does well." Subjective; CALIBRATE to a concrete trade-off (duplication, maintenance).
* **ST-m5.** L413 "Rare in v1" is unbacked. CALIBRATE or DROP.
* **ST-m6.** L293 "roughly 12,000–20,000 tokens" gives no basis (tokens per line assumed). CALIBRATE with the assumption.
* **ST-m7.** L21 "This plugin builds on EGM rather than shipping a reviewer of its own." Repeated in Non-Goals (L66) and Alternative M; DROP one.
* **ST-m8.** L151 lists prefixes with glosses for some (`R` requirement, `O` option, `RK` risk) but not others (`A`, `Q`, `I`, `CN`, `D`); gloss all or none.
