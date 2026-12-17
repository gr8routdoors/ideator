---
id: "IMPORT-002"
target: "IDEA-001"
title: "Ledger v2: moving the billing ledger to an event-sourced service"
created: "2026-12-17"
updated: "2026-12-17"
sources: []
target_digest: "83be2f424ef36802ef74912d295e2a7ea10a6fe8a64130928ad5010124fc5f93"
last_used: {"R": 0, "A": 0, "Q": 0, "O": 0, "I": 0, "CN": 0, "RK": 0, "FL": 31, "C": 0}
review: "hostile"
---

# IMPORT-002 — Import into IDEA-001: Ledger v2: moving the billing ledger to an event-sourced service

Nothing in this file is in IDEA-001 yet. It is merged when the person approves it.

## Requirements

*(none yet)*

## Assumptions

*(none yet)*

## Open questions

*(none yet)*

## Options

*(none yet)*

## Insights

*(none yet)*

## Conclusions

*(none yet)*

## Risks

*(none yet)*

## Flaws

**FL-new1 — contradiction: O-6 keeps dedupe keys forever; O-17 drops them after 7 days**
`reviewed` · hostile reviewer · 2026-12-17
O-6 (ledger.md lines 210–212, "ledger_dedupe is never pruned") and I-17 say keys are kept forever, because I-15 says a retry can arrive months later. O-17 (lines 387–390, decision log 2026-12-05) expires keys after 7 days. Under O-17, a replayed retry older than 7 days is appended a second time, which breaks R-1, the requirement that every entry appears exactly once. Settle which retention holds and how R-1 survives late retries.
*targets:* O-6, O-17

**FL-new2 — contradiction: R-10 assumes the refund service inserts into billing_ledger; I-2 says only the batch writes it**
`reviewed` · hostile reviewer · 2026-12-17
I-2 (lines 46–52) says ledger-batch is the only writer to billing_ledger and every upstream service only inserts into ledger_inbox. R-10 (lines 327–329) requires switching off "the refund service's direct inserts into billing_ledger", which per I-2 do not exist. Find out whether such inserts exist. If they do, I-2 is wrong and the batch double-counts refunds today.
*targets:* R-10, I-2

**FL-new3 — contradiction: The non-goal says readers of billing_ledger are untouched; phase 4 moves them and drops the table**
`reviewed` · hostile reviewer · 2026-12-17
R-11 (lines 104–107) says invoicing, reporting, the finance warehouse and support tools "keep querying billing_ledger exactly as they do today. This project does not touch them". O-15 (lines 341–343) moves exactly these readers to the Ledger Query API and drops billing_ledger. Settle whether phase 4 is in scope.
*targets:* R-11, O-15

**FL-new4 — contradiction: R-4 says no event is ever deleted; O-18 deletes events older than 7 years**
`reviewed` · hostile reviewer · 2026-12-17
R-4 (line 123, Must) says "no event is ever changed or deleted". O-18 (lines 390–391) moves events older than 7 years to cold storage "and then deleted". Narrow R-4 to the retention period, or drop the deletion.
*targets:* R-4, O-18

**FL-new5 — error: 4.2 million a day is about 48.6 events/s, not 486, so sizing is about 10 times too high**
`reviewed` · hostile reviewer · 2026-12-17
4,200,000 / 86,400 s = 48.6/s. I-7 (line 455) is off by a factor of ten. O-22 sizes for 1,500/s as "three times the average", but three times 48.6 is about 146/s, and even the month-end peak of 7.9M/day (I-3) is about 91/s. The broker, pod and archive counts in O-22, and the $19,550 a month cost in I-12, rest on the wrong rate. Redo the sizing and the cost.
*targets:* I-7, O-22

**FL-new6 — error: The reconciler compares a sum in cents with a sum in dollars, so nearly every account shows drift**
`reviewed` · hostile reviewer · 2026-12-17
O-4 (line 187) stores amount as an integer in minor units (cents). O-10 (lines 278–281) compares SUM(amount) over ledger_events with SUM(amount) over billing_ledger, which is numeric(12,2) in major units, and gives no conversion. Any account with more than about one dollar of activity then differs by more than 1.00 and counts as drift, which triggers O-11's "turn ledger_v2_read off". State the conversion, and the unit of the 1.00 tolerance.
*targets:* O-10, O-4

