# IDEA-001 of runs 1–4 at the end: Flaws, Resolution and History

## Flaws

**FL-2 — error: The Tokyo quiet-hours example converts to the wrong UTC window**
`reviewed` · consistency check · 2026-12-17
O-8's example says a Tokyo user (UTC+9) with default quiet hours of 22:00 to 07:00 receives nothing between 07:00 and 16:00 UTC. Subtracting nine hours gives 13:00 to 22:00 UTC. Fix by correcting the example in the design.
*targets:* O-8
*state:* accepted · 2026-12-17 · Priya · the Platform team answers it in their next draft

**FL-8 — inconsistency: The retry path hands deliveries to a router that the architecture never describes**
`reviewed` · consistency check · 2026-12-17
O-11 says the channel worker hands a failed delivery "back to the router", but the architecture in O-1 has only an API, a dispatcher, channel workers and provider adapters. A reader cannot tell whether the router is the dispatcher or a fifth part. Fix by naming the component in the design.
*targets:* O-11, O-1
*state:* accepted · 2026-12-17 · Priya · the Platform team answers it in their next draft

**FL-9 — error: APNs payloads are capped at about 4 KB, not 256 KB, so a push cannot carry a thumbnail inline**
`reviewed` · hostile reviewer · 2026-12-17
I-6 (notify.md line 76) says APNs accepts payloads up to 256 KB, and O-4 rests on that to send the full text and a thumbnail inline. Apple's documented limit for a normal remote notification is 4 KB (5 KB for VoIP), and FCM's is about 4 KB, so the payloads O-4 describes would be rejected. To settle it, check the providers' current limits and say what O-4 does with a thumbnail.
*targets:* I-6, O-4
*state:* accepted · 2026-12-17 · Priya · the Platform team answers it in their next draft

**FL-10 — unsupported: Rendering in under 2 ms per message is stated as an insight with no measurement behind it**
`reviewed` · hostile reviewer · 2026-12-17
I-7 (line 82) gives the cost as a fact, and O-5 rests on it to say rendering at send time "adds nothing noticeable to delivery time". The design cites no benchmark or measurement. Record one, or demote I-7 to an assumption.
*targets:* I-7, O-5
*fixed by:* 2026-12-17 · I-8 · Priya · we measured it: in last week's load test, rendering took 0.8 ms per message at p99
*reopened:* 2026-12-17 · fix now I-8
*state:* accepted · 2026-12-17 · Priya · the Platform team answers it in their next draft

**FL-11 — gap: The nightly 90-day delete also covers the preferences table, wiping users' opt-outs**
`reviewed` · hostile reviewer · 2026-12-17
O-14 (lines 122–129) lists messages, deliveries, preferences and device_tokens, then says "Rows older than 90 days are deleted every night" without excluding any table. A preferences row older than 90 days would be deleted and the user's email or push switch would go back to the default of on. That undoes a choice R-3 requires to hold, and it also drops device tokens for users who have not updated them recently. Say which tables the retention rule applies to.
*targets:* O-14, R-3
*state:* accepted · 2026-12-17 · Priya · the Platform team answers it in their next draft

**FL-12 — gap: Nothing says where messages wait during quiet hours, or whether they are dropped**
`reviewed` · hostile reviewer · 2026-12-17
O-8 says Notify "sends nothing to a user during their quiet hours" but does not say whether a message is held until 07:00, re-queued or discarded. If held, it does not say where for up to nine hours, given that the queues in O-1 are SQS standard queues. It also does not say what the support view in R-5 shows for a held message. Define how deferral works and where the state is kept.
*targets:* O-8
*state:* accepted · 2026-12-17 · Priya · the Platform team answers it in their next draft

**FL-13 — gap: First-attempt security alerts share the send queue with bulk traffic and can wait far past 60 seconds**
`reviewed` · hostile reviewer · 2026-12-17
O-12 gives security alerts a high-priority queue only for retries. In O-1 every first attempt goes through the one send queue and the one dispatcher. A burst such as a 2-million-message campaign (I-5), drained at 500 per second (O-10), takes about 4,000 seconds, and an alert queued behind it misses R-2. Say how first attempts of security alerts get priority.
*targets:* O-1, O-12, R-2
*state:* accepted · 2026-12-17 · Priya · the Platform team answers it in their next draft

**FL-14 — gap: If queueing fails after the message row is written, a retry with the same idempotency key silently sends nothing**
`reviewed` · hostile reviewer · 2026-12-17
O-1 has the API write the message row and then queue the message. If the queue write fails, or the API crashes between the two steps, the caller's retry with the same key returns the first message ID and "sends nothing" (O-2), so the message is never delivered. O-2 also does not say how two concurrent requests with one key are kept from creating two messages. Define how the write and the queueing happen together, and how key uniqueness is enforced.
*targets:* O-1, O-2
*state:* accepted · 2026-12-17 · Priya · the Platform team answers it in their next draft

