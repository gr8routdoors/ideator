**What this proposes**
IMPORT-002 stages one new requirement, R-new1: the review's list of what the agent left out of a source is paged, twenty items to a page. It is imported from Priya at 00:05:02 of the 2026-12-20 import design review, and its priority note records Devon's decision to make it a `should`, because paging matters only for long imports and a short list can be shown whole.

**How the existing system works, per this document**
The idea covers release 2's import design. The agent proposes entries from a source, the person previews and approves the import, and the review lists what was left out and why so the person can bring an item back (R-7). R-new1 refines how that left-out list is shown.

Checks:
- The passage (00:05:02 Priya: "The left-out list must be paged. Twenty items a page.", narrowed at 00:05:24 to the left-out part only) says what the entry says, and a requirement is the right kind.
- The `should` priority differs from the source's "must", but the priority note records that as Devon's decision. The quick check does not report that.
- R-7 defines "the review" and the left-out list, so a fresh reader can follow the entry.
- Nothing in the core conflicts with it. Paging at twenty fits Devon's note that a short list is shown whole.

No findings.
