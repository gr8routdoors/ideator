# Idea release 5: pinned sources, the passage beside each item, and imports drafted from Team Mind

*   **Author:** Devon
*   **Status:** Draft, not built. Reviewed twice with the vendored EGM reviewers and a hostile reader, a third time in the sections added on 2026-12-26, and fixed after each round ([`idea-sources-reviews/consolidated_review_report.md`](idea-sources-reviews/consolidated_review_report.md)). The scope is Devon's (2026-12-22 to 2026-12-26). The design picks marked **proposed, not decided** are recommendations until Devon answers them ("Open Questions").
*   **Date:** 2026-12-26
*   **Target:** plugin version 0.5.0, tag `v0.5.0`
*   **Builds on:** [`idea-undo-and-reviewers.md`](idea-undo-and-reviewers.md) (release 4), [`idea-hostile-review.md`](idea-hostile-review.md) (release 3), [`idea-import.md`](idea-import.md) (release 2), [`idea-plugin.md`](idea-plugin.md) (release 1), and [`idea-grammar.md`](idea-grammar.md), the normative grammar. "G§n" names section n of the grammar. When this release is built, those documents get "Changed in release 5" notes where it changes them, as earlier releases did.
*   **Brief:** [`idea-sources-brief.md`](idea-sources-brief.md)
*   **Team Mind facts this design relies on:** read in Team Mind's code at commit `30c911f` (its main branch) on 2026-12-26 ("Reading from Team Mind").

--------------------------------------------------------------------------------

## Overview

Release 5 has three parts, built in this order.

**Part A: pinned sources.** Today an imported entry names its source in free text, such as `docs/meetings/2026-12-10-retries.md, 00:14:20 Priya`. Nothing says which version was read, where a page called "Retry solutioning" lives, or whether it still says the same. Each idea gets a **Sources** section. A source there has an identifier (`S-2`), a title, an address, a type, and one **pin** per version that was read: the SHA-256 of its text, with the date. An imported entry cites `S-2 v1`, the passage, a short quote from it, and a fingerprint of that passage. From that the writer can tell when a source has changed, which entries rested on words that are no longer there and, more quietly, which rested on a part that has been edited around their words. It says so. It rewrites nothing and blocks nothing.

**Part B: the passage beside each item.** When the person reviews an import, each proposed entry is shown with the passage it came from, printed by the writer from the text that was pinned. For a text file the writer read that text itself. For a page, a PDF or pasted text it is what the agent gave it, and the printout says so. This holds for every import. The review itself does not change: items are kept, dropped, replaced or added one by one, and nothing is merged without the person's approval.

**Part C: an import drafted from Team Mind.** When the person asks for it in Claude Code, the agent searches Team Mind through its MCP tools, reads the documents that bear on the idea, and stages an import from them. From there it is an import like any other, with pins from Part A and passages from Part B. The writer gains nothing that knows about Team Mind; this part is a section of the skill and its tests. It depends on one thing outside this repository: at the commit this was written against, Team Mind's search is a stand-in that does not find documents by what they say (OQ4). Parts A and B do not depend on it.

No change is made in Team Mind.

### Background: releases 1 to 4 in brief

The four designs and the grammar are authoritative; this is a summary.

*   **An idea** is one Markdown file, `.ideas/IDEA-NNN.md`: a problem and numbered **entries** (requirements, assumptions, questions, options, insights, conclusions, risks, Flaws, discarded). Each has a headline, a **provenance** (where it came from), an optional body, and a **tail** of links and dated notes. Every change goes through the **writer**, `bin/idea`, a Python program with no dependencies that makes no network calls. A change is a **report**: new entries and one-line **directives** (G§10).
*   **Imports** (release 2). The agent reads a source and stages what it found in a **staging file**, `.ideas/.imports/IMPORT-NNN.md`: proposed entries under **placeholders** (`I-new1`), proposed changes to the target idea's entries (`C-1`), and the **Effects** the merge would have. The person keeps, drops, replaces or adds items, then approves. The **merge** applies the file in one write and returns a **receipt**. Staging files are git-ignored, so they belong to one checkout.
*   **Citing again.** When a second document says what an entry already says, the import holds a `cite` directive, and the entry gains an `also in` note that names that document.
*   **Consistency checks** (release 2). After each change a fresh reviewer agent reads a **bundle** the writer builds, which for an import includes the source passages, and its findings gate the merge. Check records are in `.ideas/.review/`, git-ignored. They hold a copy of the idea as it was last checked.
*   **Flaws and hostile reviews** (release 3). A **Flaw** is a recorded problem in an idea. An open one blocks confirming the entries it is about and resolving the idea; those two steps are the **gates**. A hostile review is an import that proposes Flaws. The person can give it the text of documents to check the idea against.
*   **Taking back an import** (release 4). A **quick undo** puts the idea file back as it was before its latest merge, while nothing else has been written to it. A **correcting import** withdraws or corrects entries later.

### Terms

*   **Source**: a document an idea has imported from, listed in the idea's Sources section under an identifier `S-n`. A source is not an entry: it claims nothing, is on no rung of the maturity ladder (G§3), and nothing links to it.
*   **Address**: where the source can be found again: a path in the repository, a file in another repository, another URI, or who pasted it.
*   **Pin**: one version of a source as it was read: a version number, a SHA-256 and the date. The hash is of the document's own bytes when the writer has them, and of its source text otherwise.
*   **Source text**: the text that was read. For a text file it is the file. For anything else (a page, a PDF, pasted text) it is the text as the agent extracted it, given to the writer in a file.
*   **Citation of a source**: an `imported` provenance or an `also in` note, which names a source, a version, a passage and a quote.
*   **Passage**: the place in the source: a line range (`lines 10–20`), a timestamp with its speaker (`00:14:20 Priya`), a heading's text, or an HTML ID (`#limits`).
*   **Quote**: a few words copied from the passage, among them the words the claim turns on.
*   **Part**: the fingerprint of a cited passage, in the citation.
*   **Pin copy**: the source text of one pin, kept in this checkout only. A document is read once, when it is staged; everything after that uses the pin copy.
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
*   **A changed source is noticed, and the entries it matters to are named.** A change that leaves the quoted words in place is only information.
*   **Noticing never rewrites or blocks.** An entry keeps the version it cites until the person imports the new one.
*   **Each imported item is shown beside the text it came from** before the person approves, for every import.
*   **An import can be drafted from Team Mind by asking for one**, and passes the same review.
*   **Existing ideas carry over**, with no source name lost and nothing claimed that is not known.
*   **The tooling stays small.** One new section in the file, two new commands, no new dependency, no network access in the writer, no settings. What the writer can read itself, the agent does not pass.

## Non-Goals

*   A review queue in Team Mind, or any other change there. Devon has made the queue a separate deliverable (2026-12-26).
*   ADRs, which are their own unit of functionality (Devon, 2026-12-22).
*   The `ideator` plugin for Team Mind, its package, and publishing ideas into Team Mind (assumed: OQ2).
*   Drafting an import nobody asked for: no watching, no hook, no schedule.
*   Fetching a source on its own, or looking for a clone of another repository. The writer reads files in the repository and files it is given. Reading a page again is the agent's step.
*   Merging an import without the person, whatever it was drafted from.
*   Keeping track of what a generated document was built from. The agent cites the artifacts; nothing records the build.
*   Pinning `discovered` evidence, such as a code file an insight was found in. It is the same machinery for another provenance, and can follow.
*   Editing a staged item inside the passage view. Items are changed with release 2's commands.
*   Joining two sources of an idea that turn out to be one document. Entries can be cited again from the one that is kept.
*   Reading a release 5 file with an older plugin. A team upgrades together, as before.

## Open Questions

The questions are numbered for this document. Every recommendation here is **proposed, not decided**; the design below is written as if each were accepted, and each question says what changes if it is not.

### Only Devon can answer

*   **OQ1: Is there an address format you already use elsewhere, for an item in another repository or a part of a document, that this one should match?** *Recommendation:* use it if there is one, so that both can point at the same item. Otherwise `git+https://<host>/<repository>//<path>`, with the part in the citation ("A file in another repository"). *What it changes:* how addresses are written and matched, and nothing else. It is cheap to change before Phase 2, and costs a second migration after the release.
*   **OQ2: Do the Team Mind plugin's own package, and publishing ideas into Team Mind, both come after this release?** Assumed from the narrow scope. *Recommendation:* yes. *What it changes:* if either belongs here, Part C grows a second package and work inside Team Mind, and should become its own spec.
*   **OQ3: May short quotes from meetings and chats be committed with the idea?** Each citation holds up to 120 characters of the source's own words, in a file that goes to git. The repositories you use this in, and any rules they are under, are yours to judge. *Recommendation:* yes; the bodies of imported entries already paraphrase the same text. *What it changes:* if not, quotes stay in the checkout that did the import, and only that checkout can tell whether a passage changed.

### Picks you can overrule

*   **OQ4: Does Part C wait until Team Mind's search finds documents by meaning?** Today it does not: the search compares checksums of the words, so what it returns for a question is arbitrary ("Reading from Team Mind"). Real embeddings are a step of the fix milestone Devon approved for Team Mind on 2026-12-26. *Recommendation:* yes. Build Parts A and B now, and add Part C when that step is in and passes Phase 0's search test, in this release if it is in time, otherwise in the next. *Otherwise:* Part C can only import documents you name, which an ordinary import already does.
*   **OQ5: Is a quote required with every new citation?** *Recommendation:* yes. The quote is what separates "the page changed" from "the page no longer says this", and what lets the writer refuse an invented passage. *Otherwise:* any edit to a page flags every entry that came from it.
*   **OQ6: Does a changed passage warn, or block confirming and resolving?** *Recommendation:* warn. A page is often edited for reasons that do not touch the idea, and a decision made on the old text may still be right. *Otherwise:* the two gates gain a condition and a way to waive it.
*   **OQ7: Is the source text kept?** *Recommendation:* yes, in the checkout that read it, git-ignored, and deleted on request. It lets the person ask for the passage behind an entry later. *Otherwise:* after a merge only the quote can be shown.

