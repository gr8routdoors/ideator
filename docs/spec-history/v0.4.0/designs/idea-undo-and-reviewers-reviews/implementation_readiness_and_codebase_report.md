# Review: `idea-undo-and-reviewers.md` (release 4): implementation readiness and codebase details

Two personas, in turn: `.claude/skills/egm/agents/implementation_readiness.md` (can a developer build each phase from the spec alone?) and `.claude/skills/egm/agents/codebase_details.md` (do the spec's claims about today's code hold?). Mode: REVIEW. The spec, the four designs it builds on and the plugin code were read at the working tree (head `6d74d07`, where `standards/hostile-reviewer.md` is byte-identical to `rounds/r4d.md`). Tests live in `tests/`, not `plugins/idea/tests/`.

Severity: **critical** means the phase cannot be built as written, or would break a stated invariant. **Major** means a developer must make a design decision, or would edit the wrong set of files. **Minor** is a wrong detail that is easy to fix.

---

## 1. Critical: the "one source" part markers cannot produce the check persona from round 4d's text

**Spec:** "The check reviewer", "One source" (lines 187–196).

**What is wrong.** The spec puts round 4d's "opening paragraphs", **Stance** and **Three rules** into `core` "unchanged". It also says the markers are "the only change to round 4d's text". But that text is written for hostile reviews:

- `standards/hostile-reviewer.md:3` says "You review one idea, given as a hostile bundle … and report its Flaws".
- `:11` tells the reviewer to "play several reviewers in turn … an architect … the engineer". The spec leaves both of those out of checks.
- `:19–26` speak only of Flaws. Rule 2 opens "An idea imported for review holds the document's decisions as options".

A check reviewer that reads `core` is therefore told to review a hostile bundle and report Flaws, and only then the check part tells it otherwise.

The passages the check should take "as a check reads it" are also scattered through the hostile-only text:

- the fresh-reader paragraph is at `:30`;
- the comparison of numbers and names is pass 2 at `:40`. The spec calls it "the critic's", but the file labels pass 6 (`:44`) as the critic;
- the citation rule is inside pass 9 (`:60`), next to Flaw-only rules on dropping and typing;
- the architect (`:34`), the engineer (`:42`), "Targets and what not to raise" (`:66–71`) and "Output" (`:73–90`) lie between and after them.

No contiguous `core` → `hostile` → `check` layout covers this. The rule "each part runs to the next marker" also leaves open whether a part may have several segments. "`core` plus `hostile` equals round 4d" holds only if the assembly keeps file order, and the spec does not say so.

**Fix.** Pick one of these and state it:

- **(a)** Parts may repeat. Each copy is the file in file order, minus the segments of parts it does not read. The test compares the hostile copy with `r4d.md`. The text that must change for checks goes into `hostile` and `check` alternatives at the same place (for example the first paragraph, the Stance sentence on the four reviewers, and the Output section).
- **(b)** Accept reworded `core` text. Then round 4d is no longer measured "word for word", so Phase 0 must re-measure the hostile reviewer too.

Also specify what happens to the marker lines (removed, together with one adjacent blank line), so that the equality test is defined. Phase 0 step 4's "the whole of round 4d plus the check part" has two conflicting output forms, the Flaw line and the finding line: say which one governs.

## 2. Critical: revisions are underspecified, and undoing a revised import can hand a number out twice

**Spec:** "Revise" (lines 365–389), "The merge record" (`undone`, `revised`, "replaced by the revision's record").

**What is wrong.**

1. The revision's record "replaces" the original, but the spec never says what its `before` texts, `history` and `allocated` are relative to. They could be the target as it was before the original merge (the undo result, which is never written) or the file as it was just before the revision's merge. These give two different undos.
2. A revision's merge writes `withdrawn` rows for the original's unused numbers (step 4). Undo then "removes the History rows its merge added" (OQ3). If the revision's record lists those rows under `history` but not their identifiers under `allocated`, an undo of the revised import deletes them. Numbers such as `I-5` and `I-6` would then no longer be allocated (`document.py:629–633`), and `next_number` would reuse them, which breaks G§6.
3. "A revision that changes nothing writes nothing but the date" is false against the code:
   - `apply._update_header` (`apply.py:909–915`) adds 1 to `update_count` and changes `reports_since_progress` or `last_progress` on every apply;
   - `to_report` writes `*confirmed by:* <approver> · <today>` on every staged conclusion. The spec itself says a kept conclusion "is confirmed again", so its tail changes.

   Phase 4's test with that name fails as written.

**Fix.**

- Define the revision record as the original record's cumulative effect, measured from the target before the original merge. Its `allocated` is the union of the original's numbers and the revision's.
- State that an undo writes a `withdrawn` row for every identifier in `allocated` that is not live, wherever its earlier row came from.
- Restate the "changes nothing" test: the header counters and the kept conclusions' `confirmed by` dates change, and nothing else does.

