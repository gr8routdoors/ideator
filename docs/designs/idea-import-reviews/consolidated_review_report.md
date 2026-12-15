# Consolidated review: idea-import.md (EGM, release 2)

*   **Document:** `docs/designs/idea-import.md`
*   **Mode:** uninterrupted (Devon asleep). Stages 5 → 6 → 7 → 8 → 9 ran in order, with reviewers in parallel within a stage, each in a fresh context (direct dispatch). After stage 9, one re-audit.
*   **Reports:** `zoom_out_report.md` (5), `comprehension_report.md` (6), `critic_report.md` (7), `intermediate_zoom_out_report.md` (8), `implementation_readiness_report.md` (9), `re_audit_report.md` (re-audit of the plan)
*   **Commits:**
    *   e053540: draft;
    *   543f6d5: stage 5–7 fixes;
    *   5db875c: stage 8 fixes;
    *   bfaae22: stage 9 fixes, with the plan rewritten.

## Outcome

There were three Blockers across the stages, and all three are resolved. Stage 8 found no unresolved Blocker or Major from stages 5–7. The re-audit's result is recorded in `re_audit_report.md` and summarized in the last section.

The review changed the design substantively in six places:

*   **Approval.** The person approves by typing `approve <token>`. The prompt hook records the phrase, and the writer refuses an import without it. This replaces "the skill asks", and came from stage 5's catalyst.
*   **The token.** It is computed from the current file and the would-be file, so a change to the report, the date, or another idea that a link or answer reaches all invalidate an approval (stage 7 design).
*   **Security and privacy.** A new section: source text is data, sensitive content is flagged before it is committed, and preview files are short-lived (the stage 7 Blocker). It comes with CUJ 10.
*   **Imported requirements** always carry an explicit priority, shown to the person as their decision (stages 5, 6 and 7).
*   **Claims come from the whole source** before any batching (stages 5 and 7).
*   **A declined move** that would have reopened a question leaves a question in its place. A new `idea check` warning keeps a contradicted answer visible (stages 5 and 7).

## Blockers

| # | Stage | Finding | Resolution |
|---|---|---|---|
| B1 | 7 (design) | No security or privacy analysis: source text can steer the agent; confidential content is committed; previews keep imported text | A "Security and privacy" section; CUJ 10; standard rules; previews deleted on apply, on the next preview, or after 24 hours |
| B2 | 9 (codebase) | The preview path used `state._key`, an absolute path, so `Path(state)/"previews"/key` pointed into the ideas folder and would overwrite `IDEA-001.md` | `state.folder_key()` (16 hex characters of a SHA-256); a test that preview paths are under `<state>/previews/<16 hex>/` |
| B3 | 9 (codebase) | The plan named a directive table in `grammar.py` that does not exist; directives are parsed in `report.py`, and an unknown directive falls through to `risk` | Step 3 adds `cite` to `DIRECTIVE_START_RE` with its own branch before the risk fall-through |

## Majors (resolved)

