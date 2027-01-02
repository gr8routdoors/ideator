---
id: "IDEA-001"
title: "Retry policy for batch jobs"
status: "active"
opened: "2026-12-13"
updated: "2026-12-14"
last_progress: "2026-12-14"
update_count: 2
reports_since_progress: 0
movements: 0
resolves_into: ["docs/designs/batch-retries.md"]
budget_lines: 1000
---

# IDEA-001 — Retry policy for batch jobs

Reading this file makes you current. If you cannot answer 'what is the next open question?' from this file alone, the file has failed.

## Problem

Batch jobs fail on transient vendor errors, and nobody has decided which layer should retry them.

## Requirements

**R-1 — A batch run must finish within its 30-minute window.**
`stated` · Devon · 2026-12-13

## Assumptions

**A-1 — The vendor client does not retry failed calls.**
`assumed` · - · 2026-12-13

## Open questions

*(none yet)*

### Resolved

**Q-1 — Which layer should retry 429 responses?**
`stated` · Devon · 2026-12-13
*answered by:* CN-1

## Options

*(none yet)*

## Insights

*(none yet)*

## Conclusions

**CN-1 — The job retries 429 responses itself, up to three times.**
`stated` · Devon · 2026-12-14
*rests on:* A-1, R-1
*confirmed by:* Devon · 2026-12-14

## Risks

*(none yet)*

## Flaws

*(none yet)*

### Fixed

*(none yet)*

## Discarded

*(none yet)*

## Sources

*(none yet)*

## Resolution

*(none yet)*

## History

*(none yet)*
