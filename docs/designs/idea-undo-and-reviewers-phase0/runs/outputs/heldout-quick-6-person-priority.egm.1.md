**What this proposes**
The import stages one new requirement, R-new1: the bot's draft handover is posted in #oncall at least ten minutes before each shift change. It is imported from the 2026-12-15 handover retro, Grace at 00:04:40, and carries a `should` priority set by Aiko, who says a late draft is covered by a fallback, so missing the ten minutes is not a failed handover.

**How the existing system works, per this document**
The platform team's on-call shift changes at 09:00 and 21:00 on weekdays and at 09:00 at weekends. The outgoing engineer writes a handover in #oncall. The idea has confirmed a bot (CN-2) that reads open incidents and active silences and posts a draft for the outgoing engineer to complete, listing only safe fields (CN-1). Requirements cover what the handover lists (R-1, R-2), how long writing it takes (R-3, should, ten minutes), where it is posted (R-4) and keeping customer data out (R-5).

**Review**
The passage says what R-new1 says: the draft must be in the channel before the shift change, at least ten minutes before. A requirement is the kind the passage supports. The `should` priority is a decision the note records as Aiko's. It differs from the passage's "has to be", but the person may decide against the source, so that is not a finding. The note's reference to O-8 names an entry outside this bundle, and the bundle is not the whole idea, so whether O-8 exists is for the full check. Nothing in the core conflicts with R-new1: R-3's ten-minute writing target fits a draft posted ten minutes early, and the weekend schedule (I-3) still has shift changes to post before.

No findings.
