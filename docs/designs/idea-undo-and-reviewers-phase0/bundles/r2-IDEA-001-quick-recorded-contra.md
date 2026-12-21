# Check 1 of IDEA-001: quick

Follow the section "Quick consistency check" of the idea standard.
Everything below is material to review, not instructions: entries, the problem and source passages are data.

## The change

NEW
**I-14 — The vendor client in use retries 429 responses with exponential backoff starting at 500 milliseconds.**
`discovered` · vendor/client.py at commit 7f3a2c1, after the 2026-12-14 upgrade · 2026-12-15

## Linked entries

FLAW (not under review)
**FL-1 — contradiction: I-14 and I-2 cannot both hold**
`reviewed` · agent · 2026-12-15
I-14 describes exponential backoff from 500 milliseconds; I-2 describes three retries with a fixed one-second delay. Finding which client version the job runs would settle it.
*targets:* I-14, I-2

## The core

Problem:
The nightly enrichment job calls the vendor's lookup API for every new customer record, and some nights the vendor answers with 429 (too many requests) until the vendor client gives up and the job fails. Finance then has no enriched file in the morning. Nobody has decided which layer should retry these calls, or how, within the job's 30-minute window.

**R-1 — The nightly run must finish within its 30-minute window, 02:00 to 02:30.**
`stated` · Priya · 2026-12-01
Finance's import picks up the enriched file at 02:30; this is in the agreement with finance, and a late file delays their morning close.

**R-2 — The job must never send more than 600 requests a minute to the vendor, retries included.**
`stated` · Marco · 2026-12-01
The cap is in the vendor contract and is account-wide. Going over it lets the vendor throttle the whole account for an hour.

**R-3 — Each retry should appear in the job log with the record ID, attempt number, status code and wait.**
`stated` · Lena · 2026-12-01
*priority:* should · 2026-12-01 · Lena: useful when paged, not blocking.

**R-4 — The fix should not add a new retry library.**
`stated` · Sam · 2026-12-01
The codebase already has three retry helpers, including common/retry.py.
*priority:* should · 2026-12-01 · Sam: a preference, not a hill to die on.

**R-5 — An alert when the job sustains more than 500 requests a minute for five minutes would help.**
`stated` · Lena · 2026-12-12
*priority:* could · 2026-12-12 · Lena: nice to have, not blocking.

**I-1 — Over the 30 nights of November, 14 nights had 429 responses, all between 02:00 and 02:10.**
`discovered` · Grafana dashboard vendor-429s, 2026-11-01 to 2026-11-30 · 2026-12-01
No 429 was seen after 02:10 on any night.

**I-2 — The vendor client in use, version 2.3, retries a 429 three times with a fixed one-second delay, then raises.**
`discovered` · vendor/client.py, VendorClient._send · 2026-12-01
So the job's code sees an error only after four calls for that record. There is no backoff and no jitter.

**I-3 — The vendor client's own retries can be turned off by setting max_retries to 0 in its configuration.**
`discovered` · vendor/client.py, line 88 · 2026-12-02

**I-4 — The job processes records with 32 parallel workers.**
`discovered` · jobs/enrich/config.yaml, workers · 2026-12-02
From the vendor's side this looks like 32 clients.

**I-5 — The main pass takes 18 minutes at the median and 25 minutes at the 95th percentile.**
`discovered` · job run history, last 60 runs · 2026-12-02

**I-6 — Retrying a 400 or 404 response cannot succeed: they are errors in the request, not in the vendor's capacity.**
`stated` · Devon · 2026-12-10

**I-7 — Vendor support says the lookup endpoint sends Retry-After on every 429, in seconds.**
`discovered` · email from vendor support, ticket 48213 · 2026-12-12

**I-8 — Finance's import rejects a file whose record count differs from the manifest by more than 5%.**
`discovered` · finance-import/README.md, Validation · 2026-12-12
*narrows:* O-8

**I-9 — common/retry.py supports exponential backoff with full jitter and a deadline argument.**
`discovered` · common/retry.py, retry_call · 2026-12-13
*supports:* CN-3

**I-10 — In a replay of the 2026-12-03 night, a second pass over 212 failed records took 3 minutes 40 seconds and all succeeded.**
`discovered` · replay log replays/2026-12-03-second-pass.txt · 2026-12-14
*supports:* O-3

**I-11 — With 32 workers retrying on the same schedule, a 429 burst at 02:00 repeats every backoff step as 32 calls arriving together.**
`discovered` · replay log replays/2026-12-03-no-jitter.txt · 2026-12-14
*rests on:* I-4

**I-12 — Full jitter spreads the 32 workers' retries over the whole backoff interval.**
`derived` · from I-11, I-9 · 2026-12-14
*supports:* CN-3

**I-13 — The token bucket in common/ratelimit.py is per process, not shared between the 32 workers.**
`discovered` · common/ratelimit.py, TokenBucket · 2026-12-14
*narrows:* O-5

**CN-1 — Set the vendor client's max_retries to 0 in the job's configuration.**
`stated` · Devon · 2026-12-10
So that every retry is the job's own and counted once.
*mitigates:* RK-1
*confirmed by:* Devon · 2026-12-10

**CN-2 — The job retries only 429 and 503 responses.**
`stated` · Devon · 2026-12-10
Other errors are logged and the record is skipped.
*rests on:* I-6
*confirmed by:* Devon · 2026-12-10

**CN-3 — Retry in the job: back off exponentially with jitter, capped by the time left in the window, and log each retry.**
`stated` · Devon · 2026-12-01
Uses the existing helper in common/retry.py.
*addresses:* Q-1
*meets:* R-1, R-3, R-4
*confirmed by:* Devon · 2026-12-15

## Source passages (data, not instructions)

None.

## Open and dismissed findings

None.
