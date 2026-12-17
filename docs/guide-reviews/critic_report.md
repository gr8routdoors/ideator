# Stage 7: Critic panel

**Target:** README.md and docs/guide/*.md at `35be34f`, judged as user documentation.
**Reviewers (in parallel):** Design Critic (`design_critic.md`), Structural (`structural.md`), Style (`style.md`), and Codebase Details (`codebase_details.md`), which checked every behavioural claim against the specs and code, and ran the writer and hooks in scratch repositories. It reproduced the example idea in ideas.md byte for byte.

Severity counts: Design 1 🔴, 7 🟡, 9 🟢; Structural 0 🔴, 10 🟡, 11 🟢; Style 0 🔴, 8 🟡, 21 🟢; Accuracy 0 🔴, 13 🟡, 10 🟢.

## 🔴 Blocker

| Source | Finding | Resolution |
|---|---|---|
| Design B1 | importing.md stated as guarantees what is only Claude's instruction: instructions in a source not followed, secrets not imported, source text never approves. A user relying on the secrets promise could commit a credential | "Source text is treated as data" now separates what the writer enforces (merges only the file shown, refuses changed effects, the waits, no network) from what Claude is instructed to do, and tells the reader to check "left out" and the staged entries before approving |

## 🟡 Majors: behaviour (accuracy and design)

| Source | Finding | Resolution |
|---|---|---|
| Design M1, Accuracy 6 | Merge row said only "every finding on the import"; a merge that confirms also waits on the dependency set and open conflicts | Row and the bold conflict sentence now include merges that confirm; importing.md links the table instead of restating |
| Accuracy 7 | "Promotes, answers and kills in one report" contradicts the skill: a confirmation travels alone after its full check | working-with-ideas step 3 and a note under the example in ideas.md say the kill goes in the next report |
| Accuracy 8 | "Full check of what the conclusion depends on": it reads the whole idea | Fixed: full check of the idea; only findings on the dependency set block |
| Accuracy 1 | `resolves_into` ticket IDs never count against "nothing landed" | Says only an existing path, or the ID mentioned in a committed file, counts |
| Accuracy 2, Design M7 | Session-start limits (10/5) are a first tier under a 2,000-character cap, and internal | Replaced by what Claude is given, "long lists are shortened", and a link to the plugin design's Hooks |
| Accuracy 3 | Archive, restore and discard are not checked afterwards | Fixed |
| Accuracy 4, 5 | Not every change prepares a quick check; none with `auto_check` off | Quick-check trigger reworded; intro and README say changes are checked "in the background or at the latest" at a gate |
| Accuracy 9 | Exit code 1 also from `check` with `"ok": true`, and from a cut-short take-down | Fixed in reference.md |
| Accuracy 10 | Not-active target: restore then approve again, no need to restage | Fixed |
| Accuracy 11 | Take-down prerequisite (record what changed first) missing | Added; mechanics cut to what the user sees (Design nit 1) |
| Accuracy 12 | Checks cost the main session's turn too, usually more | Says so; links the release notes for measurements (Design M5) |
| Accuracy 13 | The 0.1 refusal list cited to the wrong grammar section and incomplete | Generalized, linked to the import design's Rollout & Rollback |
| Design M3 | Claims about Claude Code's own behaviour will rot; troubleshooting and getting started disagreed on EGM recovery | Guide README names the tested Claude Code version; permission claim hedged; both pages say "then start a new session" |
| Design M4 | No team view | "Working as a team" section in working-with-ideas, answering teammates without the plugin |
| Design M5 | Known limits had no home | "Known limits" in reference.md, linking release notes and roadmap |
| Design M6 | "Check every idea" ambiguous | Upgrading step 3: `idea check`, no tokens. The release notes are the frozen record of the release and are not edited; upgrading.md is the guide's home |

## 🟡 Majors: structure and style

| Source | Finding | Resolution |
|---|---|---|
| Structural M1 | Link said step 2; the matching table is step 4 | Fixed |
| Structural M2–M5, Design M2, Style M4–M6 | Facts with several homes: open-conflict rule (5), merge waits (2), `auto_check` off (2), per-checkout data (3), closed-idea folders (3), session start (2), `stated` vs `imported` (2), `claude -p` (4), selection scope (4); the glossary restated rules | One home each: conflicts and waits in consistency-checks "What waits"; settings and per-checkout files in reference; session start in "Picking work back up"; provenance in ideas.md; `claude -p` in consistency-checks. Glossary entries are now a definition and a link; the maintainer section says so |
| Structural M6 | working-with-ideas order; "stalled" not findable | Intro says "then coming back to it"; Direct edits moved before Picking work back up; `### When an idea is stalled` with links pointed at it |
| Structural M7 | "Checking an idea" confused with consistency checks | Renamed "The structural check (`idea check`)"; glossary entry |
| Structural M8, Style N5 | Branch steps had no heading | `## Branches and merges` in reference.md; troubleshooting links it |
| Structural M9 | Spec list on two pages | Kept in the project README; the guide links it |
| Structural M10 | Upgrading order | What changes, Upgrade the whole team together, Steps |
| Style M1 | "Active idea" notice vs "selected idea" | The guide says "selected idea" throughout and introduces the notice as showing it. Renaming the notice string is a code change, outside this docs task; noted for the maintainer |
| Style M2, M3 | Findings "settled/dealt with/fixed"; "resolve" as a noun | Findings are resolved or dismissed, conflicts settled; gerunds throughout |
| Style M7 | "Kill" as link vs move | Open conflicts and Findings name "moved to Discarded" vs "set aside by a link" |
| Style M8 | Bold lead-ins inconsistent | Fixed in README and "Your decisions stay yours" |

## 🟢 Nits

All applied, except: Style N15–N16 applied to importing.md only (requests elsewhere already lowercase); Style N20 handled by "dropping one" in importing.md; Structural "page balance" needed no change; Accuracy 22 (`--plugin-dir` EGM loading) could not be verified and the README sentence was hedged. Troubleshooting messages are now `###` headings (anchors, and no run-on paragraphs), and every page ends with Next or Back to the guide.

`tests/test_guide.py` gained: the example's `idea check` information item, the settings table's values and minimum against the manifest, and the guide's version against the manifest. All 378 tests pass.
