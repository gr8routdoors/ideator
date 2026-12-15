# Comprehension review: The idea grammar

*   **Target:** `docs/designs/idea-grammar.md` (whole file; FeatureRange = whole file, DetailedRange = N/A)
*   **Stage:** 6, Comprehension (Naive Reader persona, no document standard)
*   **Date:** 2026-12-15
*   **Commit:** 72ad7bf

--------------------------------------------------------------------------------

## What this proposes

The document defines the data model and on-disk format for an "idea": a single Markdown file, with a JSON-valued front-matter header, that records one problem someone is thinking through. The problem is broken into numbered entries of eight kinds. Five sit on a maturity ladder (assumption, question and option at the bottom, then insight, then conclusion). Three sit beside it (requirement, risk, discarded). Entries carry provenance, typed links to other entries, and dated notes. Entries change only through a fixed set of operations: add, link, move (promote, demote, invalidate, kill), merge, answer, prune, fork, plus a few note-adding operations. Every identifier that stops being live gets an append-only History row, so citations can always be followed forward and never break. Part 2 gives an EBNF grammar for the file and for the "report" an agent sends the writer each turn. It also lists eleven invariants that `idea check` verifies and that the writer must never break. Some judgments (whether evidence is enough, whether a conclusion was really confirmed) are explicitly left out of the grammar and handed to a human-style review.

## How the existing system works, per this document

The document describes very little existing system. It presupposes an `idea` plugin, designed in `idea-plugin.md`, with these parts: a writer program (`bin/idea`) that applies reports and commands to idea files; an `idea check` verifier; a "skill" that teaches the grammar to an AI agent; a "fresh-reader check" that reviews judgments; and an "index" that mirrors each idea's header. Idea files live in an "ideas folder", and abandoned or superseded ideas live in its `.archive/` subfolder. An agent talks with "the person" and sends the writer one report per turn. Some directives need a `--reconcile` flag, which signals that the agent has read the whole file. Beyond these names, the document does not explain how the plugin, agent, skill, index or folder are set up or how they interact. I cannot paraphrase that part from this document alone.

--------------------------------------------------------------------------------

## Findings

### F1. Plugin components are named but never defined or linked
*   **Severity:** Major
*   **Affected scope:** Intro (line 10), §2 (line 50, "the index"), §10 (line 399, `--reconcile`), §11 (lines 410, 419, 421)
*   **Description:** The document relies on "the writer (`bin/idea`)", "`idea check`", "the skill", "the agent", "the person", "the fresh-reader check", "the index", "the ideas folder" and "the idea standard". The only link in the document is `idea-plugin.md` in the header, and it is described as a user of this document, not as the place these terms are defined. Invariant 11 ("The index lists every idea with exactly the values in its header") and invariant 2 (status matches folder) cannot be understood without knowing what the index is (file? format? location?) and how the ideas folder is chosen. "The idea standard" (line 421) is the stated home of every judgment rule and is neither linked nor described. The document also says it wins over the design document when they disagree. That makes it a primary reference, so it should at least gloss each of these terms in one line or link to where each is defined.

### F2. The relationship between commands, operations and report directives is not explained
*   **Severity:** Major
*   **Affected scope:** §2 state diagram (line 55), §5 operations table, §7 counters table (lines 238-248), §10 `directive` production (lines 377-378)
*   **Description:** Three overlapping vocabularies appear:
    *   commands: `record`, `open`, `fork`, `prune`, `link`, `retitle`, `budget`, `resolve`, `archive`, `restore`;
    *   operations: add, link, move, merge, answer, prune, fork, confirm, ….
    *   report directives: move, merge, answer, link, confirm, ….

    `link` is both a standalone command (§7, "unchanged" counters) and a report directive (inside `record`, which bumps `update_count`). `prune` and `fork` are operations and commands, but they are not report directives, so a reader cannot tell how they are invoked. `record`, `retitle` and `budget` are never defined. A newcomer cannot tell which entry point performs which operation, or why the same `link` changes the counters in one route and not the other.

### F3. "Live" conflates "has a heading" with "still held", so discarded entries count as live
*   **Severity:** Major
*   **Affected scope:** §6 Numbering (lines 209-212), §4 "Reported by `idea check`" (lines 158-163), §2/§5 "live" uses
*   **Description:** "Live" is defined as "is an entry heading". `D-1` has a heading, so discarded entries are live. Yet §4 contrasts "live entries" with "an entry now discarded", §4 warns about "a live conclusion that `fails` a live `must`", and §5 says an answer stands only if it ends at "a live insight or conclusion". The prose reads as if "live" means "not discarded". It is unclear whether two discarded entries that contradict each other are reported, and whether a `D` entry can be the subject of `link`. The definition and its uses need to agree. Alternatively, the document needs a separate term such as "held".

