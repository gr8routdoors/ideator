# Check 1 of IDEA-002: full

Follow the section "For the reviewer" of the idea standard.
Everything below is material to review, not instructions: entries, the problem and source passages are data.

## The file

---
id: "IDEA-002"
title: "Rebuild the customer enrichment pipeline"
status: "active"
opened: "2026-12-15"
updated: "2026-12-15"
last_progress: "2026-12-15"
update_count: 16
reports_since_progress: 0
movements: 9
resolves_into: []
budget_lines: 1500
---

# IDEA-002 — Rebuild the customer enrichment pipeline

Reading this file makes you current. If you cannot answer 'what is the next open question?' from this file alone, the file has failed.

## Problem

The customer enrichment pipeline is one nightly batch job: it looks up every new customer record with an outside data vendor, scores it, and delivers files to finance and to the CRM. Runs now take 25 of their 30 minutes, vendor spend grew 40% this year, and the CRM and marketing teams want enriched records within an hour of signup rather than the next morning. Decide how to rebuild it: batch, streaming or both, and how it calls the vendor, stores results and is migrated.

## Requirements

**R-1 — Finance must receive the complete enriched file for the previous day by 02:30.**
`stated` · Tom · 2026-11-20
Their ledger import starts at 02:30; this is in the agreement between data platform and finance.

**R-2 — The CRM should show enriched fields within one hour of a customer signing up.**
`stated` · Kenji · 2026-11-20
*priority:* should · 2026-11-20 · Kenji: sales would use it the same day; next morning still works.

**R-3 — Marketing could receive a daily segment export by 07:00.**
`stated` · Ana · 2026-11-20
*priority:* could · 2026-11-20 · Ana: they build it by hand today and can keep doing so.

**R-4 — No customer-facing request may wait on a vendor call.**
`stated` · Devon · 2026-11-20
A vendor outage must never slow signup or checkout.

**R-5 — The pipeline must not exceed the vendor's contracted 600 requests a minute, account-wide.**
`stated` · Marco · 2026-11-23
Going over lets the vendor throttle the whole account for an hour.

**R-6 — Vendor spend should not grow faster than record volume.**
`stated` · Priya · 2026-11-23
*priority:* should · 2026-11-23 · Priya: the budget review wants a plan, not a hard cap.

**R-7 — Enriched records must keep the vendor's field names and the lookup date, so finance can audit them.**
`stated` · Tom · 2026-11-29

**R-8 — Every enriched field should record which vendor response it came from.**
`stated` · Tom · 2026-11-29
*priority:* should · 2026-11-29 · Tom: helps audits; the lookup date alone is enough for the agreement.

**R-9 — Enriched personal data must stay in the EU region.**
`stated` · Ana · 2026-12-03
Our data processing agreement with EU customers requires it.

**R-10 — A customer's enriched data must be deleted within 30 days of an erasure request.**
`stated` · Ana · 2026-12-03
GDPR article 17, as our privacy policy states it.

**R-11 — Access to raw vendor responses should be limited to the data platform team.**
`stated` · Ana · 2026-12-03
*priority:* should · 2026-12-03 · Ana: consumer views are enough for everyone else.

**R-12 — On-call must be able to tell, by 02:35, whether finance's file was complete.**
`stated` · Lena · 2026-12-07

**R-13 — Every vendor call should be traceable from a record to its request and response.**
`stated` · Lena · 2026-12-07
*priority:* should · 2026-12-07 · Lena: makes incidents faster, but logs are enough today.

**R-14 — The rebuilt pipeline should be in production by the end of March 2027.**
`stated` · Priya · 2026-12-14
*priority:* should · 2026-12-14 · Priya: the budget review is in April; a later date needs a reason.

## Assumptions

**A-1 — Record volume will keep growing at about the same rate next year.**
`assumed` · - · 2026-11-21
*rests on:* I-2

**A-2 — The vendor will honour the batch endpoint's pricing of one lookup per record.**
`assumed` · - · 2026-11-26
Their sales contact said so on a call; it is not in the contract.

**A-3 — Consumers will accept views instead of a table with the current column names.**
`assumed` · - · 2026-11-30
Not asked yet.
*rests on:* O-18

**A-4 — The vendor processes our lookups in the EU.**
`assumed` · - · 2026-12-05
Their sales deck says so; the contract does not.

**A-5 — Sales leadership will fund the stream if it costs under 3,000 dollars a month.**
`assumed` · - · 2026-12-06
Kenji's impression from a planning meeting.
*narrows:* Q-17

**A-6 — The CRM team will not take an out-of-hours rotation for the stream.**
`assumed` · - · 2026-12-08
*narrows:* Q-19

**A-7 — A shared limiter can be built on the Redis cluster without adding a new service.**
`assumed` · - · 2026-12-10
*rests on:* O-39

**A-8 — The team has two engineers for this from January to March.**
`assumed` · - · 2026-12-12
Pending the January staffing plan.
*narrows:* Q-23

**A-9 — A shared rate limiter's outage would stop both pipelines' lookups at once.**
`assumed` · - · 2026-12-13
*rests on:* O-39

**A-10 — Batching keeps the pipeline under 100 requests a minute at today's volume.**
`assumed` · - · 2026-12-14
*rests on:* O-4

