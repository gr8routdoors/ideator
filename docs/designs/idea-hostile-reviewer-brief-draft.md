# Brief (draft): a hostile reviewer of the idea plugin's own

Status: decided, 2026-12-17. Written because release 3's Phase 0 decision rule says so: EGM's design critic, with the standard's revised "Hostile review" section, did not pass on the session's model (Opus). Devon took all three picks below and decided that a contradiction blocks a conclusion resting on one of its sides (the design's OQ10, OQ11). The persona is `plugins/idea/standards/hostile-reviewer.md`, tested by Phase 0's rerun before the hostile review is built. See [`idea-hostile-review-phase0/results.md`](idea-hostile-review-phase0/results.md).

## Why

Release 3 borrows EGM's design critic as its reviewer, overridden by the standard's "Hostile review" section. Phase 0 showed the borrowed persona with the revised section is strong on rushed synthetic designs (Opus: 96.7% of planted problems, 1.5 false Flaws per run) but weak and noisy on a real, carefully argued draft: 9.3 of 20 recorded problems (10 needed), and about 18 false Flaws per run, half its output. The false Flaws had three causes:

1.  **Arguing with a choice.** The largest block (9 Flaws across runs) said "no undo after an applied import", which the draft rules out on purpose as a non-goal. The critic's own brief is to challenge decisions, which is right in an EGM review and wrong for a Flaw: a deliberate choice, stated as such, is not a gap.
2.  **Options criticised for being unchosen.** An idea imported for review holds the draft's decisions as options; the reviewer often filed "option O-n is not adopted" or argued for one option against another.
3.  **Rules from outside the bundle.** Flaws cited what a later design adopted, or what release 1 "must" do, without the bundle saying so.

And the misses were the problems that need knowledge outside the document (five of the 20 need release 1's files) or a long chain of reasoning about failure (partial writes, two sessions, a moved entry).

## Agreed shape (proposed)

*   A persona file of the plugin's own, `plugins/idea/agents/hostile-reviewer.md`, read by the hostile subagent in place of EGM's design critic. It holds only what a Flaw needs: the five passes and the typing rule (moved from the standard, so the standard keeps the format and the grammar), and three new rules:
    *   **A stated choice is not a Flaw.** A non-goal, a rejected option or a decision with its reason is not a gap or an error. Raise it only if the idea contradicts it elsewhere, or if its reason is wrong or unsupported (then the Flaw targets the reason).
    *   **Options are not decisions.** In an idea imported for review, judge each option on its own: is it inconsistent, wrong, unsupported or missing a failure case. Never raise that it was not chosen.
    *   **Cite only the bundle.** A Flaw's explanation quotes the idea or a given source. A rule from elsewhere is not evidence; if the reviewer believes something outside the bundle matters, it says what to check, as a gap.
*   **Context for real ideas.** The bundle may name, in a "Background" section, the files of the system the idea changes (as the import's sources already can). This is the lever for the misses that need release 1's files. Scope and size limits are an open question.
*   **Measured, not assumed.** The persona ships only after Phase 0 is rerun with it on the same fixtures and the same decision rule, plus a second real draft (proposed: the first draft of `idea-hostile-review.md`, with this release's EGM Blockers and Majors as its key).

## Decisions (Devon took each pick, 2026-12-17)

1.  **Accept, build the persona, or change the bar?** Opus with the borrowed persona missed the real-draft bar by 0.7 on average; two runs of three passed. Options: (a) build this persona and rerun Phase 0 before Phase 1 (about a day); (b) accept Opus as passing in substance, ship the borrowed critic with the revised section, and build this persona in release 4; (c) change the bar. **Pick: (a), but start Phase 1 alongside it**, since Phases 1–3 (grammar, gates, migration) do not depend on the reviewer; Phase 4 (`stage --hostile`) waits for the rerun.
2.  **Background files in the bundle?** **Pick: yes, the sources the person names at `stage --hostile --source`, as today; no automatic discovery.** It keeps the bundle the person's choice.
3.  **Was "no undo after an applied import" a real Flaw?** The scorer marked it false because the draft rules undo out on purpose; it could be argued real, since release 2 later found the pain it describes. **Pick: false, by the first rule above**; a person who disagrees keeps it in the preview.

## Out of scope

Changing the default model (stays `inherit`, OQ4); EGM's own personas; a reviewer for documents that are not ideas.
