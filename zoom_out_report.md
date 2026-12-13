# Stage 5: Initial Zoom Out Review

* **Target:** design_draft.md (full file, lines 1–520, commit 18e33d7)
* **Reviewers:** egm-zoom-out (standard: zoom-out-standard), egm-inventive-catalyst (Mode: REVIEW)
* **Dispatch:** direct, general-purpose subagents reading the EGM persona files (EGM plugin not loaded in this session)
* **GoldfishContext:** none

## egm-zoom-out

Verdict: core architecture sound (single writer, derived index, PreToolUse guard, judgment kept with the agent). Main concern is v1 scope versus the four failures the Problem section proves. No Blockers.

1. 🟡 **v1 scope exceeds the proven failures.** Problem L27–32 vs Writer table L160–175 and Target Files 3–19. Proposes a minimal v1: open, record (entries, move, answer), fork, resolve, archive, status, check; hooks SessionStart and PreToolUse; defer findings 4–8.
2. 🟡 **"Identifiers are permanent" holds only on one machine.** L38, L231, L365. Sequential numbers allocated from local files plus a committed `next_number`, protected by a local lock; two branches both allocate IDEA-004 or Q-9. State the limit, or drop `next_number` from the index and let `check` detect merge collisions.
3. 🟡 **EGM dependency plus fallback agent builds two reviewer paths.** L62, L289–291, L394, L406, L488–491. The fallback is ~10 lines; the EGM path needs a cross-marketplace dependency, allowlist, install refusal, unconfirmed marketplace name, a prototype and an open question. Ship only `agents/fresh-reader.md`.
4. 🟡 **Thrash log, Retired table and `movements` record one event three times.** L135, L183–192, L249, L436, L53. Extend `Retired` rows with operation, date and reason; derive thrash and possibly `movements` from them; drop the thrash section and its stateful rule.
5. 🟡 **Prune and size budget solve an unreported problem.** L137, L166, L170, L196–202, L264, L152, L61. Adds a subcommand, a fourth form of "defined", a setting and an override. Defer.
6. 🟡 **Per-message banner costs a hook, a state file, a command and a prototype.** L43, L171, L238, L251–253, L364, L395, Alt G/H. Compaction re-injection already handles lost context.
7. 🟡 **Digest makes the derived index a tamper ledger.** L227–231, L441, L446. Contradicts "the index holds nothing the files do not" (L231); routine git merges, rebases and line-ending changes trip it and force `--accept-edits`.
8. 🟢 Stall signal 1 (`git grep` over the repo) may be more than v1 needs. L243–249, L364, L451.
9. 🟢 Hand-written YAML for the index; JSON would do. Target File 4, L421.
10. 🟢 `--reconcile` is an honour-system flag; describe it as a guard against accidents. L179, L436, L476.
11. 🟢 Some rejections cite ADR-017/SPEC-014 instead of stating the reason; a fresh reader cannot see them. Alt F L339, Alt I L357, L17, L243.
12. 🟢 `superseded` with `by=` could be `abandoned` with a reason. L130, L168, L219, L222.

Altitude check: acceptable; implementation detail stays in the Detailed Implementation Plan.

## egm-inventive-catalyst (Mode: REVIEW)

1. 🟡 **Single-writer correctness holds in one checkout only.** L365, L227–231, L38, L132–135, L446. Branches and worktrees reproduce the colliding-numbers failure at merge time; every write changes header counters and the index, so merges conflict; `reindex --accept-edits` waives the digest guard exactly when files changed outside the script; `check` does not detect duplicate definitions of one identifier. Resolutions: make `index.yml` a gitignored per-checkout cache with digests stored locally; collision-proof allocation (allocation log, scoped or provisional numbers); add a duplicate-definition check and a `renumber` subcommand that writes a `Retired` forwarding row. Liabilities: no committed overview; less readable IDs; `renumber` may need a person to pick.
2. 🟡 **Outside writes are detected only passively, and the guard fails open.** L54, L229, L239, L461. Nothing runs `check` automatically; a `pre_tool` bug silently allows edits. Resolutions: a `PostToolUse` hook on `Bash` and edit tools that compares ideas-folder state and tells the agent in the same turn; run the digest comparison in the session-start hook; on `pre_tool` internal error emit a one-line `systemMessage`. Liabilities: per-call cost; false positives after git operations.
3. 🟡 **Active idea per repository rests on "the command cannot know its session".** L253, L347–351, L384. Hooks receive the session ID; the session-start hook could pass it to commands (env file if available, or in context so the skill passes `--session`). Worktrees also give different roots. Liabilities: unverified Claude Code feature; stale entries to prune.
4. 🟢 **"Questions frozen" trips after one non-progress update.** L247, Alt F L338. Keep a `updates_since_progress` counter and trip at ≥3. Liability: adds a header field beyond ADR-011's ten.

Balanced areas (no false compromise): script/agent split; derived index over authoritative; one `record` per turn with `--reconcile`; forking over splitting; EGM reviewer with fallback decided by prototype; entry rules as judgment; Python with inactive mode.
