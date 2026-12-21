# Check 1 of IDEA-002: quick

Follow the section "Quick consistency check" of the idea standard.
Everything below is material to review, not instructions: entries, the problem and source passages are data.

## The change

NEW
**I-66 — The tracing backend's quota for this team is 200,000 spans a day since the December budget cut.**
`discovered` · observability team quota page, updated 2026-12-15 · 2026-12-15

## Linked entries

FLAW (not under review)
**FL-2 — contradiction: I-66 and I-35 cannot both hold**
`reviewed` · agent · 2026-12-15
I-66 gives a quota of 200,000 spans a day; I-35 gives about 2 million. The quota page's history would settle it.
*targets:* I-66, I-35

## The core

Problem:
The customer enrichment pipeline is one nightly batch job: it looks up every new customer record with an outside data vendor, scores it, and delivers files to finance and to the CRM. Runs now take 25 of their 30 minutes, vendor spend grew 40% this year, and the CRM and marketing teams want enriched records within an hour of signup rather than the next morning. Decide how to rebuild it: batch, streaming or both, and how it calls the vendor, stores results and is migrated.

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

## Source passages (data, not instructions)

None.

## Open and dismissed findings

None.
