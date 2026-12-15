# Stage 8: intermediate zoom-out review of idea-import.md

*   **Reviewer:** Skeptical Architect (Zoom Out Goldfish), Mode: REVIEW
*   **Target:** `docs/designs/idea-import.md` (full file, revised after stages 5–7; previous version `e053540`)
*   **Standard:** `zoom-out-standard.md`
*   **Context read:** `idea-import-brief.md`, `idea-plugin.md`, `idea-grammar.md`, `docs/roadmap.md`, the stage 5–7 reports, and the release 1 code (`plugins/idea/lib/idea/state.py`, `store.py`, `apply.py`, `digests.py`, `hooks.py`, `hooks/hooks.json`).

## Context sufficiency (§0)

Passes, and better than in `e053540`. The new "Background: release 1 in brief" and "Terms" sections let a fresh reader follow kinds, provenance, standing, moves, reconciling reports, invariants and the fresh-reader check without opening the release 1 documents.

## Overall verdict

The revision is sound as a whole. Every earlier Blocker and Major is resolved or decided on purpose (table at the end). The architecture is unchanged and stays simple: the agent judges, the writer does mechanics, and an import is an ordinary report with a dry run in front of it. The additions are mostly proportionate and fit each other:

*   Computing the token from the would-be file is a simplification. It drops the byte recipe and covers other ideas and the date in one rule.
*   The approval phrase reuses the prompt hook, which already runs on every message.
*   The security section, the version-skew note, matching of discarded entries, the explicit priority and the new `check` warning are each one paragraph or one table row.

The new surface is now one subcommand, `--expect` on two commands, `open --report`, one module (`approvals.py`), two data-folder files, one hook branch, one directive, one note, one warning and one grammar exception. That is acceptable for the problem. I found no Blocker. One Major is a leftover from the old token recipe that now contradicts the new one. The other is a gap in the grammar changes: the grammar is the stated authority, and the new warning is not written into it. The rest are Nits.

---

## Findings

### 🟡 Major 1: `--reconcile` cannot change the new token, yet the text and a test say it does

*   **Scope:** "Previewing and applying: the writer", **The token** ("Anything that changes the result changes the token: the idea, the report, `--reconcile`, …"); "`--expect TOKEN` on `record`", step 3, third cause ("the report, the `--reconcile` flag, or an idea it links to has changed"); Phase 2 item 11, "Token mismatch refused, with the right cause, after: … a changed `--reconcile` flag".
*   **Problem:** The token is now SHA-256(current bytes, would-be bytes). In release 1 the flag only gates what is accepted (`apply.py`: without `reconcile`, a reconciling item raises `Refused`). It never changes the bytes written. So there are two cases:
    *   The report has reconciling items. Then `record --expect` without the flag is refused by the ordinary "accepted only in a reconciling report" refusal, before any token comparison.
    *   The report has none. Then both runs produce the same bytes and the same token, and the apply succeeds, which is correct.

    No case produces a token mismatch, so the Phase 2 test cannot be written as specified. The sentence in **The token** is a leftover from the old recipe in `e053540`, which hashed the mode.
*   **Rationale:** The new recipe is simpler because it hashes only the result. The surrounding text should say so, or a reader will design a mode field into the token again.
*   **Fix:** Remove `--reconcile` from the token's list of inputs and from the third refusal cause. Replace the Phase 2 test with: "a report previewed with `--reconcile` and recorded without it is refused with the ordinary reconcile refusal". Also say once that the token covers only the bytes, so whatever does not change the bytes does not change the token. That includes a reworded report with the same result.

### 🟡 Major 2: The new `check` warning, and the priority rule, are missing from "Changes to the grammar"

