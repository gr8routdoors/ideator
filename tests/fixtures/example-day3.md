---
id: "IDEA-001"
title: "Retry policy for batch jobs"
status: "active"
opened: "2026-12-13"
updated: "2026-12-15"
last_progress: "2026-12-14"
update_count: 3
reports_since_progress: 1
movements: 2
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

**R-2 — Retries should show in the job log.**
`stated` · Devon · 2026-12-15
*priority:* should · 2026-12-15 · Useful for support, not essential.

## Assumptions

*(none yet)*

## Open questions

**Q-1 — Which layer should retry 429 responses?**
`stated` · Devon · 2026-12-13
*answered by:* CN-1
*reopened:* 2026-12-15 · answer now Q-2

**Q-2 — Should the job retry 429 responses itself, up to three times?**
`stated` · Devon · 2026-12-14
*rests on:* A-1, R-1
*confirmed by:* Devon · 2026-12-14

### Resolved

*(none yet)*

## Options

**O-1 — Add no retry of our own; rely on the vendor client.**
`derived` · from I-1 · 2026-12-15
*addresses:* Q-1
*meets:* R-1
*fails:* R-2

## Insights

**I-1 — The vendor client already retries 429 responses three times.**
`discovered` · vendor/client.py · 2026-12-15
The retry happens inside the client library, before our code sees the error.
*narrows:* Q-2

## Conclusions

*(none yet)*

## Risks

**RK-1 — Retrying in the job on top of the client's retries could trip the vendor's rate limit.**
`derived` · from I-1 · 2026-12-15
*threatens:* Q-2

## Flaws

*(none yet)*

### Fixed

*(none yet)*

## Discarded

**D-1 — The vendor client does not retry failed calls.**
`assumed` · - · 2026-12-13
Invalidated: The client retries 429 responses three times (I-1).

## Sources

*(none yet)*

## Resolution

*(none yet)*

## History

| Old | New | Operation | Date | Note |
|---|---|---|---|---|
| A-1 | D-1 | invalidated | 2026-12-15 | The client retries 429 responses three times (I-1). |
| CN-1 | Q-2 | demoted | 2026-12-15 | It rested on A-1, which no longer holds. (was: "The job retries 429 responses itself, up to three times.") |