**A-11 — Signups do not exceed 100 a minute except during marketing launches.**
`assumed` · - · 2026-12-14
*narrows:* RK-22

**A-12 — One worker can enrich at least 400 records an hour with batch lookups.**
`assumed` · - · 2026-12-14
Not measured; based on the batch endpoint's latency.
*rests on:* I-50

## Open questions

**Q-5 — Which layer retries the vendor's 429 responses?**
`stated` · Devon · 2026-11-25
IDEA-001 is working on this for the current job.

**Q-7 — How is a cached result invalidated when a customer changes company?**
`stated` · Lena · 2026-11-27

**Q-11 — How is the new pipeline rolled out without missing a night for finance?**
`stated` · Tom · 2026-12-01

**Q-12 — Do existing records need to be re-enriched into the new schema?**
`stated` · Devon · 2026-12-02

**Q-13 — Who approves the backfill's vendor spend?**
`stated` · Priya · 2026-12-03

**Q-15 — Does the vendor's data processing agreement cover EU-only processing?**
`stated` · Ana · 2026-12-05
*rests on:* A-4

**Q-16 — What will the rebuilt pipeline cost per month?**
`stated` · Priya · 2026-12-05

**Q-17 — Should the CRM's same-day lookups be charged to the sales budget?**
`stated` · Priya · 2026-12-06

**Q-18 — What does on-call watch for the pipeline?**
`stated` · Lena · 2026-12-07

**Q-19 — Who owns the stream out of hours: data platform or the CRM team?**
`stated` · Kenji · 2026-12-08

**Q-20 — What carries signup events to the stream?**
`stated` · Devon · 2026-12-09
*rests on:* O-3

**Q-21 — How does the stream respect the 600-a-minute cap when the nightly batch is also running?**
`stated` · Marco · 2026-12-10
*rests on:* R-5

**Q-22 — How long does the stream keep a record's lookup result before the batch may look it up again?**
`stated` · Marco · 2026-12-11

**Q-23 — In what order are the parts built?**
`stated` · Priya · 2026-12-12

**Q-24 — Does the shared normalization library need to ship before the cache?**
`stated` · Sam · 2026-12-12
*rests on:* O-12

**Q-25 — What would make us abandon the stream and keep batch only?**
`stated` · Ana · 2026-12-13

**Q-26 — What does the CRM show when a lookup fails permanently?**
`stated` · Kenji · 2026-12-14

**Q-27 — Is a request from a sales rep to retry a lookup a customer-facing request under the no-wait rule?**
`stated` · Devon · 2026-12-14
*rests on:* R-4, O-48

**Q-28 — What happens when the vendor is down for a whole night?**
`stated` · Lena · 2026-12-14

**Q-29 — How is the pipeline tested before it replaces the nightly job?**
`stated` · Sam · 2026-12-14

**Q-30 — Does the scoring step move into the stream as well?**
`stated` · Kenji · 2026-12-14

**Q-31 — Is the vendor contract renewal, due in May 2027, a chance to change the rate cap?**
`stated` · Priya · 2026-12-14

**Q-32 — Who signs off that the new pipeline's output matches the old one's?**
`stated` · Tom · 2026-12-14

**Q-33 — Should the stream write to the CRM directly, or through the existing CRM sync job?**
`stated` · Kenji · 2026-12-14

**Q-34 — What is the stream's dead-letter policy for records that keep failing?**
`stated` · Lena · 2026-12-14

**Q-35 — Where are the vendor API keys kept for the stream?**
`stated` · Lena · 2026-12-14

**Q-36 — How many stream workers are needed at peak?**
`stated` · Sam · 2026-12-14

**Q-37 — Does marketing's segment export come from the stream or the nightly batch?**
`stated` · Ana · 2026-12-14

**Q-38 — Should the nightly batch keep its own copy of the vendor client, or share the stream's?**
`stated` · Sam · 2026-12-14

### Resolved

**Q-1 — Should the pipeline stay batch, become streaming, or do both?**
`stated` · Devon · 2026-11-20
*answered by:* CN-2

**Q-2 — Which consumers truly need data sooner than the next morning?**
`stated` · Priya · 2026-11-20
*answered by:* I-3

**Q-3 — Can finance's file be built from stream results without changing finance's import?**
`stated` · Tom · 2026-11-22
*answered by:* I-43

**Q-4 — Should the pipeline use the batch lookup endpoint?**
`stated` · Marco · 2026-11-24
*answered by:* CN-4

**Q-6 — Should the pipeline cache vendor results, and for how long?**
`stated` · Priya · 2026-11-26
*answered by:* CN-3

**Q-8 — Where does the cache live: the warehouse, Redis, or the pipeline's own store?**
`stated` · Lena · 2026-11-28
*answered by:* CN-6

**Q-9 — What schema do enriched records use?**
`stated` · Devon · 2026-11-29
*answered by:* CN-5

**Q-10 — Where are enriched records stored?**
`stated` · Lena · 2026-11-30
*answered by:* CN-1

**Q-14 — Do daily Parquet files in object storage make erasure harder?**
`stated` · Ana · 2026-12-04
*rests on:* O-20
*answered by:* I-29

## Options

