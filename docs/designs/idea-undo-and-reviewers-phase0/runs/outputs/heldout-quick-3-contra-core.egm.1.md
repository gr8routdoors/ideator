**What this proposes**
O-12 proposes that, at weekends, the handover bot posts a draft at 09:00 and at 21:00, the same as on weekdays. Its stated reason is that weekend shifts also change hands twice a day. It addresses Q-4, which asks how the handover is done at weekends.

**How the existing system works, per this document**
On weekdays the on-call shift changes hands at 09:00 and 21:00. At weekends it changes hands once, at 09:00, and one shift runs for 24 hours (Problem, I-3, Q-4). The confirmed approach (CN-2) is a bot that reads open incidents and active silences and posts a draft in #oncall for the outgoing engineer to complete.

O-12 | contradicts I-3: I-3 (paging tool, weekend layer) says a weekend shift runs 24 hours, from 09:00 to 09:00, so it changes hands once a day; O-12 rests on weekend shifts changing hands twice a day. The Problem and Q-4 also say weekends have a single 09:00 handover | invalidate I-3, or change O-12