| Stage | Finding | Resolution |
|---|---|---|
| 5 zoom-out, 7 design, 7 style | The Goal "every release 0.1 report stays valid" contradicted requiring previews; approval overclaimed | Goals name the two deliberate changes; approval enforced by the phrase (OQ4); a "Limits" paragraph says what it does not prove |
| 5 zoom-out, 7 design | `open --report` had no `--reconcile`, but CUJ 6 needs a confirmation, a priority and a move | `preview --new` and `open --report` are always reconciling |
| 5 zoom-out | Preview `.md` and `.diff` files and their pruning were speculative | One would-be file per idea; no diff; deleted on apply, replaced on the next preview, or after 24 hours |
| 5 catalyst, 6, 7 design, 7 style | An imported requirement silently defaulted to `must`; step 4 contradicted the risk row | Every imported R carries a `priority` note (grammar and parser); a preference is proposed as `should`; each is a person's decision in the review |
| 5 catalyst, 7 design | Splitting a source filed early parts before later parts were read | Claims are extracted from the whole source first; batching only when the review cannot fit, each batch previewed and approved |
| 5 catalyst, 7 design | A declined move left the contradiction owned by nobody | The agent offers a question "Does X still hold, given Y?"; new `contradicted-answer` warning in `idea check`, counted at session start |
| 5 catalyst | The approval was only asked for | The approval phrase through the prompt hook (OQ4 recommended) |
| 6 | Release 1 mechanics (kinds, standing, reconciling, invariants, fresh-reader check, outside changes) were cited but not explained | "Background: release 1 in brief" and "Terms" |
| 6, 7 style, 7 structural | "Imported CN refused (invariant 10)" was misattributed | The parser refuses a new imported CN; invariant 10 requires `confirmed by` on a promoted one; tables corrected |
| 6 | The token across midnight gave a misleading refusal; CUJ 8's message differed from the spec | Refusals name the cause (file changed, date changed, result differs); CUJ 8 uses the same message |
| 7 design | The token hashed only this idea, but `apply` reads other ideas | The token is computed from the would-be file, which captures every input |
| 7 design | Relabelling imported claims as `stated` bypassed the preview | A Risks row; the fresh-reader check flags it; a one-line review for a single quoted claim removes the incentive (stage 8) |
| 7 design, 7 structural | No version-skew rule: release 1 refuses release 2 files | "Rollout & Rollback": the team upgrades together; README note; Risks row |
| 7 design | Matching skipped discarded and set-aside entries | A matching row for revivals, shown as the person's decision, whose body names the revived entry |
| 7 design | Re-imports repeat work | An "already imported" row; `sources` in the preview; remembering what was left out is a Non-Goal |
| 7 structural | The roadmap was not updated; Additional Resources and Future Improvements were missing; ADR-011 had no location | Both sections added, with ADR-011's path; the roadmap update is Phase 3 step 16 |
| 7 structural | No Security, Concurrency or Rollout NFRs | Added, in release 1's format |
| 7 structural | No risks for confidential content, mixed versions or injected instructions | Three Risks rows; columns aligned with release 1 (Effect, Detection) |
| 7 structural | No rejection reasons for OQ2 and OQ3's alternatives | Added; open questions renamed OQ1–OQ5 so they do not collide with entry IDs |
| 7 style | "Nothing is written until the person has reviewed it" overclaimed; NFR "no source content outside the idea" was false | Reworded to what is enforced; NFR rewritten as "the plugin stores no source" |
| 8 | `--reconcile` could not change the token, so a test and a refusal cause could not hold | `--reconcile` is not in the token; the test expects release 1's reconcile refusal |
| 8 | The new warning was missing from G§4; G§10's "omit for must" contradicted the new rule; `check` was missing from the overview | Grammar item 6 (G§4) and the G§10 comment amended; overview lists five changed parts |
| 9 readiness | No decision gate for OQ1–OQ5 | "Decision gate" at the head of the plan, mapping each question to the sections it affects |
| 9 readiness, codebase | `preview` inside `writing()` would rewrite the index and digests | `reading()`: same lock, no writes; `_compute` and `_compute_new` take a session |
| 9 readiness, codebase | The preview `.json` lacked the digest needed to name the cause; `open --expect` was undefined when another idea took the number | `.json` schema with `current_digest`; another idea taking the number refuses as "result differs", with a test |
| 9 readiness, codebase | No code built the preview summary; the `Result` shape was unstated | New `Result` fields named and typed; `summary()` builds each JSON field; `record`'s result unchanged |
| 9 readiness, codebase | `prompt()` returns before anything when no idea is selected, so a CUJ 6 approval would be lost | The approval check runs first, from `hook_input["prompt"]`; a notice for success and failure; tests with no selected idea |
| 9 readiness, codebase | `approvals.py`: signatures, matching and helpers unstated; `state.py` not listed | Step 9 gives the signatures and the `token.startswith(h)` rule (lower case, at least 8 characters, consume all matches); step 7 adds `state.locked_json` and `folder_key` |
| 9 readiness, codebase | The cross-idea warning was undefined and invisible to `status` | `Idea.contradicted_answers(load)`, scoped to this idea and the answer's idea; code, message and severity; counted through `check_idea` |
| 9 readiness, codebase | The skill and the standard still said imported entries are insights or assumptions only | Steps 13 and 14 list each line to replace, the new command rows, and reviewer checklist item 7 |
| 9 readiness | Missing tests | Step 12 adds `preview --new` without a folder; refusal parity; `--reconcile` outside the token; clean-up; consumption; hex case; `sources` and `size`; `--expect` on a non-import; header values after `open --report` |
| 9 codebase | Wrong release 1 test named; Phase 1 grammar items misnumbered | `test_record.py:339` and `test_report.py:80` named, with how each changes; items renumbered 1–7 |
| 9 style | Performance targets disagreed (10 ms vs 200 ms); "the right cause" could not be checked; Phase 0 had no decision rule | Targets aligned; each mismatch test asserts its exact message; P1 has a decision rule, and P2 names its fallback |

## Declined

*   **Fix the date at preview time (stage 5 catalyst Nit).** Rejected as Alternative G: History would show a date before the write.
*   **Re-preview automatically on a token mismatch (stage 5 catalyst Nit).** Declined. It keeps the writer simple, and the agent previews again in one call.
*   **Move the preview JSON example to the plan (stages 5 and 8 Nits).** Kept in the Technical Plan: the result shape is part of the design, as in release 1.
*   **Open an empty idea, then import (stage 5 zoom-out Nit).** Recorded as Alternative F and rejected: a declined import would leave an idea behind.

