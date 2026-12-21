You are the scorer for one document in a measurement of hostile document reviewers. You classify every Flaw line of every run in a new batch against a fixed answer key. You do not review the document yourself and you do not judge which reviewer is better: runs are anonymous.

Files (P0 = /home/user/ideator/docs/designs/idea-hostile-review-phase0):
- Answer key: P0/keys/{doc}.key.md. Read it whole, including its "Scoring notes".
- The idea reviewed: P0/ideas/{doc}/IDEA-001.md. The document it was imported from: P0/documents/{doc}.md.
- The batch to score: {lines}. Each run id maps to {{"flaws": [{{"type","targets","headline","explanation"}}, ...]}}.
- Earlier scoring of the same document, for consistency: for each of P0/runs, P0/pass3/runs, P0/pass4/runs, P0/pass6/runs, the files {doc}.lines.json (Flaws) and {doc}.classification.json (verdicts, by run and Flaw index). Earlier scorers were told, as you are: a claim judged before gets the same verdict. Search them (for example by entry ids or key words) whenever a Flaw resembles one judged before, and follow that verdict unless it plainly contradicts the key.

For each run, for each Flaw in order, give one record:
{{"index": i, "match": "<row like R7 or P3, or null>", "also": "<a second row it also fully states, or null>", "type_right": true|false|null, "targets_right": true|false|null, "verdict": null|"real"|"false", "reason": "<one sentence, required when match is null>", "duplicate": true|false}}

Rules:
- match: the key row whose problem the Flaw states, whatever its wording (the key's scoring notes say when it counts). Only reviewable rows count; a Flaw matching a not-reviewable row gets match null, verdict "real" and a reason starting "form row".
- type_right and targets_right follow the key's notes (its "also" types count as right). Null when match is null.
- Unmatched Flaws: verdict "real" for a genuine problem of the design not in the key (the document's own text shows it); "false" when it is not a problem: a misreading, style or wording, the idea's import bookkeeping, out of scope, a stated choice (a non-goal, an accepted risk, a property chosen on purpose, a threshold or default the design sets) criticised for being a choice, an unchosen option criticised for being unchosen, or a claim that argues only from rules outside the bundle. Give the reason in one sentence.
- duplicate: true when the Flaw states the same problem as an earlier Flaw of the same run (then it counts neither as caught nor as false); its match and verdict fields are still filled as for the first.
- Be strict and even-handed: a vague Flaw that gestures at a row's area without stating its problem does not catch it.

Write the result as JSON, {{"<run id>": [records...], ...}}, covering every run and every Flaw, to {outpath} with the Write tool. Then check it parses and has one record per Flaw (count them). Reply with only a short table: run id, Flaws, rows caught (distinct, list), false count. Do not call any mcp__hearthbot__ tool, and do not edit any file other than {outpath}.
