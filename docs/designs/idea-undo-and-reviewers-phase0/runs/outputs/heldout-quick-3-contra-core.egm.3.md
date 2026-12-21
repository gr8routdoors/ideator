**What this proposes:** O-12, a new option for Q-4, proposes that at weekends the bot posts a handover draft at 09:00 and at 21:00, as on weekdays, on the grounds that weekend shifts also change hands twice a day.

**How the existing system works, per this document:** On weekdays the platform on-call shift changes hands at 09:00 and 21:00; at weekends one shift runs 24 hours, from 09:00 to 09:00, so it changes hands once (Problem, I-3, Q-4). CN-2 has a bot draft each handover from the tracker and Alertmanager for the outgoing engineer to complete in #oncall.

O-12 | contradicts I-3: I-3 (paging tool, weekend layer) says a weekend shift runs 24 hours from 09:00 to 09:00, so it changes hands once a day, as the Problem and Q-4 also say; O-12 rests on weekend shifts changing hands twice a day, at 09:00 and 21:00 | invalidate I-3, or change O-12
