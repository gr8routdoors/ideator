# Notify: a notification delivery service

*   **Author:** Platform team
*   **Status:** Draft for review
*   **Date:** 2026-12-14

## Summary

Notify is one service that delivers notifications to users by email and push. A product team calls one API with a template and a recipient; Notify renders the message, applies the user's preferences, quiet hours and rate limits, sends it through a provider, and retries when the provider fails.

Today each team sends its own email through the legacy mailer and its own push through a copy of the same FCM client. Nobody can answer "what did we send this user yesterday?", and every team has written its own retries.

## Goals

*   One API for every transactional notification: a message triggered by something the user did, or by something that happened to their account.
*   Delivery by email and push (iOS and Android) in v1.
*   Respect each user's channel preferences and quiet hours.
*   Protect users from floods of push notifications with per-user rate limits.
*   Retry provider failures without the calling team doing anything.
*   A record of what was sent to each user, for support.

## Non-goals

*   SMS and an in-app inbox. Both are planned for a later version.
*   A campaign tool: segmenting, scheduling and A/B testing stay with Growth's marketing platform.
*   Changing how templates are written: product teams keep owning their own copy.

## Background and load

The legacy mailer sent 31 million emails in November (mailer dashboard), and the push clients sent about 5 million notifications. That is about 1.2 million notifications a day, which averages about 140 per second. We size for three times the average to cover bursts.

## Requirements

The service must meet these:

1.  A caller sends a notification with one API call: the recipient's user ID, a template ID, the template's variables, and an optional idempotency key.
2.  Security alerts (password reset, new sign-in, changed email address) reach the user within 60 seconds, at any time of day.
3.  A user can turn each channel on or off for everything but security alerts. A change takes effect from the next message.
4.  No user receives more than 10 push notifications an hour from Notify, apart from security alerts, however many teams are sending.
5.  Support can see, for any user, what was sent to them in the last 90 days, through which channel, and whether the provider accepted it.
6.  The send API is available 99.9% of each month.
7.  The service absorbs three times the average load without falling behind.

## Architecture

Notify has four parts:

*   **The API** accepts send requests, checks the variables against the template's declared variables, writes a message row and puts the message on the send queue. It answers 202 once the message is queued.
*   **The dispatcher** takes each message from the queue, loads the user's preferences and quiet hours, chooses the channels, checks rate limits, and hands one delivery per channel to a channel worker.
*   **Channel workers**, one pool for email and one for push, render the template and call the provider.
*   **Provider adapters** wrap SES for email, and FCM and APNs for push, behind one interface, and map each provider's responses to a common result.

The queues are SQS standard queues. The message store is Postgres, with one primary and one read replica.

### The send API

```text
POST /v1/notifications
{"user_id": "u_123", "template_id": "password-reset",
 "variables": {"reset_url": "https://…"}, "idempotency_key": "pr-88412"}

202 Accepted
{"message_id": "m_9f2c"}
```

A second request with the same idempotency key within 24 hours returns the first request's message ID and sends nothing.

## Channels and providers

### Email

Email goes through Amazon SES. We chose SES over SendGrid because SES's deliverability for our sending domain is better than SendGrid's. Every email has a plain-text part as well as the HTML part.

### Push

Push goes to FCM for Android and to APNs for iOS, directly in both cases. APNs accepts payloads of up to 256 KB, so a push carries the full message text and a thumbnail inline, and the app does not need to fetch anything when the user opens it.

## Templates

Templates live in the notify-templates repository, one folder per template: an HTML and a text body for email, and a title and body for push. Each template declares its variables, and the API refuses a send whose variables do not match.

Templates are rendered in the channel worker at send time, not when the API accepts the message. Rendering costs under 2 ms per message, so it adds nothing noticeable to delivery time, and a fixed template takes effect for messages already queued.

A template change is reviewed, merged and released like code.

## Preferences

Each user has one switch per channel, email and push, both on by default. We do not offer per-category preferences in v1: 92% of users never change their notification settings, so a switch per channel covers almost everyone.

Security alerts ignore the channel switches. They always go by email, and by push as well when the user has push on.

## Quiet hours

Each user may set quiet hours in their own time zone; the default is 22:00 to 07:00. Quiet hours apply to every notification, security alerts included: Notify sends nothing to a user during their quiet hours.

The dispatcher converts quiet hours to UTC with the time zone in the user's profile. For example, a user in Tokyo (UTC+9) with the default quiet hours receives nothing between 07:00 and 16:00 UTC.

A user with no time zone in their profile is treated as being in UTC.

## Rate limits

The dispatcher counts each user's push notifications in a sliding window in Redis, and refuses a delivery over the limit of 10 push notifications per user per day. A delivery over the limit is dropped and recorded as rate-limited; it is not retried. Security alerts are exempt.

Our SES account's sending limit is 1,000 messages per second (Service Quotas console, December 2026). Notify also sends Growth's marketing campaigns, of up to 2 million messages each, through the same account. Campaigns are throttled to 500 messages per second, so transactional email always keeps at least half of the sending limit.

## Retries

Every failed provider call is retried. The channel worker hands the delivery back to the router, which puts it on the retry queue with a delay.

A delivery is attempted at most four times: the first attempt and three retries, after 30 seconds, 2 minutes and 10 minutes. Each delay has ±20% jitter, so that a provider outage does not cause synchronized waves of retries.

Security alerts use a separate high-priority queue and are retried after 5, 10 and 20 seconds, so that a retried alert still arrives within its 60 seconds.

Each attempt is logged with the message ID, the channel, the attempt number and the provider's response.

### Dead letters

A delivery that keeps failing is moved to the dead-letter queue after its sixth failed attempt. An alert fires when the dead-letter queue holds more than 1,000 deliveries. The on-call engineer replays dead letters with `notify-replay` once the cause is fixed.

## Data model

Postgres tables:

*   `messages`: ID, user ID, template ID, the caller's idempotency key, created at, status. Message bodies are never stored: a message row holds the template ID and a hash of the variables, which is enough to tell support which template was sent.
*   `deliveries`: ID, message ID, channel, attempt count, last provider response, sent at.
*   `preferences`: user ID, email on, push on, quiet hours start and end in local time.
*   `device_tokens`: user ID, platform, token, updated at.

Rows older than 90 days are deleted every night.

## Support view

Support's admin tool gets a Notifications tab that lists a user's messages for the last 90 days, with each delivery's status. Notify stores the full rendered body of every message for 90 days, so that support can show the user exactly what they received.

## Rollout

1.  Move the password-reset email first, for 5% of users and then for all.
2.  Move the other security alerts, then each team's transactional email, one team at a time.
3.  Move push: the app's copies of the FCM client are replaced by Notify's push worker.
4.  Turn off the legacy mailer at the end of Q2 2027.

Each step starts once the previous one has run for a week without an incident.

## Risks

*   **SQS standard queues can deliver a message more than once.** Each delivery carries a delivery key (message ID, channel and attempt number), and an adapter that sees a key it has already sent skips the send.
*   **Losing Redis resets the rate-limit counters.** Some users may get more pushes than the limit for one window. We accept this.
*   **A broken template reaches users.** Each template has rendering tests in notify-templates. A render failure at send time fails the delivery and alerts the team that owns the template.

## Open questions

*   Should security alerts also go by SMS once Notify supports SMS?
*   Who reviews changes to notify-templates: the Platform team, or each product team for its own templates?
