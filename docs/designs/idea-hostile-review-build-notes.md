# Idea release 3: build notes

The lead's record for building [`idea-hostile-review.md`](idea-hostile-review.md) (the spec): the decision gate's re-check of the plan against `trunk`, decisions taken where the spec is silent or ambiguous, and the release 2 tests changed (Phase 2, step 8). Phases 1 and 2 are covered here; Phases 3 and 4 add their own entries.

## Decision gate: the plan against `trunk`

The plan was written against release 2's branch at `0b9fead`. Every function and name it gives for Phases 1 and 2 was looked up on `trunk` (`e79f362`). Differences, and how each is handled:

| Plan says | On `trunk` | Handling |
|---|---|---|
| `grammar.NOTES` "maps each note to a set of kinds" | maps each note to one kind, or `None` for any kind | Changed to sets, as the plan says. `tests/test_grammar.py`'s table test reads the grammar's Notes table, which now names two kinds for `state` and `reopened`: see "Existing tests touched in Phase 1" |
| `document.parse_tail` "takes the entry's kind" | `parse_tail(line, allow_names=None)` | A keyword `kind=None` added; `None` keeps release 2's reading |
| `frontmatter.read_header` "accepts the optional `for_review` and `review` keys" | `read_header(text, fields)` is generic; staging headers are read by `read_staging_header` | `read_header` gains an `optional` list of trailing fields, each present or absent, in order; `read_staging_header` passes the two keys. Idea headers are unchanged |
| `staging._new_header`'s `last_used` keys gain `FL` | `staging._new_header` builds `last_used` from a literal key list | `FL` added between `RK` and `C`; `frontmatter._is_last_used` accepts the keys with or without `FL` |
| Prefix patterns in `document.py`, `report.py`, `stagingfile.py`, `staging.py` | as named, and two more in `staging.py` (the heading match in the staged-entry reader and the finding-item match) not named by the plan | All built from `grammar.PREFIXES` (`document.PREFIX`, `PREFIX_ALT`) |
| `closure.Graph` gives the dependency set to `apply.py` | `Graph(store, load, overrides)` needs a store for its file scan; `apply_report` has no store | `apply_report` gains `store=None`; with no store, `Graph` reads only the ideas it is given and the loader (unit tests) |
| `prunable` is in `apply.py` | yes; `store.prune` repeats the question checks inline | `store.prune` checks Flaws through a new `apply.prune_flaw_problem` beside its question checks |
| `review.write_counts` (Phase 3) | writes `open_conflicts` from `Idea.open_conflicts` | Kept on the alias until step 12; `legacy_conflicts` returns nothing for a migrated idea, so after migration a folder's counts show no conflicts until Phase 3 counts Flaws |
| The grammar's §13 example and its Example idea | `tests/test_stagingfile.py` and `tests/test_document.py` compare them with the parser and with `tests/fixtures/example-day3.md` | Left in release 2's form in Phase 1 (a release 2 file is valid in release 3); each is marked so. Phase 3 (staging files) and Phase 4 (the guide's regenerated example) update them |

Everything else the plan names for Phases 1 and 2 exists under the name given: `PREFIX`, `PLACEHOLDER_RE`, `PLACEHOLDER_HEADING_RE`, `Fakes.show_text`, `RESOLUTION_RES`, `Provenance`, `Entry`, `parse`, `render`, `Idea.open_conflicts`, `report.PREFIX`, `NEW_HEADING_RE`, `DIRECTIVE_START_RE`, `_parse_directive`, `stagingfile._PH`, `_EID`, `staging.ID_OUT_RE`, `frontmatter._is_last_used`, `apply.conflict_message`, `_take_down` and its `answers` list, `check.py`'s `pruned-answer-gone`, `report.confirms()`, `store.record`, `store.prune`, `store.resolve`, `store.other_linking`, `store._contradicts_targets`, `store.writing`, `store.adopt`, `document.new_idea`, `grammar.REPORT_LINKS`.

## Existing tests touched in Phase 1

Phase 1's exit test says no existing test changes. Two would fail on the grammar tables that step 1 and step 2 change together, so their table readers were extended; no assertion changed:

*   `tests/test_grammar.py`, `KIND_WORDS`: gains `flaw`/`flaws` (`FL`), so the Links table's new `targets` row is read.
*   `tests/test_grammar.py`, `test_notes_match_grammar`: reads an "On" cell naming several kinds ("risks and Flaws") as a set, to match `grammar.NOTES`'s new sets.

## Decisions where the spec is silent or ambiguous

(Each with its reasoning; newest last.)

*   **Fix kinds (spec "Fixing a Flaw").** The spec says a fix "is (b) exactly when the note's entry, followed forward, ends where a target, followed forward, ends", but also allows a demoted target as a fix of kind (a) and says re-promoting it undoes the fix, which (b) never allows. Reading taken (to be built in steps 3 and 5): (b) when the ends coincide **and** that entry no longer stands; a fix whose end coincides with a standing target is (a), "the entry a move of a target produced", and stands only while it is not a conclusion. (b) stays stable because nothing brings back an entry taken down.
*   **Gating an idea not yet migrated** (planned for step 5). Every write migrates the folder first, so `apply_report` meets an unmigrated idea only in unit tests or for an idea migration skipped (which a write refuses to load). Planned: `apply_report` keeps release 2's open-conflict rule for an unmigrated idea, and `legacy_conflicts` returns nothing for a migrated one.

## Where the build stopped (2026-12-17)

Devon paused release 3 for a code-quality iteration on trunk (strict typing, ruff, CI). The build stopped at a clean point, with the suite as on trunk:

*   **Done:** the decision gate's re-check (above).
*   **Step 1 (docs), in progress, backed out of the tree:** the edits to `idea-grammar.md` for "Changes to the grammar" items 1–16 are written and kept as a patch, [`idea-hostile-review-step1-grammar.patch`](idea-hostile-review-step1-grammar.patch) (applies to `e79f362` with `git apply`). They are not applied because `tests/test_grammar.py` reads the grammar's Links and Notes tables against `grammar.py`, so the doc's tables can land only together with step 2's `grammar.py` and the two test-reader extensions listed under "Existing tests touched in Phase 1". The §13 example and the Example idea are deliberately left in release 2's form (see the decision-gate table).
*   **Not started:** step 1's `idea-import.md` replacements (the "What else uses `contradicts`" table, the matching table, "Consistency checks and Flaws", each marked "changed in release 3"); the two Phase 0 clarifications in the spec's "Migrating release 2's contradictions" (targets are the sides followed forward; with both sides linked, "first" is the side earlier in the file); steps 2–4b; Phase 2.
*   **Next step on resuming:** re-run this decision gate against the new trunk (typing and ruff will have touched every module named above), rebase or re-apply the grammar patch, then do the rest of step 1 and step 2 in one commit with the `test_grammar.py` reader extensions, so the suite passes at each commit.