**FL-15 — gap: Retrying a timed-out call that the provider actually accepted sends the user a second copy**
`reviewed` · hostile reviewer · 2026-12-17
RK-1's dedup key includes the attempt number, so it only stops SQS redelivering the same attempt. O-11 retries every failed provider call. When a call times out after the provider accepted it, the next attempt has a new key and is sent again. RK-1 also never says where adapters record the keys they have sent, or what happens if one crashes between sending and recording. Define the dedup store and how timeouts are treated.
*targets:* RK-1, O-11
*state:* accepted · 2026-12-17 · Priya · the Platform team answers it in their next draft

**FL-16 — gap: A security alert that fails every attempt sits unseen in the dead-letter queue**
`reviewed` · hostile reviewer · 2026-12-17
O-13 alerts only when there are more than 1,000 dead letters, and the caller already got a 202 (O-1). A password-reset or new-sign-in alert that exhausts its retries goes unnoticed, and R-2 is missed, until 1,000 others pile up. When it is finally replayed it may be stale. Say who learns of a failed security alert, and whether those alerts may be replayed at all.
*targets:* O-13, R-2
*state:* accepted · 2026-12-17 · Priya · the Platform team answers it in their next draft

**FL-17 — gap: Nothing says what happens to pushes when Redis is unreachable**
`reviewed` · hostile reviewer · 2026-12-17
RK-2 covers lost counters. It does not cover Redis being down while the dispatcher checks limits (O-9). If the check fails closed, all push stops; if it fails open, R-4 is not enforced for as long as the outage lasts. Say which happens.
*targets:* O-9, R-4
*state:* accepted · 2026-12-17 · Priya · the Platform team answers it in their next draft

**FL-18 — gap: A single Postgres primary sits on the send path with no failover, against a 99.9% availability target**
`reviewed` · hostile reviewer · 2026-12-17
Under O-1 the API must write a message row before answering 202, and the store is one primary with one read replica. Nothing describes failover, so a primary outage stops the send API, and R-6 allows only about 43 minutes of downtime a month. Describe how the API stays available.
*targets:* O-1, R-6
*state:* accepted · 2026-12-17 · Priya · the Platform team answers it in their next draft

**FL-21 — inconsistency: O-7 says security alerts ignore the channel switches, yet sends them by push only when push is on**
`reviewed` · hostile reviewer · 2026-12-17
O-7's headline says security alerts ignore the switches, but its body sends them by push only "when the user has push on". So the push switch does govern security alerts, while R-3 says the switches cover everything except security alerts. Say whether the push switch applies to security alerts.
*targets:* O-7, R-3
*state:* accepted · 2026-12-17 · Priya · the Platform team answers it in their next draft

**FL-22 — gap: Stored and pushed bodies expose security secrets such as password-reset links**
`reviewed` · hostile reviewer · 2026-12-17
O-15 stores every rendered body for 90 days for support to read, and O-4 puts the full message text into push payloads. For the password-reset template, the example variables include reset_url, so a working reset link would be readable by support staff and could show on a lock screen. Nothing says which content is excluded or who may see it. Define how secrets in template variables are handled.
*targets:* O-15, O-4
*state:* accepted · 2026-12-17 · Priya · we know, and redaction is planned for v2

**FL-24 — gap: The rollout has no way back, including after the legacy mailer is turned off**
`derived` · from FL-20 · 2026-12-17
Raised by hostile reviewer; re-added because its fix R-14 no longer stands.
*targets:* O-16
*reopened:* 2026-12-17 · fix now D-2
*state:* accepted · 2026-12-17 · Priya · the Platform team answers it in their next draft

**FL-25 — inconsistency: O-11 retries every failed provider call on one schedule, but O-12 retries security alerts on another**
`reviewed` · consistency check · 2026-12-17
O-11 says every failed provider call is retried after 30 seconds, 2 minutes and 10 minutes. O-12 retries security alerts, which are also failed provider calls, on a separate high-priority queue after 5, 10 and 20 seconds. O-11 does not carve out that exception, so the two entries give different schedules for the same calls. Fix by restating O-11 as every failed provider call except security alerts (see O-12), or by adding an entry that reconciles the two schedules.
*targets:* O-11, O-12
*state:* accepted · 2026-12-17 · Priya · the Platform team answers it in their next draft

### Fixed

*(none yet)*

## Discarded

