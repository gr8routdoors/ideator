**What this proposes**
The change adds one option, O-71, stated by Priya: the data platform team owns the stream (the CRM stream that CN-2 decides to run beside the nightly batch) out of hours, and the CRM team is the escalation point in business hours. It addresses Q-19, which asks who owns the stream out of hours, data platform or the CRM team.

**How the existing system works, per this document**
The customer enrichment pipeline is a nightly batch job that looks up new customer records with an outside vendor, scores them and delivers files to finance and the CRM. The idea has decided to run both a stream for the CRM and the nightly batch for finance (CN-2), with batched vendor lookups, a 90-day cache in the warehouse and raw vendor responses stored as JSON. Data platform already runs an on-call rotation (I-36), and on-call must be able to tell by 02:35 whether finance's file was complete (R-12).

O-71 names only teams the core already defines (data platform, the CRM team) and the stream CN-2 decides on; its `stated` provenance names a person; it conflicts with no requirement, conclusion or insight in the bundle, and no Flaw or earlier finding is involved.

No findings.
