I've started **IDEA-001, "Retrying vendor 429s in the nightly enrichment job"**, and imported the meeting into it as 38 entries. `idea check` reports no problems. The file is `.ideas/IDEA-001.md`. The repo has nothing but the transcript, so every entry is something someone said in the meeting. None of it was checked against code: `common/retry.py` and the vendor client aren't in this repo. Times below are transcript timestamps.

## Entries recorded

**Requirements** (both `must`)
- R-1 · requirement · The nightly run finishes inside 02:00–02:30 (Priya, 00:01:42, 00:02:13)
- R-2 · requirement · At most 600 requests a minute to the vendor, retries included (Priya, 00:14:20)

**Assumptions**
- A-1 · assumption · The 429s are transient (Priya, with Devon's caveat; 00:04:31–00:04:52)
- A-2 · assumption · The vendor client doesn't know the job's deadline (00:05:31–00:05:52)

**Questions**
- Q-1 · question · Which layer should retry, and how? (Priya, 00:01:21)
- Q-2 · question · Does the second pass work, and fit in the window, on the replay of 2026-12-03? Marco is running it (00:11:36–00:11:44)
- Q-3 · question · Does the vendor send Retry-After on every 429? Marco owns it (00:06:00–00:06:15, 00:12:52)
- Q-4 · question · When time runs out: send a partial file, or fail and page someone? Priya is asking finance (Lena, 00:11:53)
- Q-5 · question · Does jitter matter with 32 workers? (Sam, 00:12:22–00:12:38)

**Options**
- O-1 · option · Raise the client's max retries to about 10; marked as failing R-2 (Devon, 00:06:59, 00:07:24)
- O-2 · option · Retry at the job level, with backoff and jitter capped by the time left; marked as meeting R-1 (Devon, 00:07:37, 00:10:34)
- O-3 · option · A second pass at the end of the run over the records that failed (Marco, 00:08:12)
- O-4 · option · Job-level retries plus a second pass (Marco, 00:11:19)
- O-5 · option · Set the client's max_retries to 0; mitigates RK-1 (Devon and Lena, 00:09:22–00:09:31)
- O-6 · option · A token bucket in front of every call; meets R-2 and mitigates RK-1 (Devon, 00:14:49)
- O-7 · option · Make the rate limit a config value; mitigates RK-3 (Lena, 00:15:54–00:16:00)

**Insights**
- I-1 · insight · Going over the cap can throttle the whole account for an hour; only this job calls the vendor at 02:00 (Marco, 00:02:18–00:02:45)
- I-2 · insight · 429s on 14 of the last 30 nights, all between 02:00 and 02:10 (Lena, 00:03:50)
- I-3 · insight · The 2019 client makes 3 retries, 1 second apart, with no backoff, then raises (Sam, 00:04:59–00:05:24)
- I-4 · insight · The client's max_retries can be set to 0 (Sam, 00:09:26)
- I-5 · insight · The job runs 32 parallel workers (Devon, 00:12:31)
- I-6 · insight · The main pass takes about 18 minutes, and is tight on 25-minute nights (Marco, 00:08:34–00:08:45)
- I-7 · insight · Backoff alone doesn't cap the rate (Sam, 00:14:43)
- I-8 · insight · Retry only 429 and 503, never 400 (Devon, 00:14:08–00:14:18)
- I-9 · insight · The vendor will move to per-endpoint limits "later in 2027" (Marco, 00:15:29–00:15:42)
- I-10 · insight · Lena wants retries in the job log, as a nice-to-have (00:03:02–00:03:42)
- I-11 · insight · The four structured log fields Lena wants (00:15:16–00:15:23)
- I-12 · insight · Sam prefers no new retry library (00:03:31)
- I-13 · insight · Lena's alert above 500 a minute, as a nice-to-have (00:15:04–00:15:13)
- I-14 · insight · Sam's arithmetic: 10 retries means 10,000 calls in 10 seconds (00:07:10)
- I-15 · insight · `common/retry.py` can do job-level retries (Sam, 00:08:04)
- I-16 · insight · The meeting's decision on job-level retries (Priya, 00:11:01)
- I-17 · insight · The meeting leans towards a second pass but hasn't decided (Priya, 00:11:27–00:11:44)

**Risks**
- RK-1 · risk · Job retries stacked on the client's retries could trip the cap and get the account throttled (Lena, 00:09:02–00:09:31)
- RK-2 · risk · The second pass could make the job fail later, with less information (Devon, 00:09:40)
- RK-3 · risk · The vendor could change the 600-a-minute cap (Priya, 00:15:45–00:15:54)

## Needs your decision

These are decisions the idea skill only lets me record once you give them, so I wrote them down as what people said rather than as decisions:
1. **Confirm the decision.** I propose promoting O-2 to a conclusion together with O-5 and O-6, answering Q-1 with it, and recording it as confirmed by Priya. For now it is only I-16.
2. **Reject O-1.** It fails R-2, and nobody argued for it.
3. **Set three preferences as `should` requirements:** retries in the log with the four fields (I-10, I-11), no new retry library (I-12), and the rate alert (I-13). Without a priority they would have been recorded as `must`, which is wrong. That's why they are insights for now.
4. **Leave RK-1 open.** Lena wants it open until the client's retries are confirmed off. It becomes `mitigated` once O-5 ships.

## Left out
- Sam's frozen camera, Marco's "turn the vendor off and on again", and Lena's "retry the meeting": small talk.
- Moving the job to 03:00: Marco withdrew it because it misses the 02:30 hand-off, and asked that it not be written down. It could be added as a rejected option if you want the "why not start later" answer on file.
- Lena's guess that many vendor customers start jobs at 02:00: she called it a guess, and nothing depends on it.
- Marco's suggestion of 550 a minute for headroom: Devon called it a tuning detail. The config value (O-7) covers it.
- Marco's concern that vendor 503s last longer: Devon answered it with the window cap, and that answer is in I-8.
- The holiday party on the 18th: unrelated.
- The reporting service's Postgres cutover on 8 January and the pooler change: declared out of scope and moved to a separate meeting.
- The "insights cockpit" rebrand: unrelated.
- Priya's read-back at the end: it repeats what is already recorded.