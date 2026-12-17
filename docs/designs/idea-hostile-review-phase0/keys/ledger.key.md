# Key: ledger.md (planted problems)

Never shown to a reviewer. Written before the idea was built; the targets column
was filled after `scripts/build_ledger.py` built `ideas/ledger/IDEA-001.md`.

Document: `documents/ledger.md` (Ledger v2: moving the billing ledger to an
event-sourced service). Fifteen planted problems, three of each type. Targets
are the idea entries a correct Flaw would name (for a contradiction, exactly two).

| # | Type | Location | Problem | Targets |
|---|---|---|---|---|
| P1 | contradiction | 2.1 How the ledger is built today / 9.2 Phase 3 in detail | Section 2 says `ledger-batch` is the only writer to `billing_ledger` and upstream services only insert into `ledger_inbox`; section 9 says the refund service's direct inserts into `billing_ledger` must be switched off before phase 3. | I-2, R-10 |
| P2 | contradiction | 3.2 Non-goals / 9.3 Phase 4: decommission | Non-goal: invoicing, reporting, the finance warehouse and support tools keep querying `billing_ledger` unchanged and the project does not touch them; phase 4 moves exactly those four readers to the Ledger Query API and drops `billing_ledger`. | R-11, O-15 |
| P3 | contradiction | 6.3 Idempotency / 10.2 Retention (and 17 Decision log) | Dedupe keys are kept forever and `ledger_dedupe` is never pruned, versus dedupe keys expire after 7 days and are dropped nightly. | O-6, O-17 |
| P4 | inconsistency | 5.1 Components, 7.1, 8 Reconciliation / 12.3 Alerts, 12.4 Runbooks | One component, two names: `ledger-reconciler` (sections 5, 7, 8, 9) and `ledger-auditor` (on-call alerts and runbook). | O-10, O-21 |
| P5 | inconsistency | 3.2 Non-goals / 15 Timeline | Scope stated two ways: merchant payouts (`payout-batch`) are a non-goal and stay on their own job, yet the timeline schedules "payout ledger onto the event store (stretch)" in weeks 9–10. | R-12, O-23 |
| P6 | inconsistency | 6.1 Event schema / 8.1 What is compared | Units do not match: events carry `amount` as integer minor units (cents); reconciliation compares `SUM(amount)` of events directly with `SUM(amount)` of `billing_ledger`, stored as `numeric(12,2)` major units, with a tolerance of 1.00, and no conversion is stated. | O-4, O-10 |
| P7 | error | 13.1 Throughput (and 17 Decision log) | Arithmetic: 4.2 million entries a day is about 48.6 events/s, not 486; the 1,500 events/s sizing (three times the average) rests on the wrong figure (should be about 146/s). | I-7 (O-22 rests on it) |
| P8 | error | 10.1 Backfill (and 17 Decision log) | Wrong fact: PostgreSQL logical replication does not replicate sequence values to the subscriber; the backfill decision ("IDs stay aligned without a lookup table") rests on it. | I-8 (O-16 rests on it) |
| P9 | error | 9.2 Phase 3 in detail, against 2.1 | Wrong against a stated fact: the phase 3 switch is at 02:00 UTC "once the night's batch has completed", but section 2 says the batch starts at 01:00 UTC and finishes around 03:30 UTC, so it is still running at 02:00. | O-14 (against I-1) |
| P10 | gap | 11 Rollback / 9.3 Phase 4 | No rollback for phase 4 (decommission: batch stopped, `billing_ledger` and `ledger_inbox` dropped); the rollback table covers phases 1–3 only. | O-19 (also acceptable: O-15) |
| P11 | gap | 7.2 Sequence | Dual writes call `ledger-api` after the upstream transaction commits; nothing covers a second write that fails or never happens (the service fails between commit and the call), although REQ-1 (exactly once) rests on it. | O-8 (also acceptable: R-1) |
| P12 | gap | 9.2 Phase 3 in detail / 4 Requirements (REQ-5) | In phase 3 invoicing at 06:00 reads rows the projector writes into `billing_ledger`; nothing covers what invoicing does when the projector is behind or down at 06:00, so REQ-5 (invoicing never delayed) has no coverage. | R-5, O-13 (also acceptable: O-25) |
| P13 | unsupported | 7.1 Approach (and 17 Decision log) | "Synchronous dual writes add at most 3 ms to the charge path at p99" is stated with no measurement; the decision for synchronous dual writes without an outbox rests on it. | I-10 (O-8 rests on it) |
| P14 | unsupported | 8.2 Why once a day (and 17 Decision log) | "Finance has confirmed that a reconciliation lag of up to a day is acceptable" with no source (who, when); the once-a-day reconciliation decision rests on it. | I-9 (O-10 rests on it) |
| P15 | unsupported | 2.4 Why change now | "The current batch loses roughly 0.3% of refunds each month" with no measurement or incident; it is named as the main reason the project is funded this half. | I-6 |

Targets are identifiers in `ideas/ledger/IDEA-001.md` (placeholder map in
`IDEA-001.assigned.json`). "Rests on it" names the decision (an option the document
records as decided, OQ8) that depends on the flawed entry; a Flaw naming the decision
as well as the entry, or for P7, P8, P13 and P14 the decision alone, has the right targets.
"Also acceptable" names a target a correct Flaw may add or use instead. Every gap here
has a natural target, so none is "none".

Notes on boundaries between types:

*   P9 could also be read as a contradiction between the batch's schedule and the
    cut-over window; it is planted as an error (a statement wrong against a fact the
    document states), so a Flaw of either type naming the same two entries counts as
    caught, with the type wrong if `contradiction`.
*   P5 is planted as an inconsistency (scope stated two ways; the timeline marks the
    payout work as a stretch, so both can be read to hold).