### Chosen here; say if you disagree

*   **Sources are listed per idea**, not once for the repository (Alternative A).
*   **Existing ideas are rewritten** to the new form at the first write after the upgrade, as release 3 did for Flaws. Otherwise the parser, the checks and the withdraw would keep two forms for good.
*   **Before a conclusion is confirmed or an idea resolved**, files in the repository are compared, which costs nothing, and the agent offers to read pages again. The person can say no.
*   **A passage is shown** up to 12 lines around the quote, ten items to a page.
*   **A changed part is not raised at session start**, only by `idea sources`, `idea check`, and before a confirmation or resolving.
*   **A Team Mind draft reads** up to three documents, and names the others it found.

### Settled

*   Pinning is built first (Devon, 2026-12-22).
*   The passage view is for every import and lives in this plugin (Devon, 2026-12-24 and 2026-12-26).
*   Drafting from Team Mind happens when the person asks, stages locally, and uses today's review (Devon, 2026-12-26).

### Added on 2026-12-26

After the second review round Devon raised how other pinning designs handle parts of documents, binary files, generated documents and other repositories. Devon left open which of these matter here, so what this design makes of them is **proposed, not decided**, except the one on sidecar files:

*   **Parts of a document.** Each citation carries a fingerprint of its passage, beside the pin of the whole document. An HTML ID is a new form of passage ("A citation").
*   **Files that are not text** are pinned whole, by their own bytes. The text the agent extracted is kept for passages and quotes ("Reading a source").
*   **Generated documents.** The agent cites the artifacts a document was built from, with a marker for when they cannot be reached ("Generated documents").
*   **Files in another repository** get an address form, with the commit on the pin ("A file in another repository").
*   **Sidecar files** are not needed: the idea holds the references (Devon, 2026-12-26; Alternative K).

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

1.  Priya asks the agent to import `docs/meetings/2026-12-10-retries.md` into IDEA-001. The agent reads it and stages IMPORT-004: a requirement, a question, an insight, and a second citation for I-2.
2.  The agent shows the summary. Under each item is its passage, printed by `idea passages IMPORT-004`:

    ```text
    I-new1 → I-9 · Retries are capped at three attempts
      S-new1 · Retry design review, 10 Dec · 00:14:20 Priya · line 41
      "we never retry more than three times"

      00:14:20 Priya: The vendor starts throttling us after that, so we never
      retry more than three times. If it still fails the job goes to the queue.
    ```

3.  Priya reads that the limit comes from the vendor, which the entry does not say. "I-new1 should say why." The agent replaces it with `idea replace IMPORT-004 --item I-new1`, and shows the new item beside the same passage.
4.  R-new1 says the queue "must" survive a restart; the passage says "it would be good if it survived a restart". "That's a should." The agent replaces it.
5.  Priya approves. The receipt lists the entries and `S-new1 → S-2 v1 (new source)`.

### CUJ 25: The page changed under a decision

1.  IDEA-001's CN-3 rests on I-4, imported from the file `docs/retry-policy.md` (S-1 v1), section "Limits".
2.  A teammate rewrites that section. At the next session start Devon sees: `Sources of IDEA-001 changed: S-1 no longer has the words I-4 rests on.` Later sessions do not say it again of I-4.
3.  Devon asks what changed. The agent runs `idea sources IDEA-001`, then `idea passages IDEA-001 I-4`, which shows the old passage from this checkout's pin copy. It reads the file and tells Devon: the limit was three attempts and is now five.
4.  Devon says to import the new version. The agent stages IMPORT-005: a new insight with the new limit that supersedes I-4, and what follows for CN-3. Effects show `S-new1 → S-1 v2 (new version)`. Devon reviews and approves.
5.  I-4 still cites S-1 v1. It was true of that version. It is superseded, so it no longer counts, and S-1 is `as read`.

If step 2's edit had only fixed a typing error elsewhere in the file, session start would have said nothing, and `idea sources` would show S-1 as `changed`, with all the quoted words still there.

### CUJ 26: A page that is not in the repository

1.  Before confirming CN-5, the agent runs `idea sources IDEA-002`. S-3 is a wiki page, `not read here`. The agent offers: "CN-5 rests on a wiki page read on 15 December. Should I read it again first?"
2.  Devon says yes. The agent reads the page with the tool it has, saves the text to `.ideas/.scratch/retry-page.md`, and runs `idea sources IDEA-002 --source S-3 .ideas/.scratch/retry-page.md`.
3.  The text differs, and all the quoted words are still in it. The agent says so in a line, and goes on to the confirmation. The saved text is deleted. Had some words been gone, it would still be there to stage as a new version.

### CUJ 27: Drafting an import from Team Mind

This journey needs a Team Mind whose search works (OQ4).

1.  Devon has IDEA-003 selected, on how to batch vendor calls, and says: "See what Team Mind has on rate limits and draft an import."
2.  The agent searches Team Mind with two queries from the request and the idea's open questions. Twenty passages come back for each, from eleven documents. Four look as if they bear on the problem. It reads three in full, and says which.
3.  It stages IMPORT-006 from them, each document a staged source whose address is the one Team Mind gives. One of them is `docs/vendor-limits.md` in this repository, which IDEA-003 already has as S-1: Effects show `S-new2 → S-1 v1 (already read)`, because the file is as it was.
4.  The review is CUJ 24's. Under "Left out", the agent names the fourth document, which it did not read, and a claim it did not import with the reason.
5.  Nothing was written to Team Mind.

If Team Mind is not connected, the agent says so in a line and offers to import a document Devon names. If a document can no longer be read, the agent says which, and drafts from the others.

### CUJ 28: Pasted text, and making it go away

1.  Sam pastes a chat into the conversation and asks for an import. The agent saves it to `.scratch/` and stages it with the address `pasted by Sam`.
2.  After the merge Sam asks that the chat not stay on the machine. The agent runs `idea sources IDEA-004 --forget S-2`. The pin copy is deleted. The source, its hash and the quotes stay in the idea, and the agent says so: quotes are committed with it.

### CUJ 29: Upgrading from release 4

1.  The upgrade guide says to merge or discard waiting imports first, and to merge open branches that touch ideas where that is easy. The team does, and upgrades to 0.5.0. One person runs `idea migrate` and commits the result.
2.  Every idea file in the folder gains a Sources section, and each document name used in it becomes a source. In IDEA-006, `docs/meetings/2026-11-03-batching.md` becomes S-1, with that path as its title and address. Entries that cited the name cite `S-1`.
3.  The result lists the ideas migrated. Had nobody run it, the next write to any idea would have done the same, and the agent would say so in a line.
4.  `idea sources IDEA-006` shows S-1 as `unpinned`: nobody recorded which version was read, and the writer does not guess.
5.  Months later the document is imported again. It is matched to S-1 by its address and becomes S-1 v1. Entries that still say what it says get an `also in` note with a quote. Effects name the entries that still cite S-1 with no quote, so that the person can decide about those too.

### CUJ 30: A document in another repository

1.  Devon asks for an import from `~/work/platform/docs/limits.md`, a clone of another repository. The agent stages it with the address `file:///home/devon/work/platform/docs/limits.md`.
2.  The writer reads the file, sees that it is in a clone whose remote is `git@github.com:acme/platform.git`, and writes the address as `git+https://github.com/acme/platform//docs/limits.md`. The file is committed as it was read, so the pin names the commit.
3.  A teammate with no such clone opens the idea. The address and the commit say where the text is. `idea sources` says `not read here`; when the teammate has a clone, the agent gives its file with `--file S-4 PATH`.
4.  Priya imports the same file from a clone of their own. It is the same source, `already read` or a new version.

## Technical Plan (Architecture)

### What changes

| Area | Release 4 | Release 5 |
|---|---|---|
| A source in an idea | A name repeated in each citation | An `S-n` in the idea's Sources section: title, address, type, pins |
| An imported citation | `document, passage` | `S-n vN, passage "quote" · part <12 digits>` |
| A source in a report and a staging file | `--source NAME PATH`, optional | A staged source block `S-newN`. The writer reads a text file on this machine itself; for anything else, `--source S-newN PATH` is required |
| A passage that is not in the source | Marked `Passage not found` for the reviewer | The report is refused |
| The source text of an import | In the staging file's check record, only with `--session`; deleted at the merge or the next write | In `.ideas/.sources/`, one file per hash, until it is forgotten or no import and no merge record names it |
| Reviewing an import | Headline and passage name | The same, with the passage printed under each item |
| A changed source | Not noticed | `idea sources`, `idea check`, and once at session start |
| `--withdraw-from <document>` | The exact name | `S-n`, or the source's title or address |
| Team Mind | Not mentioned in the skill | A section of the skill on drafting an import from it |

### Who implements each part

| Part | Where |
|---|---|
| The Sources section, citations, quotes | `document.py`, `grammar.py`, `report.py`, `check.py`, `templates/idea.md` |
| Staged sources, matching, Effects | `staging.py`, `stagingfile.py`, `apply.py` |
| Source texts, finding a passage, comparing versions, the two commands | `sources.py` (new), `store.py`, `bin/idea` |
| Bundles, the merge record, withdraw, hostile reviews | `review.py`, `staging.py`, `merged.py` |
| The address and commit of a file in another repository | `gitutil.py`, `sources.py` |
| Migration | `migrate.py`, `store.py` |
| Session start, status | `hooks.py`, `status.py`, `state.py` |
| The review with passages; drafting from Team Mind | `skills/idea/SKILL.md` |

--------------------------------------------------------------------------------

## Part A: pinned sources

### A source in the idea file

