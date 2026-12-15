---
id: "IDEA-001"
title: "Retrying vendor 429s in the nightly enrichment job"
status: "active"
opened: "2026-12-15"
updated: "2026-12-15"
last_progress: "2026-12-15"
update_count: 4
reports_since_progress: 4
movements: 0
resolves_into: []
budget_lines: 1000
---

# IDEA-001 — Retrying vendor 429s in the nightly enrichment job

Reading this file makes you current. If you cannot answer 'what is the next open question?' from this file alone, the file has failed.

## Problem

The nightly enrichment job calls the vendor's lookup API for every new customer record. Some nights it gets 429 (too many requests) responses and dies when the vendor client gives up, so finance does not get its enriched data in the morning. Which layer should retry, and how?

## Requirements

**R-1 — The nightly run must finish inside its thirty-minute window, 02:00 to 02:30.**
`stated` · Priya (docs/meetings/2026-12-10-retries.md 00:01:42 and 00:02:13) · 2026-12-15
Finance's import picks up the file at 02:30; that is in the agreement with finance. If the job is late, finance's whole morning close slips. "Thirty minutes, no exceptions."

**R-2 — The job must not send more than 600 requests a minute to the vendor, retries included.**
`stated` · Priya (docs/meetings/2026-12-10-retries.md 00:14:20) · 2026-12-15
It is the contract.

## Assumptions

**A-1 — The 429s are transient: if the job waits, they go away.**
`imported` · docs/meetings/2026-12-10-retries.md, 00:04:31 to 00:04:52 · 2026-12-15
Priya's working assumption. The dashboard data fits it, but no night has shown it, because the job has never waited: it dies first (Devon).
*rests on:* I-2

**A-2 — The vendor client does not know the job's deadline, so it cannot stop retrying when the window is about to close.**
`imported` · docs/meetings/2026-12-10-retries.md, 00:05:31 to 00:05:52 · 2026-12-15
Nobody has checked: Devon would be surprised otherwise; Sam saw nothing like it but was not looking for it.

## Open questions

**Q-1 — Which layer should retry the vendor's 429 responses, and how?**
`stated` · Priya (docs/meetings/2026-12-10-retries.md 00:01:21) · 2026-12-15

**Q-2 — Does the second pass work, and fit in the window, on a replay of the bad night of 2026-12-03?**
`stated` · Devon and Priya (docs/meetings/2026-12-10-retries.md 00:11:36 and 00:11:44) · 2026-12-15
Marco is running the replay; results are due at the following week's meeting.
*rests on:* O-3, I-6

**Q-3 — Does the vendor send a Retry-After header on every 429?**
`stated` · Marco (docs/meetings/2026-12-10-retries.md 00:06:00 to 00:06:15 and 00:12:52) · 2026-12-15
Sam has seen it on some responses. If it is there, honour it. Marco owns this and is emailing vendor support.

**Q-4 — When the window runs out with records still failing, should the job send finance a partial file and pick them up the next night, or fail and page someone?**
`stated` · Lena (docs/meetings/2026-12-10-retries.md 00:11:53) · 2026-12-15
Partly a product question for finance: a partial file might be worse for them than a late one (Devon). Priya is asking the finance team.

**Q-5 — Does jitter matter when a single job instance runs thirty-two parallel workers?**
`stated` · Sam (docs/meetings/2026-12-10-retries.md 00:12:22 to 00:12:38) · 2026-12-15
*rests on:* I-5

### Resolved

*(none yet)*

## Options

**O-1 — Raise the vendor client's max retries from three to about ten.**
`stated` · Devon (docs/meetings/2026-12-10-retries.md 00:06:59 and 00:07:24) · 2026-12-15
The least code. The old client's fixed delay cannot be configured to back off.
*addresses:* Q-1
*rests on:* I-3
*fails:* R-2

