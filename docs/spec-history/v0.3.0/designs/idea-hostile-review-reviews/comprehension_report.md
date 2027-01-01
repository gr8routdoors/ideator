# Stage 6: Comprehension review

Target: `docs/designs/idea-hostile-review.md`. Lines 1–572 are the feature range; lines 573–705 are the implementation plan. I read only this file.

## Paraphrase: feature range (lines 1–572)

### What this proposes

Release 3 adds a new entry kind, the Flaw (`FL`), to idea files. A Flaw records a problem a reviewer found in the idea. It has one of five fixed types (contradiction, inconsistency, error, gap, unsupported), a `reviewed` provenance that names who raised it, and a `targets` link to zero or more entries (exactly two for a contradiction). A "hostile review" is a fresh reviewer subagent (EGM's design critic persona, or a built-in brief if that persona is missing) that reads the whole idea and, optionally, the source documents, and writes Flaw lines. The agent checks the lines and stages them as an import. The person keeps, drops, accepts or rejects each one, then approves, and the merge writes them into the idea.

A Flaw stays open until the person closes it in one of three ways. Fixed: it moves under `### Fixed` with a `fixed by` link to the entry that settles it, and comes back if that fix stops standing. Accepted: it stays with a `state: accepted` note and a reason, and is listed in the Resolution line. Contradictions cannot be accepted. Rejected: it leaves the file as a `rejected` History row with the reason. An open Flaw blocks confirming any conclusion it targets (following identifiers forward), and any open Flaw blocks resolving the idea, including across ideas. Release 2's `contradicts` link and its "open conflict" rule are retired. The first write by release 3 migrates each open conflict into a contradiction Flaw. A consistency-check finding can also be kept as a Flaw. Quick checks ignore Flaws, and the full check reads them but does not report on them.

### How the existing system works, per this document

An idea is one Markdown file of numbered entries (requirement, assumption, question, option, insight, conclusion, risk, discarded). Each entry has provenance, links and notes, and all writes go through a writer CLI (`bin/idea`) that applies "reports" of new entries and directives. An entry is "standing" while it is live and not discarded, set aside or invalidated. History rows let an identifier be "followed forward" to its current form. Release 2 added imports: proposed entries are staged in a staging file against a target idea, the person reviews them item by item, and an approved merge writes them in one go. It also added quick and full consistency checks. Their findings are local per checkout, and any open finding gates confirming, merging-with-confirm and resolving. Release 2 recorded contradictions with a `contradicts` link. While any such pair of standing entries existed, no conclusion in the idea could be confirmed and the idea could not be resolved. A conflict was settled when one side stopped standing.

## Paraphrase: implementation plan (lines 573–705)

### What this proposes

Building waits for three things: release 2 merged and tagged, Devon's decisions on OQ1–OQ7, and Phase 0. Phase 0 prototypes the hostile reviewer on two synthetic documents with 15 planted problems each. A decision rule picks the persona and the default model: at least 80% caught, at most 3 false Flaws per run, and at least 90% of caught Flaws with the right targets. It also runs migration over release 2's test fixtures. Phase 1 changes the grammar document and the parser modules (`grammar.py`, `document.py`, `report.py`, `stagingfile.py`, `check.py`). Phase 2 changes `apply.py` and `store.py`: the `flaw` directives, reopening and re-adding, the confirm and resolve gate, migration and `idea migrate`, and prune. It also rewrites the release 2 tests that wrote `contradicts`. Phase 3 changes staging, the review bundles, status and hooks, and adds `stage --hostile`. Phase 4 updates the skill, the standard, the new hostile brief and packaging. Phase 5 runs CUJs 13–17 end to end with real Claude Code. Each phase has an exit test tied to particular CUJs.

### How the existing system works, per this document

The code is a Python package under `plugins/idea/lib/idea/`, with tests under `tests/`. The release 2 conflict logic lives in `Idea.open_conflicts`, called from `apply.py`, `review.py`, `staging.py`, `status.py` and `store.py`. The confirm precondition is at `apply.py:459–464`, the take-down precondition at `apply.py:377–386`, and the resolve refusal at `store.py:577–579`. `store.writing()` wraps every save, and `other_linking` finds other ideas that link into an idea. Line numbers refer to commit `0b9fead` on the release 2 branch.

## Findings

### Major

**M1. CUJ 15 contradicts CUJ 14 and gives no sign that it is a separate branch.**
Scope: CUJ 14 steps 4–5; CUJ 15 steps 1–3.
CUJ 14 resolves IDEA-014 (step 4) and prunes FL-3 (step 5). CUJ 15 then says "In IDEA-014 (still active)" and reopens FL-3 "back under `## Flaws`", which only works if FL-3 was not pruned. Step 3 even says "Had FL-3 been pruned", as if it had not been. A reader who follows the journeys in order can't reconcile them. CUJ 15 needs to say that it branches from CUJ 14 step 3 (before the resolve and the prune), or CUJ 14 should neither resolve nor prune. CUJ 14 is also out of order inside itself: step 5 says "Before resolving", but resolving already happened in step 4.

**M2. Fixing an accepted Flaw breaks invariant 14.**
Scope: "Changes to the grammar" item 6 (*fix*: "An open or accepted Flaw moves into `### Fixed`"); "Invariants" 14 ("Its latest `state` note is not `accepted` while it is under `### Fixed`").
The fix directive adds a `fixed by` link but no `state` note. So an accepted Flaw that is then fixed sits under `### Fixed` with `accepted` as its latest state note, which invariant 14 makes a failure. The document needs to say one of three things: fix adds a `state: open` note, fix requires an open Flaw, or invariant 14 ignores the state under `### Fixed`. A reader can't tell which rule is meant.

**M3. A staged `fixed by` on a staged Flaw is used but not allowed.**
Scope: "Changes to staging files", Changes bullet; "The import matching table", second row.
The staging rules allow only `→ accepted` and `→ rejected` on a staged Flaw ("on a staged Flaw (`→ accepted`, `→ rejected`, OQ3)"). The full set of four is allowed only on a Flaw already in the target. The matching table then stages `C-n · **flaw FL-new1 → fixed by <entry>**` on a staged Flaw. Either the staging rule is incomplete or the matching table describes a change the staging file refuses.

**M4. Phase 1's exit test depends on work scheduled in Phase 2, and Phase 1 removes the release 2 gate before the Flaw gate exists.**
Scope: Phase 1 step 3 ("`open_conflicts` callers move to `open_flaws`"); Phase 1 exit test ("changed as listed in step 6"); Phase 2 steps 5–6; "Non-Functional Requirements", Compatibility ("listed in Phase 2").
Phase 1 must pass the whole suite with the release 2 tests already rewritten "as listed in step 6". Step 6 is in Phase 2, and it rewrites those tests to write contradiction Flaws, which only Phase 2 step 5 knows how to apply. Phase 1 step 3 also moves the confirm and resolve callers from `open_conflicts` to `open_flaws`, while the Flaw gate itself (step 5) arrives in Phase 2. As written, a reader can't see how the suite is green at the end of Phase 1. Either step 6 moves into Phase 1 (or partly into it), or the Phase 1 exit test is narrowed.

### Minor

**m1. "reopen" means two different things.**
Scope: Overview ("directives that fix, accept, reopen and reject a Flaw"); "Accepting and rejecting" (`→ open`); grammar items 8–9 (`*reopened:*`).
The Overview calls `flaw → open` (taking an acceptance back) "reopen". Elsewhere, reopening means the writer moving a fixed Flaw back when its fix stops standing, which writes a `reopened` note. Use a different word for the `→ open` directive.

**m2. "come back once" conflicts with "each time".**
Scope: Overview, grammar bullet ("Fixed Flaws … come back once if their fix is undone"); grammar item 8 ("This happens each time").
Reopening happens every time. Only the re-adding of a pruned Flaw happens once. The Overview sentence reads as if both happen once.

**m3. The open-question count is inconsistent.**
Scope: header Status ("OQ1–OQ7 await Devon"); Open Questions intro ("OQ1–OQ6 need Devon; OQ7 records…"); Decision gate ("Devon has decided OQ1–OQ7"); OQ7 mapping ("nothing to build").
Say once whether OQ7 needs Devon.

**m4. The staging choices are listed inconsistently.**
Scope: Overview ("keeps, drops or rejects"); Goals and the step-by-step ("keep, drop, accept or reject").
The Overview leaves out accept.

**m5. Terms used but not defined in this document.**
Scope: as listed.
- "layer 1" and `--session` (Gates, first paragraph). The reader can't tell what layers exist.
- "record" and "record gates" (Overview; Gates). This is only partly explained by the parenthesis.
- "the prefix" (Reviewer files; Hooks, "adds `--critic PATH` to the prefix").
- "re-entry test" (Risks, last row; Alternative F).
- "budget" (The skill, Pruning: "when the idea nears its budget").
- "the ladder" (grammar item 1: "off the ladder").
- "movement" (grammar item 6, "Not a movement"; item 11).
- "demoted" and "demotion" (Fixing a Flaw).
- `--entry` on resolving a finding (CUJ 17; Consistency checks).
- `last_used`, Changes' `how`, `effects_changed` (Changes to staging files).
- "stages 5–9" (Verification Plan).

**m6. "merge" is overloaded.**
Scope: grammar item 6 ("**merge** applies to two standing Flaws of the same type").
This is the entry-merge directive of G§5. Everywhere else in the document, "merge" means merging a staging file. The Background never introduces the entry-merge directive.

**m7. Cross-idea targets in reviewer output can't be checked as described.**
Scope: "The hostile review, step by step", step 5; "The hostile bundle".
The reviewer may name `I-3 in IDEA-002`, and the agent checks "that each target is a standing entry (from the bundle)". But the bundle holds only the target idea. The document doesn't say how the reviewer knows another idea's entries, or how the agent checks them.

**m8. How "already recorded" is judged is not stated.**
Scope: step 5 ("A line that repeats a Flaw the idea holds … is left out as 'already recorded'").
The document doesn't say whether this is the agent's judgment, a match on targets and type, or something else.

**m9. Hostile review of an idea not yet migrated.**
Scope: "The hostile review, step by step"; "Migrating release 2's contradictions".
Staging reads the idea "as it is", so the reviewer sees `contradicts` links rather than contradiction Flaws. It may then propose a Flaw that duplicates one the merge's migration creates. The document doesn't say whether `stage --hostile` migrates first.

**m10. A legacy pair with a `contradicts` link on both sides.**
Scope: "Which pairs" ("migrated into the idea that carries the link").
When both entries carry the link and sit in two active ideas, the rule names no single idea.

**m11. A phrase that can't be followed.**
Scope: "Fixing a Flaw", "A fix stands" ("stands through supersession as an answer does (G§5: set aside by `supersedes`, and its superseder's fix stands)").
"its superseder's fix stands" doesn't parse: a superseder is an entry, not a Flaw, and has no fix. Restate it as: the superseding entry, followed forward, stands.

**m12. CUJ 7 is cited but defined elsewhere.**
Scope: Gates ("an import may record a contradiction (CUJ 7)").
CUJ 7 is in `idea-import.md`. Point to it or restate it.

**m13. The OQ-to-steps map leaves out step 12.**
Scope: Decision gate, OQ4 line.
`hostile_model` is read as a setting in step 12, but the OQ4 line lists steps 11, 13 and 14.

**m14. The `--source` form appears before it is defined.**
Scope: CUJ 13 step 2.
`--source docs/designs/scheduler.md docs/designs/scheduler.md` repeats the path, and its `<document name> <path>` form is defined only in step 2 of "The hostile review, step by step".
