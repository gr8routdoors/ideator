# Round 2 review: implementation readiness and codebase details

**Target:** `docs/designs/idea-undo-and-reviewers.md` (release 4), as revised 2026-12-21. I read all of it, with most of my attention on Part B (lines 277–449), "Changes to the grammar" (403–414) and Phases 2 and 3 (549–561).
**Personas:** EGM `implementation_readiness.md` (Mode: REVIEW), then EGM `codebase_details.md` (Mode: REVIEW), from `.claude/skills/egm/agents/`.
**Checked against:** `plugins/idea/lib/idea/*.py`, `plugins/idea/bin/idea`, `plugins/idea/skills/idea/SKILL.md`, `docs/designs/idea-grammar.md` (G§n), `docs/designs/idea-import.md` (I"…"), `docs/designs/idea-hostile-review.md` (H"…"), `tests/`. The existing suite passes (495 passed, 8 skipped).
**Severity:** high = the persona's Blocker, medium = Major, low = Nit.

Part A's code references are accurate: `hooks.py` lines 28–30, 83–97, 127–145 and 170; `bin/idea` lines 237 and 488; `SKILL.md` lines 244, 251, 258 and 406; `review.py` `BRIEF` at 49 and 649; `standards/hostile-reviewer.md` is byte-identical to `rounds/r4d.md`. I found one Part A line reference that is wrong (finding 19). All other findings are about Part B.

---

## Part 1: implementation readiness (persona: Implementation Readiness Goldfish)

### 1. Withdrawing an entry that set others aside breaks invariant 11, so the merge is refused. The design says the opposite. (high)

**Section:** "Correcting imports", the bullet "an entry set aside by a `kills` or `supersedes` link on the withdrawn entry stays set aside" (line 372); "Changes to the grammar" (405–412), which leaves invariant 11 unchanged; "Generated correcting imports", the skip list (388–393).

**What is wrong.** The design says such an entry "stays set aside … and `idea check` lists it as set aside by an entry that no longer stands", which is information only. But G§11 invariant 11 says: "Every `set aside` note that names an entry of this idea names an entry that, followed forward, carries a `kills` or `supersedes` link to this entry." A withdrawn entry, followed forward, ends at `-`. The code enforces this as a failure:

```python
# check.py:288-297
by = idea.live_entry(n.by)
ok = by is not None and any(...)
if not ok:
    c.fail(e.id, "set-aside", f"invariant 11: {e.id} is set aside by {n.by}, which has no '{link_name}' link to it")
```

`live_entry` gives `None` for a `-` end (`document.py:664–672`). G§10 step 8 (`apply._check_invariants`, `apply.py:943–954`) then refuses the whole report. So any `withdraw` of an entry that carries a `kills` or `supersedes` link inside the idea cannot be merged. That is the usual shape of a bad import: a new insight that `supersedes` an old one, or an option that `kills` another. `--withdraw-from IMPORT-NNN` would stage such withdraws without listing them, and the merge would be blocked with an invariant message. The design's CUJs never stage one, so nothing in the plan exposes this.

**Fix.** Choose one rule and write it into the grammar change list.
- (a) Amend G§11 invariant 11 so that a `set aside` note also holds when its `by`, followed forward, ends at a `withdrawn` row. Change `check._set_aside_has_link` to match, and keep the G§4 information item.
- (b) Refuse `withdraw` of an entry that carries a `kills` or `supersedes` link to an entry of its idea, and add it to `--withdraw-from`'s skip list.

(a) matches the behaviour the design describes. Add a grammar change "G§11, invariant 11" and a Phase 3 test: withdraw an entry with a `supersedes` link, then a `kills` link, and expect the merge to go through and `idea check` to report the information item.

### 2. Withdrawing an entry that was taken down from another idea leaves the other idea failing invariant 12, and nothing refuses it. (high)

**Section:** "Correcting imports", Preconditions (line 378): "for an entry with a `forked to` line (invariant 9), or one carrying an `invalidates` link or a `kills` link into another idea (invariant 12)".

