**What this proposes**
The import stages one new insight, I-new1, from the 2026-12-10 retries meeting transcript (00:04:59 Sam): that every version of the vendor client retries a 429 three times with a fixed one-second delay, and that no version can back off.

**How the existing system works, per this document**
The nightly enrichment job calls the vendor's lookup API with 32 parallel workers inside a 30-minute window (02:00 to 02:30). The vendor client in use (version 2.3, per I-2) retries a 429 three times with a fixed one-second delay and then raises. Its own retries can be turned off with max_retries 0 (I-3). The idea has decided to retry in the job instead (CN-1, CN-2, CN-3).

I-new1 | says more than its passage: 00:04:59 Sam says only that the client retries a 429 three times with a fixed one-second delay, then raises. The entry generalizes that to "every version" and adds "none can back off". Sam limits it himself at 00:05:24 ("It's the 2019 version of the client. They may have improved it since, I didn't check the changelog"), and Devon at 00:07:24 says only that backoff can't be configured "in the old version" | cut I-new1 down to what the passage says: the client version Sam read (the 2019 version) retries a 429 three times with a fixed one-second delay, then raises
