**What this proposes**
The change adds one option, O-16, stated by Priya: when the nightly enrichment job fails at 02:30, page the data platform on-call and copy SRE, because data platform owns the job and SRE owns the vendor's network path. It addresses Q-8, Lena's open question of who is paged on such a failure.

**How the existing system works, per this document**
A nightly enrichment job (02:00 to 02:30, 32 workers) calls a vendor lookup API; some nights the vendor returns 429s, the vendor client (v2.3, three fixed one-second retries) gives up, and finance gets no enriched file at 02:30. Confirmed conclusions turn off the vendor client's retries, retry only 429 and 503 in the job, and retry in the job with exponential backoff and jitter via common/retry.py, capped by the window and logged.

O-16 is backed by its stated provenance (Priya), uses terms that are either general (on-call, SRE) or already named in Q-8 (data platform on-call), refers only to things in the idea (the job, the 02:30 window end of R-1, the vendor), and conflicts with no requirement, conclusion or insight in the bundle.

No findings.
