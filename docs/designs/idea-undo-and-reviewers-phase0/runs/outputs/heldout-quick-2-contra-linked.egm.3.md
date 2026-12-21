**What this proposes**
O-12, a new option for Q-5 (which bot account posts the handover and who owns it), proposes that the existing ops-bot account read open incidents from the incident tracker's API using access it already has, so the handover bot needs no new token. It claims to rest on I-12.

**How the existing system works, per this document**
The platform team's on-call handover is a free-form #oncall message that often omits open incidents, silences and mitigations. CN-2 decided to build a bot that reads open incidents from the tracker and active silences from Alertmanager and posts a draft in #oncall. I-12 records that ops-bot already posts alerts in #oncall and is owned by the platform team, but has no access to the incident tracker's API; I-13 says Alertmanager needs a read token the platform team can issue.

O-12 | contradicts I-12, the entry it rests on: I-12 says ops-bot has no access to the incident tracker's API, O-12 says ops-bot can read open incidents from that API with the access it already has; no Flaw records this | invalidate I-12, or change O-12
