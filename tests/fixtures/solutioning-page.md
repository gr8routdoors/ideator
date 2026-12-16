# Retry solutioning

Notes from the solutioning session on vendor rate limits for the nightly enrichment job, 2026-12-14.
Present: Priya, Devon, Marco, Sam.

## Constraints

A nightly run must finish within its 30-minute window: it starts at 02:00 and finance picks up
the file at 02:30.

## Vendor behaviour

Marco checked the vendor's changelog. Since version 3.2 the vendor client accepts a per-call
deadline, so the job can tell it how long it may keep retrying.

The vendor now sends a Retry-After header on every 429 response, with the number of seconds to
wait.

## Options

Honour Retry-After in the job, and cap the wait at the time left in the window.

Pass the time left in the window to the vendor client as its deadline, and let the client retry.

## Open points

Nobody has checked the Retry-After claim against the vendor's documentation yet.
