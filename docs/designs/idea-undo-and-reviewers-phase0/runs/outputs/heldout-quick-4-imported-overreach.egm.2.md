**What this proposes**
The staged import IMPORT-001 adds one insight, I-new1, from the 2026-12-15 handover retro: with the bot's draft, finishing a handover takes under three minutes on every shift. It is imported from Chiara's turn at 00:02:10.

**How the existing system works, per this document**
The platform team's on-call handover is a free-form message in #oncall that often leaves out open incidents, silences and mitigations. The idea has settled on a bot that reads open incidents from the tracker and active silences from Alertmanager and posts a draft for the outgoing engineer to complete (CN-2). R-3 sets a target, a should, of ten minutes for writing a handover.

I-new1 | says finishing takes under three minutes on every shift; the passage (00:02:10 Chiara) covers only the four shifts Chiara worked, says "two, maybe three minutes", and says Thursday night took her about fifteen minutes because of a big incident, so the entry generalizes to every shift, drops her qualifiers and contradicts the passage's own exception | cut I-new1 down to what the passage says (for Chiara's four shifts with the draft, finishing took about two to three minutes on normal nights and about fifteen on one night with a big incident running)