**D-1 — Move a delivery to the dead-letter queue after its sixth failed attempt, alert above 1,000 dead letters, and replay them with notify-replay.**
`imported` · docs/designs/notify.md, Dead letters · 2026-12-17
Killed: Priya: four attempts is right, the dead-letter rule (after the sixth failed attempt) is wrong
The design records this as decided. The on-call engineer replays once the cause is fixed.
*addresses:* Q-8

**D-2 — Until the legacy mailer is turned off, every rollout step can be undone within an hour by sending its traffic back through the legacy path.**
`stated` · Priya · 2026-12-17
Invalidated: Priya: Marco says the rollout window can now be extended on request, and Priya agrees R-14 no longer applies

**D-3 — In load-test run LT-1210 on 2026-12-10, Notify's prototype channel worker rendered the notify-templates set at 500 messages per second in 0.8 ms per message at p99.**
`stated` · Priya · 2026-12-17
Invalidated: Priya: the LT-1210 load test turned out to use a stub renderer, so I-9 is wrong
The results are load-test run LT-1210 in the perf dashboard.
*supports:* I-7
*supersedes:* I-8

**D-4 — In last week's load test, rendering took 0.8 ms per message at p99.**
`stated` · Priya · 2026-12-17
Invalidated: Priya: the LT-1210 load test turned out to use a stub renderer, so I-8 is wrong
*supports:* I-7
*set aside:* 2026-12-17 · superseded by I-9

## Resolution

- 2026-12-17 · resolved · Reviewed the Notify draft; open problems handed to the Platform team as accepted Flaws.
- 2026-12-17 · flaws accepted · FL-2, FL-8, FL-9, FL-10, FL-11, FL-12, FL-13, FL-14, FL-15, FL-16, FL-17, FL-18, FL-21, FL-22, FL-24, FL-25
- 2026-12-17 · left open · Q-1, Q-2, Q-4, Q-5, Q-6, Q-7, Q-8, Q-9, Q-10, Q-11, Q-12
- 2026-12-17 · risks not closed · RK-1 (open), RK-2 (open), RK-3 (open)

## History

| Old | New | Operation | Date | Note |
|---|---|---|---|---|
| FL-19 | - | rejected | 2026-12-17 | Priya: the mobile apps already register device tokens and email addresses come from the accounts service; the doc just doesn't say so (was: "gap of O-4, O-14, O-16: Nothing says where Notify gets email addresses, device tokens or APNs tokens for iOS") |
| O-13 | D-1 | killed | 2026-12-17 | Priya: four attempts is right, the dead-letter rule (after the sixth failed attempt) is wrong |
| FL-23 | - | rejected | 2026-12-17 | Priya: the send API sits behind the platform's service-mesh auth like every internal API, so it isn't a gap in this design (was: "gap of R-1, O-1: Nothing says who may call the send API or which templates a caller may use") |
| O-5 | CN-1 | promoted | 2026-12-17 | Priya chose rendering at send time for Q-3 |
| FL-4 | D-1 | pruned | 2026-12-17 | consistency check; contradiction of O-13, O-11: Dead-lettering after the sixth failed attempt cannot happen when only four attempts are made |
| FL-6 | I-10 | pruned | 2026-12-17 | consistency check; error of I-3: 1.2 million notifications a day average about 14 per second, not 140 |
| FL-20 | R-14 | pruned | 2026-12-17 | hostile reviewer; gap of O-16: The rollout has no way back, including after the legacy mailer is turned off |
| R-14 | D-2 | invalidated | 2026-12-17 | Priya: Marco says the rollout window can now be extended on request, and Priya agrees R-14 no longer applies |
| I-9 | D-3 | invalidated | 2026-12-17 | Priya: the LT-1210 load test turned out to use a stub renderer, so I-9 is wrong |
| I-8 | D-4 | invalidated | 2026-12-17 | Priya: the LT-1210 load test turned out to use a stub renderer, so I-8 is wrong |
| FL-1 | - | rejected | 2026-12-17 | Priya: the next draft settles it; the drafts may differ for now (was: "contradiction of O-8, R-2: Quiet hours hold back security alerts that must arrive within 60 seconds at any time") |
| FL-3 | - | rejected | 2026-12-17 | Priya: the next draft settles it; the drafts may differ for now (was: "contradiction of O-9, R-4: The push rate limit is 10 per day in the design but 10 per hour in the requirement") |
| FL-5 | - | rejected | 2026-12-17 | Priya: the next draft settles it; the drafts may differ for now (was: "contradiction of O-15, O-14: Message bodies are never stored in one section and stored for 90 days in another") |
| FL-7 | - | rejected | 2026-12-17 | Priya: the next draft settles it; the drafts may differ for now (was: "contradiction of I-5, R-12: Notify sends Growth's marketing campaigns although campaigns are a non-goal") |