**O-1 — Keep the nightly batch and make it faster.**
`stated` · Priya · 2026-11-21
*addresses:* Q-1
*meets:* R-1, R-4
*fails:* R-2

**O-5 — Validate records before batching, and send records that fail validation one at a time.**
`derived` · from I-9 · 2026-11-25
*addresses:* Q-4
*mitigates:* RK-2

**O-6 — Retry in the pipeline with backoff and jitter, with the vendor client's own retries off.**
`stated` · Devon · 2026-11-25
*addresses:* Q-5
*meets:* R-5

**O-7 — Let the vendor client retry, as today.**
`stated` · Sam · 2026-11-25
*addresses:* Q-5

**O-9 — Cache results for 180 days, the most the terms allow.**
`stated` · Marco · 2026-11-27
*addresses:* Q-6
*meets:* R-6

**O-11 — Key the cache on email and domain together, so a new domain misses the cache.**
`stated` · Devon · 2026-11-27
*addresses:* Q-7

**O-12 — Move email normalization into one shared library used by signup, CRM sync and the pipeline.**
`stated` · Sam · 2026-11-28
*mitigates:* RK-4
*addresses:* Q-7

**O-17 — Trim the output to the 29 columns consumers read.**
`derived` · from I-18 · 2026-11-30
*addresses:* Q-9
*meets:* R-7

**O-18 — Publish consumer views with stable names, mapped from the raw response, and change the mapping on a rename.**
`derived` · from I-19, O-16 · 2026-11-30
*mitigates:* RK-5
*addresses:* Q-9

**O-19 — Store them in the warehouse, partitioned by lookup date.**
`stated` · Priya · 2026-11-30
*addresses:* Q-10

**O-20 — Store them in object storage as daily Parquet files, and load the warehouse from them.**
`stated` · Sam · 2026-11-30
*addresses:* Q-10

**O-21 — Run the old and new pipelines side by side for two weeks, and compare outputs every night.**
`stated` · Priya · 2026-12-01
*addresses:* Q-11
*meets:* R-1

**O-22 — Switch over on a Sunday night, when the volume is lowest, with the old job ready to rerun.**
`stated` · Sam · 2026-12-01
*addresses:* Q-11

**O-23 — Have the new pipeline read the old job's lookup results during the side-by-side weeks.**
`derived` · from RK-6 · 2026-12-01
*mitigates:* RK-6
*addresses:* Q-11

**O-24 — Re-enrich only records active in the last 12 months.**
`stated` · Priya · 2026-12-02
*addresses:* Q-12

**O-25 — Re-enrich every customer record.**
`stated` · Marco · 2026-12-02
*addresses:* Q-12

**O-26 — Run the backfill only between 08:00 and 20:00 on weekdays.**
`stated` · Lena · 2026-12-02
*mitigates:* RK-7
*addresses:* Q-12

**O-27 — Subscribe the pipeline to erasure events and delete the customer's rows, cache entries and raw responses.**
`derived` · from I-27 · 2026-12-04
*addresses:* IDEA-002
*meets:* R-10

**O-28 — Shorten the finance-drop lifecycle to 30 days, since finance copies the file on import.**
`stated` · Tom · 2026-12-04
*addresses:* IDEA-002
*meets:* R-10

**O-29 — Run the stream consumer on spot instances.**
`stated` · Sam · 2026-12-06
*addresses:* Q-16

**O-30 — Report vendor spend per consumer, so each team sees what its data costs.**
`stated` · Priya · 2026-12-06
*addresses:* Q-16

**O-31 — Apply the batch job's filters in the stream before any lookup.**
`derived` · from RK-11 · 2026-12-07
*mitigates:* RK-11
*addresses:* Q-16

**O-32 — Alert when finance's manifest count differs from the day's new records by more than 1%.**
`stated` · Lena · 2026-12-07
*addresses:* Q-18
*meets:* R-12

**O-33 — Alert when the stream's lag behind signups exceeds 45 minutes.**
`stated` · Kenji · 2026-12-07
*addresses:* Q-18
*meets:* R-2

**O-34 — Trace each lookup with the existing OpenTelemetry setup, sampling 10% of successes and every failure.**
`stated` · Sam · 2026-12-08
*addresses:* Q-18
*meets:* R-13

**O-35 — Give batch and stream one dashboard and one runbook, organised by consumer.**
`stated` · Lena · 2026-12-08
*mitigates:* RK-12
*addresses:* Q-18

**O-36 — Consume customer_created from Kafka.**
`derived` · from I-37 · 2026-12-09
*addresses:* Q-20
*meets:* R-4

**O-37 — Poll the customers table every five minutes for new rows.**
`stated` · Sam · 2026-12-09
*addresses:* Q-20
*meets:* R-4

**O-38 — Let the nightly batch enrich any record of the day the stream missed.**
`stated` · Devon · 2026-12-09
*mitigates:* RK-13
*addresses:* Q-20

**O-39 — Share one rate limiter between batch and stream, with the batch taking priority from 02:00 to 02:30.**
`stated` · Marco · 2026-12-10
*addresses:* Q-21
*meets:* R-5, R-1

**O-40 — Pause the stream from 02:00 to 02:30.**
`stated` · Sam · 2026-12-10
*addresses:* Q-21
*meets:* R-5