## 3. Major: a revision's staging file needs a virtual target everywhere, not only in Effects

**Spec:** "Revise": "recomputes Effects" and "changed with every staging command … checked like one".

**What is wrong.**

- Every staging path loads the real target: `_open`, `_load_target` and `compute(store, s.reader, st, target)` in `stage`, `record_staging`, `drop`, `replace` and `merge` (`staging.py:886–1100`, `1374–1414`). The same holds for the check bundles: `merged_text`, `_core`, `_Linked` and `build_bundle` (`staging.py:1626`, `1789–2023`). The grammar's full bundle shows "the target as it would read after the merge" (`idea-standard.md:211`).
- For a revision, each of these must use the undo result. Otherwise Effects, numbers and bundles describe the import applied twice.
- The spec does not define `target_digest` (header key 7, the digest "when Effects were last computed").
- The comparison of shown and recomputed Effects that ignores renumbering ("Same but for numbers", `stagingfile.py:264–300`, and the matching rule in the grammar) has no rule for the new `Kept` and `Withdrawn` lines.
- `revise` writes no `checked.md` baseline in the new `.review/IMPORT-NNN/`, so `staging_diff` (`staging.py:1524`) finds every item uncovered. CUJ 20's "a quick check runs on the changed items" then does not happen.
- "Puts the source copies back" does not say copy or move. If they are moved, `discard` (which deletes `.review/IMPORT-NNN/`) destroys the record's only copies.
- A hostile review's revision would break "only one hostile review of an idea may wait" (`pending_hostile`, `staging.py:733`).

**Fix.**

- Add one function, `staging.target_for(store, st)`, which returns the undo result when `st.header["revises"]` is set, and route every one of the call sites above through it. Name them in Phase 4.
- Make `target_digest` the digest of the real target file.
- Mask `Kept` numbers and `Withdrawn` identifiers in the renumbering comparison.
- Have `revise` write `checked.md`, the restored staging text, as the baseline.
- Copy the sources, never move them.
- Have `revise` of a hostile import refuse while another hostile review waits.

## 4. Major: `apply.py` does not "return every entry it wrote"

**Spec:** "The merge record"; Phase 2 ("the writer knows every entry it wrote: `apply.py` returns them").

**What is wrong.** `apply.Result` (`apply.py:56–75`) holds:

- `assigned`;
- `moved`: old ID → new ID (`apply.py:372`), not "`C-n` to the destination", as the record's `moved` field claims;
- `changed` (entry, how, report line);
- `set_aside`, `reopened`, `readded` and the Flaw lists.

It has no before or after texts, no added tail lines, no History rows, no list of allocated identifiers, no merged-away or removed entries, and no attribution to the item that caused each change.

`merge()` does hold `target` (before) and `merged` (after) (`staging.py:1401–1404`), and `to_report` returns a line map from report lines to items. So the record can be built by diffing the two `Idea`s: entries by ID and section, tails by prefix, History by the rows past `len(target.history)`. The spec should say so, or list the new `Result` fields. Either way it should name `apply.py` under Phase 2.

Further problems:

- The fast path ("each other idea's file digest is in the record") refers to a field that is missing from the record's field list.
- Without `--session` there are no source copies to keep (I"`stage`": "without it, `--source` is ignored").
- Writes are not transactional. `Session.save` writes at once (`store.py:102–105`), so the order of the record write and the deletion of the staging file, and what happens if one fails, must be stated.

**Fix.**

- Specify the diff algorithm and how each entry is attributed to its item (through the line map, or `writer`).
- Add `other_digests: {IDEA-NNN: sha256}` to the record.
- Give the write order: record, then idea, then removal of the staging file. A record whose `after_digest` does not match the target is ignored.

## 5. Major: resolving findings "with no entry" makes them *dismissed*

**Spec:** "Checks, findings and gates", third bullet.

**What is wrong.** `review.resolve_finding` sets `status = "resolved" if entry is not None else "dismissed"` (`review.py:1076`). A dismissed finding means the person rejected it. It is shown to later reviewers under "Open and dismissed findings" with "you do not raise again" (`idea-standard.md:211`). It is also carried by `_copy_dismissed` (`staging.py:1418`).

Findings on withdrawn entries would therefore become false "rejected by the person" records. The spec also does not say what happens to open findings on entries the undo reverted, such as a finding on Q-2's answer.

**Fix.** Add a status (`withdrawn`) or a dedicated path in `review.py`, exclude it from bundles and from `_copy_dismissed`, and say that findings on reverted entries stay open and are judged by the next quick check.

## 6. Major: the EGM-removal file list is incomplete, and two of its claims are false

**Spec:** "Removing EGM" table; Phase 1; Phase 5; "Who implements each part".

