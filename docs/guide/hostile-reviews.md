# Flaws and hostile reviews

A design document written in a hurry, by a person or by an agent, carries contradictions, claims nothing backs, and gaps. A **hostile review** has a reviewer read a whole idea, and the documents it came from, looking for exactly those. What it finds are **Flaws**: problems kept in the idea, each attached to the entries it is about, until you settle them.

## Flaws

A Flaw is an entry of its own kind, `FL`, under `## Flaws`. Its heading gives its type and what is wrong; its provenance names who raised it; its body says where and what would settle it; its `targets` link names the entries it is about:

```markdown
**FL-1 — contradiction: R-3 caps retries at three; I-9 describes five**
`reviewed` · hostile reviewer · 2026-12-16
R-3 (S-1, Retries) says three; I-9 (S-1, Sequence) shows five attempts. One is wrong; settle which.
*targets:* R-3, I-9
```

There are five types:

| Type | What is wrong |
|---|---|
| `contradiction` | Two entries cannot both hold |
| `inconsistency` | Two entries can both hold but disagree: two names for one thing, numbers that do not match |
| `error` | An entry is wrong, against the code, a source, arithmetic or a fact |
| `gap` | Something the problem needs that no entry covers |
| `unsupported` | An entry claims more than its evidence shows |

The design defines each, with what counts as a fix ([The Flaw types](../designs/idea-hostile-review.md#the-flaw-types)).

A Flaw can come from a hostile review, from you ("that's wrong: R-2 and the diagram disagree"; Claude offers to record it), from a [consistency check's finding](consistency-checks.md#findings) you keep, or from an import that conflicts with the idea ([Importing sources](importing.md#what-claude-proposes)). Release 2's recorded contradictions become Flaws when you upgrade ([Upgrading](upgrading.md#upgrading-from-02-to-03)).

## Settling a Flaw

A Flaw stays **open** until you settle it, in one of three ways. Claude asks you each time and records your name and reason; it never settles one on its own.

*   **Fix it.** Claude makes the change that settles it, a new requirement for a gap, say, or the wrong side of a contradiction moved to Discarded, and records the fix in the same step: the Flaw moves under `### Fixed`, naming the entry that fixed it. If that entry later stops standing, the Flaw opens again, and Claude tells you.
*   **Accept it.** The problem is real, and you will live with it, for now or for good. It stays in the idea, marked accepted with your reason, and holds nothing up; resolving the idea lists it. A contradiction cannot be accepted: it is fixed or rejected.
*   **Reject it.** You judge it wrong. It leaves the file, leaving a History row with your reason, and later reviews are told not to raise it again.

Fixed Flaws can be **pruned** to save space, like answered questions: Claude offers it before you resolve the idea, and each becomes a History row naming its fix.

## What a Flaw holds up

*   **Confirming a conclusion** waits while an open Flaw targets it. Choosing an option that a reviewer says nothing backs waits until you fix, accept or reject that Flaw.
*   **Resolving an idea** waits while it has any open Flaw.

Nothing else waits on Flaws: recording, importing, archiving and the checks go on as usual. Unlike a consistency check's findings, which stay in your checkout, Flaws are committed with the idea, so your team sees them. The exact rule is in the design ([Gates](../designs/idea-hostile-review.md#gates)).

## A hostile review

Ask for one when an idea holds a draft you want torn apart: "give IDEA-014 a hostile review, with the two docs". It runs on request only, never after each change. The idea must be active: a review of a resolved or archived idea waits until you agree to restore it ([Closing an idea](working-with-ideas.md#closing-an-idea)), and Claude asks first. Once restored, the idea's new Flaws must be settled before you resolve it again.

1.  **Claude stages the review** as an import of its own, against the idea, and passes the reviewer the text of those of the idea's [sources](ideas.md#sources-and-citations) that you name and it can open. The others are marked `not given`, and the reviewer does not judge what it would need to read there. You can also name a document the idea does not cite. When a passage that an entry rests on has changed since it was imported, the reviewer is told which entry.
2.  **A fresh reviewer reads the whole idea and the documents,** in the background, and proposes Flaws. It runs as the plugin's own reviewer agent, `idea:hostile-reviewer`, which can only read. It follows the plugin's own hostile reviewer persona ([`hostile-reviewer.md`](../../plugins/idea/standards/hostile-reviewer.md)), which reads the idea in turn as a fresh reader, an architect, a critic and the engineer who has to build it, and the idea standard's "Hostile review" section ([the idea standard](../../plugins/idea/standards/idea-standard.md)): a choice the design states is not a Flaw, an option is not faulted for being unchosen, and only the idea and the documents count as evidence. The `hostile_model` setting picks its model ([Settings](reference.md#settings)).
3.  **Claude shows you the proposed Flaws,** contradictions first, each with its type, targets and the reviewer's explanation; those that may repeat a Flaw you already have or rejected; and the lines it left out, with why.
4.  **You keep, drop, accept or reject** each one, with a reason for acceptances and rejections, as for any import ([Keep, drop, change](importing.md#keep-drop-change)).
5.  **You approve, and Claude merges.** The receipt lists the Flaws created, those recorded as rejected, and how many are open. Like any import, the merge can be quickly undone until the idea is next written ([Taking an import back](importing.md#taking-an-import-back)).

Then work through them, a few at a time or all at once. The design walks through a whole review and what follows ([CUJ 13](../designs/idea-hostile-review.md#cuj-13-a-hostile-review-of-a-rushed-design) and [CUJ 14](../designs/idea-hostile-review.md#cuj-14-working-through-the-flaws)).

**What it costs and catches.** A review reads the whole idea and the documents, so it costs far more than a quick check; the release notes give the measurements ([release notes](../releases/)). It finds many problems, not all of them, and some it raises are not real: that is why each one waits for your judgment.

**Imports for review.** When you import documents to review them, their decisions arrive as options, so that a review's Flaws can hold them back until you choose ([Importing documents to review them](importing.md#importing-documents-to-review-them)).

**Next:** the [Reference](reference.md), or [Troubleshooting](troubleshooting.md) when something goes wrong.
