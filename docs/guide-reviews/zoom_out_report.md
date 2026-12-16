# Stage 5: Initial Zoom Out Review — user guide (`docs/guide/`) and `README.md`

*   **Target:** `docs/guide/*.md` (11 pages) and the project `README.md`, at commit `865346c` (branch `claude/zen-goodall-x6478m`, on trunk `9b7dd9c`).
*   **Goldfish context:** `docs/designs/idea-plugin.md`, `idea-grammar.md`, `idea-import.md`, `docs/releases/v0.1.0.md`, `v0.2.0.md`, `docs/roadmap.md`, `plugins/idea/skills/idea/SKILL.md`.
*   **Reviewers:** `egm-zoom-out` (`agents/zoom_out.md`, standard `zoom-out-standard`) and `egm-inventive-catalyst` (`agents/inventive_catalyst.md`, Mode: REVIEW), run in parallel as plain `general-purpose` subagents told to read their persona first. The target is user documentation, not a design spec; both were told to judge it as such.
*   **The owner's bar:** easy to maintain, and a clear, concise, straightforward journey through the system, ideas, the grammar, and how to use it.

## Zoom-Out (Skeptical Architect)

**Context check: passes.** Every page's purpose is clear, and the guide says the specs are authoritative. The prose is plain and, on spot-checks, agrees with the specs. The problems are shape and how much spec detail the guide carries: it is a fourth copy of the system (specs, SKILL.md, release notes, guide).

### 🔴 Blockers

*   **B1. The guide copies the specs instead of explaining them, so it will drift.** `consistency-checks.md` "The gates" (the four-row condition table), "What a conclusion depends on" (the dependency link list) and "Fixes don't start the checking over" (the four stand-in conditions) restate `idea-import.md` "Gates", "The dependency set" and "The quick check in place of a full one" almost clause for clause, and those are the most-changed parts of the 0.2 design. `commands.md` is the writer's interface spec (every flag, exit codes, the 30-minute rule, `not_blocking`/`stand_in`), though its own first paragraph says users never type the commands. `ideas.md` restates grammar §3–§8 (the link and note tables, every legal move, risk states, counters). Nothing ties these copies to the source. *Fix:* adopt the rule "the guide explains what to do and why; any rule that is a list of conditions, flags or legal transitions lives in the spec and is linked". Cut `consistency-checks.md` to the concepts and what Claude does; cut `commands.md` to the prefix, the result contract and the commands a person runs, or fold it into another page; replace the reference tables in `ideas.md` with prose and links to G§4–§5.
*   **B2. The annotated example is a verbatim 95-line copy of the grammar's example** (`ideas.md`, "An annotated example"). Any format change makes it silently invalid, and it leaves out the most instructive part, the day-3 report and how the writer applied it. *Fix:* keep the example only in the grammar and link it (preferred), or test that the two copies match.

### 🟡 Majors

*   **M1. Release tags in the prose will rot** (every page): "(0.2)", "From release 0.2", "In release 0.1 …", the "Since" and "Release" columns. *Fix:* present tense for the current release only; version deltas only in `upgrading.md` and the release notes.
*   **M2. Two page tables list the same pages** (project README "User guide" and guide README "Pages"), already slightly different. *Fix:* one table, in the guide README; the project README links to it once.
*   **M3. The project README repeats guide content and buries the reading path.** The install block and the EGM-order warning are in three target files; the intro repeats `ideas.md`; the build-notes and phase-folder sentence is maintainer archaeology. *Fix:* a short pitch, one install block, the upgrade pointer, and an index split into using it, how it works, and the project; one owner for the install explanation (`getting-started.md`).
*   **M4. Release numbering is inconsistent** ("release 0.2" vs "release 3", "Release 4"), and roadmap promises in a user guide go stale. *Fix:* replace them with "not supported; see the roadmap".
*   **M5. Test results and design-process material sit in the guide** ("typically 12–70 seconds in testing", token counts against a 25,000 target, "Sonnet caught every planted problem", "Not yet run end to end", the CUJ pointers). *Fix:* move them to the release notes; keep one actionable sentence on cost.
*   **M6. The journey is not system → ideas → grammar → use.** "Where to start" skips `ideas.md`; `working-with-ideas.md` uses `promoted`, `kills`, `supersedes`, `standing` and `resolves_into` undefined; `ideas.md` opens with four reference tables before any example; `working-with-ideas.md` mixes the loop with hook internals; "Checking an idea" overlaps `consistency-checks.md`. *Fix:* 6–7 pages in reading order; an example before the tables; settings, files and commands merged into one reference page.
*   **M7. `importing.md` restates the spec's matching table and staging format.** *Fix:* collapse steps 1–4 into what the user sees; keep keep/drop/change, approval and source safety; link the spec for the rest.
*   **M8. Troubleshooting quotes message strings that nothing ties to the code**; some are assembled from fragments (`review.py`). *Fix:* quote stable prefixes, or test the quoted messages against the code.

