"""Build the real-document fixture idea for release 3's Phase 0 (hostile reviewer).

Imports `documents/import-draft.md` (the first draft of release 2's design, commit
e053540) as an idea **for review**, the way release 2's import would, but with every
decision the draft records staged as an option (release 3 OQ8): nothing is staged as a
conclusion, so nothing is confirmed by the merge. The import is faithful: problems the
EGM round 1 reports found in the draft are imported as the draft states them.

It runs only the release 2 writer (`plugins/idea/bin/idea`): `stage --new`, `merge`,
then `check`, in a scratch git repository, and copies the merged idea to
`ideas/import-draft/IDEA-001.md`, with the placeholder → identifier map beside it.

Usage: python3 build_import_draft.py [<work dir>]
(default work dir: /tmp/claude-0/s/419498874698/scratchpad/fx-import)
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
SOURCE = HERE / "documents/import-draft.md"
OUT = HERE / "ideas/import-draft"
DOC = "import-draft.md"                                 # the document name in every provenance
TODAY = "2026-12-17"

TITLE = "Idea release 2: importing sources into ideas"
PROBLEM = ("The material an idea is made of usually exists before the idea does: a meeting, a "
           "solutioning session's wiki page, a design discussion in a chat thread. In release 0.1 "
           "the only way to get that reasoning into an idea is for the person to restate it in a "
           "session, one claim at a time, or for the agent to record claims one by one with "
           "imported provenance and no help with the rest.")

DECIDED = "The document records this as decided."
REJECTED = "The document records this alternative as rejected"


def imp(passage):
    return f"`imported` · {DOC}, {passage} · {TODAY}"


def must(reason):
    return f"*priority:* must · {TODAY} · {reason}"


def wont(reason):
    return f"*priority:* won't · {TODAY} · {reason}"


# Each item: (placeholder, headline, passage, body lines, tail lines).
REQUIREMENTS = [
    ("R-new1", "An agent can start a new idea from a source: it proposes the title, problem and entries, and opens the idea once the person approves",
     "line 44", ['Goals: "Given a source the agent can read, the agent proposes an idea (title, problem and entries) and opens it once the person approves."'],
     [must("a Goal of the design (Goals, line 44)")]),
    ("R-new2", "An agent can bring a source into an existing idea, proposing for each relevant claim a new entry, an also-in note, a supporting, narrowing or contradicting entry, or a move the person decides on",
     "lines 45–49", ['Goals: "The agent matches the source against the idea\'s standing entries and proposes, for each relevant claim in the source, one of these".'],
     [must("a Goal of the design (Goals, lines 45–49)")]),
    ("R-new3", "When a source contradicts an entry that answers a question, the agent proposes the move that takes the answer down, and the writer reopens the question when the person approves it",
     "line 50", ['Goals: "Answers the source undercuts are reopened, with the person\'s agreement."'],
     [must("a Goal of the design (Goals, line 50)")]),
    ("R-new4", "Every imported entry and every also-in note names the document and a passage precise enough for a reader to find the words in the source",
     "line 51", ['Goals: "Every imported entry carries its source."'],
     [must("a Goal of the design (Goals, line 51)")]),
    ("R-new5", "The person approves every import before it is written: the writer applies an import only with the token of a preview of exactly that report against exactly that state of the idea",
     "line 52", ['Goals: "If the idea changes between preview and apply, the import is refused and previewed again."'],
     [must("a Goal of the design (Goals, line 52)")]),
    ("R-new6", "The preview shows what an import does, and writes the would-be file and a diff where the person can open them",
     "line 53", ["Goals: the preview names every new entry with the number it will get, every note and link on existing entries, every move, every question it would reopen or re-add, every warning, and the size against the budget."],
     [must("a Goal of the design (Goals, line 53)")]),
    ("R-new7", "The review lists what the agent left out of the source and why, so the person can bring an item back",
     "line 54", ['Goals: "Noise stays out, visibly."'],
     [must("a Goal of the design (Goals, line 54)")]),
    ("R-new8", "The plugin reads no source itself and assumes no storage: a source is whatever the agent can read in the session",
     "line 55", ['Goals: "Storage-agnostic."'],
     [must("a Goal of the design (Goals, line 55)")]),
    ("R-new9", "Every release 0.1 command, report and file stays valid, and idea files written by release 0.1 need no change",
     "line 56", ['Goals: "Release 0.1 keeps working."'],
     [must("a Goal of the design (Goals, line 56)")]),
    ("R-new10", "Fetching sources is out of scope: the plugin has no connectors",
     "line 60", ["Reaching a wiki or a chat system is the agent's job, with the tools the person has given it."],
     [wont("a Non-Goal of the design (line 60)")]),
    ("R-new11", "Watching a source and importing it again when it changes is out of scope",
     "line 61", ['"A second import of a changed source is an ordinary import into an existing idea."'],
     [wont("a Non-Goal of the design (line 61)")]),
    ("R-new12", "Audio and video sources are out of scope: a source reaches the agent as text",
     "line 62", [], [wont("a Non-Goal of the design (line 62)")]),
    ("R-new13", "Importing other idea files or ADRs as structure is out of scope",
     "line 63", ["An ADR or another idea can be read as a source like any document; its structure is not mapped onto entries."],
     [wont("a Non-Goal of the design (line 63)")]),
    ("R-new14", "An import never confirms a conclusion, sets a priority or accepts a risk on its own",
     "line 64", ['Non-Goals, "Deciding for the person": if the person makes one of those decisions during the review, the import records it as theirs, as in release 0.1.'],
     [must("stated as a rule of the design under Non-Goals (line 64)")]),
    ("R-new15", "Splitting one source across several ideas in one step is out of scope",
     "line 65", ["If a source covers several problems, the person imports it once per idea."],
     [wont("a Non-Goal of the design (line 65)")]),
    ("R-new16", "An EGM reviewer made for idea files is out of scope for release 2",
     "line 66", ['"release 2 is about importing only, and the roadmap moves the item to release 3."'],
     [wont("a Non-Goal of the design (line 66)")]),
    ("R-new17", "Every release 0.1 test passes unchanged, except those that assert the old rule that an imported entry is an insight or an assumption",
     "line 355", ['Non-Functional Requirements, "Release 0.1 compatibility": those tests change with Q1.'],
     [must("a Non-Functional Requirement (line 355)")]),
    ("R-new18", "preview on an idea of 1,000 lines with a 50-entry report finishes in under 1 second",
     "line 356", ['Non-Functional Requirements, "Preview cost".'],
     [must("a Non-Functional Requirement (line 356)")]),
    ("R-new19", "No source content is kept outside the idea: the writer stores only the report's entries, and preview files hold the would-be idea, not the source",
     "line 357", ['Non-Functional Requirements, "No source content outside the idea."'],
     [must("a Non-Functional Requirement (line 357)")]),
    ("R-new20", "The plugin runs on Python 3.9 or later, with the standard library only",
     "line 358", [], [must("a Non-Functional Requirement (line 358)")]),
    ("R-new21", "CUJ 6: an agent turns a meeting transcript into a new idea, and the person's changes and confirmation are applied with open and the preview's token",
     "lines 79–95",
     ["The draft has three requirements, two options, four open questions, a risk and an insight for the meeting's decision.",
      "Devon says the second preference is really a must, drops one question and confirms the meeting's decision as a conclusion. The agent revises the report: the requirement gets a `priority` note, the question is left out, and the decision is promoted to a conclusion with `confirm`.",
      "Devon approves, and `idea open … --expect <token>` writes IDEA-004 in one write. The conclusion carries `confirmed by: Devon`."],
     [must("a Critical User Journey of the design (CUJ 6)")]),
    ("R-new22", "CUJ 7: an agent brings a wiki page into an existing idea, and a move the person declines leaves the contradiction visible in idea check",
     "lines 97–115",
     ["The reconciling report has an `also in` note on R-1, an insight answering Q-2 with `supports` to A-1, an insight that contradicts CN-1, a proposed move CN-1 → O that would reopen Q-1, and two new options.",
      "Devon keeps the contradiction but declines the move. Q-1 stays resolved, and `idea check` shows the contradiction as information (G§4), \"so it stays visible until someone settles it\"."],
     [must("a Critical User Journey of the design (CUJ 7)")]),
    ("R-new23", "CUJ 8: when the idea changed after the preview, the writer refuses the approved import, and the agent previews again and asks again",
     "lines 117–121",
     ['The writer refuses: "IDEA-001 has changed since the preview; preview the report again". The agent tells Devon what differs from the version he approved. Nothing was written in between.'],
     [must("a Critical User Journey of the design (CUJ 8)")]),
    ("R-new24", "CUJ 9: when the agent cannot open a named source, it says so and asks for the text or a file, and the plugin attempts no fetch",
     "lines 123–127",
     ["With pasted text, the provenance's document names the page as Devon described it, and the passages are section headings."],
     [must("a Critical User Journey of the design (CUJ 9)")]),
]

ASSUMPTIONS = [
    ("A-new1", "The design assumes the recommended answer to each of its open questions Q1 to Q4",
     "line 70", ['"These need Devon. The design below assumes the recommended answer to each."'], []),
    ("A-new2", "The person's review can take the place of the bottom-rung rule as the guard against imported entries claiming kinds they have not earned",
     "line 72", ["Q1's recommendation rests on it."], []),
]

QUESTIONS = [
    ("Q-new1", "Which kinds may an import create?", "line 72", ["Open question Q1 of the design."], []),
    ("Q-new2", "Should there be a note recording that another source says the same as an entry?", "line 73",
     ["Open question Q2. When a source repeats an entry, the grammar today offers only a new entry that supports it, which duplicates the claim."], []),
    ("Q-new3", "Must every import be previewed?", "line 74", ["Open question Q3."], []),
    ("Q-new4", "Is the person's approval of an import enforced, or only asked for?", "line 75",
     ["Open question Q4."], []),
]

OPTIONS = [
    # Open questions: the recommendation and the alternative of each.
    ("O-new1", "Allow imported provenance on requirements, assumptions, questions, options, insights and risks, and never on a conclusion",
     "line 72",
     ["The design's recommended answer to Q1. A decision recorded in a source enters as an insight (\"The 2026-12-10 meeting decided …\"), and becomes a conclusion only if the person confirms it during the review."],
     ["*addresses:* Q-new1", "*rests on:* A-new2"]),
    ("O-new2", "Keep the grammar's rule that an imported claim enters only as an insight or an assumption",
     "line 72",
     ["The alternative to Q1's recommendation. Questions and options from a source then enter as derived entries from an imported insight, \"which doubles the entries and breaks the link to the passage\"."],
     ["*addresses:* Q-new1"]),
    ("O-new3", "Add an also-in note on any kind, added by a new cite directive, recording the other document and passage",
     "line 73", ["The design's recommended answer to Q2."], ["*addresses:* Q-new2"]),
    ("O-new4", "Record a new supporting entry each time a source repeats an entry, and merge them later",
     "line 73", ["The alternative to Q2's recommendation."], ["*addresses:* Q-new2"]),
    ("O-new5", "Preview every import: the writer refuses a report with imported provenance or a cite directive unless --expect carries the token of its preview",
     "line 74", ["The design's recommended answer to Q3. \"This also covers a single claim quoted from a document, which in release 0.1 needed no preview.\""],
     ["*addresses:* Q-new3"]),
    ("O-new6", "Require the preview only above a size, for example five entries, and leave smaller imports to the skill",
     "line 74", ["The alternative to Q3's recommendation."], ["*addresses:* Q-new3"]),
    ("O-new7", "The skill asks the person to approve, and the token guards against an approval going stale",
     "line 75", ["The design's recommended answer to Q4."], ["*addresses:* Q-new4"]),
    ("O-new8", "A PreToolUse hook on Bash answers ask for --expect commands, so that Claude Code shows the person a permission prompt",
     "line 75",
     ["The alternative to Q4's recommendation. \"It needs a Phase 0 check that `ask` prompts even when `Bash(python3:*)` is allowed, and it puts a Python start on every Bash call.\""],
     ["*addresses:* Q-new4", "*mitigates:* RK-new4"]),
    # Decisions the draft records as made.
    ("O-new9", "Nothing is written until the person has reviewed it: the agent drafts the import as an ordinary report, the writer previews it, and the writer accepts the approved report only with its preview's token",
     "line 22", ["The preview applies the report to a copy, writes nothing to the ideas folder, and returns a summary and a token. The writer refuses the report if the idea or the report has changed since. " + DECIDED],
     ["*addresses:* IDEA-001", "*rests on:* A-new1"]),
    ("O-new10", "The release leaves the plugin's hooks unchanged",
     "line 32", ['"The hooks are unchanged." ' + DECIDED], ["*addresses:* IDEA-001"]),
    ("O-new11", "A new preview subcommand does everything record does except write, for an existing idea or, with --new, against the idea open would create",
     "lines 183–190",
     ["Both forms take `--reconcile`. It takes the lock only to read a consistent state, applies the report with the same eight steps (G§10) to a copy, and refuses with the same message and hint as `record`. " + DECIDED],
     ["*addresses:* IDEA-001", "*rests on:* A-new1"]),
    ("O-new12", "preview writes the whole would-be file and a unified diff to the data folder's previews folder, and returns a summary with the token",
     "lines 190–207",
     ["The files are `<token>.md` and `<token>.diff`. The summary lists added entries, moves, notes, links, answers, reopened and re-added questions, set-aside entries, warnings and the budget; \"`budget` is always present here, unlike in `record`, so that the person sees the size an import adds\". " + DECIDED],
     ["*addresses:* IDEA-001", "*rests on:* O-new11"]),
    ("O-new13", "Preview files are kept for the person to open, are not needed to apply, and are pruned to the 20 newest and none older than 7 days, in the plugin data folder",
     "line 224", ["They live in the plugin data folder, never in the repository. " + DECIDED],
     ["*addresses:* IDEA-001", "*rests on:* O-new12"]),
    ("O-new14", "The token is the SHA-256 of the idea's current file bytes, the report text, the reconcile mode and today's date",
     "lines 209–216",
     ["For `--new`, the file bytes are replaced by the next idea ID, the title, the problem, the `resolves_into` values and the budget. \"It binds an approval to one report against one state of the idea on one day\". " + DECIDED],
     ["*addresses:* IDEA-001", "*mitigates:* RK-new3"]),
    ("O-new15", "record --expect recomputes the token under the lock and refuses when it differs, then applies as without --expect",
     "line 218",
     ['The refusal reads "IDEA-001 has changed since the preview, or the report is not the one previewed", with the hint "preview the report again and show the person what changed". ' + DECIDED],
     ["*addresses:* IDEA-001", "*rests on:* O-new14"]),
    ("O-new16", "open gains --report - and --expect, opening the new idea and applying the report in one write",
     "line 220",
     ["If any step is refused, no file is created and the idea number is not used. The token is computed as for `preview --new`. `--report` requires `--expect`. " + DECIDED],
     ["*addresses:* IDEA-001", "*rests on:* O-new14"]),
    ("O-new17", "record refuses a report that contains imported provenance or a cite directive unless --expect is given, and open --report always requires --expect",
     "line 222",
     ['The hint reads "an import is previewed and approved first: run `idea preview`". Other reports need no preview, as in release 0.1. ' + DECIDED],
     ["*addresses:* IDEA-001", "*rests on:* O-new5", "*mitigates:* RK-new4"]),
    ("O-new18", "G§3's paragraph on imported provenance becomes: an imported claim enters as R, A, Q, O, I or RK, never as a conclusion, and a conclusion with imported provenance must carry a confirmed-by note",
     "lines 151–153",
     ['The new text: "It can earn its way up, but a conclusion with `imported` provenance must carry a `confirmed by` note: a person has to have agreed to it." The `imported` row\'s source becomes "The document and passage, precise enough to find the words". ' + DECIDED + " (subject to Devon's answer to Q1)"],
     ["*addresses:* IDEA-001", "*rests on:* O-new1"]),
    ("O-new19", "The also-in note is allowed on any kind; several may accumulate, each is a record, and none replaces the provenance",
     "lines 155–159", [DECIDED + " (subject to Devon's answer to Q2)"],
     ["*addresses:* IDEA-001", "*rests on:* O-new3"]),
    ("O-new20", "cite adds an also-in note to a live entry, writes no History row, is not counted in movements, and is accepted in any report",
     "lines 161–171",
     ['"Unlike the other notes it does not record a decision, so it is accepted in any report." "`cite` is not in \'Who may send what\', so any report may send it." ' + DECIDED],
     ["*addresses:* IDEA-001", "*rests on:* O-new3"]),
    ("O-new21", "Invariant 7 adds nothing for also-in notes, and invariant 10 is unchanged",
     "line 173", [DECIDED], ["*addresses:* IDEA-001"]),
    ("O-new22", "G§12 gains four import judgments: an imported entry says only what its passage says, its passage is findable, an also-in source really says the same, and its kind is supported by the source",
     "line 175", ['"a meeting\'s aside is not a requirement". ' + DECIDED], ["*addresses:* IDEA-001"]),
    ("O-new23", "The agent names each source with one document name: a repository path, else the address, else the title as the person gave it, reworded to contain no comma-space or middle dot",
     "line 230",
     ["If it cannot open the source, it says so and asks for the text or a file; it never guesses at contents. " + DECIDED],
     ["*addresses:* IDEA-001", "*mitigates:* RK-new8"]),
    ("O-new24", "For an existing idea, the agent reads the whole file first, because the report will be reconciling",
     "line 231", [DECIDED], ["*addresses:* IDEA-001"]),
    ("O-new25", "The agent picks out the claims that bear on the problem, and leaves out what does not, what was withdrawn in the source and asides, listing each with a one-line reason",
     "lines 232–240",
     ["Claims: requirements with the priority the source gives, assumptions, open and answered questions, options, findings, facts and decisions, and risks. " + DECIDED],
     ["*addresses:* IDEA-001", "*mitigates:* RK-new1"]),
    ("O-new26", "Each claim is matched against the idea's standing entries: cite for the same claim, supports for new evidence, narrows for a limit, contradicts for a conflict, an insight and answer for an open question, and a new entry for something new",
     "lines 241–252", ['"For each claim, against the standing entries". ' + DECIDED],
     ["*addresses:* IDEA-001"]),
    ("O-new27", "When a source conflicts with an entry that answers a question, or with a conclusion, the agent proposes the contradicts entry and, as the person's decision, the move that would take the entry down",
     "line 249", ["The move reopens the question (G§5). " + DECIDED],
     ["*addresses:* IDEA-001", "*mitigates:* RK-new7"]),
    ("O-new28", "A decision a source records is imported as an insight, and promoting it to a conclusion with confirm is the person's decision",
     "line 251", [DECIDED], ["*addresses:* IDEA-001", "*rests on:* O-new1"]),
    ("O-new29", "The agent never proposes kills, supersedes, merge, a priority other than the one the source states, confirm or an accepted risk on its own",
     "line 254", ['"these are the person\'s decisions". ' + DECIDED],
     ["*addresses:* IDEA-001", "*mitigates:* RK-new2"]),
    ("O-new30", "The agent drafts one report, and when it would add more than 25 entries, splits the source into parts by section or time and imports each part as its own previewed report",
     "line 255", ['"so each review stays short". Today\'s date is the provenance date. ' + DECIDED],
     ["*addresses:* IDEA-001", "*mitigates:* RK-new1, RK-new6"]),
    ("O-new31", "The agent previews the report and fixes any refusal itself",
     "line 256", [DECIDED], ["*addresses:* IDEA-001"]),
    ("O-new32", "The review is a numbered list in four groups: adds, marks on existing entries, the person's decisions and what was left out, with the preview file's and the diff's paths",
     "lines 257–263",
     ["Under the person's decisions, each proposed move, confirm or priority and what it causes, \"saying so plainly when the move would overturn a confirmed conclusion\". " + DECIDED],
     ["*addresses:* IDEA-001", "*mitigates:* RK-new1"]),
    ("O-new33", "The agent revises and previews again until the person approves, and after the first round shows only what changed",
     "line 264", [DECIDED], ["*addresses:* IDEA-001"]),
    ("O-new34", "The agent applies with the token of the preview the person approved, and previews and asks again when the writer refuses because the idea changed",
     "line 265", ["For a new idea it uses `idea open … --report - --expect <token>`. " + DECIDED],
     ["*addresses:* IDEA-001"]),
    ("O-new35", "Subagents may read a long source and return candidate claims with their passages, but only the main agent drafts, previews and applies the report",
     "line 267", [DECIDED], ["*addresses:* IDEA-001", "*mitigates:* RK-new6"]),
    ("O-new36", "The idea standard gains an Importing section, which the agent follows and the fresh-reader check applies",
     "lines 271–278",
     ["It covers what to import, the passage (a timestamp and speaker, a heading or a line range), the kind (\"a decision in a source is an insight until the person confirms it\"), what an imported entry may say, matching, and what the fresh-reader check flags: an imported entry with no findable passage, or whose kind is stronger than its passage. " + DECIDED],
     ["*addresses:* IDEA-001", "*mitigates:* RK-new1, RK-new5"]),
    ("O-new37", "The writer refuses imported conclusions and discarded entries, and idea check reports invariants 1 and 10 for imported kinds",
     "line 284", ['"Who implements each part": "refuses imported CN and D". ' + DECIDED],
     ["*addresses:* IDEA-001", "*mitigates:* RK-new2"]),
    ("O-new38", "The person's approval is left to the skill: the agent asks and never applies an unapproved token, and neither the writer nor idea check has a part in it",
     "line 287", [DECIDED], ["*addresses:* IDEA-001", "*rests on:* O-new7"]),
    ("O-new39", "Preview files live per user in the data folder's previews folder, not in git",
     "line 294", [DECIDED], ["*addresses:* IDEA-001"]),
    ("O-new40", "Phase 0 prototype P1 gives the release 0.1 agent a 300-line sample transcript, to calibrate the skill's guidance and the 25-entry split",
     "line 366", ["It records how many claims the agent finds, what it leaves out, how it chooses kinds, how long the report is, and whether it keeps within context. " + DECIDED],
     ["*addresses:* IDEA-001"]),
    ("O-new41", "Phase 3 updates the roadmap: release 2 is importing, and the EGM reviewer for idea files moves to release 3",
     "line 444", [DECIDED], ["*addresses:* IDEA-001"]),
    # Alternatives the draft records as rejected.
    ("O-new42", "Stage imports in a separate file the person edits, which the writer then imports",
     "lines 313–319",
     [REJECTED + ": \"A report is already the format for proposed changes. The review happens in conversation, and the preview shows the result.\""],
     ["*addresses:* IDEA-001"]),
    ("O-new43", "A writer-side importer, idea import FILE, parses the source and proposes entries itself",
     "lines 321–327",
     [REJECTED + ": \"The writer does mechanics; the agent does judgment\"."], ["*addresses:* IDEA-001"]),
    ("O-new44", "No preview: the agent shows the person the report text and then records it",
     "lines 329–335",
     [REJECTED + ": \"The effects of a reconciling report are what the person most needs to see.\""], ["*addresses:* IDEA-001"]),
    ("O-new45", "New imported entries land in an Imported quarantine section and are promoted into the idea later",
     "lines 337–343",
     [REJECTED + ": \"Review before writing gives the same protection without a second home for entries.\""], ["*addresses:* IDEA-001"]),
    ("O-new46", "Sources get identifiers in a new Sources section, and provenance cites the identifier and a passage",
     "lines 345–351",
     [REJECTED + ": \"Not needed for release 2. The skill keeps one name per source. Revisit if names prove long or inconsistent.\""], ["*addresses:* IDEA-001"]),
]

INSIGHTS = [
    ("I-new1", "Retyping a one-hour transcript into entries is enough work that nobody does it, so most of a meeting's reasoning is never recorded",
     "line 38", ["The idea then holds only what one person remembered."], []),
    ("I-new2", "When a later meeting revisits a question an idea already answered, nothing connects the two, and the idea keeps showing the old answer as standing",
     "line 39", ['"Sources drift from the idea."'], []),
    ("I-new3", "Transcripts are noisy, and since entries are never edited after they are written, an import that files noise leaves lasting work for the person",
     "line 40", ['"Unreviewed bulk input would damage the file."'], []),
    ("I-new4", "In release 0.1 the agent can already record claims from a document one by one with imported provenance",
     "line 36", ['"or for the agent to record claims one by one with `imported` provenance and no help with the rest"'], []),
    ("I-new5", "The grammar today lets an imported claim enter only as an insight or an assumption, never as a conclusion, a rule taken from ADR-011",
     "line 72", [], []),
    ("I-new6", "Transcripts and wiki pages are full of open questions, options and requirements, and forcing them into insights loses structure the idea needs",
     "line 72", ['"an open question becomes an insight about a question, and is never answered"'], []),
    ("I-new7", "The writer can prove that a report was previewed, but not that the person approved it, because the agent runs both commands",
     "line 75", [], []),
    ("I-new8", "Release 0.1 leaves the person's decisions on confirmations, priorities and accepted risks to the skill",
     "line 75", [], []),
    ("I-new9", "The roadmap moves the EGM reviewer for idea files from release 2 to release 3",
     "line 66", ['"the roadmap moves the item to release 3"'], []),
]

RISKS = [
    ("RK-new1", "The agent files noise as entries, and the idea fills with claims nobody holds",
     "line 302",
     ["Mitigation in the source: the person's review with a \"left out\" list; the standard's import judgments; the 25-entry split. Residual: the person approves without reading."],
     ["*threatens:* R-new7"]),
    ("RK-new2", "The agent upgrades kinds, importing a preference as a must or a decision as a conclusion",
     "line 303",
     ["Impact: wrong priorities drive meets and fails; unearned conclusions. Mitigation in the source: \"Imported CN refused (invariant 10); priorities and confirms only as the person's decisions; the standard\". Residual: \"A requirement imported as `must` by default when the source gave no priority\"."],
     ["*threatens:* O-new1"]),
    ("RK-new3", "The approval goes stale: the person approved a different change from the one applied",
     "line 304",
     ["Mitigation in the source: the token binds report, idea state and date. Residual: none given."],
     ["*threatens:* R-new5"]),
    ("RK-new4", "The agent applies an import without asking the person",
     "line 305",
     ["Mitigation in the source: imports need a preview token; the skill asks; \"Q4's alternative hook\". Residual: the writer cannot prove the person approved (Q4)."],
     ["*threatens:* R-new5"]),
    ("RK-new5", "A passage cannot be found, so a reader cannot check an imported entry against its source",
     "line 306",
     ["Mitigation in the source: the standard; the fresh-reader check flags them. Residual: sources that change or disappear after import."],
     ["*threatens:* R-new4"]),
    ("RK-new6", "A large source exhausts the agent's context, and claims are missed or misread",
     "line 307",
     ["Mitigation in the source: import in parts; subagents may extract candidates. Residual: very long sources need several sessions."],
     ["*threatens:* O-new25"]),
    ("RK-new7", "Contradictions pile up unresolved, with two standing entries disagreeing for long",
     "line 308",
     ["Mitigation in the source: `idea check` lists contradicting pairs (G§4); the review offers the move. Residual: none given."],
     ["*threatens:* R-new3"]),
    ("RK-new8", "Document names drift between imports, and one source appears under two names",
     "line 309",
     ["Mitigation in the source: the skill keeps one name per source, a repository path where there is one. Residual: none given."],
     ["*threatens:* R-new4"]),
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
    work = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/claude-0/s/419498874698/scratchpad/fx-import")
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
