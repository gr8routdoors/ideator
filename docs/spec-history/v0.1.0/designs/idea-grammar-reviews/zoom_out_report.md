# Zoom Out Report: The idea grammar

*   **Target:** `docs/designs/idea-grammar.md` (full file)
*   **Stage:** EGM Stage 5, Initial Zoom Out (Skeptical Architect, then Inventive Catalyst in Mode: REVIEW)
*   **Date:** 2026-12-15
*   **Commit:** 72ad7bf
*   **Context read:** `docs/designs/idea-plugin.md`, `docs/roadmap.md`

Code search note: the repository holds only documents, a vendored copy of EGM (`.claude/skills/egm/`), `README.md` and `LICENSE`. No `plugins/`, `lib/` or `bin/` code exists yet, so no internal component can be reused. The reuse findings below concern established formats and the document's own existing mechanisms.

--------------------------------------------------------------------------------

## Zoom Out (Skeptical Architect)

### Context sufficiency (prerequisite)

Passes. The opening says what the document is for ("defines what an idea is made of and the rules for how the parts fit together"), who uses it (writer, `idea check`, skill, fresh-reader check), and how it relates to the plugin design. The motivation (lost reasoning, plus the four hand-kept failures) lives in `idea-plugin.md` "The Problem" and is reachable through "Used by". A fresh reader can follow both.

### Findings

**1. Major: Release 1 scope grew by three entry kinds that no stated problem asks for (YAGNI)**

*   **Affected scope:** "Decisions made" items 7 to 10 ("The whole grammar is in release 1"); §3 "Requirements and priority", "Options", "Risks"; commit 72ad7bf, which moves Option, Criterion/MoSCoW and Risk out of `roadmap.md` Release 2, where they were listed as "under discussion; not yet designed".
*   **Simplicity rationale:** The problem the plugin exists for (`idea-plugin.md` "The Problem") is lost reasoning and four mechanical failures of the hand-kept files: registry drift, counters from memory, number collisions, no way for others to start one. None of these is caused by a missing Option, Risk or priority. The TinkerBuild evidence came from six kinds (`C`, `A`, `Q`, `I`, `CN`, `D`); the new kinds have no usage evidence. They are not cheap. Risks alone add four states, four directives (`mitigate`, `accept`, `reopen`, `close`), three note forms, a History row with `-` as *New*, a stop rule in "Following forward", a special case in invariant 5, a Resolution line form and an `idea check` report item. Options and priorities add `addresses`, `meets` and `fails`, a `prioritize` directive, a warning, and two more Resolution line forms. The Phase 3 test list in `idea-plugin.md` roughly doubled with this commit. The roadmap's own principle for thresholds ("once real use shows what a bad number looks like") and Decision 1 ("no restrictions until real use shows a need") argue for the same treatment here. Recommendation: ship release 1 with the six proven kinds (renaming `C` to `R` and allowing an optional priority is cheap). Add Option and Risk once real ideas show the gap; they can arrive later as new prefixes without breaking existing files. If Devon keeps them in release 1, the document should give the evidence for that, not only the decision.

**2. Major: Two normative documents restate the same rules, so they can drift (the "registry drifted" failure, now in the specs)**

*   **Affected scope:** Opening: "Where the design document and this one disagree, this one wins, and the design document is corrected."; §7 command/counter table (`record`, `fork`, `prune`, `link`, `retitle`, `budget`, `open`, `resolve`, `archive`, `restore`); §10 rules ("the `--reconcile` flag"); §11 item 11 ("The index lists every idea…"); §2 "Where the file is" column.
*   **Simplicity rationale:** Part 1 claims to describe the model "without reference to how a file is laid out", yet §7 and §10 name CLI subcommands, a CLI flag and the index file. That is the plugin's layer. `idea-plugin.md` restates the same content (subcommand table, "Recording a report", "Integrity check", "Closing", a second state diagram), and the restatements have already drifted. Phase 1 item 5 still says the template holds "the nine sections each holding `*(none yet)*`" (there are now ten sections plus `Resolved` that can be empty). Phase 1 item 4 parses entries as "identifier, headline, provenance, body lines, link lines" with no notes. A "this one wins" clause fixes which document is right but does not stop the drift. Recommendation: keep the grammar to the model (§1 to §6, §8) and the written form (§9, §10 syntax, §11 invariants 1 and 3 to 10). Move the per-command counter table, `--reconcile`, the folder/index invariants (2, 11) and the state diagram's command names into `idea-plugin.md` alone, which should then point to grammar sections and not paraphrase them.

**3. Major: The maturity ladder mixes two different properties, so there are two overlapping ways to settle a question**

