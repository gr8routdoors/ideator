**What this proposes**
The change adds one option, O-16, stated by Sam: wrap the vendor client in a subclass that catches the client's own retries, on the grounds that those built-in retries cannot be switched off.

**How the existing system works, per this document**
The nightly enrichment job calls the vendor lookup API with 32 parallel workers and must finish between 02:00 and 02:30. The vendor client (version 2.3) retries a 429 three times with a fixed one-second delay, then raises. I-3 records, from vendor/client.py line 88, that setting max_retries to 0 turns those retries off. CN-1, which Devon confirmed, sets max_retries to 0 in the job's configuration, and CN-3 has the job do its own jittered backoff with common/retry.py.

O-16 | contradicts I-3: I-3 (discovered, vendor/client.py line 88) says the vendor client's own retries can be turned off by setting max_retries to 0, while O-16 says they cannot be switched off; no Flaw records this. O-16's premise also undercuts CN-1, which sets max_retries to 0 | invalidate I-3, or change O-16