*   **Scope:** "Changes to `idea check`" ("Like G§4's other warnings"); "Changes to the grammar", items 1–6; "What changes" diagram; Overview, "Release 2 changes four parts of release 1"; Phase 1 item 1 ("Apply … items 1–6").
*   **Problem:** The warnings are listed in G§4 ("**warning:** a standing conclusion that `fails` a standing `must` requirement; a resolved question answered from another idea …"). The design adds a third warning but lists no G§4 change, while it says "The grammar stays the authority on the file format". Two related omissions:
    *   G§10's `note-line` comment for new entries reads "`*priority:* …` ; (* on a new R; omit for must *)". The new rule in grammar change 1 ("always carries a `priority` note, even for `must`") contradicts that comment, and item 5 does not touch it.
    *   The Overview's "four parts" list and the "What changes" diagram leave out `idea check`, which changes behaviour on every idea, imported or not.
*   **Rationale:** Implementers apply the grammar first (Phase 1 item 1). An omission there means `check.py` gets a warning the grammar does not define. Release 1 kept `check`, the grammar and the plugin design in step, and this should too.
*   **Fix:** Add grammar change 7, "G§4: the warning list gains: a standing entry `contradicts` the entry, followed forward, that answers a resolved question, in this idea or another". In item 5, amend the `priority` comment to "omit for `must`, except on an imported R". Add `check` to the Overview list and to the diagram ("check: + warning for a contradicted answer"), and make Phase 1 item 1 say "items 1–7".

### 🟢 Nit 3: Naming the cause of a refusal brings back a dependency on the preview files that is only half specified

*   **Scope:** "`--expect TOKEN` on `record`", step 3; the preview's `.json` ("records the preview (token, date, idea)"); Data table.
*   **Problem:** To report "IDEA-001 has changed since the preview", `record` has to know the digest of the file the preview read. The `.json` lists token, date and idea, but not that digest. The `.json` is also one slot per idea (`new.json` for every new idea), so a second preview of the same idea from another session overwrites it. The first session's refusal would then name the wrong cause. The token comparison itself stays correct.
*   **Rationale:** This answers stage 6's request to name the date. Even so, it is the only reason `record` reads the preview files, which are otherwise display-only.
*   **Fix:** Either list the previewed file's digest among the `.json` fields and say the cause is best-effort, or drop the cause analysis. In that case, use one refusal ("the result differs from the preview") plus the hint to preview again: the skill already shows what changed after the new preview (step 8, CUJ 8 step 2).

### 🟢 Nit 4: "Who implements each part" credits invariant 7 with the imported-priority rule

*   **Scope:** "Who implements each part", row "Imported requirement priority", column "Writer checks (`idea check`)": "invariant 7".
*   **Problem:** Invariant 7 checks that a kind-specific note sits on an allowed kind (G§11). It does not check that a note is present. The rule is enforced only by `parse_report` (Phase 1 item 3), and nothing in `check` sees a file whose imported R lacks a priority.
*   **Fix:** Change the cell to "—". If the rule is meant to hold for files, add it as a new invariant in grammar change 1. The report rule is enough as designed.

### 🟢 Nit 5: The approval phrase for a single quoted claim makes mislabelling the easy path; no fallback if P2 fails

*   **Scope:** OQ3; OQ4; "Limits"; skill step 7; Phase 0 P2; Risks row "The agent labels imported claims `stated` to skip the preview".
*   **Problem:** In release 1 the skill records a single quoted claim with `imported` provenance mid-conversation (P"Non-Goals"). In release 2 that claim needs a preview, a four-group review and a typed phrase. The more friction there is, the more likely the agent files a quoted claim as `stated` or `discovered`. The design names that bypass and leaves it to the fresh-reader check, which runs only on request or at close. Also, the design rests the whole gate on P2, but does not say what happens if P2 shows that the hook does not see the exact text or cannot show the notice.
*   **Rationale:** The gate is deliberately a guard "against accidents, not an adversarial agent", like `--reconcile`. Its cost should stay at the level of `--reconcile`, or the guard creates the accident it is meant to stop.
*   **Fix:** Have the skill give a one-item import a short review: one line with the entry, its passage and the phrase, with no groups. Name OQ4's alternative 1 as the fallback if P2 fails, and say that P2's result decides OQ4.

