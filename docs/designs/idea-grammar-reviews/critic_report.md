# Stage 7: Critic Review

* **Target:** `docs/designs/idea-grammar.md`, FeatureRange: whole file, lines 1–571 (commit 72ad7bf)
* **Context:** `docs/designs/idea-plugin.md` (the plugin design that implements the grammar)
* **Stage:** 7 (Critic Review), single pass
* **Date:** 2026-12-15
* **Reviewers:** egm-design (standard: feature-spec-standard), egm-structural (standard: feature-spec-standard), egm-style
* **Focus requested:** internal consistency of model (§1–§8) against written form (§9–§10), coverage of every kind, link, note and operation, validity of the worked example, and ambiguities that would let two implementers build different parsers or writers.

Severity: **Blocker** (two conforming implementations would disagree, or the document contradicts itself on a rule the writer or `idea check` enforces), **Major** (a gap or contradiction that an implementer must guess at, or a standard requirement not met), **Minor** (local wording, completeness or polish).

Totals: 3 Blockers, 17 Majors, 21 Minors.

---

## egm-design (3 Blocker, 12 Major, 11 Minor)

### Blockers

* **B1. An imported claim cannot "earn its way up" to a conclusion without breaking invariant 10.**
  §3 *Provenance*: "A conclusion cannot be `imported`: an imported claim enters as an insight or an assumption and earns its way up." §5 *move*: content is re-filed with "headline, provenance, body, links and notes unchanged". §11 invariant 10: "No `CN` entry has `imported` provenance." An `imported` insight promoted `I`→`CN` therefore keeps `imported` provenance and breaks invariant 10, which "the writer never produces". One writer will refuse the promotion (the insight can never become a conclusion, contradicting §3), another will allow it (and `idea check` fails the file), a third will rewrite the provenance (contradicting §5). Decide: either the promotion is refused, or a move to `CN` replaces/annotates `imported` provenance (for example the CN must carry `confirmed by`), or invariant 10 applies only to entries *added* as `CN` (checkable only through History). The same question applies to `Q`→`CN` and `O`→`CN` from an imported question or option.

* **B2. `merge` is "a move", but a merge row cannot satisfy invariant 6, and `movements` is defined two ways.**
  §5 operations table: **merge** … "Counts as a move: yes". §5 *Legal moves*: "A move names one of four operations, and only these pairs are allowed" (promoted, demoted, invalidated, killed; no same-kind pair). §7: `movements` = "Number of History rows that are moves"; counters table: "+ moves in the report". §11 invariant 6: "Every move row is a legal pair from §5, and `movements` equals the number of move rows." A `merged` row is `X-n → X-m`, which is not a legal pair. If merges count as moves, every idea with a merge fails invariant 6; if they do not, the operations table is wrong and `movements` differs between implementations. Related open points that change counts and parsers: whether risks (§3 "never moved") and discarded entries (§5 "cannot be moved") may be merged; whether a question in `Resolved` may be merged; and what happens to the removed entry's links and notes (dropped? copied onto the kept entry?). State the merge rules explicitly and make invariant 6 and `movements` say which History operations they count.