**O-2 — Retry at the job level: catch the client's error, wait with exponential backoff and jitter, retry the record, and cap the wait by the time left in the window, stopping and reporting when too little is left.**
`stated` · Devon (docs/meetings/2026-12-10-retries.md 00:07:37 and 00:10:34) · 2026-12-15
Each retry is logged. The client's own retries are turned off.
*addresses:* Q-1
*rests on:* A-1, A-2
*meets:* R-1

**O-3 — Do not retry inline: collect the records that failed and make a second pass over them at the end of the run, after the 429s have cleared.**
`stated` · Marco (docs/meetings/2026-12-10-retries.md 00:08:12 and 00:08:53) · 2026-12-15
Not tested; an idea from the whiteboard.
*addresses:* Q-1
*rests on:* I-2, A-1, I-6

**O-4 — Combine both: job-level retries during the run, then a second pass at the end for whatever is left.**
`stated` · Marco (docs/meetings/2026-12-10-retries.md 00:11:19) · 2026-12-15
*addresses:* Q-1
*rests on:* O-2, O-3

**O-5 — Set the vendor client's max_retries to zero, so that only the job retries.**
`stated` · Devon and Lena (docs/meetings/2026-12-10-retries.md 00:09:22 and 00:09:31) · 2026-12-15
*addresses:* IDEA-001
*rests on:* I-4
*mitigates:* RK-1

**O-6 — Put a token-bucket rate limiter at 600 a minute in the job, in front of every vendor call, first tries and retries.**
`stated` · Devon (docs/meetings/2026-12-10-retries.md 00:14:49) · 2026-12-15
*addresses:* IDEA-001
*rests on:* I-7
*meets:* R-2
*mitigates:* RK-1

**O-7 — Make the vendor rate limit a config value, not a constant.**
`stated` · Lena (docs/meetings/2026-12-10-retries.md 00:15:54 to 00:16:00) · 2026-12-15
*addresses:* IDEA-001
*mitigates:* RK-3

## Insights

**I-1 — Going over 600 requests a minute can get the whole vendor account throttled for an hour; the cap is account-wide, but only this job calls the vendor at 02:00.**
`stated` · Marco (docs/meetings/2026-12-10-retries.md 00:02:18 and 00:02:45) · 2026-12-15
*supports:* R-2

**I-2 — Over the last thirty nights, fourteen had 429 responses, all between 02:00 and 02:10.**
`stated` · Lena (docs/meetings/2026-12-10-retries.md 00:03:50 and 00:04:22) · 2026-12-15
From Lena's dashboards. Why the 429s happen is not known.

**I-3 — The 2019 vendor client retries a 429 three times with a fixed one-second delay, no backoff and no jitter, then raises.**
`stated` · Sam (docs/meetings/2026-12-10-retries.md 00:04:59 to 00:05:24) · 2026-12-15
So by the time our code sees the error, it has made four calls for that record. Sam did not check whether newer versions of the client changed this.

**I-4 — The vendor client's max_retries can be set to zero in its config.**
`stated` · Sam (docs/meetings/2026-12-10-retries.md 00:09:26) · 2026-12-15

**I-5 — The job runs records in parallel on thirty-two workers, so from the vendor's point of view it is many clients.**
`stated` · Devon (docs/meetings/2026-12-10-retries.md 00:12:31) · 2026-12-15

**I-6 — The main pass usually takes about eighteen minutes, leaving about ten for a second pass; on nights it takes twenty-five, that is tight.**
`stated` · Marco (docs/meetings/2026-12-10-retries.md 00:08:34 to 00:08:45) · 2026-12-15

**I-7 — Backoff alone does not guarantee a cap on the request rate.**
`stated` · Sam (docs/meetings/2026-12-10-retries.md 00:14:43) · 2026-12-15

