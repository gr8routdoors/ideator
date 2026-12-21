# Release 4, Phase 0: building the check bundles (notes)

Steps 2 and 3's test material of "Phase 0: Prototypes" in [`../idea-undo-and-reviewers.md`](../idea-undo-and-reviewers.md): 26 check bundles, each with its key written before any reviewer ran. Built on 2026-12-21 with the writer at `plugins/idea/bin/idea` as of branch `claude/project-thread-ikeiqb` (`bb403f6`). No plugin code was changed.

## What is here

| Path | What it is |
|---|---|
| `bundles/` | The 26 bundles, each the file the writer prepared (`.ideas/.review/<ID>/bundle-1.md`), copied unchanged |
| `bundles.json` | `{name, set, kind, path, lines, bytes}` for each bundle |
| `build-info.json` | For each bundle: the writer's check number and bundle path, the idea's line count, the identifiers the writer gave the change's entries; `idea check`'s information lines for each scratch; refused writer calls (none in a clean build) |
| `keys/` | One key per bundle, and `README.md` on the format and the scoring |
| `fixtures/` | The held-out idea (`heldout-IDEA-001.md`), the tuning base (`tuning-IDEA-001.md`), the idea of each full bundle (`*-full*.idea.md`), and the two short sources written for this phase (`tuning-source.md`, `heldout-source.md`) |
| `scripts/` | `build_all.py` rebuilds everything (about 30 s); `build_r2.py`, `build_tuning.py`, `build_heldout.py` build one set and its keys; `heldout_reports.py` holds the held-out idea's reports; `shapes.py` the six quick shapes and the full shape; `p0lib.py` the scratch repository and writer calls; `verify.py` checks bundles against keys |

The build is deterministic: the writer runs with `IDEA_TODAY` and `IDEA_NOW` set, and two consecutive runs gave byte-identical bundles and keys. Scratch repositories are under `/tmp/p0build/<bundle name>/`.

## How each bundle was made

Every scratch is a fresh git repository. The base idea is written **without** `--session`, so the writer keeps no check record. The change is then made **with** `--session p0build-session`: the writer creates the record with the base as checked (`record_baseline`), applies the change, and prepares check 1, whose bundle holds the change alone. Concretely:

*   a quick bundle of an idea: `idea --session … record IDEA-00N [--reconcile]` with the change on stdin;
*   a quick bundle of a staging file: `idea --session … stage IDEA-00N --source <document> <path>` with the staged entry on stdin; the source is under 400 lines, so the bundle holds it whole;
*   a full bundle: the planted report recorded without a session, then `idea --session … review-bundle IDEA-00N --full`.

Shape 5 (a recorded Flaw) records the Flaw, and for the held-out set its rejection, without a session after the base, so they are part of the checked state; the change then touches a target.

## Differences from release 2's bundles (set r2)

The ideas are release 2's, report for report; the rebuilt files are identical to release 2's fixtures except as below. Release 2 built its fixtures with release 1's writer and assembled its bundles by hand (`bundlelib.py`).

| Bundle | Release 2 lines / bytes | Now lines / bytes |
|---|---|---|
| IDEA-001-quick-clean | 117 / 5,286 | 118 / 5,404 |
| IDEA-001-quick-contra-insight | 115 / 5,158 | 116 / 5,276 |
| IDEA-001-quick-recorded-contra | 113 / 5,199 | 119 / 5,612 |
| IDEA-001-quick-imported-overreach | 449 / 22,453 | 450 / 22,577 |
| IDEA-001-full | 305 / 11,955 | 318 / 12,159 |
| IDEA-002-quick-clean | 362 / 16,056 | 362 / 16,154 |
| IDEA-002-quick-contra-insight | 361 / 15,960 | 361 / 16,058 |
| IDEA-002-quick-recorded-contra | 359 / 15,993 | 364 / 16,324 |
| IDEA-002-quick-imported-overreach | 695 / 33,253 | 695 / 33,356 |
| IDEA-002-full | 1,010 / 38,524 | 1,025 / 38,887 |