### 🟢 Nit 6: Abandoned previews stay in the data folder indefinitely

*   **Scope:** "Security and privacy", "What the plugin stores outside the repository"; NFR "Security & Privacy" ("deletes preview files on apply").
*   **Problem:** A preview the person never approves is never applied, so it is never deleted. It stays until the next preview of that idea, which may never come. Its imported text stays with it, including content the review flagged as sensitive. The text says preview files are deleted on apply and replaced by the next preview, which is true but leaves this case out.
*   **Fix:** Drop preview files on the same 24-hour rule as approvals, swept by the same reads. Alternatively, state that an abandoned preview stays until the idea is previewed again. Either fits in one sentence and needs no new mechanism.

### 🟢 Nit 7: A revived discarded entry has no link in the file to what it revives

*   **Scope:** "The import, step by step", step 4, row "revives a discarded or set-aside entry".
*   **Problem:** The person sees the earlier reason in the review, but the new entry in the file does not mention the discarded one. A later reader sees a fresh option with no trace that it was killed before, which is the drift the Problem section names.
*   **Fix:** Have the new entry's body name the entry it revives ("Revives D-2, killed because …"). This needs no grammar change. Leave a link kind for later.

### 🟢 Nit 8: `approvals.py` should reuse the locked-JSON pattern of `state.py`

*   **Scope:** Phase 2 item 8 (`record_approval`, `find_approval`, `consume`, `<state>/approvals.lock`).
*   **Problem:** `state.py` already has a locked read-modify-write of a JSON file in the data folder (`_read`, `_write` with `atomic_write`, `_locked`), keyed by the ideas folder (`_key`). The design reuses `_key` for the preview folder but describes a fresh lock and file convention for approvals.
*   **Fix:** Say that `approvals.py` uses the same helpers, factored out of `state.py` if needed, rather than a second implementation.

### 🟢 Nit 9: Two small overstatements in the compatibility goal and the Goals list

*   **Scope:** Goals, "Release 1 files stay valid … Every release 1 command keeps its meaning, with one deliberate change (OQ3)"; Goals, "If anything that affects the result changes between preview and approval".
*   **Problem:**
    *   The new `check` warning is a second change to a release 1 command. A release 1 file with an existing `contradicts` link on a resolved question's answer starts showing a warning in `check` and at session start.
    *   The token protects the interval between preview and *apply*, not preview and approval.
*   **Fix:** Name the warning as a second deliberate change, also in NFR "Compatibility" for any release 1 `check` test it affects. Write "between preview and apply".

### 🟢 Nit 10: The full preview JSON is still in the Technical Plan (carried over from stage 5, Nit 6)

*   **Scope:** "Previewing and applying: the writer", the `jsonc` block.
*   **Problem:** The byte recipe is gone, which was the main point of the earlier Nit. The full example remains, with every field. The bullets under it already explain the fields the review uses.
*   **Fix:** Optional. Keep the example as it is, since it now documents fields for the skill, or move it to Phase 2 item 10. Not worth a revision on its own.

---

## Checked and judged proportionate

*   **Token from the would-be file.** It is simpler than the earlier recipe and closes stage 7 M1 (other ideas) and the date problem with one rule. Warnings that depend on other ideas but change no bytes are not covered, which is harmless because warnings are not written.
*   **Approval through the prompt hook.** It needs no new process and is honest about its limits ("Limits"). It is Devon's decision under OQ4.
*   **Security section and OQ5.** They are short, close stage 7 B1, and add no mechanism beyond the skill and standard text.
*   **Explicit priority on imported requirements.** One grammar exception, and it removes the silent `must` (stage 7 M6, inventive M2). Imports that add a requirement become reconciling, which is consistent with step 2.
*   **Matching of discarded entries and "already imported".** Two rows in the matching table. Remembering what was left out is correctly a Non-Goal.
*   **Version skew.** "Upgrade together", a README note and a Risks row. There is correctly no grammar version field.
*   **Alternative F and "always reconciling" for `open --report`.** They resolve stage 5 Major 2 and Nit 4.
*   **`_compute` shared by `record`, `preview` and `open`.** This resolves stage 5 Nit 5.
*   **The new `check` warning.** It is small and in scope, because it answers the Problem's "the idea keeps showing the old answer as standing". Only its place in the grammar is missing (Major 2).

