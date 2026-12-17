---
id: "IMPORT-002"
target: "IDEA-001"
title: "Retry policy for batch jobs"
created: "2026-12-15"
updated: "2026-12-15"
sources: ["wiki/Retry-solutioning"]
target_digest: "9c1e4b7a0d2f6e8c3b5a7d9f1e0c2b4a6d8f0e1c3b5a7d9f2e4c6b8a0d1f3e5c"
last_used: {"R": 0, "A": 0, "Q": 1, "O": 2, "I": 2, "CN": 0, "RK": 0, "C": 3}
---

# IMPORT-002 — Import into IDEA-001: Retry policy for batch jobs

Nothing in this file is in IDEA-001 yet. It is merged when the person approves it.

## Requirements

*(none yet)*

## Assumptions

*(none yet)*

## Open questions

**Q-new1 — Does CN-1 still hold, given I-new2?**
`derived` · from I-new2, CN-1 · 2026-12-15

## Options

**O-new1 — Honour Retry-After in the job and cap the wait at the remaining window.**
`imported` · wiki/Retry-solutioning, Options · 2026-12-15
*addresses:* Q-1

**O-new2 — Pass the remaining window to the vendor client as a deadline.**
`imported` · wiki/Retry-solutioning, Options · 2026-12-15
*addresses:* Q-1

## Insights

**I-new1 — The vendor client accepts a per-call deadline since version 3.2.**
`imported` · wiki/Retry-solutioning, Vendor behaviour · 2026-12-15
*supports:* A-1

**I-new2 — The vendor now sends Retry-After on every 429.**
`imported` · wiki/Retry-solutioning, Vendor behaviour · 2026-12-15
*contradicts:* CN-1

## Conclusions

*(none yet)*

## Risks

*(none yet)*

## Changes to IDEA-001

- C-1 · **cite R-1** · wiki/Retry-solutioning, Constraints
- C-2 · **answer Q-2 by I-new1**

## Effects

- New entries: Q-new1 → Q-3, O-new1 → O-3, O-new2 → O-4, I-new1 → I-2, I-new2 → I-3
- Changes: R-1: also in (C-1); Q-2: answered by I-new1 (C-2)
- Reopens: none
- Re-adds: none
- Set aside: none
- Open conflicts added: I-new2 contradicts CN-1
- Blocked: none
- Warning: Q-1 is resolved by CN-1, which I-new2 contradicts
- Size after merge: 214 of 1000 lines
