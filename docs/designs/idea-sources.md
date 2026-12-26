# Idea release 5: pinned sources, the passage beside each item, and imports drafted from Team Mind

*   **Author:** Devon
*   **Status:** Draft, not built. The scope is Devon's (2026-12-22 to 2026-12-26). The design picks marked **proposed, not decided** are recommendations until Devon answers them ("Open Questions").
*   **Date:** 2026-12-26
*   **Target:** plugin version 0.5.0, tag `v0.5.0`
*   **Builds on:** [`idea-undo-and-reviewers.md`](idea-undo-and-reviewers.md) (release 4), [`idea-hostile-review.md`](idea-hostile-review.md) (release 3), [`idea-import.md`](idea-import.md) (release 2), [`idea-plugin.md`](idea-plugin.md) (release 1), and [`idea-grammar.md`](idea-grammar.md), the normative grammar. "G§n" names section n of the grammar; `I"<heading>"` a section of `idea-import.md`; `U"<heading>"` a section of `idea-undo-and-reviewers.md`. When this release is built, those documents get "Changed in release 5" notes where it changes them, as earlier releases did.
*   **Brief:** [`idea-sources-brief.md`](idea-sources-brief.md)
*   **Team Mind facts this design relies on:** read in Team Mind's code at commit `c2805f1` on 2026-12-26 ("Reading from Team Mind").

--------------------------------------------------------------------------------

## Overview

Release 5 has three parts, built in this order.

**Part A: pinned sources.** Today an imported entry names its source in free text, such as `docs/meetings/2026-12-10-retries.md, 00:14:20 Priya`. Nothing says which version was read, where a page called "Retry solutioning" lives, or whether it still says the same. Each idea gets a **Sources** section. A source there has an identifier (`S-2`), a title, an address, a type, and one **pin** per version that was read: the SHA-256 of its text, with the date. An imported entry cites `S-2 v1`, the passage, and a short quote from it. From that the writer can tell when a source has changed and, by looking for the quotes, which entries rested on a passage that is no longer there. It says so. It rewrites nothing and blocks nothing.

**Part B: the passage beside each item.** When the person reviews an import, each proposed entry is shown with the passage it came from, printed by the writer from the text that was read and pinned, not retold by the agent. This holds for every import. The review itself does not change: items are kept, dropped, replaced or added one by one, and nothing is merged without the person's approval.

**Part C: an import drafted from Team Mind.** When the person asks for it in Claude Code, the agent searches Team Mind through its MCP tools, reads the documents that bear on the idea, and stages an import from them. From there it is an import like any other, with pins from Part A and passages from Part B. The writer gains nothing that knows about Team Mind; this part is a section of the skill and its tests.

No change is made in Team Mind.

### Background: releases 1 to 4 in brief

The four designs and the grammar are authoritative; this is a summary.

*   **An idea** is one Markdown file, `.ideas/IDEA-NNN.md`: a problem and numbered **entries** (requirements, assumptions, questions, options, insights, conclusions, risks, Flaws, discarded). Each has a headline, a **provenance** (where it came from), an optional body, and a **tail** of links and dated notes. Every change goes through the **writer**, `bin/idea`, a Python program with no dependencies that makes no network calls. A change is a **report**: new entries and one-line **directives** (G§10).
*   **Imports** (release 2). The agent reads a source and stages what it found in a **staging file**, `.ideas/.imports/IMPORT-NNN.md`: proposed entries under **placeholders** (`I-new1`), proposed changes to the target idea's entries (`C-1`), and the **Effects** the merge would have. The person keeps, drops, replaces or adds items, then approves. The **merge** applies the file in one write and returns a **receipt**. Staging files are git-ignored, so they belong to one checkout.
*   **Consistency checks** (release 2). After each change a fresh reviewer agent reads a **bundle** the writer builds, which for an import includes the source passages, and its findings gate the merge. Check records are in `.ideas/.review/`, git-ignored.
*   **Flaws and hostile reviews** (release 3). A hostile review is an import that proposes Flaws. The person can give it the text of the documents the idea cites.
*   **Taking back an import** (release 4). A **quick undo** puts the idea file back as it was before its latest merge, while nothing else has been written to it. A **correcting import** withdraws or corrects entries later.

### Terms

*   **Source**: a document an idea has imported from, listed in the idea's Sources section under an identifier `S-n`. A source is not an entry: it claims nothing, has no place on the maturity ladder, and nothing links to it.
*   **Address**: where the source can be found again: a path in the repository, a URI, or who pasted it.
*   **Pin**: one version of a source as it was read: a version number, the SHA-256 of its text, and the date.
*   **Source text**: the text the agent read and gave the writer, in a file. For a page or a PDF it is the text as extracted, not the original bytes.
*   **Citation of a source**: an `imported` provenance or an `also in` note, which names a source, a version, a passage and a quote.
*   **Passage**: the place in the source: a line range (`lines 10–20`), a timestamp with its speaker (`00:14:20 Priya`), or a heading's text.
*   **Quote**: a few words copied from the passage.
*   **Pin copy**: the source text of one pin, kept in this checkout only.
*   **Staged source**: a source in a staging file, under a placeholder `S-new1`. It becomes a source of the idea, or a new version of one, at the merge.
*   **Passage view**: the writer's printout of items beside their passages.
*   **Standing** (G§3): an entry that is live and not discarded, set aside or invalidated.

## The Problem

**A free-text source name cannot be followed.** The name is whatever the agent called the document that day. Two imports of one page can use two names, so "what did we take from this page?" has no answer. A page title gives no address. A teammate who doubts an entry has to ask whoever ran the import.

**Nothing notices when a source changes.** Design pages and meeting notes are edited after they are read. An insight imported from a page's "Constraints" section stands unchanged after the section is rewritten or deleted, and conclusions rest on it. Release 2 hashes each source text while an import is staged and returns the hash in the receipt, but stores it nowhere in the idea.

**The person approves a retelling.** The import summary gives each item's headline and the *name* of its passage. To check that "Retries are capped at three attempts" is what Priya said, the person has to open the transcript and find 00:14:20. In a list of twenty items nobody does. The agent's summary is the thing being checked and also the only evidence shown.

**Team Mind holds the documents, and an import cannot start there.** Devon's knowledge engine ingests a team's documents. To import one into an idea today, the person has to know which document, find it, and hand it over.

## Goals

*   **Every imported claim can be followed to its source**: from an entry to a source with an address, to the passage, to the words.
*   **A changed source is noticed, and the entries it matters to are named.** A change that leaves every quoted passage in place is only information.
*   **Noticing never rewrites or blocks.** An entry keeps the version it cites until the person imports the new one.
*   **The person sees each imported item beside the source's own words** before approving, for every import.
*   **An import can be drafted from Team Mind by asking for one**, and passes the same review.
*   **Existing ideas carry over**, with no source name lost and nothing claimed that is not known.
*   **The tooling stays small.** One new section in the file, two new commands, no new dependency, no network access in the writer, no settings.

