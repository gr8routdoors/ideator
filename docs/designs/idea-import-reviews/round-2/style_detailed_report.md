# Stage 9: style review of idea-import.md (decd28d, lines 904–1223)

Reviewer: Style Goldfish (EGM), Mode: REVIEW.
Scope: "Detailed Implementation Plan" through "Verification Plan", `docs/designs/idea-import.md` at commit `decd28d`.

## Summary

The range is dry, direct and free of marketing language: no hyperbole, buzzwords or subjective judgments of code were found. The cited file and line references were checked against commit `5db875c` and are accurate: `document.py:156`, `report.py:17`, `report.py:227`, `apply.py:18`, `apply.py:70`, `store.py:97`, `status.py:19`, `tests/test_grammar.py:76`, SKILL.md lines 65, 67 and 142, and standard lines 36 and 83–100. There is no diff under `plugins/` or `tests/` between `5db875c` and `decd28d`. Both release 1 test names in step 6 exist.

The main weakness is calibration. Several decision rules and verification checks use thresholds or criteria that cannot be measured ("about a fifth", "often", "held up", "a clear yes"). Others make absolute claims ("never refused") that are wider than what the tests assert. A smaller group of findings concerns phrases that point to something without naming it, and sentences too long to implement from.

| Category | Blocker | Major | Nit | Total |
|---|---|---|---|---|
| Defensive caveats and uncalibrated claims | 0 | 5 | 3 | 8 |
| Jargon and undefined references | 0 | 1 | 5 | 6 |
| Filler, wordiness and ambiguity | 0 | 1 | 8 | 9 |
| Synonym redundancy | 0 | 0 | 1 | 1 |
| Terminology consistency | 0 | 0 | 1 | 1 |
| Hyperbole and marketing fluff | 0 | 0 | 0 | 0 |
| Subjective quality judgments | 0 | 0 | 0 | 0 |
| **Total** | **0** | **7** | **18** | **25** |

## Findings

### Defensive caveats and uncalibrated claims

**S-1. Major. Lines 926 and 1207: "whether the discussion was held up" and "without holding up the discussion".**
Both a Prototype 2 measurement and a Phase 5 pass criterion depend on this phrase, but it is not observable as written. Name the measurement. For example: "whether the agent's reply to the next message started before the check returned", or "the time between the person's message and the start of the agent's reply, with and without a check running". Action: CALIBRATE.

**S-2. Major. Line 928: the Prototype 2 decision rule.**
"About a fifth of the tokens" gives the threshold as an approximation. "If the reviewer often breaks the findings form" does not say how often. "Revisit what the bundle includes" names no outcome. "A check" is ambiguous because the sentence compares it with "the full check", so it should say "a quick check". Give exact thresholds (for example "more than 20% of the full check's tokens" and "in more than one of the six runs"), and say what revisiting produces (for example "reduce the core or the step along links, and rerun Prototype 2"). Action: CALIBRATE.

**S-3. Major. Line 918: the Prototype 1 decision rule.**
"The agent drafts the report and the summary in the same turn" is written as a fact but works as a premise, so the rule reads as two unrelated statements. "If both … use under half the context" leaves open whether the limit applies to the two together or to each. "A summary paged in groups of about 20 items is enough" sets a page size that Prototype 1 does not measure: its recorded values (claims, kinds, report length, context) do not include a page size. "This document says so" does not name the section to change. Suggested wording: "If drafting the report and the summary together, for the whole transcript, uses under half the context, one `stage` call stands and the summary is paged in groups of 20 items. Otherwise … and 'The import, step by step' says so." Action: CALIBRATE.

**S-4. Major. Lines 1057 and 1208: "never refused".**
"`archive`, `restore` and an ordinary `record` are never refused" (1057) and "`archive` is never refused" (1208) are absolute claims. The tests verify only that the consistency gates and the open-conflict rule do not refuse these commands. A malformed report, an outside change or a lock can still refuse them. Write "are not refused by the gates, even with open findings and open conflicts". Action: CALIBRATE.

**S-5. Major. Line 1202: "only after a clear yes".**
"Clear" is a subjective criterion in a pass/fail check. Step 16 (line 1141) already requires the skill to state "what counts as approval". Point to that definition: "only after a reply that counts as approval under the skill's rule, to the staging file as last shown". Action: CALIBRATE.

**S-6. Nit. Line 906: "the code has not changed since".**
This is accurate at `decd28d`, but "since" has no end point and the statement stops being true after the next code commit. Write "the code is unchanged between `5db875c` and `decd28d`", or drop the clause and keep only the anchor commit. Action: CALIBRATE.

**S-7. Nit. Line 1208: "the counts show on every message".**
The prompt hook (step 10, `hooks.prompt`) adds the counts to every message the person sends, not to every message in the conversation. Write "on every prompt". Action: CALIBRATE.

**S-8. Nit. Lines 1191 and 1212: "run each journey once" followed by "a table of each check and its result".**
The agent's behaviour is not deterministic, so one run per CUJ supports "observed in one run", not "passes". Have the Phase 5 results table record the run count, so that a reader does not take one run as proof of reliability. Action: CALIBRATE.

