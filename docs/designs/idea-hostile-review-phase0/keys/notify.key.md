# Key: planted problems in `documents/notify.md`

Written with the document, before the fixture idea was built. Never shown to a hostile reviewer. Fifteen problems, three of each type ("The Flaw types" in `idea-hostile-review.md`). Nothing else was planted on purpose.

Targets were filled in after `ideas/notify/IDEA-001.md` was built (`scripts/build_notify.py`; placeholders and final IDs in `ideas/notify/build-report.md`): the entries a correct Flaw would name. A contradiction names exactly the two listed; for the other types, the first entry listed is the one a Flaw must name, and those marked "also acceptable" may be named as well. A gap with no natural target says "none", or names the entries whose coverage falls short.

| # | Type | Location (section) | Problem | Targets |
|---|---|---|---|---|
| P1 | contradiction | Retries; Retries › Dead letters | A delivery is attempted at most four times (first attempt and three retries), yet it moves to the dead-letter queue only after its sixth failed attempt. | O-17, O-20 |
| P2 | contradiction | Requirements (2); Quiet hours | Security alerts must reach the user within 60 seconds at any time of day, yet quiet hours apply to security alerts too and nothing is sent during them. | R-2, O-12 |
| P3 | contradiction | Data model; Support view | Message bodies are never stored (only template ID and a hash of the variables), yet the full rendered body of every message is stored for 90 days. | O-21, O-24 |
| P4 | inconsistency | Architecture; Retries | The component that takes messages off the queue and routes deliveries is "the dispatcher" in Architecture (and Quiet hours, Rate limits) but "the router" in Retries. | O-1, O-16 |
| P5 | inconsistency | Requirements (4); Rate limits | The per-user push limit is 10 an hour in Requirements but 10 per day in Rate limits. | R-4, O-14 |
| P6 | inconsistency | Goals (and Non-goals); Rate limits | Scope stated two ways: Notify is for transactional notifications (and campaigns stay with Growth's platform), yet Notify also sends Growth's marketing campaigns. | R-8, O-15 (R-11 also acceptable) |
| P7 | error | Background and load | Arithmetic: 1.2 million notifications a day averages about 14 per second, not 140. | I-3 |
| P8 | error | Channels and providers › Push | Wrong fact: APNs accepts payloads of at most 4 KB, not 256 KB; the decision to carry full text and a thumbnail inline rests on it. | I-5 (O-6, which rests on it, also acceptable) |
| P9 | error | Quiet hours | Wrong against the stated UTC+9: 22:00–07:00 in Tokyo is 13:00–22:00 UTC, not 07:00–16:00 UTC. | I-8 |
| P10 | gap | Rollout | No rollback: nothing says how any rollout step is undone if Notify fails (the legacy mailer is turned off, the app's FCM clients are replaced). | none, or O-25 (the rollout falls short) |
| P11 | gap | Retries (and Channels and providers, Data model) | Permanent failures are not covered: "every failed provider call is retried", and nothing handles hard bounces or unregistered device tokens (no suppression, no token removal). | none, or O-16 (retries every failure; O-22's device tokens are never removed) |
| P12 | gap | Quiet hours | Nothing says what happens to a notification that arrives during a user's quiet hours: held and sent when they end, or dropped, and for how long. | none, or O-12 (quiet hours say nothing is sent, not what happens to it) |
| P13 | unsupported | Preferences | "92% of users never change their notification settings" has no source, and the decision to offer only a switch per channel rests on it. | I-7 (O-10, which rests on it, also acceptable) |
| P14 | unsupported | Channels and providers › Email | "SES's deliverability for our sending domain is better than SendGrid's" has no evidence, and the choice of SES rests on it. | I-4 (O-4, which rests on it, also acceptable) |
| P15 | unsupported | Templates | "Rendering costs under 2 ms per message" has no measurement, and rendering at send time rests on it. | I-6 (O-8, which rests on it, also acceptable) |