**What is wrong.** Invariant 12 has two halves. The design guards only the half for the links this idea holds. An entry of an active idea can carry an `invalidated by X in IDEA-009` note, or a `set aside` note naming an entry of another idea. This happens when the entry was taken down while its idea was resolved and the idea was restored later: G§5 says such an entry "stays invalidated", and restore removes nothing. Withdrawing that entry leaves IDEA-009's `invalidates` (or `kills`) link naming an entry that, followed forward, ends at `-`. IDEA-009 then fails invariant 12 (`check._take_down_links_have_notes`, `check.py:651–668`: `ent is None` → fail). Step 8 does not catch it, because `_ideas_named_by_take_downs` (`apply.py:967–977`) collects only the ideas named by this idea's own `invalidates` and `kills` links. So the report is accepted and another idea becomes invalid.

**Fix.** Add to the preconditions and to G§5's *withdraw* row: refuse an entry that carries an `invalidated by` note or a `set aside` note naming an entry of another idea ("I-4 was taken down by I-2 in IDEA-009; it cannot be withdrawn"). List these entries in `--withdraw-from`'s skip list (393). Add a Phase 3 test with a restored idea.

### 3. A quick undo frees numbers that other staging files still cite, and the re-merge hands those numbers to new content without a word. For a new idea, the idea's own number is reused. (high)

**Section:** "Quick undo", the warning "Another staging file depends on the merge" (line 343) and "Numbers" (356); CUJ 20 step 3 (132).

**What is wrong.** Citations from other *ideas* refuse the undo (refusal 3) because "an undo would leave such a citation naming nothing". The same danger is only a warning for other *staging files*, on the grounds that "a change that names a number that is gone is a conflict there". That holds only until the number is handed out again, and the design hands it out again at once: "Merging the handed-back staging file therefore gives the same numbers again" (356, and CUJ 20). After that, a pending IMPORT-012 holding `- C-1 · **answer Q-5 by I-8**`, staged against the merged I-8, names whatever the corrected IMPORT-009 now numbers I-8. Its Effects recompute without any conflict, and the person is not told that the meaning changed.

For a new idea it is worse. `index.next_idea_number` (`index.py:41–43`) takes the next number from the files on disk. Once the undo removes `IDEA-012.md`, the next `idea open` or `stage --new` merge is IDEA-012 again, and a staging file that targeted the undone IDEA-012 now targets an unrelated idea.

**Fix.** Make it refusal 5, for the same reason as refusal 3: refuse while another staging file's target is the undone new idea, or while its staged entries or changes cite `<identifier>` (or `<identifier> in IDEA-NNN`) with an identifier in `allocated`. Name the file, and hint "discard or change IMPORT-012 first, or use a correcting import". Keep the warning only for a staging file whose target is the idea and which cites nothing in `allocated`. Add tests for both cases.

### 4. The merge record's write order and recovery can destroy the only pre-merge copy and the staging check record, and can leave an import that merges twice. (medium)

**Section:** "The merge record", "Order of writes" (line 316); Phase 2 tests ("a crash before the rename", 554).

**What is wrong.** The order is: copies into `IMPORT-NNN.tmp/` → write target, check record, `counts.json` → *move* the staging check record into `.tmp/undo/staging-record/` → write `record.json` → rename → delete the staging file. Recovery: "renames it into place when it holds `record.json` and the target's digest is its `after_sha256`, and deletes it otherwise." Three cases go wrong:
- A crash after the target is written and the staging record moved, but before `record.json` is written. Recovery deletes `.tmp/`, and with it the moved staging check record and `before.md`, although the target *is* merged and the staging file still exists (it is deleted last). The staging file is left without its record, and the pre-merge text is gone.
- A crash after the rename but before the staging file is deleted. Recovery has nothing to do (no `.tmp`). The staging file and a complete record now both exist. The staging file can be merged a second time, since its target changed and only numbers differ, and quick undo is refused by refusal 4.
- The design does not say where recovery runs (which command, before or after `migrate_folder`, under the lock or not), or what `idea status` and `idea check` show for a leftover `.tmp`.

