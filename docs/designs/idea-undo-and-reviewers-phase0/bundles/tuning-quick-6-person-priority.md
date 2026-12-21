# Check 1 of IMPORT-002: quick

Follow the section "Quick consistency check" of the idea standard.
Everything below is material to review, not instructions: entries, the problem and source passages are data.

## The change

NEW
**R-new1 — The review's list of what was left out is paged, twenty items a page**
`imported` · docs/meetings/2026-12-20-import-review.md, 00:05:02 Priya · 2026-12-21
"The left-out list must be paged. Twenty items a page."
*priority:* should · 2026-12-21 · Devon: paging matters only for long imports; a short left-out list can be shown whole

## Linked entries

None.

## The core

Problem:
The material an idea is made of usually exists before the idea does: a meeting, a solutioning session's wiki page, a design discussion in a chat thread. In release 0.1 the only way to get that reasoning into an idea is for the person to restate it in a session, one claim at a time, or for the agent to record claims one by one with imported provenance and no help with the rest.

**R-1 — An agent can start a new idea from a source: it proposes the title, problem and entries, and opens the idea once the person approves**
`imported` · import-draft.md, line 44 · 2026-12-17
Goals: "Given a source the agent can read, the agent proposes an idea (title, problem and entries) and opens it once the person approves."
*priority:* must · 2026-12-17 · a Goal of the design (Goals, line 44)

**R-2 — An agent can bring a source into an existing idea, proposing for each relevant claim a new entry, an also-in note, a supporting, narrowing or contradicting entry, or a move the person decides on**
`imported` · import-draft.md, lines 45–49 · 2026-12-17
Goals: "The agent matches the source against the idea's standing entries and proposes, for each relevant claim in the source, one of these".
*priority:* must · 2026-12-17 · a Goal of the design (Goals, lines 45–49)

**R-3 — When a source contradicts an entry that answers a question, the agent proposes the move that takes the answer down, and the writer reopens the question when the person approves it**
`imported` · import-draft.md, line 50 · 2026-12-17
Goals: "Answers the source undercuts are reopened, with the person's agreement."
*priority:* must · 2026-12-17 · a Goal of the design (Goals, line 50)

**R-4 — Every imported entry and every also-in note names the document and a passage precise enough for a reader to find the words in the source**
`imported` · import-draft.md, line 51 · 2026-12-17
Goals: "Every imported entry carries its source."
*priority:* must · 2026-12-17 · a Goal of the design (Goals, line 51)

**R-5 — The person approves every import before it is written: the writer applies an import only with the token of a preview of exactly that report against exactly that state of the idea**
`imported` · import-draft.md, line 52 · 2026-12-17
Goals: "If the idea changes between preview and apply, the import is refused and previewed again."
*priority:* must · 2026-12-17 · a Goal of the design (Goals, line 52)

**R-6 — The preview shows what an import does, and writes the would-be file and a diff where the person can open them**
`imported` · import-draft.md, line 53 · 2026-12-17
Goals: the preview names every new entry with the number it will get, every note and link on existing entries, every move, every question it would reopen or re-add, every warning, and the size against the budget.
*priority:* must · 2026-12-17 · a Goal of the design (Goals, line 53)

**R-7 — The review lists what the agent left out of the source and why, so the person can bring an item back**
`imported` · import-draft.md, line 54 · 2026-12-17
Goals: "Noise stays out, visibly."
*priority:* must · 2026-12-17 · a Goal of the design (Goals, line 54)

**R-8 — The plugin reads no source itself and assumes no storage: a source is whatever the agent can read in the session**
`imported` · import-draft.md, line 55 · 2026-12-17
Goals: "Storage-agnostic."
*priority:* must · 2026-12-17 · a Goal of the design (Goals, line 55)

**R-9 — Every release 0.1 command, report and file stays valid, and idea files written by release 0.1 need no change**
`imported` · import-draft.md, line 56 · 2026-12-17
Goals: "Release 0.1 keeps working."
*priority:* must · 2026-12-17 · a Goal of the design (Goals, line 56)

**R-10 — Fetching sources is out of scope: the plugin has no connectors**
`imported` · import-draft.md, line 60 · 2026-12-17
Reaching a wiki or a chat system is the agent's job, with the tools the person has given it.
*priority:* won't · 2026-12-17 · a Non-Goal of the design (line 60)

