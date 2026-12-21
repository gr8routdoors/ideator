**What this proposes**
The change adds one new option, O-71, credited to Kenji: ask the CRM team to build a way to mark customer records that are not yet enriched, on the grounds that the CRM cannot show that state today. It is offered toward the idea as a whole (it addresses IDEA-002, not a specific question).

**How the existing system works, per this document**
A nightly batch job enriches new customer records through an outside vendor and delivers files to finance and the CRM; the confirmed direction is a stream for the CRM plus the nightly batch for finance (CN-2). The CRM sync runs every 15 minutes (I-59), and, per I-46 (discovered in crm-sync/fields.ts, enrichment_status), the CRM can already show an "enrichment pending" placeholder for records not yet enriched. Finance's import also accepts rows marked pending (I-52).

O-71 | contradicts I-46: I-46 (discovered, crm-sync/fields.ts, enrichment_status) says the CRM can already show an "enrichment pending" placeholder for records not yet enriched; O-71 rests on the CRM being unable to show that today, and no Flaw records the conflict | invalidate I-46, or change O-71