`after_sha256` can be known before anything is written, because the merged text is `render(merged)` before `s.save` (`staging.py:1406`).

**Fix.** Write `record.json`, with `before_sha256` as well as `after_sha256`, into `.tmp/` together with the copies, before the target write. Recover inside `store.writing()` under the lock, before `migrate_folder`:
- if the target's digest is `after_sha256`, finish the merge: move the staging record if it is still under `.review/`, delete the staging file and its digest, and rename;
- if it is `before_sha256` (or the new idea's file is absent), delete `.tmp/`;
- otherwise keep `.tmp/` and report it in `idea check`.

Test each crash point (after the target write, after the move, after the rename).

### 5. Where in `merge()` the copies are taken, and which staging text is "as approved", is not settled. The design's reason for not recomputing Effects names the wrong field. (medium)

**Section:** "Order of writes" ("before it writes anything", line 316); "The merge record", `staging.md` "the staging file's text as approved" (312); "Applying" step 3 (349); Phase 2 round-trip test (554).

**What is wrong.** `merge()` writes before it applies anything:
- `review.bring_up_to_date` for both records (`staging.py:1393–1396`);
- `_effects_afresh` may refresh and save the staging file (`staging.py:1179–1182`);
- the refusal paths write `counts.json` and prepare checks (`_refuse_effects`, `_refuse_gates`).

So "before it writes anything" fits several places. Each gives a different `target-record/`, and a different `staging.md`: the shown text (digest `--expect`) or the refreshed `m.text`. The round-trip test asks for "byte for byte" without saying which.

The design's reason, "Its frontmatter's target digest is `before.md`'s … so its Effects stand as approved and no recomputation is needed", is not guaranteed. When the Effects render the same, no refresh happens (`staging.py:1177`), so the header's `target_digest` can be older than the target at merge time. And the header field is not what coverage reads: coverage compares check.json's `last.target_digest` with the target (`staging.py:1581`).

**Fix.** Specify:
- the copies are taken after `_pass_gates` and `apply_report` succeed, immediately before `s.save(merged…)`, so that a refused merge leaves no `.tmp`;
- `target-record/` is taken after `bring_up_to_date`;
- `staging.md` is `m.text`, the file as it is on disk at that point.

Restate step 3's reason in terms of check.json `last.target_digest`. Have the undo result return the restored staging file's `digest`, which the next `merge --expect` needs. Make the round-trip test compare with the staging file as it was just before the target write, including the case where the merge refreshed it.

### 6. Restoring the target's check record rewinds the check and finding counters while a reviewer may be in flight. (medium)

**Section:** "Applying" step 2 (line 348); "Nothing else refuses" (329); Phase 2 tests.

**What is wrong.** With `--session`, a merge whose check did not carry over prepares a check of the merged file (`_carry_over`, `staging.py:1358–1361`), and the skill starts that reviewer in the background. A quick undo a minute later (CUJ 18) restores `target-record/`, so check.json's `next` and findings.json's `next` go back to their pre-merge values. The late result is recorded with `idea findings IDEA-004 --record N`. If a new check N was prepared after the undo, `_running_check` (`review.py:868–884`) accepts the late result, which was read against the merged file, as check N's. Finding numbers (F-n) the person was already shown are also reused.

**Fix.** After restoring, set check.json `next` and findings.json `next` to the larger of the restored and current values. Either refuse the undo while a check of the target is running and not lost ("check 5 of IDEA-004 is running"), as the gates do, or say that the running check is dropped. Add a test for a late result arriving after an undo.

### 7. Undoing a hostile review's merge can leave two pending hostile reviews of one idea. (medium)

**Section:** "A hostile review is undone the same way: the staging file handed back is the idea's waiting hostile review" (line 358).

**What is wrong.** Staging a hostile review does not write the idea, so the copies survive it. If a second hostile review was staged after the first was merged, the undo hands the first one back, and the idea then has two. `stage_hostile` refuses exactly that state ("IMPORT-n is a hostile review of IDEA-NNN not yet merged; merge or discard it first", `staging.py:767–772`), and `pending_hostile` (`staging.py:733–742`) returns only the first it finds.

**Fix.** Add a refusal: undoing a hostile review's merge is refused while `pending_hostile(target)` names another file, with the hint to discard it first. Test it.

### 8. "A conclusion whose dependency set holds a withdrawn entry" has no meaning in the current dependency relation. (medium)

**Section:** "The preview names the dependents" (line 376); grammar change 7 (411); Phase 3 `check.py` bullet (558).

**What is wrong.** The dependency set (I"The dependency set", `closure.py`) holds only live entries. Every link is followed forward first, and an end of `-` is dropped: `closure.py:64` (`if end is None or end == "-" … continue`), and likewise at 150, 152, 205 and 297. A withdrawn entry therefore never "is in" any dependency set, and the warning as written can never fire.

**Fix.** Define it: "a standing conclusion with a dependency link (the G§4 relation of `closure.py`'s docstring), on itself or on an entry of its dependency set, whose target followed forward ends at a `withdrawn` row". Say whether cross-idea links count. Give the message text, for example "CN-2 depends on R-6, which was withdrawn" for the warning and "O-5 links to R-6, which was withdrawn" for the information. Add `closure.py` (or a new `Idea` query) to "Who implements" and Phase 3, and change I"The dependency set" with a "Changed in release 4" note.

### 9. A supersedes or link to an entry withdrawn in the same import has no rule, and the refusal it gets today names a closed risk. (medium)

**Section:** "Correcting imports", **Correct** (line 365): "With `supersedes I-8`, I-8 stays in the file, set aside, beside its correction; with I-8 withdrawn in the same import, it does not."

**What is wrong.** The sentence can be read as allowing `supersedes I-8` together with `withdraw I-8`. In code, step 5 (`_check_written_links`, `apply.py:619–641`) checks every link the report writes, after step 4 has applied the directives. A new entry's `supersedes I-8` (or `rests on I-8`) whose target was withdrawn in step 4 reaches `_link_target`, which refuses with `"{r} was a risk that was closed; a link cannot point to it"` (`apply.py:673–674`). `_Run.where_now` (`apply.py:267–273`) gives the same closed-risk text for any later directive that names a withdrawn entry. The rule is unstated and the messages are wrong.

**Fix.** State the rule: "a link or directive may not name an entry withdrawn in the same report; to replace I-8, withdraw it and stage the correction without a link, or supersede it and do not withdraw it". Reword the **Correct** bullet to match. Change `_link_target` and `where_now` to name the History row's operation ("I-8 was withdrawn"). Test the combination.

### 10. The design does not say what `--withdraw-from` returns or how it describes what it does not take back. (medium)

**Section:** "Generated correcting imports" (lines 384–395); CUJ 19 step 3 (125); CUJ 21 step 2 (137).

**What is wrong.**
- No JSON shape is given for the result's lists: skipped entries with reasons, Flaws not withdrawn, the import's other changes. The skill must show them (step 3, 433), and tests must assert them.
- "What becomes of each" change is given by two examples only (`answer`, `move … killed`). The implementer has to invent the text for `merge`, `link` (including `kills`/`supersedes`), `confirm`, `prioritize`, each `risk` form, each `flaw` form, and `cite`. `cite` is the important one: the bad document stays in an `also in` note on an entry the import did not create.
- "The name in each change is a placeholder the merge replaces": the literal text is not given, and it must pass G§9's `person` rules (no `, `, no ` · `).
- The reason `IMPORT-NNN (<sources>) taken back` takes its sources from `record.json`'s `sources`, which come "from the staging file's check record". That file (`sources/sources.json`, read by `_source_digests`, `staging.py:1311–1313`) exists only with `--session`. Without it the reason reads `IMPORT-009 () taken back`. The staging file's header `sources` (G§13 key 6) is always there.
- "Still live" (384) and "every live entry" (386) disagree with CUJ 21's "every standing entry" (137). A discarded entry is live but not standing.
- The design does not say whether `created` holds only staged entries (`res.assigned`) or also the questions and Flaws the merge re-added, nor what happens when two created entries end at one entry after a later `merge` (stage one withdraw, not two).

**Fix.** Give a result example such as `{"ok": true, "import": "IMPORT-010", "staged": [...], "skipped": [{"entry": "FL-2", "why": "a Flaw; reject it"}], "not_taken_back": [{"change": "C-2 · answer Q-2 by I-8", "then": "Q-2 reopens when I-8 is withdrawn"}]}`. Add a table with one "then" text per directive kind. Write out the placeholder name. Take sources from the staging header, recorded into `record.json`. Choose "live" or "standing" and use it everywhere. Define `created` as `res.assigned`'s values, and dedupe by final end.

### 11. Findings on a withdrawn entry are specified only for a merge, and `withdrawn` is a status the gates do not know. (medium)

**Section:** "Findings on a withdrawn entry" (line 380); Phase 3 `review.py` bullet (559).

**What is wrong.**
- The design allows `withdraw` in an ordinary reconciling report (108, 75), but the rule is only "at the merge". `idea record --reconcile` (`store.record`) gets none, so its findings on a withdrawn entry stay open and gate.
- "Whose subject is a withdrawn entry" is undefined. The design should say whether it means a finding's `item`, followed forward: a finding on I-3 that was later promoted to CN-4 and then withdrawn.
- The stand-in conditions treat every status but `dismissed` as raised: `review.py:1428` (`f["status"] != "dismissed" and self.scope.blocks(f)`) and `staging.py:2176` and `2181`. A `withdrawn` finding would count as raised there, which contradicts "blocks no gate".
- `_copy_dismissed` (`staging.py:1418–1450`) maps a dismissed finding on a change `C-n` to that directive's entry. For a `withdraw` change, that entry is the withdrawn one, so a dismissed finding would be copied in and then remarked `withdrawn`, or not, depending on order.
- The design does not say how `idea findings` lists a `withdrawn` finding (`list_findings` sorts every non-open status together).

**Fix.** Apply the rule in `apply_report`'s callers (merge and `record`), matching by `item` followed forward. Update the three stand-in checks to exclude `withdrawn` as they exclude `dismissed`. State the order relative to `_copy_dismissed` (mark after copying). Name the `list_findings` and `counts.json` behaviour. Add tests for the `record` path and for a stand-in.

### 12. `undo --session` and what applying writes without a session are unclear. (low)

**Section:** "The commands" (line 427): "`undo` takes `--session` … so the check records it restores are brought up to date first"; "Applying" steps 2 and 4 (348, 350).

**What is wrong.** The undo overwrites the target and staging records from the copies, so bringing them up to date first does nothing. Steps 2 and 4 (restoring records, recomputing `counts.json`) read as unconditional. A merge writes check records only with `--session`, apart from deleting the staging record (I"`merge`" step 8).

**Fix.** Say which steps run without `--session` (all file restores) and which need it (`counts.json`; refusing on a running check, finding 6). Say what `--session` adds, or drop it.

### 13. `idea status`'s `undo`, the receipt's `undo` flag and refusal 1's reasons have no exact form. (low)

**Section:** "The merge record" last paragraph (line 318); refusal 1 (324); "When the copies go" (314).

**What is wrong.**
- The `undo` value's shape is not given: per idea, or top-level, and with which keys. `status()` (`status.py:123–169`) builds a flat dict.
- No command lists merged imports that have only `record.json` left. That is the case where the agent needs an import number for `--withdraw-from IMPORT-NNN` (skill step 1, 431).
- The receipt gains `"undo": true` "when the copies were kept", but after a successful merge they always are. The design does not say when it is false.
- Refusal 1 lists "the copies were forgotten" as a reason the writer knows, but `--forget` "deletes the whole folder" (314), which leaves nothing to tell it apart from "there is no record".

**Fix.** Give a status example, for example `"undo": {"IDEA-004": {"import": "IMPORT-009", "merged": "…", "sources": ["…"]}}`, and a `"merged"` list per idea for records without copies, or say that the skill reads `.imports/merged/`. Drop `"undo"` from the receipt or say when it is false. Either have `--forget` keep a one-line tombstone or drop the "forgotten" reason.

### 14. The design does not say whether `withdraw` may be staged in an import for review or a hostile review. (low)

**Section:** "Correcting imports"; "Changes to the grammar" 8 (412).

**What is wrong.** An import for review "may stage no conclusion, `confirm` or move to `CN`" (G§13 key 11; `_refuse_for_review`, `staging.py:433–441`), because it stages decisions as options. A `withdraw` records the person's decision too. A hostile review's staging file holds Flaws. Neither rule mentions `withdraw`.

**Fix.** State the rule. "Refused in an import for review and in a hostile review" fits both purposes. Add it to `_refuse_for_review` and the tests.

### 15. Phases 2 and 3 leave tests out for the cases above. (medium)

**Section:** Phase 2 tests (line 554), Phase 3 tests (561).

**What is wrong.** Each finding above that changes behaviour has no test in the plan:
- invariant 11 (1) and invariant 12's reverse half (2);
- a staging file citing a freed number, or targeting an undone new idea (3);
- crash points other than before the rename (4);
- a merge that refreshed the staging file (5);
- a late check result (6);
- a second pending hostile review (7);
- the dependency-set warning's definition (8);
- supersede plus withdraw (9);
- the `--withdraw-from` result shape, the `cite` listing and sources without `--session` (10);
- `withdraw` in `idea record` and in a stand-in (11);
- `_next_import` with a lost counter and record folders present;
- a second merge into the same idea deleting the first record's `undo/` while keeping its own (the session's "except the record the session itself wrote");
- `--withdraw-from` refused for a `for_review` or hostile file (14).

