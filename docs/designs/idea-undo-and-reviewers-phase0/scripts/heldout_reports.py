"""Reports that build the held-out idea (IDEA-001, "Handover between on-call shifts").

Written for release 4's Phase 0 by a session that has not seen the check reviewer persona.
The domain (a platform team's on-call handover) is not one the persona was tuned or judged
on. REPORTS are applied in order through the writer: (key, date, reconciling, text).
`<<key:X-newN>>` names a placeholder of an earlier report, `<<moved:X-N>>` the identifier
an entry got when a report moved it.
"""

TITLE = "Handover between on-call shifts"
PROBLEM = (
    "The platform team's on-call shift changes hands at 09:00 and 21:00 on weekdays, and once, at 09:00, at "
    "weekends. The outgoing engineer writes a free-form handover message in the #oncall chat channel, and open "
    "incidents, active alert silences and mitigations in progress are often missing from it. Nobody has decided "
    "what a handover must contain, or whether a tool should build it."
)

REPORTS = [
    ("A", "2026-12-01", True, """**R-new1 — Every handover must list each incident open at the time of the handover, with its owner and its next step.**
`stated` · Aiko · 2026-12-01
An incident handed over without a next step gets done twice or dropped.

**R-new2 — Every handover must list each alert silence still active at the end of the shift, with who set it and when it expires.**
`stated` · Chiara · 2026-12-01

**R-new3 — Writing a handover should take the outgoing engineer no more than ten minutes.**
`stated` · Bram · 2026-12-01
*priority:* should · 2026-12-01 · Bram: a target that keeps people writing it, not a hard limit

**R-new4 — The handover must be posted in the #oncall chat channel, where the incoming engineer reads it on a phone.**
`stated` · Aiko · 2026-12-01

**R-new5 — The handover must not show customer data, such as names, e-mail addresses or account IDs, in #oncall.**
`stated` · Grace · 2026-12-01
The #oncall channel includes contractors, who may not see customer data.

**R-new6 — Each listed incident could link to its timeline in the incident tracker.**
`stated` · Femi · 2026-12-01
*priority:* could · 2026-12-01 · Femi: useful, but the incident number is enough to find it

**R-new7 — Changes to paging and escalation policies are out of scope.**
`stated` · Aiko · 2026-12-01
*priority:* won't · 2026-12-01 · Aiko: the paging setup was reviewed in October and is not reopened here

**A-new1 — The incident tracker fills in the owner of every open incident, including incidents opened from its phone app.**
`assumed` · - · 2026-12-01
Nobody has checked incidents opened from the phone app.

**A-new2 — Engineers will fill in a next-step field if the incident form asks for one.**
`assumed` · - · 2026-12-01

**Q-new1 — Should the handover be written by hand from a template, or built by a tool?**
`stated` · Bram · 2026-12-01
The question the rest of the design waits on.

**Q-new2 — Where are alert silences recorded, and can a tool read them?**
`stated` · Chiara · 2026-12-01

**Q-new3 — Does the incoming engineer have to acknowledge the handover?**
`stated` · Grace · 2026-12-01
Grace wants it settled before a tool goes live.

**Q-new4 — How is the handover done at weekends, when one shift lasts 24 hours?**
`stated` · Femi · 2026-12-01
Less urgent than the others: weekend shifts change hands once a day.

**I-new1 — In November, 3 of the 41 incidents were re-opened after a shift change, and in each the handover message did not mention the mitigation in progress.**
`discovered` · incident tracker, incidents tagged reopened, 2026-11-01 to 2026-11-30 · 2026-12-01

**I-new2 — Of the 51 handover messages posted in #oncall in November, 12 mentioned no silence although at least one silence was active.**
`discovered` · #oncall channel export for November 2026, checked against Alertmanager's silence history · 2026-12-01

**I-new3 — At weekends one on-call shift runs for 24 hours, from 09:00 to 09:00.**
`discovered` · paging tool, platform on-call schedule, weekend layer · 2026-12-01
"""),
    ("B", "2026-12-04", True, """**I-new1 — Alertmanager keeps every silence, and its API lists each one with its creator, its comment, and its start and end times.**
`discovered` · Alertmanager API, GET /api/v2/silences · 2026-12-02
**answer <<A:Q-new2>> by I-new1**

**I-new2 — The incident tracker has no next-step field: owners write next steps in free-text notes.**
`discovered` · incident tracker, incident form settings · 2026-12-02

**I-new3 — Incident notes often quote customers: 29 of the 41 November incidents had a customer's name or e-mail address in their notes.**
`discovered` · incident tracker, notes of the incidents opened 2026-11-01 to 2026-11-30 · 2026-12-03

**I-new4 — Silence comments are free text, and 6 of the 58 silences created in November had a customer's account ID in their comment.**
`discovered` · Alertmanager, comments of the silences created 2026-11-01 to 2026-11-30 · 2026-12-03

**I-new5 — The chat platform's bot API can post a message in #oncall, with Markdown lists and links.**
`discovered` · chat platform developer docs, Bots, Posting messages · 2026-12-03

**RK-new1 — A handover built from incident notes or silence comments carries customer data into #oncall.**
`derived` · from I-new3, I-new4 · 2026-12-03
*threatens:* <<A:R-new5>>

**O-new1 — Keep handovers handwritten, from a fixed template with sections for open incidents, active silences and mitigations in progress.**
`stated` · Bram · 2026-12-04
The outgoing engineer copies incidents and silences into the template by hand.
*addresses:* <<A:Q-new1>>
*meets:* <<A:R-new4>>

**O-new2 — Build the handover with a bot that reads open incidents from the tracker and active silences from Alertmanager, and posts a draft in #oncall for the outgoing engineer to complete.**
`stated` · Femi · 2026-12-04
The outgoing engineer completes the draft with the mitigations in progress.
*addresses:* <<A:Q-new1>>
*meets:* <<A:R-new2>>, <<A:R-new4>>
*rests on:* I-new1, I-new5

**O-new3 — Build the handover as a page in the incident tracker instead of a chat message.**
`stated` · Chiara · 2026-12-04
Pages in the tracker do not open in its phone app.
*addresses:* <<A:Q-new1>>
*fails:* <<A:R-new4>>

**O-new4 — Add a required next-step field to the incident form, and show it in the handover.**
`stated` · Aiko · 2026-12-04
*addresses:* IDEA-001
*meets:* <<A:R-new1>>
*rests on:* <<A:A-new2>>

**O-new5 — The incoming engineer acknowledges the handover by replying in its thread within 15 minutes of the shift change.**
`stated` · Grace · 2026-12-04
*addresses:* <<A:Q-new3>>

**O-new6 — No acknowledgement: the incoming engineer reads the handover when first paged.**
`stated` · Bram · 2026-12-04
*addresses:* <<A:Q-new3>>
"""),
    ("C", "2026-12-08", True, """**R-new1 — The outgoing engineer should know that the handover was read before going off shift.**
`stated` · Grace · 2026-12-08
*priority:* should · 2026-12-08 · Grace: expected, but a missing acknowledgement must not keep anyone on shift
**link <<B:O-new5>>** · meets · R-new1
**link <<B:O-new6>>** · fails · R-new1

**I-new1 — The incident naming guide forbids customer names and account IDs in incident titles.**
`discovered` · team wiki, Incident naming guide · 2026-12-08

**move <<B:O-new2>> → CN** · promoted · Chosen at the 2026-12-08 team meeting: the bot drafts the handover and the outgoing engineer completes it.
**confirm <<B:O-new2>>** · Aiko
**answer <<A:Q-new1>> by <<B:O-new2>>**
**move <<B:O-new1>> → D** · killed · Copying by hand is what misses silences today: 12 of 51 November handovers.
**move <<B:O-new3>> → D** · killed · Tracker pages do not open in its phone app, so a page fails the phone requirement.
**move <<B:O-new4>> → CN** · promoted · Agreed at the 2026-12-08 team meeting.
**confirm <<B:O-new4>>** · Aiko

**CN-new1 — The bot lists each incident's number, title, owner and next step, and each silence's alert name, creator and end time, and copies nothing from incident notes or silence comments.**
`stated` · Aiko · 2026-12-08
*rests on:* I-new1, <<B:I-new3>>, <<B:I-new4>>
*mitigates:* <<B:RK-new1>>
*confirmed by:* Aiko · 2026-12-08
**risk <<B:RK-new1>> → mitigated** · The bot copies nothing from incident notes or silence comments.

**Q-new1 — Which bot account posts the handover, and who owns it?**
`stated` · Femi · 2026-12-08
Femi needs the answer before setting up the bot's deployment; it does not change the design.
"""),
    ("D", "2026-12-10", True, """**I-new1 — Incidents opened from the tracker's phone app have no owner until someone edits them on the web.**
`discovered` · incident tracker, the 7 incidents opened from the phone app in November · 2026-12-10
**move <<A:A-new1>> → D** · invalidated · Incidents opened from the phone app have no owner until edited on the web.

**O-new1 — The bot lists an incident with no owner as "owner missing" and asks the outgoing engineer to set one.**
`stated` · Femi · 2026-12-10
*addresses:* IDEA-001
*meets:* <<A:R-new1>>
*rests on:* I-new1

**I-new2 — A prototype of the bot built the draft for the 2026-12-09 21:00 shift change in 4 seconds, from 5 open incidents and 3 active silences.**
`discovered` · prototype run log, handover-bot/runs/2026-12-09T2100.log · 2026-12-10
*supports:* <<moved:O-2>>

**RK-new1 — The bot is down at a shift change, and no draft is posted.**
`stated` · Bram · 2026-12-10
*threatens:* <<moved:O-2>>

**O-new2 — If no draft is posted within five minutes of the shift change, the outgoing engineer writes the handover by hand, with the same sections as the bot's draft.**
`stated` · Bram · 2026-12-10
*addresses:* IDEA-001
*mitigates:* RK-new1
*meets:* <<A:R-new4>>
**risk RK-new1 → mitigated** · The fallback: the outgoing engineer writes the handover by hand.
"""),
    ("E", "2026-12-11", True, """**R-new1 — Tokens that read the incident tracker should be held by an account that only the platform team can change.**
`stated` · Grace · 2026-12-11
*priority:* should · 2026-12-11 · Grace: the security review expects it, but it is not a release blocker

**I-new1 — The ops-bot account already posts alerts in #oncall and is owned by the platform team, but it has no access to the incident tracker's API.**
`discovered` · chat platform admin console, Bots, ops-bot; incident tracker, API tokens page · 2026-12-11

**I-new2 — Alertmanager's API needs a read token, and the platform team can issue one for any bot account.**
`discovered` · infra/alertmanager/values.yaml, auth section · 2026-12-11

**O-new1 — Post the handover from ops-bot, with new read tokens for the tracker and Alertmanager.**
`stated` · Femi · 2026-12-11
*addresses:* <<C:Q-new1>>
*meets:* R-new1
*rests on:* I-new1, I-new2

**O-new2 — Create a new handover-bot account, owned by the platform team, for the handover alone.**
`stated` · Chiara · 2026-12-11
Keeps the handover's tokens apart from ops-bot's.
*addresses:* <<C:Q-new1>>
*meets:* R-new1
"""),
    ("F", "2026-12-12", True, """**I-new1 — Silences can be set without a comment: 14 of the 58 silences created in November had none.**
`discovered` · Alertmanager, comments of the silences created 2026-11-01 to 2026-11-30 · 2026-12-12
*supports:* <<C:CN-new1>>

**A-new1 — The tracker's API limit of 60 requests a minute is enough for one draft at each shift change.**
`assumed` · - · 2026-12-12
Nobody has asked the tracker's admins whether other tools share the limit.

**I-new2 — For the 2026-12-09 21:00 draft, the prototype made 9 requests to the tracker's API: one list of open incidents, one per incident, and three to look up owners' names.**
`discovered` · prototype run log, handover-bot/runs/2026-12-09T2100.log · 2026-12-12
*supports:* A-new1

**Q-new1 — Should the draft flag a silence that expires during the next shift?**
`stated` · Chiara · 2026-12-12
A silence that lapses at 03:00 pages the incoming engineer for an alert the outgoing one had muted.

**O-new1 — Mark each silence that expires within the next 12 hours with "expires this shift".**
`stated` · Chiara · 2026-12-12
*addresses:* Q-new1
*meets:* <<A:R-new2>>

**RK-new1 — With a bot drafting it, the incoming engineer reads the handover less carefully.**
`stated` · Grace · 2026-12-12
*threatens:* <<moved:O-2>>
**link <<B:O-new5>>** · mitigates · RK-new1
"""),
]
