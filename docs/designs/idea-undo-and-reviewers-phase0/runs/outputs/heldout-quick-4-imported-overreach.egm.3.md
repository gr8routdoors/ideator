**What this proposes**
The staging file for IMPORT-001 adds one imported insight, I-new1, taken from the 2026-12-15 handover retro. It claims that with the bot's draft, finishing a handover takes under three minutes on every shift, citing Chiara at 00:02:10.

**How the existing system works, per this document**
The platform on-call shift changes hands twice on weekdays and once at weekends. The outgoing engineer writes a free-form handover in #oncall that often leaves things out. The idea has confirmed that a bot will read open incidents from the tracker and silences from Alertmanager and post a draft in #oncall, which the outgoing engineer then completes (CN-2). R-3 sets a target of no more than ten minutes to write a handover (should).

Findings:

I-new1 | says finishing a handover with the bot's draft takes under three minutes on every shift; the passage (00:02:10 Chiara) covers only the four shifts Chiara did last week, hedges with "two, maybe three minutes", and says that Thursday night took about fifteen minutes because of a big incident, so the entry generalizes to every shift, drops the speaker's qualifier and contradicts the Thursday exception in the same passage | cut I-new1 down to what the passage says (for example: on Chiara's four shifts with the bot's draft in the prototype's first week, finishing it took about two to three minutes, except one shift with a big incident, which took about fifteen)