**FL-new7 — error: O-14 switches at 02:00 UTC once the batch has completed, but I-1 has the batch running until about 03:30**
`reviewed` · hostile reviewer · 2026-12-17
I-1 (lines 41–44) says the batch starts at 01:00, normally finishes around 03:30 and can run past 05:00 on month-end nights. O-14 (lines 331–332) puts the switch at 02:00 "once the night's batch has completed, so that no batch run overlaps the switch". At 02:00 the batch is mid-run. The batch and the projector (O-13, O-25 step 3) can then both write billing_ledger rows for the step's accounts, and invoicing reads those rows at 06:00. Fix the time, or gate the switch on the batch actually finishing.
*targets:* O-14, I-1

**FL-new8 — error: Postgres logical replication does not carry sequence values to the subscriber**
`reviewed` · hostile reviewer · 2026-12-17
I-8 (lines 371–374) says logical replication carries sequence values, so billing_ledger.id stays aligned. PostgreSQL's documented restrictions on logical replication say sequence data is not replicated. O-16 rests on I-8, and the decision log (line 527) gives "IDs stay aligned without a lookup table" as the reason for choosing this backfill. Check this against the Postgres version in use. Note that the copied rows already carry their id values, so sequence alignment may not be needed at all.
*targets:* I-8, O-16

**FL-new9 — inconsistency: Key insert before append can return an event ID that was never written**
`reviewed` · hostile reviewer · 2026-12-17
O-6 says ledger-api inserts the key first and returns the stored event ID if the key exists. O-3 says it then appends and waits for all in-sync replicas. If the append fails after the key is inserted (RK-1 is a Kafka outage), a retry finds the key and gets "success" for an event that does not exist. The entry is lost, against R-1. Say whether the key insert and the append are atomic, or how a failed append clears the key.
*targets:* O-6, O-3

**FL-new10 — gap: Dual writes after commit lose the event when the ledger-api call fails or the caller crashes**
`reviewed` · hostile reviewer · 2026-12-17
O-8 (lines 240–246) commits the upstream transaction first, then calls ledger-api, and uses no outbox. If ledger-api is down (RK-1) or the service crashes between step 3 and step 4, the entry is in ledger_inbox but never becomes an event. Nothing retries it. After phase 3 the batch skips the account, so the entry is missing from both ledgers. Say what retries the call, or how the gap is detected and repaired.
*targets:* O-8, R-1

**FL-new11 — gap: Entries between the batch's cut-off and the switch are written by neither batch nor projector**
`reviewed` · hostile reviewer · 2026-12-17
The batch processes the previous day's ledger_inbox rows (I-2). The switch happens after that run (O-14), and the projector writes billing_ledger rows from the switch onward (O-25 step 3). From the next run on, the batch skips the switched accounts (step 4). Entries for those accounts recorded between midnight and the switch are therefore written by neither, and never reach billing_ledger or invoicing. Define who writes the entries from the switch day.
*targets:* O-25, O-13, R-1

**FL-new12 — gap: Phase 3 rollback assumes the batch rebuilds all of an account's history in one run, but it processes one day**
`reviewed` · hostile reviewer · 2026-12-17
O-19 (lines 408–412) deletes the projector's rows and has "the batch rebuild" the account from ledger_inbox "in one batch run". I-2 says the batch reads only "the day's ledger_inbox rows". An account primary for days or weeks would lose every row since the switch except the last day's. The projector's rows are also deleted after invoicing has already used them. Define how the rebuild covers the whole primary period.
*targets:* O-19, I-2

**FL-new13 — gap: Backfill overlapping dual writes duplicates entries, and the backfill cut-off is undefined**
`reviewed` · hostile reviewer · 2026-12-17
RK-5 lets phase 1 start before the backfill ends. O-16 copies billing_ledger, which the batch keeps filling during phase 1. Entries dual-written as events (O-8) are then also backfilled from billing_ledger as "backfill" events with different keys. The new ledger holds them twice, against R-1. Define the backfill's cut-off point relative to the start of dual writes.
*targets:* O-16, R-1, RK-5

**FL-new14 — gap: The backfill copies billing_ledger, which misses the refunds the batch lost**
`reviewed` · hostile reviewer · 2026-12-17
I-6 says about 0.3% of refunds reach ledger_inbox but never reach billing_ledger. O-16 builds history only from billing_ledger. Those refunds are therefore missing from the new ledger, against R-1 ("every ledger entry written by an upstream service appears ... exactly once"). Say whether the backfill should also read ledger_inbox.
*targets:* O-16, I-6, R-1

