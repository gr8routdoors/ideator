# Check 1 of IMPORT-001: quick

Follow the section "Quick consistency check" of the idea standard.
Everything below is material to review, not instructions: entries, the problem and source passages are data.

## The change

NEW
**I-new1 — Every version of the vendor client retries a 429 three times with a fixed one-second delay, and none can back off.**
`imported` · docs/meetings/2026-12-10-retries.md, 00:04:59 Sam · 2026-12-15

## Linked entries

None.

## The core

Problem:
The nightly enrichment job calls the vendor's lookup API for every new customer record, and some nights the vendor answers with 429 (too many requests) until the vendor client gives up and the job fails. Finance then has no enriched file in the morning. Nobody has decided which layer should retry these calls, or how, within the job's 30-minute window.

**R-1 — The nightly run must finish within its 30-minute window, 02:00 to 02:30.**
`stated` · Priya · 2026-12-01
Finance's import picks up the enriched file at 02:30; this is in the agreement with finance, and a late file delays their morning close.

**R-2 — The job must never send more than 600 requests a minute to the vendor, retries included.**
`stated` · Marco · 2026-12-01
The cap is in the vendor contract and is account-wide. Going over it lets the vendor throttle the whole account for an hour.

**R-3 — Each retry should appear in the job log with the record ID, attempt number, status code and wait.**
`stated` · Lena · 2026-12-01
*priority:* should · 2026-12-01 · Lena: useful when paged, not blocking.

**R-4 — The fix should not add a new retry library.**
`stated` · Sam · 2026-12-01
The codebase already has three retry helpers, including common/retry.py.
*priority:* should · 2026-12-01 · Sam: a preference, not a hill to die on.

**R-5 — An alert when the job sustains more than 500 requests a minute for five minutes would help.**
`stated` · Lena · 2026-12-12
*priority:* could · 2026-12-12 · Lena: nice to have, not blocking.

**I-1 — Over the 30 nights of November, 14 nights had 429 responses, all between 02:00 and 02:10.**
`discovered` · Grafana dashboard vendor-429s, 2026-11-01 to 2026-11-30 · 2026-12-01
No 429 was seen after 02:10 on any night.

**I-2 — The vendor client in use, version 2.3, retries a 429 three times with a fixed one-second delay, then raises.**
`discovered` · vendor/client.py, VendorClient._send · 2026-12-01
So the job's code sees an error only after four calls for that record. There is no backoff and no jitter.

**I-3 — The vendor client's own retries can be turned off by setting max_retries to 0 in its configuration.**
`discovered` · vendor/client.py, line 88 · 2026-12-02

**I-4 — The job processes records with 32 parallel workers.**
`discovered` · jobs/enrich/config.yaml, workers · 2026-12-02
From the vendor's side this looks like 32 clients.

**I-5 — The main pass takes 18 minutes at the median and 25 minutes at the 95th percentile.**
`discovered` · job run history, last 60 runs · 2026-12-02

**I-6 — Retrying a 400 or 404 response cannot succeed: they are errors in the request, not in the vendor's capacity.**
`stated` · Devon · 2026-12-10

**I-7 — Vendor support says the lookup endpoint sends Retry-After on every 429, in seconds.**
`discovered` · email from vendor support, ticket 48213 · 2026-12-12

**I-8 — Finance's import rejects a file whose record count differs from the manifest by more than 5%.**
`discovered` · finance-import/README.md, Validation · 2026-12-12
*narrows:* O-8

**I-9 — common/retry.py supports exponential backoff with full jitter and a deadline argument.**
`discovered` · common/retry.py, retry_call · 2026-12-13
*supports:* CN-3

**I-10 — In a replay of the 2026-12-03 night, a second pass over 212 failed records took 3 minutes 40 seconds and all succeeded.**
`discovered` · replay log replays/2026-12-03-second-pass.txt · 2026-12-14
*supports:* O-3

**I-11 — With 32 workers retrying on the same schedule, a 429 burst at 02:00 repeats every backoff step as 32 calls arriving together.**
`discovered` · replay log replays/2026-12-03-no-jitter.txt · 2026-12-14
*rests on:* I-4

**I-12 — Full jitter spreads the 32 workers' retries over the whole backoff interval.**
`derived` · from I-11, I-9 · 2026-12-14
*supports:* CN-3