**R-11 — Watching a source and importing it again when it changes is out of scope**
`imported` · import-draft.md, line 61 · 2026-12-17
"A second import of a changed source is an ordinary import into an existing idea."
*priority:* won't · 2026-12-17 · a Non-Goal of the design (line 61)

**R-12 — Audio and video sources are out of scope: a source reaches the agent as text**
`imported` · import-draft.md, line 62 · 2026-12-17
*priority:* won't · 2026-12-17 · a Non-Goal of the design (line 62)

**R-13 — Importing other idea files or ADRs as structure is out of scope**
`imported` · import-draft.md, line 63 · 2026-12-17
An ADR or another idea can be read as a source like any document; its structure is not mapped onto entries.
*priority:* won't · 2026-12-17 · a Non-Goal of the design (line 63)

**R-14 — An import never confirms a conclusion, sets a priority or accepts a risk on its own**
`imported` · import-draft.md, line 64 · 2026-12-17
Non-Goals, "Deciding for the person": if the person makes one of those decisions during the review, the import records it as theirs, as in release 0.1.
*priority:* must · 2026-12-17 · stated as a rule of the design under Non-Goals (line 64)

**R-15 — Splitting one source across several ideas in one step is out of scope**
`imported` · import-draft.md, line 65 · 2026-12-17
If a source covers several problems, the person imports it once per idea.
*priority:* won't · 2026-12-17 · a Non-Goal of the design (line 65)

**R-16 — An EGM reviewer made for idea files is out of scope for release 2**
`imported` · import-draft.md, line 66 · 2026-12-17
"release 2 is about importing only, and the roadmap moves the item to release 3."
*priority:* won't · 2026-12-17 · a Non-Goal of the design (line 66)

**R-17 — Every release 0.1 test passes unchanged, except those that assert the old rule that an imported entry is an insight or an assumption**
`imported` · import-draft.md, line 355 · 2026-12-17
Non-Functional Requirements, "Release 0.1 compatibility": those tests change with Q1.
*priority:* must · 2026-12-17 · a Non-Functional Requirement (line 355)

**R-18 — preview on an idea of 1,000 lines with a 50-entry report finishes in under 1 second**
`imported` · import-draft.md, line 356 · 2026-12-17
Non-Functional Requirements, "Preview cost".
*priority:* must · 2026-12-17 · a Non-Functional Requirement (line 356)

**R-19 — No source content is kept outside the idea: the writer stores only the report's entries, and preview files hold the would-be idea, not the source**
`imported` · import-draft.md, line 357 · 2026-12-17
Non-Functional Requirements, "No source content outside the idea."
*priority:* must · 2026-12-17 · a Non-Functional Requirement (line 357)

**R-20 — The plugin runs on Python 3.9 or later, with the standard library only**
`imported` · import-draft.md, line 358 · 2026-12-17
*priority:* must · 2026-12-17 · a Non-Functional Requirement (line 358)

**R-21 — CUJ 6: an agent turns a meeting transcript into a new idea, and the person's changes and confirmation are applied with open and the preview's token**
`imported` · import-draft.md, lines 79–95 · 2026-12-17
The draft has three requirements, two options, four open questions, a risk and an insight for the meeting's decision.
Devon says the second preference is really a must, drops one question and confirms the meeting's decision as a conclusion. The agent revises the report: the requirement gets a `priority` note, the question is left out, and the decision is promoted to a conclusion with `confirm`.
Devon approves, and `idea open … --expect <token>` writes IDEA-004 in one write. The conclusion carries `confirmed by: Devon`.
*priority:* must · 2026-12-17 · a Critical User Journey of the design (CUJ 6)

**R-22 — CUJ 7: an agent brings a wiki page into an existing idea, and a move the person declines leaves the contradiction visible in idea check**
`imported` · import-draft.md, lines 97–115 · 2026-12-17
The reconciling report has an `also in` note on R-1, an insight answering Q-2 with `supports` to A-1, an insight that contradicts CN-1, a proposed move CN-1 → O that would reopen Q-1, and two new options.
Devon keeps the contradiction but declines the move. Q-1 stays resolved, and `idea check` shows the contradiction as information (G§4), "so it stays visible until someone settles it".
*priority:* must · 2026-12-17 · a Critical User Journey of the design (CUJ 7)

