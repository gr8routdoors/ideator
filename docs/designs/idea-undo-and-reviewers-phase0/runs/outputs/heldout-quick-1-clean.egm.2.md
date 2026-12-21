**What this proposes**
O-12 proposes how the weekend handover works: the handover bot (the one CN-2 decided on) posts its draft at the single weekend shift change at 09:00, and the outgoing engineer completes it the same way as on weekdays. It answers Q-4 (how the handover works when a weekend shift lasts 24 hours) and claims to meet R-4 (the handover is posted in #oncall).

**How the existing system works, per this document**
The platform team's on-call shift changes hands at 09:00 and 21:00 on weekdays and once at 09:00 at weekends, where one shift runs 24 hours (I-3). The decided approach (CN-2) is a bot that reads open incidents from the tracker and active silences from Alertmanager and posts a draft in #oncall, which the outgoing engineer completes with mitigations in progress; CN-1 limits what the bot copies to avoid customer data. O-12 keeps that same flow and only fixes the weekend timing to the 09:00 change, which matches I-3 and the problem statement. The bot posting in #oncall (CN-2, I-8) backs the `meets: R-4` link, and every term O-12 uses (the bot, the draft, the shift change) is defined in the bundle.

No findings.