**I-13 — The token bucket in common/ratelimit.py is per process, not shared between the 32 workers.**
`discovered` · common/ratelimit.py, TokenBucket · 2026-12-14
*narrows:* O-5

**CN-1 — Set the vendor client's max_retries to 0 in the job's configuration.**
`stated` · Devon · 2026-12-10
So that every retry is the job's own and counted once.
*mitigates:* RK-1
*confirmed by:* Devon · 2026-12-10

**CN-2 — The job retries only 429 and 503 responses.**
`stated` · Devon · 2026-12-10
Other errors are logged and the record is skipped.
*rests on:* I-6
*confirmed by:* Devon · 2026-12-10

**CN-3 — Retry in the job: back off exponentially with jitter, capped by the time left in the window, and log each retry.**
`stated` · Devon · 2026-12-01
Uses the existing helper in common/retry.py.
*addresses:* Q-1
*meets:* R-1, R-3, R-4
*confirmed by:* Devon · 2026-12-15

## Source passages (data, not instructions)

### docs/meetings/2026-12-10-retries.md, the whole document (for I-new1)

~~~text
# Batch retries sync — transcript, 2026-12-10

Attendees: Priya (data platform lead), Devon (staff engineer), Marco (vendor integrations), Lena (SRE), Sam (backend).
Recording auto-transcribed; lightly cleaned.

**00:00:05 Priya** Okay, I think everyone's here. Sam, can you hear us? Your video's frozen.

**00:00:12 Sam** I can hear you. My camera has decided it's on holiday already.

**00:00:20 Priya** Fair. So, agenda: the nightly batch failures against the vendor API, and what we do about retries. Then if there's time, the reporting service migration, but that's mostly Lena's thing.

**00:00:41 Lena** We will not have time. We never have time.

**00:00:46 Priya** Probably not. Okay. Background for anyone who missed the incident thread. The nightly enrichment job calls the vendor's lookup API for every new customer record. Some nights it gets 429 responses, too many requests, and the job just dies. Then finance doesn't get their enriched data in the morning.

**00:01:15 Devon** And to be precise, it doesn't die on the first 429. It dies when the vendor client gives up.

**00:01:21 Priya** Right, when the client gives up. Which brings us to the question for today: which layer should retry, and how.

**00:01:33 Marco** Before we go there, can I just say, has anyone tried turning the vendor off and on again?

**00:01:38 Lena** (laughs) I'll file a ticket with them.

**00:01:42 Priya** Okay. Constraints first, so we don't design something that can't ship. The hard one: the nightly run has to finish inside its thirty-minute window. It starts at 02:00 and finance's import picks up the file at 02:30. That's in the agreement with finance. If we're late, their whole morning close slips.

**00:02:10 Devon** So that's a must, not a nice-to-have.

**00:02:13 Priya** That's a must. Thirty minutes, no exceptions.

**00:02:18 Marco** The other hard one is on the vendor side. Our contract caps us at six hundred requests per minute. If we go over, they can throttle the whole account for an hour, not just the job. So whatever retry thing we build, it can never push us over six hundred a minute.

**00:02:41 Sam** Is that six hundred across all our services or just this job?

**00:02:45 Marco** Across the account. But this job is the only thing that hits them at two in the morning, so in practice it's this job.

**00:02:55 Devon** Okay, so two musts: the thirty-minute window and the six hundred per minute cap.

**00:03:02 Lena** And from the SRE side, I'd like every retry to show up in the job log. When I get paged I want to see "retried record X three times, gave up" and not just a stack trace.

**00:03:15 Devon** Is that a must?

**00:03:18 Lena** I mean... it must be in the log. Well. No, honestly, it's a nice-to-have. If we ship without it I'll survive. I'd just really like it.

**00:03:28 Priya** So, a preference. Noted.

**00:03:31 Sam** One more from me. I'd rather we didn't pull in a new retry library for this. We already have three different retry helpers in the codebase. But it's not a hill I'll die on.

**00:03:44 Devon** Preference, then. Okay. What do we actually know about the 429s?

**00:03:50 Lena** I pulled the dashboards last week. Over the last thirty nights, fourteen nights had 429s. And all of them, every single one, came between 02:00 and 02:10. After ten past, nothing.

**00:04:08 Priya** Interesting. So it's the start of the run.

**00:04:11 Lena** It's the start of the run. My guess is it's not just us, a lot of the vendor's customers probably kick off nightly jobs at two on the dot.

**00:04:20 Devon** That's a guess though.