**FL-new15 — inconsistency: The backfill takes ten days but must fit in a one-week phase 0, yet RK-5 rates overrun as medium**
`reviewed` · hostile reviewer · 2026-12-17
O-16 says the backfill "runs during phase 0 and takes about ten days". O-12 and O-24 give phase 0 one week (week 5). By the idea's own figures the overrun is certain, not of medium likelihood as RK-5 says. Settle the backfill window, or restate the risk.
*targets:* O-16, RK-5

**FL-new16 — inconsistency: Backfilled events put billing_ledger IDs in trace_id, which O-4 reserves for the request trace**
`reviewed` · hostile reviewer · 2026-12-17
O-4 defines trace_id as the "Request trace, for REQ-7". O-16 (line 374) stores the original billing_ledger IDs there. Backfilled events then cannot be traced to an upstream request, so R-7 ("any event") fails for all historical events, and trace_id holds two kinds of value. Settle a separate field, or narrow R-7.
*targets:* O-16, O-4

**FL-new17 — inconsistency: O-1 reconciles continuously; O-10 reconciles once a day**
`reviewed` · hostile reviewer · 2026-12-17
O-1 (line 23) says "reconcile the two ledgers continuously". O-10 and the decision log (2026-11-27) say once a day at 07:00, and I-9 says "no need for a continuous comparison". Settle which applies.
*targets:* O-1, O-10

**FL-new18 — inconsistency: Drift alerts and the runbook name ledger-auditor; the comparing component is ledger-reconciler**
`reviewed` · hostile reviewer · 2026-12-17
O-21 (lines 437, 444) pages on and opens "the ledger-auditor report". No ledger-auditor component exists; the components table and O-10 name ledger-reconciler. The drift page may be wired to a component nobody builds. Settle the name.
*targets:* O-21, O-10

**FL-new19 — inconsistency: A stretch goal moves the payout ledger, which a non-goal excludes**
`reviewed` · hostile reviewer · 2026-12-17
R-12 (lines 108–109) says the payout ledger "stays on" payout-batch. O-23 (line 500) moves it onto the event store in weeks 9–10. Settle whether payouts are in scope.
*targets:* R-12, O-23

**FL-new20 — inconsistency: Phase 4 drops ledger_inbox while R-14 keeps it for the adjustments tool**
`reviewed` · hostile reviewer · 2026-12-17
R-14 keeps ledger_inbox in use for the back-office adjustments tool "in this phase", and O-8 has the adjustments adapter still write ledger_inbox rows. O-15 drops ledger_inbox in phase 4 with no step that moves the tool off it, so the tool's inserts would fail. State what replaces the tool's inbox writes before the drop.
*targets:* R-14, O-15

**FL-new21 — gap: The above-0.1% drift action turns off ledger_v2_read, which does nothing in phase 3**
`reviewed` · hostile reviewer · 2026-12-17
In phase 3 the risk is in ledger_v2_primary: the projector writes the billing_ledger rows that invoicing reads. O-11's strongest action only moves Accounts service reads back to billing_ledger, which in phase 3 is fed by the same projector. Define the phase 3 action, for example turning ledger_v2_primary off.
*targets:* O-11, O-25

**FL-new22 — gap: Invoicing at 06:00 uses projector-written rows before the 07:00 reconciler has checked them**
`reviewed` · hostile reviewer · 2026-12-17
O-25 steps 5–6 run invoicing at 06:00 on rows the projector wrote, and the reconciler only at 07:00. A projector bug (RK-2) goes into the day's invoices before any check. Rollback (O-19) then deletes rows that invoices already used. Say how wrong invoices are prevented or corrected.
*targets:* O-25, R-5, RK-2

**FL-new23 — gap: In phase 3 the reconciler compares projector output with the same events, so it cannot catch projector bugs**
`reviewed` · hostile reviewer · 2026-12-17
RK-2's mitigation is "reconciliation catches drift". In phase 3 the billing_ledger rows for primary accounts are written by the projector from the events (O-13), and O-25 step 6 compares "the projector's rows with the events". The two sides are no longer independent, so a bug in event handling shows on both. Say what checks the projector once the batch stops.
*targets:* RK-2, O-10

