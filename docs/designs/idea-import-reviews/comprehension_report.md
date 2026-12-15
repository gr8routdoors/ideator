# Comprehension Goldfish report: `idea-import.md`

Mode: REVIEW. Scope: FeatureRange lines 1–359; DetailedRange lines 360–end. I read only the target file.

## What this proposes

Release 2 of the idea plugin adds importing. The agent reads a source it can already open, such as a transcript, a wiki page or a chat log. It picks out the claims that bear on an idea's problem and drafts one ordinary report, which either opens a new idea or reconciles the source against an existing idea's entries. For an existing idea, each claim becomes one of these: a new entry; an `also in` note added by a new `cite` directive; a new entry that `supports`, `narrows` or `contradicts` an existing one; or a move for the person to decide. A typical move is demoting a conclusion, which reopens the question it answered. Every imported entry carries `imported` provenance with the document and passage. The grammar is loosened so that `imported` is allowed on every kind except a conclusion. The writer gets a `preview` command. It runs the report against a copy and returns a summary and a SHA-256 token over the idea's bytes, the report, the mode and the date. It also writes the would-be file and a diff to the data folder. Any report that imports or cites is applied only with `--expect <token>`, which is refused if anything has changed since the preview. The skill makes the agent show a four-group review (adds, marks, your decisions, left out) and apply only after the person approves. The writer cannot prove that approval took place. The plan has phases for the grammar, preview and token, skill and standard, and end-to-end CUJ checks.

## How the existing system works, per this document

Release 0.1 has an idea file per idea in an ideas folder. The file holds numbered entries of several kinds (R, A, Q, O, I, RK, CN, and apparently D), each with a provenance, notes, links and a History. Entries are never edited. They change only through moves (promote, demote, supersede, kill, merge) defined in a separate grammar document. A CLI writer (`bin/idea`, Python, standard library) applies agent-written reports with `record` and creates ideas with `open`. It applies a report in eight steps, takes a lock, refuses edits made outside the writer, and enforces invariants that `idea check` also reports. A skill tells the agent how to work, and a standard holds the judgments that a "fresh-reader check" applies. Before this release, `imported` provenance was allowed only on insights and assumptions. Decisions such as confirm, priority and accepted risks belong to the person, and the skill enforces that, not the writer. Most of these mechanics live in `idea-grammar.md` (G§n) and `idea-plugin.md` (P"…"). This document only points to them, so my picture of the existing system is partly inferred.

## Findings

### 🟡 Major

1. **Heavy reliance on G§/P"…" references for the mechanics the design changes** (throughout; e.g. "the same eight steps (G§10)", "invariants 1, 10", "invariant 8", "G§5", "Who may send what").
   **Problem:** The design edits the eight-step apply, invariants 1, 7, 8 and 10, the "Who may send what" table and the move rules, but never says what any of them are. A new reader cannot check whether `cite` "in step 4" is right, what invariant 8 guarantees for reopening, or what `idea check` reports under invariant 1.
   **Fix:** Add a short "Release 0.1 mechanics this design touches" box. Give one line per item: the eight apply steps by name, invariants 1/7/8/10 in one sentence each, the list of moves (promoted, demoted, supersedes, kills, merge) and what each does to answered questions, and what "Who may send what" governs.

2. **Kind letters are never mapped, and `D` is never explained** ("imported: R A Q O I RK (never CN)"; table "refuses imported CN and D"; plan "an imported D impossible").
   **Problem:** You can infer R/A/Q/O/I/RK/CN from the order of Q1's prose list, but `D` appears nowhere else. A reader cannot tell what D is, why an import could never produce it, or whether the writer needs a rule for it.
   **Fix:** Add a one-line legend: R = requirement … CN = conclusion, D = <what>. Also say why imported D is impossible, for example "D is only created by the writer".

3. **"Reconcile" / `--reconcile` / "reconciling report" is undefined** (Overview, CUJ 7 "a reconciling report", step 2 "because the report will be reconciling", preview table, plan "not in `RECONCILING`", "accepted without `--reconcile`").
   **Problem:** The flag goes into the token and changes behaviour, but the document never says what reconcile mode permits or requires. So the reader cannot see why `cite` must work without it, or why an import into an existing idea needs it.
   **Fix:** Define it in a sentence. Say what a reconciling report may do that a plain one may not, and what the flag checks, such as having read the whole file.