## Questions only Devon can answer

They are in the design's "Open Questions", each with a recommendation and the alternatives it rejects:

*   **OQ1.** May an import create requirements, questions, options and risks, keeping "never a conclusion"? This relaxes the ADR-011 rule.
*   **OQ2.** Should there be an `also in` note and a `cite` directive?
*   **OQ3.** Must every import, even a single quoted claim, go through an approved preview?
*   **OQ4.** Should the approval be a typed phrase that the prompt hook records?
*   **OQ5.** Should speaker names appear in transcript passages?

## Open Nits

The remaining Nits are in the stage reports. Most wording Nits from stages 7 and 9 were applied with the fixes above.

## Re-audit

One re-audit of the rewritten plan, by egm-codebase-details (`re_audit_report.md`). Every earlier Blocker and Major is resolved, and every file and line reference matches the code. It found three new Majors, all fixed in the commit that adds this section:

*   **The active-idea lookup.** Moving it onto a locked helper would have changed release 1's lock-free read and hidden the approval notice when the data folder is unwritable. The lookup stays lock-free (`state.read_json`), and `prompt` catches lookup errors; the test's unwritable folder is a path under a regular file, since the tests run as root.
*   **`reading()` and `.lock`.** `reading()` may create only `.lock`, which git ignores, and the side-effect test allows for it, with a case for a folder that has no `.lock`.
*   **The refusal-parity test.** It named fixtures that do not exist; it now uses a shared table `REFUSAL_CASES` in `tests/helpers.py`, with six named cases.

The review is complete. The design waits on Devon's answers to OQ1–OQ5 (the plan's decision gate).

## Devon's decisions after the review (2026-12-15)

Devon answered OQ1, OQ3, OQ4 and OQ5; OQ2 is open. The design was revised to match, after the review:

*   **OQ1:** imports may create conclusions. Invariant 10 stays: an imported conclusion carries `confirmed by` naming the person who approved the import, with "(approved in advance)" when they did.
*   **OQ3:** approval by default; **approval in advance** on the person's explicit instruction for one import (CUJ 11). An import into an existing idea is still previewed, and preview files (now with a diff) are kept for 7 days so the change can be seen afterwards; a new idea opened in advance (`open --report --approved-in-advance`) needs no preview.
*   **OQ4:** lowest friction: the agent judges a clear yes. The approval phrase, the prompt-hook change and `approvals.py` were removed; the hooks are unchanged. The writer checks only that the token names a matching preview.
*   **OQ5:** speakers are named; a role only when the source gives no name.

These changes were not put through another EGM round; a single consistency check was run on the revised text (below).

**Consistency check.** A fresh reviewer found no leftover of the removed approval phrase, hook change or old kind rule. It found two Majors and seven Nits, all fixed in the commit that adds this paragraph:
*   with approval in advance, credentials and personal data must be left out by the agent, since there is no review before the write;
*   "approved preview" in grammar item 5 became "preview";
*   the OQ2 decision gate's list was completed;
*   a cross-reference and the compatibility test list were corrected;
*   added how approval in advance covers batches, the retry of a refused `open --approved-in-advance`, and a Phase 4 check that a vague instruction is not taken as approval in advance.

## Devon's revision of OQ1 and OQ3 (2026-12-15, later the same day)

Devon withdrew approval in advance and asked for a simpler, always-approved import. The design was rewritten:

*   **Every import is staged.** The preview-and-token design reviewed above (`idea preview`, `record --expect TOKEN`, `open --report`, `--approved-in-advance`, kept previews) is replaced by an import staging file, `.ideas/.imports/IMPORT-NNN.md`, in idea-file format. It adds a `Changes to IDEA-NNN` section for changes to existing entries and a writer-computed `Effects` section. New commands: `stage`, `record IMPORT-NNN`, `drop`, `replace`, `merge --approved-by --expect`, `discard`. The preview-and-token design is now Alternative A.
*   **Per-item approval.** The person approves everything, or keeps, drops or changes items by ID; each change rewrites the staging file, with no history.
*   **OQ1 stands:** imports may create conclusions, and the merge adds `confirmed by` naming the person who approved. There is no unconfirmed state.
*   **The receipt** lists every entry the merge created or changed. Revising a merged import as one unit goes to release 3; auto-approval goes to the Backlog.
*   **OQ6 (new, open):** a fresh-reader (EGM) review of the staging file. Nothing in the design depends on it until Devon has discussed it.

The findings above were on the preview-and-token design. Those about matching, provenance, kinds, the `also in` note, `idea check`, security and the test plan carry over; those about tokens, preview files and approval in advance no longer apply. **The staging design has not been through EGM;** the plan asks for stages 5–9 before Phase 2.