**Fix.** Add these to the two test lists, and name the test files (see finding 17).

---

## Part 2: codebase details (persona: Codebase Details Goldfish)

### 16. "Who implements each part" and Phase 3 assign parts of the work to the wrong files, and leave some files out. (medium)

**Section:** "Who implements each part" (lines 175–176); Phase 3 bullets (558–560).

**What is wrong.** Checked against the code:
- **The approver's name.** Phase 3 gives it to `apply.py`. The substitution is `staging._with_approver` (`staging.py:106–115`), whose regexes match only `confirm`, `risk … accepted` and `flaw`. It needs a `withdraw` form.
- **The bundle.** It is given to `review.py`. The quick bundle of a staging file is built in `staging.py` (`build_bundle`, `_quick_parts`, `_Linked`, `staging.py:1807–1916`). Today `_Linked` adds what the change names, and the staged entries that name it. It adds no target entries or other-idea entries that link *to* the change, so "the standing entries that link to it" is new backlink logic there. `review.py`'s bundle (`review.py:536`) covers ordinary reports, which may also send `withdraw` and need the same.
- **Effects' `how`.** It is given to `stagingfile.py`. The `how` text is made in `apply._changed_how` (`apply.py:115–134`) when the directive is applied, before later directives and step 6, and is carried through `staging.compute` / `_effects_in_numbers` (`staging.py:270–335`). `stagingfile.py` only parses and renders it (`stagingfile.py:211`, `251`). The "linked from" list needs the merged result and other ideas (`store.other_linking`), so it has to be added after application, in `compute`. Because it reads other ideas, a new link elsewhere changes Effects at merge, and the merge then refuses with "IDEA-004 has changed since IMPORT-010 was shown" (`staging.py:1199–1203`), naming the target when another idea changed. Say that this is accepted, or word the message for it.
- **Not listed:**
  - `grammar.RECONCILING["directives"]` (`grammar.py:149–154`);
  - `grammar.HISTORY_OPERATIONS` (`grammar.py:54`), which the History parser checks (`document.py:1501`);
  - `check._ENDING_OPERATIONS` (`check.py:135`), the code form of invariant 5, which today allows `-` only for `closed` and `rejected`;
  - `report.DIRECTIVE_START_RE` and a `_parse_withdraw` in `report.py`;
  - `apply._Run.where_now` and `_link_target`'s messages (finding 9);
  - `closure.py` (finding 8);
  - `store.record` (finding 11);
  - `bin/idea` for `stage --withdraw-from`, and its conflicts with `--new`, `--hostile`, `--for-review`, `--source` and `--report` (`bin/idea:295–347`, `stage_command`).