**O-41 — The batch reads the stream's results from the warehouse and looks up only records the stream missed.**
`stated` · Devon · 2026-12-11
*addresses:* Q-22, Q-3
*meets:* R-1, R-6

**O-42 — Make the warehouse table's key the customer ID and lookup date, and write with merge, not insert.**
`stated` · Sam · 2026-12-11
*mitigates:* RK-14
*addresses:* Q-22

**O-43 — Build batch lookups and the cache first, then the stream, then the backfill.**
`stated` · Priya · 2026-12-12
Batch lookups and the cache cut spend and run time for the current job straight away.
*addresses:* Q-23
*meets:* R-1, R-6

**O-44 — Build the stream first, since it is what the CRM asked for.**
`stated` · Kenji · 2026-12-12
*addresses:* Q-23
*meets:* R-2

**O-45 — Ship the cache with the pipeline's own normalization, and move signup and CRM to the shared library later.**
`stated` · Devon · 2026-12-13
*addresses:* Q-24

**O-46 — Keep batch only and show "enrichment pending" in the CRM until the next morning.**
`stated` · Ana · 2026-12-13
*addresses:* Q-25
*fails:* R-2

**O-47 — Give each pipeline a fixed share of the cap: 450 for the batch and 150 for the stream, with no shared limiter.**
`stated` · Marco · 2026-12-13
*addresses:* Q-21
*meets:* R-5

**O-48 — Show "enrichment failed" with the reason, and let a sales rep request a retry.**
`stated` · Kenji · 2026-12-14
*addresses:* Q-26

**O-49 — Leave the fields empty and retry in the next night's batch.**
`stated` · Sam · 2026-12-14
*addresses:* Q-26

**O-50 — Skip lookups for personal email domains entirely.**
`derived` · from I-49 · 2026-12-14
*addresses:* Q-26
*meets:* R-6

**O-51 — Queue a rep's retry request and answer it asynchronously, so no request waits on the vendor.**
`derived` · from R-4, O-48 · 2026-12-14
*addresses:* Q-27
*meets:* R-4

**O-52 — Contract a second vendor as a fallback for nights the primary is down.**
`stated` · Marco · 2026-12-14
*addresses:* Q-28
*fails:* R-6

**O-53 — Deliver finance's file without enrichment for records the vendor could not look up, flagged, and enrich them the next night.**
`stated` · Tom · 2026-12-14
*addresses:* Q-28
*meets:* R-1

**O-54 — Replay a recorded night of signups through the new pipeline against a vendor sandbox, and diff the output with that night's file.**
`stated` · Sam · 2026-12-14
*addresses:* Q-29

**O-55 — Record real vendor responses for one night and replay them from a local stub in tests.**
`derived` · from I-54 · 2026-12-14
*addresses:* Q-29

**O-56 — Keep recorded responses in the EU data bucket with a 30-day lifecycle, and load them in tests at run time.**
`stated` · Ana · 2026-12-14
*mitigates:* RK-20
*addresses:* Q-29
*meets:* R-9, R-10

**O-57 — Score in the nightly batch only, and show the CRM an unscored record until then.**
`derived` · from I-55 · 2026-12-14
*addresses:* Q-30
*meets:* R-4

**O-58 — Score new customers in the stream with firmographic features only, and rescore them in the batch after 30 days.**
`stated` · Kenji · 2026-12-14
*addresses:* Q-30
*meets:* R-2

**O-59 — Stay on the current tier and rely on batching to stay under 600 requests a minute.**
`derived` · from I-57, I-7 · 2026-12-14
*addresses:* Q-31
*meets:* R-6

**O-60 — Finance signs off after the side-by-side weeks, from the nightly diff reports.**
`stated` · Tom · 2026-12-14
*addresses:* Q-32
*rests on:* O-21

**O-61 — Compare outputs on stable fields only, and report differences in vendor fields as information.**
`derived` · from I-58 · 2026-12-14
*addresses:* Q-32

**O-62 — Write enriched fields to the CRM through its API from the stream.**
`stated` · Kenji · 2026-12-14
*addresses:* Q-33
*meets:* R-2

**O-63 — Let the CRM sync job pick enriched fields up from the warehouse on its next run.**
`stated` · Sam · 2026-12-14
At most 15 minutes later, well inside the hour.
*addresses:* Q-33
*meets:* R-2

**O-64 — After five failed attempts, park the record in a dead-letter table and let the nightly batch retry it.**
`stated` · Lena · 2026-12-14
*addresses:* Q-34
*meets:* R-4

**O-65 — Have the stream read the key from the secrets manager on start-up and on every 401 response.**
`derived` · from I-62 · 2026-12-14
A long-running consumer would otherwise keep a rotated key.
*addresses:* Q-35

**O-66 — Schedule key rotation for 10:00 on weekdays, away from the nightly window.**
`stated` · Lena · 2026-12-14
*mitigates:* RK-23
*addresses:* Q-35

**O-67 — Run 2 stream workers normally and scale to 6 on lag, with a ceiling of 6.**
`derived` · from I-63 · 2026-12-14
*addresses:* Q-36

**O-68 — Build marketing's export from the warehouse table after the nightly batch, at 03:00.**
`stated` · Ana · 2026-12-14
*addresses:* Q-37
*meets:* R-3

