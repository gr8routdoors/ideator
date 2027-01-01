# Stage 7: Structural review

*   **Target:** `docs/designs/idea-hostile-review.md`, lines 1–572 (Overview through Future Improvements).
*   **Standard:** `.claude/skills/egm/resources/document_standards/feature-spec-standard.md`.
*   **Context read:** `idea-hostile-review-brief.md`, `idea-import.md` (section structure, quoted headings, OQs), `idea-grammar.md` (section numbers), `docs/roadmap.md` (working-tree version, with the uncommitted release 3/4 edit), and the code at `0b9fead` for the line references the feature range cites.
*   **Persona:** Structural Goldfish, Mode: REVIEW.

## Structure map

H1 title; H2: Overview (H3 Background, Terms), The Problem, Goals, Non-Goals, Open Questions, Critical User Journeys (H3 CUJ 13–17), Technical Plan (H3 What changes, Changes to the grammar, The Flaw entry [H4 The Flaw types, Who the reviewer is, Fixing a Flaw, Accepting and rejecting, The written form of a Flaw, Invariants], Gates, Migrating release 2's contradictions, Changes to staging files, The hostile review step by step, The import matching table, Consistency checks and Flaws, Changes to `idea check`, Hooks and status, Settings, The idea standard, The skill, Data, Security and privacy), Risks & Mitigations, Alternatives Considered (H3 A–F), Non-Functional Requirements, Additional Resources, Future Improvements.

Every section the standard requires is present (problem, goals and non-goals, architecture, alternatives, risks). The H2 order matches `idea-import.md`. No heading level is skipped; every fence is closed; every table has a consistent column count. Every `G§n` cited (1, 3–13) exists in `idea-grammar.md`. Every `I"…"` target exists in `idea-import.md` as a heading or a bold paragraph label, with the exceptions in Minor 4. Import OQ7, OQ8 and OQ23 exist and say what this document attributes to them. The code references `apply.py:377–386`, `apply.py:459–464`, `store.py:258`, `store.py:577–579`, `review.py:215` and `staging.py:893` resolve at `0b9fead` to the code described.

## Blocker

None.

## Major

### M1. CUJ 13 and CUJ 14 number the Flaws inconsistently with the merge rule (CUJ 13 step 6; CUJ 14 steps 1 and 4)

G§13 and I"The import staging file" number placeholders at merge in order of appearance within a section (grammar line 527, import example line 779). CUJ 13 keeps FL-new1, 2, 3, 5, 6, 9 and rejects FL-new7. In placeholder order the merge gives FL-new5 (the gap about the window) the number FL-4, and FL-new7 a number between them, not FL-7. CUJ 13 step 6 says "FL-1 to FL-6 created, FL-7 created and rejected", and CUJ 14 step 1 calls the window gap FL-3 and step 4 lists FL-6 as a further gap. The CUJs are the fixtures for Phase 2's and Phase 3's exit tests, so the mismatch reaches the test plan.

*Fix:* either state the numbering of a rejected-at-staging Flaw (for example, "a staged Flaw rejected at merge takes its number after the kept ones", in "Changes to staging files" and item 13) and renumber CUJ 14 so the window gap is FL-4; or reorder CUJ 13's list so the window gap is FL-new3 and say which placeholder FL-7 came from.

### M2. Alternatives Considered does not meet the Alternatives Rule in full (Alternatives Considered, A–F)

*   Alternative D's rejection ("this is the problem the release solves") is circular; it states no technical or scope trade-off.
*   Alternative F has no description of the design, only a rejection.
*   The sibling uses Pros / Cons / Reason for Rejection for each alternative (I"Alternatives Considered"); this section uses a one-line *Rejected:* with no pros, so a reader cannot see what each option would have bought.
*   Three of the design's main choices have no alternative recorded anywhere (neither here nor in an OQ): running the hostile review outside the staging machinery (the reviewer's Flaws shown in chat and recorded by a plain report after the person agrees); `reviewed` as a new provenance kind rather than `stated` plus a reviewer note; leaving Flaws out of quick checks entirely ("Decided by the lead while drafting" lists these without alternatives).

