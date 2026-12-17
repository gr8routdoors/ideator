# Consolidated review: the `idea` user guide (v0.2.0)

**Target:** [README.md](../../README.md) and [docs/guide/](../guide/), with [tests/test_guide.py](../../tests/test_guide.py).
**Method:** EGM (vendored at `.claude/skills/egm/`), stages 5–9, each remediated before the next. Sources of truth: the specs in `docs/designs/` and the code on trunk.

| Stage | Report | Result |
|---|---|---|
| 5 Zoom-out + Inventive Catalyst | [zoom_out_report.md](zoom_out_report.md) | 🔴 2, 🟡 8 (+ catalyst 5 majors); restructured |
| 6 Comprehension | [comprehension_report.md](comprehension_report.md) | 🔴 0, 🟡 11, 🟢 17; all resolved |
| 7 Critic panel (design, structural, style, accuracy vs code) | [critic_report.md](critic_report.md) | 🔴 1, 🟡 38, 🟢 51; all resolved or answered |
| 8 Intermediate zoom-out | [intermediate_zoom_out_report.md](intermediate_zoom_out_report.md) | Pass with one condition; condition fixed |
| 9 Implementation readiness | — | Not applicable: user documentation, nothing to implement |

## 🔴 What was blocking

| Finding | Fix | Where |
|---|---|---|
| The guide copied the specs (gate tables, dependency lists, command reference, stand-in conditions) and would drift from them | Explain what the user sees and link the spec section; `commands.md` removed; settings, files and commands merged into one reference page | stage 5 B1; consistency-checks.md, reference.md |
| A 95-line copy of the grammar's example | A small example made by the real writer, annotated, tested | stage 5 B2; ideas.md |
| Import safety stated as guarantees that only Claude's instructions back | Split into what the writer enforces and what Claude is instructed to do; the reader is told to check "left out" before approving | stage 7 B1; importing.md |

## 🟡 Main corrections of fact (stage 7, against code and specs)

*   A merge that confirms a conclusion also waits on the dependency set and on open conflicts.
*   A confirmation is sent alone after its full check; the other options are killed in the next report.
*   The full check reads the whole idea; only findings on the dependency set block a confirmation.
*   `resolves_into` counts only paths; a ticket number does not stop the "nothing landed" signal.
*   Archive, restore and discard are not checked; not every change prepares a quick check, none with `auto_check` off.
*   Exit codes; restoring a closed target; the take-down prerequisite; the main session's share of a check's cost.

## 🟢 What keeps it maintainable

*   **Current release only;** deltas only in upgrading.md; measurements only in the release notes; plans only in the roadmap.
*   **One home per fact;** the glossary defines and links, stating no rules.
*   **`tests/test_guide.py`** (11 tests): links and anchors; the example idea and report, including its `idea check` result; vocabulary tables against the grammar; install commands in README and Getting started; settings defaults, values and minimum against the manifest; the guide's version against the manifest; troubleshooting messages and example notices against the code.
*   **The release process** ([docs/releases/README.md](../releases/README.md)) gains a step to update the guide and the tested Claude Code version.

## Left for the maintainer

*   The prompt notice reads `Active idea: …` while the guide calls it the selected idea (`hooks.py:262`). Renaming the string is a code change, outside this documentation task.
*   The v0.2.0 release notes repeat the upgrade steps; they are the frozen record of the release and were not edited.

All 383 tests pass.