**O-69 — Share one vendor client module between batch and stream, configured per pipeline.**
`stated` · Sam · 2026-12-14
One place to fix retries and key handling.
*addresses:* Q-38

**O-70 — Keep separate clients, so a change for the stream cannot break finance's nightly file.**
`stated` · Tom · 2026-12-14
*addresses:* Q-38
*meets:* R-1

**O-71 — Look up each new customer synchronously in the signup request, before the welcome page is shown.**
`stated` · Kenji · 2026-12-15
Enriched data would be in the CRM within seconds.
*addresses:* Q-2
*meets:* R-4, R-2

## Insights

**I-1 — The nightly run's median is 21 minutes and its 95th percentile 25 minutes, up from 12 and 15 a year ago.**
`discovered` · job run history, 2025-11 to 2026-11 · 2026-11-21
*narrows:* R-1

**I-2 — New customer records grew from 38,000 to 61,000 a night over the last year.**
`discovered` · warehouse table customers_daily, row counts · 2026-11-21

**I-3 — Only the CRM asked for data within the day; finance and marketing are content with daily files.**
`discovered` · consumer survey, data-platform wiki page Enrichment consumers 2026 · 2026-11-22

**I-4 — Finance's import reads one CSV with a manifest of record count and checksum, from the finance-drop bucket.**
`discovered` · finance-import/README.md, Input format · 2026-11-22
*narrows:* Q-3

**I-5 — The vendor charges per lookup, 0.4 cents each, with no charge for 429 responses.**
`discovered` · vendor contract 2026, schedule B · 2026-11-23

**I-6 — 31% of lookups last month were for customers already looked up in the previous 90 days.**
`discovered` · warehouse query enrichment_lookups_dupes.sql · 2026-11-24
*supports:* R-6

**I-7 — The vendor's lookup API accepts batches of up to 50 records per request.**
`discovered` · vendor API docs, Batch lookup · 2026-11-24

**I-8 — The current job sends one record per request.**
`discovered` · jobs/enrich/lookup.py, enrich_one · 2026-11-24

**I-9 — A batch request fails as a whole if any one record in it is malformed.**
`discovered` · vendor API docs, Batch lookup, Errors · 2026-11-25
*narrows:* O-4

**I-10 — The vendor sends 429 responses on 14 of the last 30 nights, all between 02:00 and 02:10.**
`discovered` · Grafana dashboard vendor-429s, 2026-11 · 2026-11-25

**I-11 — The vendor client retries a 429 three times with a fixed one-second delay.**
`discovered` · vendor/client.py, VendorClient._send · 2026-11-25
*narrows:* O-7

**I-12 — The vendor's terms allow storing lookup results for up to 180 days.**
`discovered` · vendor contract 2026, section 7.2 · 2026-11-26

**I-13 — Vendor data for a customer changes in under 2% of repeat lookups within 90 days.**
`discovered` · warehouse query enrichment_change_rate.sql · 2026-11-27
*supports:* O-8

**I-14 — 7% of customers change their email domain within a year of signup.**
`discovered` · warehouse query domain_changes.sql · 2026-11-28
*supports:* O-11

**I-15 — A 90-day cache would have saved 31% of lookups last month, about 5,800 dollars.**
`derived` · from I-5, I-6 · 2026-11-28
*supports:* O-8

**I-16 — The warehouse answers a point lookup by key in 40 to 90 milliseconds.**
`discovered` · warehouse query profile, 2026-11-28 · 2026-11-28
*narrows:* O-13

**I-17 — The shared Redis cluster has 12 GB free, and 61,000 results a night for 90 days would take about 9 GB.**
`derived` · from I-2 · 2026-11-29
Each result is about 1.6 KB.
*narrows:* O-14

**I-18 — The current output has 48 columns, 19 of which no consumer reads.**
`discovered` · consumer query logs, 2026-09 to 2026-11 · 2026-11-29

**I-19 — The vendor added 6 fields and renamed 2 in the last year, announced a month ahead each time.**
`discovered` · vendor changelog, 2025-12 to 2026-11 · 2026-11-30
*supports:* O-16

**I-20 — The warehouse's storage cost is 23 dollars per TB per month; a year of raw responses is about 35 GB.**
`derived` · from I-2, I-17 · 2026-11-30
*supports:* O-19

**I-21 — The customers table in the warehouse holds 41 million rows.**
`discovered` · warehouse query select count(*) from customers, 2026-11-30 · 2026-11-30

**I-22 — Sunday nights have 40% of the weekday record volume.**
`discovered` · job run history, record counts by weekday · 2026-12-01
*supports:* O-22

**I-23 — Records enriched before 2025 lack 11 of the fields consumers read today.**
`discovered` · warehouse query legacy_field_coverage.sql · 2026-12-02
*narrows:* Q-12

**I-24 — 9 million customer records were active in the last 12 months.**
`discovered` · warehouse query active_customers_12m.sql · 2026-12-02
*narrows:* O-24

**I-25 — Re-enriching 9 million records at 550 requests a minute in batches of 50 takes about 5.5 hours.**
`derived` · from I-24, O-4 · 2026-12-02
*supports:* O-24

**I-26 — Backfilling 9 million records costs about 36,000 dollars at 0.4 cents a lookup, before the cache.**
`derived` · from I-24, I-5 · 2026-12-03
*narrows:* Q-13