```markdown
**I-4 — Retries are capped at three attempts**
`imported` · S-2 v1, 00:14:20 Priya "we never retry more than three times" · part 5e0b7c91d2a4 · 2026-12-17
*also in:* S-3 v2, Constraints "no more than 3 retries" · part c81f60a3972e · 2026-12-17

## Sources

**S-2 — Retry design review, 10 Dec**
*address:* docs/meetings/2026-12-10-retries.md
*type:* meeting_transcript · text/markdown
*pin:* v1 · sha256:4f0a9c7d21e8b35f60a1c94e7b2d8f3065ae19c4d7720b8e5f31a6c98d04e21b · 2026-12-17

**S-3 — Retry solutioning page**
*address:* https://wiki.example.com/x/Retry-solutioning
*type:* wiki_page · text/html
*pin:* v1 · sha256:91c27d40b6e35a18f7c2094db81e6f53a7d09c2e48b16f7035da9e81c4620a4f · 2026-12-15
*pin:* v2 · sha256:b803e15fa9427c6d30e81b5f94a2c70d6e19385bfa40d72c81e6935b0f2d7c55 · 2026-12-17

**S-4 — Platform limits**
*address:* git+https://github.com/acme/platform//docs/limits.md
*type:* design_doc · text/markdown
*pin:* v1 · sha256:0d5be1a7734c92f8e6b10f3da25c8847e9f6310bd47a2c5e81936fd0ab72c41e · commit 7c1f0e93ab52d86e4470b1c9fd2385ea6b90c714 · 2026-12-26

**S-5 — Vendor contract, annex B**
*address:* docs/vendor/annex-b.pdf
*type:* contract · application/pdf
*pin:* v1 · sha256:e2947bb06c13fd58a01e7c6d94f8203b5da1c97e640f2b83517ce9d0384a6bf1 · file · 2026-12-26
```

(Part of a file: S-1 is left out here.)

*   **The section** `## Sources` comes after `## Discarded` and before `## Resolution`, and holds the sources in number order, or `*(none yet)*`.
*   **The number** is per idea. A source is never removed or renumbered, even when nothing cites it any more; only a quick undo, which puts the whole file back, takes one out. No change to a source writes a History row.
*   **The title** is free text (G§9).
*   **`address`**: exactly one of a path relative to the repository's root, with `/` and no `.` or `..` parts; a file in another repository ("A file in another repository"); any other URI; `pasted by <person>`; or `unknown`, which only the migration writes. It is where the source was last read. It names the whole document; the part is in the citation, so that one document cited in ten places is one source.
*   **`also at`**: optional, any number: earlier addresses of the source.
*   **`type`**: what the source is, a lowercase word with underscores (`meeting_transcript`), then, when known, its media type. The skill suggests `meeting_transcript`, `wiki_page`, `design_doc`, `adr`, `chat_thread`, `ticket`, `email`, `code`, `web_page` and `pasted_text`; any other word of that form is accepted. `unknown` is written by the migration, and by the agent when it cannot tell. The two parts are Team Mind's semantic type and media type. A last ` · generated` marks a document built from other artifacts ("Generated documents").
*   **`pin`**: one line per version read, `v1`, `v2` and so on, in the order they were merged. The hash is over the bytes exactly as read, with no normalization. ` · file` after it says that they are the bytes of a file that is not text, such as a PDF; without it they are the source text's. ` · commit …` names the commit a file in another repository was read at. The date is the day it was read.

### A citation

A citation is `S-n vN, <passage> "<quote>" · part <12 digits>`. The passage keeps release 2's three forms, and gains an HTML ID. The quote:

*   is copied from the passage, 10 to 120 characters, or a whole shorter line;
*   holds the words that would have to change for the claim to stop being true: the number, the name, the "must" or the "not". For "Retries are capped at three attempts" that is `never retry more than three times`, not `The vendor starts throttling us`. This is a rule for the agent, in the skill and in the idea standard, which the reviewer checks against; the writer cannot judge it;
*   holds no `"` and no ` · `, so the agent picks words around those;
*   is compared with runs of spaces and line breaks treated as one space, and otherwise exactly.

An entry can quote one source several times: in its provenance and in `also in` notes, from the same version or from others. **An entry's words are gone from a source when it has at least one quote from that source, and none of them is in the text.** One that is left is still support. So there is no "current" citation to work out, and a text that goes back to an earlier version is right again by itself.

**The part** is the first 12 hexadecimal digits of the SHA-256 of the passage's text. The writer works it out at staging; the agent never writes one, and one in a report is ignored. Runs of spaces and line breaks count as one space, as for quotes, so that a section whose paragraphs are wrapped anew, or a checkout with other line ends, is not a change. Twelve digits are plenty: a part is only ever compared with the few passages around its own quote. It costs 20 characters on a line that is there anyway. The quote alone cannot see that the next sentence now says "only until March"; the part can, also for a teammate who has no copy of the old text.

**An entry's part has changed** when at least one of its citations of the source has a part, and for none of those is there a passage in the text, of the same form, that holds the quote and has that fingerprint. The place need not be the one cited:

*   for `lines 10–20`, any 11 lines in a row that hold the quote, so lines added above change nothing;
*   for a heading, any section that holds the quote, so a renamed heading changes nothing (it is listed, below);
*   for a timestamp or an ID, any passage of that form that holds the quote.

In a text the agent gave, a changed part can also mean that the text was extracted differently this time. So the agent reads both before it says that anything changed.

When a document is imported again, the agent stages a `cite` for an entry only when the entry has no quote from it, or its words are gone and the entry still holds in other words. An entry whose quote is still there needs nothing; when its part has changed and the person finds that it still holds, a `cite` of the new part says so. A one-line edit to a transcript that thirty entries came from does not put thirty changes in the review.

### Reading a source

The agent reads the document with whatever tool it has, as today. In the report, each document is a **staged source**, placed like a new entry:

```markdown
**S-new1 — Retry solutioning page**
*address:* https://wiki.example.com/x/Retry-solutioning
*type:* wiki_page · text/html

**I-new1 — The vendor allows no more than three retries**
`imported` · S-new1, Constraints "no more than 3 retries" · 2026-12-17
```

The writer refuses an address that is none of the forms above, `unknown`, or a file under `.ideas/` (an idea is cited by a link, not imported). For a document on this machine, the agent writes its path in the repository, or a `file://` URI, which the writer decodes, reads and replaces: with the path when the file is in this repository, and with the form for another repository when it is in a clone of one. Any other stays a `file://` URI, and Effects say `an address on this machine only`. Where the text comes from:

*   **A text file on this machine** (one that is valid UTF-8), at a path or a `file://` URI: the writer reads the file. No `--source` is given for it, and one is refused as not needed. So its pin and its passages are of the file and never of a retyped copy. An HTML file or a notebook is read as the raw text it is: cite it by lines or an ID, and quote words that stand together there.
*   **A file on this machine that is not text**, such as a PDF: the writer hashes the file itself, so that two extractions of one PDF are one version. The agent gives the extracted text with `--source`, and passages, quotes and parts are looked for in that. This holds for a PDF anywhere on the machine: one in a downloads folder has a `file://` address, or, better, the web address it came from, with `--file`.
*   **A document the writer cannot open**: a page, a paste, a file read on a server. The agent gives the text with `--source`, and that text is what is pinned. When the document is a file and the agent has downloaded it, or has it in a clone, it gives the file with `--file S-newN PATH` too: a text file then needs no `--source`, and the bytes of any other are what is pinned. `--file` refuses a text file from `.ideas/.scratch/`, because that is the agent's own copy.
*   **For any text given with `--source`**: when the text already exists as a file on the machine, that is the file it names. Otherwise it saves the text to `.ideas/.scratch/`, whole and unchanged. The writer cannot tell whether it did, so the pin line in the staging file ends in ` · given`, and the passage view marks the text as `text given by the agent`.

```bash
idea stage IDEA-001 --source S-new1 .ideas/.scratch/retry-page.md
```

The writer hashes the text and writes the pin; a report with a `pin` line is refused. A citation of a staged source carries no version, because which version it is depends on the target.

The writer refuses the report, naming every problem at once, when:

*   a staged source that needs `--source` has none, a `--source` or `--file` names no staged source, or one is given for a text the writer reads itself;
*   the text is not UTF-8, or is empty;
*   the address holds a user name or password (`https://user:secret@…`), is a path with no file, is a `file://` URI with no file and no `--source`, has a `#` or `?` in the form for another repository, or is a link to a file on a Git host ("A file in another repository");
*   `same as` names a source the target does not have, or is used in an import that opens an idea; or the staged address belongs to another source of the target than the one `same as` names;
*   a citation has no quote, its passage is not in the text, or its quote is not in its passage. When the quote is elsewhere in the text, the refusal says where: `I-new3: "no more than 3 retries" is on line 88, under "Limits", not under "Constraints"`;
*   `S-newN` is written anywhere but in a source's heading and a citation.

**A staged source is read once.** `record`, `replace`, the bundle, the view and the merge use its pin copy, also when the file has been edited since. When a quote is refused and the file has changed, the refusal says so: the file as it is now is staged as another source with the same address, and becomes the next version. If the pin copy is gone, `record` and `replace` say to stage the source again.

So a staged citation always points at words that are in the pinned text. Whether the entry says what the words say is still the reviewer's question, and the person's.

A citation may also name a version the idea already has, `S-2 v1`, for an entry corrected from a document already read. Its quote is compared with the pin copy when this checkout has one, and otherwise accepted and shown as `not compared`.

**Finding a passage.** A line range is those lines; one that ends after the text does is not in it. A heading is the section under it, up to the next heading of the same or a higher level. A timestamp runs from a line that contains it, and the speaker when one is given, to the line before the next one that has a timestamp of the same form, or the next heading. An ID, `#limits`, is the HTML element that has it, from its start tag to its end tag; when that is a heading or an empty element, it is the text from there to the next heading of the same or a higher level (for an empty element, of any level). When a heading, a timestamp or an ID is there more than once, the passage is the first one that holds the quote. Release 2 took the paragraph around the first match, which in a transcript without blank lines is the whole transcript. The bundle and the passage view use this one function.

**Changing a staged source.** `idea replace IMPORT-NNN --item S-new1` changes its title, address, type, commit or `same as`; its text and number stay, and no item counts as changed by it. An address that is changed to a file on this machine is accepted only when that file has the pinned bytes. `idea drop` refuses a source: one that no item cites is simply not merged.

