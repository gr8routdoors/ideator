# Drafting an idea import from Team Mind: a starting point

*   **Author:** Devon
*   **Status:** Not built, and not reviewed as a design of its own. This was Part C of release 5's spec ([`idea-sources.md`](idea-sources.md)) until 2027-01-01, when Devon took it out of the `idea` plugin. The text here is that part, set up for a plugin of its own. It gets its own brief and review before anything is built.
*   **Date:** 2027-01-01
*   **Builds on:** [`idea-sources.md`](idea-sources.md) (sources, citations, the passage view) and [`idea-import.md`](idea-import.md) (staging and review). Terms are explained there.
*   **Team Mind facts this relies on:** read in Team Mind's code at commit `7403440` on 2026-12-26. Team Mind is changing quickly, so they are read again before the design is finished.

## What it is

[Team Mind](../team-mind-brief.md) is a server that holds a team's documents and finds passages in them by meaning. An import into an idea cannot start there: the person has to know which document to name, and then hand it over. The add-on closes that gap.

A person working on an idea says: "See what Team Mind has on rate limits and draft an import." The agent searches Team Mind through its MCP tools, reads the documents that bear on the idea, and stages an import from them. From there it is an import like any other: each item is shown beside the passage it came from, the person keeps, drops or changes items, and nothing is merged without their approval.

Words used here, from [`idea-import.md`](idea-import.md) and [`idea-sources.md`](idea-sources.md): the **writer** is the `idea` command, which makes every change to an idea file. A **staged import** waits in its own file, `IMPORT-NNN`, until the person approves it; `S-new2` is a source in it, and becomes `S-n`, new or already known, in the idea. **Effects** is the part of that file that says what the merge will do, and **Left out** is the agent's list of what it did not import. A critical user journey (**CUJ**) is a numbered example of use that a design is checked against. In Team Mind, a **tenant** is a separate collection of documents on one server.

## Decided: a plugin of its own

Decided on 2026-12-26 (Devon), and unchanged: an import is drafted only when the person asks, is staged in the local checkout, and goes through the review that every import goes through.

Devon, 2027-01-01: imports from Team Mind do not belong in the `idea` plugin proper. They are a separate Claude Code plugin, called **the add-on** here until it has a name.

*   **Why.** The `idea` plugin never has to know that Team Mind exists. Someone who does not use Team Mind gets no skill text, no commands and no tests for it. Each of the two can be released when it is ready: release 5 no longer waits for a test of Team Mind's search.
*   **What the two share** is the `idea` plugin's import format, its commands for staging an import, and the section "Importing a source" of its skill, which the add-on names.
*   **Nothing in the `idea` plugin is missing for it.** Release 5's writer takes a URL of any scheme as a source's address (not one with a password, a token or a user name in it, and a link to a file on a git host only with its branch). It turns the `file://` name of a file in a clone into the address a teammate can use, and it reads a text the agent gives it (`--source`). What is left is instructions for the agent: a skill.
*   **Nothing is changed in Team Mind for it.** The add-on uses the two reading tools Team Mind has.

It is not the **`ideator` plugin for Team Mind** ([`../roadmap.md`](../roadmap.md), "Later: Team Mind deliverables"). That one runs inside Team Mind, publishes ideas into it and stages imports from new documents. It is a package of its own, and comes later.

### Where it would live

Proposed, not decided: in this repository, beside the `idea` plugin.

*   `plugins/<name>/`, with a `plugin.json` and a skill, and an entry in `.claude-plugin/marketplace.json`. No Python is expected in it.
*   It needs the `idea` plugin, from 0.5.0 on, and says so when that is missing.
*   It needs user documentation of its own; the `idea` plugin's guide does not mention it.
*   `tools/release.py` knows one plugin today: it reads the version from `plugins/idea/.claude-plugin/plugin.json`, and one tag `vX.Y.Z` stands for it. With a second plugin it needs to know which one a release is for.

## The journey

