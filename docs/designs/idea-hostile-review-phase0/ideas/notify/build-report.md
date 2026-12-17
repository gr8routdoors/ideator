# Build report: ideas/notify/IDEA-001.md

Built by `scripts/build_notify.py` through the release 2 writer: `stage --new` with `--source notify.md`, `merge --approved-by Devon`, `check`. Dates forced to 2026-12-17.

- Entries: 51 (R 12, Q 2, O 25, I 9, RK 3)
- Idea file: 297 lines
- check: ok=True, problems=0
- Passages not found in notify.md: none

## Entries

| Key | Placeholder | ID | Passage | Headline |
|---|---|---|---|---|
| r-api | R-new1 | R-1 | Requirements | A caller sends a notification with one API call: user ID, template ID, variables and an optional idempotency key. |
| r-sec60 | R-new2 | R-2 | Requirements | Security alerts reach the user within 60 seconds, at any time of day. |
| r-switch | R-new3 | R-3 | Requirements | A user can turn each channel on or off for everything but security alerts, effective from the next message. |
| r-push-hour | R-new4 | R-4 | Requirements | No user receives more than 10 push notifications an hour from Notify, apart from security alerts. |
| r-support | R-new5 | R-5 | Requirements | Support can see what was sent to any user in the last 90 days, by which channel, and whether the provider accepted it. |
| r-avail | R-new6 | R-6 | Requirements | The send API is available 99.9% of each month. |
| r-load | R-new7 | R-7 | Requirements | The service absorbs three times the average load without falling behind. |
| r-transactional | R-new8 | R-8 | Goals | Notify is the one API for transactional notifications: those triggered by the user's action or by something that happened to their account. |
| r-channels | R-new9 | R-9 | Goals | Version 1 delivers by email and by push, on iOS and Android. |
| r-no-sms | R-new10 | R-10 | Non-goals | SMS and an in-app inbox are out of scope for version 1. |
| r-no-campaign | R-new11 | R-11 | Non-goals | Notify is not a campaign tool: segmenting, scheduling and A/B testing stay with Growth's marketing platform. |
| r-no-copy | R-new12 | R-12 | Non-goals | Notify does not change how templates are written: product teams keep owning their copy. |
| q-sms | Q-new1 | Q-1 | Open questions | Should security alerts also go by SMS once Notify supports SMS? |
| q-review | Q-new2 | Q-2 | Open questions | Who reviews changes to notify-templates: the Platform team, or each product team for its own templates? |
| o-parts | O-new1 | O-1 | Architecture | Notify has four parts: the API, the dispatcher, channel workers and provider adapters. |
| o-store | O-new2 | O-2 | Architecture | The queues are SQS standard queues; the message store is Postgres with one primary and one read replica. |
| o-sendapi | O-new3 | O-3 | The send API | The send API is POST /v1/notifications, answering 202 with a message ID; a repeated idempotency key within 24 hours sends nothing. |
| o-ses | O-new4 | O-4 | Email | Email goes through Amazon SES rather than SendGrid. |
| o-plaintext | O-new5 | O-5 | Email | Every email has a plain-text part as well as the HTML part. |
| o-push | O-new6 | O-6 | Push | Push goes directly to FCM and APNs and carries the full message text and a thumbnail inline. |
| o-templates | O-new7 | O-7 | Templates | Templates live in notify-templates, each declaring its variables, and the API refuses a send whose variables do not match. |
| o-render | O-new8 | O-8 | Templates | Templates are rendered in the channel worker at send time, not when the API accepts the message. |
| o-tplrelease | O-new9 | O-9 | Templates | A template change is reviewed, merged and released like code. |
| o-switch | O-new10 | O-10 | Preferences | Each user has one switch per channel, both on by default, and no per-category preferences in version 1. |
| o-sec-switch | O-new11 | O-11 | Preferences | Security alerts ignore the channel switches: always by email, and by push too when push is on. |
| o-quiet | O-new12 | O-12 | Quiet hours | Quiet hours, by default 22:00 to 07:00 in the user's time zone, apply to every notification, security alerts included. |
| o-quiet-utc | O-new13 | O-13 | Quiet hours | The dispatcher converts quiet hours to UTC with the profile's time zone; a user without one is treated as in UTC. |
| o-ratelimit | O-new14 | O-14 | Rate limits | The dispatcher limits push to 10 per user per day in a Redis sliding window; over the limit is dropped, not retried; security alerts are exempt. |
| o-campaigns | O-new15 | O-15 | Rate limits | Notify also sends Growth's marketing campaigns through the same SES account, throttled to 500 messages per second. |
| o-retry | O-new16 | O-16 | Retries | Every failed provider call is retried: the channel worker hands the delivery back to the router, which re-queues it with a delay. |
| o-attempts | O-new17 | O-17 | Retries | A delivery is attempted at most four times: first, then after 30 seconds, 2 minutes and 10 minutes, with 20% jitter either way. |
| o-sec-retry | O-new18 | O-18 | Retries | Security alerts use a separate high-priority queue and are retried after 5, 10 and 20 seconds. |
| o-attemptlog | O-new19 | O-19 | Retries | Each attempt is logged with the message ID, channel, attempt number and provider response. |
| o-dlq | O-new20 | O-20 | Dead letters | A delivery moves to the dead-letter queue after its sixth failed attempt, and is replayed with notify-replay. |
| o-nobody | O-new21 | O-21 | Data model | Message bodies are never stored: a message row holds the template ID and a hash of the variables. |
| o-tables | O-new22 | O-22 | Data model | Postgres also holds deliveries, preferences (with quiet hours in local time) and device tokens. |
| o-retention | O-new23 | O-23 | Data model | Rows older than 90 days are deleted every night. |
| o-support | O-new24 | O-24 | Support view | Support gets a Notifications tab, and Notify stores the full rendered body of every message for 90 days. |
| o-rollout | O-new25 | O-25 | Rollout | Roll out in four steps, each after a week without incident, ending with the legacy mailer off at the end of Q2 2027. |
| i-today | I-new1 | I-1 | Summary | Each team sends its own email and push and has written its own retries. |
| i-volume | I-new2 | I-2 | Background and load | In November the legacy mailer sent 31 million emails and the push clients about 5 million notifications. |
| i-rate | I-new3 | I-3 | Background and load | About 1.2 million notifications a day averages about 140 per second. |
| i-ses | I-new4 | I-4 | Email | SES's deliverability for our sending domain is better than SendGrid's. |
| i-apns | I-new5 | I-5 | Push | APNs accepts payloads of up to 256 KB. |
| i-render | I-new6 | I-6 | Templates | Rendering a template costs under 2 ms per message. |
| i-92 | I-new7 | I-7 | Preferences | 92% of users never change their notification settings. |
| i-tokyo | I-new8 | I-8 | Quiet hours | A user in Tokyo (UTC+9) with the default quiet hours receives nothing between 07:00 and 16:00 UTC. |
| i-seslimit | I-new9 | I-9 | Rate limits | The SES account's sending limit is 1,000 messages per second. |
| rk-dup | RK-new1 | RK-1 | Risks | SQS standard queues can deliver a message more than once. |
| rk-redis | RK-new2 | RK-2 | Risks | Losing Redis resets the rate-limit counters, so some users may get more pushes than the limit for one window. |
| rk-template | RK-new3 | RK-3 | Risks | A broken template reaches users. |

## Left out of the import

- Goals: respect preferences and quiet hours: covered by R (switch) and the quiet-hours options
- Goals: per-user rate limits: covered by the push-limit requirement and the rate-limit option
- Goals: retry without the calling team doing anything: covered by the retry options
- Goals: a record for support: covered by the support requirement
- Summary: the service in one paragraph: restated by the entries
- Architecture: the API, channel workers and adapters described one by one: kept in the four-parts option's passage
- Retries: jitter avoids synchronized waves: part of the attempts option
- Dead letters: alert above 1,000 deliveries: a detail of the dead-letter option's passage
- Rollout: steps 1 to 3 one by one: kept in the rollout option's passage
