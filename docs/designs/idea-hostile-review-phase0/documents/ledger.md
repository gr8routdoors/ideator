# Ledger v2: moving the billing ledger to an event-sourced service

*   **Author:** Sam Okafor (Payments Platform)
*   **Reviewers:** Billing, Finance Engineering, SRE
*   **Status:** Draft for review
*   **Date:** 2026-12-10
*   **Tracking:** PAY-2291

---

## 1. Summary

The billing ledger is built today by a nightly batch job, `ledger-batch`, which
turns the day's charges, refunds, credits and adjustments into rows in the
`billing_ledger` table. Balances are therefore up to a day stale, corrections
need a re-run of the batch, and a failed run delays invoicing for every
merchant.

This document proposes replacing the batch with an event-sourced ledger
service. Every money movement becomes an immutable event in an append-only
event store; balances and the ledger table are projections built from those
events in near real time. We migrate with a period of dual writes, reconcile
the two ledgers continuously, cut over in phases behind a feature flag, and
decommission the batch once the new path has been stable for a month.

The headline outcomes:

| Outcome | Today | After Ledger v2 |
|---|---|---|
| Balance freshness | Up to 24 h | Under 5 s (p99) |
| Correcting an entry | Re-run the batch | Append a compensating event |
| Failed processing | Blocks the whole night | Affects one partition |
| Audit trail | Row history only | Every event, kept 7 years |

---

## 2. Background and current state

### 2.1 How the ledger is built today

`ledger-batch` is a Python job that runs on the shared batch cluster. It starts
at 01:00 UTC every night and runs for about two and a half hours, so it
normally finishes around 03:30 UTC. On month-end nights it can run past
05:00 UTC.

Upstream services do not write the ledger themselves. Checkout, the refund
service, the credits service and the back-office adjustments tool each insert
a record into a staging table, `ledger_inbox`, as part of their own
transaction. The batch reads the day's `ledger_inbox` rows, validates them,
computes running balances, and inserts the results into `billing_ledger`.
`ledger-batch` is the only writer to `billing_ledger`; every other service
only reads it.

### 2.2 Volumes

| Measure | Value |
|---|---|
| Ledger entries per day (average) | 4.2 million |
| Ledger entries per day (month-end peak) | 7.9 million |
| Rows in `billing_ledger` | 9.6 billion |
| Size of `billing_ledger` on disk | 3.8 TB |
| Accounts with at least one entry | 11.3 million |

### 2.3 Readers of the ledger

*   **Invoicing** reads `billing_ledger` at 06:00 UTC to produce the day's
    invoices.
*   **Reporting** runs dashboards over a read replica.
*   **The finance warehouse** copies `billing_ledger` nightly for the close.
*   **Support tools** look up an account's recent entries.
*   **The Accounts service** computes the balances shown in the merchant
    dashboard from `billing_ledger`.

### 2.4 Why change now

Three problems drive this project.

1.  **Staleness.** Merchants see yesterday's balance. Support cannot answer
    "did my refund go through?" until the next morning.
2.  **Fragility.** One malformed row fails validation and stops the batch.
    In the last quarter the batch failed on nine nights, and each failure
    delayed invoicing by four hours on average.
3.  **Lost refunds.** The current batch loses roughly 0.3% of refunds each
    month: they reach `ledger_inbox` but never appear in `billing_ledger`.
    This is the main reason the project is funded this half rather than
    next year.

---

## 3. Goals and non-goals

### 3.1 Goals

*   Record every money movement as an immutable event at the moment it
    happens.
*   Serve account balances that are no more than a few seconds old.
*   Make a correction an appended event, never an update in place.
*   Keep a complete, replayable audit trail for the retention period
    Finance requires.
*   Migrate with no lost or duplicated entries and no invoicing downtime.

### 3.2 Non-goals

*   **Changing how the ledger's reporting consumers read it.** Invoicing,
    reporting, the finance warehouse and support tools keep querying
    `billing_ledger` exactly as they do today. This project does not touch
    them; only the Accounts service moves to the new balances.
*   **Merchant payouts.** The payout ledger is built by a separate job,
    `payout-batch`, and stays on it.
