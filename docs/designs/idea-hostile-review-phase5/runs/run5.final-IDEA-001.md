---
id: "IDEA-001"
title: "Retry policy for batch jobs"
status: "active"
opened: "2026-12-13"
updated: "2026-12-17"
last_progress: "2026-12-17"
update_count: 5
reports_since_progress: 1
movements: 1
resolves_into: []
budget_lines: 1000
---

# IDEA-001 — Retry policy for batch jobs

Reading this file makes you current. If you cannot answer 'what is the next open question?' from this file alone, the file has failed.

## Problem

Nightly batch jobs fail when the vendor rate-limits them with 429 responses, and finance does not get the enriched data by 02:30.

## Requirements

**R-1 — A batch run must finish within its 30-minute window.**
`stated` · Devon · 2026-12-13

## Assumptions

*(none yet)*

## Open questions

**Q-1 — Which layer retries vendor 429 responses?**
`stated` · Devon · 2026-12-13

### Resolved

*(none yet)*

## Options

**O-1 — Retry in the job, with jittered backoff capped by the time left in the window.**
`stated` · Devon · 2026-12-13
*addresses:* Q-1
*meets:* R-1

**O-2 — Rely on the vendor client, which does not retry, and add no retry of our own.**
`stated` · Devon · 2026-12-17
*addresses:* Q-1

## Insights

**I-1 — The vendor client retries 429 responses three times, with a fixed one-second wait.**
`discovered` · vendor/client.py · 2026-12-13

**I-3 — The vendor dropped the 60-second retry clause from their November terms.**
`stated` · Devon · 2026-12-17
I-2 is out of date: the clause it describes is no longer in the vendor's terms.

## Conclusions

**CN-1 — Retry 429 responses in the job after 1 to 5 seconds of jittered backoff.**
`derived` · from O-1, I-1 · 2026-12-13
*rests on:* O-1

## Risks

*(none yet)*

## Flaws

**FL-2 — contradiction: O-2 says the vendor client does not retry, I-1 says it retries three times**
`reviewed` · Devon · 2026-12-17
O-2 rests on the vendor client not retrying 429 responses. I-1, from vendor/client.py (max_retries = 3, retry_wait = 1.0), says it retries each 429 three times with a one-second wait. Both cannot hold. Devon is not sure our build of the client keeps max_retries; checking how we build the client (whether max_retries is overridden) settles which side stands.
*targets:* O-2, I-1

**FL-3 — unsupported: CN-1's 1 to 5 second backoff range has no source**
`reviewed` · consistency check · 2026-12-17
CN-1 says to retry after 1 to 5 seconds of jittered backoff. It is derived from O-1 and I-1, but neither gives that range: O-1 caps the backoff by the time left in the window, and I-1 describes the vendor client's fixed one-second wait. CN-1 also links only to O-1, an option, and not to I-1. To fix it, record where the 1 to 5 second range comes from and link CN-1 to it and to I-1, or drop the range from CN-1.
*targets:* CN-1

### Fixed

**FL-1 — contradiction: I-2 and CN-1 cannot both hold**
`reviewed` · release 2 contradicts link · 2026-12-17
Recorded in release 2 by the contradicts link on I-2.
*targets:* I-2, CN-1
*fixed by:* 2026-12-17 · D-1 · Devon · I-2 is out of date, the vendor dropped that clause from their November terms.

## Discarded

**D-1 — The vendor's terms forbid retrying a 429 response sooner than 60 seconds after it.**
`stated` · Devon · 2026-12-13
Invalidated: Out of date: the vendor dropped the 60-second retry clause from their November terms (I-3).
*contradicts:* CN-1

## Resolution

*(none yet)*

## History

| Old | New | Operation | Date | Note |
|---|---|---|---|---|
| I-2 | D-1 | invalidated | 2026-12-17 | Out of date: the vendor dropped the 60-second retry clause from their November terms (I-3). |
