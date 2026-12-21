**What this proposes**
The change adds a `supports: O-11` link to I-4, the discovered insight that Alertmanager keeps silences and its API lists each with creator, comment, and start and end times. O-11 proposes marking silences that expire within 12 hours as "expires this shift"; I-4's end times are what make that option buildable.

**How the existing system works, per this document**
On-call handovers in #oncall are free-form and often miss incidents, silences and mitigations. CN-2 (confirmed) builds the handover with a bot reading the tracker and Alertmanager, resting on I-4 and I-8. I-16 says Alertmanager drops a silence from its API five days after it expires; the conflict between that and I-4's "every silence" was raised as FL-1 and rejected by Chiara (the handover needs only active silences, which the API lists).

The only possible contradiction (I-4 against I-16) is recorded by the rejected FL-1, so it is not a finding. The new supports link to O-11 makes sense, and I-4 does not conflict with any other core requirement, conclusion or insight (I-14's comment-less silences fit with an API that lists an empty comment). I-4 is CHANGED, not NEW, so the provenance and readability checks do not apply.

No findings.