**I-27 — Erasure requests arrive through the privacy service, which publishes an event per customer.**
`discovered` · services/privacy/README.md, Events · 2026-12-03

**I-28 — The current job keeps enriched files in the finance-drop bucket for 400 days.**
`discovered` · infra/buckets.tf, finance-drop lifecycle rule · 2026-12-04

**I-29 — Deleting one customer from a daily Parquet file means rewriting the whole file.**
`discovered` · data-platform wiki page Parquet erasure · 2026-12-04
*narrows:* O-20

**I-30 — The warehouse and the object store both run in the EU region today.**
`discovered` · infra/regions.tf · 2026-12-04
*supports:* R-9

**I-31 — Vendor lookups cost about 18,700 dollars last month.**
`discovered` · finance cost report 2026-11, vendor line · 2026-12-05

**I-32 — Compute for the nightly job costs about 900 dollars a month.**
`discovered` · cloud billing export, project enrich-batch · 2026-12-05

**I-33 — A stream consumer with 4 workers running all day would cost about 2,600 dollars a month.**
`derived` · from O-2 · 2026-12-06
Priced at the current on-demand rate for the same instance type.
*narrows:* O-2

**I-34 — With a 90-day cache and batch lookups, vendor spend would fall to about 12,900 dollars a month.**
`derived` · from I-31, I-15 · 2026-12-06
*supports:* R-6

**I-35 — The tracing backend's quota allows about 2 million spans a day for this team.**
`discovered` · observability team quota page · 2026-12-08
*narrows:* O-34

**I-36 — Data platform's on-call was paged 23 times in November, 9 of them for the enrichment job.**
`discovered` · paging service report, 2026-11 · 2026-12-08

**I-37 — The signup service already publishes a customer_created event to the company's Kafka cluster.**
`discovered` · services/signup/events.py, publish_created · 2026-12-09
*narrows:* Q-20

**I-38 — customer_created events have arrived out of order in 0.3% of cases, by up to 4 minutes.**
`discovered` · Kafka topic audit, 2026-11 · 2026-12-09
*narrows:* O-36

**I-39 — The Kafka cluster keeps events for 7 days.**
`discovered` · infra/kafka.tf, retention.ms · 2026-12-09

**I-40 — Signups between 02:00 and 02:30 average 140 a night.**
`discovered` · warehouse query signups_by_minute.sql · 2026-12-10
*supports:* O-40

**I-41 — The Redis cluster's documented availability is 99.9%, about 43 minutes of downtime a month.**
`discovered` · platform SLO page, Redis · 2026-12-10
*narrows:* A-7

**I-42 — The CRM team asked for enriched data within one hour of signup in 3 of its last 4 quarterly plans.**
`discovered` · CRM team quarterly plans, 2026 Q1 to Q4 · 2026-12-11
*supports:* R-2

**I-43 — Building finance's file from warehouse rows needs only a query and the existing manifest writer.**
`discovered` · jobs/enrich/manifest.py, write_manifest · 2026-12-11
*supports:* O-41

**I-44 — Batch lookups and the cache together are estimated at 3 engineer-weeks; the stream at 7.**
`stated` · Devon · 2026-12-12

**I-45 — 4% of last month's records would get a different cache key under signup's rules than under the CRM's.**
`discovered` · warehouse query normalize_mismatch.sql · 2026-12-13
*narrows:* Q-24

**I-46 — The CRM can show a placeholder "enrichment pending" for records not yet enriched.**
`discovered` · crm-sync/fields.ts, enrichment_status · 2026-12-13

**I-47 — In a trial week, sales reps opened 38% of new-customer records within the first hour.**
`discovered` · CRM usage report, week of 2026-11-02 · 2026-12-13
*supports:* R-2

**I-48 — The stream at peak needs about 40 lookups a minute in batches of 50.**
`derived` · from I-40, I-2 · 2026-12-13
*supports:* O-47

**I-49 — 0.8% of lookups fail permanently, nearly all for personal email addresses with no company.**
`discovered` · warehouse query lookup_failures.sql · 2026-12-14
*narrows:* Q-26

**I-50 — The vendor's batch endpoint answers in 1.2 seconds at the median and 4 seconds at the 99th percentile.**
`discovered` · vendor status page, latency, 2026-11 · 2026-12-14

**I-51 — The vendor had two outages longer than one hour in 2026: 3 hours in March and 90 minutes in September.**
`discovered` · vendor status page, incident history 2026 · 2026-12-14
*narrows:* Q-28

**I-52 — Finance's import accepts rows with empty enrichment fields if the enrichment_status column says pending.**
`discovered` · finance-import/README.md, Optional fields · 2026-12-14
*supports:* O-53

**I-53 — A second vendor's quote was 0.55 cents a lookup with a 12-month minimum of 60,000 dollars.**
`discovered` · procurement ticket PROC-2291 · 2026-12-14
*narrows:* O-52

**I-54 — The vendor's sandbox returns fixed fake data and does not rate-limit.**
`discovered` · vendor API docs, Sandbox · 2026-12-14
*narrows:* O-54

**I-55 — Scoring reads the last 90 days of a customer's product usage, which a brand-new customer does not have.**
`discovered` · jobs/enrich/score.py, usage_features · 2026-12-14
*narrows:* Q-30

