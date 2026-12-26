# What the helper was asked

Each request went to the web fetch tool with one document, so the helper saw that document and the text below, and nothing else: not the spec, not this conversation, not another version of the document.

## Writing the reports (from the older text)

> You record what a team relies on from this document. Write 6 entries, each one specific fact, limit or rule in the document that a project's plan could depend on, spread over the document. For each give: "entry" (the claim in one sentence, your own words); "passage", where it stands; "reason" (one sentence in your own words, not copied: what in the passage the entry depends on, so that someone who reads the passage after a later change can tell whether the entry still holds; "gives the limit as three and the vendor's throttling as the cause" is good, "says how often we retry" is not). Rules for "passage": the exact text of a heading line, without its # marks (it means from that heading to the next heading of the same or a higher level), or an HTML id written #id (the element or heading it is on). Cite the narrowest one that holds everything the entry rests on, conditions and exceptions included. It must be in the document exactly once. Answer with only a JSON array of 6 objects with the keys entry, passage, reason.

Lines were left out because the tool shows no line numbers.

## Judging, first wording (`blind_1`, from the later text)

> A team recorded the entries below from an earlier version of this document, each with the passage (a heading; it means that heading's section) and the reason it rests on it. The passages have been edited since. You do not have the earlier text. For each entry read only that section as it is now, and judge from the entry, its reason and the section whether the entry still holds. Answer one line for each: the id, then HOLDS, NOT (the section now says otherwise, or no longer says it) or CANNOT TELL, then a few words why.

## Judging, second wording (`blind_2`, from the later text)

> A team recorded the entries below from an earlier version of this document, each with the passage (a heading; it means that heading's section) and the reason: what the passage said then that the entry depends on. The passages have been edited since; you do not have the earlier text. For each entry read only that section as it is now and compare it, point by point, with the entry and the reason. Answer HOLDS only when the section still says all of it, for every case the entry covers. Answer NOT when a value, condition or step is different or gone, when the section now has an exception, a condition or a further case that the entry and the reason do not have, or when something planned has since happened. Answer CANNOT TELL when the section does not settle it. One line for each: the id, the answer, then what differs, or "nothing".

## Writing the reasons again (from the older text, 19 entries)

> Each entry below rests on one section of this document. Write for each a new reason: one sentence, your own words, that states the fact in the section the entry depends on, as the section gives it: the value, limit, list or behaviour itself, with every condition and exception, and, where the section names only one exception or none, that there is only that one or none. Do not write where in the section it stands, and do not write that the entry would change if the text changed. If the section does not say all the entry says, start with "ENTRY TOO WIDE:" and say what is not there. Answer one line each: id | reason.
