**What this proposes**
The change adds one insight, I-10: per release 0.1's report code (plugins/idea/lib/idea/report.py at tag v0.1.0), the record refuses `imported` provenance in every report, so a claim from a document can be recorded only as a `stated` entry. It is linked to I-4 with `narrows`, presenting itself as a limit on I-4.

**How the existing system works, per this document**
The idea is about importing sources (transcripts, wiki pages, chat threads) into idea files in release 2. The problem and I-4 say that in release 0.1 the agent can already record claims from a document one by one with `imported` provenance, just with no help with the rest; I-5 says the grammar lets an imported claim enter as an insight or assumption. I-10 says the opposite of I-4: imported provenance is refused everywhere.

I-10 | contradicts I-4: I-4 says release 0.1 already lets the agent record claims from a document one by one with imported provenance, I-10 says release 0.1 refuses imported provenance in every report so such claims can only be stated; refusing it in every report is not a limit on I-4 but its negation, so the narrows link does not settle it, and no Flaw records it (I-10 also clashes with the Problem's same claim and with I-5, which has imported claims entering as insights or assumptions) | invalidate I-4, or change I-10