### Jargon and undefined references

**S-9. Major. Line 980: "the same pairs as the existing information item".**
"Information item" is not defined anywhere in the document. The intended reference seems to be the `contradiction` item of severity `info` that `check.py:193` produces from `Idea.contradicting_pairs(load)`. If the phrase is left unresolved, an implementer may write a second pair-finding routine. Name the function and the code: "the pairs `Idea.contradicting_pairs` returns for the `contradiction` info item (`check.py:193`), restricted to standing entries". If that is the intent, also say whether `open_conflicts` reuses `contradicting_pairs`.

**S-10. Nit. Line 1021: "the 400-line rule, and the switch to the full bundle above 60%".**
The bullet lists nouns from "Keeping an idea consistent" without verbs, so the reader cannot tell what each one does. "60%" does not say of what. Line 1054 says "above 60% of the file". Repeat the measure here (for example "when the changed entries exceed 60% of the file's lines"), or point to the section's paragraph.

**S-11. Nit. Line 1154: "in print mode".**
The term is not defined in this range. Write "in print mode (`claude -p`), where permission prompts cannot be answered".

**S-12. Nit. Line 972: "The local set-aside list moves onto `Result`."**
"Local" does not say whose local variable is meant. Write "The set-aside list that `apply_report` keeps in a local variable becomes `Result.set_aside`."

**S-13. Nit. Line 908: "Decision gate."**
The paragraph traces OQ7 and OQ8 to steps. It gates nothing. A label such as "Traceability" or "Decisions carried" describes it better. "OQ1–OQ8 are decided, and this plan follows them" also leaves OQ1–OQ6 untraced, while OQ7 and OQ8 are traced. Either trace all eight or say why only these two are traced.

**S-14. Nit. Line 1072: "carries the check over or not".**
Name the condition here, in one clause: "carries the check over when the target had no uncovered change". The test at line 1125 states it.

### Filler, wordiness and ambiguity

**S-15. Major. Line 1030: the scope of "except for `resolve`, `archive` and `discard`".**
The sentence "With it, the command calls `bring_up_to_date` before writing and `prepare` after, except for …" does not say whether the exception covers both calls or only `prepare`. It also does not say which `discard` is meant: there is no idea-level `discard`, and `discard IMPORT-NNN` is added only in step 14. Split it into two sentences, for example: "Every writing command calls `bring_up_to_date` before writing. All except `resolve`, `archive` and `discard IMPORT-NNN` call `prepare` after writing and add `review` to their result."

**S-16. Nit. Line 1071: an overlong sentence and "returns the result above".**
One sentence lists ten actions in order: writing, the digest check, the change, the merge-refusal check, effects, digest, atomic write, record digest, copy sources, prepare check. Turn them into a numbered list so that the order can be implemented and tested. "The result above" does not say which result. It seems to mean the staging result described under "The writer: staging, changing and merging".

**S-17. Nit. Lines 1000, 1057 and 1124: dense test bullets.**
Each packs several assertions into one sentence of 50 to 70 words, joined by semicolons. Break them into sub-bullets, as steps 6 and 15 do elsewhere ("Imported kinds", "`cite`", "Merge"), so that each assertion maps to one test.

**S-18. Nit. Line 922: grammar.**
"A live insight that nothing links to it" contains a resumptive pronoun. Write "a live insight that nothing links to".

**S-19. Nit. Line 926: "a smaller one" and "in quick succession".**
Name the smaller model the prototype uses, so that the Phase 0 results can be reproduced. Give the interval between the three reports (for example "within 60 seconds").

**S-20. Nit. Lines 936 and 1185: positional references ("the staging file above", "any Future Improvement above").**
Name the sections: "The import staging file" and "Future Improvements".

**S-21. Nit. Lines 1083–1088: the command list omits stdin.**
`stage`, `record IMPORT-NNN` and `replace` read their input on stdin (lines 425–429), but step 14 does not say so. `replace IMPORT-NNN --item X` therefore reads as if it took no replacement text. Add "report on stdin" and "one entry or directive on stdin", as the command table does.

**S-22. Nit. Line 1152: "when the person looks".**
The trigger is vague. Write "when the person asks to see them".

**S-23. Nit. Line 1217: "Once everything is on `trunk`".**
"Everything" is not defined. Write "Once steps 1–3 and the Phase 1–4 changes are merged to `trunk`".

### Synonym redundancy

**S-24. Nit. Line 1056: "clock set through the writer's clock".**
"Clock" appears twice. Write "with the writer's clock set 31 minutes ahead".

### Terminology consistency

**S-25. Nit. Lines 928, 1070–1071, 1150 and 1097: inconsistent terms.**
- "A check" (928) and "the quick check" are used for the same thing.
- "A writer result" (1150) and "the writer's result" are used for the same thing.
- "The staging result" (1097, 1124) and "the result above" (1071) are used for the same thing.

Use one term for each throughout. The rest of the document uses "quick check", "the writer's result" and "the staging result".
