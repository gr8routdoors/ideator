# Stage 8: Intermediate zoom-out

**Target:** README.md, docs/guide/*.md and tests/test_guide.py at `cb9ed3e`, after stages 5–7.
**Reviewer:** EGM Zoom-Out (`agents/zoom_out.md`) with the zoom-out standard, judging the remediation against [zoom_out_report.md](zoom_out_report.md).

**Verdict: pass with one condition (Y1).** Both blockers and all eight majors of stage 5 are resolved at the root, not moved. The guide went from 11 pages to 9 and about 40% fewer lines; the journey reads system → ideas (by example, then vocabulary) → use → checks → importing → reference.

## Original findings

| # | Verdict |
|---|---|
| B1 Guide copies the specs | Fixed; one leftover, Y1 |
| B2 Verbatim grammar example | Fixed: a writer-made example, tested |
| M1 Release tags in prose | Fixed |
| M2 Two page tables | Fixed |
| M3 README repeats the guide | Mostly fixed; install block in two places (G1) |
| M4 Release naming, roadmap promises | Fixed |
| M5 Test results in the guide | Fixed |
| M6 Journey order | Fixed |
| M7 Importing restates the spec | Fixed |
| M8 Troubleshooting not tied to code | Fixed, and tested |

## New findings and resolutions

| # | Sev | Finding | Resolution |
|---|---|---|---|
| Y1 | 🟡 | reference.md "Running the writer yourself" brought back the prefix template and exit-code contract, untested | Cut to: ask Claude for the prefix and use it exactly; link the plugin and import designs for arguments, results and exit codes; keep the six-command table |
| G1 | 🟢 | Install block in README and Getting started, unchecked | Test: the two blocks' commands match |
| G2 | 🟢 | Vocabulary tables in ideas.md unchecked | Tests: kinds against `grammar.PREFIXES`, priorities and risk states, provenance against the parser, moves against `grammar.MOVE_OPERATIONS` |
| G3 | 🟢 | `claude -p` limit repeated in importing.md | Links "What waits for a check" |
| G4 | 🟢 | "Nothing landed" stated twice on one page | "Opening an idea" keeps only the action and links the rule |
| G5 | 🟢 | Tested Claude Code version manual; versioned release-notes link | Cost links the release-notes index; release process step 3 now says to update the tested version |
| G6 | 🟢 | Example notices untested | Their longer parts are checked against the code with the troubleshooting messages |
| G7 | 🟢 | Troubleshooting entries that need no action | Not changed: each is a message a user can see, and explaining it is the page's job |
| Obs. | — | "What waits for a check" is the part most likely to drift and cannot be tested | Maintainer section: reread it when the import design's "Gates" changes |

`tests/test_guide.py` now has 11 tests; all 383 tests pass.