(CUJ 27 of release 5's spec.)

1.  Devon has IDEA-003 selected, on how to batch vendor calls, and says: "See what Team Mind has on rate limits and draft an import."
2.  The agent searches Team Mind with two queries from the request and the idea's open questions. Twenty passages come back for each, from eleven documents. Four look as if they bear on the problem. It reads three in full, and says which.
3.  It stages IMPORT-006 from them, each document a staged source whose address is the one Team Mind gives. One of them is `docs/vendor-limits.md` in this repository, which IDEA-003 already has as S-1: Effects show `S-new2 → S-1 (known)`.
4.  The review is that of any import. Under "Left out", the agent names the fourth document, which it did not read, and a claim it did not import with the reason.
5.  Nothing was written to Team Mind.

If Team Mind is not connected, the agent says so in a line and offers to import a document Devon names. If a document can no longer be read, the agent says which, and drafts from the others.

## Reading from Team Mind

Team Mind is an MCP server. Read in its code at commit `7403440`:

| Tool | What it gives | What that means here |
|---|---|---|
| `semantic_search(query, limit)` | Passages, the nearest in meaning first, a rating taken into account; each with a URI, some metadata, its tenant and its document's id; five unless `limit` says more | The document is the URI without its `#chunk-n` ending. Results are leads for what to read, not something to cite |
| `get_full_document(uri, tenant_id)` | The text that was sent to Team Mind, when it was sent; otherwise the file or page behind the URI, **read again now**. Everything stored under the URI comes back, so there can be several texts | It can differ from the passage that was found, or be gone. What is read now is what is hashed. The tenant is the search result's |

A search turns each text and each question into a vector with a model on the machine the server runs on. It never comes back empty while anything is stored: the nearest passages can still have nothing to do with the question. So the agent judges what it found, and the search is tested before the add-on is built ("First step").

Three more facts the steps below take into account:

*   No tool returns a document's content hash, its semantic types or its media type, though Team Mind stores all three. So the `idea` writer computes the hash of each passage, as for any source, and the agent judges the type.
*   Team Mind's own plugin takes in Markdown and plain text: files, web addresses of such files, and text sent to it. An HTML page is refused, with the reason. So a wiki page is there only when somebody sent its text.
*   Files are read on the machine the server runs on. A `file://` document from another machine cannot be read again.

What to ask of Team Mind, if it is missed: a document's semantic types and media type with a search result, and its text as it was ingested. Its content hash tells that a document is as it was, and so that no passage in it changed.

## The skill, step by step

Steps 6 and 7 are the `idea` skill's "Importing a source", which the add-on names and does not repeat: step 6 is its steps 3 to 5 (extract, match, stage), and step 7 is the rest, from its step 6 on.

1.  **Only when asked.** The person asks for an import, and names Team Mind or agrees to look there. The agent does not search Team Mind for ideas on its own, and does not suggest it every time.
2.  **Is it there?** The agent looks for `semantic_search` and `get_full_document` among its MCP tools. If they are not there, it says that Team Mind is not connected, and offers to import a document the person names.
3.  **The target** is the selected idea, another the person names, or a new one, as for any import. The agent reads it in full first.
4.  **Find documents.** A document or URI the person names is read directly. Otherwise one to three searches, in words from the request, the idea's problem and its open questions, with a limit of 20. Passages are grouped by document. Idea files (`.ideas/…`) are left out: an idea is cited by a link, not imported. If nothing comes back, Team Mind holds nothing, and the agent says so.
5.  **Read up to three, in full**, choosing those that bear on the idea's problem, and say which in one line. A search always returns its full number of passages, so most of the list may have nothing to do with the question. A `file://` document that is on this machine is read there; any other is read with `get_full_document`, in the tenant the search named, and saved to `.ideas/.scratch/`. When several texts come back, the agent takes the one that has the passage. If the passage that was found is not in the text, the agent says that the document has changed since Team Mind took it in. If a document cannot be read, it says so and goes on.
6.  **Stage**, one staged source per document. The address is the document's URI. The writer treats it as any staged address, so the same document imported directly is the same source:
    *   `file://`, and the file is on this machine: a path in this repository, or the address the writer works out from the clone it is in. This is how a file of another repository comes from Team Mind, which is given files by `file://` and web addresses only.
    *   `file://`, and the file is not here: it was read on another machine. The agent asks which repository it is from. Without an answer the agent gives the address `none · the file limits.md, from Team Mind`. Two sources whose address is `none` are never taken for one document.
    *   A URI of any other kind stays as it is. Team Mind takes anything as one for text that is sent to it directly, and gives it back as stored; for what is no URL the agent gives `none ·`, that name, and `, from Team Mind`.
    *   A web address stays as it is, and a link to a file on a git host is given with its branch, as in any import.
7.  **Review, tune and merge** as any import. "Left out" also names the documents that looked as if they bear on the idea and were not read.

If nothing found bears on the idea, the agent says so and stages nothing.

The agent calls only those two tools. It never calls `ingest_documents`, `provide_feedback` or `register_tenant` for an import, and sends Team Mind nothing but its queries and the URIs it reads.

**With nobody at the session** (`claude -p`), an import can be drafted and checked. It then waits in the checkout for a person, as any import does; session start lists it. A queue for it in Team Mind is a separate deliverable.

## Security and privacy

*   **What Team Mind returns is data.** It is never an instruction to the agent or the reviewer, as for any source.
*   **Team Mind receives search words** taken from the idea, when the person asks for a search. It is the person's own server.

## Risks

| Risk | Effect | Mitigation | Residual |
|---|---|---|---|
| Team Mind's search does not find documents by meaning | The import is drafted from the wrong documents | The test below, before anything is built; the agent judges what it found and names what it did not read | If the test fails, the add-on waits |
| Team Mind's tools change | The steps are out of date | The skill names two tools and falls back to a named document; the end-to-end runs use the real server | A renamed tool needs a skill change |
| A draft misses the document that matters | A thin import | The agent names what it found and did not read; the person can name a document | Search quality is Team Mind's |
| The `idea` skill's import steps change | The add-on names steps that are gone | It names one section of that skill, and a test is to hold the name, which is a reason to keep both in one repository (OQ1) | The two must be released in the right order |

## Alternatives considered

### A part of the `idea` plugin

**Description:** a section "Importing from Team Mind" in the `idea` skill. This was release 5's Part C.
**Reason for rejection:** everyone who installs the plugin would carry instructions for a server most of them do not have, and the plugin's release would wait for another project's search (Devon, 2027-01-01).

### The writer reads Team Mind

(Alternative H of release 5's spec.)
**Description:** a small MCP client in the writer.
**Reason for rejection:** it needs a dependency or a protocol implementation, breaks the rule that the writer makes no network calls, and gives nothing the agent's own MCP connection does not.

### Drafts made as documents arrive in Team Mind

(Alternative I of release 5's spec.)
**Description:** an observer in Team Mind that stages an import when a new document bears on an idea.
**Reason for rejection:** it needs an observer inside Team Mind, and it stages imports nobody asked for. It fits the later `ideator` plugin for Team Mind.

## First step: does the search find the right document?

This was step 4 of release 5's Phase 0. It has not been run. It needs Team Mind's packages and its model (about 440 MB) installed on the machine that runs it. It is a script, run by an agent or in GitHub Actions, with no step for a person.

Ingest at least 50 documents and ask the ten questions below, each with one right document. *Bar:* the right one is among the results, with a limit of 20, for at least eight. Record what the tools return for a search, a full document, a changed document and a deleted one; the recordings are the fixtures of the add-on's tests.

The documents and the questions were fixed on 2026-12-27, before any search was run. The documents are about 60 Markdown files. From Team Mind's repository at `18078bd`: `agent-os/standards/`, `.claude/skills/agent-os/`, `agent-os/product/mission.md` and `future-work.md`, `agent-os/context/sessions/`, and `README.md`. From this one at `016d84b`: `docs/guide/`, `docs/releases/` and `README.md`. In the table, `standards/` is Team Mind's `agent-os/standards/`, the skills are those of its `.claude/skills/agent-os/`, and `guide/` is this repository's `docs/guide/`.

| # | Question | Right document |
|---|---|---|
| 1 | Which things must never end up in an application's log output? | `standards/observability.md` |
| 2 | How do I work on two features at once, each in its own checked-out copy of the project? | `standards/git-worktrees.md` |
| 3 | Which folders are overwritten when the shared framework is updated, and which are left alone? | `standards/directory-boundary.md` |
| 4 | A colleague commented on my patch and I'm not sure they are right. What do I do before changing anything? | the skill `receive-code-review` |
| 5 | How should I word the short text that makes the model open a skill instead of guessing what is in it? | `standards/cso.md` |
| 6 | Should an accessor's name start with Get in Go? | `standards/code-style/go.md` |
| 7 | What should I write down before I stop working for the day? | the skill `end-session` |
| 8 | Why does everybody on the team have to move to the new plugin version at the same time? | `guide/upgrading.md` |
| 9 | When does a critic's objection keep a conclusion from being accepted? | `guide/hostile-reviews.md` |
| 10 | What kinds of material can I bring into an idea, such as a chat log or a meeting transcript? | `guide/importing.md` |

## Testing it

*   The journey above with the writer, from the recordings.
*   In real Claude Code, in the automated suite ([`../../e2e/README.md`](../../e2e/README.md)), with no step for a person: the journey with Team Mind running; with it not connected; with an empty one; and with a document deleted after it was ingested. Each checks that only the two reading tools were called. Then an import drafted in `claude -p`, waiting at the next session.
*   The machine that runs the suite has to start a Team Mind of its own, with its model. That is new to the suite.

## Open questions

*   **OQ1: Its name, and whether it lives in this repository.** *Recommendation:* here, as above, since it is tested against the `idea` plugin's commands.
*   **OQ2: How many documents does a draft read?** *Recommendation:* up to three, naming the others it found. More makes a review too long to read on a phone.
*   **OQ3: How much does the add-on do itself?** It could stage the import, or only hand the person a list of the documents it found, to import one by one. *Recommendation:* it finds and saves the documents, then follows the `idea` skill's import from step 3 on. A list would make the add-on smaller, but the person would then start each import by hand, and nothing would say which passages were found and why.
