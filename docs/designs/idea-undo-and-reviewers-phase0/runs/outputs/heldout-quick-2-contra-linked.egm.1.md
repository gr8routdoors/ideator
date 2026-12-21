**What this proposes**
The change adds O-12, an option answering Q-5 (which bot account posts the handover, and who owns it): let the existing ops-bot account read open incidents from the incident tracker's API using the access it already has, so the handover needs no new token. It is stated by Femi and rests on I-12.

**How the existing system works, per this document**
The platform team's on-call handover is a free-form message in #oncall that often misses open incidents, silences and mitigations. The confirmed direction (CN-2) is a bot that reads open incidents from the tracker and active silences from Alertmanager and posts a draft in #oncall. I-12 records that ops-bot already posts alerts in #oncall and is owned by the platform team, but has no access to the incident tracker's API; I-13 says Alertmanager needs a read token the platform team can issue.

**Findings**

O-12 | contradicts I-12, the insight it rests on: I-12 (discovered from the tracker's API tokens page) says ops-bot has no access to the incident tracker's API, while O-12 says ops-bot can read open incidents from that API with the access it already has, needing no new token; no Flaw records this | invalidate I-12, or change O-12 (for example, give ops-bot a new tracker token held by the platform-owned account, as R-9 expects)
