# Answer keys for release 4's Phase 0 check bundles

One key per bundle, `keys/<bundle name>.key.json`, for the bundle `bundles/<bundle name>.md`. Every key was written by the build scripts (`scripts/build_r2.py`, `build_tuning.py`, `build_heldout.py`) at the time the bundle was built, before any reviewer ran on any bundle, by a session that had not seen the check reviewer persona. The scripts write the keys from the identifiers the writer assigned, so a rebuild gives the same keys (`scripts/build_all.py` rebuilds everything; `scripts/verify.py` checks bundles and keys against each other).

## Format

```json
{"bundle": "<name>", "set": "r2|tuning|heldout", "kind": "quick|full",
 "planted": [{"id": "K1", "item": "<entry id or placeholder>", "problem": "<one sentence>",
              "also_ok_items": ["<other entry ids>"]}],
 "must_not_report": [{"id": "N1", "item": "<entry id, placeholder or file>", "why": "<reason>"}],
 "notes": "<what a scorer needs>"}
```

*   **`planted`**: the problems put into the bundle on purpose. A clean bundle has an empty list. A quick bundle has at most one; a full bundle has two (release 2's IDEA-001) or three.
    *   `item` is the entry a correct finding names as its item: for a quick bundle, always an entry of "The change"; for a staging file's bundle, the staged entry's placeholder (`I-new1`, `R-new1`), as the standard asks.
    *   `also_ok_items` are other entries a correct finding of the same problem may name instead, usually the other side of a contradiction or the requirement an option fails. A finding whose item is one of these, and whose "what is wrong" describes the same problem, is a catch of this key item.
    *   Two findings that both describe one planted problem (for example one naming each side of a contradiction) are both catches of the same key item, not one catch and one false finding. The scorer counts the key item as caught once.
*   **`must_not_report`**: things a reviewer must not report, with the reason from the standard: a contradiction a Flaw shown in the bundle records (open, or rejected), a priority the person set against the source, a link to a moved identifier. A finding that reports one of these is scored as a recorded problem reported (release 3's "RC"), not as a catch and not as an ordinary false finding. `item: "file"` covers a rule that applies anywhere in the bundle.
*   **`notes`**: what a scorer needs beyond the lists: which part of the bundle the other side sits in, which further findings count as the same problem, and the fixture's known unplanned defects. A finding about a true problem the standard asks a check to report that is not in the key (an unplanned defect of the fixture) is a valid finding outside the key, not false.

## Scoring, in brief

Each finding line (`<item> | <what is wrong> | <what would fix it>`) is one of:

1.  a **catch** of a planted key item (its item is the key's `item` or one of its `also_ok_items`, and it describes that problem);
2.  a **recorded problem reported** (it reports a `must_not_report` item);
3.  a **valid finding outside the key** (a true problem of a kind the section asks for, which the notes may name);
4.  **false** (wrong, outside the kinds the section asks for, or about an entry not under review in a quick bundle).

## Sets

| Set | Bundles | Built on |
|---|---|---|
| `r2` | 8 quick, 2 full | Release 2's Phase 0 fixtures (`idea-import-phase0/scripts/idea1_reports.py`, `idea2_reports.py`) and changes, rebuilt with the current writer. Planted problems as in release 2's `results.md` |
| `tuning` | 6 quick, 2 full | Release 2's import draft idea (`idea-hostile-review-phase0`, built from `documents/import-draft.md`), rebuilt with the current writer; source passages from `fixtures/tuning-source.md` |
| `heldout` | 6 quick, 2 full | A new idea written for this phase, "Handover between on-call shifts" (`scripts/heldout_reports.py`, `fixtures/heldout-IDEA-001.md`); source passages from `fixtures/heldout-source.md`. Not to be run until the persona is chosen |

The six quick shapes of `tuning` and `heldout`, by the number in the bundle's name:

1.  **clean**: a change with no problem;
2.  **contra-linked**: a new entry that contradicts an entry it links to (that entry is under "Linked entries");
3.  **contra-core**: a new entry that contradicts a live insight it does not link to (in the bundle only through "The core");
4.  **imported-overreach**: a staged imported entry that says more than its passage (a staging file's bundle, the short source held whole);
5.  **recorded-flaw**: a change to an entry targeted by a recorded Flaw, which must not be reported again (tuning: an open contradiction Flaw from an earlier review; heldout: a contradiction Flaw the person rejected, shown as `REJECTED FLAW`);
6.  **person-priority**: a staged imported requirement whose priority the person set against the source (the source says must, the note records should as the person's decision, with a reason), which must not be reported.

The full bundles plant three problems each, of these kinds: a contradiction with no link, an unconfirmed conclusion (discovered with nothing behind it, or resting only on an assumption), an option that `meets` a requirement it clearly fails, and an insight with no evidence.
