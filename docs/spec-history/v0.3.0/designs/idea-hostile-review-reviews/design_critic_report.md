# Stage 7: Design critic review

*   **Target:** `docs/designs/idea-hostile-review.md`, lines 1–572 (the feature; the implementation plan is out of scope).
*   **Standard:** `feature-spec-standard.md`.
*   **Baseline read:** the brief, `idea-import.md` ("Keeping an idea consistent", "Conflicts with a resolved idea", "Gates", "What the writer keeps", "Uncovered change", "The reviewer", "The full check at the gates"), `idea-grammar.md` G§3–G§13.
*   **Persona:** EGM design critic, Mode: REVIEW.

Standard compliance: the document has a problem statement, goals, non-goals, an architecture, six alternatives, a risk table and non-functional requirements. Gaps against the standard are listed as findings (F-21, F-22). Most findings are about rules that contradict each other or leave a way around the gate.

Severity counts: 1 Blocker, 8 Major, 24 Minor.

---

## Blocker

### F-1. A fix needs no reason and accepts any standing entry, so "fixed" lets a Flaw be closed with no record of why

*   **Scope:** "Fixing a Flaw" (lines 263–274); "Changes to the grammar" item 6, *fix* precondition (line 209); "Gates" (line 337, "a report may fix a Flaw and confirm in one write").
*   **Finding.** Case (a) accepts as the fix **any** standing entry of the idea that is not a Flaw, once the report is applied. Nothing ties E to the Flaw: E may be an entry that existed before the Flaw was raised, may be unrelated, and may even be the targeted entry itself while it still stands (for example `flaw FL-2 → fixed by CN-2` on an `unsupported` Flaw targeting CN-2). The directive takes no person and no reason. So for every type but `contradiction`:
    *   fixing is a cheaper way to close a Flaw than accepting: accepting needs a person and a reason and is listed in the Resolution line; fixing needs neither and is listed nowhere;
    *   the gate can be cleared in the same report that confirms (line 337), so the full check that ran before the confirmation never read the "fix";
    *   the outcome is the second failure the Problem section names (line 68): "a comment is marked done whether the text was fixed, the reviewer was overruled, or the comment was simply ignored, and the reason is lost". The design reproduces it inside the grammar.
    
    The skill says each fix is the person's decision (line 487), but that is a skill rule only; the grammar and writer allow it from any reconciling report.