**I-8 — Only 429 and 503 responses are worth retrying; a 400 is our bug and retrying will not fix it.**
`stated` · Devon (docs/meetings/2026-12-10-retries.md 00:14:08 and 00:14:18) · 2026-12-15
Raised by Sam (00:13:57). Longer vendor 503s are handled by the window cap: retrying stops when time runs out.

**I-9 — The vendor plans to move to per-endpoint rate limits instead of per-account ones "later in 2027", with no date.**
`stated` · Marco (docs/meetings/2026-12-10-retries.md 00:15:29 to 00:15:42) · 2026-12-15
From the vendor's last newsletter.

**I-10 — Lena would like every retry to show up in the job log, as a nice-to-have rather than a must.**
`stated` · Lena (docs/meetings/2026-12-10-retries.md 00:03:02 to 00:03:42) · 2026-12-15
For example "retried record X three times, gave up" instead of just a stack trace.

**I-11 — Lena wants each retry log line to carry four structured fields: record ID, attempt number, status code and wait.**
`stated` · Lena (docs/meetings/2026-12-10-retries.md 00:15:16 to 00:15:23) · 2026-12-15
Sam proposed the fields.
*narrows:* I-10

**I-12 — Sam would rather not pull in a new retry library, since the codebase already has three retry helpers, but it is a preference.**
`stated` · Sam (docs/meetings/2026-12-10-retries.md 00:03:31) · 2026-12-15

**I-13 — Lena would like a warning when the job sustains more than 500 requests a minute for five minutes, as a nice-to-have, not blocking.**
`stated` · Lena (docs/meetings/2026-12-10-retries.md 00:15:04 to 00:15:13) · 2026-12-15

**I-14 — With a fixed one-second delay and ten retries, a thousand records hitting a 429 at once make ten thousand calls in ten seconds.**
`stated` · Sam (docs/meetings/2026-12-10-retries.md 00:07:10) · 2026-12-15
Marco: that would blow through 600 a minute instantly (00:07:20).
*rests on:* I-3
*narrows:* O-1

**I-15 — Job-level retries can be built with the existing helper in common/retry.py, without a new library.**
`stated` · Sam (docs/meetings/2026-12-10-retries.md 00:08:04) · 2026-12-15
*supports:* O-2

**I-16 — The meeting decided to retry at the job level, not in the vendor client: client retries to zero, backoff with jitter capped by the time left in the window.**
`stated` · Priya (docs/meetings/2026-12-10-retries.md 00:11:01) · 2026-12-15
Devon, Sam, Lena (on condition the client's retries are off) and Marco agreed (00:10:34 to 00:10:55).
*supports:* O-2

**I-17 — Adding the second pass is leaned towards in principle but not decided, because nobody has tested it.**
`stated` · Priya (docs/meetings/2026-12-10-retries.md 00:11:27 and 00:11:44) · 2026-12-15
*supports:* O-4

## Conclusions

*(none yet)*

## Risks

**RK-1 — Job-level retries stacked on the client's own three retries make each job retry four calls, which could trip the 600-a-minute cap and get the whole account throttled for an hour.**
`stated` · Lena (docs/meetings/2026-12-10-retries.md 00:09:02 and 00:09:31) · 2026-12-15
Worse than the job failing. Lena wants it kept as a risk until the client's retries are known to be off.
*rests on:* I-3, I-1
*threatens:* O-2, O-4, R-2

**RK-2 — If the vendor is still throttling at the end of the run, the second pass uses up the window and the job fails later than it would have, with less information.**
`stated` · Devon (docs/meetings/2026-12-10-retries.md 00:09:40) · 2026-12-15
*threatens:* O-3, O-4

**RK-3 — The vendor's move to per-endpoint limits could change the 600-a-minute cap the design is built for, up or down.**
`stated` · Priya (docs/meetings/2026-12-10-retries.md 00:15:45 to 00:15:54) · 2026-12-15
*rests on:* I-9
*threatens:* R-2

## Discarded

*(none yet)*

## Resolution

*(none yet)*

## History

*(none yet)*