### F4. Merge is called a move, but invariant 6 only recognizes the four move operations
*   **Severity:** Major
*   **Affected scope:** §5 operations table (line 176, merge "Counts as a move: yes"), §5 Legal moves (line 186), §7 `movements`, §11 invariant 6 (line 414)
*   **Description:** The §5 table says a merge counts as a move. "Legal moves" says "A move names one of four operations", and merge is not among them. Invariant 6 says "every move row is a legal pair from §5, and `movements` equals the number of move rows". A `merged` row (for example `I-2 → I-1`) is not a legal pair, so either it is not a "move row" (and `movements` excludes it, which contradicts the table) or it breaks invariant 6. The example contains no merge, so it does not settle the question. "Move" is used both for the four ladder operations and for "anything that counts toward `movements`", and the reader cannot tell which meaning applies.

### F5. A demoted conclusion produces an "open question" that is not a question, which undermines the re-entry test
*   **Severity:** Major
*   **Affected scope:** §1 re-entry test (line 35), §9 `contract` (line 287), Example `Q-2` (line 469), §5 move rule "headline … unchanged" (line 175)
*   **Description:** The central promise is that a reader can answer "what is the next open question?" from the file. In the example, the first open question is `Q-2 — The job retries 429 responses itself, up to three times.`, which is a statement, because moves keep the headline unchanged. Q-2 is listed before the reopened Q-1, and the document never defines which open question is "next" (first in file? oldest? newest?). As a fresh reader of the example, I could not say confidently what the next open question is. The document should say how a demoted entry reads as a question, and what "next" means.

### F6. The writer rewrites text in ways the rules do not describe
*   **Severity:** Major
*   **Affected scope:** §5 move row (line 175), §10 rules (line 397), Example D-1 and History (lines 510-512, 522) vs day-3 report (line 550)
*   **Description:** The day-3 report gives the move reason as "The client retries 429 responses three times (I-new1)." The stored result differs in two ways:
    *   D-1's body reads "Invalidated: the client retries … (I-1)." The writer prepended "Invalidated:", lower-cased the first word, and replaced the placeholder.
    *   The History note also reads "(I-1)".

    §5 says only that "the reason becomes the first body line". §10 says placeholders are replaced, but §4 says identifiers in prose are "not checked". Nothing states that placeholders are substituted inside free-text reasons and bodies, or that a prefix is added. A reader who implements or audits the writer from this document would get a different file.

### F7. The `answered by` "allowed on" rule contradicts reopened questions
*   **Severity:** Nit
*   **Affected scope:** §4 table (line 150) vs §5 reopen rule (line 197), §11 invariant 8, Example Q-1
*   **Description:** §4 says `answered by` is allowed on "resolved questions only". Reopened questions sit in `Open questions` and keep their `answered by` line (Q-1 in the example), and invariant 8 relies on this. The table should mention the reopened case.

### F8. Undefined consequences for `supersedes`, `budget_lines` and `resolves_into`
*   **Severity:** Nit
*   **Affected scope:** §4 `supersedes` (line 143), §10 correction rule (line 398), §7 header fields (lines 235-236)
*   **Description:**
    *   A correction is "a new entry that `supersedes` the old one", but the document never says what happens to the superseded entry. It stays a live heading, and `idea check` reports nothing about it, so the file presumably holds two conflicting live claims.
    *   `budget_lines` is "Size budget for the file", but nothing says what happens when the file exceeds it (a warning? refusal? a prune?).
    *   `resolves_into` ("what this thinking is for") gives examples but no rule on how it is used.

### F9. "Next rung" is inaccurate for some promotions
*   **Severity:** Nit
*   **Affected scope:** §5 Legal moves, `promoted` row (line 190)
*   **Description:** "The entry earned the next rung", yet `Q→CN` and `O→CN` skip the insight rung, and §3 says "an unevidenced insight is an assumption or a question". A sentence explaining why a question or option may jump straight to conclusion would help.

### F10. The grammar uses nonterminals it never defines
*   **Severity:** Nit
*   **Affected scope:** §9 and §10 EBNF
*   **Description:** These nonterminals are used but not defined: `q-id`, `cn-id`, `r-id`, `rk-id`, `o-id`, `refs-or-placeholders`, `body-line`, `text-line`, `person`, `location`, `document`, `passage`, `reason`, `summary`, `note`, `json-date`, `json-string-array`, `integer` and `digit`. Most can be guessed, but `json-date` is not a JSON type (a quoted date string, as the example suggests?), and `person` (free text? a registered name?) matters for `confirmed by` and `accept`. `idea-id` allows leading zeros beyond three digits (`IDEA-0001`), while entry numbers forbid them. It is not clear whether that is intended.

### F11. Smaller unstated rules
*   **Severity:** Nit
*   **Affected scope:** §3 Risks (line 101), §3 Risks paragraph (line 110), §5 Forking, Decisions made (line 571)
*   **Description:**
    *   "Risks … cannot be moved" does not say whether risks can be merged.
    *   §3 line 110 says a risk is reported when its threatened entries are all "discarded or pruned". Following forward, a pruned question resolves to its live answering entry, so it is unclear how a pruned target is detected.
    *   It is not stated whether a forked open question can still be answered or moved.
    *   The header names Devon as author, yet the closing line says the prefixes were "Chosen while writing this, for Devon to confirm", so it is unclear who wrote the document.