**Missing places:**

- **`persona` plumbing.** About 25 signatures carry the `persona` parameter:
  - `store.py`: lines 316, 520, 566, 629, 666, 699, 745, 945, 1049 and 1091;
  - `staging.py`: lines 573, 646, 665, 699, 917, 976, 1022, 1382 and 2079, plus `_Merging.persona` (1126–1155);
  - `review.py`: `prepare` 686, `start_check` 742, `record_findings` 1014, and `copy_reviewer_files`' three-part return value (600–652), which `staging.py:792` unpacks.

  `bin/idea`'s `writer_options` (`bin/idea:234–237`) passes `persona` to all of them. Ruff's `ARG` rule (`pyproject.toml`) fails on a parameter that is accepted and then ignored, so "accepted and ignored" means: parse `--persona` in `_add_writer_options` and drop it from `writer_options` and every signature.
- **Other code.** `hooks._check_line` ("persona missing", `hooks.py:170`), `PERSONA_WARNING` (`hooks.py:28`), `prefix()`'s `persona` parameter (`hooks.py:122–145`), `review.summary`, `list_findings` and `persona_missing()` (`review.py:1101–1111`, `1574`), `status.py:32`, `49`, and the module docstring at `review.py:6`.
- **Tests.**
  - `tests/test_gates.py:808–809` reads `review.BRIEF` and asserts its text about gated entries.
  - `tests/test_hostile.py:229` asserts that the hostile persona copy equals the source bytes. Under finding 1 it will not.
  - `tests/test_hooks.py:258–327` (`fake_egm`, the warning, `--persona` in the prefix).
  - `tests/test_guide.py:151` requires README and getting-started to have the same install commands.
- **Guide.** `docs/guide/reference.md:50`, `getting-started.md:10–22`, `troubleshooting.md:9–17`, `upgrading.md:53`; `README.md:10`, `15`, `43` (`--plugin-dir .claude/skills/egm`), `58`.
- **Skill.** `SKILL.md:406` ("Fresh-reader check" step 2: "in place of EGM's own file"), and step 1's "in Mode: REVIEW" (`:251`), an EGM-persona parameter that the new step 1 in the spec silently drops.

**False claims:**

- `standards/idea-standard.md` has no "EGM's persona" wording in "Quick consistency check" or "For the reviewer". Grep finds no EGM in the file, so that table row is a no-op.
- `SKILL.md` has no "install note on EGM".

Also, old copies are deleted only "the first time release 4 prepares a check". A hostile review prepared first leaves `comprehension.md`, and the `persona` and `brief` keys in `reviewer.json` (`kept` at `review.py:641`), in place. Delete them in `copy_reviewer_files` on every call.

**Fix.** Replace the table with an exhaustive list of files, each marked Create, Modify or Delete, using the list above. Drop the standard row.

## 7. Major: plugin agents: what is known, and what Phase 0 must confirm

**Spec:** "The reviewer agents"; Phase 0 step 1.

**Supported by evidence in this repository:**

- Agents in a plugin's `agents/` folder are named `<plugin>:<frontmatter name>`. The release 2 Phase 0 init log lists `egm:egm-comprehension` for a frontmatter `name: egm-comprehension`, loaded with `--plugin-dir` (`idea-import-phase0/p1/run1-stream.jsonl:7`). So `name: check-reviewer` should give `idea:check-reviewer`.
- The same log warns "Default agents/ folder is ignored because the manifest sets "agents"". The spec should state that `plugin.json` must not gain an `agents` key, or, if it does, that the key must list both files.
- An agent of this shape had a first request of about 4,300 tokens (`subagent-tokens-sonnet.jsonl`: cache 3,247 + 1,103). That figure included EGM's persona as the agent body, about 1.2K tokens, so the base for a short body is lower.

**For Phase 0 to confirm:**

- What a plugin agent with no `model` in its frontmatter runs on. Rather than relying on the default, write `model: inherit` explicitly, so that "no `model` for `inherit`" means the session's model.
- That the Agent tool's `model` argument overrides the frontmatter, and whether `CLAUDE_CODE_SUBAGENT_MODEL` overrides both.
- That `tools: Read` (a string) is accepted.
- That a background run of a plugin agent reads `.ideas/.review/…` without a permission prompt.
- The exact error the Agent tool returns for an unknown `subagent_type`, which the fallback must recognise.
- That a session started before the upgrade, whose agents list predates `agents/`, takes the fallback path.
- That the main agent does not pick these agents on its own for unrelated work, despite the description.

## 8. Major: the cost target has no arithmetic, and the inputs have grown

**Spec:** "The reviewer agents"; NFR "Cost".

**What is wrong.** Release 2's quick check measured about 34,500 tokens. That figure was about 17,000 for the agent, plus a 20.9 KB standard and a 4.7 KB persona (I"Phase 5 results"). Since then:

- the standard has grown to 30,322 bytes (`wc -c`);
- the check persona will be most of round 4d's 19,131 bytes, against EGM's 4,748.

A rough estimate: about 3,200 (agent) + about 8,000 (standard) + about 3,500 (persona) + about 10,800 (bundle and output, as measured) ≈ 25,500, which is at or above the target before any tuning.

**Fix.** Put this budget in the spec. Make the trimmed standard copy, which today is only a conditional lever, the plan, or name a reviewer-only standard part assembled by the same marker mechanism. Then Phase 0 only confirms it.

## 9. Major: Phase 0 has no scorer for check findings

**Spec:** Phase 0 steps 2–4.

**What is wrong.**

- `idea-hostile-review-r4/scripts/collect.py` parses Flaw lines with release 3's `extract.parse`, and reads `/home/user/rv/…` paths outside the repository.
- Check findings (`<item> | <what> | <fix>`) need their own parser and key format.
- Release 2's keys (`idea-import-phase0/p2/classification.json`) cover the old ten bundles only.
- "Planted problems caught" and "false findings" need written rules, for example a finding on the right item with the wrong reason.

**Fix.** Name the scoring script to write, its key format (problem ID, item, a description that must match) and the blind-scoring procedure.

## 10. Major: blocker rule 2's list of citations is wrong and incomplete

**Spec:** "Blockers", rule 2.

**What is wrong.**

- "`invalidated by`" is not a link: the link is `invalidates` (`grammar.py`, `LINKS`).
- `forked to` is a line on the entry the import wrote, so rule 1 covers it already. What actually cites the imported entry is the *other* idea's `forked from` (`Idea.forked_from`), and the list leaves it out.
- `happened as <entry>` risk notes are also missing.

**Fix.** Define rule 2 as "every `Ref` the parser yields for a file", meaning all links, all note references and `forked_from`, rather than an enumeration.

## 11. Minor: the round-trip test contradicts the lead's header decision

**Spec:** Phase 3 tests: "gives the before file but for the `withdrawn` rows and the date". But "What the result looks like" leaves `update_count`, `reports_since_progress` and `last_progress` as the merge set them.

**Fix.** Add those three fields to the test's exceptions.

## 12. Minor: the import counter ignores merge records

**Spec:** "The merge record"; OQ1.

**What is wrong.** `_next_import` is the maximum of `.imports/counter` and the staging files present, plus 1 (`staging.py:71–78`). Most collision questions come out fine:

- the revision's `IMPORT-011.md` does not collide with the counter, which is at least 11 (written at `staging.py:653`);
- its new `.review/IMPORT-011/` does not collide with anything, because merge deleted the old one (`staging.py:1412`).

But if `counter` is lost or reset, a new import can take a number whose record is in `merged/`, and its merge overwrites that record. Check numbers also restart in the revision's record, so the target's carried-over `from: "IMPORT-011 check 2"` (`staging.py:1325`) becomes ambiguous.

**Fix.** Include `merged/IMPORT-*.json` in `_next_import`. Have the merge refuse to overwrite a record unless `revises` matches. Carry `revised` into `from`.

## 13. Minor: the shape of `reviewer.json` is loosely specified

**Spec:** "Reviewer files".

**Today** (`review.py:613–652`), the file holds:

- `standard`: `{source, sha256}`, one digest, because the copy is exact;
- `persona`: the same shape, or `null`;
- `brief` (only when there is no persona);
- `hostile`.

`source` is the absolute plugin path.

**Fix.** Name the release 4 fields, for example `{"source", "source_sha256", "copy_sha256"}`, and say that the `persona` and `brief` keys are dropped. State that a change to the assembly code alone, with the same source digest, is caught by comparing the copy's digest with freshly assembled text.

## 14. Minor: small inaccuracies

- The Status line cites `idea-undo-and-reviewers-reviews/review-report.md`, which does not exist.
- "Who implements" assigns "the inverse" to `apply.py`, while Phase 3 puts it in `merged.py`.
- Header "key 13" is really a third *optional* key after `for_review` and `review` (`frontmatter.py:84–87`, `STAGING_OPTIONAL_FIELDS`). A non-new staging file has 8 required keys. Say "optional key `revises`, after `review`".
- The Effects parser is strictly ordered (`EFFECT_LABELS`, `stagingfile.py:43–52`). Give the exact position of the two new lines, and say that they appear only when `revises` is set.
- The result JSON example lists `"reverted": R-2 also in removed`, which CUJ 18 never staged.
- `idea imports` is easily confused with `idea status`'s `imports` key (waiting staging files, `status.py:167`). Consider `idea merged`.
- Nothing says what `--forget` does while a revision is staged. It should refuse.