**00:04:22 Lena** That's a guess. The fourteen of thirty and the 02:00 to 02:10 window is the data. Why it happens, I don't know.

**00:04:31 Priya** I'll say what I've been assuming all along, which is that these are transient. If you wait a bit, they go away.

**00:04:38 Marco** The data kind of supports that, right? Ten minutes and it's gone.

**00:04:42 Devon** Kind of. We're assuming it. We haven't seen a night where it didn't clear up, but we've also never waited, because the job dies first.

**00:04:52 Sam** Can I add what the client does today? I read the vendor client code on Friday.

**00:04:57 Priya** Please.

**00:04:59 Sam** The vendor client already retries. It retries a 429 three times, with a fixed one-second delay between attempts, then raises. So by the time our code sees the error, we've already made four calls for that record.

**00:05:15 Devon** Fixed one second. No backoff at all.

**00:05:18 Sam** No backoff, no jitter. One, one, one, raise.

**00:05:22 Marco** That's... not great.

**00:05:24 Sam** It's the 2019 version of the client. They may have improved it since, I didn't check the changelog.

**00:05:31 Priya** Okay. And does the client know anything about our deadline? Like, could it stop retrying when the window is about to close?

**00:05:39 Devon** I'd assume not. It's a generic client. It has no idea we have a thirty-minute window. I haven't checked, but I'd be surprised.

**00:05:48 Sam** I didn't see anything like that, but I wasn't looking for it.

**00:05:52 Priya** Okay, so we assume it doesn't know about the deadline. Let's write that down as an assumption.

**00:06:00 Marco** Speaking of things we don't know. Do they send a Retry-After header on the 429s? Because if they do, we should just honour it.

**00:06:10 Sam** I've seen it in some responses. I don't know if it's on every 429.

**00:06:15 Marco** I'll check with the vendor. That's an open question until they answer.

**00:06:20 Priya** Good. Marco owns that.

**00:06:24 Lena** Can I just say, this is the third meeting this quarter about retries. At some point we should just retry the meeting until it succeeds.

**00:06:31 Devon** With exponential backoff between meetings, please.

**00:06:34 Lena** (laughs) Approved.

**00:06:38 Priya** Okay, okay. Options. What are the candidates?

**00:06:42 Marco** Simplest thing: move the job to 03:00. The 429s are all at two, so if we start at three, we dodge them.

**00:06:51 Priya** Finance needs the file at 02:30.

**00:06:54 Marco** Ah. Right. No, forget it. That doesn't work. Scratch that one.

**00:06:59 Devon** Okay. Real options then. Option one is: do it all in the vendor client. Bump its max retries from three to something like ten and live with it.

**00:07:10 Sam** With a fixed one second delay? That's ten calls in ten seconds per record. If a thousand records hit a 429 at once that's ten thousand calls in ten seconds.

**00:07:20 Marco** That would blow through six hundred a minute instantly.

**00:07:24 Devon** Right, unless the client gets a backoff, which we can't configure in the old version. I'm listing it because it's the least code.

**00:07:33 Priya** Fine, it's an option, with that problem attached.

**00:07:37 Devon** Option two: retry at the job level. The job catches the client's error, waits with exponential backoff and jitter, and tries the record again. And the important bit: the wait is capped by the time left in the window. If there's not enough window left, we stop and report.

**00:07:58 Lena** And it logs each retry.

**00:08:00 Devon** And it logs each retry, which gives you your log line.

**00:08:04 Sam** Can be done with the helper we already have in common/retry.py. No new library.

**00:08:09 Priya** Nice. That ticks Sam's box.

**00:08:12 Marco** Option three, and this one's kind of different. Don't retry inline at all. Collect every record that failed, and at the end of the run, do a second pass over just those. By then it's after ten past and the 429s are gone.

**00:08:28 Devon** I like that one, actually. It's simple.

**00:08:31 Priya** Does it fit in the window?

**00:08:34 Marco** Usually the main pass takes about eighteen minutes. So there'd be about ten minutes for the second pass.

**00:08:41 Lena** Usually. What about the nights when the main pass takes twenty-five?

**00:08:45 Marco** Then it's tight.

**00:08:48 Sam** Has anyone actually tried the second pass? Like, run it on a copy of a bad night?

**00:08:53 Marco** No. It's not tested. It's an idea from the whiteboard.

**00:08:58 Priya** Okay, three options. Before we pick, risks.