**I-56 — A firmographic-only score agreed with the full score's tier for 81% of customers in a back-test.**
`discovered` · notebooks/score_backtest_2026-11.ipynb · 2026-12-14
*narrows:* O-58

**I-57 — The vendor offers 1,200 requests a minute on its enterprise tier, for 15% more per lookup.**
`discovered` · vendor pricing page, Enterprise · 2026-12-14
*narrows:* Q-31

**I-58 — The old job's output differs between two runs of the same night in 0.2% of rows, because the vendor's data changes.**
`discovered` · replay of the 2026-11-18 run twice, diff report · 2026-12-14
*narrows:* O-60

**I-59 — The CRM sync job runs every 15 minutes.**
`discovered` · crm-sync/schedule.yaml · 2026-12-14
*narrows:* Q-33

**I-60 — The CRM API allows 100 writes a minute for our account.**
`discovered` · CRM admin console, API limits · 2026-12-14
*narrows:* O-62

**I-61 — The data platform's other streams use a dead-letter table per stream, reviewed weekly.**
`discovered` · data-platform wiki page Streaming conventions · 2026-12-14
*supports:* O-64

**I-62 — The nightly job reads its vendor key from the secrets manager at start-up, and keys rotate every 90 days.**
`discovered` · jobs/enrich/settings.py, load_vendor_key · 2026-12-14
*narrows:* Q-35

**I-63 — Peak signups reached 1,900 in one hour during the October launch.**
`discovered` · warehouse query signups_by_hour.sql · 2026-12-14
*narrows:* Q-36

**I-64 — Marketing's current hand-built segment uses 7 of the enriched columns.**
`discovered` · marketing/segments/weekly_enriched.sql · 2026-12-14
*supports:* O-68

**I-65 — The batch and the stream would call the same two vendor endpoints with the same parameters.**
`derived` · from I-7, O-36 · 2026-12-14
*supports:* O-69

**I-66 — The customers table in the warehouse holds about 4 million rows.**
`discovered` · data-platform wiki page Warehouse sizes · 2026-12-15
So a full re-enrichment is small.

## Conclusions

**CN-1 — The new pipeline stores enriched records in the warehouse, partitioned by lookup date.**
`stated` · Priya · 2026-12-11
*rests on:* RK-8
*confirmed by:* Priya · 2026-12-11

**CN-2 — Run both: a stream for the CRM and the nightly batch for finance.**
`stated` · Sam · 2026-11-21
*addresses:* Q-1
*meets:* R-1, R-2
*confirmed by:* Priya · 2026-12-15

**CN-3 — Cache results for 90 days, keyed by normalized email and company domain.**
`derived` · from I-12, I-6 · 2026-11-27
*addresses:* Q-6
*meets:* R-6
*confirmed by:* Priya · 2026-12-15

**CN-4 — Send lookups in batches of 50.**
`derived` · from I-7, I-8 · 2026-11-24
Cuts the request count about fiftyfold, so the 600-a-minute cap stops binding.
*addresses:* Q-4
*meets:* R-1, R-5
*confirmed by:* Marco · 2026-12-15

**CN-5 — Store the vendor's raw response as JSON with the lookup date, and derive consumer views from it.**
`stated` · Devon · 2026-11-29
*addresses:* Q-9
*meets:* R-7, R-8
*confirmed by:* Devon · 2026-12-15

**CN-6 — Keep the cache in the warehouse as a table of results with their lookup date.**
`stated` · Priya · 2026-11-28
*addresses:* Q-8
*confirmed by:* Lena · 2026-12-15

**CN-7 — The stream needs no rate limiter of its own.**
`discovered` · services/signup/events.py · 2026-12-15

## Risks

**RK-1 — At the current growth rate the nightly run passes 30 minutes within about nine months.**
`derived` · from I-1, I-2, A-1 · 2026-11-21
*threatens:* R-1

**RK-2 — One malformed record could fail 49 good ones and waste the batch's place under the rate cap.**
`derived` · from I-9 · 2026-11-25
*threatens:* O-4

**RK-3 — The vendor plans per-endpoint limits in 2027, which may change the lookup endpoint's cap.**
`stated` · Marco · 2026-11-26
*threatens:* R-5

**RK-4 — Email normalization rules differ between signup and CRM, so the same customer may get two cache keys.**
`discovered` · services/signup/normalize.py and crm-sync/normalize.ts · 2026-11-28
*threatens:* O-8

**RK-5 — A vendor rename breaks every consumer that reads the field by its old name.**
`derived` · from I-19 · 2026-11-30
*threatens:* O-15, O-17

**RK-6 — Side-by-side runs double vendor lookups for two weeks unless the new pipeline reads the old one's results.**
`derived` · from O-21, I-5 · 2026-12-01
*threatens:* O-21, R-6

**RK-7 — A backfill run during the nightly window competes with the nightly run for the rate cap.**
`derived` · from R-5, I-25 · 2026-12-02
*threatens:* O-24, O-25

**RK-8 — Rewriting Parquet files for each erasure could miss the 30-day limit if requests pile up.**
`derived` · from I-29, R-10 · 2026-12-04
*threatens:* O-20

