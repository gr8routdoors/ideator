# EGM Review: Comprehension (Naive Reader)

*   **Target:** `docs/designs/idea-plugin.md`
*   **Stage:** 6, Comprehension
*   **Date:** 2026-12-15
*   **Commit:** 72ad7bf
*   **Scope:** FeatureRange lines 1–459; DetailedRange lines 460–end. No document standard applied.

## What this proposes

A Claude Code plugin, `idea`, that keeps the reasoning behind one problem in one Markdown file (an "idea"), split into fixed sections (problem, requirements, assumptions, questions, options, insights, conclusions, risks, discarded, resolution, history). Each entry is numbered by type prefix, tagged with where it came from, and can link to other entries. A Python script (`bin/idea`, "the writer") performs every change to these files: number allocation, header counters, a generated `index.yml`, moving files on archive, and keeping a History table so identifiers are never reused and citations always resolve. A skill tells the agent when to open an idea, how to write a "report" that the writer applies, and how to fork, prune, close and review ideas; hooks list active and stalled ideas at session start, show the selected idea on every message, and refuse direct edits to idea files. Quality of content is checked by EGM's fresh-context comprehension reviewer rather than by code.

## How the existing system works, per this document

TinkerBuild (Devon's separate project) used hand-maintained "inquiry" files with the same file shape and entry types; they caught real defects but, being kept by hand, the registry drifted, counters were typed from memory, entry numbers collided, and nothing outside TinkerBuild made them usable. Separately, Claude Code compacts long conversations and drops the reasoning, and design reasoning in general lives only in conversations. EGM already provides a fresh-context "naive reader" reviewer as a plugin. Claude Code provides plugin settings (`userConfig`), a per-plugin data folder, hooks (SessionStart, UserPromptSubmit, PreToolUse) and cross-plugin dependencies, some of whose behaviour Phase 0 still has to confirm.

Both paraphrases could be written; no section was unparaphrasable. The gaps below are in the parts that connect.

## Findings

### 1. Major — The directive and link vocabulary is incomplete in the Technical Plan
**Scope:** lines 151, 185, 189; lines 521, 537.
The Technical Plan lists four report directives (`move`, `merge`, `answer`, `link`), then line 189 refuses a fifth, `close`, that was never introduced. The tests in the Detailed range use further operations and link kinds that the Feature range never names: `confirm`, `confirmed by`, `prioritize`, `mitigate`, `accept`, `reopen`, `contradicts`, `addresses`, `meets`/`fails`, `rests on`. A reader of lines 1–459 cannot tell what a report may contain or which operations require `--reconcile`. The grammar doc is linked, but the Feature range presents a list that reads as complete and is not; either state "for example" and point to `idea-grammar.md` §10, or list them all.

### 2. Major — "Close" means two things
**Scope:** glossary line 23; line 189; line 537.
The glossary defines *Close* as ending an idea's active life (resolve or archive). Line 189 refers to a `close` directive inside a report, and line 537 shows it closes a *risk* (with a History row of `-`). The document already renamed TinkerBuild's `resolve` relation to avoid exactly this kind of clash (line 152), but `close` now collides with the glossary term, and the `Resolved` subsection of `Open questions` (line 150) and `resolves_into` reuse "resolve" in yet other senses.

### 3. Major — `resolves_into` is never defined
**Scope:** lines 167, 170, 223, 274.
`resolves_into` is a header field, an `open` option (`--resolves-into`) and the target of `link --add/--drop`, and the "nothing landed" signal checks whether its path values exist. What it means (the documents or specs an idea's conclusions are meant to feed into?) is never said, and line 58 says routing conclusions into other documents is a non-goal, which makes the field's purpose harder to infer.

### 4. Major — The eleven header fields are never listed together
**Scope:** lines 149, 481.
The header is "eleven `key: <JSON value>` lines in a fixed order", one beyond "the ten TinkerBuild's ADR-011 fixed". The reader has to assemble them from scattered mentions (`id`, `title`, `status`, `opened`, `updated`, `last_progress`, `update_count`, `reports_since_progress`, `movements`, `budget_lines`, `resolves_into`) and cannot confirm the count or order. What counts as "progress" for `last_progress` appears only at line 276 and in a test at line 521 (promotion to `CN`). A one-line list with each field's meaning and who updates it would remove the guesswork.

### 5. Major — What a writer call does to a file changed outside the writer is unstated
**Scope:** lines 231–240.
Line 240 says a hand fix "is reported as an outside change until the next writer call". That implies the next writer call silently adopts whatever is on disk and re-records the digest. It is not said whether the writer checks the digest before writing, refuses, warns, or validates structure first. Since detecting outside changes is a Goal (line 44), the reader needs to know whether a later writer call can launder an unnoticed shell edit.

### 6. Major — Contradiction on which commands work on a closed idea
**Scope:** line 183 vs line 529.
Line 183 (and line 175) allow `archive --status superseded` on a resolved idea. Line 529 says "writing commands other than `restore` refused on closed ideas". Line 537's tests follow line 183. A reader implementing Phase 3 from item 12 alone would get it wrong.

### 7. Major — Template section count does not match the body
**Scope:** line 150 vs line 489.
The body has eleven fixed sections (`Problem` through `History`). The template "holds the nine sections each holding `*(none yet)*`". Which two are excluded is not stated (presumably `Problem`, filled from `--problem`, and one of `Resolution`/`History`?), and the template's placeholders (`$id`, `$title`, `$opened`, `$budget_lines`) include none for the problem text, although `open` requires `--problem`.

### 8. Major — Who produces reports without `--reconcile` is not explained
**Scope:** line 194.
`--reconcile` guards against "a subagent's report piped through without it". Subagents writing reports appear nowhere else in the design: not in the skill (lines 299–312), the CUJs or the architecture diagram. The reader cannot tell what workflow this guard protects, or when a non-reconciling report is legitimate.

### 9. Major — `--dir` is both absolute and relative
**Scope:** line 163; line 517.
Line 163 says `--dir <ideas folder>` is absolute, then that "a relative `--dir` is taken relative to" the repository root; line 517 gives a relative default (`.ideas`). Likewise `--state` defaults to `~/.claude/plugins/data/idea` (line 517) while line 141 says the data folder is `${CLAUDE_PLUGIN_DATA}`; whether these are the same folder, and why a default exists when the hook always supplies the prefix, is not said.

### 10. Major — When the fresh-reader check runs is not stated
**Scope:** lines 42, 309, 314–322.
The Goal "re-entry from the file alone" is checked by the fresh-reader check, and the skill knows "how to run" it, but nothing says when it runs: on request, before `resolve`, after every N reports, or never automatically. Without a trigger the Goal has no stated enforcement point.

### 11. Major — Repairing a merged `index.yml` assumes an unstated workflow
**Scope:** lines 141, 227, 244.
"A merge of `index.yml` is always repaired by rebuilding it." A git conflict leaves markers in the file; the document does not say who notices (session start? `idea check`?), whether the writer can still run, or that the person should run `idea reindex`. The repair is described as automatic without saying how it happens.

### 12. Nit — "idea standard" used before it is introduced
**Scope:** line 42 (first use), lines 116, 312, 579.
The glossary (line 23) omits it; Goals (line 40) say terms are defined in the Technical Plan, and the file only appears in the tree at line 116. Add it to the glossary.

### 13. Nit — Entry prefixes partly expanded
**Scope:** line 151.
`R`, `O`, `RK` are expanded; `A`, `Q`, `I`, `CN`, `D` are not. Inferable from section names, but inconsistent.

### 14. Nit — "Re-entry contract" in the file body is undefined
**Scope:** line 150.
The Overview states "the test the file must pass" (line 13); the body's "re-entry contract" is presumably that text, but the document does not say so or show it.

### 15. Nit — Provenance kinds named inconsistently
**Scope:** line 11; lines 521, 579, 615.
The Overview describes five origins in prose (said, found, reasoned, assumed, imported); later text uses identifiers `stated` and `imported` without mapping the rest. "Imported" is also a provenance kind while importing documents is a v2 Non-Goal (line 56); a sentence on how an entry can be `imported` in v1 would help.

### 16. Nit — Undefined helper names in Phase 1
**Scope:** lines 485, 493.
`lineage(doc, ident)` and `thrash_count(doc)` are not described; `thrash_count` is presumably the `movements` count, but the design never uses the word "thrash".

### 17. Nit — Forward reference to `hooks.py` `prompt()`
**Scope:** line 469.
Phase 0 names `hooks.py` `prompt()`, which is only introduced in Phase 4 item 17.

### 18. Nit — Project or platform terms without definition
**Scope:** line 4 ("EGM stages 5–9"), line 275 ("Seed never grown"), line 305 ("the question tool"), line 406 ("mods", "mod band"), line 537 ("History row with `-`").
Each is small, but a new reader cannot resolve them from this document or its links.

### 19. Nit — Future Improvements referenced but not visible
**Scope:** lines 72, 240, 413, 456.
Several items are "listed under Future Improvements", but that section only links `docs/roadmap.md`. Fine if intended; say "in the roadmap" at the references.