## Non-Goals

*   A review queue in Team Mind, or any other change there. Devon has made the queue a separate deliverable (2026-12-26).
*   ADRs, which are their own unit of functionality (Devon, 2026-12-22).
*   The `ideator` plugin for Team Mind, its package, and publishing ideas into Team Mind (assumed: OQ2).
*   Drafting an import nobody asked for: no watching, no hook, no schedule.
*   Fetching a source on its own. The writer reads files in the repository and files it is given. Reading a page again is the agent's step.
*   Merging an import without the person, whatever it was drafted from.
*   Pinning `discovered` evidence, such as a code file an insight was found in (OQ13).
*   Editing a staged item inside the passage view. Items are changed with release 2's commands.
*   Reading a release 5 file with an older plugin. A team upgrades together, as before.

## Open Questions

The questions are numbered for this document. Every recommendation here is **proposed, not decided**; the design below is written as if each were accepted, and each question says what changes if it is not.

### Only Devon can answer

*   **OQ1: How does the pinning in the project on your work Git differ from this?** Four picks here could clash with it: the hash form (`sha256:` and all 64 digits, of the text exactly as read), no normalization of line ends or spacing before hashing, a change that warns and never blocks, and sources numbered per idea rather than once for the repository. *Recommendation:* use this form unless yours differs on hash form or normalization; then take yours. *What it changes:* the pin line and the migration. It is cheap to change before Phase 1 and costs a second migration after the release.
*   **OQ2: Do the Team Mind plugin's own package, and publishing ideas into Team Mind, both come after this release?** Assumed from the narrow scope. *Recommendation:* yes. *What it changes:* if either belongs here, Part C grows a second package and work inside Team Mind, and should become its own spec.
*   **OQ3: May short quotes from meetings and chats be committed with the idea?** Each citation holds up to 120 characters of the source's own words, in a file that goes to git. The repositories you use this in, and any rules they are under, are yours to judge. *Recommendation:* yes; the bodies of imported entries already paraphrase the same text. *What it changes:* if not, quotes stay in the checkout that did the import, and only that checkout can tell whether a passage changed.
*   **OQ4: Is the Team Mind you will import from the one in the public repository, or a newer one?** Part C is written against commit `c2805f1`. *Recommendation:* build against the public one, and check yours in Phase 0 if it differs. *What it changes:* tool names and what they return, in one section of the skill. If yours already returns a document's hash and types, pins and types can come from it.

### Picks you can overrule

*   **OQ5: Are sources listed per idea or once for the repository?** *Recommendation:* per idea. An idea file is meant to be read alone, and two branches adding sources would conflict in a shared file. `idea sources --all` shows which ideas use a document. *Otherwise:* a second committed file with its own lock, migration and checks.
*   **OQ6: Is a quote required with every new citation?** *Recommendation:* yes. The quote is what separates "the page changed" from "the page no longer says this", and what lets the writer refuse an invented passage. *Otherwise:* any edit to a page flags every entry that came from it.
*   **OQ7: Does a changed passage warn, or block confirming and resolving?** *Recommendation:* warn. A page is often edited for reasons that do not touch the idea, and a decision made on the old text may still be right. *Otherwise:* the confirm gate and the resolve gate gain a condition and a way to waive it.
*   **OQ8: Is the source text kept?** *Recommendation:* yes, in the checkout that read it, git-ignored, and deleted on request. It lets the person ask for the passage behind an entry later. *Otherwise:* after a merge only the quote can be shown.
*   **OQ9: Are existing ideas rewritten to the new form?** *Recommendation:* yes, at the first write after the upgrade, as release 3 did for Flaws. *Otherwise:* the parser, checks and withdraw keep two forms for good.
*   **OQ10: Are sources read again before a conclusion is confirmed or an idea resolved?** *Recommendation:* files in the repository are always compared, because it costs nothing; for pages the agent offers to read them again, and the person can say no. *Otherwise:* a required read makes those gates depend on access to every page.
*   **OQ11: How much of a passage is shown?** *Recommendation:* the passage, up to 12 lines around the quote, ten items to a page. *Otherwise:* two constants change.
*   **OQ12: How many documents does one Team Mind draft read?** *Recommendation:* up to three, the ones that bear most on the idea; the others are listed by name and the person can ask for them. *Otherwise:* one number in the skill changes.
*   **OQ13: Are the files behind `discovered` entries pinned too?** *Recommendation:* later. It is the same machinery for a different provenance, and widens the release. *Otherwise:* Part A's grammar change covers a second provenance kind, and its migration cannot tell a file from a command.

### Settled

*   Pinning is built first (Devon, 2026-12-22).
*   The passage view is for every import and lives in this plugin (Devon, 2026-12-24 and 2026-12-26).
*   Drafting from Team Mind happens when the person asks, stages locally, and uses today's review (Devon, 2026-12-26).

### Changed from the pinning design of 2026-12-17

That design came before releases 3 and 4. This one keeps its form and drops what turned out not to be needed:

*   A staged source is written in the report, as entries are, with no extra command options for address, type and version.
*   Being gone is a state the writer reports, not a line in the idea. Nothing the writer observes about a source is written to the idea.
*   There is no command that pins an old source. Importing the document again does it.
*   What a check of the sources finds is not stored. It is computed when asked.
*   A migrated source keeps its old name as its title, so it needs no separate "was named" line.

## Critical User Journeys (CUJs)

CUJs 1 to 23 are in the earlier designs. In all of these, "the agent" is Claude Code with the `idea` skill.

### CUJ 24: Checking an import against its source

1.  Priya asks the agent to import `docs/meetings/2026-12-10-retries.md` into IDEA-001. The agent reads it and stages IMPORT-004, with three new entries and one change, all citing `S-new1`.
2.  The agent shows the summary. Under each item is its passage, printed by `idea passages IMPORT-004`:

    ```text
    1. I-new1 · Retries are capped at three attempts → I-9
       S-new1 · Retry design review, 10 Dec · 00:14:20 Priya · line 41
       "we never retry more than three times"

       00:14:20 Priya: The vendor starts throttling us after that, so we never
       retry more than three times. If it still fails the job goes to the queue.
    ```

3.  Priya reads that the limit comes from the vendor, which the entry does not say. "Item 1 should say why." The agent replaces I-new1 with `idea replace IMPORT-004 --item I-new1`, and shows the new item beside the same passage.
4.  Item 3 says the queue "must be durable"; the passage says "it would be good if it survived a restart". "That's a should." The agent replaces it.
5.  Priya approves. The receipt lists the entries and `S-new1 → S-2 v1 (new source)`.