*   **Multi-currency balances.** Accounts keep one settlement currency.
*   **Replacing `ledger_inbox` for the back-office adjustments tool** in
    this phase; it will publish events through a thin adapter.

---

## 4. Requirements

| ID | Requirement | Priority |
|---|---|---|
| REQ-1 | Every ledger entry written by an upstream service appears in the new ledger exactly once | Must |
| REQ-2 | Account balance visible to readers within 5 seconds of the event (p99) | Must |
| REQ-3 | Ledger history is retained for 7 years (Finance policy FIN-12) | Must |
| REQ-4 | A correction is a new event; no event is ever changed or deleted | Must |
| REQ-5 | Invoicing at 06:00 UTC is never delayed by the migration | Must |
| REQ-6 | The new path can be switched off and the batch restored during the migration | Should |
| REQ-7 | Any event can be traced to the upstream request that caused it | Should |
| REQ-8 | Ledger writes add no more than 10 ms to the charge path (p99) | Should |
| REQ-9 | A single account's history can be replayed on demand | Could |

REQ-1 and REQ-4 together are the core of the design: exactly-once recording,
and append-only storage.

---

## 5. Architecture

### 5.1 Components

| Component | Role | Owner |
|---|---|---|
| `ledger-api` | Accepts ledger writes from upstream services; validates and appends events | Payments Platform |
| Event store | Kafka topic `ledger.events.v1`, 64 partitions keyed by account ID, plus a Postgres archive `ledger_events` | Payments Platform |
| `ledger-projector` | Consumes events and maintains `ledger_view` and `account_balance` | Payments Platform |
| `ledger-reconciler` | Compares the new ledger with `billing_ledger` during the migration | Payments Platform |
| Ledger Query API | Read API over the projections | Payments Platform |
| `ledger-batch` | Today's nightly job, kept running until decommission | Billing |

### 5.2 Write path

1.  An upstream service calls `ledger-api` with the entry and an
    `idempotency_key` it generates per business operation (for example
    `refund:{refund_id}`).
2.  `ledger-api` validates the entry against the account's state and the
    entry type's schema.
3.  `ledger-api` appends a `LedgerEntryRecorded` event to `ledger.events.v1`,
    keyed by account ID, and waits for the broker's acknowledgement from all
    in-sync replicas.
4.  `ledger-api` returns the event's ID and offset to the caller.

### 5.3 Read path

`ledger-projector` consumes `ledger.events.v1` in partition order, applies
each event to `account_balance` and appends a row to `ledger_view`. A separate
consumer, the archiver, writes every event into the Postgres table
`ledger_events`, which is the long-term store. The Ledger Query API reads
`ledger_view` and `account_balance`.

### 5.4 Why Kafka

We already run Kafka for checkout events, SRE supports it, and partitioning by
account gives us ordering per account, which is the only ordering the ledger
needs. A dedicated event-store product would be a new system to operate.

---

## 6. Event model and idempotency

### 6.1 Event schema

Every event carries the same envelope:

| Field | Type | Meaning |
|---|---|---|
| `event_id` | UUIDv7 | Unique ID, time-ordered |
| `account_id` | string | The account the entry belongs to |
| `entry_type` | enum | `charge`, `refund`, `credit`, `adjustment`, `reversal` |
| `amount` | integer | Signed amount in minor units (cents) |
| `currency` | ISO 4217 | The account's settlement currency |
| `occurred_at` | timestamp | When the business operation happened |
| `recorded_at` | timestamp | When `ledger-api` appended the event |
| `idempotency_key` | string | Caller-supplied key for the business operation |
| `source` | string | Upstream service name |
| `trace_id` | string | Request trace, for REQ-7 |
| `caused_by` | UUID, optional | The event a reversal or adjustment corrects |

### 6.2 Corrections

A correction is a `reversal` event that cancels a previous event (its
`caused_by` names it), optionally followed by a new event with the right
values. Nothing is ever edited. The projector applies reversals like any
other event.

### 6.3 Idempotency

Upstream services retry. To meet REQ-1, `ledger-api` keeps a dedupe table,
`ledger_dedupe`, keyed by `idempotency_key`, holding the event ID that the key
produced. Before appending, `ledger-api` inserts the key; if it already
exists, it returns the stored event ID instead of appending again.