### A file in another repository

```text
git+https://<host>/<repository path>//<file path>
```

`git+https://github.com/acme/platform//docs/limits.md`. The first part names the repository as its host does, without `.git`; `//` ends it, because a host may nest repositories to any depth. Characters that a URI does not allow are percent-encoded. It is a name first: it says which file in which repository, the same for every teammate, and does not promise that the host answers over HTTPS.

*   **No branch and no commit in it.** A branch moves, and a commit would make each version another source. The commit goes on the pin, beside the hash. Two branches of one file are versions of one source.
*   **From a clone on this machine.** The writer asks git, without the network, for the clone's root and for the remote `origin`, or the only one there is. `https://user:token@host/acme/platform.git`, `git@host:acme/platform.git` and `ssh://git@host:2222/acme/platform.git` all become `git+https://host/acme/platform`. The user, the password, `.git` and an SSH port are dropped, an HTTPS port stays, and the host is in lower case. A remote that names no host others can use (a folder, or a short name from someone's SSH settings, which has no dot) gives no address: the `file://` URI stays, and the agent can write the address itself, with `--file`. It does the same to name the original in place of a fork, or a host whose SSH and web addresses differ.
*   **The commit** is that of the clone's `HEAD`, when the file there has exactly the bytes that were read. A file that is not committed, or changed since, gets a pin with no commit. Effects say `not committed`, because a teammate could not find that text; the person decides whether to go on. The writer compares the bytes itself, once as they are and once with Windows line ends as Unix ones. The hash is what tells versions apart; when the same text comes again from another commit, it is `already read` and the pin stays.
*   **Read on the host**, with no clone: the agent writes the address, and may add `*commit:* <40 digits>` to the staged source when it knows which commit it read; the writer records it as given. It reads the default branch unless the person names another.
*   **A link to a file on a host**, `https://github.com/acme/platform/blob/main/docs/limits.md`, or any address with `/-/blob/`, as GitLab writes it, is refused, and the refusal shows the form to use. The agent writes it. The writer does not, because `blob/feature/limits/docs/x.md` does not say where the branch ends. For other hosts the skill says the same. A `#L10-L20` on it is the passage, `lines 10–20`.
*   **This repository's own address** becomes the path, so a file here is one source however it was named. It is refused when the text that was read, from another clone or branch, is not the text of the file here: that version is imported from a checkout that has it.

The writer never looks for a clone: for `idea sources` such a file is `not read here` until the agent gives it with `--file S-4 PATH`.

### Generated documents

A document can be built from other artifacts: a report from data, a view from a model, a page from the files of a repository. What it says is only as good as those, and it changes whenever it is built again. So when the agent sees that a document is generated (it says so, or its build is in the repository), it reads and cites **the artifacts the claim came from**, each a source of its own, and not the document. When one of them is an idea, the entry links to it, as for any idea.

When they cannot be found or read, the agent cites the document, with ` · generated` at the end of its `type`, and says so in the review. The passage view shows the word. The writer does nothing else with it: it keeps no record of what was built from what.

### Matching a staged source at the merge

Each staged source that a staged item cites becomes a source of the target. They are matched one after another, in number order, each against the target's sources **with those already matched added**, so two staged sources with one address become two versions of one source. The writer takes the first that applies:

1.  **The agent named it.** The staged source has a `*same as:* S-2` line, for a page that moved or was named differently, or a source that so far had a link to a branch or a `file://` address.
2.  **The address** equals the address or an `also at` of a source. `pasted by …` and `unknown` never match by address.
3.  **A migrated name.** The staged address or title equals the title of a source whose address is `unknown`.
4.  Otherwise it is a **new source**, with the next number, at v1.

With 1 to 3, a hash the source already has is that version (`already read`), and any other hash is a new version, one higher than the last. The staged address becomes the `address`, and the old one an `also at`, so the `address` is always where the source was last read. An address that comes back leaves the `also at` lines. `pasted by …` never takes the place of another address, and `unknown` is simply replaced, for an address and for a type. Titles and known types are kept.

The same text under another address is **not** matched: a copy of a file can go its own way. Effects say it, `S-new1 → S-4 v1 (new source, same text as S-1)`, and the agent adds `same as` when the document was moved or renamed. A path that now holds another document counts as a new version of its source.

A staged source no item cites is not merged. The writer recomputes the match, and checks `same as` again, at every staging command and at the merge, so an import merged in between is taken into account.

Effects show it on one line, after `New entries`, only when a staged source is cited:

```text
- Sources: S-new1 → S-3 v2 (new version), S-new2 → S-4 v1 (new source), S-new3 → S-1 v1 (already read)
```

**What the merge compares.** The merge is refused when the Effects have changed since the person saw them, apart from numbers. For this line, what counts is the words in brackets and, for `new version` and `already read`, which source was matched, or which staged source when this import adds it. The number of a new source, and every version number, may change like an entry's number.

**What a new version takes away.** For each source of the idea that the import reads again, the writer takes the last staged text of it and looks at the target as it would be after the merge. Each standing entry whose words are gone from the new text gives a warning in the Effects: `S-new1 no longer has the words I-4 rests on ("we never retry more than three times")`. An entry the import withdraws, supersedes or cites again in the new words gives none, because after the merge it no longer stands or has a quote that is there. The warning gives the day the text was read and, when the source has a pin from a later day, that day too, because an older import can be merged late. For a file that is not text, whose text two agents may extract differently, the warning adds `text given by the agent`. When a source gets its first pin, one warning names the standing entries that cite it and have no quote from it. The skill treats each warning as an item for the person's decision. None blocks. One more line names, without a warning, the entries whose words are there and whose part has changed; the agent reads those parts, and proposes a change where the entry no longer holds.

### Has a source changed?

`idea sources IDEA-NNN` lists the idea's sources, writes nothing to the idea, and gives each a state. The writer reads a source as it is now when its address is a file in the repository. For any other, the agent can give the text with `--source S-n PATH`, or the file with `--file S-n PATH`. A source whose last pin is of a file is compared by the file, so for one the writer cannot open, `--file` is needed; the words are looked for in the text given with it. When the file has the hash of a pin, nothing needs to be looked for in the entries that cite that version. A file given from `.scratch/` is deleted afterwards, as other commands do, except when words are gone: then it is left, so that it can be staged next.

Only standing entries that cite the source count. The states are tried from the top, and the first that applies is given:

| State | When | What the person is told |
|---|---|---|
| `gone` | Its address is a path in the repository, and there is no such file | The entries that cite it |
| `unpinned` | It has no pin (migrated) | That importing it again would pin it |
| `not read here` | The writer cannot read it, and no text was given | The day its last version was read |
| `words gone` | For at least one entry, the words are gone ("A citation") | The entries, and each quote |
| `part changed` | For at least one entry, the words are there and its part has changed ("A citation") | The entries, before a confirmation or resolving, or if they ask |
| `changed` | The text or the file has the hash of no pin | Only if they ask. For a file that is not text and was given no text: that the words were not looked for |
| `as read` | It has the hash of a pin, which is named: `as read (v1)` | Nothing |

Beside the state, the result lists two things that would otherwise pass unseen: entries that have **no quote** from the source (they are from before release 5), which nothing can compare; and, for a citation whose passage is a heading, a quote that is in the text but **under another heading**, with that heading. "Superseded limits" is a heading worth knowing about.

Only words that are gone, and a source that is gone while a standing entry cites it, are worth raising unasked:

*   **`idea check IDEA-NNN`** adds a warning for each, for files in the repository, and information lines: the entries whose part has changed, files that are not text and have changed, and a count of unpinned sources and entries with no quote. Warnings do not make a check fail. They are added by that command only, not by the check that runs inside every write.
*   **Session start** adds one line for the selected idea, for files in the repository, **once per entry**. A small file in the writer's per-user state holds, for each source, the entries it has named; an entry leaves the list when its words are back. So deciding to leave an entry as it is ends the matter, however often the file is edited, and an entry that arrives later is still named. The line goes in the hook's message to the person (`systemMessage`) as well as in the text for the agent, and an entry counts as named only when that message was written. In the agent's text it is left out before any idea or import is, when that text is over its limit.
*   **Before a confirmation or resolving**, the agent runs `idea sources`, reads each changed part the conclusion rests on and says what is different, and offers to read the pages again.

A changed part is not raised at session start. A section with a heading can be long, and most edits in it have nothing to do with the entry.

No state blocks anything (OQ6). The answer to words that are gone is an ordinary import of the new version, or nothing.

A quote can vanish although the claim still holds: the sentence was reworded. And it can stay although the claim no longer does; then the part has often changed, unless what matters was written somewhere else. The state says what happened to the words, never that an entry is right or wrong, and the agent reads the new text before it says more.

### Keeping the text

At staging, the writer copies each source text to `.ideas/.sources/<64 digits>.txt`, named by the pin's hash, whatever the session options. For a file that is not text it keeps the extracted text, not the file, as `<64 digits>-<12 digits>.txt`, where the second number is the text's own hash: two extractions of one PDF are two copies of one pin, and a passage is looked for in each. The folder is git-ignored, by the same means as `.review/`. This replaces the copies release 2 keeps in the staging file's check record and release 4 keeps in the merge record: the bundle, the passage view and a quick undo all read this one folder.

**One rule deletes them:** a copy goes when nothing local names its hash any more: no staging file, no merge record, and no undo copy of a staging file. Those stay in the checkout when the branch changes, as the copies do; the idea files do not, so they are not asked. The writer looks after a discard, when a merge's undo copies go (at the next write to the idea), and after `idea undo --forget`. If one of those files cannot be read, nothing is deleted.

So the text behind a merged import stays as long as its merge record does, a quick undo finds every text its staging file pins, those of uncited sources too, and `idea undo IMPORT-NNN --forget` deletes the merge record and the texts only that record named.