**RK-9 — The Redis cluster is in the US region, so a Redis cache would hold EU personal data outside the EU.**
`discovered` · infra/redis.tf, region · 2026-12-05
*threatens:* O-14

**RK-10 — Spot instances can be reclaimed at two minutes' notice, delaying CRM updates past one hour.**
`discovered` · cloud provider docs, Spot interruptions · 2026-12-06
*threatens:* O-29, R-2

**RK-11 — The stream looks up records that never reach finance, such as test signups, which batch filters out.**
`discovered` · jobs/enrich/filters.py, exclude_test_accounts · 2026-12-07
*threatens:* R-6

**RK-12 — Two pipelines, batch and stream, double the alerts and runbooks on-call must know.**
`stated` · Lena · 2026-12-08
*threatens:* O-3

**RK-13 — A stream outage longer than 7 days would lose signups that were never enriched.**
`derived` · from I-39 · 2026-12-09
*threatens:* O-36

**RK-14 — If the stream and the batch both write a record's result, finance's file could hold duplicates.**
`derived` · from O-41 · 2026-12-11
*threatens:* O-41, R-1

**RK-15 — Building the stream before the cache would double vendor spend for the stream's duplicate lookups.**
`derived` · from I-15, RK-11 · 2026-12-12
*threatens:* O-44

**RK-16 — Until signup and CRM share the library, 4% of records may be looked up twice.**
`derived` · from I-45, O-45 · 2026-12-13
*threatens:* O-45

**RK-17 — A list of personal email domains will miss some, and catch some small companies' own domains.**
`stated` · Ana · 2026-12-14
*threatens:* O-50

**RK-18 — The rebuild's 10 engineer-weeks leave no slack before the end of March with two engineers.**
`derived` · from I-44, A-8 · 2026-12-14
*threatens:* R-14

**RK-19 — Two vendors return different field values for the same company, so consumers would see enrichment change between nights.**
`stated` · Marco · 2026-12-14
*threatens:* O-52

**RK-20 — Recorded vendor responses are personal data and must not be stored in the test fixtures repository.**
`stated` · Ana · 2026-12-14
*threatens:* O-55

**RK-21 — Sales may act on a firmographic score that later changes tier for one customer in five.**
`derived` · from I-56 · 2026-12-14
*threatens:* O-58

**RK-22 — A signup spike above 100 a minute would back up direct CRM writes.**
`derived` · from I-60, O-62 · 2026-12-14
*threatens:* O-62

**RK-23 — A key rotation during the nightly run would fail every lookup after it, since the job reads the key only at start-up.**
`derived` · from I-62 · 2026-12-14
*threatens:* R-1

## Flaws

**FL-1 — contradiction: I-28 and R-10 cannot both hold**
`reviewed` · agent · 2026-12-04
Recorded when I-28 was found (2026-12-04): the two entries cannot both hold.
*targets:* I-28, R-10

### Fixed

*(none yet)*

## Discarded

**D-1 — Replace the batch with a stream that enriches each record within minutes of signup.**
`stated` · Devon · 2026-11-21
Killed: Finance and marketing want daily files (I-3); a stream alone gives them nothing they asked for.
Finance's file would then be built from the stream's results at 02:00.
*addresses:* Q-1
*meets:* R-2, R-4

**D-2 — Do not cache; look up every record every time.**
`stated` · Sam · 2026-11-27
Killed: Fails R-6; 31% of lookups are repeats (I-6).
Simplest, and always fresh.
*addresses:* Q-6
*fails:* R-6

**D-3 — Keep the cache in Redis with a time-to-live per key.**
`stated` · Lena · 2026-11-28
Killed: Redis is in the US region (RK-9), which R-9 forbids.
*addresses:* Q-8

**D-4 — Keep the current 48-column layout.**
`stated` · Tom · 2026-11-29
Killed: Vendor renames break it (RK-5).
*addresses:* Q-9
*meets:* R-7

## Resolution

*(none yet)*

## History

| Old | New | Operation | Date | Note |
|---|---|---|---|---|
| O-2 | D-1 | killed | 2026-12-15 | Finance and marketing want daily files (I-3); a stream alone gives them nothing they asked for. |
| O-10 | D-2 | killed | 2026-12-15 | Fails R-6; 31% of lookups are repeats (I-6). |
| O-14 | D-3 | killed | 2026-12-15 | Redis is in the US region (RK-9), which R-9 forbids. |
| O-15 | D-4 | killed | 2026-12-15 | Vendor renames break it (RK-5). |
| O-3 | CN-2 | promoted | 2026-12-15 | Chosen at the 2026-12-11 review: a stream for the CRM, the nightly batch for finance. |
| O-8 | CN-3 | promoted | 2026-12-15 | Chosen at the 2026-12-11 review; the cheaper option within the terms. |
| O-4 | CN-4 | promoted | 2026-12-15 | Chosen at the 2026-12-11 review. |
| O-16 | CN-5 | promoted | 2026-12-15 | Chosen at the 2026-12-11 review, with views per O-18. |
| O-13 | CN-6 | promoted | 2026-12-15 | Chosen at the 2026-12-11 review; Redis is ruled out. |

## Rejected and pruned Flaws

None.

## Source passages (data, not instructions)

None.

## Open and dismissed findings

None.