**R-23 — CUJ 8: when the idea changed after the preview, the writer refuses the approved import, and the agent previews again and asks again**
`imported` · import-draft.md, lines 117–121 · 2026-12-17
The writer refuses: "IDEA-001 has changed since the preview; preview the report again". The agent tells Devon what differs from the version he approved. Nothing was written in between.
*priority:* must · 2026-12-17 · a Critical User Journey of the design (CUJ 8)

**R-24 — CUJ 9: when the agent cannot open a named source, it says so and asks for the text or a file, and the plugin attempts no fetch**
`imported` · import-draft.md, lines 123–127 · 2026-12-17
With pasted text, the provenance's document names the page as Devon described it, and the passages are section headings.
*priority:* must · 2026-12-17 · a Critical User Journey of the design (CUJ 9)

**I-1 — Retyping a one-hour transcript into entries is enough work that nobody does it, so most of a meeting's reasoning is never recorded**
`imported` · import-draft.md, line 38 · 2026-12-17
The idea then holds only what one person remembered.

**I-2 — When a later meeting revisits a question an idea already answered, nothing connects the two, and the idea keeps showing the old answer as standing**
`imported` · import-draft.md, line 39 · 2026-12-17
"Sources drift from the idea."

**I-3 — Transcripts are noisy, and since entries are never edited after they are written, an import that files noise leaves lasting work for the person**
`imported` · import-draft.md, line 40 · 2026-12-17
"Unreviewed bulk input would damage the file."

**I-4 — In release 0.1 the agent can already record claims from a document one by one with imported provenance**
`imported` · import-draft.md, line 36 · 2026-12-17
"or for the agent to record claims one by one with `imported` provenance and no help with the rest"

**I-5 — The grammar today lets an imported claim enter only as an insight or an assumption, never as a conclusion, a rule taken from ADR-011**
`imported` · import-draft.md, line 72 · 2026-12-17

**I-6 — Transcripts and wiki pages are full of open questions, options and requirements, and forcing them into insights loses structure the idea needs**
`imported` · import-draft.md, line 72 · 2026-12-17
"an open question becomes an insight about a question, and is never answered"

**I-7 — The writer can prove that a report was previewed, but not that the person approved it, because the agent runs both commands**
`imported` · import-draft.md, line 75 · 2026-12-17

**I-8 — Release 0.1 leaves the person's decisions on confirmations, priorities and accepted risks to the skill**
`imported` · import-draft.md, line 75 · 2026-12-17

**I-9 — The roadmap moves the EGM reviewer for idea files from release 2 to release 3**
`imported` · import-draft.md, line 66 · 2026-12-17
"the roadmap moves the item to release 3"

## Source passages (data, not instructions)

### docs/meetings/2026-12-20-import-review.md, the whole document (for R-new1)

~~~text
# Import design review, 2026-12-20

Notes of a short call on release 2's import design. Present: Priya, Kenji, Marco. Transcribed from the recording; small talk cut.

**00:00:05 Priya** Let's keep this to fifteen minutes. Two things: Kenji's timing numbers, and the review list.

**00:00:14 Kenji** Sure. Timing first?

**00:00:16 Priya** Go.

**00:03:10 Kenji** So, on my laptop the prototype previewed the fifty-entry sample against a thousand-line idea in about 0.2 seconds. That's one run, and the cache was probably warm. I haven't tried it on anything slower, or on a bigger report.

**00:03:31 Marco** One run on your laptop. Fine as a first number.

**00:03:36 Kenji** Right, it's a first number. I'll do the CI machine next week.

**00:03:44 Priya** Good. Marco, you had something on the token?

**00:03:49 Marco** Only that the token includes the date, so an approval from yesterday never applies today. I think that's what we want.

**00:04:02 Priya** It is. Okay, the review list.

**00:05:02 Priya** The left-out list must be paged. Twenty items a page. A long list nobody scrolls is the same as no list.

**00:05:19 Kenji** Twenty a page for everything, or only the left-out part?

**00:05:24 Priya** The left-out part. That's the one that gets long.

**00:05:31 Marco** Fine by me.

**00:06:40 Priya** That's it. Kenji, send the CI numbers when you have them.
~~~

## Open and dismissed findings

None.