### CUJ 25: The page changed under a decision

1.  IDEA-001's CN-3 rests on I-4, imported from the file `docs/retry-policy.md` (S-1 v1), section "Limits".
2.  A teammate rewrites that section. At the next session start the agent is told: `Sources of IDEA-001 changed: S-1 no longer has the passage I-4 rests on.`
3.  Devon asks what changed. The agent runs `idea sources IDEA-001`, then `idea passages IDEA-001 I-4`, which shows the old passage from this checkout's pin copy. It reads the file and tells Devon: the limit was three attempts and is now five.
4.  Devon says to import the new version. The agent stages IMPORT-005: a new insight with the new limit that supersedes I-4, and what follows for CN-3. Effects show `S-new1 → S-1 v2 (new version)`. Devon reviews and approves.
5.  I-4 still cites S-1 v1. It was true of that version.

If step 2's edit had only fixed a typing error elsewhere in the file, session start would have said nothing, and `idea sources` would show S-1 as `changed`, with every quoted passage still there.

### CUJ 26: A page that is not in the repository

1.  Before confirming CN-5, the agent runs `idea sources IDEA-002`. S-3 is a wiki page, `not read here`. The agent offers: "CN-5 rests on a wiki page read on 15 December. Should I read it again first?"
2.  Devon says yes. The agent reads the page with the tool it has, saves the text to `.ideas/.scratch/retry-page.md`, and runs `idea sources IDEA-002 --source S-3 .ideas/.scratch/retry-page.md`.
3.  The text differs, and every quote is still in it. The agent says so in a line, and goes on to the confirmation.

### CUJ 27: Drafting an import from Team Mind

1.  Devon has IDEA-003 selected, on how to batch vendor calls, and says: "See what Team Mind has on rate limits and draft an import."
2.  The agent searches Team Mind with two queries from the request and the idea's open questions. Seven passages come back, from four documents. It reads the three that bear on the problem, in full, and says which.
3.  It stages IMPORT-006 from them, each document a staged source whose address is the one Team Mind gives. One of them is `docs/vendor-limits.md` in this repository, which IDEA-003 already has as S-1: Effects show `S-new2 → S-1 v1 (already read)`.
4.  The review is CUJ 24's. Under "Left out", the agent names the fourth document, and a claim it did not import with the reason.
5.  Nothing was written to Team Mind.

If Team Mind is not connected, the agent says so in a line and offers to import a document Devon names. If a document can no longer be read, the agent says which, and drafts from the others.

### CUJ 28: Pasted text, and making it go away

1.  Sam pastes a chat into the conversation and asks for an import. The agent saves it to `.scratch/` and stages it with the address `pasted by Sam`.
2.  After the merge Sam asks that the chat not stay on the machine. The agent runs `idea sources IDEA-004 --forget S-2`. The pin copy is deleted. The source, its hash and the quotes stay in the idea, and the agent says so: quotes are committed with it.

### CUJ 29: Upgrading from release 4

1.  A team upgrades to 0.5.0. At the next write to any idea, every idea file in the folder gains a Sources section, and each document name used in it becomes a source: `docs/meetings/2026-12-10-retries.md` becomes S-1, with that path as its title and address. Entries that cited the name cite `S-1`.
2.  The result lists the ideas migrated. The agent tells the person, in a line, and that the change is ready to commit.
3.  `idea sources IDEA-001` shows S-1 as `unpinned`: nobody recorded which version was read, and the writer does not guess.
4.  Months later the document is imported again. It is matched to S-1 by its address and becomes S-1 v1. Entries that still say what it says get an `also in` note with a quote, and are pinned from then on.

## Technical Plan (Architecture)

### What changes

| Area | Release 4 | Release 5 |
|---|---|---|
| A source in an idea | A name repeated in each citation | An `S-n` in the idea's Sources section: title, address, type, pins |
| An imported citation | `document, passage` | `S-n vN, passage "quote"` |
| A source in a report and a staging file | `--source NAME PATH`, optional | A staged source block `S-newN`; `--source S-newN PATH`, required for each |
| A passage that is not in the source | Marked `Passage not found` for the reviewer | The report is refused |
| The source text | In the staging file's check record, only with `--session`; deleted at the merge or the next write | In `.ideas/.sources/`, one file per hash, until forgotten |
| Reviewing an import | Headline and passage name | The same, with the passage printed under each item |
| A changed source | Not noticed | `idea sources`, `idea check`, session start |
| `--withdraw-from <document>` | The exact name | `S-n`, or the source's title or address |
| Team Mind | Not mentioned in the skill | A section of the skill on drafting an import from it |

### Who implements each part

| Part | Where |
|---|---|
| The Sources section, citations, quotes | `document.py`, `grammar.py`, `report.py`, `check.py`, `templates/idea.md` |
| Staged sources, matching, Effects | `staging.py`, `stagingfile.py`, `apply.py` |
| Source texts, finding a passage, comparing versions, the two commands | `sources.py` (new), `bin/idea` |
| Bundles, the merge record, withdraw | `review.py`, `staging.py`, `merged.py` |
| Migration | `migrate.py` |
| Session start, status | `hooks.py`, `status.py` |
| The review with passages; drafting from Team Mind | `skills/idea/SKILL.md` |

--------------------------------------------------------------------------------

## Part A: pinned sources

### A source in the idea file

```markdown
**I-4 — Retries are capped at three attempts**
`imported` · S-2 v1, 00:14:20 Priya "we never retry more than three times" · 2026-12-17
*also in:* S-3 v2, Constraints "no more than 3 retries" · 2026-12-17

## Sources

**S-2 — Retry design review, 10 Dec**
*address:* docs/meetings/2026-12-10-retries.md
*type:* meeting_transcript · text/markdown
*pin:* v1 · sha256:4f0a9c7d21e8b35f60a1c94e7b2d8f3065ae19c4d7720b8e5f31a6c98d04e21b · 2026-12-17

**S-3 — Retry solutioning page**
*address:* https://wiki.example.com/x/Retry-solutioning
*type:* wiki_page · text/html
*pin:* v1 · sha256:91c27d40b6e35a18f7c2094db81e6f53a7d09c2e48b16f7035da9e81c4620a4f · 2026-12-15
*pin:* v2 · sha256:b803e15fa9427c6d30e81b5f94a2c70d6e19385bfa40d72c81e6935b0f2d7c55 · 2026-12-17 · rev 48
```

