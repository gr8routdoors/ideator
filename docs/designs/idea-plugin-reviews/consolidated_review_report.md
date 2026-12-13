# Consolidated Review Report

* **Target:** design_draft.md at commit 18e33d7
* **Mode:** uninterrupted full flow (Stages 5 → 6 → 7 → 8 → 9), run unattended at Devon's request; findings resolved by the drafting agent, with decisions that belong to Devon sent to his coordinator session and a stated default applied meanwhile.
* **Isolation note:** the EGM plugin was not loaded in this session, so every reviewer ran as a fresh general-purpose subagent that first read its EGM persona file and standard, was told to stay read-only, and was told not to read the brief or earlier reports (except Stage 8, which receives them by design). These are fresh-context reviews, but without EGM's registered read-only adapters.
* **Stage reports:** zoom_out_report.md, comprehension_report.md, critic_report.md, intermediate_zoom_out_report.md, implementation_readiness_report.md

## Prioritized actions

### 🔴 Blockers

| # | Action | Citation | Raised by |
|---|---|---|---|
| R1 | Separate committed data from per-user, per-checkout state: index holds only header-derived data; digests and the active idea move to the plugin data folder; `.lock` is gitignored; next number computed from files. | design_draft.md "The index" ("also records the next free number"); NFR "Concurrency" | S8-1, S7 B1, S7 M3, S5 #2, #7, S5 cat #1 |
| R2 | Define what happens when branches collide: duplicate-definition check plus a `renumber` command writing a forward row; state the limit. | Goals "Identifiers are permanent" | S7 B1, S5 #2, S5 cat #1, S6 #15 |
| R3 | Add a normative file grammar for every structure (entries, provenance line, links, `Resolved`, history ledger, `Resolution`, placeholders). | "What counts as defined"; Target File 5 | S9 IR B1, S7 struct M5, S6 #8 |
| R4 | Make the closing rule consistent and give the full plan grammar and validations. | "Closing": "no open question left" vs "Open questions must be answered, forked … or dropped" | S9 IR B2, S6 #3, S7 N1 |
| R5 | Add a Risks & Mitigations section. | whole feature spec | S7 struct Blocker, S7 M1 |

### 🟡 Majors

| # | Action | Citation | Raised by |
|---|---|---|---|
| R6 | Restate guarantees as "writes go through the script; anything else is detected", and run detection automatically at session start; make a guard failure visible. | Goals "Every write goes through the script"; "There is no way to change an idea's body…" | S8-2, S7 style #1, S5 cat #2, S7 M8, S9 style |
| R7 | Replace `Retired`, thrash log and prune records with one history ledger; split "allocated" from "live". | "What counts as defined"; "A move that reverses an earlier move…" | S8-3, S5 #4, S6 #4–#6, S7 M11, N3, N7 |
| R8 | Fix the stalled signals: count reports, not dates; grace for new ideas; classify `resolves_into` values; exact `git grep`. | "Stalled ranking" | S8-4, S6 #9, #10, S7 M7, S9 IR M3, CD M5 |
| R9 | Define move/merge/answer semantics: legal pairs, `killed`, counter effects, lineage. | Target File 6 "Operations are `promoted`, `demoted`, `invalidated`, `killed`" | S9 IR M5, CD M9, S6 #7 |
| R10 | Specify the CLI fully (flags, output format, refusals) and how settings reach the script. | Target File 3 "parses arguments with `argparse`"; `budget_lines` | S9 IR M2, M4, CD M8 |
| R11 | Specify hook input/output JSON, one project root, and path resolution. | Target File 12 `permissionDecision: "deny"` | S9 IR M12, CD M6, M7 |
| R12 | Partition the plan into phases with exit tests; close test gaps; move tests out of the plugin. | Detailed Implementation Plan | S9 IR M1, M11, CD M1, M10, N10 |
| R13 | Expand Step 0 to cover every unverified platform claim, with a fallback per outcome; reduce dependence on skill substitution. | Step 0; "Claude Code puts a plugin's `bin/` on the shell's PATH" | S7 M6, S9 CD M2, M3, M4, IR M9 |
| R14 | Specify marketplace JSON and the full install sequence including EGM's marketplace. | Target File 1, 20 | S9 IR M10, CD M11, M12 |
| R15 | Introduce EGM and give locations for TinkerBuild sources; state rejection reasons directly. | "Additional Resources"; Alternatives F, I | S6 #1, #2, S7 M2, struct M2, S5 #11 |
| R16 | Calibrate claims: evidence stated once and consistently; token claims; "stands alone"; lifecycle vocabulary; settings shown as proposed while open. | The Problem; Overview; Open Questions vs Settings table | S7 style #2–#7, struct M3, M4 |
| R17 | Estimate re-entry token cost and state when the agent re-reads. | Settings `budget_lines` | S7 M13 |
| R18 | Index format without a hand-written YAML parser. | Target File 4 | S7 M4, S5 #9 |
| R19 | Body text that looks like structure: anchored patterns and an escaping rule. | "Entries" | S7 M5 |

### 🟢 Nits

Heading levels for Additional Resources and Future Improvements; heading names; alternative layout; component count; subcommand table gaps; header "Changed by" column; state diagram; repeated statements; filler words; `summaries` condition; inactive-Python message wording; `__init__.py`; dates local or UTC; placeholder lifecycle; `.gitignore` ownership; fallback agent `name`/`description`; reviewer output format; duplicate provenance markers; behaviour past IDEA-999; `active.json` writes unguarded; CUJ 1 `update_count`; CUJ 2 manual-only reason; `fork` atomicity across files.

## Escalated to Devon (default applied until he answers)

| # | Question | Default applied |
|---|---|---|
| E1 | Drop the EGM dependency and ship only the plugin's own reviewer? (S5 #3, S8-6, S7 style) | Keep EGM as primary, own reviewer as fallback, decided by prototype. |
| E2 | Keep the `.archive/` subfolder or record archiving by status only? (S8-5, S7 M9) | Keep `.archive/`; links are by ID; path is `IDEA-NNN.md` or `.archive/IDEA-NNN.md`. |
| E3 | Narrow v1 scope (prune/budget, banner, thrash log, superseded, digest)? (S5 #1, #4–#7, #12) | Keep every feature Devon chose; merge thrash log and `Retired` into one ledger internally. |
| E4 | Readable sequential IDs with collision repair, or collision-proof IDs? (S7 B1) | Sequential IDs, duplicate detection, `renumber`. |
| E5 | Committed index without per-checkout data, or gitignored local index? (S8-1, S5 cat #1) | Committed index holding header-derived data only. |
| E6 | Per-user ideas folder for shared data. (S7 M10) | Accept; listed as a risk; `check` warns on a second ideas folder. |
| E7 | Closing rule: constraints and assumptions stay as context (draft) or every live entry in Conclusions or dropped (brief)? | Draft rule. |
| E8 | Setting defaults `suggest`, `true`, `1000`. | As proposed. |

## Traceability

S5 = Stage 5 zoom-out (#n) and inventive catalyst (cat #n); S6 = Stage 6 comprehension (#n); S7 = Stage 7 design critic (B/M/N), structural (struct), style; S8 = Stage 8 (finding n); S9 = Stage 9 implementation readiness (IR), codebase details (CD), style. Every raw finding in the five stage reports maps to one row above, to the Nits line, or to an escalation.