Because a retry can arrive at any time, including months later from a
replayed upstream queue, dedupe keys are kept forever: `ledger_dedupe` is never
pruned. At 4.2 million keys a day the table grows by about 1.5 billion rows a
year, which Postgres handles with monthly partitions.

The projector is also idempotent: it records the last applied offset per
partition in the same transaction as the projection update, so a restart
re-applies nothing.

---

## 7. Dual writes

### 7.1 Approach

For the migration window, every upstream service keeps inserting into
`ledger_inbox` as today and also calls `ledger-api`. The batch keeps building
`billing_ledger`; the new service builds `ledger_view`. The reconciler compares
them.

We considered a transactional outbox (write the event into an outbox table in
the upstream service's transaction, relay it to Kafka afterwards) and decided
against it. Synchronous dual writes add at most 3 ms to the charge path at
p99, which is well inside REQ-8's budget, and they avoid running an outbox
relay in four services.

### 7.2 Sequence

The dual-write sequence for a refund, as implemented in the refund service:

1.  The refund service opens its database transaction.
2.  It writes the refund row and the `ledger_inbox` row.
3.  It commits the transaction.
4.  It calls `ledger-api` with the same entry and the key `refund:{refund_id}`.
5.  `ledger-api` checks `ledger_dedupe`, appends the event, and waits for the
    broker's acknowledgement.
6.  `ledger-api` returns the event ID; the refund service logs it against the
    refund.
7.  At night, `ledger-batch` reads the `ledger_inbox` row and writes
    `billing_ledger` as before.
8.  `ledger-reconciler` later compares the two ledgers for the account.

Checkout, credits and the adjustments adapter follow the same sequence.

### 7.3 Feature flags

| Flag | Default | Effect |
|---|---|---|
| `ledger_v2_dual_write` | off | Upstream services call `ledger-api` after committing |
| `ledger_v2_read` | off | The Accounts service reads `account_balance` instead of `billing_ledger` |
| `ledger_v2_primary` | off | The new ledger is the source of truth; the batch stops writing |

Flags are per service and can be set per percentage of accounts.

---

## 8. Reconciliation

### 8.1 What is compared

`ledger-reconciler` compares, for each account, the entries and the balance of
the new ledger with those of `billing_ledger`. It runs once a day, at
07:00 UTC, after the batch and invoicing have finished, over the previous
day's entries.

For each account it computes:

*   the count of entries per entry type in each ledger;
*   `SUM(amount)` over the account's events in `ledger_events`;
*   `SUM(amount)` over the account's rows in `billing_ledger`, which stores
    amounts as `numeric(12,2)` in the currency's major unit (dollars, euros);
*   the difference between the two sums.

An account is in **drift** when the counts differ or when the sums differ by
more than 1.00. The run's drift rate is drifted accounts over accounts with
activity that day.

### 8.2 Why once a day

Running the comparison once a day keeps it off the database during business
hours. Finance has confirmed that a reconciliation lag of up to a day is
acceptable for the duration of the migration, so there is no need for a
continuous comparison.

### 8.3 Handling drift

| Drift rate | Action |
|---|---|
| 0 | None |
| Below 0.01% | Ticket to Payments Platform, fixed within the week |
| 0.01% to 0.1% | Page the ledger on-call; pause advancing the cut-over |
| Above 0.1% | Page; turn `ledger_v2_read` off for all accounts |

Each drifted account is listed with both ledgers' entries side by side, so the
on-call engineer can see which events are missing or duplicated.

---

## 9. Cut-over plan

### 9.1 Phases

| Phase | What changes | Accounts | Duration |
|---|---|---|---|
| 0 | `ledger-api`, projector and reconciler deployed; no traffic | none | 1 week |
| 1 | Dual writes on (`ledger_v2_dual_write`) | 1%, then 10%, then 100% | 3 weeks |
| 2 | The Accounts service reads balances from `account_balance` (`ledger_v2_read`) | 1%, then 10%, then 100% | 2 weeks |
| 3 | The new ledger becomes primary (`ledger_v2_primary`); the batch stops writing `billing_ledger` for those accounts | 10%, then 50%, then 100% | 3 weeks |
| 4 | Decommission | all | 1 week |

### 9.2 Phase 3 in detail

Phase 3 is the real cut-over. For accounts in the phase, `ledger-projector`
also writes their rows into `billing_ledger`, in the batch's format, so that
readers who still query `billing_ledger` see the same rows they did before.
The batch skips those accounts.

Before phase 3 starts, the refund service's direct inserts into
`billing_ledger` must be switched off, or refunds for accounts in the phase
would be written twice: once by the refund service and once by the projector.

The switch for each step of phase 3 happens at 02:00 UTC on a weekday, once
the night's batch has completed, so that no batch run overlaps the switch.
The on-call engineer runs the step from the runbook and watches the
reconciler's next run.

### 9.3 Phase 4: decommission

Once every account has been primary on the new ledger for a full month:

1.  Stop `ledger-batch` and remove its schedule.
2.  Move invoicing, reporting, the finance warehouse and support tools from
    `billing_ledger` to the Ledger Query API.
3.  Drop `billing_ledger` and `ledger_inbox`.
4.  Remove the three feature flags.

### 9.4 Cut-over sequence for one step

The sequence the on-call engineer follows for one step of phase 3:

1.  Confirm the last reconciler run shows no drift for the accounts in the
    step.
2.  Set `ledger_v2_primary` for the step's percentage.
3.  The projector starts writing `billing_ledger` rows for those accounts.
4.  The batch, on its next run, reads the flag and skips those accounts.
5.  Invoicing at 06:00 reads `billing_ledger` as usual.
6.  The reconciler at 07:00 compares the projector's rows with the events.
7.  The engineer records the result in PAY-2291.

---

## 10. Backfill and retention

### 10.1 Backfill

The new ledger must hold history from before dual writes started, so that
REQ-3 and REQ-9 hold from day one. We backfill `ledger_events` from
`billing_ledger`: each historical row becomes a `LedgerEntryRecorded` event
with `source = "backfill"`.

The backfill copies `billing_ledger` into the archive database with Postgres
logical replication, then converts rows to events there. Logical replication
carries sequence values to the subscriber along with the rows, so the
`billing_ledger.id` sequence stays aligned on both sides and the converted
events can keep the original IDs in their `trace_id` without a lookup table.

The backfill runs during phase 0 and takes about ten days at the current
copy rate.

### 10.2 Retention

| Data | Kept | Where |
|---|---|---|
| Events (`ledger_events`) | 7 years | Postgres archive, monthly partitions |
| Kafka topic `ledger.events.v1` | 14 days | Kafka |
| `ledger_view` | 2 years | Postgres |
| `account_balance` | current only | Postgres |
| `ledger_dedupe` keys | 7 days | Postgres |

Dedupe keys expire after 7 days to keep `ledger_dedupe` small; older keys are
dropped by a nightly job. Events older than 7 years are moved to cold storage
and then deleted, as FIN-12 allows.

### 10.3 Storage estimate

At about 1 KB per event, 4.2 million events a day is about 4.2 GB a day, or
about 1.5 TB a year: roughly 10.7 TB over seven years, before compression.

---

## 11. Rollback

Rolling back a phase of the migration is a flag change:

| Phase | Rollback | Time to roll back | Data effect |
|---|---|---|---|
| 1 | Turn `ledger_v2_dual_write` off | Minutes | Events stop; the batch was always authoritative |
| 2 | Turn `ledger_v2_read` off | Minutes | The Accounts service goes back to `billing_ledger` |
| 3 | Turn `ledger_v2_primary` off for the affected accounts | One batch run | The batch resumes those accounts from `ledger_inbox` |

During phase 3, rolling back an account means the batch rebuilds its rows from
`ledger_inbox`, which still receives every entry. The projector's rows for that
account are deleted first, so the batch does not write them twice.

---

## 12. Operations and on-call

### 12.1 Ownership

Payments Platform owns `ledger-api`, the projector, the event store and the
Ledger Query API. Billing keeps owning `ledger-batch` until phase 4.

### 12.2 On-call

The ledger on-call rotation is the Payments Platform rotation: six engineers,
one week each. During phases 1 to 3 a second engineer from Billing is
secondary.

### 12.3 Alerts

| Alert | Condition | Severity |
|---|---|---|
| `ledger-api` error rate | Above 0.5% for 5 minutes | Page |
| `ledger-api` latency | p99 above 10 ms for 10 minutes | Page |
| Projector lag | Behind the topic by more than 5 s for 5 minutes | Page |
| Archiver lag | More than 1 hour behind | Ticket |
| Drift | `ledger-auditor` reports drift above 0.01% | Page |
| Batch overlap | `ledger-batch` still running at 05:30 UTC | Ticket |

### 12.4 Runbooks

*   **Projector stuck:** restart the consumer; it resumes from its stored
    offsets.
*   **Drift page:** open the `ledger-auditor` report for the run, find the
    accounts, and compare the events with the batch rows.
*   **Poison event:** the projector moves an event it cannot apply to
    `ledger.events.dlq` after three attempts and pages.

---

## 13. Capacity and cost

### 13.1 Throughput

Our average of 4.2 million entries a day is about 486 events per second.
Traffic peaks at about three times the average in the European afternoon, so
we size for 1,500 events per second, with headroom.

| Component | Sizing at 1,500 events/s |
|---|---|
| Kafka | 6 brokers, replication factor 3 |
| `ledger-api` | 12 pods |
| `ledger-projector` | 16 consumers (64 partitions) |
| Postgres archive | 1 primary, 2 replicas, 16 vCPU each |

### 13.2 Cost

| Item | Monthly cost |
|---|---|
| Kafka (6 brokers) | $9,800 |
| `ledger-api` and projector pods | $3,100 |
| Postgres archive | $6,400 |
| Storage growth (1.5 TB a year) | $250, rising |
| **Total** | **about $19,550** |

The batch cluster share we give up at phase 4 is about $7,000 a month.

---

## 14. Risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Kafka cluster outage stops all ledger writes | Low | High | Multi-AZ brokers, replication factor 3 |
| Projector bug corrupts balances | Medium | High | Rebuild projections from events; reconciliation catches drift |
| Reconciler false positives during rounding changes | Medium | Low | Tolerance of 1.00 per account |
| Hot accounts overload one partition | Medium | Medium | Monitor partition skew; large merchants may need sub-keys later |
| Backfill takes longer than phase 0 | Medium | Medium | Start backfill early; phase 1 can begin before it ends |
| Upstream teams miss the dual-write deadline | Medium | Medium | Adapter library maintained by Payments Platform |

---

## 15. Timeline

| Weeks | Work |
|---|---|
| 1–4 | Build `ledger-api`, projector, archiver; event schema review |
| 5 | Phase 0: deploy, start backfill |
| 6–8 | Phase 1: dual writes |
| 9–10 | Phase 2: reads; payout ledger onto the event store (stretch) |
| 11–13 | Phase 3: cut-over |
| 14–17 | Stable month |
| 18 | Phase 4: decommission |

---

## 16. Open questions

1.  Should hot merchant accounts get a sub-key so a single account cannot
    saturate a partition?
2.  Do we expose the Ledger Query API to merchants directly, or only to
    internal services?
3.  Should `ledger_view` keep two years, or should support tools read older
    history from `ledger_events`?
4.  Who signs off on FIN-12 compliance for the cold-storage tier?

---

## 17. Decision log

| Date | Decision | Why |
|---|---|---|
| 2026-11-20 | Kafka as the event store, with a Postgres archive | Already operated; per-account ordering is enough |
| 2026-11-24 | Synchronous dual writes, no outbox | 3 ms overhead; no relay to run in four services |
| 2026-11-27 | Reconcile once a day at 07:00 UTC | Finance accepts a day of lag; keeps load off business hours |
| 2026-12-01 | Cut over in four phases behind three flags | Small steps; the flags give a quick way back |
| 2026-12-03 | Backfill with logical replication | IDs stay aligned without a lookup table |
| 2026-12-05 | Dedupe keys kept 7 days | Keeps `ledger_dedupe` small |
| 2026-12-08 | Size for 1,500 events/s | Three times the average rate, with headroom |
