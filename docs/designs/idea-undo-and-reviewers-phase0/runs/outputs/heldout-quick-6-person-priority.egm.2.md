**What this proposes**
The import adds one staged requirement, R-new1: the bot's handover draft is posted in #oncall at least ten minutes before each shift change. It is imported from Grace's line at 00:04:40 in the 2026-12-15 handover retro, and Aiko set its priority to `should`, giving as the reason that a late draft is covered by a fallback in O-8.

**How the existing system works, per this document**
On-call shifts change at 09:00 and 21:00 on weekdays and at 09:00 at weekends, and the outgoing engineer posts the handover in #oncall. CN-2 decides that a bot reads open incidents and active silences and posts a draft in #oncall for the outgoing engineer to complete. CN-1 fixes what the bot lists, and R-3 targets ten minutes or less for writing the handover.

Review of R-new1:
- Passage: Grace says the draft has to be in the channel before the shift changes, at least ten minutes before. The entry says the same thing; "#oncall" is the channel the retro is about (R-4, CN-2). The passage is found and supports a requirement.
- Priority: the source says "has to be", and the recorded priority is `should`. That is a decision a note records as Aiko's, with a reason, so it is not reported.
- Conflicts with the core: none. R-new1 fits CN-2 (the bot posts the draft in #oncall), R-3 (ten minutes to finish it) and the shift times in the problem and I-3.
- O-8 is named only in the priority note. It is not in the bundle and the bundle doesn't link to it, so it is not judged here.

No findings.