* **B3. The order in which a report is applied is undefined, and the outcome depends on it.**
  §10: a report is "new entries and directives, in any order". Rules: placeholders are replaced "with the next allocated number of its prefix"; "Within one report, links to an entry the same report moves are rewritten to its new identifier"; "Directives name live identifiers only." Unspecified, each changing the resulting file:
  1. Numbering order: if a report has `Q-new1` and also `**move CN-1 → Q**`, which gets `Q-2`? Are placeholders numbered by order of appearance or by placeholder number (`R-new2` before `R-new1`)?
  2. Directive sequencing: does `**answer Q-1 by CN-1**` followed by `**move CN-1 → Q**` answer and then reopen in the same write, or is it refused? Can a directive name an entry an earlier directive moved (it is no longer live; the agent cannot know its new number because moves have no placeholder)? Are two moves of the same entry allowed?
  3. Reopening (§5 "When an answer stops standing") runs after all directives (plugin design says "then reopens") or after each move?
  4. A placeholder defined twice, or a new entry whose links cite a placeholder of a kind that is then moved.
  Specify a fixed application order (for example: allocate placeholders in appearance order per prefix; apply directives in report order against the state after earlier directives; rewrite subjects and targets through the report's own moves; reopen last) and the refusal cases.

### Majors

* **M1. The worked report is invalid under §10: placeholders appear in provenance and in reason text, which the EBNF does not allow or define.**
  Example report: "`derived` · from I-new1 · 2026-12-15" (twice) and "**move A-1 → D** · invalidated · The client retries … (I-new1)." §10 only extends `link-line` to accept placeholders (`new-link-line = link-line, where any entry-id may also be a placeholder`); `new-entry` uses the plain `provenance` production, whose `entry-ref` cannot be a placeholder. The stored file shows `(I-1)` in both the History note and the D-1 body, so the writer also substituted a placeholder inside free-text `reason`, which no rule says. Either allow placeholders in `derived · from` and define substitution in reason text, or change the example.

* **M2. What counts as a citation is unclear, so invariant 4 is unimplementable as written.**
  §4: "A **citation** is an identifier on a link line, a note or in History. An identifier mentioned in body text is prose." Problems: (a) `derived · from` provenance references are not listed, so they are neither checked by invariant 4 nor clearly followed forward, yet they are the most structural cross-reference in the file; (b) "in History" and "a note" include free-text reasons (`*mitigated:* … · reason`, the History *Note* column), so any identifier-shaped token in prose ("see CN-9 later") becomes a checked citation, while the same text moved into a D body (§5 "the reason becomes the first body line") becomes unchecked prose. List the exact citation positions (link targets, provenance `from` list, `answer now` target, History *Old*/*New*) and declare reason/note free text to be prose.

* **M3. §4 "Allowed on" contradicts §5 and the example for `answered by` and `forked to`.**
  §4: `answered by` is allowed on "resolved questions only"; `forked to` on "open questions only". §5 *When an answer stops standing*: a reopened question "keeps its `answered by` line as a record", and the example's open Q-1 carries `*answered by:* CN-1`. Invariant 8 also expects open questions with `answered by`. A checker built from §4's table fails the example. Similarly, nothing says whether a forked question may later be answered (then `forked to` sits on a resolved question). Make §4's column describe where the link may *sit*, not only where it is first added.

* **M4. The `link` directive's source-kind check and invariant 7's "carried by a move" exception cannot be implemented deterministically.**
  §10: "Link targets are checked against §4's 'Points to' column when written" — nothing says the *source* is checked against "Allowed on", so `**link Q-1** · meets · R-1` is not refused. Invariant 7: "A note or link carried by a move may also sit on the entry it moved to, which History shows." History records the move but not which links/notes existed at the time, and links are undated, so a checker cannot distinguish a `meets` carried from a CN from one added to the Q afterwards. Also §4 "'Points to' is checked when the link is written" means `idea check` never checks targets, so a hand-edited `meets: Q-1` passes the integrity check. State: directives check both columns; `idea check` checks source kind with the rule "allowed if the entry, or any entry in its lineage, was of an allowed kind"; and whether check re-validates targets.

* **M5. Chronology inside an entry is not recoverable, which weakens §5's "latest `answered by`" rule and invariant 8.**
  `entry-X` forces all link lines before all note lines; links carry no date. A second `answered by` added after a `reopened` note is written above that note. Invariant 8: "every open question with an `answered by` line also has a later `reopened` note" — "later" by line order is always true (notes follow links), and by date is undecidable (links are undated). An open question answered twice and reopened once therefore passes, though the second answer should have put it in `Resolved`. Fix by dating `answered by` lines, or by requiring the count of `reopened` notes to equal the number of `answered by` lines (for open questions) or one less (for resolved ones), and by saying new link lines are appended after existing link lines.

* **M6. Ambiguous delimiters in free-text fields; no escaping rule for them.**
  §9 EBNF leaves `person`, `location`, `document`, `passage`, `reason`, `summary`, `note`, `title`, `headline`, `text-line`, `body-line` undefined. Productions split on `" · "`, `", "`, `" in "` and `" ("`: `` "`imported` · " document ", " passage `` (a document title with a comma), `"*accepted by:* " person " · " date " · " reason` (a reason containing " · "), `open-item` / `risk-item` with parentheses, `"- " date " · superseded by " idea-id " · " reason`. §9 *Escaping* covers only line-initial structure and `|` in History notes. Two parsers will split these differently. Define each terminal's forbidden characters (e.g. no `" · "` in person/location/document, passage is "the rest of the field") and how they are escaped or refused.

* **M7. Escaping is not reversible for a body line that really starts with a backslash.**
  §9: "The backslash is stored as written and removed when the file is read." A body line whose text starts with `\` loses it on read; the rule must say every line beginning with `\` gets one more `\` on write. The list also omits lines that would read as structure in other positions: a body line equal to `*(none yet)*`, `---` at file start, `### Resolved`. The mention of "`- ` inside `Resolution`" refers to body text in a section that has no body text. Also unclear: whether escaping applies to headlines, and whether `\|` inside a note containing `\` is ambiguous.

* **M8. Blank-line handling cannot be parsed from the stated rules, and the example report violates them.**
  §9: blank lines between blocks are ignored "except inside entry body text, where they are kept". A blank line after the last body line is either body (kept) or separator (ignored); the EBNF has no blank-line production at all. §10: report items are "separated by blank lines", yet the example ends with two directives on consecutive lines (`**move A-1 → D** …` / `**move CN-1 → Q** …`). Say that trailing blank body lines are dropped (or forbidden), and that directives are one per line with blank lines optional between directives (or fix the example).

* **M9. `new-link-line = link-line …` admits `answered by` and `forked to` on new entries.**
  §10 reuses `link-line`, which includes `"*answered by:* " entry-id` and `"*forked to:* " idea-id`. §4 says those are added only by *answer* and *fork*. A new `Q-new1` carrying `*answered by:*` would be "Open" by filing rule yet answered. Exclude them from `new-link-line` (and say whether `addresses` on a new option may target a placeholder question).

* **M10. Directive preconditions and risk state transitions are not specified.**
  Unstated: `reopen` on an `open` risk; `mitigate` on a `mitigated` or `accepted` risk; `confirm` on an already confirmed CN; `prioritize` to the current priority; `answer` of a forked question, of a question by an entry in another idea, or by a placeholder question; `close` of an `open` risk. §3 says "A newer note of the same kind replaces an older one in effect", but risk state notes have *different* kinds (`mitigated`, `accepted by`, `reopened`), so that rule does not determine a risk's current state; state that the latest state note by line order wins. Also "When every entry a risk threatens has been discarded or pruned" conflicts with *Following forward*: a pruned question follows forward to its live answering entry, so it never counts as gone.

* **M11. Feature-spec standard: no Alternatives Considered for grammar choices.**
  The Alternatives Rule requires rejected options with concrete trade-offs. *Decisions made* records choices ("no separate Criterion kind", "Link rules stay permissive", "Constraints are renamed **Requirements**") without the rejected alternatives or reasons. The plugin design's Alternatives A–N cover architecture, not grammar (per-prefix numbering vs global numbering, MoSCoW vs weighted criteria, risks as a kind vs a link annotation, `merge` vs `supersedes`, undated links, Markdown-with-EBNF vs the JSON-store alternative G as it applies to escaping). Add a short alternatives section, or cite the plugin section for each.

* **M12. Feature-spec standard: no Risks & Limits for the grammar itself.**
  Unstated limits that an operator will hit: History and Discarded grow monotonically and count toward `budget_lines`, while the only reducing operation (`prune`) applies to answered questions and itself adds a History row; following forward across ideas requires reading other files (including `.archive/`) and fails if an idea file was hand-deleted; cross-idea `fails` makes a conclusion's warning depend on another idea's current priority note; `date` is "local time", so teammates in different zones can produce `updated` < `opened` or out-of-order History. Add a limits section with mitigations or explicit acceptance.

### Minors

* m1. §7 defines `last_progress` as "Date a conclusion was last added … or a question was last answered", but `open`/`fork` set it to today with neither. Define it as "date opened, or …".
* m2. §5 *move* does not say where the moved entry is filed (end of its new section is implied by the example's Q-2 before Q-1). Say it, as **add** does.
* m3. §5 claims "Every change to an idea is one of the operations below"; `retitle`, `budget`, `resolves_into` changes, `resolve`, `archive`, `restore` are not in the table. Narrow to "every change to entries".
* m4. §8/§9: the `fails a must` resolution line uses `entry-id " fails " entry-id`, but `fails` may point to a requirement in another idea (§4); use `entry-ref`.
* m5. Legal moves allow `Q`→`CN` but not `A`→`CN`, and `O` cannot become `I`; give the reason, or align.
* m6. Thrash counts `demoted`/`invalidated` after `promoted` but not `killed`; say whether that is intended.
* m7. A promoted-after-demoted conclusion still carries its old `confirmed by` note and reads as confirmed (Decision 6). Consider requiring the writer to report this, since §3 makes confirmation what earns `CN`.
* m8. Requirements "need a source: said by a person or found", but nothing refuses `assumed` or `derived` provenance on an `R`, and it is not listed among the judgments in §11. Say which.
* m9. `json-date`, `json-string-array`, `integer` (sign? leading zeros?) undefined; `budget_lines` ≥ 100 is in the plugin design only; no invariant ties header `title` to the title line, `reports_since_progress` ≤ `update_count`, or `status` to the last `Resolution` event.
* m10. `idea-id = "IDEA-" digit digit digit { digit }` admits `IDEA-0001` alongside `IDEA-1000`; state zero-padding to exactly three digits minimum and no further leading zeros, as `number` does.
* m11. Invariant 11 ("exactly the values in its header") does not match the index format in the plugin design (it adds `archived` and omits several header fields).

---

## egm-structural (0 Blocker, 2 Major, 5 Minor)

### Majors

* **M13. Required standard sections are absent.**
  The feature-spec standard names Problem Statement, Goals & Non-Goals, Proposed Architecture, Alternatives Considered, Risks & Mitigations. The document has Part 1/Part 2, *Example* and *Decisions made* only. The problem and goals are implied in the preamble ("This document defines what an idea is made of…"); there is no Non-Goals, Alternatives or Risks section (see M11, M12). If this document is intentionally a normative appendix of `idea-plugin.md`, say so in the metadata block and point each missing section to its home in the plugin design.

* **M14. The plugin design's summary of the grammar is out of date with this document, which it says wins.**
  `idea-plugin.md` *Recording a report*: "directives (`move`, `merge`, `answer`, `link`)" — §10 defines ten directives (adds `confirm`, `prioritize`, `mitigate`, `accept`, `reopen`, `close`). `idea-plugin.md` *Integrity check* lists the checks `idea check` runs and omits invariant 7 (note and link placement), invariant 8 (resolved questions' answers stand) and invariant 10 (no imported CN). Per the preamble ("the design document is corrected"), list these for correction so an implementer reading the plugin design builds the full checker.

### Minors

* s1. Heading levels are sound (H1 → H2 parts → H3 numbered sections), but *Example* and *Decisions made* are unnumbered H2 siblings of the two Parts; number the example (§12) or place it under Part 2 so "§" references stay uniform.
* s2. §1 *The parts at a glance* omits the title line, optional `forked from` line and re-entry contract that §9 makes mandatory parts of the file.
* s3. The EBNF uses nonterminals that are never defined (`q-id`, `o-id`, `cn-id`, `r-id`, `rk-id`, `refs-or-placeholders`, `text-line`, `body-line`, `title`) and mixes prose definitions ("one line, not ending in `**`", "link-line, where any entry-id may also be a placeholder") with productions. Add a terminal glossary after the code block.
* s4. Metadata says "Status: Draft, for Devon's review" while *Decisions made* records Devon's decisions dated the same day; the trailing "Chosen while writing this, for Devon to confirm" item is the only open one. Align the status line.
* s5. The example has no `### Resolved` entry, no `imported` provenance, no escaped line, no `merge`/`prune`/`close` History row and no `Resolution` line, so the trickiest productions have no worked instance. Consider a second short example.

---

## egm-style (0 Blocker, 3 Major, 5 Minor)

### Majors

* **M15. "link" names two different things.**
  §5 operation **link** ("A link line is added to an existing live entry"), the §10 `link` directive inside `record`, and §2/§7 command `link` (which in the plugin design is `link IDEA-NNN --add R`, changing `resolves_into`). §7's counter table row "`link` … `update_count` unchanged" refers to the command, while a `link` directive does change `update_count` because it is inside a `record`. The state diagram's "link" is also ambiguous. Rename the command (e.g. `resolves`) or qualify every mention. The plugin's `--add R` additionally collides with the `R` requirement prefix in examples.

* **M16. "Operation" is overloaded three ways.**
  §5 table column "Operation" (add, link, move, merge, …), *Legal moves* "A move names one of four operations" (promoted, demoted, …), and the History *Operation* column (moves plus merged, pruned, closed). §5's "History row … with the operation" and invariant 6's "move row" depend on which sense is meant (see B2). Use distinct terms, e.g. *change* for §5's table, *move kind* for promoted/demoted/invalidated/killed, *History operation* for the column.

* **M17. The move-to-`D` body line is specified one way and shown another.**
  §5: "For a move to `D`, the reason becomes the first body line." Example D-1: "Invalidated: the client retries 429 responses three times (I-1)." — a prefix "Invalidated: " was added and the first letter lower-cased; the History note keeps the reason verbatim. An implementer cannot tell which form is normative. Specify the exact template (e.g. `` `<Move kind>: <reason>` ``) or make the example match the rule.

### Minors

* t1. §3 *Options*: "Options make rejected alternatives visible, which is what architecture decisions are reviewed for." Generalisation with no reader decision attached. **DROP**.
* t2. Final paragraph: "requirements are far more common, so they get the single letter" — unbacked frequency claim. **CALIBRATE** ("expected to be more common").
* t3. §2: "because resolved thinking is what usually gets replaced" — unbacked. **CALIBRATE** or **DROP**; the rule stands without it.
* t4. §3 Kinds table, `CN`: "the evidence it rests on is decisive enough that agreeing would be a formality" is a judgment criterion presented in a definitions table; move it to the §11 judgments paragraph or the idea standard so the table stays definitional.
* t5. Typographic leniency is inconsistent: `arrow` accepts `" -> "` as well as `" → "`, but headings, title line and every `" · "` separator require the exact Unicode characters. Either accept ASCII fallbacks consistently or state that the writer rejects them and say so in the error hint. The example's Q-2 also keeps a statement headline ("The job retries 429 responses itself…") in `Open questions`; a sentence noting that demoted content keeps its wording would pre-empt reader confusion.
