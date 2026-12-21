**What this proposes**
O-12 answers Q-4 (how the handover works at weekends, when one shift lasts 24 hours): at weekends the bot posts its draft at the single 09:00 shift change, and the outgoing engineer completes it the same way as on weekdays. It claims to meet R-4 (handover posted in #oncall).

**How the existing system works, per this document**
Shifts change at 09:00 and 21:00 on weekdays and once, at 09:00, at weekends (Problem, I-3). CN-2 decides that a bot reads open incidents from the tracker and active silences from Alertmanager and posts a draft in #oncall, which the outgoing engineer completes with the mitigations in progress; CN-1 fixes what the bot lists. O-12 applies that same flow to the weekend's one shift change, so "the bot", "the 09:00 shift change" and "as on weekdays" are all defined by CN-2, I-3 and the Problem. Its `meets: R-4` is visible: the draft is posted in #oncall as in CN-2. Nothing in the core contradicts it.

No findings.