*   **Affected scope:** §3 "The maturity ladder" ("Assumptions, questions and options sit at the bottom"); §5 "Legal moves" (`Q`→`I`, `Q`→`CN`, `CN`→`Q`, `CN`→`O`); §5 operation **answer**; §5 "Choosing an option … does not answer the question by itself; the report that promotes the option normally also answers the question"; Example `Q-2 — The job retries 429 responses itself, up to three times.`
*   **Simplicity rationale:** A question, an option and an assertion are different kinds of statement, not different levels of maturity. Putting them on one ladder, with moves that keep the headline unchanged ("headline, provenance, body, links and notes unchanged"), leads to three things. A question can be settled either by *answer* or by promoting it to `I`/`CN`, and nothing says when to use which. Demoting a conclusion produces "open questions" written as statements (the worked example's Q-2), which weakens the re-entry test's "next open question". Choosing an option needs a promote and an answer together, so the author must remember both. Recommendation: settle questions only by *answer* (drop `Q`→`I` and `Q`→`CN`), and demote a conclusion only to `I` or `A` (a doubted claim), with an optional new question that `rests on` it. This removes legal move pairs and one category of reopen cases.

**4. Major: Risk closing is a second removal mechanism, and it contradicts the document's own approach to visibility**

*   **Affected scope:** §3 Risks table, `closed`: "the risk leaves the file and becomes a History row"; §3 "Risks … is never moved"; §5 **close risk**; §6 "For a `closed` row, *New* is `-` … that is where following stops"; §11 invariant 5 exception; compare §3 requirements: "set its priority to `won't`, which keeps it visible".
*   **Simplicity rationale:** The grammar already has a way to retire an entry while keeping its trail: a move to `D` (`killed` or `invalidated`) with a reason. Closing a risk invents a separate path: a non-move removal, a History row pointing nowhere, a special case in following-forward and in the invariants, and a directive gated by `--reconcile`. It also runs against the rule the same commit applies to requirements (keep out-of-scope items visible) and against "Every entry stays where it is" (§2). Recommendation, either of:
    *   (a) Treat `closed` as a fourth state note that leaves the risk in place, like `mitigated` and `accepted`. This removes the `-` History row, the invariant 5 exception and the `close` directive.
    *   (b) Allow `RK`→`D` as `killed` or `invalidated`.

    Either one reuses existing machinery.

**5. Major: Link vocabulary is wider than anything consumes, and two link names collide with operations and statuses**

*   **Affected scope:** §4 link table (14 links); "Decisions made" item 1 ("Link rules stay permissive … The links added … are typed by what they mean").
*   **Simplicity rationale:** Only `rests on`, `contradicts`, `meets`/`fails`, `threatens`, `addresses`, `answered by` and the fork links drive any writer rule or `idea check` output. `supports`, `narrows`, `kills`, `supersedes` and `mitigates` are written, shape-checked and never read. The writer still has to validate their "Points to" column and the escaping list in §9 has to include them. `supports` is `rests on` seen from the other side, so the same fact can be recorded from either end. Two names have more than one meaning:
    *   The `kills` link differs from the `killed` move operation: a `kills` link does not discard anything.
    *   The `supersedes` link, the `superseded` idea status and the "a correction is a new entry that `supersedes` the old one" rule (§10) mean three different things.

    Recommendation: start with the links that something consumes, plus at most one generic link. Rename `kills` (for example to `rules out`). Defer `supports`, `narrows` and `mitigates` until the fresh-reader check or a report needs them.

**6. Nit: Thrash is computed and shown but nothing uses it**

*   **Affected scope:** §6 "Lineage" ("Thrash is counted from History and shown beside the move count. No threshold triggers anything."); `idea-plugin.md` Phase 1 `lineage`, `thrash_count`.
*   **Simplicity rationale:** `movements` already exposes churn. A second metric with no consumer and a deferred threshold (roadmap Backlog) is a speculative feature. Defer it with the threshold.

**7. Nit: Name collisions in the command and directive vocabulary**

*   **Affected scope:** §7 table (`link` command) and §10 (`link` directive); §3 notes table (`reopened` for questions and for risks, with different grammar in §9: "answer now" vs a reason).
*   **Simplicity rationale:** `idea link` edits `resolves_into`, while `**link …**` adds an entry link. Using one word for unrelated operations costs the skill and the agent avoidable confusion. Consider `idea target` (or `resolves-into`) for the command, and `reopened` versus `risk reopened` for the notes.

**8. Nit: A per-line escaping list grows with every new name**

*   **Affected scope:** §9 "Escaping" ("begins with `**`, `#`, `|`, `- ` inside `Resolution`, or `*<link or note name>:*`").
*   **Simplicity rationale:** Each new link or note name widens the set of body lines that need escaping, so growing the vocabulary also changes how existing body text must be written. A stricter, position-based rule (body text cannot start with `*` or `**`, regardless of name) is simpler to state and does not change with the vocabulary.

**9. Nit: Overlap with an established decision-record format**

*   **Affected scope:** §3 Options ("Options make rejected alternatives visible, which is what architecture decisions are reviewed for"), Requirements.
*   **Simplicity rationale:** Requirements with priority, options weighed against them, and the chosen option follow MADR's "Decision Drivers", "Considered Options" and "Decision Outcome". Reusing or citing those terms would make idea files easier to read for teams that already use ADRs, and would give the future "import existing documents" feature (roadmap Release 2) an obvious mapping.

**10. Nit: Open authoring item left in a normative document**

*   **Affected scope:** last paragraph, "Chosen while writing this, for Devon to confirm: prefixes `R` … `O` … `RK`".
*   **Simplicity rationale:** Identifiers are permanent ("Identifiers are never renumbered"), so the prefixes need confirming before any idea file is written. Track this as a release-1 gate.

### Aspects that pass

*   Root problem: moving numbering, counters, History and the index into code addresses the documented failures directly.
*   §6 "allocated vs live" plus following forward through History is a minimal and sufficient answer to "numbers collided" and "citations break".
*   Leaving judgments out of the grammar (§11 "Not in the grammar: judgments") keeps the right boundary between the writer and the fresh-reader check.
*   The header format ("every value is JSON, which is also YAML") avoids a YAML dependency at no cost.

--------------------------------------------------------------------------------

## Inventive Catalyst (Mode: REVIEW)

Genuine contradictions exist; findings follow. Both are advisory.

**1. Major: File size versus a complete trail. Pruning makes a broken answer depend on output that is not saved anywhere**

*   **Affected scope:** §5 "Pruning" ("A pruned question cannot be reopened, because it is no longer in the file. If an answer later stops standing and had answered a pruned question, the writer's result names that question … so the agent can ask it again"); "Decisions made" item 6.
*   **False compromise:** The design accepts that saving space (prune) and keeping the trail correct cannot both hold. When they collide, the integrity event is reported only in the writer's stdout. If the agent drops or misses that one result (compaction, a subagent run, a crash after the write), the reopened question is lost for good, and the file now fails the re-entry test it exists for ("a reader with only the file can state … the next open question").
*   **Proposed resolution (Beforehand Cushioning plus Blessing in Disguise):** In the same write that reopens answered questions, the writer turns the failure signal into a durable entry. It re-adds the pruned question to `Open questions` under a new `Q` number, with the headline kept in the History note and a `derived` provenance pointing at the pruned identifier (or a `reopened` note naming it). The writer already adds content on its own when it reopens unpruned questions (§5 "When an answer stops standing"), so this extends an existing behaviour and does not set a new precedent. A lighter alternative: write a `- <date> · lost question · <headline>` line into `Resolution` or a reserved section, so the signal at least survives in the file.
*   **Secondary liabilities:** The writer now writes a question the agent did not report, which the skill must explain. A new allocation path is needed (provenance for writer-created entries). The file grows back at the moment pruning was meant to shrink it, so the budget warning may fire again.

**2. Major: Ladder maturity versus statement type. Unchanged headlines on moves push the meaning mismatch onto readers**

*   **Affected scope:** §3 "The maturity ladder"; §5 **move** ("headline, provenance, body, links and notes unchanged"); Example Q-2.
*   **False compromise:** The design keeps a move's content unchanged so the trail stays exact, and in exchange accepts that a kind change can produce an entry whose wording does not fit its section (a statement filed as an open question, a question promoted into an insight). It treats exact preservation and kind-appropriate wording as mutually exclusive.
*   **Proposed resolution (Segmentation):** Separate the two properties. The kind (question, option, claim, requirement, risk) is fixed at creation. Maturity (assumed, evidenced, confirmed, discarded) becomes a state of a claim, recorded by a move as now. With that split, a move never needs a rewording, and a demoted conclusion is a claim at a lower state, with an optional new question that `rests on` it. History, allocation and following forward are unchanged. Zoom Out finding 3 is the minimal form of this (drop the cross-type moves).
*   **Secondary liabilities:** Identifiers no longer show maturity at a glance (`I-3` vs `CN-3`), unless the state appears in the heading. Existing TinkerBuild vocabulary and the `idea-standard.md` adaptation would need rework. The section order (`Insights`, `Conclusions`) might merge into one `Claims` section sorted by state, which is a larger change to §9.

Considered and not raised:

*   Permissive links versus checkable meaning (Decision 1). Whether an option really meets a requirement is a semantic judgment and a theoretical limit of a grammar, correctly handed to the fresh-reader check.
*   `--reconcile` restricting subagents to additions. The design states it is an accident guard, not a security boundary, which is a balanced trade-off.
*   One agent session per idea instead of concurrent writes. This is explicitly bounded by evidence and detected by `idea check`. It is a deliberate scope limit, not an unexamined one.