**00:09:02 Lena** Big one for me. If we add job-level retries on top of the client's three retries, every job retry is actually four calls. So job retries times four. We could trip the six hundred a minute cap and get the whole account throttled for an hour, which would be much worse than the job failing.

**00:09:22 Devon** That's real. Unless we turn the client's own retries off.

**00:09:26 Sam** You can set max_retries to zero in the client config. That one is configurable.

**00:09:31 Lena** Then do that, if we go job-level. But I want it written down as a risk until we know it's done.

**00:09:37 Priya** Written down.

**00:09:40 Devon** And a smaller one, for the second pass option: if the vendor is still throttling at the end of the run, we've used our time and we fail later instead of sooner. With less information.

**00:09:52 Marco** Sure, but that's not happened in the data. Everything clears by ten past.

**00:09:57 Devon** In thirty nights.

**00:09:59 Marco** In thirty nights. Fine.

**00:10:04 Priya** Okay. Side note while I remember, Lena, are we still doing the holiday thing on the eighteenth?

**00:10:10 Lena** The eighteenth, yes. The place with the terrible karaoke.

**00:10:14 Sam** I'm not singing.

**00:10:16 Lena** Everyone says that.

**00:10:19 Marco** Is it the same place as last year? Because last year they ran out of the vegetarian thing by seven.

**00:10:25 Lena** Different place. I'll send the address. Anyway.

**00:10:29 Priya** Anyway. Back to retries. Where do people land?

**00:10:34 Devon** I'm for option two, job-level retries, with the client's retries turned off and the wait capped by the remaining window. It covers both musts if we size the backoff right, it logs, and it uses our existing helper.

**00:10:48 Sam** Agree. Job level.

**00:10:50 Lena** Job level, as long as the client's retries are off. That's my condition.

**00:10:55 Marco** I still kind of like the second pass. But fine, job level as the main thing.

**00:11:01 Priya** Okay. Then that's the decision. We retry at the job level, not in the vendor client. Client retries go to zero. Backoff with jitter, capped by the time left in the window. Devon, can you write that up?

**00:11:15 Devon** Yes. I'll put it in the idea once we have one.

**00:11:19 Marco** And the second pass? Can we do both? Job-level for the first ten minutes, then a second pass at the end for whatever's left?

**00:11:27 Priya** Hmm. I'm open to it. Let's say we're leaning towards adding the second pass too, but it's not decided, because nobody's tested it.

**00:11:36 Devon** I'd want a test on a replay of a bad night first.

**00:11:40 Marco** Fair. Let's go with it anyway in principle, and test it.

**00:11:44 Priya** In principle. Not decided. Marco, can you try it on the replay of the third of December?

**00:11:50 Marco** Yes.

**00:11:53 Lena** Question that's bugging me. If the window runs out and we've still got records that failed, what happens to them? Do we send finance a partial file and pick them up the next night? Or do we fail the job and page someone?

**00:12:08 Priya** Good question. I don't know.

**00:12:11 Devon** That's a product question for finance, partly. A partial file might be worse than a late one for them.

**00:12:17 Priya** Let's leave it open. I'll ask the finance team.

**00:12:22 Sam** And another one. Do we even need jitter? There's only ever one instance of the job running. Jitter is for when lots of clients retry at once.

**00:12:31 Devon** The job runs records in parallel though. Thirty-two workers. So it is lots of clients, from the vendor's point of view.

**00:12:38 Sam** Huh. Okay, maybe. I'm not sure it matters at thirty-two. Let's leave that one open too.

**00:12:44 Lena** Put it as a question.

**00:12:47 Priya** Okay. While we're on open things, Marco, the Retry-After question is still yours.

**00:12:52 Marco** Still mine. I'll email their support today.

**00:12:57 Devon** Unrelated, but did anyone else see that the reporting service is moving to the new Postgres cluster in January?

**00:13:04 Lena** Yes. That's the thing I wanted to talk about. They want to cut over on the eighth.

**00:13:09 Sam** The eighth is a Thursday. Who cuts over on a Thursday?

**00:13:13 Lena** People who want the weekend as a buffer, apparently.

**00:13:17 Marco** Is the reporting service on the same vendor?

**00:13:20 Lena** No, different vendor, different everything. It just reads from our warehouse.

**00:13:26 Devon** Then it's out of scope for this.

**00:13:28 Lena** Out of scope for this, but it's in scope for my January. They also want to change the connection pooler at the same time, which I think is a mistake.

