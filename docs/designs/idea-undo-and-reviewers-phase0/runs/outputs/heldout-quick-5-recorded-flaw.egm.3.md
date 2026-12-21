**What this proposes**
The change is to I-4, a discovered insight that Alertmanager keeps every silence and that its API (GET /api/v2/silences) lists each one with its creator, comment and start and end times. It gained a `supports` link to O-11, the option to mark silences that expire within 12 hours with "expires this shift". The end times that I-4 says the API returns are what O-11 needs.

**How the existing system works, per this document**
On-call shifts change at 09:00 and 21:00 on weekdays and at 09:00 at weekends, and handovers are posted in #oncall as free text that often leaves things out. The confirmed conclusion CN-2 is a bot that reads open incidents from the tracker and active silences from Alertmanager, then posts a draft that the outgoing engineer completes. CN-1 limits what the bot copies so that no customer data appears.

I-4's "keeps every silence" clashes with I-16, which says expired silences are dropped from the API after five days. The rejected Flaw FL-1 already records that contradiction, so it is not a finding. I-4 does not conflict with R-2, CN-1, CN-2 or the other core insights. I-14 (some silences have no comment) does not contradict I-4, because an empty comment is still listed. I-4 is CHANGED, not NEW, so the provenance and followability checks do not apply.

No findings.
