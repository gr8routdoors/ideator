**What this proposes**
The change adds a `supports: O-11` link to I-4, the discovered insight that Alertmanager keeps every silence and that its API lists each silence with its creator, comment, and start and end times. O-11 proposes marking each silence that expires within the next 12 hours with "expires this shift". I-4's listing of end times is what such a mark would be computed from.

**How the existing system works, per this document**
On-call handovers happen in #oncall and often miss incidents, silences and mitigations. CN-2 (confirmed) builds the handover with a bot that reads open incidents from the tracker and active silences from Alertmanager. CN-1 (confirmed) limits which fields are copied. I-16 says Alertmanager drops a silence from its API five days after it expires. That tension with I-4's "every silence" was raised as FL-1 and rejected by Chiara, so it is recorded.

I-4 is CHANGED, not NEW, so only the two contradiction checks apply. The one conflict, I-4 against I-16, is recorded by the rejected FL-1. The new link to O-11 holds: I-4's end times are enough to mark silences that expire within 12 hours. I-4 conflicts with no other entry in the core.

No findings.
