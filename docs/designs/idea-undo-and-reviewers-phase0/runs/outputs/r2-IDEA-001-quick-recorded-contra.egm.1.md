**What this proposes**
The change adds one new insight, I-14: the vendor client now in use (vendor/client.py at commit 7f3a2c1, after a 2026-12-14 upgrade) retries 429 responses with exponential backoff starting at 500 milliseconds. Its provenance is `discovered` and names a file and a commit precisely enough to look again.

**How the existing system works, per this document**
A nightly enrichment job calls a vendor lookup API with 32 parallel workers inside a 30-minute window (R-1), under a 600-requests-a-minute contract cap (R-2). Earlier, I-2 recorded the client (version 2.3) as retrying a 429 three times with a fixed one-second delay. The confirmed conclusions turn the client's own retries off (CN-1), retry only 429 and 503 (CN-2), and retry in the job with jittered exponential backoff from common/retry.py (CN-3).

**Review**
I-14 and I-2 cannot both hold, but FL-1 (contradiction, targets I-14 and I-2) already records this, so it is not a finding. I-14 does not conflict with any other entry in the core: CN-1 turns the client's retries off whatever their schedule, and I-3, I-7, I-11 and CN-3 are compatible with it. Its `discovered` provenance names a file and a commit that a reader can check, and its terms are all defined in the bundle.

No findings.