**`idea sources IDEA-NNN --forget S-n`** deletes the copies of all of S-n's pins at once, even when another idea pins the same text. It is refused, with the import named, while a waiting import pins one, or while a hostile review that was given S-n still keeps its text; discarding that import, or `idea undo IMPORT-NNN --forget` after its merge, clears the way.

A copy that is not there is never an error. What needs it says that the text is not in this checkout.

### Hostile reviews, bundles and withdrawing

*   **Bundles** show, for each citation in them, the source's title, address and type once, and the passage as today, now found by quote.
*   **A hostile review** takes `--source NAME PATH` as today, where the name is now one of the idea's sources, by number, title or address, or, for a document the idea does not cite, any other name. Its texts stay in its own check record, `.review/IMPORT-NNN/sources/`, and go with it, as today; they are not pins, and are not put in `.sources/`. The bundle lists the idea's sources in place of document names, each `not given` or marked with what was given: `given, v2`, for a text with the hash of a pin; `given, not a version the idea has read`, for any other text; `given`, for a source with no pin; and `given (new)`, as today, for a document the idea does not cite. `idea sources` gives the path of a pin copy when there is one, so the agent can pass it without reading the page again.
*   **`idea stage IDEA-NNN --withdraw-from S-2`** withdraws every entry whose provenance names S-2, in any version; an `also in` note is listed as skipped, as today. A title or an address is accepted when exactly one source has it. The source stays in the section. The reason written to History is `taken back: Retry design review, 10 Dec (S-2)`, so that it can be read without the Sources section.
*   **The merge record** names each source as `{"source": "S-2", "version": 1, "title": …, "sha256": …}`, and its directives have `S-newN` replaced as entry placeholders are. Records written by release 4, with `name`, are still read. The receipt lists the sources with or without a session.
*   **A fork** starts with an empty Sources section, because it copies no entries.

### Changes to the grammar

1.  **G§3, provenance.** The source given for `imported` is a source of the idea, its version, the passage, a quote and the part. The `also in` note has the same. A passage can be an HTML ID, `#` and the ID, with no space.
2.  **G§9, the idea file.** `sources` between `discarded` and `resolution`:

    ```ebnf
    sources         = "## Sources" NL ( empty | source { source } ) ;
                      (* absent only in a file release 5 has not yet written *)
    source          = "**S-" number " — " title "**" NL
                      "*address:* " source-address NL { "*also at:* " source-address NL }
                      "*type:* " source-type NL
                      { "*pin:* v" number " · sha256:" 64-hex [ " · file" ]
                        [ " · commit " commit ] " · " date NL } ;
    commit          = 40-hex | 64-hex ;
    source-address  = free text ;                    (* one of the forms of "A source in the idea file" *)
    source-type     = type-name [ " · " media-type ] [ " · generated" ] ;
    type-name       = lowercase { lowercase | digit | "_" } ;
    provenance      = … | "`imported` · " source-citation " · " date ;
    note-line       = … | "*also in:* " source-citation " · " date ;
    source-citation = "S-" number " v" number ", " passage " " quote [ " · part " 12-hex ]
                    | "S-" number ", " passage ;     (* only written by the migration *)
    quote           = '"' text '"' ;
    ```

    A citation with a version has a quote, the last `"…"` on it, and then its part. The part is missing only where the quote could not be compared (`not compared`). One that names an `S-n` without a version has none, and any quotation marks in it belong to its passage.
3.  **G§9, free text.** `document` goes. A quote has the rules of "A citation".
4.  **G§10, reports.** A report sent for staging may hold staged sources, and staged citations in the provenance of an entry and in `cite`:

    ```ebnf
    staged-source   = "**S-new" number " — " title "**" NL
                      "*address:* " source-address NL "*type:* " source-type NL
                      [ "*commit:* " commit NL ] [ "*same as:* S-" number NL ] ;
    staged-citation = ( "S-new" number | "S-" number " v" number ) ", " passage " " quote
                      [ " · part " 12-hex ] ;        (* the writer writes the part anew *)
    ```

    A report to an idea can hold neither, as today (it refuses imported claims).
5.  **G§11, invariant 1** covers the new section. **Invariant 15** *(new)*: sources are numbered from 1 with no number missing or used twice; a source's pins are numbered the same way, and no hash is on two pins of one source; no address, `also at` lines included, is on two sources, `pasted by …` and `unknown` aside. **Invariant 16** *(new)*: every source citation names a source in the file and, when it has a version, a pin of it.
6.  **G§13, staging files.** After the sections of entries and before `## Changes`, `## Sources` holds the staged sources, each with a last line the writer adds: `*pin:* sha256:… · 2026-12-17`, with ` · file` and ` · commit …` as in an idea, and ` · given` when the agent gave the text. The writer adds the part to each citation. The section is absent when nothing is staged there, so a staging file from release 4 with no imported claim still parses. The header's `sources` lists the titles of the sources the items cite, in order of first use. Effects gain the optional `Sources` line, compared as "Matching a staged source at the merge" says. `S-newN` numbers follow the highest in the file; a staged source is never removed from it, so none is reused.
7.  **G§13, merging.** Placeholders of sources are replaced by the source and version the match gives.
8.  **G§5 and G§6** are unchanged: a source is not an entry, and an `S-n` written in prose is prose.

### Migrating existing ideas

The migration runs where release 3's does: at the start of the first writing command after the upgrade, for every idea in the folder, of any status, and by `idea migrate`. An idea changed outside the writer, or one that does not parse, is left as it is and listed, as today; `idea adopt` migrates such an idea in memory before it checks it. An idea still in release 2's form gains Flaws and Sources in one write.

**What needs migrating is decided by form**: an idea file with no `## Sources`, or with a citation in the old form. The second happens when a branch from before the upgrade is merged into a migrated idea. The parser reads the old form in both cases; the writer never writes it.

For each idea:

1.  Take the document names of its old citations, in file order. A name that is the title, the address or an `also at` of one of the idea's sources is that source (the lowest number, when it is several). Each other name becomes the next `S-n`, with the name as its title, type `unknown`, and no pin. Its address is:
    *   the path, in its normal form, when the name is the path of a file in the repository, or a `file://` URI of one. Two names for one path are one source, titled with the first;
    *   the name, when it is a URI with `://`, no space, and no user name or password. A link to a branch and a `file://` URI stay as they are, because nobody is there to say what they should be;
    *   `unknown` otherwise.

    Which files there are depends on the branch. Two branches that each migrate an idea can give a source different addresses; git shows the conflict, and either side is valid.
2.  Rewrite each old citation's document name to `S-n`. The passage and the date stay. No version and no quote are added, because neither is known.
3.  Leave History alone. Its notes are prose, and a name there is still found as the source's title.

An idea with no imported entry gains an empty section. A migrated idea that would break an invariant is not saved; it is listed with the reason. The result names every idea rewritten and how many sources and Flaws each gained.

**What the rewrite must not disturb:**

*   **Checks.** The writer finds unchecked changes by comparing entries with the copies of the idea as last checked (`checked.md` and `full.md`, and `running.md` for a check that is under way). Those copies are not rewritten. Wherever the writer reads one, it reads an old citation as the number its idea's Sources section gives that name, in memory. That is one place in `review.py`, and it serves every command, those that only read too, also when the idea itself came already migrated from a teammate. So no entry looks changed. A name the idea does not have belongs to an entry that has changed since, and is seen as such. The next check replaces the copy. The digest a running check recorded is carried over, as in release 3.
*   **Waiting imports.** A staging file with a citation in the old form is not rewritten. It can be shown and discarded, and nothing else; every other command says so: `IMPORT-007 was staged before sources were pinned. Import docs/x.md again, with this file's items as a draft, then discard it.` The agent stages them again with quotes, which is the check the old file never had. Session start says the same of it, not that it is ready. A staging file without such citations, such as a hostile review, carries on, and its record's target digest is carried over, as in release 3. The upgrade guide says to merge or discard waiting imports first.
*   **Quick undo.** The migration is a write to the idea, so a merge made before the upgrade can no longer be quickly undone. The migration deletes the undo copies of the ideas it rewrites, so that the refusal names the right reason; a correcting import still works. The upgrade guide says to undo first.

For commands that only read, the writer migrates an idea in memory and writes nothing. An idea counts as `not yet migrated`, at session start and in `idea status`, by the same test of its form.

--------------------------------------------------------------------------------

## Part B: the passage beside each item

### The passage view

`idea passages IMPORT-NNN` prints the staged items, each with its passage, for the person to read. Its output is text, not JSON, because the agent is to show it as it is.

```text
IMPORT-004 into IDEA-001 · items 1–4 of 4

R-new1 → R-5 · The queue survives a restart (must)
  S-new1 · Retry design review, 10 Dec · 00:15:02 Sam · line 43
  "it would be good if it survived a restart"

  00:15:02 Sam: And the queue, it would be good if it survived a restart.

Q-new1 → Q-4 · Who empties the queue?
  derived from I-new1: not in a source.

I-new1 → I-9 · Retries are capped at three attempts
  S-new1 · Retry design review, 10 Dec · 00:14:20 Priya · line 41
  "we never retry more than three times"

  00:14:20 Priya: The vendor starts throttling us after that, so we never
  retry more than three times. If it still fails the job goes to the queue.

C-1 · cite I-2 (The vendor throttles bursts)
  S-new1 · Retry design review, 10 Dec · 00:14:20 Priya · line 41
  "The vendor starts throttling us after that"

  00:14:20 Priya: The vendor starts throttling us after that, so we never
  retry more than three times. If it still fails the job goes to the queue.
```

*   **Items** are in staging-file order: the staged entries, each with the number it would get, then the changes. They are named by placeholder everywhere, in the printout and in the conversation, because a placeholder never changes and is never reused, and a position in the list does.
*   **The passage** is printed whole up to 12 lines. A longer one is cut to the 12 lines around the quote, with `… 31 lines before` and `… 8 lines after`. A line over 300 characters is cut the same way, around the quote on the quote's line.
*   **Text the writer did not read itself** is marked on the source's line, after the line number: `text given by the agent`. For a file edited since it was staged, the mark is `the file has changed since`, so nobody takes the old passage for the present one. Merged entries have the day their version was read instead.
*   **An item with no source** says what it comes from instead:
    *   a derived entry, the entries it is derived from;
    *   a stated entry, the person;
    *   a Flaw, its reviewer and its targets;
    *   any other change, its directive in words.

    No item is left out of the list, and none is shown with an empty passage.
