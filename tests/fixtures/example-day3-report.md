**I-new1 — The vendor client already retries 429 responses three times.**
`discovered` · vendor/client.py · 2026-12-15
The retry happens inside the client library, before our code sees the error.
*narrows:* CN-1

**R-new1 — Retries should show in the job log.**
`stated` · Devon · 2026-12-15
*priority:* should · 2026-12-15 · Useful for support, not essential.

**O-new1 — Add no retry of our own; rely on the vendor client.**
`derived` · from I-new1 · 2026-12-15
*addresses:* Q-1
*meets:* R-1
*fails:* R-new1

**RK-new1 — Retrying in the job on top of the client's retries could trip the vendor's rate limit.**
`derived` · from I-new1 · 2026-12-15
*threatens:* CN-1

**move A-1 → D** · invalidated · The client retries 429 responses three times (I-new1).
**move CN-1 → Q as "Should the job retry 429 responses itself, up to three times?"** · demoted · It rested on A-1, which no longer holds.