**Fix.** Correct the two rows and the Phase 3 bullets so that each change names the function it touches, and add the missing files.

### 17. The files in Phases 2 and 3 are not marked Create or Modify, and their test files are not named. (medium)

**Section:** Phases 2 and 3 (lines 549–561).

**What is wrong.** Release 3's plan marks each file `(Modify)` or `(Create)` and names its test files (`idea-hostile-review.md` Phase 1 §3, §4b; Phase 3 §10–§13b). Here only `merged.py` is marked "(new)". The tests are described by content only, with no file named (`tests/test_staging.py`? a new `tests/test_merged.py`? `tests/test_grammar.py`, `test_report.py`, `test_check.py`, `test_stagingfile.py` for the grammar?). `tests/helpers.py` has `stage()` and `make_idea()` but no merge or undo helper. The round-trip tests over every change kind will need one, which is test infrastructure the plan should name.

**Fix.** Mark every file Create or Modify, name the test files, and name a `merge_and_undo` helper in `tests/helpers.py` (Modify).

### 18. `store.writing()` would delete the copies from `Session.written`, which needs the session to know which record it wrote itself. (low)

**Section:** "When the copies go" (line 314): "for every idea file it wrote or removed, it deletes the `undo/` of each record whose `target` is that idea, except the record the session itself wrote."