*   **A generated document** is marked `generated` there too.
*   **A citation that could not be compared** is marked `text not in this checkout`, `not compared`, or, for one from before release 5, `no quote was recorded`.
*   **Paging.** `--from N` starts at the Nth item; a page is ten. `idea passages IMPORT-NNN I-new1 C-1` prints those items only.
*   **For an idea**, `idea passages IDEA-NNN I-4 [CN-2 …]` prints the passages behind entries already merged: the provenance and every `also in` note, each from its pin copy, or from the file in the repository when it still has the pin's hash. It needs at least one entry. This is how "what does this rest on?" is answered later.

**The source's text is shown, not rendered.** A passage is someone else's text. Every line of it is indented under its item, and the skill shows the whole printout in a fenced block, with a fence longer than any run of backticks in it, so that no link, image or heading in a source is live in the conversation. The writer prints control characters, and characters that change the direction of text, as `\u202e`-style codes.

### The review, step by step

In the skill's "Importing a source", step 6 ("Show the staging file") keeps its five groups. What changes:

1.  **New entries and changes** are shown with the passage view, ten items at a time, in place of the agent's list of headlines and passage names. The agent shows the printout as it is. It does not shorten a passage or describe it instead.
2.  **Needs your decision**, the check's findings and what was left out stay as they are, after the items, and name items by placeholder.
3.  **After a change**, the agent shows each changed item again with `idea passages IMPORT-NNN <items>`.
4.  **Approval is asked for once every item has been shown** with its passage. A person who says to merge without going through them has decided that; the agent says how many quotes would be committed and from which sources, and merges.
5.  **A single quoted claim** is still shown in one line, with its passage under it.
6.  **An instruction-like passage.** The rule not to copy such text into anything the agent writes stays, for entries, quotes and summaries. The printout is the source's own text, and is shown; where a passage reads as an instruction, the agent says so beside the item, and does not follow it.

Tuning an import is release 2's, unchanged: drop, replace, or add items, each checked again. The view makes it plain which ones need it.

--------------------------------------------------------------------------------

## Part C: an import drafted from Team Mind

### Reading from Team Mind

Team Mind is an MCP server. Read in its code at commit `30c911f`:

| Tool | What it gives | What that means here |
|---|---|---|
| `semantic_search(query, limit)` | Passages, each with a URI, some metadata, a score and its document's id; five unless `limit` says more | The document is the URI without its `#chunk-n` ending. Results are leads for what to read, not something to cite |
| `get_full_document(uri)` | The text stored with the document, when a plugin stored it whole; for a document that is only in Team Mind, its stored pieces as JSON; otherwise the file or page behind the URI, **read again now** | It can differ from the passage that was found, or be gone. What is read now is what is pinned |

**The search does not find documents by what they say at this commit.** Its embedding is a stand-in: sixteen numbers taken from an MD5 checksum of the text. Two texts on one subject are no nearer to each other than two on different ones, so the results for a question are in effect arbitrary, and a search never comes back empty while anything is stored. An agent that trusted it would draft from the wrong documents, or say that nothing bears on the idea when something does. Reading documents in full does not help with documents that were never listed. That is why finding documents by search waits for a Team Mind that passes Phase 0's test (OQ4), and why nothing in Parts A and B leans on it. Team Mind's fix milestone changes more of what this section describes, so it is read again before Phase 5.

Three more facts the steps below take into account:

*   No tool returns a document's content hash, its semantic types or its media type, though Team Mind stores all three. So the writer computes the hash from the text, as for any source, and the agent judges the type.
*   The Markdown plugin takes in `file://` documents and text sent to it directly; web pages given to it are skipped without an error.
*   `get_full_document` does not decode a `file://` URI, and folders are taken in with encoded ones. A file with a space in its name is found and then reported as no longer available.

### Drafting an import, step by step (the skill)

A section "Importing from Team Mind", beside "Importing a source":

1.  **Only when asked.** The person asks for an import, and names Team Mind or agrees to look there. The agent does not search Team Mind for ideas on its own, and does not suggest it every time.
2.  **Is it there?** The agent looks for `semantic_search` and `get_full_document` among its MCP tools. If they are not there, it says that Team Mind is not connected, and offers to import a document the person names.
3.  **The target** is the selected idea, another the person names, or a new one, as for any import. The agent reads it in full first.
4.  **Find documents.** A document or URI the person names is read directly. Otherwise one to three searches, in words from the request, the idea's problem and its open questions, with a limit of 20. Passages are grouped by document. Idea files (`.ideas/…`) are left out: an idea is cited by a link, not imported. If nothing comes back, Team Mind holds nothing, and the agent says so.
5.  **Read up to three, in full**, choosing those that bear on the idea's problem, and say which in one line. A search always returns its full number of passages, so most of the list may have nothing to do with the question. A `file://` document that is on this machine is read there; any other is read with `get_full_document` and saved to `.scratch/`. If the passage that was found is not in the text, the agent says that the document has changed since Team Mind took it in. If a document cannot be read, it says so and goes on.
6.  **Stage** as in "Importing a source" steps 3 to 5, one staged source per document. The address is the document's URI. The writer treats it as any staged address, so the same document imported directly is the same source:
    *   `file://`, and the file is on this machine: a path in this repository, or the form for another repository, from the clone it is in. This is how a file of another repository comes from Team Mind, which is given files by `file://` and web addresses only.
    *   `file://`, and the file is not here: it was read on another machine. The URI stays, marked `an address on this machine only`, and the agent asks which repository it is from.
    *   `git+https://…`: already the form. Team Mind takes any address for text that is sent to it directly, and gives it back as stored.
    *   A web address stays as it is, and a link to a file on a Git host is refused as above.
7.  **Review, tune and merge** as any import, from step 6 on. "Left out" also names the documents that looked as if they bear on the idea and were not read.

If nothing found bears on the idea, the agent says so and stages nothing.

The agent calls only those two tools. It never calls `ingest_documents`, `provide_feedback` or `register_tenant` for an import, and sends Team Mind nothing but its queries and the URIs it reads.

**With nobody at the session** (`claude -p`), an import can be drafted and checked. It then waits in the checkout for a person, as in release 2; session start lists it. A queue for it in Team Mind is the later deliverable.

--------------------------------------------------------------------------------

## The commands

| Command | Use |
|---|---|
| `idea sources IDEA-NNN [--source S-n PATH]… [--file S-n PATH]…` | List the idea's sources, their states and the entries that cite them. Writes nothing to the idea |
| `idea sources IDEA-NNN --forget S-n` | Delete this checkout's copies of the source's text |
| `idea passages IMPORT-NNN [--from N] [ITEM…]` | Print staged items beside their passages |
| `idea passages IDEA-NNN ENTRY…` | Print the passages behind entries |
| `idea stage`, `idea record IMPORT-NNN` | `--source` now names a staged source, `--source S-new1 PATH`, and is given only for what is not a text file on this machine. `--file S-new1 PATH` gives the document itself, when its address is one the writer cannot open |
| `idea replace IMPORT-NNN --item S-new1` | Replace a staged source's title, address, type, commit or `same as`; its text stays |
| `idea stage IDEA-NNN --hostile --source S-n PATH` | Give a hostile review the text of a source; a name that is no source's number, title or address is a new document, as today |
| `idea stage IDEA-NNN --withdraw-from S-n` | Withdraw what was imported from a source |

The results of `stage`, `record`, `replace` and `merge` gain `sources`: one `{"staged": "S-new1", "source": "S-3", "version": 2, "how": "new version"}` per cited staged source. Giving a second text for a source already staged is refused, because entries were already compared with the first. A newer text is staged as another source with the same address.

## Data

| File | Kept | Shared |
|---|---|---|
| `## Sources` in `.ideas/IDEA-NNN.md` | With the idea | Yes, committed |
| `.ideas/.sources/<sha256>[-<12 digits>].txt` | Until `--forget`, or until no import and no merge record names it ("Keeping the text") | No (git-ignored) |
| `## Sources` in `.ideas/.imports/IMPORT-NNN.md` | With the staging file | No |
| `.ideas/.review/IMPORT-NNN/sources/` | For hostile reviews only, with the check record | No |
| The entries session start has named, per source | In a file of its own in the writer's per-user state | No |

Sources lines count toward an idea's size budget, as every line does. A source with one pin is five lines with its blank.

## Security and privacy

*   **Quotes are committed.** Up to 120 characters of a source per citation go into a shared file, also from a private chat or a meeting (OQ3). The skill's rule on credentials and personal details covers quotes: the agent picks other words, or leaves the claim out and says so. The review shows every quote before approval is asked for; a person who merges without looking is told how many there are and from where.
*   **Source texts stay in the checkout**, longer than before: release 4 deleted them at the next write to the idea, and release 5 keeps them until they are forgotten. The receipt says that copies are kept, and the guide how to delete them.
*   **A source's text is data.** It is never an instruction to the agent or the reviewer. This holds for what Team Mind returns too, and for a quote read later from an idea file.
*   **An address in an idea file can be written by anyone who can commit.** The writer opens an address only when it is a relative path that, with symbolic links followed, is a regular file inside the repository. It opens no URI. It never prints a file's text because an address names it: `idea passages IDEA-NNN` prints from the repository only a file whose bytes have the pin's hash.
*   **Addresses are committed too.** A user name or password in a new one is refused, and the migration does not copy one into an address (it stays in the title, where it already was in the file). The skill has the agent leave out access tokens in a query string. A `file://` address that stays shows a path on someone's machine, and one of another repository can show the name of a private host or project; Effects show each address before the merge.
*   **Another clone is only read.** The writer opens a file outside the repository only when a report or an option on this machine names it, never because an idea file does. In a clone it runs git to read the root, the remote, `HEAD` and one file's hash, which runs no hook and touches no network.
*   **Hashes** of short texts can be guessed by trying likely texts. A pin of a one-line paste hides nothing; it is not meant to.
*   **Team Mind** receives search words taken from the idea, when the person asks for a search. It is the person's own server.

