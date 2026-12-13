# Stage 8: Intermediate Zoom Out Review

* **Target:** design_draft.md, full file (commit 18e33d7)
* **Reviewer:** egm-zoom-out (standard: zoom-out-standard), direct dispatch; GoldfishContext: zoom_out_report.md, comprehension_report.md, critic_report.md

## Verdict

The core split (one script writes, the agent judges, the index is derived) holds. About 45 findings from Stages 5–7 trace to six structural causes; fixing them one wording change at a time will not settle them.

## Structural findings

1. 🔴 **Shared idea data and per-checkout, per-user state are mixed.** L11, L38, L227, L229, L257, L365. The lock, `next_number` and `digest` describe one checkout but `index.yml` is committed; `ideas_dir` is per user but decides where shared data lives; every `record` changes header counters, so branches conflict. Explains Stage 5 #2, #7, catalyst #1, #3; Stage 7 B1, M3, M10, N6; Stage 6 #15. Proposed boundary: commit idea files only; keep index (or at least digest and next number) and `.lock` per checkout and gitignored; make the folder location project-level. Remaining: entry-number collisions inside one file need a duplicate-definition check plus `renumber`.
2. 🟡 **Promises prevention, builds detection.** L32, L37, L39, L177 vs L54, L229, L461, L235. No guard actually blocks every write, yet nothing runs `check` automatically. State "writes are expected to go through the script; anything else is detected" and run detection in the SessionStart hook.
3. 🟡 **Identifier history is spread across five places** (heading, `Resolved`, prune record, `Retired`, thrash log, plus `movements`). L152, L188–199, L135, L183. Use one ledger: `Retired` rows with operation, target, date and reason. "Allocated" = headings plus ledger; "live" = headings; `movements` and thrash counted from the ledger. Explains Stage 5 #4, Stage 6 #4–#6, #8, Stage 7 M11, N3, N7.
4. 🟡 **Stall signals rest on a date every write bumps.** L132–133, L245–247, L75. Read `update_count` and `last_progress` only; do not apply signals 1–2 until an idea has had N reports.
5. 🟡 **"Archived" is recorded as both status and location.** L122, L130, L211, L40, L168, L315. Keep all files in one folder and let `status` carry the fact; removes M9 and the verb overlap.
6. 🟡 **The EGM dependency conflicts with "the plugin stands alone".** L17, L62, L101, L289–291, L394, L406. Make `agents/fresh-reader.md` the only reviewer.
7. 🟢 The missing Risks section is a symptom; write it after findings 1, 2 and 6 are decided.
8. 🟢 Unlinked TinkerBuild/ADR references used as rejection reasons: one wording pass.

## Conflicts between recommendations

1. Stage 5 #7 (drop digest) vs L54 (shell writes caught by check): keep the digest, make it per checkout.
2. Stage 5 #5 (defer prune/budget) vs Stage 7 M13 (re-entry token cost): budget is the only re-entry cost control.
3. Stage 5 #1, #6 (narrow scope, drop banner) vs Goals L40, L43: deferrals require rewriting Goals.
4. Drop banner vs active idea per session: decide the banner first.
5. Stage 7 M5 (structured store) vs file-as-truth (L13, L36, L367): finding 3's ledger plus a defined grammar addresses phantom entries without reversing it.
6. Catalyst #4 (new counter) vs "exactly these fields": prefer finding 4.
7. Gitignored index vs Alternative B's one-file overview: compatible if the overview is local.
8. JSON index: agrees with finding 1.

## Recommended order

1. Committed vs per-checkout state, and identifier survival across merges. 2. Guarantees as detection, run automatically. 3. One identifier ledger. 4. Status as the only archive record. 5. Bundled fresh-reader only. 6. Then rewrite Goals and scope, and write Risks.