*Fix:* give each alternative the sibling's three-part form; replace D's reason with the concrete loss (no link from a comment to the entries it undermines, no recorded resolution, no gate; Problem section's three points); add a one-sentence description to F; add alternatives G (review outside staging) and H (no new provenance kind), each with a concrete rejection, and point the lead's drafting decisions at them.

### M3. Risks & Mitigations omits the release's scalability and branch risks (Risks & Mitigations; Non-Functional Requirements, "Cost of a hostile review")

The standard requires scalability limits and failure modes. Missing rows:

*   **Cost and context of a hostile review.** NFR sets no target before Phase 0 and the bundle holds sources under 400 lines whole plus paths to longer ones, so a review of a 1,000-line idea with several long sources has no bound. Release 2's table has a row for a long source exceeding the context; this one has none.
*   **Migration on any write, on several branches.** Migration runs on the first write of any command, so two branches that each write an unmigrated idea both add `## Flaws` and `FL-1` for the same pair, or number later Flaws apart. The existing row covers missed or duplicated cross-idea pairs within one checkout, not across branches.
*   **A Flaw in another idea blocks this one (OQ6).** The person confirming here may not be able to settle a Flaw held in another active idea; the refusal says "settle it there", but no row states the effect or a mitigation.

*Fix:* add the three rows with effect, mitigation and detection; in NFR, state an upper bound or the fallback (for example, the 400-line rule and a cap on sources per review) even if the number waits for Phase 0.

## Minor

1.  **Status line vs Open Questions** (line 4 vs line 98). The status says "Open questions OQ1–OQ7 await Devon"; Open Questions says OQ1–OQ6 need Devon and OQ7 records a position. *Fix:* "OQ1–OQ6 await Devon; OQ7 follows import OQ23."
2.  **Overview vs Goals vs brief on staging choices.** Overview (line 14) says "keeps, drops or rejects"; Goals (line 76) "keeps, drops, rejects or accepts"; the brief's Agreed shape item 2 says "keeps or drops". Reject and accept at staging are OQ3's recommendation, not decided. *Fix:* use one list in all three places and mark it "(OQ3)" in Overview and Goals.
3.  **Terms vs "Who the reviewer is".** Terms (line 46) lists five reviewer sources; the table (lines 254–261) has six, including `agent`. *Fix:* add "the agent" to the Terms entry.
4.  **Cross-references that do not name a heading.**
    *   "Findings kept as Flaws" (lines 106, 233) is a bold bullet in "Consistency checks and Flaws", not a heading. *Fix:* cite "Consistency checks and Flaws".
    *   "`contradicts` is retired; raise a contradiction Flaw" (item 5, line 200) is quoted as a section but is a refusal message in Phase 1 step 3. *Fix:* cite "Phase 1, step 3".
    *   ("Phase 0") in OQ4 (line 103): the heading is "Phase 0: Prototypes".
    *   I"The import, step by step" (line 427): the heading is "The import, step by step (the skill)".
    *   I"Alternative H" (line 524): the heading is "Alternative H: Commit findings with the idea".
    *   The `P"<heading>"` notation is defined (line 7) and never used. *Fix:* drop it, or keep it only if a later section uses it.
5.  **"Invariants" and "The written form of a Flaw" are nested under "The Flaw entry"** (H4, lines 283, 325). Both change file-wide productions (`idea-file`, `operation`, `resolution-line`) and History invariants, not only the Flaw entry. *Fix:* make them H4s under "Changes to the grammar" or H3s of their own, keeping item 12 and 14's quoted names.
6.  **"What changes" table omits two parts the plan modifies.** `idea-import.md` itself (Phase 1 step 1 rewrites its table and its findings section) and the import matching table (skill) have no row. *Fix:* add a row "Release 2 design (`idea-import.md`)" and fold "The import matching table" into the Skill row.
7.  **No "Who implements each part" section.** The sibling has one (I"Who implements each part"); here the writer/agent split is spread across "The hostile review, step by step", "The skill" and the Gates. *Fix:* add a short table: writer (parsing, gates, migration, staging, bundle), agent (running the reviewer, validating lines, writing the report, asking for reasons), reviewer (proposing lines).
8.  **"Phase 0 results" and "Phase 5 results" are referenced but have no placeholder** (plan, lines 597, 697; NFR line 548 depends on Phase 0). *Fix:* add both H2s at the end with "Not yet run.", as the sibling has them.
9.  **Future Improvements is not tied to the roadmap.** The sibling opens with "Tracked in docs/roadmap.md"; here "Several reviewer personas" and "Counting Flaws per review and per reviewer" are on no roadmap list, and "A reviewer of the plugin's own for idea files (release 4)" merges two separate release 4 items ("An EGM reviewer or standard made for idea files" and "A reviewer of the plugin's own, only if EGM no longer fits"). *Fix:* add the two items to the roadmap's Backlog, or say they are not tracked; cite the two release 4 items as they read.
10. **Roadmap wording left from release 2.** The Backlog item "A lifetime count of conflicts recorded and settled per idea … Contradictions do not count as thrash" uses the open-conflict vocabulary release 3 retires; the release 4 item on lightweight reviewer agents names only the consistency checks, though the hostile reviewer also runs as a `general-purpose` subagent (step 4). *Fix:* reword the Backlog item in terms of contradiction Flaws; say whether the release 4 agents cover the hostile reviewer.
11. **Roadmap move vs the request.** The request to the coordinator named "pinned source IDs" among the release 3 items moving to release 4; the roadmap's release 3 had no such item (sources with identifiers are in the Backlog), and the brief and the roadmap edit move "An EGM reviewer or standard made for idea files" instead. *Fix:* confirm with Devon whether "Sources with their own identifiers" should move from Backlog to release 4.
12. **Alternative to OQ1 has no Risks row of its own.** Fine as is, but the OQ1 risk row's mitigation cites "the alternative keeps the strict rule for contradictions", which is not a mitigation of the chosen design. *Fix:* drop that clause or move it to OQ1.

## Outside the reviewed range (noted, not classified)

*   Phase 1's exit test (line 627) depends on Phase 2's step 6, and step 3 moves `open_conflicts` callers to `open_flaws` in Phase 1 while the gate that reads them (step 5) is Phase 2. The NFR Compatibility bullet (line 551) says the changed tests are "listed in Phase 2". Either move the test rewrites and the caller rename into Phase 1, or let Phase 1's exit test exclude those tests.
*   "Tests for Phase 1" (line 623) is the only test step without a number.