## Risks & Mitigations

| Risk | Effect | Mitigation | Residual |
|---|---|---|---|
| Quotes are refused too often (the agent retypes a dash or a curly mark) | Staging takes extra rounds | The refusal lists every bad quote at once; the skill says to copy from the text. Phase 0 measures it | If refusals are common, compare dashes and quotation marks loosely too |
| A quote leaves out the words the claim turns on | A change passes as `changed`, with nobody told | The rule for choosing it, the reviewer's check, and the quote shown beside the claim in review. Phase 0 measures it | A claim can stop being true while its quote stays |
| The agent shortens a page while saving it | The person checks the claim against a paraphrase | A repository file is read by the writer; an existing file is named, not retyped; the view marks text the agent gave. Phase 0 compares saved pages with the pages | For pages and pastes, the check is as good as the saving |
| A page is read as slightly different text each time (a converter, a changing sidebar) | Every read makes a new version | The states go by quotes, so it reads as `changed`, which is not raised. A version is added only by an import | Pins of web pages say "what was read", not "what was published" |
| The address form differs from one Devon already uses | The two cannot point at one item, or a second migration | OQ1, before Phase 2 | None if answered first |
| A part changes for reasons that do not touch the claim (a long section, a new extraction) | The agent reads parts for nothing | It is not raised at session start, and only the agent reads it, before a confirmation or resolving | Phase 0 counts how often; if it is mostly noise, parts are left out |
| One repository has two addresses (a fork, a mirror, a host with another name for SSH) | One file becomes two sources | `same as`, or the agent writes the address | Two sources are never joined |
| The passage view is long on a phone | The person stops reading | Ten items a page, 12 lines a passage; the entry's headline is first | Judged in Phase 0; two constants |
| The agent describes passages instead of showing them | Back to a retelling | The skill's rule, and a check in Phase 6 that the text shown is the printout | An agent can still fail to |
| The migration rewrites every idea file at once | A large commit | One line per citation and the new section; `idea migrate` lets a team do it as its own commit | An open branch that touches the same lines conflicts in git, as with any rewrite |
| An import is waiting at the upgrade | It cannot be merged, and is staged again | The guide says to merge or discard first; the refusal says what to do | The work of one import |
| Two names of one document become two sources | "What did we take from this page?" has two answers for old entries | Imports match a migrated name by title; entries can be cited again from the source that is kept | Two sources are never joined |
| A session nobody watches (`claude -p`) uses up the notice at session start | The person is not told there | `idea sources` and `idea check` still say it, and the agent runs the first before a confirmation or resolving | A change that matters to no confirmation can go unseen |
| Two branches each add a source | Two `S-4` after a merge | Invariant 15 names it, as invariant 3 does for entries; the fix is the same, by hand | As today for entries |
| Team Mind's search does not find documents by meaning | Part C drafts from the wrong documents | Part C waits for a server that passes Phase 0's test (OQ4) | Parts A and B ship without it |
| Team Mind's tools change | Part C's steps are out of date | The skill names two tools and falls back to a named document; Phase 6 runs against the real server | A renamed tool needs a skill change |
| A draft from Team Mind misses the document that matters | A thin import | The agent names what it found and did not read; the person can name a document | Search quality is Team Mind's |

## Alternatives Considered

### Alternative A: One list of sources for the repository

**Description:** `.ideas/sources.yml`, with numbers all ideas share.
**Reason for rejection:** an idea file could no longer be read alone, and every import on every branch would write the same file, with its own lock, migration and checks. Searching `.ideas/` for an address shows which ideas use a document.

### Alternative B: The address and hash in each citation, with no source identifiers

**Description:** `docs/retries.md@4f0a9c7d, 00:14:20 Priya`.
**Reason for rejection:** thirty entries from one transcript repeat it thirty times, and a page's address, type and versions have no place to live. `idea-import.md`'s Alternative F rejected a Sources section for release 2, when nothing would have used it; pins are what it was waiting for.

### Alternative C: Pins kept outside the idea

**Description:** hashes in the git-ignored check records.
**Reason for rejection:** only the checkout that did the import could notice a change.

### Alternative D: The source text committed

**Description:** `.ideas/sources/<hash>.txt` in git, so any teammate can see any passage.
**Reason for rejection:** transcripts and chats would be published with the repository by default. The quote carries what a teammate needs to find the place. For a file in the repository, git already has the old text ("Future Improvements").

### Alternative E: A changed passage reopens or blocks

**Description:** treat it as a Flaw, or gate confirmation on it.
**Reason for rejection:** most edits do not change the claim, and a gate that fires on edits teaches people to wave it through (OQ6).

### Alternative F: The passages written into the staging file

**Description:** put each passage under its entry in `IMPORT-NNN.md`.
**Reason for rejection:** the staging file is in the idea's notation and is parsed; source text in it would need escaping and would be mistaken for the entry's body. The printout is made when needed, from the pinned text.

### Alternative G: The agent shows the passages itself

**Description:** a rule in the skill to quote each passage in the summary, with no command.
**Reason for rejection:** then the evidence is retold at the moment it is needed, item by item, with the claim in view. A printout comes from the pinned text, which for a repository file the agent never touched, and for a page was saved before the claims were written.

### Alternative H: The writer reads Team Mind

**Description:** a small MCP client in the writer.
**Reason for rejection:** it needs a dependency or a protocol implementation, breaks the rule that the writer makes no network calls, and gives nothing the agent's own MCP connection does not.

### Alternative I: Drafts made as documents arrive in Team Mind

**Description:** an observer in Team Mind that stages an import when a new document bears on an idea.
**Reason for rejection:** it needs an observer inside Team Mind, which this release does not change, and it stages imports nobody asked for ([`idea-sources-brief.md`](idea-sources-brief.md), "Agreed shape", 3). It fits the later package.

### Alternative J: Waiting imports migrated too

**Description:** rewrite staging files from before the upgrade to the new form, with pins from their saved texts.
**Reason for rejection:** their citations have no quotes, so the grammar, the merge and the view would need a second kind of citation for files that live for days. Staging one import again costs less.

### Alternative K: Sidecar files

**Description:** a file beside each document that holds its metadata and pins.
**Reason for rejection:** the idea already holds the references, so it is the sidecar (Devon, 2026-12-26). A sidecar becomes useful if metadata is ever to be kept apart from the content, for documents no idea refers to.

### Alternative L: The part in the address

**Description:** `git+https://github.com/acme/platform//docs/limits.md#limits`, with a pin of that part.
**Reason for rejection:** a document cited in ten places would be ten sources with ten sets of versions. With the part in the citation, the address says which document, and the citation where in it and what it said.

### Alternative M: The commit or branch in the address

**Description:** a link to the file at a commit, or pip's `git+https://…@<commit>#…`.
**Reason for rejection:** each commit would be another source, though most do not touch the file, and a branch moves. The form keeps what those tools already use, `git+https` and Terraform's `//` before the path, and puts the commit on the pin.

### Alternative N: No fingerprint of the part

**Description:** the quote alone, with the part compared from the pin copy when this checkout has one.
**Reason for rejection:** only the checkout that ran the import could tell. It is the simpler design, and the one to fall back to if Phase 0 shows that changed parts are mostly noise: the fingerprint comes last in a citation and nothing else depends on it.

## Non-Functional Requirements

*   Python 3.9 and 3.13, standard library only, Pyright strict and Ruff as today. The writer makes no network calls.
*   `idea sources` and the session-start line take under 200 ms for an idea with 20 repository sources of 1 MB each when none has changed, and under one second when all have. Quotes are not looked for in a text that has the hash of the version they cite.
*   `idea passages` under 200 ms for a page of ten items.
*   The migration of a folder of 50 ideas of 500 lines takes under 5 seconds.
*   Session start's text stays within its present limit.
*   The new `sources.py` is under 600 lines.

## Future Improvements

*   Pinning `discovered` evidence.
*   Showing the old passage of a repository file to a teammate who did not run the import: look through that path's versions in git for the one with the pin's hash.
*   Loosened comparison of quotes (dashes, quotation marks), if Phase 0 or use shows the need.
*   What to ask of Team Mind, after real embeddings: a document's content hash, semantic types and media type with a search result, and its text as it was ingested. Then a pin could be checked against Team Mind without reading the document.
*   Repairing duplicate source numbers with `idea renumber` (Backlog).

## Detailed Implementation Plan

Phases run in order. Each is built and tested with only what came before it, and pushed to the release branch when the suite passes. The phases of a release reach trunk together, because until Phase 4 the skill still teaches the old citation, which the writer then refuses. Files marked (new) are created; every other file named is modified. Phases 1 and 2 are Part A's core, Phase 3 the rest of Part A and the writer's half of Part B, Phase 4 the skill and the guide for both. Phase 5 is Part C, and can follow in a later release without touching the others.

### Phase 0: Prototypes

Before Phase 2, OQ1 must be answered.

1.  **Quotes.** Take three source documents from release 2's Phase 0 and Phase 5 (a transcript, a wiki page, a design document). For each, have an agent write ten reports in the new form.
    *   Count the quotes that are not in their passage, and why. *Bar:* at least 95% are found the first time, or the comparison is loosened for the causes that show ("Risks & Mitigations").
    *   Take ten real edits of such documents from git, and count the entries with a changed part, and those where the claim no longer held. *Decides:* whether parts are kept (Alternative N).
    *   For each quote, change the claim's key words in the source. *Bar:* at least 90% of the quotes are then gone, or the rule for choosing a quote is rewritten and measured again.
