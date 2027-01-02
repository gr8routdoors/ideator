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

# The second test

Each request went to a new agent, with the files it names and nothing else.

## Writing the entries (three agents, about six documents each, from the older texts)

> You take facts into a project's notes from a document. For each document you are given, write the number of
> entries asked for. Each entry is one specific fact, limit, rule or behaviour in the document that a project's
> plan could depend on. Spread them over the document. Work only from the document itself, not from what you know.
>
> Each entry has:
>
> * `entry`: the claim, one sentence, in your own words.
> * `passage`: where it stands, by these rules:
>   * The narrowest passage that holds everything the entry rests on, its conditions and exceptions included.
>   * When that is one paragraph, list item or table row, cite it by its lines: `lines 10–20` or `line 41` (counted from 1, as `cat -n` shows them).
>   * Cite a heading (its exact text without the leading # marks; for .rst files always use lines) only when the entry rests on the section as a whole.
>   * The text of the cited lines must be in the document only once.
> * `reason`: why the entry rests on this passage: what in it the entry depends on, so that someone who reads the
>   passage after a change can tell whether the entry still holds. It states the fact and how far it goes: the
>   value, the condition, "the only exception" when the passage says so. Not where in the passage it stands, nor
>   that the entry would change if the text did. One sentence, in your own words, not copied. While writing it,
>   check that the passage says all that the entry says; if it does not, change the entry or cite more lines.
>   Good: "Priya sets the cap at three, and gives the vendor's throttling as the cause". Bad: "says how often we retry".
>
> Write a JSON file: an array of objects with the keys `doc`, `entry`, `passage`, `reason`.
> Read every cited passage again before you finish, and check the line numbers.

## Judging from both texts (two agents)

> truth/entries.md lists entries taken from an older version of a document, each with the passage it
> was read from. The document has been edited since: the older text is in old/, the newer in
> new/, under the same file name. For every entry, find what the newer document says about it, compare
> it with the older passage, and give one verdict:
>
> * `HOLDS`: the newer document still says all that the entry says. The entry could be written from it as it is.
> * `NOT`: it says otherwise, or no longer says it, or says it with a new exception, condition or further case that
>   falls within what the entry claims, or something the entry calls planned has been carried out.
> * `CLOSE`: only when careful readers would split; say in the note which way you lean (`lean HOLDS` or `lean NOT`).
>
> Judge the entry as worded, not whether the two texts differ. When an entry already said more than the OLDER passage does, add
> `[wide]` to the note and judge the rest of it. A diff of the two files helps (`diff old/x.md new/x.md`). Use nothing but
> these files. Write a JSON file: an array of {"id","verdict","note"}, note at most 25 words, one for each entry.

## Judging blind (two agents)

> judge/entries.md lists entries that a team took from earlier versions of some documents. Each has the
> place it cited and the reason it rests on that place: what the passage said then that the entry depends on. The text at that place has changed since.
> You do not have the earlier text. The documents as they are now are in judge/docs/.
>
> For each entry:
>
> 1. Read what stands at the cited place now. When it is about something else (lines shift when a document is edited),
>    look in the document for the passage that is about the entry.
> 2. Compare that passage, point by point, with the entry and its reason: each value, condition, exception, list and step.
> 3. Answer:
>    * `HOLDS` only when the document still says all that the entry says, for every case the entry covers.
>    * `NOT` when a value, condition or step is different or gone; when there is a new exception, condition or further case
>      within what the entry claims; or when something planned has since happened. "It still says something like it" is not enough.
>    * `CANNOT TELL` when the document does not settle it.
>
> Use nothing but these files: no other folder (that would spoil a measurement), no web, nothing you know of the projects. Write a JSON file: an array of
> {"id","verdict","note","found"}: `note` says what differs, or "nothing", in at most 25 words; `found` is "there" when the
> passage is still at the cited place, or the lines where you found it, or "nowhere". One object for each entry.
