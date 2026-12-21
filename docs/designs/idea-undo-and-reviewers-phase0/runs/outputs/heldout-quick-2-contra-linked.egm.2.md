**What this proposes**
O-12 answers Q-5 (which bot account posts the handover, and who owns it) by having the existing ops-bot account read open incidents from the incident tracker's API using access it already holds, so that no new token is needed. It cites I-12 as its basis.

**How the existing system works, per this document**
The on-call handover is a free-form message in #oncall; the confirmed design (CN-2) is a bot that reads open incidents from the tracker and silences from Alertmanager and posts a draft. I-12 records that ops-bot already posts alerts in #oncall and is owned by the platform team, but has no access to the incident tracker's API. I-13 notes Alertmanager needs a read token that the platform team can issue; R-9 wants tracker tokens held by an account only the platform team can change.

O-12 | contradicts I-12, the entry it rests on: I-12 says ops-bot has no access to the incident tracker's API, O-12 says ops-bot can read open incidents from that API with the access it already has, needing no new token; no Flaw records this | invalidate I-12, or change O-12