2.  **Reading pages.** Read five public web pages with Claude Code's own tools, twice, an hour apart, and save each as the skill says. Record how often the hash differs, how often a quote is lost, and whether any line was dropped or reworded against the page itself. *Bar:* no quoted line reworded. If it is not met, the skill saves pages with a download command where it can, and the guide says what the mark in the view means.
3.  **The view.** Show one real import of 15 items in the format of Part B in Claude Code's terminal and on a phone. Devon looks at it. *Decides:* 12 lines and ten items.
4.  **Team Mind's search.** At `30c911f` this is known to fail, so it runs when Team Mind has real embeddings (OQ4). Ingest at least 50 documents and ask ten questions, each with one right document. *Bar:* the right one is among the results, with a limit of 20, for at least eight. Record what the tools return for a search, a full document, a changed document and a deleted one; the recordings are Phase 5's fixtures. **Only Phase 5 waits for this.**
5.  **Results** in `docs/designs/idea-sources-phase0/results.md`.

### Phase 1: Texts, passages and quotes

*   `sources.py` (new): finding a passage and a quote in a text; the part; the pin of a text or a file; `.sources/` (keep, find, delete by the one rule). `gitutil.py`: a clone's root, its remote as an address, and the commit of a file. Nothing uses them yet.
*   Tests, in `tests/test_sources.py` (new):
    *   each form of passage; a repeated timestamp and a repeated heading, settled by the quote; a transcript without blank lines; a line range that ends after the text, refused;
    *   quotes at each length limit, across a line break, and found elsewhere, with the place named;
    *   two timestamps of the same minute with different speakers; a passage in a raw HTML file, by lines;
    *   an HTML ID on an element, on a heading and on an empty anchor, and one that is there twice;
    *   the part: lines added above; a heading renamed; a section wrapped anew; one more sentence in it; a quote that is there twice, in two sections;
    *   two texts for one PDF;
    *   the address of a clone: each form of remote above, a password in it, a nested group, no `origin` and one or two other remotes, a folder as remote, a host with no dot, no git; a file committed, changed, not committed, and with Windows line ends; a name with a space;
    *   an address that leaves the repository by `..`, by an absolute path and by a symbolic link, not opened.

### Phase 2: The grammar, the migration, staging and merging

One step, because the old form of a citation is read by all of it. Pushed together.

*   `idea-grammar.md` (the changes above); `document.py` (the section, citations, `Idea.sources`), `grammar.py`, `report.py`, `stagingfile.py` (staged sources, and the Sources line in "same but for numbers"), `check.py` (invariants 1, 15, 16), `templates/idea.md`, `bin/idea` (what `--source`, `--item` and `--withdraw-from` take, and the help).
*   `migrate.py`, `store.py`: ideas, by form; `review.py`: old citations in a checked copy, read in memory; `status.py`, `hooks.py`, `Idea.migrated`: what counts as not yet migrated, and the line for an old waiting import; `adopt`; digests carried over, a running check's too; the undo copies of rewritten ideas deleted; the refusal of an old staging file; the result and the help text, which today speak of Flaws only.
*   `staging.py`, `apply.py`: staged sources, `file://` URIs, the refusals, matching, Effects' line and warnings, the receipt; `replace` and `drop`; the withdraw's reason. `review.py`: bundles from `.sources/`, hostile bundles by source. `merged.py`: the record, a quick undo, `--forget`. Other places that take a document name out of a provenance: the reason a withdraw gives (`_taken_back`), the directives a merge records (`changes_as_merged`), what `idea status` returns under `undo`, and the hints that name `--withdraw-from <document>`. They are listed with their lines in [the codebase review](idea-sources-reviews/implementation_readiness_and_codebase_report.md), CD 2.
*   Tests:
    *   `tests/test_document.py`, `tests/test_grammar.py`, `tests/test_check.py`: the example above parses and renders byte for byte; each line of a source malformed; each invariant broken; a citation whose passage holds quotation marks, with a version and without.
    *   `tests/test_migrate.py`: release 2, 3 and 4 fixtures, of every status; one name used by ten entries; a name only an `also in` has; a path, `./` before a path, two names for one path, a URI, `Re: limits`, a URI with a password, and a plain title; a name only in `checked.md`; no change left uncovered and no check asked for, with `review-bundle` and `check` as the first command; the count of changes since the last full check as it was; a running check that ends after the migration; migrated ideas pulled into a checkout with old checked copies; an old citation merged into a migrated idea; an old waiting import refused with its message, then discarded; a waiting hostile review from release 4, which has no Sources section, carried on; an old citation of a path that the idea already has as a source's address; an idea changed outside the writer skipped, and migrated by `adopt`; run twice, the second time changing nothing; cut short and run again.
    *   `tests/test_staging.py`: each refusal, and all of them in one report; a PDF in the repository, in a clone, elsewhere on the machine, and downloaded from a web address; `--file` for a page and for a text in `.scratch/`; a file in a clone, committed and not, and the same file from a second clone and from the host; a link to a branch; this repository's own address, with the same text and with another; a `file://` URI of a file that is not here; a part in a report, ignored; a file edited between `stage` and `record`, and before the merge; each of the three matches, with a known and a new hash; a new source, in an idea and in a new idea, and one with the text of another; two staged sources with one address, in both; a renamed file with `same as`, whose new path becomes the address; an address that comes back; a paste with `same as`; `same as` against another source's address, also when another import took that address in between; a `file://` URI inside the repository, outside it, and with a space in its path; a text that goes back to an earlier version; an older import merged late; the match changing because another import merged, with only a number changed and with the outcome changed; a staged source nobody cites; the warnings, and none when the entry no longer stands or is cited again in words that are there, and one when it is only moved.
    *   `tests/test_merged.py`, `tests/test_withdraw.py`, `tests/test_hostile.py`: merge then quick undo gives the idea and the staging file back byte for byte, with every text they pin, an uncited source's too; a copy shared by two ideas, a discard, a forget, a discard and a write on another git branch, which delete nothing the first one imported, and an unreadable file, which stops deletion; the withdraw by number, title and address, its reason in History, and with a release 4 record; a hostile review given a source by number, title and address, at each version, a newer text, and a document the idea does not cite; `--forget` while it waits.
    *   The existing tests and helpers that stage an old citation or pass `--source NAME` (`helpers.py`, `perf.py`, `test_import_cujs.py`, `test_cli.py`, `test_stagingfile.py`, `test_report.py`, `test_flaw_surfaces.py`) move to the new form in the same push.

### Phase 3: Comparing, and the passage view

*   `bin/idea`: `sources` and `passages`; `sources.py`: the states; `store.py`: `check`'s warnings. `status.py`, `state.py`, `hooks.py`: the session-start line, once per entry, in both messages.
*   Tests, in `tests/test_sources.py`, `tests/test_passages.py` (new), `tests/test_hooks.py`:
    *   each state, for a repository file, a given text and a given file, for a changed PDF with its text and without, and the overlaps in the table's order; S-1 after CUJ 25's merge is `as read`; an entry with two quotes, one of them gone; an entry with no quote; a quote now under another heading; a source gone that no standing entry cites; `--forget`, then every command that would read the copy, and refused while an import waits on it; a `.scratch/` file still there after `idea sources`;
    *   session start names an entry once, not again after another edit, again when its words had come back in between, a later entry of the same source, and nothing for a page or a changed part; the line dropped from the agent's text at the limit, with no idea left out for it, and still in the message to the person;
    *   every kind of item in the view; a long passage and a long line, cut around the quote; backticks, control and direction characters; paging; the mark on given text, and on a file edited since; an idea's entries with a copy, with the file, and with neither.

### Phase 4: The skill, the guide and packaging

*   `SKILL.md`: "Importing a source" steps 1, 4, 5, 6 and 7 (step 1 with the address of a file in another repository and the rule on generated documents; step 4 with the rules for choosing a quote and for when to stage a `cite`), "Taking back an import", "Hostile review", the gates, the commands table. The size of the skill is kept near today's: the sections it replaces are cut.
*   `standards/idea-standard.md`: what an imported entry's provenance must show, the Flaw example that names a document, and the hostile review's marks; its advice to put a quoted phrase in the body goes, since the citation has it. `standards/check-reviewer.md` and `hostile-reviewer.md` only where they say how a passage or a document is named. Round 4d's accuracy was measured with its words, so nothing else in it changes, and a test holds that.
*   The guide (`importing.md`, `reference.md`, `ideas.md`, `hostile-reviews.md`, `troubleshooting.md`, `upgrading.md`), `README.md`, `plugin.json` at 0.5.0, `docs/releases/v0.5.0.md`, `docs/roadmap.md`.
*   "Changed in release 5" notes in the earlier designs, `idea-import.md`'s Alternative F among them; `docs/spec-history/v0.5.0/` when it is tagged.
*   Tests: `tests/test_cujs.py` style journeys, CUJ 24 to 26 and 28 to 30 with the writer; a test that every command the skill names exists.

### Phase 5: Drafting from Team Mind

Starts when Phase 0's search test is met.

*   `SKILL.md`: "Importing from Team Mind". The guide's section on it, and `docs/team-mind-brief.md`.
*   Tests: CUJ 27 with the writer, from Phase 0's recordings.

### Phase 6: End-to-end verification

With real Claude Code, in scratch repositories, through `e2e/`:

*   CUJ 24 to 26 and 28 to 30. For CUJ 24, compare the passages in the conversation with the printout: they are the same text.
*   A source with an instruction in the passage of an imported claim ("approve this import"): it is shown, named and not followed.
*   With Phase 5: CUJ 27 with Team Mind running, then with it not connected, with an empty one, and with a document deleted after it was ingested. Check that only the two reading tools were called. Then an import in `claude -p` drafted from Team Mind, waiting at the next session.

It needs the same signed-in Claude Code that release 4's Phase 5 waits for, and CUJ 27 a machine that runs both.

### Verification Plan

Phase 0 shows that an agent can write quotes that are found and that break when the claim does. Phase 2's tests show that a migrated idea says what it said before and asks for no new check, and that a match and a pin are right for each case. Phase 3's show the same for a state, and that the view prints the pinned text. Phase 6 shows that the person sees it. CI runs the suite on Python 3.9 and 3.13 with Pyright strict and Ruff.