---

## Earlier Blockers and Majors

| Stage, reviewer, finding | Status | Where resolved |
|---|---|---|
| 5 zoom-out M1: preview gate breaks release 0.1 compatibility | Resolved (decided) | Goals "one deliberate change (OQ3)"; OQ3; NFR Compatibility lists changed tests |
| 5 zoom-out M2: `open --report` has no `--reconcile` | Resolved | `open --report` and `preview --new` always reconciling |
| 5 zoom-out M3: preview files and retention are speculative | Resolved (simplified) | One file per idea, no diff, no retention numbers; Nit 3 and Nit 6 remain |
| 5 inventive M1: approval not enforced | Resolved | Approval phrase through the prompt hook (OQ4) |
| 5 inventive M2: imported R defaults to `must` | Resolved | Explicit priority required; listed under "your decisions" |
| 5 inventive M3: the 25-entry split | Resolved | One report; batches only for context, with whole-source extraction |
| 5 inventive M4: declined contradiction stays passive | Resolved | Offered question (CUJ 7) and new `check` warning |
| 6 comprehension M1–M3, M6: undefined G§/P references, kinds, reconcile, fresh-reader check | Resolved | "Background: release 1 in brief", "Terms" |
| 6 comprehension M4: default priority | Resolved | Skill step 5; grammar change 1 |
| 6 comprehension M5: imported CN rule unclear | Resolved | Grammar change 1; Who-implements row |
| 6 comprehension M7: misleading refusal at midnight | Resolved | Date named as a cause; Alternative G |
| 7 design B1: no security or privacy analysis | Resolved | "Security and privacy"; OQ5; Risks rows; CUJ 10 |
| 7 design M1: token ignores other ideas | Resolved | Token from the would-be file |
| 7 design M2: bypass through provenance | Resolved (accepted as a limit) | "Limits"; Risks row; fresh-reader flag |
| 7 design M3: compatibility goal | Resolved | As for stage 5 zoom-out M1 |
| 7 design M4: mixed versions | Resolved | NFR Rollout & Rollback; Risks row; README |
| 7 design M5: `open` lacks reconcile | Resolved | Always reconciling |
| 7 design M6: imported priority | Resolved | Explicit priority |
| 7 design M7: discarded entries not matched | Resolved | Matching row "revives …" (Nit 7 remains) |
| 7 design M8: split loses later withdrawals | Resolved | Step 3 whole-source extraction; batching rule |
| 7 design M9: re-imports | Resolved | "already imported" row; Non-Goal on remembering left-out items |
| 7 design M10: declined undercut looks settled | Resolved | New warning (its grammar entry is missing: Major 2) |
| 7 structural M1: roadmap | Resolved | Phase 3 item 15 |
| 7 structural M2: Additional Resources, Future Improvements | Resolved | Both sections added; ADR-011 located |
| 7 structural M3: NFR categories | Resolved | Labelled NFRs |
| 7 structural M4: Risks rows | Resolved | Security, version-skew and injection rows |
| 7 structural M5: rejected hook as mitigation; invariant 10 | Resolved | Mitigations reworded |
| 7 structural M6: OQ alternatives lack reasons | Resolved | "Rejected because" on every alternative |
| 7 style M1–M5 | Resolved | Overview, Goals, grammar change 1, NFR reworded |

Not resolved: none. The fix for stage 7 design M10 is in place, but it is not written into the grammar (Major 2 above).
