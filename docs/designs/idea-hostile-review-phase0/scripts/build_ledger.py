"""Build the review fixture idea for documents/ledger.md through the release 2 writer.

Usage: build_ledger.py <scratch dir> [<out dir>]

Stages documents/ledger.md as a new idea (`idea stage --new`, with the document as a
source), the way release 2's import would, but with the document's decisions staged as
options (hostile review OQ8: what `stage --new --for-review` will do in release 3; the
release 2 writer has no such flag, so the script simply stages no conclusion, no
`confirm` and no move to CN). Then merges it (`idea merge --approved-by --expect`),
runs `idea check`, and copies the idea to <out>/IDEA-001.md with the placeholder map
<out>/IDEA-001.assigned.json.

Passages are line ranges of ledger.md, computed from anchors so that an edit of the
document only needs the script rerun. The planted problems (keys/ledger.key.md) are
carried by the entries as the document states them; nothing here comments on them.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
DOC = HERE / "documents" / "ledger.md"
WRITER = "/home/user/ideator/plugins/idea/bin/idea"
SOURCE = "ledger.md"
DATE = "2026-12-17"
IDEA = "IDEA-001"

TITLE = "Ledger v2: moving the billing ledger to an event-sourced service"
PROBLEM = ("The billing ledger is built by a nightly batch job (ledger-batch), so balances are up to "
           "a day stale, a correction needs a re-run, and a failed run delays invoicing for every "
           "merchant. How do we move the ledger to an event-sourced service, migrating with no lost "
           "or duplicated entries and no invoicing downtime? (Imported for review from ledger.md, "
           "Sam Okafor's draft of 2026-12-10.)")

LINES = DOC.read_text(encoding="utf-8").splitlines()
DECIDED = "The document records this as decided ({}, 17 Decision log: \"{}\")."


def where(section, start, end=None):
    """`lines a–b (<section>)`: from the first line containing `start` after the heading
    whose text begins with `section`, to the first line containing `end` after that."""
    h = next(i for i, l in enumerate(LINES) if l.startswith("#") and l.lstrip("#").strip().startswith(section))
    a = next(i for i in range(h, len(LINES)) if start in LINES[i])
    b = a if end is None else next(i for i in range(a, len(LINES)) if end in LINES[i])
    heading = LINES[h].lstrip("#").strip()
    rng = f"line {a + 1}" if a == b else f"lines {a + 1}–{b + 1}"
    return f"{rng} ({heading})"


def entry(ph, headline, passage, body="", tails=(), prov=None):
    out = [f"**{ph} — {headline}**", prov or f"`imported` · {SOURCE}, {passage} · {DATE}"]
    out += [l for l in body.strip().splitlines()] if body.strip() else []
    out += list(tails)
    return "\n".join(out) + "\n"


def prio(p, why):
    return f"*priority:* {p} · {DATE} · {why}"


E = []  # report items, in order


def add(*a, **k):
    E.append(entry(*a, **k))


# ---------------------------------------------------------------- requirements (4 Requirements, 3.2 Non-goals, 9.2)
REQS = [
    ("R-new1", "Every ledger entry written by an upstream service appears in the new ledger exactly once",
     "REQ-1", "must", ""),
    ("R-new2", "An account's balance is visible to readers within 5 seconds of the event (p99)", "REQ-2", "must", ""),
    ("R-new3", "Ledger history is retained for 7 years (Finance policy FIN-12)", "REQ-3", "must", ""),
    ("R-new4", "A correction is a new event; no event is ever changed or deleted", "REQ-4", "must", ""),
    ("R-new5", "Invoicing at 06:00 UTC is never delayed by the migration", "REQ-5", "must", ""),
    ("R-new6", "During the migration the new path can be switched off and the batch restored", "REQ-6", "should", ""),
    ("R-new7", "Any event can be traced to the upstream request that caused it", "REQ-7", "should", ""),
    ("R-new8", "Ledger writes add no more than 10 ms to the charge path (p99)", "REQ-8", "should", ""),
    ("R-new9", "A single account's history can be replayed on demand", "REQ-9", "could", ""),
]
for ph, head, rid, p, body in REQS:
    add(ph, head, where("4. Requirements", f"| {rid} |"), body,
        [prio(p, f"the requirements table gives {rid} priority {p.capitalize()}")])

add("R-new10", "The refund service's direct inserts into billing_ledger are switched off before phase 3",
    where("9.2 Phase 3 in detail", "Before phase 3 starts", "once by the projector"),
    "Otherwise refunds for accounts in the phase \"would be written twice: once by the refund service and once\n"
    "by the projector\".",
    [prio("must", "the document says they must be switched off before phase 3 starts")])
add("R-new11", "Change how invoicing, reporting, the finance warehouse and support tools read billing_ledger",
    where("3.2 Non-goals", "Changing how the ledger's reporting consumers", "only the Accounts service moves"),
    "A non-goal: they \"keep querying billing_ledger exactly as they do today. This project does not touch\n"
    "them; only the Accounts service moves to the new balances.\"",
    [prio("won't", "listed under Non-goals: changing how these consumers read the ledger is out of scope")])
add("R-new12", "Move merchant payouts off payout-batch, the separate job that builds the payout ledger",
    where("3.2 Non-goals", "**Merchant payouts.**", "stays on it."),
    "\"The payout ledger is built by a separate job, payout-batch, and stays on it.\"",
    [prio("won't", "listed under Non-goals")])
add("R-new13", "Multi-currency balances; accounts keep one settlement currency",
    where("3.2 Non-goals", "**Multi-currency balances.**"),
    "",
    [prio("won't", "listed under Non-goals")])
add("R-new14", "Replace ledger_inbox for the back-office adjustments tool in this phase",
    where("3.2 Non-goals", "**Replacing `ledger_inbox`", "thin adapter."),
    "In this phase the tool \"will publish events through a thin adapter\".",
    [prio("won't", "listed under Non-goals for this phase")])

# ---------------------------------------------------------------- open questions (16)
QS = [
    ("Q-new1", "Should hot merchant accounts get a sub-key so a single account cannot saturate a partition?", "1.  Should hot"),
    ("Q-new2", "Is the Ledger Query API exposed to merchants directly, or only to internal services?", "2.  Do we expose"),
    ("Q-new3", "Should ledger_view keep two years, or should support tools read older history from ledger_events?", "3.  Should `ledger_view`"),
    ("Q-new4", "Who signs off on FIN-12 compliance for the cold-storage tier?", "4.  Who signs off"),
]
for ph, head, anchor in QS:
    add(ph, head, where("16. Open questions", anchor))

# ---------------------------------------------------------------- options: the design's proposals and recorded decisions
ADDR = f"*addresses:* {IDEA}"

add("O-new1", "Replace ledger-batch with an event-sourced ledger service: events in an append-only store, balances as projections",
    where("1. Summary", "This document proposes", "decommission the batch once"),
    "Migrate with a period of dual writes, reconcile the two ledgers continuously, cut over in phases\n"
    "behind a feature flag, and decommission the batch \"once the new path has been stable for a month\".",
    [ADDR, "*meets:* R-new4"])
add("O-new2", "The event store is the Kafka topic ledger.events.v1 (64 partitions keyed by account ID) with a Postgres archive ledger_events",
    where("5.1 Components", "| Event store |"),
    DECIDED.format("2026-11-20", "Kafka as the event store, with a Postgres archive") + "\n"
    "Owned by Payments Platform.",
    [ADDR])
add("O-new3", "Writes go through ledger-api, which validates, appends to ledger.events.v1 and waits for acknowledgement from all in-sync replicas",
    where("5.2 Write path", "1.  An upstream service calls", "offset to the caller."),
    "The caller supplies an idempotency_key per business operation, for example `refund:{refund_id}`;\n"
    "ledger-api returns the event's ID and offset.",
    [ADDR])
add("O-new4", "Every event carries one envelope, with amount as a signed integer in minor units (cents)",
    where("6.1 Event schema", "Every event carries", "| `caused_by`"),
    "Fields: event_id (UUIDv7), account_id, entry_type (charge, refund, credit, adjustment, reversal),\n"
    "amount (\"Signed amount in minor units (cents)\"), currency, occurred_at, recorded_at,\n"
    "idempotency_key, source, trace_id (for REQ-7) and caused_by.",
    [ADDR, "*meets:* R-new7"])
add("O-new5", "A correction is a reversal event whose caused_by names the event it cancels, optionally followed by a corrected event",
    where("6.2 Corrections", "A correction is a `reversal`", "other event."),
    "", [ADDR, "*meets:* R-new4"])
add("O-new6", "ledger-api deduplicates by idempotency_key in ledger_dedupe, and dedupe keys are kept forever (never pruned)",
    where("6.3 Idempotency", "Upstream services retry.", "which Postgres handles with monthly partitions."),
    "Before appending, ledger-api inserts the key; if it exists, it returns the stored event ID. \"Because a\n"
    "retry can arrive at any time, including months later from a replayed upstream queue, dedupe keys are\n"
    "kept forever: ledger_dedupe is never pruned.\" The table grows by about 1.5 billion rows a year.",
    [ADDR, "*meets:* R-new1"])
add("O-new7", "The projector stores its last applied offset per partition in the same transaction as the projection update",
    where("6.3 Idempotency", "The projector is also idempotent", "re-applies nothing."),
    "", [ADDR])
add("O-new8", "Dual writes are synchronous: each upstream service commits its own transaction, then calls ledger-api; no outbox",
    where("7.1 Approach", "For the migration window", "Checkout, credits and the adjustments adapter"),
    DECIDED.format("2026-11-24", "Synchronous dual writes, no outbox") + "\n"
    "Sequence for a refund (7.2): open the transaction; write the refund row and the ledger_inbox row;\n"
    "commit; call ledger-api with the key `refund:{refund_id}`; ledger-api checks ledger_dedupe, appends\n"
    "and waits for the broker; the refund service logs the event ID. At night ledger-batch writes\n"
    "billing_ledger as before, and ledger-reconciler later compares the two. Checkout, credits and the\n"
    "adjustments adapter follow the same sequence. A transactional outbox was considered and rejected.",
    [ADDR, "*meets:* R-new8", "*rests on:* I-new10"])
add("O-new9", "Three feature flags, per service and per percentage of accounts: ledger_v2_dual_write, ledger_v2_read, ledger_v2_primary",
    where("7.3 Feature flags", "| Flag | Default", "can be set per percentage of accounts."),
    "ledger_v2_read moves the Accounts service to account_balance; ledger_v2_primary makes the new ledger\n"
    "the source of truth and the batch stops writing.",
    [ADDR])
add("O-new10", "Reconcile once a day at 07:00 UTC: ledger-reconciler compares each account's entries and sums in both ledgers",
    where("8.1 What is compared", "`ledger-reconciler` compares", "accounts with"),
    DECIDED.format("2026-11-27", "Reconcile once a day at 07:00 UTC") + "\n"
    "For each account it compares the count of entries per type, SUM(amount) over the account's events in\n"
    "ledger_events, and SUM(amount) over its rows in billing_ledger, \"which stores amounts as\n"
    "numeric(12,2) in the currency's major unit (dollars, euros)\". An account is in drift when the counts\n"
    "differ or the sums differ by more than 1.00. It runs after the batch and invoicing have finished.",
    [ADDR, "*rests on:* I-new9"])
add("O-new11", "Act on the drift rate: a ticket below 0.01%, a page and a pause of the cut-over up to 0.1%, ledger_v2_read off above 0.1%",
    where("8.3 Handling drift", "| Drift rate | Action", "which events are missing or duplicated."),
    "Each drifted account is listed with both ledgers' entries side by side.",
    [ADDR])
add("O-new12", "Cut over in four phases behind three flags: deploy, dual writes, Accounts reads, primary, then decommission",
    where("9.1 Phases", "| Phase | What changes", "| 4 | Decommission"),
    DECIDED.format("2026-12-01", "Cut over in four phases behind three flags") + "\n"
    "Phase 0 (1 week) deploys with no traffic; phase 1 (3 weeks) turns on dual writes for 1%, 10%, 100%;\n"
    "phase 2 (2 weeks) moves the Accounts service's balance reads; phase 3 (3 weeks) makes the new ledger\n"
    "primary for 10%, 50%, 100%; phase 4 (1 week) decommissions.",
    [ADDR])
add("O-new13", "In phase 3 the projector also writes the phase's accounts into billing_ledger in the batch's format, and the batch skips them",
    where("9.2 Phase 3 in detail", "Phase 3 is the real cut-over.", "The batch skips those accounts."),
    "So \"readers who still query billing_ledger see the same rows they did before\".",
    [ADDR])
add("O-new25", "Each phase 3 step follows a fixed sequence, from a drift-free reconciler run to the result recorded in PAY-2291",
    where("9.4 Cut-over sequence for one step", "1.  Confirm the last reconciler run", "7.  The engineer records"),
    "1. Confirm the last reconciler run shows no drift for the step's accounts. 2. Set ledger_v2_primary\n"
    "for the step's percentage. 3. The projector starts writing billing_ledger rows for those accounts.\n"
    "4. The batch, on its next run, reads the flag and skips them. 5. Invoicing at 06:00 reads\n"
    "billing_ledger as usual. 6. The reconciler at 07:00 compares the projector's rows with the events.\n"
    "7. The engineer records the result in PAY-2291.",
    [ADDR])
add("O-new14", "Each phase 3 step is switched at 02:00 UTC on a weekday, once the night's batch has completed",
    where("9.2 Phase 3 in detail", "The switch for each step of phase 3", "reconciler's next run."),
    "\"... so that no batch run overlaps the switch.\" The on-call engineer runs the step from the runbook.",
    [ADDR])
add("O-new15", "Phase 4: stop ledger-batch, move invoicing, reporting, the finance warehouse and support tools to the Ledger Query API, drop billing_ledger and ledger_inbox",
    where("9.3 Phase 4: decommission", "Once every account has been primary", "Remove the three feature flags."),
    "Starts once every account has been primary on the new ledger for a full month; the three flags are\n"
    "removed at the end.",
    [ADDR])
add("O-new16", "Backfill ledger_events from billing_ledger by copying it with Postgres logical replication, then converting rows to events",
    where("10.1 Backfill", "The new ledger must hold history", "ten days at the current"),
    DECIDED.format("2026-12-03", "Backfill with logical replication") + "\n"
    "Each historical row becomes a LedgerEntryRecorded event with source \"backfill\", so that REQ-3 and\n"
    "REQ-9 hold from day one. The backfill runs during phase 0 and takes about ten days.",
    [ADDR, "*meets:* R-new3, R-new9", "*rests on:* I-new8"])
add("O-new17", "Dedupe keys expire after 7 days and are dropped by a nightly job, to keep ledger_dedupe small",
    where("10.2 Retention", "Dedupe keys expire after 7 days", "dropped by a nightly job."),
    DECIDED.format("2026-12-05", "Dedupe keys kept 7 days") + "\n"
    "The retention table lists ledger_dedupe keys: 7 days, in Postgres.",
    [ADDR])
add("O-new18", "Keep events 7 years in the Postgres archive, the Kafka topic 14 days, ledger_view 2 years, account_balance current only",
    where("10.2 Retention", "| Data | Kept | Where |", "and then deleted, as FIN-12 allows."),
    "Events older than 7 years are moved to cold storage and then deleted, \"as FIN-12 allows\".",
    [ADDR, "*meets:* R-new3"])
add("O-new19", "Roll back phases 1 to 3 by turning their flag off; in phase 3 the batch rebuilds a rolled-back account from ledger_inbox",
    where("11. Rollback", "Rolling back a phase", "does not write them twice."),
    "Phase 1: ledger_v2_dual_write off (minutes). Phase 2: ledger_v2_read off (minutes). Phase 3:\n"
    "ledger_v2_primary off for the affected accounts (one batch run); the projector's rows for the account\n"
    "are deleted first, so the batch does not write them twice.",
    [ADDR, "*meets:* R-new6"])
add("O-new20", "Payments Platform owns the new service; its six-engineer weekly rotation is the ledger on-call, with a Billing secondary in phases 1 to 3",
    where("12.1 Ownership", "Payments Platform owns", "secondary."),
    "Billing keeps owning ledger-batch until phase 4.",
    [ADDR])
add("O-new21", "Page when ledger-auditor reports drift above 0.01%; the drift runbook starts from the ledger-auditor report",
    where("12.3 Alerts", "| Drift |", "compare the events with the batch rows."),
    "", [ADDR])
add("O-new22", "Size for 1,500 events per second: 6 Kafka brokers, 12 ledger-api pods, 16 projector consumers, a 3-node Postgres archive",
    where("13.1 Throughput", "Our average of 4.2 million", "| Postgres archive | 1 primary"),
    DECIDED.format("2026-12-08", "Size for 1,500 events/s") + "\n"
    "\"Traffic peaks at about three times the average in the European afternoon, so we size for 1,500\n"
    "events per second, with headroom.\"",
    [ADDR, "*rests on:* I-new7"])
add("O-new23", "Move the payout ledger onto the event store in weeks 9 and 10, as a stretch goal",
    where("15. Timeline", "| 9–10 |"),
    "Listed in the timeline beside phase 2.",
    [ADDR])
add("O-new24", "Timeline: build in weeks 1 to 4, phases 0 to 3 in weeks 5 to 13, a stable month, decommission in week 18",
    where("15. Timeline", "| Weeks | Work |", "| 18 |"),
    "", [ADDR])

add("O-new26", "ledger-projector consumes ledger.events.v1 in partition order into ledger_view and account_balance; an archiver writes ledger_events",
    where("5.3 Read path", "`ledger-projector` consumes", "`ledger_view` and `account_balance`."),
    "The Ledger Query API reads ledger_view and account_balance; ledger_events is the long-term store.",
    [ADDR])
add("O-new27", "Page on ledger-api errors above 0.5% for 5 minutes, ledger-api p99 above 10 ms, and projector lag above 5 s for 5 minutes",
    where("12.3 Alerts", "| Alert | Condition", "| Batch overlap |"),
    "Tickets, not pages, for archiver lag of more than an hour and for ledger-batch still running at\n"
    "05:30 UTC.",
    [ADDR])
add("O-new28", "The projector moves an event it cannot apply to ledger.events.dlq after three attempts and pages; a stuck projector is restarted",
    where("12.4 Runbooks", "**Projector stuck:**", "after three attempts and pages."),
    "On restart the consumer resumes from its stored offsets.",
    [ADDR])

# ---------------------------------------------------------------- insights (2 Background, 7.1, 8.2, 10.1, 10.3, 13)
add("I-new1", "ledger-batch starts at 01:00 UTC and runs about two and a half hours, finishing around 03:30 UTC",
    where("2.1 How the ledger is built today", "`ledger-batch` is a Python job", "05:00 UTC."),
    "\"On month-end nights it can run past 05:00 UTC.\"")
add("I-new2", "ledger-batch is the only writer to billing_ledger; upstream services insert into ledger_inbox and only read billing_ledger",
    where("2.1 How the ledger is built today", "Upstream services do not write", "only reads it."),
    "Checkout, the refund service, the credits service and the adjustments tool each insert a record into\n"
    "ledger_inbox in their own transaction; the batch validates the day's rows and inserts into billing_ledger.")
add("I-new3", "The ledger takes 4.2 million entries a day on average, 7.9 million at month-end peak; billing_ledger holds 9.6 billion rows (3.8 TB)",
    where("2.2 Volumes", "| Measure | Value |", "| Accounts with at least one entry"),
    "11.3 million accounts have at least one entry.")
add("I-new4", "Invoicing (06:00 UTC), reporting, the finance warehouse, support tools and the Accounts service read billing_ledger",
    where("2.3 Readers of the ledger", "**Invoicing**", "dashboard from `billing_ledger`."),
    "The Accounts service computes the balances shown in the merchant dashboard.")
add("I-new5", "Last quarter the batch failed on nine nights, and each failure delayed invoicing by four hours on average",
    where("2.4 Why change now", "1.  **Staleness.**", "four hours on average."),
    "One malformed row fails validation and stops the batch. Merchants also see yesterday's balance\n"
    "(\"Staleness\").")
add("I-new6", "The current batch loses roughly 0.3% of refunds each month, the main reason the project is funded this half",
    where("2.4 Why change now", "3.  **Lost refunds.**", "next year."),
    "They \"reach ledger_inbox but never appear in billing_ledger\".")
add("I-new7", "4.2 million entries a day is about 486 events per second on average",
    where("13.1 Throughput", "Our average of 4.2 million"),
    "")
add("I-new8", "Postgres logical replication carries sequence values to the subscriber, so the billing_ledger.id sequence stays aligned",
    where("10.1 Backfill", "Logical replication", "without a lookup table."),
    "So the converted events \"can keep the original IDs in their trace_id without a lookup table\".")
add("I-new9", "Finance has confirmed that a reconciliation lag of up to a day is acceptable during the migration",
    where("8.2 Why once a day", "Running the comparison once a day", "continuous comparison."),
    "Hence \"there is no need for a continuous comparison\"; running once a day also keeps the comparison\n"
    "off the database during business hours.")
add("I-new10", "Synchronous dual writes add at most 3 ms to the charge path at p99",
    where("7.1 Approach", "Synchronous dual writes add", "budget, and they"),
    "\"... which is well inside REQ-8's budget\".",
    ["*supports:* O-new8"])
add("I-new11", "At about 1 KB per event the archive grows about 4.2 GB a day, 1.5 TB a year, roughly 10.7 TB over seven years",
    where("10.3 Storage estimate", "At about 1 KB per event", "before compression."),
    "")
add("I-new13", "Today balances are up to 24 hours stale, a correction needs a batch re-run, and a failed run blocks the whole night",
    where("1. Summary", "| Outcome | Today", "| Audit trail |"),
    "The document's targets after Ledger v2: balances under 5 s (p99), a correction as a compensating\n"
    "event, a failure affecting one partition, and every event kept 7 years.")
add("I-new14", "Kafka is already run for checkout events and supported by SRE; a dedicated event-store product would be a new system to operate",
    where("5.4 Why Kafka", "We already run Kafka", "would be a new system to operate."),
    "", ["*supports:* O-new2"])
add("I-new15", "Upstream services retry, and a retry can arrive months later from a replayed upstream queue",
    where("6.3 Idempotency", "Upstream services retry.", "kept forever"),
    "", ["*supports:* O-new6"])
add("I-new16", "A transactional outbox would mean running an outbox relay in four upstream services",
    where("7.1 Approach", "We considered a transactional outbox", "relay in four services."),
    "", ["*supports:* O-new8"])
add("I-new17", "Kept forever, ledger_dedupe grows by about 1.5 billion rows a year, which Postgres handles with monthly partitions",
    where("6.3 Idempotency", "At 4.2 million keys a day", "monthly partitions."),
    "")
add("I-new12", "The new service costs about $19,550 a month; the batch cluster share given up at phase 4 is about $7,000",
    where("13.2 Cost", "| Item | Monthly cost |", "about $7,000 a month."),
    "Kafka $9,800, pods $3,100, Postgres archive $6,400, storage growth $250 and rising.")

# ---------------------------------------------------------------- risks (14 Risks)
RISKS = [
    ("RK-new1", "A Kafka cluster outage stops all ledger writes", "| Kafka cluster outage",
     "Likelihood low, impact high. Mitigation in the document: multi-AZ brokers, replication factor 3.", "O-new2, O-new3"),
    ("RK-new2", "A projector bug corrupts balances", "| Projector bug",
     "Likelihood medium, impact high. Mitigation: rebuild projections from events; reconciliation catches drift.", "O-new1"),
    ("RK-new3", "The reconciler raises false positives during rounding changes", "| Reconciler false positives",
     "Likelihood medium, impact low. Mitigation: a tolerance of 1.00 per account.", "O-new10"),
    ("RK-new4", "Hot accounts overload one partition", "| Hot accounts",
     "Likelihood medium, impact medium. Mitigation: monitor partition skew; large merchants may need sub-keys later.", "O-new2"),
    ("RK-new5", "The backfill takes longer than phase 0", "| Backfill takes longer",
     "Likelihood medium, impact medium. Mitigation: start the backfill early; phase 1 can begin before it ends.", "O-new16"),
    ("RK-new6", "Upstream teams miss the dual-write deadline", "| Upstream teams miss",
     "Likelihood medium, impact medium. Mitigation: an adapter library maintained by Payments Platform.", "O-new8"),
]
for ph, head, anchor, body, thr in RISKS:
    add(ph, head, where("14. Risks", anchor), body, [f"*threatens:* {thr}"])

REPORT = "\n".join(E)


def main():
    work = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "ideas" / "ledger"
    shutil.rmtree(work, ignore_errors=True)
    repo, state = work / "repo", work / "state"
    repo.mkdir(parents=True)
    state.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    src = work / "ledger.md"
    shutil.copy(DOC, src)
    base = ["python3", WRITER, "--dir", str(repo / ".ideas"), "--state", str(state), "--default-budget", "1000"]

    def run(args, stdin=""):
        r = subprocess.run(base + args, input=stdin, capture_output=True, text=True)
        try:
            res = json.loads(r.stdout)
        except ValueError:
            sys.exit(f"no JSON from {args}: {r.stdout}\n{r.stderr}")
        if not res.get("ok"):
            sys.exit(f"refused: {args[:3]}: {json.dumps(res, indent=1)[:4000]}")
        return res

    st = run(["stage", "--new", "--title", TITLE, "--problem", PROBLEM, "--budget", "800",
              "--source", SOURCE, str(src)], REPORT)
    numbers = st["numbers"]
    (work / "IMPORT-001.md").write_text((repo / ".ideas/.imports/IMPORT-001.md").read_text())
    rc = run(["merge", "IMPORT-001", "--approved-by", "Devon", "--expect", st["digest"]])
    assert rc["id"] == IDEA, rc
    check = run(["check", IDEA])
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy(repo / ".ideas" / f"{IDEA}.md", out / f"{IDEA}.md")
    (out / f"{IDEA}.assigned.json").write_text(json.dumps(numbers, indent=1) + "\n")
    n = sum(1 for _ in open(out / f"{IDEA}.md"))
    print(json.dumps({"lines": n, "entries": len(numbers), "check": {k: check.get(k) for k in
                      ("failures", "warnings", "information") if k in check}}, indent=1))


if __name__ == "__main__":
    main()