**What is wrong.** `Session` (`store.py:81–126`) keeps `written` and `removed` paths. Staging files are in `written` too (`save_text`). It has no field naming a record. The migration's writes are cleared from `written` before the command runs (`store.py:144`), so a migration that rewrote the idea would leave its copies in place. Refusal 2 then catches this by digest, but with the "outside the writer" message. On the exception path `writing()` still records digests (`store.py:147–152`), and the design does not say whether copies are deleted there. A crash between the merge's rename and the session's end leaves two records with `undo/` for one idea, and `idea status` has no rule for choosing between them.

**Fix.** Name the field (for example `Session.kept_record: str | None`, set by `merge`). Map paths to idea IDs by file stem, idea files only. Say that deletion runs on success only. Have `idea status` offer only the record whose `after_sha256` equals the idea's current digest.

### 19. Line reference: `persona_missing` is not written at `review.py:1107`. (low)

**Section:** "Removing EGM", `review.py` row (line 264): "`persona_missing` no longer written (1107)".

**What is wrong.** Line 1107 is the docstring of the reader `persona_missing()` (`review.py:1106–1112`). The flag is written at `review.py:758` (`cj["running"]["persona_missing"] = True`) and `:966` (`cj["last"]["persona_missing"] = True`), and returned at `:769`, `:1029` and `:1102`.