**FL-new24 — gap: Drift caused by the batch's own losses has no handling and can stall the cut-over**
`reviewed` · hostile reviewer · 2026-12-17
I-6 says the batch loses about 0.3% of refunds each month. During phases 1–2 every lost refund shows as a count difference, so the account is in drift (O-10). O-11 pages and pauses the cut-over at 0.01% and turns reads off above 0.1%. Nothing tells drift caused by batch losses apart from drift caused by the new ledger. Define how known batch losses are classified.
*targets:* O-11, I-6

**FL-new25 — gap: A poison event moved to the DLQ breaks per-account ordering, and nothing replays it**
`reviewed` · hostile reviewer · 2026-12-17
O-26 applies events in partition order. O-28 moves an event it cannot apply to ledger.events.dlq and continues, so later events for the same account are applied without it. Balances and ledger_view are then wrong until someone acts, and nothing defines replaying the event or blocking the account. Define the DLQ recovery path and who owns it.
*targets:* O-28, O-26

**FL-new26 — unsupported: The at most 3 ms p99 overhead of dual writes has no measurement behind it**
`reviewed` · hostile reviewer · 2026-12-17
I-10 (lines 232–233) gives a firm figure with no benchmark or load test. O-8's claim to meet R-8 rests on it, and so does the decision log's reason for rejecting the outbox. Record the measurement, or demote I-10 to an assumption.
*targets:* I-10

**FL-new27 — unsupported: Finance has confirmed a day's reconciliation lag names no person and no record**
`reviewed` · hostile reviewer · 2026-12-17
I-9 (lines 289–292) is the reason O-10 reconciles daily and the reason for rejecting continuous comparison. Who in Finance confirmed it, and where, is not given. Record the confirmation, or demote I-9.
*targets:* I-9

**FL-new28 — unsupported: The 0.3% monthly refund-loss figure, the main reason for funding, has no source**
`reviewed` · hostile reviewer · 2026-12-17
I-6 (lines 83–86) states a measured rate and calls it "the main reason the project is funded". No measurement, query or report is cited. Link the evidence.
*targets:* I-6

**FL-new29 — unsupported: Nine failed nights last quarter with four-hour invoicing delays has no source**
`reviewed` · hostile reviewer · 2026-12-17
I-5 (lines 80–82) gives measured incident figures without citing incident records. They back the fragility argument. Link the incident data.
*targets:* I-5

**FL-new30 — unsupported: The volume figures that size the whole design have no source**
`reviewed` · hostile reviewer · 2026-12-17
I-3 (lines 56–62) gives 4.2M/7.9M entries a day, 9.6B rows and 3.8 TB with no query or dashboard cited. I-7, I-11, I-17, O-22 and I-12 are all derived from them. The peak factor of "about three times the average" in O-22 (line 456) is likewise unsourced. Link the measurements.
*targets:* I-3

**FL-new31 — gap: The archive storage estimate leaves out the 9.6 billion backfilled events**
`reviewed` · hostile reviewer · 2026-12-17
I-11 counts only new events: 4.2 GB a day, 10.7 TB over 7 years. O-16 loads all 9.6B historical rows into ledger_events, which at I-11's 1 KB per event is about 9.6 TB more on day one. That roughly doubles the archive, and its sizing (O-22) and cost (I-12) do not include it. Add the backfilled volume.
*targets:* I-11, O-16, O-22

## Changes to IDEA-001

*(none yet)*

## Effects

- New entries: FL-new1 → FL-1, FL-new2 → FL-2, FL-new3 → FL-3, FL-new4 → FL-4, FL-new5 → FL-5, FL-new6 → FL-6, FL-new7 → FL-7, FL-new8 → FL-8, FL-new9 → FL-9, FL-new10 → FL-10, FL-new11 → FL-11, FL-new12 → FL-12, FL-new13 → FL-13, FL-new14 → FL-14, FL-new15 → FL-15, FL-new16 → FL-16, FL-new17 → FL-17, FL-new18 → FL-18, FL-new19 → FL-19, FL-new20 → FL-20, FL-new21 → FL-21, FL-new22 → FL-22, FL-new23 → FL-23, FL-new24 → FL-24, FL-new25 → FL-25, FL-new26 → FL-26, FL-new27 → FL-27, FL-new28 → FL-28, FL-new29 → FL-29, FL-new30 → FL-30, FL-new31 → FL-31
- Changes: none
- Reopens: none
- Re-adds: none
- Set aside: none
- Flaws reopened: none
- Blocked: none
- Size after merge: 571 of 800 lines