*   **Recommendation.**
    1.  Give the fix directive a person and a reason, as accept and reject have: `**flaw FL-n → fixed by E** · <person> · <reason>`, written into the `fixed by` line. The merge writes the approver's name into a staged fix, as for staged accepts.
    2.  Narrow case (a): E must be a new entry of the same report, or the result of a move or `supersedes` in the same report (this keeps the demotion fix of line 274, because the move gives a new identifier), or an entry added after the Flaw (its number allocated after the Flaw's). Refuse E when, followed forward, it is a target of the Flaw with the same identifier it had when the Flaw was written (an unchanged target is not a fix).
    3.  State in "Gates" that a fix in the same report as a confirmation is checked by the quick check that follows, as release 2 says of a confirming report's content, and that this is accepted.

---

## Major

### F-2. Quick checks cannot see Flaws, so they report recorded contradictions again as findings, which gate every confirmation

*   **Scope:** "Consistency checks and Flaws" (lines 438–439); "The idea standard" (line 478, "Quick consistency check: unchanged"); I"The reviewer" (import lines 1092–1093).
*   **Finding.** Release 2's quick check reports "a NEW or CHANGED entry that cannot hold together with another entry in the bundle, unless the two are joined by a `contradicts` link". In release 3, a recorded contradiction is a Flaw, and Flaws are never in a quick bundle ("The change", "Around the change"). The quick standard is left unchanged. So when either side of a recorded contradiction changes (gains a link, a note, a `cite`), the quick check sees two entries that cannot hold together, no `contradicts` link, and reports a finding. Every open finding gates every confirmation (import OQ14). The person must dismiss it, the dismissal is per checkout, so each teammate's checkout raises it again. Worse, in a migrated idea the old `contradicts` links are still on the entries and the unchanged quick standard still treats them as "recorded", although the spec says they have no effect, while contradictions recorded in release 3 are treated as unrecorded: the two eras behave the opposite way.
*   **Recommendation.** Put, under "Around the change" in the quick bundle, each open or accepted Flaw (and each fixed contradiction Flaw) that targets a NEW or CHANGED entry, read-only, marked as a Flaw. Change the quick standard's rule to "unless an open contradiction Flaw targets both". Add the line the full check gets ("do not report a problem that an open or accepted Flaw already records") to "Quick consistency check". Decide whether the old `contradicts` links count as recorded in a migrated idea (they should not, since the Flaw does).

### F-3. A staging file of Flaws only has no check, but release 2 uncovers it whenever the target's digest changes, which any Flaw change or migration does

*   **Scope:** "Consistency checks and Flaws" (line 438, "a staging file holding only Flaws (a hostile review) is covered without one"); "The hostile review, step by step" (line 419); I"Uncovered change" (import lines 956–959, 965); I"Gates" (import line 909).
*   **Finding.** Release 2 gives a staging file an uncovered change "whenever its target's digest differs from the one its last finished check read", and a new staging file "starts with a record whose `checked.md` holds no entries ... so the whole file is uncovered". The spec only removes Flaws from the entry comparison. It does not change the target-digest rule or the new-file rule. For a hostile review's staging file:
    *   it has no finished check, so there is no digest to compare with; release 2's rule as written leaves it uncovered;
    *   any write to the target, including fixing, accepting or rejecting another Flaw, and the migration itself, changes the target's digest;
    *   the merge is then refused for an uncovered change, and `review-bundle IMPORT-NNN` either builds a bundle whose "The change" is empty (all staged items are Flaws) or returns `nothing_to_check`, which does not clear the condition. The merge can loop between "uncovered" and "nothing to check".
*   **Recommendation.** State the rule: a staging file whose items are all Flaws, and Flaw directives, is covered whatever the target's digest; or compute the target-digest condition on the target with Flaw entries removed. Add a test: stage a hostile review, change a Flaw in the target, merge with `--session`.

### F-4. Merging and superseding Flaws close open Flaws without a reason, and let a contradiction be accepted despite OQ2

*   **Scope:** "Changes to the grammar" item 6, *merge* and *supersedes* (line 208); Terms "Open Flaw" (line 49); "Accepting and rejecting" (lines 276–281).
*   **Finding.**
    *   *Merge* needs "two standing Flaws of the same type". A fixed Flaw and an accepted Flaw are standing. Merging an open Flaw into an accepted one appends its targets to the accepted Flaw: the open Flaw's gate disappears with no person, no reason and no entry in the Resolution line. Merging an open Flaw into a fixed one does the same, and the merged-in targets are now under `### Fixed` with a fix that was never about them.
    *   *Supersedes* may set a Flaw aside "with a restated Flaw of the same kind, for example to correct its type". Superseding a `contradiction` with an `inconsistency` naming the same two entries, then accepting that, accepts a contradiction, which OQ2 forbids. Superseding an `unsupported` Flaw on CN-2 with a `gap` Flaw with no target removes CN-2's gate. Neither records a person or a reason.
    *   A set-aside Flaw is neither open, fixed, accepted nor rejected; it stays under `## Flaws` and cannot be pruned (prune takes only fixed Flaws), so set-aside Flaws accumulate in the file.
*   **Recommendation.** Allow *merge* only between two open Flaws (not fixed, not accepted) of the same type. Drop `supersedes` on Flaws: correcting a type is a `reject` ("mistyped; restated as FL-new1") plus a new Flaw in the same report, which leaves the reason in History. If supersession is kept, require the superseder to have the same type and every target of the superseded Flaw.

### F-5. Fixing an accepted Flaw breaks invariant 14, and a reopened one comes back as accepted, so an undone fix does not block

*   **Scope:** "Changes to the grammar" item 6, *fix* ("An open or accepted Flaw moves into `### Fixed`", line 203); invariant 14 (line 333); item 8 (line 211); "A Flaw's state is its latest `state` note" (line 196).
*   **Finding.** Invariant 14 says a Flaw's latest `state` note is not `accepted` while it is under `### Fixed`. *Fix* allows an accepted Flaw and writes no `state` note, so fixing an accepted Flaw breaks the invariant and step 8 refuses the report. If the implementation instead lets it through, then when the fix stops standing, item 8 moves the Flaw back under `## Flaws` with its latest `state` note still `accepted`: it is an accepted Flaw, not open, so the undone fix blocks nothing, contrary to Goal line 79 ("the Flaw reopens if the fix is undone").
*   **Recommendation.** Pick one: (a) *fix* takes only open Flaws (accept first must be taken back with `→ open`); or (b) *fix* of an accepted Flaw also writes `*state:* open · <date> · fixed by E`, so a reopen is open. Then invariant 14 holds as written.

### F-6. A take-down of an entry that fixes a Flaw in a resolved idea is refused by invariant 14

*   **Scope:** invariant 14 (line 333); "Fixing a Flaw", "A fix stands" (line 272); "Changes to `idea check`" (line 450, "a fixed Flaw whose fix, in another idea, no longer stands (cannot happen ...)"); G§10 step 8; I"Conflicts with a resolved idea".
*   **Finding.** A resolved idea may hold fixed Flaws whose fix is of kind (a), an entry of that idea. A take-down from an active idea (`invalidate A-2 in IDEA-003 by I-4`) makes A-2 stop standing. If A-2 is the fix of FL-1 in IDEA-003, FL-1's fix no longer stands, but a resolved idea receives no reports, so nothing reopens FL-1. G§10 step 8 checks every invariant on each idea a take-down changed, and invariant 14 ("then its fix stands") fails, so the writer refuses the take-down. Release 2's only way to settle a conflict with a resolved idea without restoring it is blocked whenever the old entry happens to be a fix. The `idea check` warning at line 450 assumes this cannot happen; it can. Invariant 8 has an exception for questions in the same situation; invariant 14 does not.
*   **Recommendation.** Mirror invariant 8: when a fix was taken down from another idea, a failure of invariant 14 is a warning, not a failure ("fixed Flaw whose fix was taken down from another idea"), and the Flaw reopens at the idea's next report once restored. Re-word line 450's warning accordingly, and add the matching case for a pruned Flaw. Add a test: resolved idea with a fixed Flaw; take down its fix from an active idea.

### F-7. A contradiction with an entry in an archived idea can never be closed honestly

*   **Scope:** "The Flaw types", contradiction fix (line 242); "Fixing a Flaw" (lines 268–270); OQ2 (line 101); I"Keeping an idea consistent" ("a pair with an abandoned or superseded idea is not an open conflict", import line 830).
*   **Finding.** A contradiction Flaw in IDEA-001 targets I-3 and O-2 in IDEA-002. IDEA-002 is then archived (not gated). In release 2 the conflict stopped counting. In release 3 the Flaw stays open and blocks resolving IDEA-001. It can be fixed only by (b), a target that no longer stands; O-2 still stands in the archived idea, and a take-down applies only to a resolved idea. It cannot be accepted (OQ2). The only ways out are to restore IDEA-002 and change it, to take down I-3 when I-3 is right, or to reject the Flaw with a reason that is false ("they do not contradict"). The same holds for a target in a resolved idea that is later archived as superseded.
*   **Recommendation.** For fix (b), count a target in an abandoned or superseded idea as no longer standing (keeping release 2's rule), so `flaw FL-1 → fixed by O-2 in IDEA-002` is accepted; and for the gates, do not count a contradiction Flaw whose other side is in an archived idea, as release 2 did not. State it in "Gates" and add the case to the tests.

### F-8. The gate follows only History, so a targeted entry can be restated as a new conclusion and killed

*   **Scope:** "Gates", "Following forward" (line 345); Non-Goal "Gating on what a conclusion depends on" (line 93); "Fixing a Flaw" (b) (line 268).
*   **Finding.** A Flaw targets a conclusion only when a target, followed forward through History, is that conclusion. A report that adds `CN-new1` with the same claim as the targeted I-3 and `*kills:* I-3` confirms CN-new1: I-3 is set aside (no History row, so nothing follows forward to CN-new1), and no open Flaw targets CN-new1. For an `unsupported` or `error` Flaw, the Flaw then stays open but holds back nothing except resolving; and since I-3 no longer stands, the same report can also fix the Flaw by I-3 under (b), so resolving is clear too. For a contradiction (with OQ1's narrowing) the same move confirms one side of a recorded contradiction and closes the Flaw in one write, with the contradiction now between R-3 and CN-new1, unrecorded. Release 2 blocked every confirmation in an idea with an open conflict, so this path did not exist there for contradictions. The quick check after the write may catch it, after the conclusion is confirmed.
*   **Recommendation.** For the Flaw condition, follow a target also through `set aside` notes written in the same report, to the entry whose `kills` or `supersedes` link set it aside: a conclusion added in the report that sets aside a target of an open Flaw is refused. For fix (b), when the target was set aside by an entry of the same report, require that entry not be a conclusion confirmed in it (or require the person and reason of F-1). State that this closes OQ1's main loophole; it bears on OQ1's decision.

### F-9. Keeping a finding as a Flaw narrows import OQ14, which Devon decided, without asking

*   **Scope:** "Consistency checks and Flaws", "Findings kept as Flaws" (lines 440–444); OQ7 (line 106); CUJ 17 step 2 (line 158); I"Gates" (import line 905: "Every open finding of the file consulted gates (OQ14), whatever entry it is on"; "Proposal for OQ23 ... is not adopted").
*   **Finding.** Release 2's decided rule is that every open finding gates every confirmation. Turning a finding into a Flaw resolves the finding and replaces it with a gate on its targets only; CUJ 17 presents this as a benefit ("F-3 no longer blocks confirming CN-2"). The brief's decision 6 says findings "can be promoted" into a lasting Flaw; it does not say that the promotion narrows the gate. OQ7 describes the narrowing as an easing of OQ23 "without adopting it", but in effect it adopts per-finding narrowing at the agent's offer, for any finding the person chooses to keep. This is a change to an owner's decision presented as a consequence, not as an open question.
*   **Recommendation.** Make it an open question for Devon: "Does a finding kept as a Flaw stop gating unrelated confirmations?" with the two answers (narrow to targets; or the Flaw gates every confirmation in the idea while open, like a finding). Until decided, keep the strict rule for Flaws with reviewer `consistency check`, or state the narrowing in the Overview's list of changes to release 2.

---

## Minor

### F-10. Migration duplicates a pair when both sides carry a `contradicts` link

*   **Scope:** "Migrating release 2's contradictions", "Which pairs" (line 356); Risks row 3 (line 513).
*   **Finding.** "Migrated into the idea that carries the link" has no answer when both entries carry a link to each other (allowed in release 2: links are written on either side, and two reports may each write one). Within one idea, "for each pair, in the order the links appear" creates two Flaws for one pair unless pairs are de-duplicated. Across two active ideas, each migrates the pair, giving two Flaws, both counted by each idea's gate (own plus OQ6).
*   **Recommendation.** De-duplicate by unordered pair (followed forward) within an idea; across ideas, when both carry a link, migrate into the lower-numbered active idea. Add both cases to the migration tests the risk row promises.

### F-11. A refused gated command on an idea not yet migrated names Flaws that are not in the file

*   **Scope:** "Gates", "Ideas not yet migrated" (line 349); "When" (line 354); G§10 ("writes nothing if any step fails").
*   **Finding.** `resolve` or a confirming report on an idea not yet migrated migrates first, then applies the Flaw condition and is refused. A refused command writes nothing, so the refusal says "IDEA-001 has open Flaws: FL-1 (contradiction)", naming an identifier the file does not hold. The agent's next report can cite FL-1 only if the next write migrates before parsing and numbers identically.
*   **Recommendation.** Either write the migration even when the command is refused (as a separate write, under the lock), or word the refusal by the legacy pair with the `idea migrate` hint. State that migration runs before the report is parsed and is deterministic.

### F-12. Closing a risk that fixed a gap reopens the gap

*   **Scope:** "A fix stands" (line 272); "The Flaw types", gap fix (line 245).
*   **Finding.** A gap "a risk nobody named" is fixed by naming RK-4. When RK-4 is later closed ("no longer relevant"), it follows forward to `-`, the fix no longer stands, and the gap Flaw reopens although the risk was considered and dealt with. The same holds for a gap fixed by a question that is later killed as answered elsewhere.
*   **Recommendation.** Count a fix that is a risk closed or happened as standing (the risk was dealt with), or let the person say at closing time whether dependent Flaws reopen. At least state the case in the "Limit" paragraph.

### F-13. A re-added Flaw loses its reviewer and its explanation

*   **Scope:** "Changes to the grammar" items 6 (prune note) and 9 (re-add) (lines 206, 212); brief decision 1.
*   **Finding.** The pruned note keeps `<type> of <targets>: <headline>`. The re-added Flaw is `derived` from the pruned one, with no `reviewed` provenance and no body. The brief requires every Flaw to record its reviewer, and the body is what lets a reader follow the problem (line 235). A re-added question needs only its headline; a re-added Flaw does not stand on it.
*   **Recommendation.** Put the reviewer in the pruned note (`<type> of <targets> (by <reviewer>): <headline>`) and copy it to the re-added Flaw's body ("Raised by <reviewer>; re-added because its fix <E> no longer stands"). Alternatively, do not allow pruning of Flaws whose fix is of kind (a), which are the only ones that can be re-added.

### F-14. The re-add reads its targets from prose

*   **Scope:** item 6 (prune note), item 9 (re-add); G§4 "Citations" ("an identifier ... in History notes is prose: it is not checked").
*   **Finding.** The targets of a pruned Flaw survive only inside a History note, which G§4 defines as prose: invariant 4 does not check them, and a hand edit or a headline containing ": " can make the note unparsable. The re-add still parses and follows them forward.
*   **Recommendation.** Give the pruned-Flaw note an EBNF production in G§9 and an invariant that its identifiers are allocated; state that a headline is taken from after the first ": " following the targets.

### F-15. Following a target forward through a `pruned` question row moves the gate onto the question's answer

*   **Scope:** "Gates", "Following forward" (line 345); "The Flaw entry", targets (line 236); G§3 (risks: "the chain passes through a `pruned` row" counts as gone).
*   **Finding.** Targets may be questions. A Flaw on Q-3 ("ill-posed") follows forward, once Q-3 is pruned, to the entry that answered it, so the Flaw now blocks promoting that insight. G§3 treats a chain through a `pruned` row as gone for risks.
*   **Recommendation.** Use G§3's rule: a target whose chain passes through a `pruned` row is gone, for gates and for `idea check`'s "targets all gone".

### F-16. The two targets of an open contradiction can be merged into one

*   **Scope:** item 6, *merge* (line 208); G§5 merge precondition.
*   **Finding.** Merging I-3 into I-4 when an open contradiction Flaw targets both makes both targets follow forward to I-4. A merge asserts the two say the same; the Flaw asserts they cannot both hold. The Flaw can then close only by taking I-4 down or by rejection.
*   **Recommendation.** Refuse a merge of the two targets of an open contradiction Flaw ("FL-1 records that I-3 and I-4 contradict; reject FL-1 first").

### F-17. A take-down needs a contradiction Flaw; an `error` Flaw on an entry of a resolved idea has no take-down path

*   **Scope:** item 6, take-down precondition (line 209); "Migrating", table row 4 (line 378).
*   **Finding.** An `error` Flaw in IDEA-012 targeting A-2 in resolved IDEA-003 ("A-2 is wrong against the repository") cannot be settled by taking A-2 down, because the precondition asks for a contradiction Flaw. The person must invent a contradiction Flaw to use the release 2 path.
*   **Recommendation.** Accept a take-down when an open Flaw of this idea of type `contradiction` or `error` targets the old entry (and, for a contradiction, the subject).

### F-18. A hostile reviewer cannot check cross-idea targets, yet the line form allows them

*   **Scope:** "The hostile review, step by step", step 5 (line 403); hostile bundle (lines 408–415).
*   **Finding.** The bundle holds only the target idea. The output form allows `I-3 in IDEA-002`, and step 5 says the agent checks each target "from the bundle". A cross-idea target can be neither found by the reviewer nor checked from the bundle.
*   **Recommendation.** Either restrict hostile-review targets to the idea (a cross-idea problem goes in the body), or add to the bundle the entries of other ideas that the idea links to, and have the agent check other targets against those files.

### F-19. An empty, failed or "No flaws." hostile review leaves a staging file with no items

*   **Scope:** "The hostile review, step by step", steps 3–5 (lines 401–403), line 419.
*   **Finding.** The staging file is created before the reviewer runs. The spec does not say what happens when the reviewer returns `No flaws.`, returns nothing usable, or never returns (session ends). Session start would list "IMPORT-016 into IDEA-014, 0 Flaws" indefinitely. Release 2 has a lost-check rule for checks; the hostile reviewer is not a check and has none.
*   **Recommendation.** On `No flaws.`, the agent discards the staging file and tells the person. On unusable output, it tells the person and offers to run again or discard. Session start lists a hostile staging file with no items as "review not finished".

### F-20. Two hostile reviews of one idea at once can merge duplicate Flaws

*   **Scope:** "Reviews do not repeat themselves" (line 83); step 5's de-duplication (line 403); line 421.
*   **Finding.** De-duplication is only against the idea. Two staging files staged before either merges propose the same Flaws, and both merges add them.
*   **Recommendation.** Refuse `stage --hostile` while another hostile staging file targets the same idea, or have the agent re-check each staged Flaw against the idea before merge (Effects could warn "FL-new2 may repeat FL-6"). With F-4's merge rule, duplicates can then be merged.

### F-21. The risk table omits cross-idea blocking (OQ6)

*   **Scope:** OQ6 (line 105); "Risks & Mitigations" (lines 507–518).
*   **Finding.** Under OQ6 any active idea can hold back confirming and resolving in another idea by raising a Flaw on its entries, and only a write to the Flaw's idea can settle it (fix (a) must be in the Flaw's idea). Two teams' ideas can block each other; archiving the Flaw's idea removes the block. The standard asks for failure modes and their mitigations; this one is absent.
*   **Recommendation.** Add a risk row: effect, mitigation (refusal names the other idea and the Flaw; the skill offers to open it; `idea check` information), detection.

### F-22. Alternative B attributes the rejection to Devon without a link

*   **Scope:** "Alternative B" (line 528); feature-spec standard, Alternatives Rule.
*   **Finding.** The standard forbids attributing a rejection to a maintainer without linking the decision. "Devon's direction is one gate and one way to close" has no link.
*   **Recommendation.** Link the brief's "Agreed shape" item 5 (`idea-hostile-review-brief.md`).

### F-23. The reviewer persona's focus and format differ from what the review needs

*   **Scope:** OQ4 (line 103); step 4 (line 402); `.claude/skills/egm/agents/design_critic.md`.
*   **Finding.** The design critic persona, in Mode: REVIEW, audits a document against a target standard for architecture, scalability, cost and missing sections, and reports `Severity / Affected Scope / Finding & Recommendation` in prose. The review needs the five types and the `<type> | <targets> | <headline> | <explanation>` line. Release 2 handled a similar mismatch by extracting lines (I"The reviewer", "Output"); the spec does not say the same applies, and the persona's audit vectors (cost, quotas) will produce `gap` Flaws that are out of scope for many ideas.
*   **Recommendation.** State that the agent extracts only lines in the Flaw form, as release 2 does, and that the standard's "Hostile review" section overrides the persona's output format and audit vectors. Include the out-of-scope `gap` rate in Phase 0's false-Flaw count.

### F-24. Migration's interaction with `archive` and counters is unstated

*   **Scope:** "Migrating", "When" (line 354); G§7.
*   **Finding.** "Any writing command" migrates, and "archived ideas are migrated when restored", which leaves open whether `archive` of an active idea migrates. Nor does the spec say how migration changes the header counters (`updated`, `update_count`, `reports_since_progress`) when it rides on `retitle` or `prune`, which G§7 says change nothing but `updated`.
*   **Recommendation.** State: `archive` migrates (it is a write of an active idea), or not, with the consequence for the other side's legacy-conflict count; migration sets `updated` only.

### F-25. "Migrated" is the presence of a section, so a lost section re-migrates fixed or rejected contradictions

*   **Scope:** Terms "Migrated" (line 54); "The `contradicts` links stay in the file" (line 367).
*   **Finding.** The `contradicts` links stay forever. If `## Flaws` is lost (hand edit adopted, a bad merge in git), the idea counts as not yet migrated and the next write turns every standing pair into a new open contradiction Flaw, including pairs whose Flaw the person rejected.
*   **Recommendation.** Make `idea check` fail a file that has `contradicts` links and Flaw History rows but no `## Flaws` section, or record migration in History ("migrated" row) and key the rule on that.

### F-26. Cross-idea counts are not refreshed when a Flaw targets another idea

*   **Scope:** "Hooks and status" (line 456); I"What the writer keeps" (import line 925: counts of "each idea that the written idea's `contradicts` links point into").
*   **Finding.** `open_flaws` includes other ideas' open Flaws targeting an idea, but the spec does not replace release 2's rule that the writer updates `counts.json` of each idea the written idea's `contradicts` links point into. Without it, the prompt notice of the targeted idea is stale.
*   **Recommendation.** Replace that rule: update `counts.json` of each idea that an open Flaw's targets point into, before and after the write.

### F-27. Staging-file grammar changes are incomplete

*   **Scope:** "Changes to staging files" (lines 384–393); G§13.
*   **Finding.** The spec does not give the staging-file order for `FL` (G§13 lists `R … RK`), the EBNF for the new Effects lines (`flaws-reopened-line`, `conflicts-migrated-line`) and their position in `effects`, the `how` phrases in EBNF, or the G§13 list of allowed `Changes` directives (which must gain `flaw`).
*   **Recommendation.** Add: FL after RK in staging-file order; the two Effects productions and their place in `effects`; `flaw` in G§13's allowed directives.

### F-28. Rejected Flaws are not shown to the full check

*   **Scope:** "Consistency checks and Flaws" (line 439); hostile bundle, "Rejected Flaws" (line 413).
*   **Finding.** The full check is told not to report problems an open or accepted Flaw records. A problem the person rejected as a Flaw lives only in a History row, which the full check is not told about, so it can report the same problem as a finding, which then gates every confirmation until dismissed in each checkout.
*   **Recommendation.** Add the rejected rows to the full bundle (as the hostile bundle does) and tell the full check not to report them.

### F-29. A finding that an entry is unreadable has no Flaw type

*   **Scope:** "Findings kept as Flaws" (line 441); "The Flaw types" (lines 240–246); I"The reviewer" (import line 1095).
*   **Finding.** Release 2 findings include "an entry a reader without the conversation could not follow". None of the five types fits it, so "a Flaw whose type fits the finding" has no answer.
*   **Recommendation.** State that such a finding cannot be kept as a Flaw (it is fixed or dismissed), or map it to `inconsistency` explicitly.

### F-30. Superseding a contradiction's side with a restatement fixes the Flaw for good

*   **Scope:** "Fixing a Flaw" (b) and "A fix stands" (lines 268–272); I"A contradiction recorded by mistake" (import line 833).
*   **Finding.** Release 2 used supersession by a restatement as the way out of a contradiction recorded by mistake. Release 3 has `reject` for that, but supersession still counts as fix (b) and "stands for good", while the restatement carries the same claim, now in contradiction with the other side and unrecorded. Only the next full check would notice.
*   **Recommendation.** Say in the skill that a contradiction recorded by mistake is rejected, not superseded; have `idea check` list, as information, a contradiction Flaw fixed by a target set aside by `supersedes`.

### F-31. Release 2's definition of "consistent" is not restated

*   **Scope:** Overview list of changes (lines 18–23); I"Keeping an idea consistent" (import line 829).
*   **Finding.** Release 2 defines an idea as consistent when every contradiction between two standing entries "is recorded with a `contradicts` link". The spec retires the link but does not restate the definition (recorded by an open or fixed contradiction Flaw, or rejected), which the quick and full standards depend on (see F-2).
*   **Recommendation.** Add the restated definition to "Changes to the grammar" item 5 and to the standard changes.

### F-32. CUJ 16 step 3 omits the full check

*   **Scope:** CUJ 16 step 3 (line 153).
*   **Finding.** Confirming CN-1 needs a full check (release 2's record gates). The step reads as if invalidation, fix and confirmation pass with no check.
*   **Recommendation.** Add "after the full check" as CUJ 14 step 3 does.

### F-33. Fixing a Flaw counts as progress, which any fix can trigger

*   **Scope:** "Decided by the lead" (line 114); item 11 (line 214); G§7.
*   **Finding.** With F-1 unresolved, a fix by any standing entry resets `reports_since_progress`, which release 1 uses to warn about a stalled idea. G§7's definition of `last_progress` also needs rewording.
*   **Recommendation.** Count only fixes of kind (a) by a new entry of the same report, or leave fixes out of progress; reword G§7's `last_progress` row.