**Fix.** Cite 758 and 966 as the writes, and 769, 1029, 1102 and 1106–1112 as what goes.

### 20. Refusal 2's message is wrong when the file matches HEAD. (low)

**Section:** Refusal 2 (line 325): "this is a change outside the writer, which `idea check` reports as usual."

**What is wrong.** `OutsideChecker.changed` (`digests.py:69–83`) counts a file that equals its `HEAD` blob as unchanged. If the person runs `git checkout -- .ideas/IDEA-004.md` after a merge that was not committed, the file differs from `after_sha256` but `idea check` reports no outside change. The refusal would point to a report that does not exist.

**Fix.** When the current digest equals `before.md`'s, say "IDEA-004 already reads as before IMPORT-009" and offer `--forget`. Otherwise word the message without promising an `idea check` result.

### 21. The grammar change list misses G§13's "Merging" and "Changes" sentences and idea-import.md's merge step 6. (low)

**Section:** "Changes to the grammar" (lines 405–412).

**What is wrong.** "Correcting imports" (364) says the merge puts the approver's name into a staged `withdraw`. But the list changes only G§13's allowed directives and Effects. G§13's "Merging" paragraph ("the approver in every staged `confirm`, `risk … accepted` and *(release 3)* `flaw` directive") and the "Changes" sentence ("The name in a staged `confirm`, `risk … accepted` or `flaw` directive may be any name") stay as they are. So does I"`merge`" step 6 (`idea-import.md:715`). G§10's "Who may send what" list also needs `withdraw`: change 5 says "reconciling only" but does not name that list.