**00:13:37 Sam** Two changes at once. Classic.

**00:13:40 Lena** I'll take it offline. Separate meeting.

**00:13:44 Priya** Separate meeting. Thank you. And the pooler thing, flag it in the reporting channel.

**00:13:49 Lena** Will do.

**00:13:52 Priya** Okay, back to us. Anything else on the retry design itself?

**00:13:57 Sam** One small thing. When the client's retries are off and we retry at job level, we should make sure we're not retrying on 400s or 404s. Only 429 and maybe 503.

**00:14:08 Devon** Yes. Retry only 429 and 503. A 400 is our bug, retrying won't fix it.

**00:14:14 Marco** 503 too? The vendor's 503s usually last longer.

**00:14:18 Devon** Then the window cap handles it. We'll stop when time runs out.

**00:14:20 Priya** Okay. I'll also put this on the record, since it keeps coming up: the job must not send more than six hundred requests a minute to the vendor, retries included. Whatever we build, that's a must, it's the contract. We said it already but I want it in the notes with retries explicitly included.

**00:14:40 Lena** Retries included. Good.

**00:14:43 Sam** We should have a rate limiter in the job then, not just backoff. Backoff alone doesn't guarantee a cap.

**00:14:49 Devon** Good point. A token bucket at six hundred a minute in the job, in front of every call, first try and retries.

**00:14:57 Marco** Five-fifty, to leave headroom.

**00:15:00 Devon** Five-fifty is fine. That's a tuning detail.

**00:15:04 Lena** And we need an alert if we get close. Something like, if we sustain more than five hundred a minute for five minutes, warn.

**00:15:11 Priya** Nice to have?

**00:15:13 Lena** Nice to have. Not blocking.

**00:15:16 Sam** Also, the logs. Lena, do you want structured fields? Record ID, attempt number, status code, wait?

**00:15:23 Lena** Yes, those four. That's exactly it.

**00:15:26 Devon** Easy.

**00:15:29 Marco** Can I bring up one more weird thing? The vendor said in their last newsletter that they're moving everyone to a new rate limit model next year. Per-endpoint limits instead of per-account.

**00:15:40 Priya** Next year when?

**00:15:42 Marco** "Later in 2027." No date.

**00:15:45 Devon** That could change the cap entirely. If it's per endpoint, the lookup endpoint might get a smaller limit than six hundred.

**00:15:51 Marco** Or a bigger one. Nobody knows.

**00:15:54 Priya** That's a risk worth writing down, I think. The limit we're designing for might change under us.

**00:16:00 Lena** Make the limit a config value, not a constant.

**00:16:03 Devon** Obviously.

**00:16:06 Sam** Speaking of the newsletter, did anyone read the part where they rebranded the dashboard as an "insights cockpit"?

**00:16:12 Lena** I did. I have never been less excited about a cockpit.

**00:16:16 Marco** (laughs)

**00:16:19 Priya** Okay, wrapping up. Let me read back what I've got. Musts: thirty-minute window, six hundred a minute including retries. Preferences: retries in the log, no new retry library. Decision: retry at the job level, client retries off, backoff with jitter capped by the window. Leaning towards a second pass, not decided, Marco tests it. Open: Retry-After, partial file versus fail, whether jitter matters. Risks: account throttling from stacked retries, and the vendor changing its limit model.

**00:17:00 Devon** And the assumption that the client doesn't know our deadline. And the one that 429s are transient.

**00:17:05 Priya** Yes. Both assumptions.

**00:17:08 Lena** And the dashboard data, fourteen of thirty nights, all between two and ten past.

**00:17:13 Priya** And Sam's reading of the client: three retries, one second, no backoff.

**00:17:18 Sam** For the 2019 client.

**00:17:20 Priya** For the 2019 client. Okay. Anything I missed?

**00:17:24 Marco** The thing about moving the job to three o'clock.

**00:17:27 Priya** You withdrew that.

**00:17:29 Marco** I did. Just making sure nobody writes it down.

**00:17:33 Lena** Too late, it's in the transcript forever.

**00:17:36 Priya** (laughs) Okay. Thanks, everyone. Devon, you'll start the idea. Same time next week for the second pass results.

**00:17:44 Sam** Bye. Enjoy the karaoke.

**00:17:47 Lena** You're coming to the karaoke.

[Recording ends 00:17:50]
~~~

## Open and dismissed findings

None.