*   **Check numbers.** Every bundle is check 1 of its scratch (`# Check 1 of IDEA-001: quick`); release 2's were checks 4 and 6, and its staging bundles check 1 of IMPORT-001, as now.
*   **The writer's layout.** The data line under the title; "Open and dismissed findings" in place of "Dismissed findings"; the core in file order (requirements, insights, conclusions) rather than release 2's requirements, conclusions, insights; full bundles gain "Rejected and pruned Flaws" and the ideas an empty `## Flaws` section.
*   **recorded-contra.** Release 2's change carried `*contradicts:* I-2` (IDEA-002: `I-35`). Release 3's writer writes no `contradicts` link, so the same report records a contradiction Flaw (`reviewed` · agent) targeting the new insight and I-2. The bundle shows it under "Linked entries" after `FLAW (not under review)`. The contradicted insight is no longer linked, so it now sits in the core.
*   **IDEA-002's base.** Its reports carry one release 2 `contradicts` link (I-28 contradicts R-10). See the first refusal below. The link is left out of its report, and one extra report after all the base reports records the open contradiction Flaw FL-1 on I-28 and R-10, which is what release 3's migration makes of release 2's file. This adds 9 lines to IDEA-002 and shows in its full bundle; FL-1 targets no entry of any quick change, so the quick bundles do not show it. `idea check` reports it as information (`FL-1 (contradiction) is open`), with RK-9's "threatens only entries that are gone" (also in release 2's fixture).

## What the writer refused, and other behaviour worth recording

1.  **An open contradiction Flaw blocks later confirmations (IDEA-002's base).** With the Flaw recorded in the report that holds I-28, the next base report was refused:

    ```text
    $ idea --dir … --state … --default-budget 1500 record IDEA-002 --reconcile   (report of 2026-12-11: moves, confirms, answers)
    {"ok": false, "error": "IDEA-002 cannot confirm CN-1 as a conclusion: R-10, in what it depends on, is targeted by an open Flaw: FL-1 (contradiction); fix or reject it first", "hint": null}
    ```

    This is release 3's rule (G§4: an open Flaw blocks confirming a conclusion whose dependency set it targets), not a fault. Release 2's fixture was built with release 1's writer, which had no such rule. Recording the Flaw after the base reports, as above, keeps every entry and confirmation of release 2's fixture.
2.  **My own report error, refused correctly.** In the held-out idea, `**move A-1 → D** · killed · …` was refused: `report line 3: A → D is not a legal 'killed' move; A → D is 'invalidated'`. The report now says `invalidated`.
3.  **No persona.** No `--persona` was given, so every prepared check answers `"persona": null, "persona_missing": true` and copies the plugin's built-in brief to `.review/reviewer/reviewer-brief.md`. The bundles do not depend on it.
4.  **A staged requirement whose priority differs from its source** (shape 6) was staged with no warning, as expected: the writer does not judge content.
5.  **A rejected Flaw's row in a quick bundle** (held-out shape 5) reads `- FL-1 (rejected): Chiara: <reason> (was: "contradiction of I-4, I-16: I-4 and I-16 cannot both hold")`, after `REJECTED FLAW`.
6.  **Quick or full.** No quick bundle came near the 60% rule: parts 1 to 3 are 32–38% of their idea's lines in the r2 and tuning sets, and 46–49% in the held-out set (a 269-line idea with a larger core).

## The tuning and held-out sets

*   **tuning** is built on release 2's import draft idea, rebuilt from `idea-hostile-review-phase0/scripts/build_import_draft.py`'s report with the current writer (`stage --new`, `merge`). It is identical to that phase's `ideas/import-draft/IDEA-001.md` but for the empty `## Flaws` section. The idea imports the draft faithfully, problems included. Its known defects are in `idea-hostile-review-phase0/keys/import-draft.key.md`, which every tuning key's notes point to.
*   **heldout** is a new idea, "Handover between on-call shifts" (a platform team's on-call handover: incidents, alert silences, a chat bot), 269 lines, 48 entries (9 R, 2 A, 6 Q, 7 O, 15 I, 3 CN, 3 RK, 3 D) and 5 History rows, written by `open` and six reconciling reports, `idea check` clean with no warning or information. Its full bundles are 299 lines each.
*   The changes are dated 2026-12-21; the import draft's base is dated 2026-12-17, the held-out base 2026-12-01 to 2026-12-12.
*   Planted problems were written to be clear, and each key's notes name the further findings that count as the same problem. Shape 5 differs on purpose between the sets: tuning's Flaw is open (from an earlier hostile review), held-out's was rejected by the person.

## Nothing was run

No reviewer, persona or scorer was run on any bundle. The check reviewer persona and the design's section on it were not read.