4. **Default priority of an imported requirement contradicts itself** (Risks row 2 residual "A requirement imported as `must` by default when the source gave no priority" vs step 4 "never proposes … a priority other than the one the source states").
   **Problem:** The document never says what the agent does when the source gives no priority. The risk table suggests the default is `must`, which is the upgrade the row is meant to prevent.
   **Fix:** State the rule in step 4 and in the standard, for example "with no stated priority, the requirement gets <default>, and the review lists it under your decisions". Then align the residual risk with it.

5. **Whether the "imported conclusion must carry `confirmed by`" rule is new is unclear** (Grammar change 1; change 6 "Invariant 10 is unchanged"; table "Imported CN refused (invariant 10)").
   **Problem:** Change 1 writes the rule into G§3 as if it were new, while change 6 says invariant 10 is unchanged. The risk table also cites invariant 10 as "Imported CN refused", yet CUJ 6 creates an imported conclusion by promotion with `confirm`. A reader cannot tell whether imported CN is refused or allowed with a note, or which invariant enforces which.
   **Fix:** Say plainly: "New imported entries may not be CN (parse rule). An imported entry may become CN only by promotion with `confirm`; invariant 10 (existing / extended) checks this." Then correct the risk-table wording.

6. **"Fresh-reader check" is undefined** (the idea standard section, Risks, Who-implements table, Phase 4).
   **Problem:** It is a mitigation for two risks, but the document never says what runs it (a subagent, an EGM reviewer, `idea check`?), when it runs, or who sees its flags.
   **Fix:** Add one sentence defining it, or link to it.

7. **The token's date input produces a misleading refusal** (The token; `--expect` refusal text; CUJ 8).
   **Problem:** The token includes today's date, so a preview approved after midnight is refused with "IDEA-001 has changed since the preview, or the report is not the one previewed", although nothing changed. The skill's response ("show what differs") would find no difference. CUJ 8 also quotes a different message ("…; preview the report again") from the one the writer section specifies.
   **Fix:** Name the day change as a cause in the message, or return which part differed, and make CUJ 8 quote the same text.

### 🟢 Nit

8. **"standing entry" vs "live entry"** (Goals, step 4, G§5 change 3). These are probably the same thing, but both are undefined. Define one term and use it throughout.

9. **`set_aside`, `readded`, `progress`, `placeholder` (`I-new1`) in the preview JSON are unexplained.** Add a line per field under the JSON block, or say "as in `record`'s result (P"…")".

10. **"Outside changes" / "checks for outside changes"** (preview). This is only hinted at in Alternative A. Add a phrase such as "edits made to the idea file without the writer, which release 0.1 refuses".

11. **`<data folder>` vs `<state>`** (preview section vs plan item 6), and "no (per user)" in the Data table. Use one name, give the path (the JSON implies `plugins/data/idea-ideator/`), and explain "per user".

12. **CUJ 7 mentions A-1, which the Given never introduces** ("with `supports` to A-1"). Add A-1 to the Given.

13. **G§4 seems to cover two things** ("The `also in` note is not a citation (G§4)" vs "`idea check` shows the contradiction … as information (G§4)"). Say in a few words what G§4 covers.

14. **`cite` is "accepted in any report" (G§5 change 3, G§10), yet Q3 makes every report with `cite` need `--expect`.** Reword to "allowed in any report, reconciling or not; like imports, it must be previewed".

15. **Release numbering.** The document mentions release 0.1, release 2, release 3 and version 0.2.0, but never release 1. The CUJs also start at 6. Add one sentence that maps roadmap releases to versions and says CUJs 1–5 are in `idea-plugin.md`.

16. **Undefined project terms in passing:** "EGM review" / "EGM reviewer", "ADR-011", "the bottom-rung rule" (Q1), "the hooks are unchanged" (which hooks), "budget" (lines? where set?), "the selected idea". Gloss each in a few words or link it.

17. **The 25-entry split for a new idea** (step 5). This doesn't say that the first part goes through `open --report` and later parts through `record`, or how the "left out" list and matching carry across parts. Add a sentence.

18. **`IDEA_TODAY` in the plan** (Phase 2 tests) isn't introduced. Say it overrides the writer's date for tests.

19. **The Overview's match list omits "narrows"**, which the Goals and matching table include. Add it for consistency.