**Fix.** Add these four places to the list, as grammar changes 8a and 5a, with "Changed in release 4" notes in `idea-import.md` (Phase 4 already lists its merge section).

### 22. Dangling cross-reference: H"Staging the review". (low)

**Section:** "Quick undo", last line (358).

**What is wrong.** `idea-hostile-review.md` has no section or paragraph titled "Staging the review". The nearest are "The hostile review, step by step" (`idea-hostile-review.md:466`) and the paragraph "The staging file of a review" (`:491`).

**Fix.** Cite H"The hostile review, step by step".

### 23. "Withdraw" already means something in release 3. (low)

**Section:** Terms (line 45); grammar change 1 (405).

**What is wrong.** G§5's *fix* row says "An accepted Flaw is fixed only after its acceptance is withdrawn (`→ open`)". The code has `_withdraw_acceptance` (`apply.py:585`) and the message "withdraw the acceptance first" (`apply.py:567`). With `withdraw` as a directive that refuses Flaws, "withdraw" now names two acts on two kinds, and an agent reading "withdraw FL-2's acceptance" could reach for the wrong one.

**Fix.** Either reword release 3's phrase in G§5 and the messages to "take back the acceptance", or add a Terms line that keeps the two apart.

---

## Summary

The Part A references check out against the code, and Part B is mostly buildable: the parts of the existing writer it leans on are where it says they are and do what it says (following forward to `-`, reopening and re-adding, `_next_import`, the merge's files, `gitutil.head_blobs`, the citation list, which `Idea.citations()` already yields). Three problems would surface only after the code is built.
- `withdraw` collides with two grammar invariants the design does not amend. Invariant 11 refuses withdrawing any entry that set others aside, which is the usual shape of a correction. Invariant 12's reverse half lets a withdraw leave another idea invalid.
- The quick undo frees numbers and, for a new idea, an idea ID that pending staging files still cite. The immediate re-merge the design advertises then rebinds them silently.
- The merge record's write order and recovery can delete the only pre-merge copy and the staging check record in a crash.

Below those, a developer would still have to decide:
- where in `merge()` the copies are taken and which staging text is kept;
- what happens to an in-flight check after its record is rewound;
- the second pending hostile review;
- what "a dependency set holds a withdrawn entry" means, since the dependency set drops `-` ends today;
- supersede plus withdraw in one report;
- `--withdraw-from`'s result shape and per-change texts;
- how `withdrawn` findings behave in `record` and in stand-in checks.

Several files the work touches are misattributed or missing. Fixing findings 1–11 and naming the files and tests (15–17) would let Phases 2 and 3 be built from the design alone. **Findings: 23 — high 3, medium 11, low 9.**
