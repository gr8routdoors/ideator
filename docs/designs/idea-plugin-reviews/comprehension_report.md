# Stage 6: Comprehension Test

* **Target:** design_draft.md (FeatureRange 1–387, DetailedRange 388–520, commit 18e33d7)
* **Reviewer:** egm-comprehension, direct dispatch, no document standard, no GoldfishContext

## What this proposes

`idea` is a Claude Code plugin that keeps design reasoning in one Markdown file per problem (`.ideas/IDEA-NNN.md`). Each file has a fixed YAML header with ten fields and ten fixed sections, holding typed, numbered entries such as constraints, assumptions, questions, insights, conclusions and discarded items. Every entry records where it came from. A standard-library Python script, `bin/idea`, is the only thing that writes these files. It assigns numbers, updates the header counters, files entries into sections, applies moves, merges and answers (forwarding old numbers through a `Retired` table), keeps a derived `index.yml` with a SHA-256 digest of each file to catch hand edits, and handles fork, prune, resolve, archive and restore under rules that make sure nothing is lost. The agent, guided by a skill and a shared standard, decides only the things that need judgment. Three hooks do the rest: one shows active and stalled ideas at session start, one shows an "Active idea" banner on each message without spending tokens, and one blocks Claude's edit tools on files in the ideas folder. A fresh-context reviewer checks whether an idea file stands on its own. It is EGM's comprehension agent if one plugin can start another's agent, and a bundled fallback agent otherwise. Two prototypes come first (cross-plugin agent start and how the `systemMessage` notice is displayed), then the 21 files listed in the plan.

## How the existing system works, per this document

Today the reasoning stays in conversations and is lost when a conversation ends or Claude Code compacts it. A project called TinkerBuild kept "inquiry" files by hand on four problems, following the rules in its SPEC-014 and ADR-011. The files caught real errors, but the bookkeeping failed: a hand-edited registry drifted from the files, counters were typed from the agent's memory, concurrent writers produced clashing entry numbers, and there was no tooling outside TinkerBuild. Claude Code supplies plugin manifests, `userConfig` settings (substituted into skill text but not exported to shell commands), `bin/` on PATH, hooks that receive settings as `CLAUDE_PLUGIN_OPTION_*`, and a per-user `CLAUDE_PLUGIN_DATA` folder. EGM is an existing separate plugin that has a read-only comprehension reviewer. The document only implies this; it never says it.

## Findings

1. 🟡 **EGM is never introduced.** L62, L289, L392, L394. Not expanded, described or linked, and missing from Additional Resources; Step 0 and the E2E plan need "an EGM copy" without saying where to get one.
2. 🟡 **TinkerBuild references cannot be followed.** L17, L43, L243–247, L339, L357, L374. ADR-011 and ADR-017 have no location; ADR-017 is never described; L247 quotes a document the reader cannot open.
3. 🟡 **Closing rules contradict each other.** L204 vs L211, L164, CUJ 4. L204 requires no open question left, but the plan lists open questions as forked or dropped, and `fork` leaves the question open with a note. "Answered" has no plan syntax.
4. 🟡 **CUJ 3 thrash-log count is wrong.** L83 vs L188, L436, L496. The invalidation of A-2 also logs a line, so there are two lines, not one.
5. 🟡 **CUJ 3's "`idea check` passes" conflicts with the discarded-ground check.** L81–83 vs L229, L287, L446. Whether a moved entry keeps its `rests on: A-2` link, and whether citations follow `Retired`, is never stated. L287 limits the reviewer's check to conclusions while `check.py` applies it to all entries.
6. 🟡 **Thrash definition contradicts itself.** L188. "Reverses an earlier move" then includes any first demotion; how "the same entry" is tracked across renumbering is not described.
7. 🟡 **`killed`, `*kills:*`, `narrows`, `supersedes` are undefined.** L431, L150.
8. 🟡 **`Resolved` and `Retired` layouts are never shown.** L152, L188, L196, L426. `answer` moves a whole question with discussion (not a row); prune records also sit in `Resolved` yet count as a separate fourth form.
9. 🟡 **"Questions frozen" fires on any non-progress write.** L132–133, L247, L75. `updated` changes on `link`, `retitle`, `budget`, `prune`, so one retitle flags an idea as stalled.
10. 🟢 `resolves_into` may hold non-paths (`SPEC-014`); signal 1 says "none of the paths exists". L245 vs L136.
11. 🟢 Terms used before definition (thrash log, integrity check, `Retired`, digest). L83, L39.
12. 🟢 CUJ 1 expects `update_count: 1`, implying `open` then `record`. L71, L162–163.
13. 🟢 `verify` is a skill action, not a subcommand; how it is triggered is not stated. L283.
14. 🟢 "when `summaries` is `${user_config.summaries}`" always holds as written. L476.
15. 🟢 Nothing says what happens after IDEA-999; deleting the highest-numbered file lets its number be reissued, weakening "never handed out twice". L122, L227, L38.
