# Team Mind brief

How the `idea` plugin fits Devon's larger plan. This is a living document: add to it as the plan takes shape, so an agent working on this repository can see the parts of the overall system and how they connect. The roadmap ([`roadmap.md`](roadmap.md)) says what each release builds; this brief says where it is all heading.

*Started 2026-12-15, from Team Mind's README, `agent-os/product/mission.md`, `roadmap.md`, and the READMEs of SPEC-005 and SPEC-008, at commit `c2805f1` (2026-08-01) of [`gr8routdoors/team-mind`](https://github.com/gr8routdoors/team-mind). Its Markdown plugin and the two tools an import uses were read again in the code at commit `30c911f` on 2026-12-26, for drafting imports from it, after SPEC-012 was merged.*

## What Team Mind is

Team Mind is Devon's knowledge engine: an MCP server with plugins. Its mission is to give AI agents and teams one prioritized source of truth, instead of knowledge scattered across wikis and chats that goes stale.

*   **Ingestion through plugins.** Documents and meeting transcripts come in as bundles. A two-phase pipeline sends them to *processors*, which write records, and then to *observers*, which react to what was written. The first plugin handles Markdown.
*   **Three kinds of type.**
    *   A *semantic type* says what the content means, for example architecture docs. Whoever ingests the content sets it, and it routes the content to plugins.
    *   A *media type* says how the content is encoded, for example Markdown. It is detected from the file and can be overridden.
    *   A *record type* says how a plugin stores the content.
*   **Content hashing** (SPEC-005). Each document's SHA-256 is stored when it is ingested, so the engine knows whether a source changed since it was last read.
*   **Reliability.** Knowledge is ranked by proven usefulness: usage raises its score, and information decays over a half-life. An initial score can be seeded from a hint at ingestion, a plugin default, or zero. Bad items are *tombstoned*: hidden, reversibly, without being deleted.
*   **Document segments.** Records have a parent-child structure: a document and its searchable parts.
*   **Next: Structured Ingestion Contracts** (SPEC-012). Plugins declare an input schema. Tools and agents can then push *pre-structured facts* in, validated where they enter, instead of the plugin extracting facts from raw documents.
*   **Planned: the Curator.** A background process, separate from ingestion so ingestion never slows. It runs pluggable *curation strategies*; the first two are deduplication (the same fact under different URIs) and conflict detection (facts that contradict each other). Each strategy either tombstones an item or marks it for a person to consider. A review surface (an audit report, restore, and a review queue) and a deterministic *Reaper* that purges old tombstones complete it.

## Direction

Devon's direction (2026-12-15):

*   An idea is **one kind of knowledge map structure**. Others will follow, and the `idea` plugin becomes part of the Team Mind ecosystem.
*   **Ideas are published into Team Mind**, and **Team Mind becomes an import source** for ideas.
*   Team Mind's full detail (MIME types at import, knowledge types at ingestion) is more than the `idea` plugin needs. The plugin should stay compatible with it, not copy it.

## Touch points

| Area | In `idea` | In Team Mind | To keep compatible |
|---|---|---|---|
| **Source identity** | Releases 2 to 4 name sources in free text: a path, an address or a title (`imported` provenance, `also in` notes). Release 5 gives each source an identifier, an address and a type, and each citation a hash of the passage it rests on and a reason why ([`designs/idea-sources.md`](designs/idea-sources.md)). | Each document has a URI, a content hash (SHA-256 of its text), one or more semantic types and a media type. The MCP tools return the URI, but not the hash or the types. | Source entries map onto Team Mind's records: address to URI (a URL as it is; a file in another repository is one string too, its page on GitHub or GitLab, or a `git+ssh://` or `git+https://` address), a whole document's hash to content hash, type to semantic and media type. The hash in a citation pins it to the passage it cited; when that passage changes, the entry is named, with its reason, for a person to judge. The plugin computes its hashes itself; until the tools return the types, the agent judges them. TinkerBuild pins links to file hashes in a basic form; Devon has a firmer version in a project that is not yet public. |
| **Consistency** | Release 2's background consistency check records findings that stay open until a person resolves them. | The Curator's conflict detection tombstones a fact or marks it for review. | Keep findings in a form that a Curator strategy, and its review queue, could produce or consume: the entry, what is wrong, a proposed fix, and the decision. |
| **Publishing ideas** | An idea is a file of typed entries with provenance and links. | Structured Ingestion Contracts accept pre-structured facts. | An idea would be published as a contract: entries as facts, links as relations, provenance as source. |
| **Reliability** | Conclusions confirmed by a person, and insights that were discovered or derived. | The initial score is seeded per item and decays per record type. | Confirmed conclusions and stated requirements could start more reliable than derived or assumed entries. |
| **Approvals in headless runs** | Merging an import and confirming a conclusion need a person's approval, which a headless (`claude -p`) session cannot ask for; release 2's checks themselves run complete there. | Nothing for review is built yet. The planned Curator has a review queue that holds items for a person to consider. | A review queue in Team Mind for these approvals, so a headless run can leave them for a person. It is a deliverable of its own, built on Team Mind when it is about to be used (Devon, 2026-12-26), and not part of release 5 ([`roadmap.md`](roadmap.md), "Later: Team Mind deliverables"). |
| **Importing from Team Mind** | The `idea` plugin imports any source the agent can read, and does not know about Team Mind. A separate Claude Code plugin will draft an import from Team Mind when the person asks for one, and hand it to the same review (Devon, 2027-01-01; [`designs/team-mind-import.md`](designs/team-mind-import.md)). | Team Mind answers queries through MCP tools: search returns passages with their document's URI; `get_full_document` returns the document as it is now, not as it was when it was ingested. Since 2026-12-26 (`7403440`) the search finds passages by meaning, with a model on the server's machine. | Team Mind is a source like any other. Its URI fills a source's address, and the text it returns is pinned as read. The import format of the `idea` plugin is all that the two share. Drafting needs a search that finds the right documents, so the search is tested first. |
| **An `ideator` plugin for Team Mind** | None. | Plugins process what is ingested and observe what was written. | A package of its own (Devon, 2026-12-23), later than release 5 (Devon, 2026-12-26): it reads idea files into Team Mind and stages imports from new documents, never merging one. Idea files in git stay the truth. |

## Open

*   **When the rest of the integration comes.** Release 5 covers sources only. Drafting an import from Team Mind on request (a plugin of its own), the review queue, the `ideator` plugin's own package, publishing ideas, and ADRs come later, each on its own ([`roadmap.md`](roadmap.md)).
*   **What Team Mind's tools would have to return** for a pin to come from Team Mind itself: the text as it was ingested, from which a passage's hash is worked out, and the document's semantic types and media type. Its content hash would tell at once that nothing in it changed ([`designs/team-mind-import.md`](designs/team-mind-import.md), "Reading from Team Mind").
*   **Devon's architecture tool.** It is to be added to this repository's view, and fitted into the roadmap and this brief.
*   **Team Mind's specs** beyond the ones listed at the top are still to be read, especially SPEC-012 and the Curator's design when it exists.
