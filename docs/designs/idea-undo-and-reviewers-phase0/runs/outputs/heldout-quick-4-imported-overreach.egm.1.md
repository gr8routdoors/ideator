**What this proposes**
The import stages one new insight, I-new1: with the bot's draft, finishing a handover takes under three minutes on every shift. It cites Chiara at 00:02:10 of the 2026-12-15 handover retro transcript.

**How the existing system works, per this document**
The platform on-call shift changes hands twice on weekdays and once at weekends. The outgoing engineer writes a free-form handover in #oncall, and it often leaves things out. The idea has decided to build a bot that drafts the handover from the incident tracker and Alertmanager, for the outgoing engineer to complete (CN-2). R-3 aims for writing a handover to take no more than ten minutes.

**Finding**
Severity: Major. Scope: I-new1 and its passage. The entry says more than the passage does. It turns one person's four shifts into "every shift". It drops her hedge ("two, maybe three minutes") and leaves out the Thursday shift she said took about fifteen minutes.

I-new1 | says finishing a handover with the bot's draft takes under three minutes on every shift; the passage (00:02:10 Chiara) covers only her four shifts last week, says "two, maybe three minutes", and says one of those shifts (Thursday night, with a big incident) took about fifteen, so "every shift" and "under three" overreach it | cut I-new1 down to what the passage says: for Chiara's four shifts with the draft, finishing usually took two to maybe three minutes, and about fifteen on a night with a big incident
