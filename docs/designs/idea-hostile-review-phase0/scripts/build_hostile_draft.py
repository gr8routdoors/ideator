"""Build the second real-document fixture idea for release 3's Phase 0 (hostile reviewer).

Imports `documents/hostile-draft.md` (the first draft of release 3's own design,
`docs/designs/idea-hostile-review.md` at commit 798f612) as an idea **for review**, the
way release 2's import would, but with every decision the draft records staged as an
option (release 3 OQ8): nothing is staged as a conclusion, so nothing is confirmed by
the merge. The import is faithful: problems the EGM stage 5-7 reports found in the draft
are imported as the draft states them. Nothing is linked with `contradicts`.

It runs only the release 2 writer (`plugins/idea/bin/idea`): `stage --new`, `merge`,
then `check`, in a scratch git repository, and copies the merged idea to
`ideas/hostile-draft/IDEA-001.md`, with the placeholder -> identifier map beside it.

Usage: python3 build_hostile_draft.py [<work dir>]
(default work dir: /tmp/claude-0/s/419498874698/scratchpad/fx-hostile)
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent          # docs/designs/idea-hostile-review-phase0
REPO = HERE.parents[2]                                  # the ideator repository
WRITER = REPO / "plugins/idea/bin/idea"
SOURCE = HERE / "documents/hostile-draft.md"
OUT = HERE / "ideas/hostile-draft"
DOC = "hostile-draft.md"                                # the document name in every provenance
TODAY = "2026-12-17"
DEFAULT_WORK = "/tmp/claude-0/s/419498874698/scratchpad/fx-hostile"

TITLE = "Idea release 3: hostile reviews and Flaws"
PROBLEM = ("Design documents are now cheap to produce, and a rushed one carries contradictions, claims "
           "nothing backs, and gaps. Reviewing it today means leaving comments in it, which are not tied "
           "to the reasoning, do not record how they were resolved, and hold back no decision. Release 2 "
           "imports such documents into an idea, but what it lacks is a reviewer's voice: a consistency "
           "check reports problems only as local findings, which are not committed, and contradictions "
           "have their own mechanism, separate from every other kind of problem.")

DECIDED = "The document records this as decided."
REJECTED = "The document records this alternative as rejected"


def imp(passage):
    return f"`imported` · {DOC}, {passage} · {TODAY}"


def must(reason):
    return f"*priority:* must · {TODAY} · {reason}"


def wont(reason):
    return f"*priority:* won't · {TODAY} · {reason}"


ADDR = "*addresses:* IDEA-001"

# Each item: (placeholder, headline, passage, body lines, tail lines).
REQUIREMENTS = [
    # Goals
    ("R-new1", "On request, a fresh reviewer agent reads the whole idea, and the source documents when the person gives them, and proposes Flaws, each with a type, a headline, an explanation and its targets",
     "line 75", ['Goals: "A hostile review of any idea."'], [must("a Goal of the design (line 75)")]),
    ("R-new2", "Proposed Flaws are staged in a staging file against the idea; the person keeps, drops, rejects or accepts each one and approves, and nothing is written into the idea before approval",
     "line 76", ['Goals: "The review is an import." Release 2\'s rule, unchanged.'], [must("a Goal of the design (line 76)")]),
    ("R-new3", "Every Flaw records who raised it, its reviewer, and what it is about, its targets in this idea or another",
     "line 77", [], [must("a Goal of the design (line 77)")]),
    ("R-new4", "Confirming a conclusion is refused while an open Flaw targets it, and resolving is refused while the idea has any open Flaw, gaps with no target included",
     "line 78", ['Goals: "Open Flaws gate." Open questions never block (unchanged).'], [must("a Goal of the design (line 78)")]),
    ("R-new5", "Every Flaw is closed by the person in one of three ways, each with its record: fixed, accepted or rejected",
     "line 79", ["Fixed: the fix is named, and the Flaw reopens if the fix is undone. Accepted: kept in the file with who and why. Rejected: a History row with who and why."],
     [must("a Goal of the design (line 79)")]),
    ("R-new6", "A contradiction is a Flaw with two targets; no report writes contradicts, release 2's open conflicts become contradiction Flaws without losing one, and a recorded contradiction is never passed off as settled at resolve",
     "line 80", ['Goals: "One mechanism for contradictions."'], [must("a Goal of the design (line 80)")]),
    ("R-new7", "The person can keep a consistency-check finding as a Flaw, which is committed and shared, instead of a local finding",
     "line 81", ['Goals: "Findings can become lasting."'], [must("a Goal of the design (line 81)")]),
    ("R-new8", "Every idea file written by releases 1 and 2 is valid in release 3 and is read without change; the first write by release 3 migrates it",
     "line 82", ['Goals: "Release 2 files stay valid."'], [must("a Goal of the design (line 82)")]),
    ("R-new9", "A hostile review does not propose a Flaw the idea already holds, open, accepted or fixed, or one the person rejected",
     "line 83", ['Goals: "Reviews do not repeat themselves."'], [must("a Goal of the design (line 83)")]),
    # Non-Goals
    ("R-new10", "Reviewing a document without an idea is out of scope: a document is imported first",
     "line 87", [], [wont("a Non-Goal of the design (line 87)")]),
    ("R-new11", "Flaws are never fixed automatically: the agent proposes fixes, and every fix, acceptance and rejection is the person's decision",
     "line 88", ['Non-Goals, "Fixing Flaws automatically".'], [must("stated as a rule of the design under Non-Goals (line 88)")]),
    ("R-new12", "A reviewer persona made for ideas is out of scope: release 3 uses EGM's design critic persona with a section of the idea standard, and a persona of the plugin's own is in release 4",
     "line 89", [], [wont("a Non-Goal of the design (line 89)")]),
    ("R-new13", "Gating on what a conclusion depends on is out of scope: a Flaw holds back the entries it targets, not the entries that rest on them",
     "line 93", ['"Proposal for OQ23" in idea-import.md would widen gates to everything a confirmation depends on; if Devon adopts it, Flaws join that rule (OQ7).'],
     [wont("a Non-Goal of the design (line 93)")]),
    ("R-new14", "Undoing a migration is out of scope: once release 3 has written an idea, release 2 cannot read it",
     "line 94", ['"a team upgrades together"'], [wont("a Non-Goal of the design (line 94)")]),
    # Non-Functional Requirements
    ("R-new15", "The cost of a hostile review is measured in Phase 0 on a 300-line and a 1,000-line idea, with and without sources; no target is set before Phase 0",
     "line 548", ["It reports tokens, time and false Flaws per review, and the setting's default follows its result (OQ4)."],
     [must("a Non-Functional Requirement (line 548)")]),
    ("R-new16", "record --session on a 1,000-line idea with 50 Flaws stays under 1 second, and migrating an idea with 10 legacy conflicts stays under 1 second",
     "line 549", ['Non-Functional Requirements, "Performance": the session-start hook stays under 2 seconds with 100 ideas; the prompt notice under 200 ms.'],
     [must("a Non-Functional Requirement (line 549)")]),
    ("R-new17", "Release 2's tests pass except those that assert the open-conflict rule, contradicts being written by a report, and open_conflicts fields, which are listed in Phase 2",
     "line 551", ['Non-Functional Requirements, "Compatibility": a release 2 staging file is read and its Effects rewritten.'],
     [must("a Non-Functional Requirement (line 551)")]),
    ("R-new18", "Release 2 refuses a migrated file, so the team upgrades together, and rolling back means reverting the migrated files in git",
     "line 552", ['Non-Functional Requirements, "Rollout & Rollback": idea migrate --all lets a team migrate in one reviewed commit.'],
     [must("a Non-Functional Requirement (line 552)")]),
    # CUJs
    ("R-new19", "CUJ 13: Priya imports two drafted documents as IDEA-014, asks for a hostile review with them, and approves six Flaws and one rejection",
     "lines 120–133",
     ["The merge opens IDEA-014 with 31 entries. The reviewer returns eleven lines; nine become FL-new1 to FL-new9, including FL-new2 (unsupported, target CN-2) and FL-new5 (gap: the window closes mid-retry).",
      "Priya drops FL-new4 and FL-new8 and rejects FL-new7. The receipt: FL-1 to FL-6 created, FL-7 created and rejected."],
     [must("a Critical User Journey of the design (CUJ 13)")]),
    ("R-new20", "CUJ 14: Priya fixes, accepts and settles the Flaws, then resolves IDEA-014 and prunes the fixed ones",
     "lines 135–141",
     ["Step 1: FL-3, the gap about the window, is fixed by a new R-7. Step 2: FL-1 is fixed by I-9, which is invalidated (move I-9 to D).",
      'Step 3: "Confirm CN-2" is refused: "CN-2 is targeted by an open Flaw: FL-2 (unsupported); fix, accept or reject it first"; FL-2 is accepted and CN-2 confirmed.',
      "Step 4: resolve is refused for FL-4, FL-5, FL-6, then succeeds. Step 5: before resolving, the agent offers to prune; idea prune IDEA-014 FL-1 FL-3."],
     [must("a Critical User Journey of the design (CUJ 14)")]),
    ("R-new21", "CUJ 15: when R-7, the fix of FL-3, is invalidated, the writer reopens FL-3 in the same write",
     "lines 143–147",
     ['"In IDEA-014 (still active), FL-3 was fixed by R-7." FL-3 goes back under Flaws with a reopened note. Had FL-3 been pruned, it would have been re-added once as FL-9.'],
     [must("a Critical User Journey of the design (CUJ 15)")]),
    ("R-new22", "CUJ 16: on the first write after the upgrade, a release 2 open conflict becomes a contradiction Flaw, which then blocks confirming its side",
     "lines 149–153",
     ["Devon invalidates I-3 and fixes FL-1 by it in one report, with the confirmation of CN-1."],
     [must("a Critical User Journey of the design (CUJ 16)")]),
    ("R-new23", "CUJ 17: a quick-check finding is kept as a contradiction Flaw, and stops blocking unrelated confirmations",
     "lines 155–158",
     ['"F-3 no longer blocks confirming CN-2, which has nothing to do with O-5 or I-1." FL-4 still blocks promoting O-5 or I-1, and resolving, and is committed.'],
     [must("a Critical User Journey of the design (CUJ 17)")]),
]

ASSUMPTIONS = [
    ("A-new1", "The design follows the lead's recommended answer to each open question until Devon decides",
     "line 98", ["Seven questions are open; OQ1 to OQ6 need Devon, and OQ7 records how release 3 meets import OQ23."], []),
    ("A-new2", "A team upgrades the plugin together, so release 2 never has to read a file release 3 wrote",
     "line 94", ["Stated under Non-Goals and in the Risks and the Rollout and Rollback requirement."], []),
    ("A-new3", "EGM's design critic, described as a hostile critic of designs, fits the purpose of a hostile review",
     "line 103", [], []),
]

QUESTIONS = [
    ("Q-new1", "Does an open contradiction block every confirmation in the idea, or only the confirmation of its targets?", "line 100", ["Open question OQ1."], []),
    ("Q-new2", "Can a contradiction be accepted?", "line 101", ["Open question OQ2."], []),
    ("Q-new3", "Can the person reject a proposed Flaw before the merge, so that it is recorded?", "line 102", ["Open question OQ3."], []),
    ("Q-new4", "Which reviewer runs a hostile review, and on which model?", "line 103", ["Open question OQ4."], []),
    ("Q-new5", "When are release 2's open conflicts turned into Flaws?", "line 104", ["Open question OQ5."], []),
    ("Q-new6", "Does an open Flaw in one idea block confirming or resolving in another idea whose entry it targets?", "line 105", ["Open question OQ6."], []),
    ("Q-new7", "How does a Flaw meet import OQ23's proposal, which awaits Devon?", "line 106", ["Open question OQ7."], []),
]

OPTIONS = [
    # Open questions: the recommendation and the alternatives of each.
    ("O-new1", "An open contradiction blocks only the confirmation of its targets, and any open Flaw blocks resolving",
     "line 100",
     ["The recommended answer to OQ1. It narrows import OQ7. \"The guarantee that matters is kept\": neither side can become a conclusion and the idea cannot be resolved. \"A conclusion unrelated to the contradiction can be confirmed.\""],
     ["*addresses:* Q-new1", "*rests on:* A-new1"]),
    ("O-new2", "Keep the strict rule for contradictions only, so that this type alone blocks every confirmation in the idea",
     "line 100", ["The alternative to OQ1's recommendation: it keeps import OQ7 exactly but makes one type behave differently from the other four."],
     ["*addresses:* Q-new1"]),
    ("O-new3", "A contradiction cannot be accepted: it is closed only by a fix, one side taken down, or by rejection",
     "line 101", ["The recommended answer to OQ2. Accepting would let an idea be resolved with two standing entries that cannot both hold, which release 2 forbids."],
     ["*addresses:* Q-new2", "*rests on:* A-new1"]),
    ("O-new4", "A contradiction is accepted like any other type, and recorded in the Resolution line",
     "line 101", ["The alternative to OQ2's recommendation."], ["*addresses:* Q-new2"]),
    ("O-new5", "The person can reject or accept a proposed Flaw at staging, as a staged change that the merge writes, a rejection as a rejected History row with the reason",
     "line 102", ["The recommended answer to OQ3. Dropping an item leaves no trace, so the next hostile review may propose the same Flaw again; the next review reads a rejection and does not raise it again."],
     ["*addresses:* Q-new3", "*rests on:* A-new1"]),
    ("O-new6", "Keep or drop only at staging, as for other imports; a rejected Flaw is merged and rejected afterwards, or proposed again",
     "line 102", ["The alternative to OQ3's recommendation."], ["*addresses:* Q-new3"]),
    ("O-new7", "EGM's design critic persona runs the review, on the session's model, with a hostile_model setting that takes inherit, opus, sonnet or haiku",
     "line 103", ["The recommended answer to OQ4. A hostile review reads a whole idea and its sources and needs deep reasoning; it runs on request. Phase 0 tests the persona and the model before the build."],
     ["*addresses:* Q-new4", "*rests on:* A-new3"]),
    ("O-new8", "Use release 2's choices for checks: EGM's comprehension persona, or sonnet by default",
     "line 103", ["The alternatives to OQ4's recommendation (the comprehension persona is not hostile)."], ["*addresses:* Q-new4"]),
    ("O-new9", "The writer migrates an idea's open conflicts the first time release 3 writes it, and on request with idea migrate",
     "line 104", ["The recommended answer to OQ5. Every gated command is a write, so the gate always sees migrated Flaws; idea migrate --all lets a team migrate every idea in one commit."],
     ["*addresses:* Q-new5", "*rests on:* A-new1"]),
    ("O-new10", "Migrate only on request, with gated commands refused until the idea is migrated",
     "line 104", ["An alternative to OQ5's recommendation."], ["*addresses:* Q-new5"]),
    ("O-new11", "Migrate only automatically, with no command to migrate on request",
     "line 104", ["An alternative to OQ5's recommendation."], ["*addresses:* Q-new5"]),
    ("O-new12", "An open Flaw in one idea blocks confirming and resolving in another active idea whose entry it targets",
     "line 105", ["The recommended answer to OQ6. Release 2's cross-idea conflicts blocked each active side's idea, and a contradiction Flaw lives in one idea only. The writer already reads other ideas for links into an idea."],
     ["*addresses:* Q-new6", "*rests on:* A-new1"]),
    ("O-new13", "A Flaw gates only its own idea, and cross-idea Flaws are shown, not enforced",
     "line 105", ["The alternative to OQ6's recommendation."], ["*addresses:* Q-new6"]),
    ("O-new14", "Flaws meet import OQ23 independently: a Flaw holds back exactly its targets, followed forward, and a finding kept as a Flaw gates only its targets",
     "line 106", ["The recommended answer to OQ7. If Devon adopts the proposal, an open Flaw targeting an entry in the closure joins it. \"Release 3 also eases OQ23's problem without adopting it\"."],
     ["*addresses:* Q-new7", "*rests on:* A-new1"]),
    # Decided by the lead while drafting.
    ("O-new15", "A Flaw's type is written in its heading before the headline and does not change; a mistyped Flaw is rejected, or superseded by a restated one",
     "line 111", ["Decided by the lead while drafting (reversible)."], [ADDR]),
    ("O-new16", "A Flaw's provenance is always the new reviewed kind naming the reviewer, except a re-added Flaw, which is derived from the pruned one",
     "line 112", ["Decided by the lead while drafting (reversible). The reviewer is free text: a person, EGM design critic, consistency check, import, agent, or release 2 contradicts link."], [ADDR]),
    ("O-new17", "Flaws are left out of quick checks, and the full check does not report on them",
     "line 113", ["Decided by the lead while drafting (reversible)."], [ADDR]),
    ("O-new18", "Fixing a Flaw counts as progress in the header, like answering a question",
     "line 114", ["Decided by the lead while drafting (reversible); grammar item 11."], [ADDR]),
    # Overview.
    ("O-new19", "The grammar gains the Flaw kind, reviewed provenance, a targets link, a Flaws section with a Fixed subsection, and directives that fix, accept, reopen and reject a Flaw",
     "line 20", ['"Fixed Flaws can be pruned, like answered questions, and come back once if their fix is undone. Rejected Flaws leave the file as History rows." ' + DECIDED], [ADDR]),
    ("O-new20", "The confirm and resolve gates change to Flaws, and release 2's record gates, open findings, uncovered changes and a full check, are unchanged",
     "line 22", [DECIDED], [ADDR]),
    # Changes to the grammar and the Flaw entry.
    ("O-new21", "A targets link names the entries a Flaw is about, standing entries of any kind but FL, in this idea or another active or resolved idea; a contradiction has exactly two",
     "lines 198, 236", ["Other types may have no targets link, or gain targets later by link. A target that later stops standing stays cited and followed forward. " + DECIDED], [ADDR]),
    ("O-new22", "contradicts is retired: no report writes it, it has no effect in a migrated idea, and each of release 2's other uses of it is replaced by contradiction Flaws",
     "lines 200, 371–382", ["The replaced uses include contradicted-answer, the take-down precondition, import matching and the open_conflicts counts. " + DECIDED], [ADDR]),
    ("O-new23", "fix: flaw FL-n fixed by E moves an open or accepted Flaw into Fixed with a fixed by link to E, with no History row and not as a movement",
     "line 203", ["G§5, a new row. " + DECIDED], [ADDR]),
    ("O-new24", "flaw FL-n accepted, with a person and a reason, keeps the Flaw under Flaws with a state note, blocking nothing; flaw FL-n open takes the acceptance back",
     "lines 204, 278", ["Resolving lists accepted Flaws in a Resolution line, flaws accepted. " + DECIDED], [ADDR, "*rests on:* O-new3"]),
    ("O-new25", "flaw FL-n rejected, with a person and a reason, removes the Flaw into a rejected History row whose note keeps the type and headline",
     "lines 205, 279", ['The note is "<person>: <reason> (was: "<type>: <headline>")". Its identifier stays allocated. ' + DECIDED], [ADDR]),
    ("O-new26", "Prune extends to fixed Flaws, and a pruned Flaw whose fix stops standing is re-added once as a new Flaw derived from it",
     "lines 206, 212", ['"A contradiction re-added with fewer than two standing targets is not re-added: it cannot be a contradiction any more (a fix of a contradiction never stops standing in any case)". ' + DECIDED], [ADDR]),
    ("O-new27", "merge applies to two standing Flaws of the same type, appending the removed one's targets, and supersedes may set a Flaw aside with a restated Flaw, for example to correct its type",
     "line 208", ["Two contradictions merge only when their targets are the same pair. kills cannot target a Flaw. " + DECIDED], [ADDR]),
    ("O-new28", "On every report the writer reopens each fixed Flaw whose fix no longer stands, each time, keeping its fixed by line as a record",
     "line 211", ["Item 8: it goes back under Flaws with a reopened note naming the fix followed forward. " + DECIDED], [ADDR]),
    ("O-new29", "The writer accepts a fix E when, once the report is applied, E followed forward is a standing entry of this idea that is not a Flaw, or one of the Flaw's targets that no longer stands",
     "lines 265–270", ["Kind (a) is the entry recorded to settle it; kind (b), what the Flaw was about is gone. \"For a contradiction, E must be (b)\". " + DECIDED], [ADDR]),
    ("O-new30", "A fix of kind (a) stands while its entry, followed forward, stands, or stands through supersession as an answer does; a fix of kind (b) stands for good",
     "line 272", ['"and its superseder\'s fix stands". A fix of kind (a) can be undone: its entry is invalidated, killed or set aside by kills. ' + DECIDED], [ADDR]),
    ("O-new31", "A fix that demotes the targeted entry stands even if the entry is promoted again later, and the hostile review and the full check are what notice it",
     "line 274", ['"Limit." A Flaw fixed by demotion is closed, so it does not block the re-promotion, but a new Flaw can. ' + DECIDED], [ADDR, "*mitigates:* RK-new5"]),
    ("O-new32", "Invariant 14: a Flaw is under Fixed exactly when its last fixed by or reopened line is a fixed by and its fix stands, and its latest state note is not accepted there",
     "line 333", ["Its latest state note is also never accepted while it is a contradiction. " + DECIDED], [ADDR]),
    # Gates.
    ("O-new33", "The Flaw condition replaces the open-conflict condition and is checked on the result of the command, so a report may fix a Flaw and confirm in one write",
     "lines 337–343", ["Confirming is refused while an open Flaw of this idea or another active idea targets the conclusion; resolve while the idea has an open Flaw. " + DECIDED], [ADDR, "*rests on:* O-new1, O-new12"]),
    ("O-new34", "A Flaw targets a conclusion when one of its targets, followed forward through History, is that conclusion",
     "line 345", ['"a Flaw raised on I-3 blocks the move that promotes I-3 to CN-4". ' + DECIDED], [ADDR]),
    ("O-new35", "A legacy conflict in another idea not yet migrated counts as an open contradiction Flaw on both sides, so the other side's gate holds until that idea is migrated",
     "line 349", ["Every gated command writes the idea, and the write migrates it first. status counts legacy conflicts in open_flaws. " + DECIDED], [ADDR, "*rests on:* O-new9"]),
    ("O-new36", "Refusals name each open Flaw and its type and say: fix, accept or reject it first",
     "line 350", ['"IDEA-001 cannot confirm CN-4: it is targeted by an open Flaw: FL-2 (unsupported); fix, accept or reject it first", or with several, "by open Flaws: FL-1 (contradiction), FL-2 (unsupported)". ' + DECIDED], [ADDR]),
    # Migration.
    ("O-new37", "The first time release 3 writes an active idea it migrates it in the same write, adding the Flaws section and turning each legacy conflict into an open contradiction Flaw",
     "lines 354, 358–367", ['The Flaw is reviewed by "release 2 contradicts link"; the contradicts links stay in the file with no further effect. Archived ideas are migrated when restored. ' + DECIDED], [ADDR, "*rests on:* O-new9"]),
    ("O-new38", "A pair across two ideas is migrated into the idea that carries the link if it is active, otherwise into the active side, so each pair becomes exactly one Flaw",
     "line 356", ["Until then the pair counts against the other side as a legacy conflict elsewhere. " + DECIDED], [ADDR, "*mitigates:* RK-new3"]),
    # Staging files.
    ("O-new39", "A staging file's Changes may hold flaw directives: accepted or rejected on a staged Flaw, and any of the four on a Flaw of the target",
     "line 387", ["The merge writes the approver's name into a staged accepted and rejected. " + DECIDED], [ADDR, "*rests on:* O-new5"]),
    # The hostile review, step by step.
    ("O-new40", "Sources are optional: the agent passes documents with --source if the person gives them or the idea was imported in this session, and without them the reviewer reads only the idea",
     "line 400", ["Step 2. The source copies and the hostile bundle are deleted on merge or discard (Data). " + DECIDED], [ADDR]),
    ("O-new41", "idea stage --hostile creates a staging file with no items and builds the hostile bundle, and a plain general-purpose subagent runs the reviewer in the background with nothing from the conversation",
     "lines 401–402", ["Steps 3 and 4. The reviewer runs on the model hostile_model names. " + DECIDED], [ADDR, "*rests on:* O-new7"]),
    ("O-new42", "The agent turns only lines of the form type, targets, headline, explanation into staged Flaws, checking each target from the bundle, and leaves out a line that repeats a recorded or rejected Flaw",
     "line 403",
     ["Targets are identifiers of the idea, I-3 in IDEA-002 for another idea, or a dash. A line that fails is left out with the reason; a repeat is left out as \"already recorded\". " + DECIDED],
     [ADDR, "*mitigates:* RK-new1"]),
    ("O-new43", "The hostile bundle holds the instruction line, the whole target idea, the sources, and the idea's rejected Flaws",
     "lines 408–415", ["Sources under 400 lines are whole in a fence; above that, the path. Open, accepted and fixed Flaws are in the idea itself; the standard tells the reviewer not to repeat them. " + DECIDED], [ADDR]),
    ("O-new44", "A copy of EGM's design critic persona is kept with the reviewer files; without it the review uses a built-in hostile-brief.md and the reviewer is named hostile review brief",
     "lines 417, 480", ["The session-start hook finds the persona beside the comprehension persona and passes --critic. " + DECIDED], [ADDR, "*rests on:* O-new7"]),
    # The import matching table.
    ("O-new45", "When a source conflicts with an entry, the import stages the new entry and a contradiction Flaw, reviewer import, targeting it and the entry",
     "line 431", ["Release 2's matching table changes in this row. " + DECIDED], [ADDR]),
    ("O-new46", "When a source conflicts with an answer or a conclusion, the import also stages the move that settles it, with a change flaw FL-new1 fixed by the entry",
     "line 432", ["If the person drops the move, the agent drops the fix too, and the Flaw stays open. " + DECIDED], [ADDR, "*rests on:* O-new45"]),
    ("O-new47", "A new imported conclusion is staged as an option instead when the merged idea would hold an open Flaw targeting it",
     "line 434", ["It could not be confirmed. " + DECIDED], [ADDR]),
    # Consistency checks and Flaws.
    ("O-new48", "Flaws are not a change for quick checks: they are left out of the comparison and of quick bundles, and a staging file holding only Flaws is covered without a check",
     "lines 419, 438", ["A change that only touches Flaws prepares no check. " + DECIDED], [ADDR, "*rests on:* O-new17"]),
    ("O-new49", "The full check reads Flaws but does not report on them, nor on a problem an open or accepted Flaw already records",
     "line 439", ["\"This keeps a hostile review's Flaws from coming back as findings at every gate.\" " + DECIDED], [ADDR, "*rests on:* O-new17"]),
    ("O-new50", "A finding the person keeps as a Flaw is recorded with reviewer consistency check and resolved, and then gates only its targets' confirmation and the idea's resolving",
     "line 441", ['"The finding stops gating every confirmation." ' + DECIDED], [ADDR, "*rests on:* O-new14"]),
    ("O-new51", "The quick consistency check's standard is unchanged, since Flaws never reach its bundle",
     "line 478", [DECIDED], [ADDR, "*rests on:* O-new48"]),
    ("O-new52", "idea check warns of a fixed Flaw whose fix, in another idea, no longer stands, as a guard only",
     "line 450", ['"cannot happen for a fix of kind (b), and a fix of kind (a) is in this idea, so this is a guard only". It also warns of a standing conclusion targeted by an open Flaw. ' + DECIDED], [ADDR]),
    # The skill.
    ("O-new53", "The skill proposes the change that settles a Flaw with the fix in the same reconciling report, and never fixes, accepts or rejects without the person",
     "lines 486–488", ["Each fix is the person's decision; acceptances and rejections carry the person's reason in their words. " + DECIDED], [ADDR]),
    # Alternatives Considered.
    ("O-new54", "Flaws as findings kept in the check record, shared by committing findings.json",
     "line 524", [REJECTED + ": findings are per checkout by decision, and cannot link to entries the way the grammar does."], [ADDR]),
    ("O-new55", "Keep contradicts beside Flaws, and add Flaws for the other four types",
     "line 528", [REJECTED + ": \"Devon's direction is one gate and one way to close.\""], [ADDR]),
    ("O-new56", "Record a reviewer's problem as a risk with a new state instead of a new kind",
     "line 532", [REJECTED + ": a risk is something that could go wrong in the world; a Flaw is something wrong in the idea."], [ADDR]),
    ("O-new57", "Keep the review in the source document's own comments and import the result",
     "line 536", [REJECTED + ": \"this is the problem the release solves.\""], [ADDR]),
    ("O-new58", "Record a Flaw's type as a note instead of in the heading",
     "line 540", [REJECTED + ": a type does not change over a Flaw's life, so a dated note misleads."], [ADDR]),
    ("O-new59", "Keep Flaws in their own file beside the idea",
     "line 544", [REJECTED + ": the re-entry test needs one file."], [ADDR]),
    # Detailed Implementation Plan.
    ("O-new60", "Phase 0 tests the reviewer on two synthetic rushed documents with fifteen planted problems each, and passes a model at 80% caught, three false Flaws per run and 90% right targets",
     "lines 589–593", ["The planted problems are recorded in a key file. The default hostile_model is the cheapest model that passes. " + DECIDED], [ADDR, "*mitigates:* RK-new1"]),
    ("O-new61", "Phase 1 step 3 moves the open_conflicts callers to open_flaws",
     "line 614", ["In apply.py, review.py, staging.py, status.py and store.py. " + DECIDED], [ADDR]),
    ("O-new62", "Phase 1's exit test is the whole suite passing, with release 2's tests that assert contradicts written by a report changed as listed in step 6",
     "line 627", [DECIDED], [ADDR]),
    ("O-new63", "Phase 2 step 6 rewrites each release 2 test that writes a contradicts link through a report to write a contradiction Flaw",
     "line 641", [DECIDED], [ADDR]),
]

INSIGHTS = [
    ("I-new1", "A design written fast carries contradictions and inconsistencies, claims nothing backs, and gaps",
     "lines 59–63", ['"Section 3 says retries are capped at three; section 7\'s sequence diagram shows five."'], []),
    ("I-new2", "A comment sits beside a paragraph, and nothing records which claims it undermines or what depends on them",
     "line 67", [], []),
    ("I-new3", "A comment is marked done whether the text was fixed, the reviewer was overruled, or the comment was ignored, and the reason is lost",
     "line 68", [], []),
    ("I-new4", "A document whose central claim has an open comment against it is approved anyway",
     "line 69", ['"Nothing holds back a decision with an open problem."'], []),
    ("I-new5", "In release 2, an open conflict blocks every confirmation in the idea and its resolving, and is settled when one side stops standing",
     "line 39", ["A pair of standing entries joined by a contradicts link is an open conflict. A conflict with an entry of a resolved idea is settled by a take-down."], []),
    ("I-new6", "Release 2's consistency-check findings are kept per checkout, and every open finding gates confirming, merging a confirmation and resolving",
     "line 38", [], []),
    ("I-new7", "Devon reaffirmed import OQ7's strict rule after release 2's stage 8 review",
     "line 100", ['"I do not want people to try to pass off ideas that have contradictions in them"'], []),
    ("I-new8", "Confirming a conclusion is a confirm directive, a move to CN, or adding a conclusion; archiving an idea is not gated",
     "line 36", [], []),
    ("I-new9", "A release 2 import stages proposed entries in a staging file against a target idea, and the merge writes the approved items in one write",
     "line 37", [], []),
]

RISKS = [
    ("RK-new1", "The reviewer raises many weak Flaws, and the person spends the review dropping noise",
     "line 511", ["Mitigation in the source: the standard excludes style and asks for specifics; dropping is one reply; Phase 0 measures false Flaws with a decision rule."],
     ["*threatens:* R-new1"]),
    ("RK-new2", "Narrowing the open-conflict rule lets a conclusion be confirmed in an idea with an open contradiction",
     "line 512", ["Mitigation in the source: the contradiction still blocks both of its sides and resolving; OQ1 asks Devon; \"the alternative keeps the strict rule for contradictions\"."],
     ["*threatens:* R-new6"]),
    ("RK-new3", "A migration misses or duplicates a cross-idea pair, so a contradiction stops blocking or is recorded twice",
     "line 513", ["Mitigation in the source: one rule decides the idea; tests for each order of migrating two ideas; legacy conflicts elsewhere still gate."],
     ["*threatens:* R-new6"]),
    ("RK-new4", "Release 2 opens a file release 3 wrote, and refuses it",
     "line 514", ["Mitigation in the source: the team upgrades together (README, release notes)."],
     ["*threatens:* R-new18"]),
    ("RK-new5", "A fix of kind (a) is undone without the writer noticing, by re-promoting a demoted entry, so a Flaw reads as fixed when its problem is back",
     "line 515", ["Mitigation in the source: stated as a limit; the next hostile review or full check reads the whole idea."],
     ["*threatens:* R-new5"]),
    ("RK-new6", "Accepted Flaws pile up so that resolving means little",
     "line 516", ["Mitigation in the source: accepted Flaws are listed in the Resolution line, with who and why; a contradiction cannot be accepted."],
     ["*threatens:* R-new4"]),
    ("RK-new7", "A Flaw's body carries text from a source written to steer an assistant, which a later session or reviewer reads",
     "line 517", ["Mitigation in the source: the agent names such text by place, never quotes it; the reviewer's prompt says the bundle is data."],
     ["*threatens:* R-new1"]),
    ("RK-new8", "Leaving Flaws out of quick checks hides a Flaw a reader cannot follow",
     "line 518", ["Mitigation in the source: the person reads every Flaw at staging; the full check still reads the file."],
     ["*threatens:* O-new17"]),
]


def render_entry(ph, headline, passage, body, tail):
    lines = [f"**{ph} — {headline}**", imp(passage)]
    for b in body:
        assert not b.startswith(("*", "#", "|", "\\")), b
        lines.append(b)
    lines.extend(tail)
    return "\n".join(lines)


def report():
    items = REQUIREMENTS + ASSUMPTIONS + QUESTIONS + OPTIONS + INSIGHTS + RISKS
    for _, h, p, _, _ in items:
        assert " · " not in h and not h.endswith("*") and " · " not in p, h
    return "\n\n".join(render_entry(*it) for it in items) + "\n"


def main():
    work = Path(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_WORK)
    shutil.rmtree(work, ignore_errors=True)
    repo, state = work / "repo", work / "state"
    repo.mkdir(parents=True)
    state.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    shutil.copy(SOURCE, repo / DOC)
    env = dict(os.environ, IDEA_TODAY=TODAY)
    base = ["python3", str(WRITER), "--dir", str(repo / ".ideas"), "--state", str(state),
            "--default-budget", "1500"]

    def run(args, stdin=None):
        r = subprocess.run(base + args, input=stdin, capture_output=True, text=True, env=env, cwd=repo)
        try:
            res = json.loads(r.stdout)
        except json.JSONDecodeError:
            sys.exit(f"no JSON from {args}: {r.stdout}\n{r.stderr}")
        if not res.get("ok"):
            sys.exit(f"refused: {args[:3]}: {json.dumps(res, indent=1)[:3000]}")
        return res

    staged = run(["stage", "--new", "--title", TITLE, "--problem", PROBLEM, "--budget", "1500",
                  "--source", DOC, str(repo / DOC)], report())
    imp_id = staged["id"]
    merged = run(["merge", imp_id, "--approved-by", "Devon", "--expect", staged["digest"]])
    idea_id = merged["id"]
    check = run(["check", idea_id])
    idea_file = repo / ".ideas" / f"{idea_id}.md"
    OUT.mkdir(parents=True, exist_ok=True)
    shutil.copy(idea_file, OUT / f"{idea_id}.md")
    created = merged.get("created")
    (OUT / f"{idea_id}.assigned.json").write_text(json.dumps(created, indent=1) + "\n")
    n_lines = sum(1 for _ in open(OUT / f"{idea_id}.md", encoding="utf-8"))
    print(json.dumps({"staging": imp_id, "idea": idea_id, "lines": n_lines,
                      "entries": len(REQUIREMENTS + ASSUMPTIONS + QUESTIONS + OPTIONS + INSIGHTS + RISKS),
                      "check": {k: check.get(k) for k in ("failures", "warnings", "information") if k in check}},
                     indent=1))


if __name__ == "__main__":
    main()