### 🟢 Nits

*   `getting-started.md`: which features need git is implementation detail.
*   The host's UI prefixes (`UserPromptSubmit says:`, `SessionStart:startup says:`) can change; show only the plugin's text.
*   Glossary: "standing", "set aside", "reconcile" and "take-down" are used but not defined there; "the person" is odd in a guide addressed as "you".
*   `files.md`: the `.review/<ID>/` row is internal layout.
*   `settings.md` "What Claude is told" is not needed by users.
*   Direct edits are covered twice (`working-with-ideas.md`, `files.md`); headless limits three times.
*   Backlog references should link to the roadmap rather than paraphrase it.
*   README "The current release is 0.2.0" is a manual line that will be forgotten.

## Inventive Catalyst (Mode: REVIEW)

**Verdict:** no Blocker; facts accurate on spot checks. Five tensions are settled by compromises that pile up text. False compromises were found.

*   🟡 **Major 1. Two releases vs one clear journey.** About 90 lines carry release markers; a 0.2 user reads 0.1 history on every page, and 0.3 would add a third layer. *Fix (Segmentation/Extraction):* present tense for the current release; deltas in `upgrading.md`; a line at the top of the guide pointing older releases to the guide at their tag; a "tag the guide" note in the release process. *Liability:* `upgrading.md` is rewritten each release, not appended to.
*   🟡 **Major 2. Precise vs maintainable, settled by copying the spec and disclaiming it** ("Where this guide and a specification differ, the specification is right; please report the difference"). *Fix:* (1) Self-Service: a `tests/test_guide.py` that checks the exact parts against the code (kinds, links, notes and moves against `grammar.py`; settings against `plugin.json`; commands against the argparse parser; quoted messages against `lib/idea/`); (2) keep a rule in the guide only if the user can observe or act on it; one sentence and a link for the rest. *Liability:* doc tests add friction to renames; exact rules now live only in a long spec.
*   🟡 **Major 3. Teach the grammar vs list the whole grammar** (`ideas.md`): the full taxonomy comes before any example, and the example at the end is the grammar's stress case. *Fix (Inversion):* open with a small typical idea, annotated, introducing each part as it appears; then "how ideas change" using a demotion and reopen; full tables, if any, last. *Liability:* the small example must be kept valid (check it in a test).
*   🟡 **Major 4. Self-contained pages vs one home per fact.** The install block, "`auto_check` off still runs a full check at the gates", the gates, direct edits and `adopt`, per-checkout findings, the re-entry test and the page table each appear in 3–5 places; the two page tables have drifted, and the guide README's document list omits `idea-standard.md`. *Fix (Extraction):* one home per fact, links elsewhere; troubleshooting keeps the message and action and links for the reason; one page table. *Liability:* anchors become load-bearing; add a link check.
*   🟡 **Major 5. A guide to use vs a record of the release.** Measurements, build status and "planned for release N" text. *Fix (Segmentation by lifetime):* present-tense limits and what the user can do; measurements in the release notes; future work only in the roadmap.
*   🟢 **Nit 6.** Release naming is inconsistent ("release 0.2" vs "release 3").
*   🟢 **Nit 7.** The glossary covers some terms (standing, set aside, core, review bundle, reconciling, take-down, baseline, stand in are not in it): make it the single home or drop it.
*   🟢 **Nit 8.** No page sends a newcomer to `ideas.md`; state the route once and make each page's "next" link follow it.

False compromise detected.
