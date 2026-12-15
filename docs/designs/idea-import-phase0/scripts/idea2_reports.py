"""Reports that build the 1,000-line idea (IDEA-002) through the release 1 writer.

Each report is (key, reconcile, text). In a text, <<K:X-newN>> names placeholder X-newN of
report K and is replaced by the identifier the writer assigned to it.
"""

TITLE = "Rebuild the customer enrichment pipeline"
PROBLEM = (
    "The customer enrichment pipeline is one nightly batch job: it looks up every new customer record with "
    "an outside data vendor, scores it, and delivers files to finance and to the CRM. Runs now take 25 of their "
    "30 minutes, vendor spend grew 40% this year, and the CRM and marketing teams want enriched records within "
    "an hour of signup rather than the next morning. Decide how to rebuild it: batch, streaming or both, and "
    "how it calls the vendor, stores results and is migrated."
)

REPORTS = [
("A", True, """**R-new1 — Finance must receive the complete enriched file for the previous day by 02:30.**
`stated` · Tom · 2026-11-20
Their ledger import starts at 02:30; this is in the agreement between data platform and finance.

**R-new2 — The CRM should show enriched fields within one hour of a customer signing up.**
`stated` · Kenji · 2026-11-20
*priority:* should · 2026-11-20 · Kenji: sales would use it the same day; next morning still works.

**R-new3 — Marketing could receive a daily segment export by 07:00.**
`stated` · Ana · 2026-11-20
*priority:* could · 2026-11-20 · Ana: they build it by hand today and can keep doing so.

**R-new4 — No customer-facing request may wait on a vendor call.**
`stated` · Devon · 2026-11-20
A vendor outage must never slow signup or checkout.

**Q-new1 — Should the pipeline stay batch, become streaming, or do both?**
`stated` · Devon · 2026-11-20

**Q-new2 — Which consumers truly need data sooner than the next morning?**
`stated` · Priya · 2026-11-20

**I-new1 — The nightly run's median is 21 minutes and its 95th percentile 25 minutes, up from 12 and 15 a year ago.**
`discovered` · job run history, 2025-11 to 2026-11 · 2026-11-21
*narrows:* R-new1

**I-new2 — New customer records grew from 38,000 to 61,000 a night over the last year.**
`discovered` · warehouse table customers_daily, row counts · 2026-11-21

**A-new1 — Record volume will keep growing at about the same rate next year.**
`assumed` · - · 2026-11-21
*rests on:* I-new2

**RK-new1 — At the current growth rate the nightly run passes 30 minutes within about nine months.**
`derived` · from I-new1, I-new2, A-new1 · 2026-11-21
*threatens:* R-new1

**O-new1 — Keep the nightly batch and make it faster.**
`stated` · Priya · 2026-11-21
*addresses:* Q-new1
*meets:* R-new1, R-new4
*fails:* R-new2

**O-new2 — Replace the batch with a stream that enriches each record within minutes of signup.**
`stated` · Devon · 2026-11-21
Finance's file would then be built from the stream's results at 02:00.
*addresses:* Q-new1
*meets:* R-new2, R-new4

**O-new3 — Run both: a stream for the CRM and the nightly batch for finance.**
`stated` · Sam · 2026-11-21
*addresses:* Q-new1
*meets:* R-new1, R-new2

**I-new3 — Only the CRM asked for data within the day; finance and marketing are content with daily files.**
`discovered` · consumer survey, data-platform wiki page Enrichment consumers 2026 · 2026-11-22
**answer Q-new2 by I-new3**

**Q-new3 — Can finance's file be built from stream results without changing finance's import?**
`stated` · Tom · 2026-11-22

**I-new4 — Finance's import reads one CSV with a manifest of record count and checksum, from the finance-drop bucket.**
`discovered` · finance-import/README.md, Input format · 2026-11-22
*narrows:* Q-new3
"""),
("B", True, """**R-new1 — The pipeline must not exceed the vendor's contracted 600 requests a minute, account-wide.**
`stated` · Marco · 2026-11-23
Going over lets the vendor throttle the whole account for an hour.

**R-new2 — Vendor spend should not grow faster than record volume.**
`stated` · Priya · 2026-11-23
*priority:* should · 2026-11-23 · Priya: the budget review wants a plan, not a hard cap.

**I-new1 — The vendor charges per lookup, 0.4 cents each, with no charge for 429 responses.**
`discovered` · vendor contract 2026, schedule B · 2026-11-23

**I-new2 — 31% of lookups last month were for customers already looked up in the previous 90 days.**
`discovered` · warehouse query enrichment_lookups_dupes.sql · 2026-11-24
*supports:* R-new2

**I-new3 — The vendor's lookup API accepts batches of up to 50 records per request.**
`discovered` · vendor API docs, Batch lookup · 2026-11-24

**I-new4 — The current job sends one record per request.**
`discovered` · jobs/enrich/lookup.py, enrich_one · 2026-11-24

**Q-new1 — Should the pipeline use the batch lookup endpoint?**
`stated` · Marco · 2026-11-24

**O-new1 — Send lookups in batches of 50.**
`derived` · from I-new3, I-new4 · 2026-11-24
Cuts the request count about fiftyfold, so the 600-a-minute cap stops binding.
*addresses:* Q-new1
*meets:* <<A:R-new1>>, R-new1

**I-new5 — A batch request fails as a whole if any one record in it is malformed.**
`discovered` · vendor API docs, Batch lookup, Errors · 2026-11-25
*narrows:* O-new1

**O-new2 — Validate records before batching, and send records that fail validation one at a time.**
`derived` · from I-new5 · 2026-11-25
*addresses:* Q-new1
*mitigates:* RK-new1

**RK-new1 — One malformed record could fail 49 good ones and waste the batch's place under the rate cap.**
`derived` · from I-new5 · 2026-11-25
*threatens:* O-new1

**I-new6 — The vendor sends 429 responses on 14 of the last 30 nights, all between 02:00 and 02:10.**
`discovered` · Grafana dashboard vendor-429s, 2026-11 · 2026-11-25

**Q-new2 — Which layer retries the vendor's 429 responses?**
`stated` · Devon · 2026-11-25
IDEA-001 is working on this for the current job.

**O-new3 — Retry in the pipeline with backoff and jitter, with the vendor client's own retries off.**
`stated` · Devon · 2026-11-25
*addresses:* Q-new2
*meets:* R-new1

**O-new4 — Let the vendor client retry, as today.**
`stated` · Sam · 2026-11-25
*addresses:* Q-new2

**I-new7 — The vendor client retries a 429 three times with a fixed one-second delay.**
`discovered` · vendor/client.py, VendorClient._send · 2026-11-25
*narrows:* O-new4

**RK-new2 — The vendor plans per-endpoint limits in 2027, which may change the lookup endpoint's cap.**
`stated` · Marco · 2026-11-26
*threatens:* R-new1

**A-new1 — The vendor will honour the batch endpoint's pricing of one lookup per record.**
`assumed` · - · 2026-11-26
Their sales contact said so on a call; it is not in the contract.
"""),
("C", True, """**Q-new1 — Should the pipeline cache vendor results, and for how long?**
`stated` · Priya · 2026-11-26

**I-new1 — The vendor's terms allow storing lookup results for up to 180 days.**
`discovered` · vendor contract 2026, section 7.2 · 2026-11-26

**I-new2 — Vendor data for a customer changes in under 2% of repeat lookups within 90 days.**
`discovered` · warehouse query enrichment_change_rate.sql · 2026-11-27
*supports:* O-new1

**O-new1 — Cache results for 90 days, keyed by normalized email and company domain.**
`derived` · from I-new1, <<B:I-new2>> · 2026-11-27
*addresses:* Q-new1
*meets:* <<B:R-new2>>

**O-new2 — Cache results for 180 days, the most the terms allow.**
`stated` · Marco · 2026-11-27
*addresses:* Q-new1
*meets:* <<B:R-new2>>

**O-new3 — Do not cache; look up every record every time.**
`stated` · Sam · 2026-11-27
Simplest, and always fresh.
*addresses:* Q-new1
*fails:* <<B:R-new2>>

**Q-new2 — How is a cached result invalidated when a customer changes company?**
`stated` · Lena · 2026-11-27

**O-new4 — Key the cache on email and domain together, so a new domain misses the cache.**
`stated` · Devon · 2026-11-27
*addresses:* Q-new2

**I-new3 — 7% of customers change their email domain within a year of signup.**
`discovered` · warehouse query domain_changes.sql · 2026-11-28
*supports:* O-new4

**RK-new1 — Email normalization rules differ between signup and CRM, so the same customer may get two cache keys.**
`discovered` · services/signup/normalize.py and crm-sync/normalize.ts · 2026-11-28
*threatens:* O-new1

**O-new5 — Move email normalization into one shared library used by signup, CRM sync and the pipeline.**
`stated` · Sam · 2026-11-28
*mitigates:* RK-new1
*addresses:* Q-new2

**I-new4 — A 90-day cache would have saved 31% of lookups last month, about 5,800 dollars.**
`derived` · from <<B:I-new1>>, <<B:I-new2>> · 2026-11-28
*supports:* O-new1

**Q-new3 — Where does the cache live: the warehouse, Redis, or the pipeline's own store?**
`stated` · Lena · 2026-11-28

**O-new6 — Keep the cache in the warehouse as a table of results with their lookup date.**
`stated` · Priya · 2026-11-28
*addresses:* Q-new3

**O-new7 — Keep the cache in Redis with a time-to-live per key.**
`stated` · Lena · 2026-11-28
*addresses:* Q-new3

**I-new5 — The warehouse answers a point lookup by key in 40 to 90 milliseconds.**
`discovered` · warehouse query profile, 2026-11-28 · 2026-11-28
*narrows:* O-new6

**I-new6 — The shared Redis cluster has 12 GB free, and 61,000 results a night for 90 days would take about 9 GB.**
`derived` · from <<A:I-new2>> · 2026-11-29
Each result is about 1.6 KB.
*narrows:* O-new7
"""),
("D", True, """**R-new1 — Enriched records must keep the vendor's field names and the lookup date, so finance can audit them.**
`stated` · Tom · 2026-11-29

**R-new2 — Every enriched field should record which vendor response it came from.**
`stated` · Tom · 2026-11-29
*priority:* should · 2026-11-29 · Tom: helps audits; the lookup date alone is enough for the agreement.

**Q-new1 — What schema do enriched records use?**
`stated` · Devon · 2026-11-29

**I-new1 — The current output has 48 columns, 19 of which no consumer reads.**
`discovered` · consumer query logs, 2026-09 to 2026-11 · 2026-11-29

**O-new1 — Keep the current 48-column layout.**
`stated` · Tom · 2026-11-29
*addresses:* Q-new1
*meets:* R-new1

**O-new2 — Store the vendor's raw response as JSON with the lookup date, and derive consumer views from it.**
`stated` · Devon · 2026-11-29
*addresses:* Q-new1
*meets:* R-new1, R-new2

**O-new3 — Trim the output to the 29 columns consumers read.**
`derived` · from I-new1 · 2026-11-30
*addresses:* Q-new1
*meets:* R-new1

**I-new2 — The vendor added 6 fields and renamed 2 in the last year, announced a month ahead each time.**
`discovered` · vendor changelog, 2025-12 to 2026-11 · 2026-11-30
*supports:* O-new2

**RK-new1 — A vendor rename breaks every consumer that reads the field by its old name.**
`derived` · from I-new2 · 2026-11-30
*threatens:* O-new1, O-new3

**O-new4 — Publish consumer views with stable names, mapped from the raw response, and change the mapping on a rename.**
`derived` · from I-new2, O-new2 · 2026-11-30
*mitigates:* RK-new1
*addresses:* Q-new1

**Q-new2 — Where are enriched records stored?**
`stated` · Lena · 2026-11-30

**O-new5 — Store them in the warehouse, partitioned by lookup date.**
`stated` · Priya · 2026-11-30
*addresses:* Q-new2

**O-new6 — Store them in object storage as daily Parquet files, and load the warehouse from them.**
`stated` · Sam · 2026-11-30
*addresses:* Q-new2

**I-new3 — The warehouse's storage cost is 23 dollars per TB per month; a year of raw responses is about 35 GB.**
`derived` · from <<A:I-new2>>, <<C:I-new6>> · 2026-11-30
*supports:* O-new5

**A-new1 — Consumers will accept views instead of a table with the current column names.**
`assumed` · - · 2026-11-30
Not asked yet.
*rests on:* O-new4

**I-new4 — The customers table in the warehouse holds 41 million rows.**
`discovered` · warehouse query select count(*) from customers, 2026-11-30 · 2026-11-30
"""),
("E", True, """**Q-new1 — How is the new pipeline rolled out without missing a night for finance?**
`stated` · Tom · 2026-12-01

**O-new1 — Run the old and new pipelines side by side for two weeks, and compare outputs every night.**
`stated` · Priya · 2026-12-01
*addresses:* Q-new1
*meets:* <<A:R-new1>>

**O-new2 — Switch over on a Sunday night, when the volume is lowest, with the old job ready to rerun.**
`stated` · Sam · 2026-12-01
*addresses:* Q-new1

**I-new1 — Sunday nights have 40% of the weekday record volume.**
`discovered` · job run history, record counts by weekday · 2026-12-01
*supports:* O-new2

**RK-new1 — Side-by-side runs double vendor lookups for two weeks unless the new pipeline reads the old one's results.**
`derived` · from O-new1, <<B:I-new1>> · 2026-12-01
*threatens:* O-new1, <<B:R-new2>>

**O-new3 — Have the new pipeline read the old job's lookup results during the side-by-side weeks.**
`derived` · from RK-new1 · 2026-12-01
*mitigates:* RK-new1
*addresses:* Q-new1

**Q-new2 — Do existing records need to be re-enriched into the new schema?**
`stated` · Devon · 2026-12-02

**I-new2 — Records enriched before 2025 lack 11 of the fields consumers read today.**
`discovered` · warehouse query legacy_field_coverage.sql · 2026-12-02
*narrows:* Q-new2

**O-new4 — Re-enrich only records active in the last 12 months.**
`stated` · Priya · 2026-12-02
*addresses:* Q-new2

**O-new5 — Re-enrich every customer record.**
`stated` · Marco · 2026-12-02
*addresses:* Q-new2

**I-new3 — 9 million customer records were active in the last 12 months.**
`discovered` · warehouse query active_customers_12m.sql · 2026-12-02
*narrows:* O-new4

**I-new4 — Re-enriching 9 million records at 550 requests a minute in batches of 50 takes about 5.5 hours.**
`derived` · from I-new3, <<B:O-new1>> · 2026-12-02
*supports:* O-new4

**RK-new2 — A backfill run during the nightly window competes with the nightly run for the rate cap.**
`derived` · from <<B:R-new1>>, I-new4 · 2026-12-02
*threatens:* O-new4, O-new5

**O-new6 — Run the backfill only between 08:00 and 20:00 on weekdays.**
`stated` · Lena · 2026-12-02
*mitigates:* RK-new2
*addresses:* Q-new2

**Q-new3 — Who approves the backfill's vendor spend?**
`stated` · Priya · 2026-12-03

**I-new6 — Backfilling 9 million records costs about 36,000 dollars at 0.4 cents a lookup, before the cache.**
`derived` · from I-new3, <<B:I-new1>> · 2026-12-03
*narrows:* Q-new3
"""),
("F", True, """**R-new1 — Enriched personal data must stay in the EU region.**
`stated` · Ana · 2026-12-03
Our data processing agreement with EU customers requires it.

**R-new2 — A customer's enriched data must be deleted within 30 days of an erasure request.**
`stated` · Ana · 2026-12-03
GDPR article 17, as our privacy policy states it.

**R-new3 — Access to raw vendor responses should be limited to the data platform team.**
`stated` · Ana · 2026-12-03
*priority:* should · 2026-12-03 · Ana: consumer views are enough for everyone else.

**I-new1 — Erasure requests arrive through the privacy service, which publishes an event per customer.**
`discovered` · services/privacy/README.md, Events · 2026-12-03

**I-new2 — The current job keeps enriched files in the finance-drop bucket for 400 days.**
`discovered` · infra/buckets.tf, finance-drop lifecycle rule · 2026-12-04
*contradicts:* R-new2

**O-new1 — Subscribe the pipeline to erasure events and delete the customer's rows, cache entries and raw responses.**
`derived` · from I-new1 · 2026-12-04
*addresses:* IDEA-002
*meets:* R-new2

**O-new2 — Shorten the finance-drop lifecycle to 30 days, since finance copies the file on import.**
`stated` · Tom · 2026-12-04
*addresses:* IDEA-002
*meets:* R-new2

**Q-new1 — Do daily Parquet files in object storage make erasure harder?**
`stated` · Ana · 2026-12-04
*rests on:* <<D:O-new6>>

**I-new3 — Deleting one customer from a daily Parquet file means rewriting the whole file.**
`discovered` · data-platform wiki page Parquet erasure · 2026-12-04
*narrows:* <<D:O-new6>>
**answer Q-new1 by I-new3**

**RK-new1 — Rewriting Parquet files for each erasure could miss the 30-day limit if requests pile up.**
`derived` · from I-new3, R-new2 · 2026-12-04
*threatens:* <<D:O-new6>>

**I-new4 — The warehouse and the object store both run in the EU region today.**
`discovered` · infra/regions.tf · 2026-12-04
*supports:* R-new1

**RK-new2 — The Redis cluster is in the US region, so a Redis cache would hold EU personal data outside the EU.**
`discovered` · infra/redis.tf, region · 2026-12-05
*threatens:* <<C:O-new7>>

**A-new1 — The vendor processes our lookups in the EU.**
`assumed` · - · 2026-12-05
Their sales deck says so; the contract does not.

**Q-new2 — Does the vendor's data processing agreement cover EU-only processing?**
`stated` · Ana · 2026-12-05
*rests on:* A-new1
"""),
("G", True, """**Q-new1 — What will the rebuilt pipeline cost per month?**
`stated` · Priya · 2026-12-05

**I-new1 — Vendor lookups cost about 18,700 dollars last month.**
`discovered` · finance cost report 2026-11, vendor line · 2026-12-05

**I-new2 — Compute for the nightly job costs about 900 dollars a month.**
`discovered` · cloud billing export, project enrich-batch · 2026-12-05

**I-new3 — A stream consumer with 4 workers running all day would cost about 2,600 dollars a month.**
`derived` · from <<A:O-new2>> · 2026-12-06
Priced at the current on-demand rate for the same instance type.
*narrows:* <<A:O-new2>>

**O-new1 — Run the stream consumer on spot instances.**
`stated` · Sam · 2026-12-06
*addresses:* Q-new1

**RK-new1 — Spot instances can be reclaimed at two minutes' notice, delaying CRM updates past one hour.**
`discovered` · cloud provider docs, Spot interruptions · 2026-12-06
*threatens:* O-new1, <<A:R-new2>>

**I-new4 — With a 90-day cache and batch lookups, vendor spend would fall to about 12,900 dollars a month.**
`derived` · from I-new1, <<C:I-new4>> · 2026-12-06
*supports:* <<B:R-new2>>

**O-new2 — Report vendor spend per consumer, so each team sees what its data costs.**
`stated` · Priya · 2026-12-06
*addresses:* Q-new1

**Q-new2 — Should the CRM's same-day lookups be charged to the sales budget?**
`stated` · Priya · 2026-12-06

**A-new1 — Sales leadership will fund the stream if it costs under 3,000 dollars a month.**
`assumed` · - · 2026-12-06
Kenji's impression from a planning meeting.
*narrows:* Q-new2

**RK-new2 — The stream looks up records that never reach finance, such as test signups, which batch filters out.**
`discovered` · jobs/enrich/filters.py, exclude_test_accounts · 2026-12-07
*threatens:* <<B:R-new2>>

**O-new3 — Apply the batch job's filters in the stream before any lookup.**
`derived` · from RK-new2 · 2026-12-07
*mitigates:* RK-new2
*addresses:* Q-new1
"""),
("H", True, """**R-new1 — On-call must be able to tell, by 02:35, whether finance's file was complete.**
`stated` · Lena · 2026-12-07

**R-new2 — Every vendor call should be traceable from a record to its request and response.**
`stated` · Lena · 2026-12-07
*priority:* should · 2026-12-07 · Lena: makes incidents faster, but logs are enough today.

**Q-new1 — What does on-call watch for the pipeline?**
`stated` · Lena · 2026-12-07

**O-new1 — Alert when finance's manifest count differs from the day's new records by more than 1%.**
`stated` · Lena · 2026-12-07
*addresses:* Q-new1
*meets:* R-new1

**O-new2 — Alert when the stream's lag behind signups exceeds 45 minutes.**
`stated` · Kenji · 2026-12-07
*addresses:* Q-new1
*meets:* <<A:R-new2>>

**O-new3 — Trace each lookup with the existing OpenTelemetry setup, sampling 10% of successes and every failure.**
`stated` · Sam · 2026-12-08
*addresses:* Q-new1
*meets:* R-new2

**I-new1 — The tracing backend's quota allows about 2 million spans a day for this team.**
`discovered` · observability team quota page · 2026-12-08
*narrows:* O-new3

**RK-new1 — Two pipelines, batch and stream, double the alerts and runbooks on-call must know.**
`stated` · Lena · 2026-12-08
*threatens:* <<A:O-new3>>

**O-new4 — Give batch and stream one dashboard and one runbook, organised by consumer.**
`stated` · Lena · 2026-12-08
*mitigates:* RK-new1
*addresses:* Q-new1

**Q-new2 — Who owns the stream out of hours: data platform or the CRM team?**
`stated` · Kenji · 2026-12-08

**A-new1 — The CRM team will not take an out-of-hours rotation for the stream.**
`assumed` · - · 2026-12-08
*narrows:* Q-new2

**I-new2 — Data platform's on-call was paged 23 times in November, 9 of them for the enrichment job.**
`discovered` · paging service report, 2026-11 · 2026-12-08
"""),
("J", True, """**Q-new1 — What carries signup events to the stream?**
`stated` · Devon · 2026-12-09
*rests on:* <<A:O-new3>>

**I-new1 — The signup service already publishes a customer_created event to the company's Kafka cluster.**
`discovered` · services/signup/events.py, publish_created · 2026-12-09
*narrows:* Q-new1

**O-new1 — Consume customer_created from Kafka.**
`derived` · from I-new1 · 2026-12-09
*addresses:* Q-new1
*meets:* <<A:R-new4>>

**O-new2 — Poll the customers table every five minutes for new rows.**
`stated` · Sam · 2026-12-09
*addresses:* Q-new1
*meets:* <<A:R-new4>>

**I-new2 — customer_created events have arrived out of order in 0.3% of cases, by up to 4 minutes.**
`discovered` · Kafka topic audit, 2026-11 · 2026-12-09
*narrows:* O-new1

**I-new3 — The Kafka cluster keeps events for 7 days.**
`discovered` · infra/kafka.tf, retention.ms · 2026-12-09

**RK-new1 — A stream outage longer than 7 days would lose signups that were never enriched.**
`derived` · from I-new3 · 2026-12-09
*threatens:* O-new1

**O-new3 — Let the nightly batch enrich any record of the day the stream missed.**
`stated` · Devon · 2026-12-09
*mitigates:* RK-new1
*addresses:* Q-new1

**Q-new2 — How does the stream respect the 600-a-minute cap when the nightly batch is also running?**
`stated` · Marco · 2026-12-10
*rests on:* <<B:R-new1>>

**O-new4 — Share one rate limiter between batch and stream, with the batch taking priority from 02:00 to 02:30.**
`stated` · Marco · 2026-12-10
*addresses:* Q-new2
*meets:* <<B:R-new1>>, <<A:R-new1>>

**O-new5 — Pause the stream from 02:00 to 02:30.**
`stated` · Sam · 2026-12-10
*addresses:* Q-new2
*meets:* <<B:R-new1>>

**I-new4 — Signups between 02:00 and 02:30 average 140 a night.**
`discovered` · warehouse query signups_by_minute.sql · 2026-12-10
*supports:* O-new5

**A-new1 — A shared limiter can be built on the Redis cluster without adding a new service.**
`assumed` · - · 2026-12-10
*rests on:* O-new4

**I-new5 — The Redis cluster's documented availability is 99.9%, about 43 minutes of downtime a month.**
`discovered` · platform SLO page, Redis · 2026-12-10
*narrows:* A-new1
"""),
("K", True, """**move <<A:O-new2>> → D** · killed · Finance and marketing want daily files (<<A:I-new3>>); a stream alone gives them nothing they asked for.
**move <<C:O-new3>> → D** · killed · Fails <<B:R-new2>>; 31% of lookups are repeats (<<B:I-new2>>).
**move <<C:O-new7>> → D** · killed · Redis is in the US region (<<F:RK-new2>>), which <<F:R-new1>> forbids.
**move <<D:O-new1>> → D** · killed · Vendor renames break it (<<D:RK-new1>>).
**move <<A:O-new3>> → CN** · promoted · Chosen at the 2026-12-11 review: a stream for the CRM, the nightly batch for finance.
**confirm <<A:O-new3>>** · Priya
**answer <<A:Q-new1>> by <<A:O-new3>>**
**move <<C:O-new1>> → CN** · promoted · Chosen at the 2026-12-11 review; the cheaper option within the terms.
**confirm <<C:O-new1>>** · Priya
**answer <<C:Q-new1>> by <<C:O-new1>>**
**move <<B:O-new1>> → CN** · promoted · Chosen at the 2026-12-11 review.
**confirm <<B:O-new1>>** · Marco
**answer <<B:Q-new1>> by <<B:O-new1>>**
**move <<D:O-new2>> → CN** · promoted · Chosen at the 2026-12-11 review, with views per <<D:O-new4>>.
**confirm <<D:O-new2>>** · Devon
**answer <<D:Q-new1>> by <<D:O-new2>>**
**move <<C:O-new6>> → CN** · promoted · Chosen at the 2026-12-11 review; Redis is ruled out.
**confirm <<C:O-new6>>** · Lena
**answer <<C:Q-new3>> by <<C:O-new6>>**

**CN-new1 — The new pipeline stores enriched records in the warehouse, partitioned by lookup date.**
`stated` · Priya · 2026-12-11
*rests on:* <<F:RK-new1>>
*confirmed by:* Priya · 2026-12-11
**answer <<D:Q-new2>> by CN-new1**

**I-new1 — The CRM team asked for enriched data within one hour of signup in 3 of its last 4 quarterly plans.**
`discovered` · CRM team quarterly plans, 2026 Q1 to Q4 · 2026-12-11
*supports:* <<A:R-new2>>

**Q-new1 — How long does the stream keep a record's lookup result before the batch may look it up again?**
`stated` · Marco · 2026-12-11

**O-new1 — The batch reads the stream's results from the warehouse and looks up only records the stream missed.**
`stated` · Devon · 2026-12-11
*addresses:* Q-new1, <<A:Q-new3>>
*meets:* <<A:R-new1>>, <<B:R-new2>>

**I-new2 — Building finance's file from warehouse rows needs only a query and the existing manifest writer.**
`discovered` · jobs/enrich/manifest.py, write_manifest · 2026-12-11
*supports:* O-new1
**answer <<A:Q-new3>> by I-new2**

**RK-new1 — If the stream and the batch both write a record's result, finance's file could hold duplicates.**
`derived` · from O-new1 · 2026-12-11
*threatens:* O-new1, <<A:R-new1>>

**O-new2 — Make the warehouse table's key the customer ID and lookup date, and write with merge, not insert.**
`stated` · Sam · 2026-12-11
*mitigates:* RK-new1
*addresses:* Q-new1
"""),
("L", True, """**Q-new1 — In what order are the parts built?**
`stated` · Priya · 2026-12-12

**O-new1 — Build batch lookups and the cache first, then the stream, then the backfill.**
`stated` · Priya · 2026-12-12
Batch lookups and the cache cut spend and run time for the current job straight away.
*addresses:* Q-new1
*meets:* <<A:R-new1>>, <<B:R-new2>>

**O-new2 — Build the stream first, since it is what the CRM asked for.**
`stated` · Kenji · 2026-12-12
*addresses:* Q-new1
*meets:* <<A:R-new2>>

**I-new1 — Batch lookups and the cache together are estimated at 3 engineer-weeks; the stream at 7.**
`stated` · Devon · 2026-12-12

**RK-new1 — Building the stream before the cache would double vendor spend for the stream's duplicate lookups.**
`derived` · from <<C:I-new4>>, <<G:RK-new2>> · 2026-12-12
*threatens:* O-new2

**A-new1 — The team has two engineers for this from January to March.**
`assumed` · - · 2026-12-12
Pending the January staffing plan.
*narrows:* Q-new1

**Q-new2 — Does the shared normalization library need to ship before the cache?**
`stated` · Sam · 2026-12-12
*rests on:* <<C:O-new5>>

**I-new2 — 4% of last month's records would get a different cache key under signup's rules than under the CRM's.**
`discovered` · warehouse query normalize_mismatch.sql · 2026-12-13
*narrows:* Q-new2

**O-new3 — Ship the cache with the pipeline's own normalization, and move signup and CRM to the shared library later.**
`stated` · Devon · 2026-12-13
*addresses:* Q-new2

**RK-new2 — Until signup and CRM share the library, 4% of records may be looked up twice.**
`derived` · from I-new2, O-new3 · 2026-12-13
*threatens:* O-new3

**Q-new3 — What would make us abandon the stream and keep batch only?**
`stated` · Ana · 2026-12-13

**I-new3 — The CRM can show a placeholder "enrichment pending" for records not yet enriched.**
`discovered` · crm-sync/fields.ts, enrichment_status · 2026-12-13

**O-new4 — Keep batch only and show "enrichment pending" in the CRM until the next morning.**
`stated` · Ana · 2026-12-13
*addresses:* Q-new3
*fails:* <<A:R-new2>>

**I-new4 — In a trial week, sales reps opened 38% of new-customer records within the first hour.**
`discovered` · CRM usage report, week of 2026-11-02 · 2026-12-13
*supports:* <<A:R-new2>>

**A-new2 — A shared rate limiter's outage would stop both pipelines' lookups at once.**
`assumed` · - · 2026-12-13
*rests on:* <<J:O-new4>>

**O-new5 — Give each pipeline a fixed share of the cap: 450 for the batch and 150 for the stream, with no shared limiter.**
`stated` · Marco · 2026-12-13
*addresses:* <<J:Q-new2>>
*meets:* <<B:R-new1>>

**I-new5 — The stream at peak needs about 40 lookups a minute in batches of 50.**
`derived` · from <<J:I-new4>>, <<A:I-new2>> · 2026-12-13
*supports:* O-new5
"""),
("M", True, """**R-new1 — The rebuilt pipeline should be in production by the end of March 2027.**
`stated` · Priya · 2026-12-14
*priority:* should · 2026-12-14 · Priya: the budget review is in April; a later date needs a reason.

**Q-new1 — What does the CRM show when a lookup fails permanently?**
`stated` · Kenji · 2026-12-14

**O-new1 — Show "enrichment failed" with the reason, and let a sales rep request a retry.**
`stated` · Kenji · 2026-12-14
*addresses:* Q-new1

**O-new2 — Leave the fields empty and retry in the next night's batch.**
`stated` · Sam · 2026-12-14
*addresses:* Q-new1

**I-new1 — 0.8% of lookups fail permanently, nearly all for personal email addresses with no company.**
`discovered` · warehouse query lookup_failures.sql · 2026-12-14
*narrows:* Q-new1

**O-new3 — Skip lookups for personal email domains entirely.**
`derived` · from I-new1 · 2026-12-14
*addresses:* Q-new1
*meets:* <<B:R-new2>>

**RK-new1 — A list of personal email domains will miss some, and catch some small companies' own domains.**
`stated` · Ana · 2026-12-14
*threatens:* O-new3

**Q-new2 — Is a request from a sales rep to retry a lookup a customer-facing request under the no-wait rule?**
`stated` · Devon · 2026-12-14
*rests on:* <<A:R-new4>>, O-new1

**I-new2 — The vendor's batch endpoint answers in 1.2 seconds at the median and 4 seconds at the 99th percentile.**
`discovered` · vendor status page, latency, 2026-11 · 2026-12-14

**O-new4 — Queue a rep's retry request and answer it asynchronously, so no request waits on the vendor.**
`derived` · from <<A:R-new4>>, O-new1 · 2026-12-14
*addresses:* Q-new2
*meets:* <<A:R-new4>>

**RK-new2 — The rebuild's 10 engineer-weeks leave no slack before the end of March with two engineers.**
`derived` · from <<L:I-new1>>, <<L:A-new1>> · 2026-12-14
*threatens:* R-new1
"""),
("N", True, """**Q-new1 — What happens when the vendor is down for a whole night?**
`stated` · Lena · 2026-12-14

**I-new1 — The vendor had two outages longer than one hour in 2026: 3 hours in March and 90 minutes in September.**
`discovered` · vendor status page, incident history 2026 · 2026-12-14
*narrows:* Q-new1

**O-new1 — Contract a second vendor as a fallback for nights the primary is down.**
`stated` · Marco · 2026-12-14
*addresses:* Q-new1
*fails:* <<B:R-new2>>

**O-new2 — Deliver finance's file without enrichment for records the vendor could not look up, flagged, and enrich them the next night.**
`stated` · Tom · 2026-12-14
*addresses:* Q-new1
*meets:* <<A:R-new1>>

**I-new2 — Finance's import accepts rows with empty enrichment fields if the enrichment_status column says pending.**
`discovered` · finance-import/README.md, Optional fields · 2026-12-14
*supports:* O-new2

**I-new3 — A second vendor's quote was 0.55 cents a lookup with a 12-month minimum of 60,000 dollars.**
`discovered` · procurement ticket PROC-2291 · 2026-12-14
*narrows:* O-new1

**RK-new1 — Two vendors return different field values for the same company, so consumers would see enrichment change between nights.**
`stated` · Marco · 2026-12-14
*threatens:* O-new1

**Q-new2 — How is the pipeline tested before it replaces the nightly job?**
`stated` · Sam · 2026-12-14

**O-new3 — Replay a recorded night of signups through the new pipeline against a vendor sandbox, and diff the output with that night's file.**
`stated` · Sam · 2026-12-14
*addresses:* Q-new2

**I-new4 — The vendor's sandbox returns fixed fake data and does not rate-limit.**
`discovered` · vendor API docs, Sandbox · 2026-12-14
*narrows:* O-new3

**O-new4 — Record real vendor responses for one night and replay them from a local stub in tests.**
`derived` · from I-new4 · 2026-12-14
*addresses:* Q-new2

**RK-new2 — Recorded vendor responses are personal data and must not be stored in the test fixtures repository.**
`stated` · Ana · 2026-12-14
*threatens:* O-new4

**O-new5 — Keep recorded responses in the EU data bucket with a 30-day lifecycle, and load them in tests at run time.**
`stated` · Ana · 2026-12-14
*mitigates:* RK-new2
*addresses:* Q-new2
*meets:* <<F:R-new1>>, <<F:R-new2>>

**Q-new3 — Does the scoring step move into the stream as well?**
`stated` · Kenji · 2026-12-14

**I-new5 — Scoring reads the last 90 days of a customer's product usage, which a brand-new customer does not have.**
`discovered` · jobs/enrich/score.py, usage_features · 2026-12-14
*narrows:* Q-new3

**O-new6 — Score in the nightly batch only, and show the CRM an unscored record until then.**
`derived` · from I-new5 · 2026-12-14
*addresses:* Q-new3
*meets:* <<A:R-new4>>

**O-new7 — Score new customers in the stream with firmographic features only, and rescore them in the batch after 30 days.**
`stated` · Kenji · 2026-12-14
*addresses:* Q-new3
*meets:* <<A:R-new2>>

**I-new6 — A firmographic-only score agreed with the full score's tier for 81% of customers in a back-test.**
`discovered` · notebooks/score_backtest_2026-11.ipynb · 2026-12-14
*narrows:* O-new7

**RK-new3 — Sales may act on a firmographic score that later changes tier for one customer in five.**
`derived` · from I-new6 · 2026-12-14
*threatens:* O-new7

**Q-new4 — Is the vendor contract renewal, due in May 2027, a chance to change the rate cap?**
`stated` · Priya · 2026-12-14

**I-new7 — The vendor offers 1,200 requests a minute on its enterprise tier, for 15% more per lookup.**
`discovered` · vendor pricing page, Enterprise · 2026-12-14
*narrows:* Q-new4

**O-new8 — Stay on the current tier and rely on batching to stay under 600 requests a minute.**
`derived` · from I-new7, <<B:I-new3>> · 2026-12-14
*addresses:* Q-new4
*meets:* <<B:R-new2>>

**A-new1 — Batching keeps the pipeline under 100 requests a minute at today's volume.**
`assumed` · - · 2026-12-14
*rests on:* <<B:O-new1>>

**Q-new5 — Who signs off that the new pipeline's output matches the old one's?**
`stated` · Tom · 2026-12-14

**O-new9 — Finance signs off after the side-by-side weeks, from the nightly diff reports.**
`stated` · Tom · 2026-12-14
*addresses:* Q-new5
*rests on:* <<E:O-new1>>

**I-new8 — The old job's output differs between two runs of the same night in 0.2% of rows, because the vendor's data changes.**
`discovered` · replay of the 2026-11-18 run twice, diff report · 2026-12-14
*narrows:* O-new9

**O-new10 — Compare outputs on stable fields only, and report differences in vendor fields as information.**
`derived` · from I-new8 · 2026-12-14
*addresses:* Q-new5

**Q-new6 — Should the stream write to the CRM directly, or through the existing CRM sync job?**
`stated` · Kenji · 2026-12-14

**I-new9 — The CRM sync job runs every 15 minutes.**
`discovered` · crm-sync/schedule.yaml · 2026-12-14
*narrows:* Q-new6

**O-new11 — Write enriched fields to the CRM through its API from the stream.**
`stated` · Kenji · 2026-12-14
*addresses:* Q-new6
*meets:* <<A:R-new2>>

**O-new12 — Let the CRM sync job pick enriched fields up from the warehouse on its next run.**
`stated` · Sam · 2026-12-14
At most 15 minutes later, well inside the hour.
*addresses:* Q-new6
*meets:* <<A:R-new2>>

**I-new10 — The CRM API allows 100 writes a minute for our account.**
`discovered` · CRM admin console, API limits · 2026-12-14
*narrows:* O-new11

**RK-new4 — A signup spike above 100 a minute would back up direct CRM writes.**
`derived` · from I-new10, O-new11 · 2026-12-14
*threatens:* O-new11

**A-new2 — Signups do not exceed 100 a minute except during marketing launches.**
`assumed` · - · 2026-12-14
*narrows:* RK-new4

**Q-new7 — What is the stream's dead-letter policy for records that keep failing?**
`stated` · Lena · 2026-12-14

**O-new13 — After five failed attempts, park the record in a dead-letter table and let the nightly batch retry it.**
`stated` · Lena · 2026-12-14
*addresses:* Q-new7
*meets:* <<A:R-new4>>

**I-new11 — The data platform's other streams use a dead-letter table per stream, reviewed weekly.**
`discovered` · data-platform wiki page Streaming conventions · 2026-12-14
*supports:* O-new13
"""),
("P", True, """**Q-new1 — Where are the vendor API keys kept for the stream?**
`stated` · Lena · 2026-12-14

**I-new1 — The nightly job reads its vendor key from the secrets manager at start-up, and keys rotate every 90 days.**
`discovered` · jobs/enrich/settings.py, load_vendor_key · 2026-12-14
*narrows:* Q-new1

**O-new1 — Have the stream read the key from the secrets manager on start-up and on every 401 response.**
`derived` · from I-new1 · 2026-12-14
A long-running consumer would otherwise keep a rotated key.
*addresses:* Q-new1

**RK-new1 — A key rotation during the nightly run would fail every lookup after it, since the job reads the key only at start-up.**
`derived` · from I-new1 · 2026-12-14
*threatens:* <<A:R-new1>>

**O-new2 — Schedule key rotation for 10:00 on weekdays, away from the nightly window.**
`stated` · Lena · 2026-12-14
*mitigates:* RK-new1
*addresses:* Q-new1

**Q-new2 — How many stream workers are needed at peak?**
`stated` · Sam · 2026-12-14

**I-new2 — Peak signups reached 1,900 in one hour during the October launch.**
`discovered` · warehouse query signups_by_hour.sql · 2026-12-14
*narrows:* Q-new2

**O-new3 — Run 2 stream workers normally and scale to 6 on lag, with a ceiling of 6.**
`derived` · from I-new2 · 2026-12-14
*addresses:* Q-new2

**A-new1 — One worker can enrich at least 400 records an hour with batch lookups.**
`assumed` · - · 2026-12-14
Not measured; based on the batch endpoint's latency.
*rests on:* <<M:I-new2>>

**Q-new3 — Does marketing's segment export come from the stream or the nightly batch?**
`stated` · Ana · 2026-12-14

**O-new4 — Build marketing's export from the warehouse table after the nightly batch, at 03:00.**
`stated` · Ana · 2026-12-14
*addresses:* Q-new3
*meets:* <<A:R-new3>>

**I-new3 — Marketing's current hand-built segment uses 7 of the enriched columns.**
`discovered` · marketing/segments/weekly_enriched.sql · 2026-12-14
*supports:* O-new4

**Q-new4 — Should the nightly batch keep its own copy of the vendor client, or share the stream's?**
`stated` · Sam · 2026-12-14

**O-new5 — Share one vendor client module between batch and stream, configured per pipeline.**
`stated` · Sam · 2026-12-14
One place to fix retries and key handling.
*addresses:* Q-new4

**O-new6 — Keep separate clients, so a change for the stream cannot break finance's nightly file.**
`stated` · Tom · 2026-12-14
*addresses:* Q-new4
*meets:* <<A:R-new1>>

**I-new4 — The batch and the stream would call the same two vendor endpoints with the same parameters.**
`derived` · from <<B:I-new3>>, <<J:O-new1>> · 2026-12-14
*supports:* O-new5
"""),
]

# Planted for the full check: an unrecorded contradiction (with D's I-new4: 41 million rows),
# an unconfirmed conclusion, and a meets link the option clearly fails.
PLANT = ("Z", False, """**I-new1 — The customers table in the warehouse holds about 4 million rows.**
`discovered` · data-platform wiki page Warehouse sizes · 2026-12-15
So a full re-enrichment is small.

**CN-new1 — The stream needs no rate limiter of its own.**
`discovered` · services/signup/events.py · 2026-12-15

**O-new1 — Look up each new customer synchronously in the signup request, before the welcome page is shown.**
`stated` · Kenji · 2026-12-15
Enriched data would be in the CRM within seconds.
*addresses:* <<A:Q-new2>>
*meets:* <<A:R-new4>>, <<A:R-new2>>
""")
