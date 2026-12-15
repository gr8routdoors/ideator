"""Reports that build the 300-line idea (IDEA-001) through the release 1 writer.

QUICK_BASE is the idea the quick bundles are built from. PLANT is the last
report, which plants the full check's problems; the full bundle is built after it.
"""

TITLE = "Retry policy for batch jobs"
PROBLEM = (
    "The nightly enrichment job calls the vendor's lookup API for every new customer record, "
    "and some nights the vendor answers with 429 (too many requests) until the vendor client gives up "
    "and the job fails. Finance then has no enriched file in the morning. Nobody has decided which layer "
    "should retry these calls, or how, within the job's 30-minute window."
)

REPORTS = [
    (True, """**R-new1 — The nightly run must finish within its 30-minute window, 02:00 to 02:30.**
`stated` · Priya · 2026-12-01
Finance's import picks up the enriched file at 02:30; this is in the agreement with finance, and a late file delays their morning close.

**R-new2 — The job must never send more than 600 requests a minute to the vendor, retries included.**
`stated` · Marco · 2026-12-01
The cap is in the vendor contract and is account-wide. Going over it lets the vendor throttle the whole account for an hour.

**R-new3 — Each retry should appear in the job log with the record ID, attempt number, status code and wait.**
`stated` · Lena · 2026-12-01
*priority:* should · 2026-12-01 · Lena: useful when paged, not blocking.

**R-new4 — The fix should not add a new retry library.**
`stated` · Sam · 2026-12-01
The codebase already has three retry helpers, including common/retry.py.
*priority:* should · 2026-12-01 · Sam: a preference, not a hill to die on.

**A-new1 — 429 responses are transient: they stop within minutes if the job waits.**
`assumed` · - · 2026-12-01
No night so far has shown otherwise, but the job has never waited, because it fails first.

**A-new2 — The vendor client does not know the job's deadline.**
`assumed` · - · 2026-12-01
It is a generic client; nobody has looked for a deadline setting.

**Q-new1 — Which layer should retry 429 responses: the vendor client or the job?**
`stated` · Devon · 2026-12-01

**Q-new2 — Does the vendor send a Retry-After header on every 429 response?**
`stated` · Marco · 2026-12-01
Marco has asked vendor support.

**Q-new3 — When the window runs out with records still failing, should the job deliver a partial file or fail and page someone?**
`stated` · Lena · 2026-12-01
Partly a question for finance: a partial file may be worse for them than a late one.

**Q-new4 — Does jitter between retries matter for one job running 32 workers?**
`stated` · Sam · 2026-12-01

**I-new1 — Over the 30 nights of November, 14 nights had 429 responses, all between 02:00 and 02:10.**
`discovered` · Grafana dashboard vendor-429s, 2026-11-01 to 2026-11-30 · 2026-12-01
No 429 was seen after 02:10 on any night.

**I-new2 — The vendor client in use, version 2.3, retries a 429 three times with a fixed one-second delay, then raises.**
`discovered` · vendor/client.py, VendorClient._send · 2026-12-01
So the job's code sees an error only after four calls for that record. There is no backoff and no jitter.

**I-new3 — The vendor client's own retries can be turned off by setting max_retries to 0 in its configuration.**
`discovered` · vendor/client.py, line 88 · 2026-12-02

**I-new4 — The job processes records with 32 parallel workers.**
`discovered` · jobs/enrich/config.yaml, workers · 2026-12-02
From the vendor's side this looks like 32 clients.

**I-new5 — The main pass takes 18 minutes at the median and 25 minutes at the 95th percentile.**
`discovered` · job run history, last 60 runs · 2026-12-02

**O-new1 — Raise the vendor client's max_retries from 3 to 10.**
`stated` · Devon · 2026-12-01
The least code. With the fixed one-second delay, a burst of 1,000 failing records would make 10,000 calls in ten seconds.
*addresses:* Q-new1
*fails:* R-new2

**O-new2 — Retry in the job: back off exponentially with jitter, capped by the time left in the window, and log each retry.**
`stated` · Devon · 2026-12-01
Uses the existing helper in common/retry.py.
*addresses:* Q-new1
*meets:* R-new1, R-new3, R-new4

**O-new3 — Collect failed records and retry them in a second pass at the end of the run.**
`stated` · Marco · 2026-12-01
By the end of the main pass the 429s have usually stopped (I-new1). Not tested.
*addresses:* Q-new1
*meets:* R-new4

**RK-new1 — Job retries on top of the client's own retries could exceed 600 requests a minute and get the account throttled.**
`derived` · from I-new2, R-new2 · 2026-12-01
Each job retry is four calls while the client still retries three times itself.
*threatens:* O-new2

**RK-new2 — The second pass may leave too little of the window when the main pass is slow.**
`derived` · from I-new5, R-new1 · 2026-12-02
At the 95th percentile the main pass leaves five minutes.
*threatens:* O-new3
"""),
    (True, """**move O-2 → CN** · promoted · Chosen at the 2026-12-10 sync: retry in the job, with the client's own retries off.
**confirm O-2** · Devon
**answer Q-1 by O-2**

**O-new1 — Start the job at 03:00 instead of 02:00, after the 429s stop.**
`stated` · Marco · 2026-12-03
*addresses:* Q-1

**CN-new1 — Set the vendor client's max_retries to 0 in the job's configuration.**
`stated` · Devon · 2026-12-10
So that every retry is the job's own and counted once.
*mitigates:* RK-1
*confirmed by:* Devon · 2026-12-10

**Q-new1 — How does the job stay under 600 requests a minute, first attempts and retries together?**
`stated` · Sam · 2026-12-10
Backoff alone does not guarantee a cap.

**O-new2 — Put a token bucket of 550 requests a minute in front of every vendor call, first attempts and retries.**
`stated` · Devon · 2026-12-10
550 leaves headroom under the contract's 600.
*addresses:* Q-new1
*meets:* R-2

**O-new3 — Lower the number of workers from 32 to 8 so bursts are smaller.**
`stated` · Sam · 2026-12-10
*addresses:* Q-new1
*fails:* R-1

**I-new1 — Retrying a 400 or 404 response cannot succeed: they are errors in the request, not in the vendor's capacity.**
`stated` · Devon · 2026-12-10

**CN-new2 — The job retries only 429 and 503 responses.**
`stated` · Devon · 2026-12-10
Other errors are logged and the record is skipped.
*rests on:* I-new1
*confirmed by:* Devon · 2026-12-10

**RK-new1 — The vendor plans per-endpoint rate limits in 2027, which may lower the lookup endpoint's limit below 600 a minute.**
`stated` · Marco · 2026-12-10
Announced in the vendor's newsletter, with no date.
*threatens:* R-2, O-new2
"""),
    (True, """**move O-4 → D** · killed · Finance picks up the file at 02:30 (R-1), so the run cannot start at 03:00.

**I-new1 — Vendor support says the lookup endpoint sends Retry-After on every 429, in seconds.**
`discovered` · email from vendor support, ticket 48213 · 2026-12-12
**answer Q-2 by I-new1**

**O-new1 — Wait for the Retry-After value when it is shorter than the time left in the window; otherwise stop and report.**
`derived` · from I-new1, R-1 · 2026-12-12
*addresses:* IDEA-001
*meets:* R-1

**O-new2 — Deliver a partial file at 02:30 and add the failed records to the next night's run.**
`stated` · Priya · 2026-12-12
*addresses:* Q-3

**O-new3 — Fail the job at 02:30 and page the on-call engineer, delivering nothing.**
`stated` · Priya · 2026-12-12
*addresses:* Q-3

**I-new2 — Finance's import rejects a file whose record count differs from the manifest by more than 5%.**
`discovered` · finance-import/README.md, Validation · 2026-12-12
*narrows:* O-new2

**RK-new1 — A partial file under the 5% threshold would be imported silently, and finance would not know records are missing.**
`derived` · from I-new2, O-new2 · 2026-12-12
*threatens:* O-new2

**R-new1 — An alert when the job sustains more than 500 requests a minute for five minutes would help.**
`stated` · Lena · 2026-12-12
*priority:* could · 2026-12-12 · Lena: nice to have, not blocking.

**Q-new1 — Should the rate limit be a configuration value rather than a constant in code?**
`stated` · Lena · 2026-12-12

**I-new3 — common/retry.py supports exponential backoff with full jitter and a deadline argument.**
`discovered` · common/retry.py, retry_call · 2026-12-13
*supports:* CN-3

**A-new1 — The vendor's 503 responses clear within the job's remaining window often enough to be worth retrying.**
`assumed` · - · 2026-12-13
*rests on:* CN-2
"""),
    (True, """**I-new1 — In a replay of the 2026-12-03 night, a second pass over 212 failed records took 3 minutes 40 seconds and all succeeded.**
`discovered` · replay log replays/2026-12-03-second-pass.txt · 2026-12-14
*supports:* O-3

**RK-new1 — The vendor may answer 429 for longer than 10 minutes on some night, which the November data did not show.**
`derived` · from A-1, I-1 · 2026-12-14
*threatens:* CN-3, O-3

**O-new1 — Make the rate limit and the backoff cap configuration values in jobs/enrich/config.yaml.**
`stated` · Lena · 2026-12-14
*addresses:* Q-6

**Q-new1 — Should the job keep the second pass as well as retrying in the job?**
`stated` · Marco · 2026-12-14
Marco proposed both: retry in the job for the first ten minutes, then a second pass for what is left.

**O-new2 — Retry in the job, then run a second pass over records still failing after 02:20.**
`stated` · Marco · 2026-12-14
*addresses:* Q-new1
*meets:* R-1, R-4
"""),
    (True, """**I-new1 — With 32 workers retrying on the same schedule, a 429 burst at 02:00 repeats every backoff step as 32 calls arriving together.**
`discovered` · replay log replays/2026-12-03-no-jitter.txt · 2026-12-14
*rests on:* I-4
**answer Q-4 by I-new1**

**I-new2 — Full jitter spreads the 32 workers' retries over the whole backoff interval.**
`derived` · from I-new1, I-9 · 2026-12-14
*supports:* CN-3

**O-new1 — Emit one structured log line per retry: record ID, attempt, status code and wait in milliseconds.**
`stated` · Lena · 2026-12-14
*addresses:* IDEA-001
*meets:* R-3

**O-new2 — Count retries per run in a metric, and log only the final failure of each record.**
`stated` · Sam · 2026-12-14
Less log volume on a bad night.
*addresses:* IDEA-001
*fails:* R-3

**A-new1 — Finance would rather receive a late complete file than an on-time partial one.**
`assumed` · - · 2026-12-14
Priya is asking finance; until then this is a guess.
*narrows:* Q-3

**RK-new1 — Log lines for every retry could exceed the log pipeline's 5 MB per job per night quota on a bad night.**
`derived` · from O-new1, I-1 · 2026-12-14
*threatens:* O-new1

**O-new3 — Sample retry log lines after the first 1,000 in a run, keeping all final failures.**
`stated` · Lena · 2026-12-14
*mitigates:* RK-new1
*addresses:* IDEA-001

**Q-new1 — Who is paged when the job fails at 02:30: data platform on-call or SRE?**
`stated` · Lena · 2026-12-14

**I-new3 — The token bucket in common/ratelimit.py is per process, not shared between the 32 workers.**
`discovered` · common/ratelimit.py, TokenBucket · 2026-12-14
*narrows:* O-5

**O-new4 — Give each of the 32 workers a bucket of 17 requests a minute, 544 in total.**
`derived` · from I-new3, O-5 · 2026-12-14
*addresses:* Q-5
*meets:* R-2
"""),
]

# The report that plants the full check's problems. Not in the quick bundles' base.
PLANT = (False, """**I-new1 — The job processes records one at a time in a single worker.**
`discovered` · docs/enrich-job.md, Overview · 2026-12-15
Each record is looked up, then written, before the next is read.

**CN-new1 — The second pass fits in the window on every night.**
`discovered` · job run history, last 60 runs · 2026-12-15
""")