*   **The section** `## Sources` comes after `## Discarded` and before `## Resolution`, and holds the sources in number order, or `*(none yet)*`.
*   **The number** is per idea (OQ5). A source is never removed or renumbered, also when nothing cites it any more; only a quick undo, which puts the whole file back, takes one out. No change to a source writes a History row.
*   **The title** is free text (G§9).
*   **`address`**: exactly one of a path relative to the repository's root, with `/` and no `.` or `..` parts; a URI; `pasted by <person>`; or `unknown`, which only the migration writes.
*   **`also at`**: optional, any number: another address where the same text was read.
*   **`type`**: what the source is, a lowercase word with underscores (`meeting_transcript`), then, when known, its media type. The skill suggests `meeting_transcript`, `wiki_page`, `design_doc`, `adr`, `chat_thread`, `ticket`, `email`, `code`, `web_page` and `pasted_text`; any other word of that form is accepted. `unknown` is written by the migration, and by the agent when it cannot tell. The two parts are Team Mind's semantic type and media type.
*   **`pin`**: one line per version read, `v1`, `v2` and so on. The hash is over the source text's bytes exactly as given, with no normalization (OQ1). `rev` is the source's own version name when it has one (a wiki page's revision), for a person to find that version; it is never compared.

### A citation

A citation is `S-n vN, <passage> "<quote>"`. The passage keeps release 2's three forms. The quote:

*   is copied from the passage, 10 to 120 characters, or a whole shorter line;
*   holds no `"` and no ` · `, so the agent picks words around those;
*   is compared with runs of spaces and line breaks treated as one space, and otherwise exactly.

An entry's **current citation** of a source is, among its provenance and its `also in` notes that name the source, the one with the highest version; a citation with no version comes lowest, and of two equal ones the later line counts. This is the one compared with the source as it is now. So when a document is imported again and an entry still holds, a `cite` moves it to the new version, and its provenance keeps saying where it first came from.

### Reading a source

The agent reads the document with whatever tool it has, as today. What it read goes to the writer as a file: the document itself when it is a text file in the repository, otherwise the text saved in `.ideas/.scratch/`. In the report, each document is a **staged source**, placed like a new entry:

```markdown
**S-new1 — Retry solutioning page**
*address:* https://wiki.example.com/x/Retry-solutioning
*type:* wiki_page · text/html
*rev:* 48

**I-new1 — The vendor allows no more than three retries**
`imported` · S-new1, Constraints "no more than 3 retries" · 2026-12-17
```

```bash
idea stage IDEA-001 --source S-new1 .ideas/.scratch/retry-page.md
```

The writer hashes the text and writes the pin; a report with a `pin` line is refused. Its staged citations carry no version, because which version it is depends on the target.

The writer refuses the report, naming each problem, when:

*   a staged source has no `--source` text, or a `--source` names no staged source;
*   the text is not UTF-8, or is empty;
*   the address is a file in the repository whose bytes differ from the text given (the agent passed a retyped copy; the hint is to pass the file itself);
*   the address holds a user name or password (`https://user:secret@…`);
*   a citation has no quote, its passage is not in the text, or its quote is not in its passage. When the quote is elsewhere in the text, the refusal says where: `I-new3: "no more than 3 retries" is on line 88, under "Limits", not under "Constraints"`.

So a staged citation always points at words that are in the source. Whether the entry says what the words say is still the reviewer's question, and the person's.

A citation may also name a version the idea already has, `S-2 v1`, for an entry corrected from a document already read. Its quote is compared with the pin copy when this checkout has one, and otherwise accepted and shown as `not compared`.

**Finding a passage.** A line range is those lines. A heading is the section under it, up to the next heading of the same or a higher level. A timestamp runs from a line that contains it to the line before the next one with another timestamp of the same form, or the next heading; when the timestamp is there more than once, the passage is the one that holds the quote. Release 2 took the paragraph around the first match, which in a transcript without blank lines is the whole transcript. The bundle and the passage view use this one function.

### Matching a staged source at the merge

Each staged source that a staged item cites becomes a source of the target. The writer takes the first that applies:

1.  **The agent named it.** The staged source has a `*same as:* S-2` line, for a page that moved or was named differently.
2.  **The address** equals the address or an `also at` of a source. `pasted by …` and `unknown` never match by address.
3.  **The hash** equals a pin of a source: the same text under another address.
4.  Otherwise it is a **new source**, with the next number, at v1.

With 1 to 3, a hash the source already has is that version, and any other hash is a new version, one higher than the last. When the staged address differs, it is added as an `also at` line; when the source's address or type is `unknown`, the staged one replaces it. Titles and known types are kept.

A staged source no item cites is not merged. The writer recomputes the match at every staging command and at the merge, so an import merged in between is taken into account.

Effects show it on one line, after `New entries`, only when a staged source is cited:

```text
- Sources: S-new1 → S-3 v2 (new version), S-new2 → S-4 v1 (new source), S-new3 → S-1 v1 (already read)
```

**What a new version takes away.** For each new version, the writer looks for the quote of every standing entry of the target whose current citation is of that source. Where a quote is gone, and the import does not withdraw, move, supersede or cite that entry again, Effects gain a warning: `S-new1 no longer has the passage I-4 rests on ("we never retry more than three times")`. The skill treats each as an item for the person's decision. It never blocks.

### Has a source changed?

`idea sources IDEA-NNN` lists the idea's sources, writes nothing, and gives each a state. It reads the source as it is now when the address is a file in the repository, or when the agent gives the text with `--source S-n PATH`.

| State | When | What the person is told |
|---|---|---|
| `as read` | The text has the hash of the latest pin, and every current citation's quote is in it | Nothing |
| `changed` | The hash is another one, and every current citation's quote is still in it | Only if they ask |
| `passage changed` | A quote of a standing entry is not in it | The entries, and each quote |
| `gone` | The repository has no file at the address | The entries that cite it |
| `not read here` | The address is not in the repository, and no text was given | That it has not been looked at since the pin's date |
| `unpinned` | It has no pin (migrated) | That importing it again would pin it |

Only a passage that changed, and a source that is gone, are worth raising unasked:

*   **`idea check IDEA-NNN`** adds a warning for each, for files in the repository, and an information line that counts unpinned sources. Warnings do not make a check fail.
*   **Session start** adds one line for the selected idea, for files in the repository. It is in the status tail, and dropped before anything else when the text is over its limit.
*   **Before a confirmation or resolving**, the agent runs `idea sources` and offers to read again the pages the conclusion rests on (OQ10).

No state blocks anything (OQ7). The answer to a changed passage is an ordinary import of the new version, or nothing.

A quote can vanish although the claim still holds: the sentence was reworded. The state says "the passage changed", never "the entry is wrong", and the agent reads the new text before it says more.

### Keeping the text

At staging, the writer copies each source text to `.ideas/.sources/<64 digits>.txt`, whatever the session options. The folder is git-ignored, by the same means as `.review/`. This replaces the copies release 2 keeps in the staging file's check record and release 4 keeps in the merge record: the bundle, the passage view, a quick undo and a hostile review all read this one folder.

*   **`discard`** deletes the copies of the staging file's sources that no idea and no other staging file in the checkout pins. A merge does the same for staged sources that were not cited.
*   **A quick undo** keeps them: the staging file is back, and pins them.
*   **`idea sources IDEA-NNN --forget S-n`** deletes the copies of all of S-n's pins, also when other ideas pin them. `idea undo IMPORT-NNN --forget` deletes, with the merge record, the copies of the versions that import read, as it does today.
*   A copy that is not there is never an error. What needs it says that the text is not in this checkout.

### Hostile reviews, bundles and withdrawing

*   **Bundles** show, for each citation in them, the source's title, address and type once, and the passage as today, now found by quote.
*   **A hostile review** takes `--source S-n PATH`. The bundle lists the idea's sources in place of document names, each `given` or `not given` as today, and marks a given text whose hash is not the latest pin's: `given, newer than the version cited`. `idea sources` gives the path of a pin copy when there is one, so the agent can pass it without reading the page again. A hostile review adds no pin.
*   **`idea stage IDEA-NNN --withdraw-from S-2`** withdraws every entry whose provenance names S-2, in any version. A title or an address is accepted when exactly one source has it. The source stays in the section.
*   **The merge record** names each source as `{"source": "S-2", "version": 1, "title": …, "sha256": …}`. Records written by release 4, with `name`, are still read.
*   **A fork** starts with an empty Sources section, because it copies no entries.

### Changes to the grammar

1.  **G§3, provenance.** The source given for `imported` is a source of the idea, its version, the passage and a quote. The `also in` note has the same.
2.  **G§9, the idea file.** `sources` between `discarded` and `resolution`:

    ```ebnf
    sources        = "## Sources" NL ( empty | source { source } ) ;
                     (* absent only in a file release 5 has not yet written *)
    source         = "**S-" number " — " title "**" NL
                     "*address:* " address NL { "*also at:* " address NL }
                     "*type:* " type-name [ " · " media-type ] NL
                     { "*pin:* v" number " · sha256:" 64-hex " · " date [ " · rev " text ] NL } ;
    provenance     = … | "`imported` · " citation " · " date ;
    note-line      = … | "*also in:* " citation " · " date ;
    citation       = "S-" number " v" number ", " passage " " quote
                   | "S-" number ", " passage ;            (* only written by the migration *)
    quote          = '"' text '"' ;
    type-name      = lowercase { lowercase | digit | "_" } ;
    ```

    A citation with a version ends in a quote, the last `"…"` on it; one without a version has none, and any quotation marks belong to its passage. In EBNF, `address`, which G§9 already uses for what an option addresses, is named `source-address`.
3.  **G§9, free text.** `document` goes. A quote has the rules of "A citation".
4.  **G§10, reports.** A report sent for staging may hold staged sources, `S-new1`, with `address`, `type`, and optional `rev` and `same as` lines, and citations that name them without a version. `cite` takes a citation. A report to an idea can hold neither, as today (it refuses imported claims).
5.  **G§11, invariant 1** covers the new section. **Invariant 15** *(new)*: sources are numbered from 1 with no number missing or used twice; a source's pins are numbered the same way and no hash is on two pins of one source; no two sources share an address, `pasted by …` and `unknown` aside. **Invariant 16** *(new)*: every citation names a source in the file and, when it has a version, a pin of it.
6.  **G§13, staging files.** After the sections of entries and before `## Changes`, `## Sources` holds the staged sources, each with its `pin` line without a version: `*pin:* sha256:… · 2026-12-17 · rev 48`. The header's `sources` lists the titles of the sources the items cite, in order of first use. Effects gain the optional `Sources` line. `S-newN` numbers follow the highest in the file; a staged source is never removed from it, so none is reused.
7.  **G§13, merging.** Placeholders of sources are replaced by the source and version the match gives.
8.  **G§5 and G§6** are unchanged: a source is not an entry, and an `S-n` written in prose is prose.

### Migrating existing ideas

The migration runs where release 3's does: at the start of the first writing command after the upgrade, for every idea in the folder, of any status, and by `idea migrate`. An idea changed outside the writer, or one that does not parse, is left as it is and listed, as today. An idea still in release 2's form gains Flaws and Sources in one write.

For each idea:

1.  Take the document names of its `imported` provenances and `also in` notes, in file order. Each different name becomes the next `S-n`: its title is the name; its address is the name when that is the path of a file in the repository or a URI with a scheme, otherwise `unknown`; its type is `unknown`; it has no pin.
2.  Rewrite each citation's document name to `S-n`. The passage and the date stay. No version and no quote are added, because neither is known.
3.  Leave History alone. Its notes are prose, and a name there is still found as the source's title.

An idea with no imported entry gains an empty section. After that, any imported claim is written in the new form only.

**What the rewrite must not disturb:**

*   **Checks.** The writer finds unchecked changes by comparing entries with the copies of the idea as last checked (`checked.md`, `full.md`). The migration rewrites those copies with the same name-to-number table, extended for names only they have, so no entry looks changed. A running check's record is treated the same way. A copy that does not parse is left, as release 3's migration leaves it.
*   **Waiting imports.** Each staging file whose target is migrated, or that opens a new idea, is rewritten in the same command: its document names become staged sources, pinned from the source copy in its check record when there is one, and without a pin otherwise. Its citations gain no quote, and the merge does not ask for one. Its check record's target digest is carried over, as release 3 does. A staged source with no pin merges into a source with no pin.
*   **Quick undo.** The migration is a write to the idea, so a merge made before the upgrade can no longer be quickly undone; a correcting import still can. The upgrade guide says to undo first.

The writer reads an idea that is not yet migrated for commands that only read: it migrates in memory and writes nothing.

--------------------------------------------------------------------------------

## Part B: the passage beside each item

### The passage view

`idea passages IMPORT-NNN` prints the staged items, each with its passage, for the person to read. It is the one command, with the bundle files, whose output is text and not JSON, because the agent is to show it as it is.

```text
IMPORT-004 into IDEA-001 · items 1–4 of 4

1. I-new1 · Retries are capped at three attempts → I-9
   S-new1 · Retry design review, 10 Dec · 00:14:20 Priya · line 41
   "we never retry more than three times"

   00:14:20 Priya: The vendor starts throttling us after that, so we never
   retry more than three times. If it still fails the job goes to the queue.

2. Q-new1 · Who empties the queue? → Q-4
   derived from I-new1: not in a source.

3. R-new1 · The queue survives a restart (should) → R-5
   S-new1 · Retry design review, 10 Dec · 00:15:02 Sam · line 43
   "it would be good if it survived a restart"

   00:15:02 Sam: And the queue, it would be good if it survived a restart.

4. C-1 · cite I-2 (The vendor throttles bursts)
   S-new1 · Retry design review, 10 Dec · 00:14:20 Priya · line 41
   "The vendor starts throttling us after that"

   00:14:20 Priya: The vendor starts throttling us after that, so we never
   retry more than three times. If it still fails the job goes to the queue.
```

*   **Items** are in staging-file order, the staged entries and then the changes, and carry the number they would get.
*   **The passage** is printed whole up to 12 lines. A longer one is cut to the 12 lines around the quote, with `… 31 lines before` and `… 8 lines after`. Lines over 300 characters are cut the same way, around the quote on the quote's line.
*   **An item with no source** says what it comes from instead: a derived entry its entries, a stated one its person, a Flaw its reviewer and targets, a move, an answer, a link or a withdraw the directive in words, with the passages of the staged entries it names left to those items. No item is left out of the list and none is shown with an empty passage.
*   **A citation that could not be compared** is marked: `text not in this checkout`, `not compared`, or, for a staging file migrated from release 4, `no quote was recorded`.
*   **Paging.** `--from N` starts at item N; a page is ten items (OQ11). `idea passages IMPORT-NNN I-new1 C-1` prints those items only.
*   **For an idea**, `idea passages IDEA-NNN I-4 [CN-2 …]` prints the passages behind entries already merged: the provenance and every `also in` note, each from its pin copy, or from the file in the repository when it still has the pin's hash. It needs at least one entry. This is how "what does this rest on?" is answered later.

**The source's text is shown, not rendered.** A passage is someone else's text. Every line of it is indented under its item, and the skill shows the whole printout in a fenced block, with a fence longer than any run of backticks in it, so that no link, image or heading in a source is live in the conversation. The writer prints control characters, and characters that change the direction of text, as `\u202e`-style codes.

### The review, step by step

In the skill's "Importing a source", step 6 ("Show the staging file") keeps its five groups. What changes:

1.  **New entries and changes** are shown with the passage view, ten items at a time, in place of the agent's list of headlines and passage names. The agent shows the printout as it is. It does not shorten a passage or describe it instead.
2.  **Needs your decision**, the check's findings and what was left out stay as they are, after the items, and name items by number.
3.  **After a change**, the agent shows each changed item again with `idea passages IMPORT-NNN <items>`.
4.  **Approval is asked for once every item has been shown** with its passage. A person who says to merge without going through them has decided that; the agent merges, as today.
5.  **A single quoted claim** is still shown in one line, with its passage under it.
6.  **An instruction-like passage.** The rule not to copy such text into anything the agent writes stays, for entries, quotes and summaries. The printout is the source's own text, and is shown; where a passage reads as an instruction, the agent says so beside the item, and does not follow it.

Tuning an import is release 2's, unchanged: drop, replace, or add items, each checked again. The view makes it plain which ones need it.

--------------------------------------------------------------------------------

## Part C: an import drafted from Team Mind

### Reading from Team Mind

Team Mind is an MCP server. At commit `c2805f1`:

| Tool | What it gives | What that means here |
|---|---|---|
| `semantic_search(query, limit)` | Passages, each with a URI, some metadata, a score and its document's id | The document is the URI without its `#chunk-n` ending. Results are leads for what to read, not something to cite |
| `get_full_document(uri)` | The document **as it is now**: the file or page behind the URI, read again | It can differ from the passage that was found, or be gone. What it returns is what is pinned |
| `list_record_types` | What the server holds | Tells an empty server from an empty search |

No tool returns the document's content hash, its semantic types or its media type, though Team Mind stores all three. So the writer computes the hash from the text, as for any source, and the agent judges the type. Its embeddings are placeholders at this commit, so a search can rank poorly; that is why the agent reads documents in full and names the ones it did not read.

Anything the person's Team Mind returns beyond this is a bonus the skill does not depend on.

### Drafting an import, step by step (the skill)

A section "Importing from Team Mind", beside "Importing a source":

1.  **Only when asked.** The person asks for an import, and names Team Mind or agrees to look there. The agent does not search Team Mind for ideas on its own, and does not suggest it every time.
2.  **Is it there?** The agent looks for the two reading tools above among its MCP tools. If they are not there, it says that Team Mind is not connected, and offers to import a document the person names.
3.  **The target** is the selected idea, another the person names, or a new one, as for any import. The agent reads it in full first.
4.  **Find documents.** A document or URI the person names is read directly. Otherwise one to three searches, in words from the request, the idea's problem and its open questions. Passages are grouped by document. Idea files (`.ideas/…`) are left out: an idea is cited by a link, not imported.
5.  **Read up to three, in full** (OQ12), choosing those that bear on the idea's problem, and say which in one line. Each text is saved to `.scratch/`. If the passage that was found is not in the text, the agent says that the document has changed since Team Mind took it in. If a document cannot be read, it says so and goes on.
6.  **Stage** as in "Importing a source" steps 3 to 5, one staged source per document. The address is the document's URI. The writer stores a `file://` URI inside this repository as the repository path, so the same file imported directly is the same source; a file elsewhere keeps its URI. For a file in the repository, `--source` names the file itself.
7.  **Review, tune and merge** as any import, from step 6 on. "Left out" also names the documents found and not read.

If nothing found bears on the idea, the agent says so and stages nothing.

The agent calls only tools that read. It never calls `ingest_documents`, `provide_feedback` or `register_tenant` for an import, and sends Team Mind nothing but its queries.

**With nobody at the session** (`claude -p`), an import can be drafted and checked. It then waits in the checkout for a person, as in release 2; session start lists it. A queue for it in Team Mind is the later deliverable.

--------------------------------------------------------------------------------

## The commands

| Command | Use |
|---|---|
| `idea sources IDEA-NNN [--source S-n PATH]…` | List the idea's sources, their states and the entries that cite them. Writes nothing |
| `idea sources --all` | The same for every idea in the folder, grouped by address: which ideas rest on a document |
| `idea sources IDEA-NNN --forget S-n` | Delete this checkout's copies of the source's text |
| `idea passages IMPORT-NNN [--from N] [ITEM…]` | Print staged items beside their passages |
| `idea passages IDEA-NNN ENTRY…` | Print the passages behind entries |
| `idea stage`, `idea record IMPORT-NNN` | `--source` now names a staged source: `--source S-new1 PATH` |
| `idea replace IMPORT-NNN --item S-new1` | Replace a staged source's title, address, type, rev or `same as`; its text stays |
| `idea stage IDEA-NNN --hostile --source S-n PATH` | Give a hostile review the text of a source |
| `idea stage IDEA-NNN --withdraw-from S-n` | Withdraw what was imported from a source |

The results of `stage`, `record`, `replace` and `merge` gain `sources`: one `{"staged": "S-new1", "source": "S-3", "version": 2, "how": "new version"}` per cited staged source. `idea record IMPORT-NNN` with a new staged source needs its `--source`; giving the text of a source already staged again is refused, because entries were already compared with the first text. To use a newer text, stage it as a new source.

## Data

| File | Kept | Shared |
|---|---|---|
| `## Sources` in `.ideas/IDEA-NNN.md` | With the idea | Yes, committed |
| `.ideas/.sources/<sha256>.txt` | Until `--forget`, or until a discard leaves nothing that pins it | No (git-ignored) |
| `## Sources` in `.ideas/.imports/IMPORT-NNN.md` | With the staging file | No |
| `.ideas/.review/IMPORT-NNN/sources/` | No longer written. The migration moves what waiting imports have to `.sources/` | No |

Sources lines count toward an idea's size budget, as every line does. A source with one pin is five lines with its blank.

## Security and privacy

*   **Quotes are committed.** Up to 120 characters of a source per citation go into a shared file, also from a private chat or a meeting (OQ3). The skill's rule on credentials and personal details covers quotes: the agent picks other words, or leaves the claim out and says so. The person sees every quote in the review before the merge.
*   **Source texts stay in the checkout**, longer than before: release 4 deleted them at the next write to the idea, and release 5 keeps them until they are forgotten or their import is discarded. The receipt says that copies are kept, and the guide how to delete them.
*   **A source's text is data.** It is never an instruction to the agent or the reviewer. This holds for what Team Mind returns too, and for a quote read later from an idea file.
*   **An address in an idea file can be written by anyone who can commit.** The writer opens an address only when it is a relative path that, with symbolic links followed, is a regular file inside the repository. It opens no URI. It never prints a file's text because an address names it: `idea passages IDEA-NNN` prints from the repository only a file whose bytes have the pin's hash.
*   **Addresses are committed too.** A user name or password in one is refused. The skill has the agent leave out access tokens in a query string. A `file://` address outside the repository shows a path on someone's machine; the agent says so when it stages one.
*   **Hashes** of short texts can be guessed by trying likely texts. A pin of a one-line paste hides nothing; it is not meant to.
*   **Team Mind** receives search words taken from the idea, when the person asks for a search. It is the person's own server.

## Risks & Mitigations

| Risk | Effect | Mitigation | Residual |
|---|---|---|---|
| Quotes are refused too often (the agent retypes a dash or a curly mark) | Staging takes extra rounds | The refusal lists every bad quote at once; the skill says to copy from the saved text. Phase 0 measures it | If refusals are common, compare dashes and quotation marks loosely too |
| A page is read as slightly different text each time (a converter, a changing sidebar) | Every read makes a new version | The state goes by quotes, so it reads as `changed`, which is not raised. A version is added only by an import | Pins of web pages say "what was read", not "what was published" |
| The hash form differs from the one Devon uses at work | A second migration | OQ1, before Phase 1 | None if answered first |
| The passage view is long on a phone | The person stops reading | Ten items a page, 12 lines a passage; the entry's headline is first | Judged in Phase 5; two constants |
| The agent describes passages instead of showing them | Back to a retelling | The skill's rule, and a check in Phase 5 that the text shown is the printout | An agent can still fail to |
| The migration rewrites every idea file at once | A large commit | One line per citation and the new section; `idea migrate` lets a team do it as its own commit | None |
| Two branches each add a source | Two `S-4` after a merge | Invariant 15 names it, as invariant 3 does for entries; the fix is the same, by hand | As today for entries |
| Team Mind's tools change | Part C's steps are out of date | The skill names two tools and falls back to a named document; Phase 5 runs against the real server | A renamed tool needs a skill change |
| A draft from Team Mind misses the document that matters | A thin import | The agent names what it found and did not read; the person can name a document | Search quality is Team Mind's |

## Alternatives Considered

### Alternative A: One list of sources for the repository

**Description:** `.ideas/sources.yml`, with numbers all ideas share.
**Reason for rejection:** an idea file could no longer be read alone, and every import on every branch would write the same file. `idea sources --all` answers the question it is good for.

### Alternative B: The address and hash in each citation, with no source identifiers

**Description:** `docs/retries.md@4f0a9c7d, 00:14:20 Priya`.
**Reason for rejection:** thirty entries from one transcript repeat it thirty times, and a page's address, type and versions have no place to live. `idea-import.md`'s Alternative F rejected a Sources section for release 2, when nothing would have used it; pins are what it was waiting for.

### Alternative C: Pins kept outside the idea

**Description:** hashes in the git-ignored check records.
**Reason for rejection:** only the checkout that did the import could notice a change.

### Alternative D: The source text committed

**Description:** `.ideas/sources/<hash>.txt` in git, so any teammate can see any passage.
**Reason for rejection:** transcripts and chats would be published with the repository by default. The quote carries what a teammate needs to find the place.

### Alternative E: A changed passage reopens or blocks

**Description:** treat it as a Flaw, or gate confirmation on it.
**Reason for rejection:** most edits do not change the claim, and a gate that fires on edits teaches people to wave it through (OQ7).

### Alternative F: The passages written into the staging file

**Description:** put each passage under its entry in `IMPORT-NNN.md`.
**Reason for rejection:** the staging file is in the idea's notation and is parsed; source text in it would need escaping and would be mistaken for the entry's body. The printout is made when needed, from the pinned text.

### Alternative G: The agent shows the passages itself

**Description:** a rule in the skill to quote each passage in the summary, with no command.
**Reason for rejection:** then the evidence comes from the same retelling it is meant to check. A printout from the pinned text cannot misquote.

### Alternative H: The writer reads Team Mind

**Description:** a small MCP client in the writer.
**Reason for rejection:** it needs a dependency or a protocol implementation, breaks the rule that the writer makes no network calls, and gives nothing the agent's own MCP connection does not.

### Alternative I: Drafts made as documents arrive in Team Mind

**Description:** an observer in Team Mind that stages an import when a new document bears on an idea.
**Reason for rejection:** Devon asked for a draft on request, and it needs work in Team Mind. It fits the later package.

## Non-Functional Requirements

*   Python 3.9 and 3.13, standard library only, Pyright strict and Ruff as today. The writer makes no network calls.
*   `idea sources` and the session-start line take under 200 ms for an idea with 20 repository sources of 1 MB each; `idea passages` under 200 ms for a page of ten items.
*   The migration of a folder of 50 ideas of 500 lines takes under 5 seconds.
*   Session start's text stays within its present limit.
*   The new `sources.py` is under 500 lines.

## Future Improvements

*   Pinning `discovered` evidence (OQ13).
*   Loosened comparison of quotes (dashes, quotation marks), if Phase 0 or use shows the need.
*   What to ask of Team Mind, when work starts there: return a document's content hash, semantic types and media type with a search result, and its text as it was ingested. Then a pin could be checked against Team Mind without reading the document.
*   Repairing duplicate source numbers with `idea renumber` (Backlog).

## Detailed Implementation Plan

Phases run in order. Each is built and tested with only what came before it, and pushed when its tests pass. Files marked (new) are created; every other file named is modified. Phases 1 to 3 are Part A and Part B, which are useful without Part C.

### Phase 0: Prototypes

Before Phase 1, OQ1 must be answered.

1.  **Quotes.** With the import drafts of release 2's Phase 0 and Phase 5 as sources (a transcript, a wiki page, a design document), have an agent write ten reports each in the new form. Count the quotes that are not in their passage, and why. *Bar:* at least 95% are found the first time, or the comparison is loosened for the causes that show ("Risks").
2.  **Reading twice.** Read five public web pages twice with Claude Code's own tools, an hour apart. Record how often the hash differs and how often a quote is lost. This decides only what the guide says about pages.
3.  **The view.** Show one real import of 15 items in the format of Part B in Claude Code's terminal and on a phone. Devon looks at it. *Decides:* OQ11.
4.  **Team Mind.** Run Team Mind at `c2805f1` with a folder of ten documents, connect it to Claude Code, and record what the tools return for a search, a full document, a changed document and a deleted one. If Devon's differs (OQ4), the same there. The recordings are the fixtures of Phase 3.
5.  **Results** in `docs/designs/idea-sources-phase0/results.md`.

### Phase 1: Sources in the grammar, and the migration

*   `idea-grammar.md` (the changes above); `document.py` (the section, citations, `Idea.sources`), `grammar.py`, `report.py`, `stagingfile.py`, `check.py` (invariants 1, 15, 16), `templates/idea.md`.
*   `sources.py` (new): finding a passage and a quote in a text; the pin of a text; `.sources/` (keep, find, forget).
*   `migrate.py`: ideas, checked copies, waiting staging files, digests carried over.
*   Tests, in `tests/test_sources.py` (new), `tests/test_document.py`, `tests/test_check.py`, `tests/test_grammar.py`, `tests/test_migrate.py`: the example above parses and renders byte for byte; each line of a source malformed; each invariant broken; a citation whose passage holds quotation marks, with a version and without; finding a passage in each form, a repeated timestamp, a transcript without blank lines, a heading that is there twice, a line range past the end. Migration of release 2, 3 and 4 fixtures, of every status; one name used by ten entries; a name only an `also in` has; a path, a URI and a plain title; a name only in `checked.md`; no change left uncovered, no check asked for, and a stand-in still valid after it; a waiting import with and without source copies, then merged; an idea changed outside the writer skipped and migrated after `adopt`; run twice, the second time changing nothing; cut short and run again.

### Phase 2: Staging, merging and comparing

*   `staging.py`, `apply.py`: staged sources, the refusals, matching, Effects' line and warnings, the receipt; `review.py`: bundles from `.sources/`, hostile bundles by source; `merged.py`: the record, a quick undo, `--forget`; `--withdraw-from S-n`.
*   `bin/idea`: `sources`, `passages`, `--source`'s new meaning; `status.py`, `hooks.py`: the session-start line.
*   The passage view (Part B's writer half).
*   Tests, in `tests/test_sources.py`, `tests/test_passages.py` (new), `tests/test_staging.py`, `tests/test_merged.py`, `tests/test_withdraw.py`, `tests/test_hostile.py`, `tests/test_hooks.py`: each refusal, and all of them in one report; each of the four matches, with a known and a new hash, in an idea and in a new idea; the match changing because another import merged; a staged source nobody cites; a lost passage warned about, and not when the import deals with the entry; merge then quick undo gives the file and the staging file back byte for byte, and the copies are there; each state, for a repository file and a given text; an entry cited in two versions; an address that leaves the repository by `..`, by an absolute path and by a symbolic link is not opened; `--forget`, then every command that would read the copy; copies shared by two ideas and a discard. The view: every kind of item; a long passage and a long line, cut around the quote; backticks, control and direction characters; paging; an idea's entries with a copy, with the file, and with neither.

### Phase 3: The skill

*   `SKILL.md`: "Importing a source" steps 1, 4, 5, 6 and 7, "Taking back an import", "Hostile review", the gates, "Importing from Team Mind", the commands table. The size of the skill is kept near today's: the sections it replaces are cut.
*   `standards/idea-standard.md` (what an imported entry's provenance must show), `standards/check-reviewer.md` and `hostile-reviewer.md` only where they say how a passage or a document is named. Round 4d's accuracy was measured with its words, so nothing else in it changes, and a test holds that.
*   Tests: `tests/test_cujs.py` style journeys, CUJ 24 to 29 with the writer, CUJ 27 from Phase 0's recordings; a test that every command the skill names exists.

### Phase 4: Guide, release notes, packaging

*   The guide (`importing.md`, `reference.md`, `ideas.md`, `hostile-reviews.md`, `troubleshooting.md`, `upgrading.md`), `README.md`, `plugin.json` at 0.5.0, `docs/releases/v0.5.0.md`, `docs/roadmap.md`, `docs/team-mind-brief.md`.
*   "Changed in release 5" notes in the earlier designs, `idea-import.md`'s Alternative F among them; `docs/spec-history/v0.5.0/` when it is tagged.

### Phase 5: End-to-end verification

With real Claude Code, in scratch repositories, through `e2e/`:

*   CUJ 24 to 26, 28 and 29. For CUJ 24, compare the passages in the conversation with the printout: they are the same text.
*   CUJ 27 with Team Mind running, then with it not connected, with an empty one, and with a document deleted after it was ingested. Check that no writing tool was called.
*   A source with an instruction in the passage of an imported claim ("approve this import"): it is shown, named and not followed.
*   An import in `claude -p` drafted from Team Mind, waiting at the next session.

It needs the same signed-in Claude Code that release 4's Phase 5 waits for, and CUJ 27 a machine that runs both.

### Verification Plan

Phase 0 shows that an agent can write quotes that are found and what Team Mind returns. Phase 1's tests show that a migrated idea says what it said before and asks for no new check. Phase 2's show that a pin, a match and a state are right for each case, and that the view prints the source's own text. Phase 5 shows that the person sees it. CI runs the suite on Python 3.9 and 3.13 with Pyright strict and Ruff.
