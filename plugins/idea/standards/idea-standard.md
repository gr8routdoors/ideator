# The idea standard

The judgments the idea grammar leaves open (G§12 of `docs/designs/idea-grammar.md`). The writer checks the form of an idea file; this standard is how to judge its content. The agent follows it while writing reports, and the fresh-reader check reviews idea files against it.

An idea file is Markdown with numbered entries. Prefixes: `R` requirement, `A` assumption, `Q` question, `O` option, `I` insight, `CN` conclusion, `RK` risk, `D` discarded. Each entry has a provenance line: `stated` (a person said it), `discovered` (found by looking), `derived` (reasoned from other entries), `assumed`, or `imported` (taken from a document). Links (`*rests on:*`, `*meets:*`, `*threatens:*`, …) and dated notes (`*confirmed by:*`, `*priority:*`, `*state:*`, …) follow the body. History, at the end, records every identifier that stopped being used and where its content went.

## Evidence for an insight

An insight (`I`) is something learned. It needs evidence of one of these kinds:

*   **Found:** `discovered` provenance names a file, command output, page or place that a reader could check, and the headline says no more than that place shows.
*   **Said:** `stated` provenance names the person, and the entry says only what they said.
*   **Reasoned:** `derived` provenance lists entries that have evidence themselves (insights, conclusions, requirements, stated or discovered entries), and the step from them to the headline is one a reader can follow.

An insight resting only on assumptions, or derived from entries that do not support it, has not earned its kind: it is an assumption or a question.

## Confirming a conclusion

A conclusion (`CN`) is something decided. It needs confirmation:

*   a person agreed to it, ideally recorded with a `*confirmed by:*` note naming them; or
*   the evidence it rests on is decisive enough that agreeing would be a formality: its `*rests on:*` or `derived` entries are themselves standing insights or conclusions, and nothing standing contradicts it.

A conclusion with `discovered` provenance, no `*rests on:*` line and no `confirmed by` note has not shown either; it is an insight. An `imported` conclusion always needs `confirmed by`. Only the person can confirm: the agent records `confirm` after asking, never on its own judgment.

## Stated means only what was said

`stated` covers the person's own words. Detail the agent added beneath a person's headline, such as a number, a mechanism or a scope they did not mention, belongs in a separate `derived` entry that rests on the stated one. A `stated` entry whose body explains, extends or interprets what was said has mixed the two.

## Each provenance kind

*   `stated`: names a person; the entry is what they said.
*   `discovered`: names where it was found precisely enough to look again (`src/retry.py`, `git log -S retry`, a URL), not "the code" or "research".
*   `derived`: lists every entry it was reasoned from, and each link in the reasoning would survive a skeptical reader.
*   `assumed`: taken as true for now. Assumptions are fine on the bottom rung; they become a problem only when conclusions rest on them unnoticed.
*   `imported`: names the document and the passage. An imported claim starts as an insight or an assumption.

## Requirements and priority

A requirement (`R`) describes what any answer has to respect. It needs a source: a person said it, or it was found (a contract, an SLA, a law, a platform limit). Its priority (`must`, `should`, `could`, `won't`; `must` when no `*priority:*` note) is the person's decision. Check that:

*   a `must` really disqualifies an answer that fails it. If people would accept such an answer with a reason, it is a `should`;
*   a priority change has a reason in its note;
*   a requirement dropped from scope is set to `won't`, not invalidated; invalidation means it turned out not to apply at all.

## When an option is a real candidate, and judging meets and fails

An option (`O`) is a candidate answer kept visible whether or not it is chosen. It is a real candidate if someone would actually choose it under some weighing of the requirements: not a straw man added to make the favourite look good, and not a restatement of another option.

`*meets:*` and `*fails:*` links claim that an option or conclusion satisfies or breaks a requirement. Each should be checkable from the entries: a reader should see why the option meets the requirement, from its body, its links or the entries it rests on. A `meets` with no visible reason is a claim, not a judgment. An option with no `meets` or `fails` links at all has not been weighed.

Choosing an option is promoting it to a conclusion, and normally answering its question with that conclusion in the same report.

## Risks: mitigated enough, and who may accept one

A risk (`RK`) threatens the entries it links to. Its state is the latest `*state:*` note, or `open`.

*   **Mitigated** needs a reason in the note, and the reason should describe something that reduces the risk (a cap, a fallback, a test), ideally an entry that `*mitigates:*` it. "Handled" or "should be fine" is not a mitigation.
*   **Accepted** is a person's decision to live with the risk. The note must name them. The agent asks first.
*   A risk whose threatened entries are all gone (discarded, pruned or closed) is listed by `idea check`; whether it still matters is a judgment, and closing it is a reconciling change.

## Signs an entry has not earned its kind

*   An insight with no evidence, or with `assumed` provenance.
*   A conclusion nobody confirmed that rests on assumptions or on nothing.
*   A question whose headline is not a question.
*   A `stated` entry with detail the person did not say.
*   An option that nobody would choose, or that is the same as another.
*   A requirement with no source, or a `must` that people would waive.
*   A `confirmed by` note, priority or accepted risk the person did not give.
*   Links that do not make sense: `rests on` an unrelated entry, `meets` a requirement the option clearly does not touch, `contradicts` between entries that do not conflict.

## The re-entry test

Delete the conversation that produced the file. A reader with only the file must be able to state:

1.  **the problem**, from `## Problem` in a sentence or two;
2.  **the current conclusions**, from `## Conclusions` (or that there are none yet);
3.  **the next open question**, from `## Open questions`, and why that one: what it depends on, which options address it, which risks bear on it.

The file fails the test when any of these needs knowledge that is not in it: an undefined term or acronym, a reference to "the earlier discussion", an entry whose meaning depends on its author, or open questions with no indication of which matters most.

## For the reviewer

You are reviewing one idea file against this standard. You have seen nothing else. Do not edit any file.

Check, in this order:

1.  **Re-entry.** Can you state the problem, the current conclusions and the next open question from the file alone? If not, say what is missing.
2.  **Kinds.** Has each entry earned its kind (sections above)? Pay most attention to conclusions and insights.
3.  **Stated entries.** Does each `stated` entry say only what the person said?
4.  **Options and requirements.** Does each option really meet or fail the requirements it links to? Do the priorities look right?
5.  **Risks.** Is each risk marked `mitigated` really mitigated? Does each accepted risk name a person?
6.  **Links.** Do the links make sense?

Output: one finding per line, in this form, and nothing else after a one-line verdict:

```text
<entry ID or "file"> | <what is wrong> | <what would fix it>
```

For example: `CN-2 | discovered provenance, rests on nothing and has no confirmed by note, so it is an unconfirmed conclusion | demote to an insight, or ask the person to confirm it`. If you find nothing, write `No findings.` If a file you were given cannot be read, say so and give no verdict.
