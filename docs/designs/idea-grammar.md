# The idea grammar

*   **Author:** Devon
*   **Status:** Reviewed (EGM stages 5–8, round 2). Release 1 (v0.1.0) implements it as it stood before release 2; release 2 (v0.2.0) implements the additions listed below
*   **Date:** 2026-12-15
*   **Companion to:** [`idea-plugin.md`](idea-plugin.md), the design of the `idea` plugin

--------------------------------------------------------------------------------

This document defines what an idea is made of and the rules for how the parts fit together. It is a companion to the plugin design: the problem being solved, the goals, the non-goals and the plugin's risks are in [`idea-plugin.md`](idea-plugin.md) and are not repeated here.

**Who owns what.** This document owns the *grammar*: the kinds of entry, links and notes, which changes are legal, the exact text of an idea file, of a report and of an import staging file, how a report is applied, and the invariants a valid file satisfies. The plugin design owns the *machinery*: the commands and their flags, the hooks, the index, the settings and the skill. Each rule lives in one of the two documents only; the other points to it.

**Words from the plugin design used here.** The *writer* is the plugin's script (`bin/idea`), which makes every change to an idea file. `idea check` is its command that verifies the invariants in §11. A *report* is what the agent sends the writer for one turn (§10). The *person* is the human working on the idea; the *agent* is Claude, following the plugin's skill. The *ideas folder* is where idea files live (`.ideas/` by default). The *idea standard* is the plugin's written guide to the judgments in §12, which a fresh-context reviewer (the *fresh-reader check*) applies.

Release 1 implements all of this document as it stood before release 2. Release 2 ([`idea-import.md`](idea-import.md)) adds: imported entries of every kind a new entry can have, the `also in` note and the `cite` directive, open conflicts, take-downs from another idea, and import staging files (§13). Release 3 ([`idea-hostile-review.md`](idea-hostile-review.md)) adds Flaws (kind `FL`, §3): the `reviewed` provenance, the `targets` link, the `fixed by` note, the `## Flaws` section, the `flaw` directive, `rejected` History rows, and reopening and re-adding Flaws. It retires the `contradicts` link and open conflicts: a contradiction is a Flaw (§4). Passages changed in release 3 are marked *(release 3)*. Release 5 ([`idea-sources.md`](idea-sources.md)) adds sources: the `## Sources` section, the citation of a source with its hash and its reason in `imported` provenance, `also in` and `cite`, and staged sources (§10, §13). Passages it changed are marked *(release 5)*.

## Part 1: The model

### 1. The parts at a glance

```text
idea ─┬─ header ............ identity, status, dates, counters
      ├─ problem ........... what is being thought through, in the person's words
      ├─ entries ........... numbered claims, each of one kind:
      │     on the ladder:  assumption · question · option · insight · conclusion
      │     beside it:      requirement · risk · flaw · discarded
      │     each entry has: provenance (where it came from), links (to other entries)
      │     and notes (dated facts about the entry, such as who confirmed it)
      ├─ resolution ........ how and when the idea was closed or restored
      └─ history ........... every identifier that stopped being used, and where its content went
```

An **idea** is one problem being thought through. It lives in one file and is read alone. The **re-entry test**: a reader with only the file can state the problem, the current conclusions and the open questions, and can say which open question to work next.

### 2. Ideas

**Identity.** An idea's ID is `IDEA-` followed by a number of at least three digits (`IDEA-001`, …, `IDEA-999`, `IDEA-1000`). The ID is the idea's only name: it is cited by ID, never by path. The next idea's number is one more than the highest number among existing ideas. Ideas are never deleted, so numbers are not reused, except by a quick undo of the merge that opened one, which leaves the files as if it had never been opened *(release 4,* [`idea-undo-and-reviewers.md`](idea-undo-and-reviewers.md)*)*.

**Statuses.**

| Status | Meaning | Where the file is |
|---|---|---|
| `active` | Being thought through | `<ideas folder>/IDEA-NNN.md` |
| `resolved` | The person confirmed the problem is answered | `<ideas folder>/IDEA-NNN.md` |
| `abandoned` | Stopped without an answer, with a reason | `<ideas folder>/.archive/IDEA-NNN.md` |
| `superseded` | Replaced by another idea, which is named | `<ideas folder>/.archive/IDEA-NNN.md` |

Only an `active` idea can change, except that an entry of a resolved idea can be taken down from an active idea (§5). A closed idea (any other status) can only be restored to `active`, with one exception: a `resolved` idea can be marked `superseded` directly when newer thinking replaces it. Resolved ideas stay beside active ones, so their path never changes; only ideas given up on or replaced move to `.archive/`.

```mermaid
stateDiagram-v2
    [*] --> active: open, or fork from another idea
    active --> active: report · prune · fork (as source) · retitle · budget
    active --> resolved: resolve (person confirms; summary)
    active --> abandoned: archive (reason)
    active --> superseded: archive (reason, replacing idea)
    resolved --> superseded: archive (reason, replacing idea)
    resolved --> resolved: take-down from another idea
    resolved --> active: restore
    abandoned --> active: restore
    superseded --> active: restore
```

**Closing is the person's decision.** No rule over the entries decides when an idea is finished. Conclusions can exist while the problem is still open, and an insight that no conclusion used is still true. Closing records the person's one-line summary and lists what is still open: questions, risks that are not closed (including risks in other ideas that threaten this one's entries), and conclusions that fail a `must` requirement. None of these blocks closing; an open Flaw (§4) blocks resolving, not archiving (§8) *(release 3; release 2's open conflicts are retired)*. Every entry stays where it is.

### 3. Entries

An entry is one claim. Each has an **identifier** (a kind prefix and a number, such as `I-3`), a one-line **headline**, a **provenance**, optional body text, and a tail of **links** to other entries and **notes**, in the order they were added.

**Kinds.**

| Prefix | Kind | What it claims | What it needs |
|---|---|---|---|
| `R` | Requirement | Something the problem demands of an answer, with a priority (below) | A source: said by a person or found |
| `A` | Assumption | Something taken as true without evidence yet | Nothing; bottom rung |
| `Q` | Question | Something not yet known. Headlines are written as questions | Nothing; bottom rung |
| `O` | Option | A candidate answer being weighed, to one question or to the whole problem | Nothing; bottom rung |
| `I` | Insight | Something learned | **Evidence**: found in the repository or elsewhere, said by a person, or reasoned from entries that have evidence themselves |
| `CN` | Conclusion | Something decided | **Confirmation**: a person agreed to it, or the evidence it rests on is decisive enough that agreeing would be a formality. Who confirmed it may be recorded (below) |
| `RK` | Risk | Something that could go wrong, attached to the entries it threatens | A source, like any entry. Has a state (below) instead of a rung |
| `FL` | Flaw | A problem found in the idea, with a type, attached to the entries it targets *(release 3)* | A reviewer: `reviewed` provenance (below) |
| `D` | Discarded | Something no longer held | Arrives only by a move (§5); keeps its original provenance and gains the reason it was discarded |

An identifier is **live** while it heads an entry, wherever that entry is, including under `Discarded`. An entry is **standing** if it is live, not discarded, not set aside, and has no `invalidated by` note. An entry with an `invalidated by` note, or a `set aside` note naming an entry of another idea, is **taken down from another idea**. A question is **open** while it is standing and under `Open questions`.

**The maturity ladder.** Assumptions, questions and options sit at the bottom, insights above them, conclusions at the top. An entry claims the kind it has earned, no more: an unconfirmed conclusion is an insight; an unevidenced insight is an assumption or a question. Leaving an entry on a lower rung costs nothing, and promoting it early costs a lot, because other entries come to rest on it. Whether an entry has earned its kind is a **judgment** (§12); the writer does not decide it.

Requirements, risks, Flaws and discarded entries are not on the ladder. Requirements describe the problem; risks attach to other entries; Flaws record problems found in the idea; discarded entries are what fell off.

**Requirements and priority.** A requirement describes the problem: what any answer has to respect. Its priority, in MoSCoW terms:

| Priority | Meaning |
|---|---|
| `must` | An answer that fails it is not an answer. The default when no priority is given |
| `should` | Expected; failing it needs a reason |
| `could` | Wanted if it costs little |
| `won't` | Explicitly out of scope, recorded so it is not raised again |

Options and conclusions are weighed against requirements with `meets` and `fails` links (§4). A standing conclusion that `fails` a standing `must` requirement is a **warning**: `idea check` shows it, and closing lists it, but it never blocks anything.

**Options.** An option is a candidate answer, kept visible whether or not it is chosen. It `addresses` one or more questions, or the idea's problem as a whole. Choosing an option is promoting it to a conclusion; rejecting it is killing it into `Discarded`, where History keeps its trail. Choosing an option does not answer the question it addresses; the report that chooses it normally also answers the question with the new conclusion (§10).

**Risks.** A risk is something that could go wrong with the entries it `threatens`: any kind of entry, in this idea or another. It is off the ladder and is never moved. Because links are followed forward through History (§6), a risk stays attached to an entry as that entry is promoted, demoted or renumbered. A risk's **state** is the latest `state` note on it, or `open` if it has none:

| State | Meaning |
|---|---|
| `open` | Not yet dealt with |
| `mitigated` | Something reduces it enough. Entries that do so may link to it with `mitigates` |
| `accepted` | A person decided to live with it; the note names them |
| `closed` | No longer relevant. The risk leaves the file and becomes a History row (§6); it is not a note |
| `happened` | It came about, and caused another entry (for example an insight or a question). Like `closed`, the risk leaves the file and becomes a History row, which points to the entry it caused |

When every entry a risk threatens is **gone** (followed forward, it ends at a discarded entry, a closed risk or *(release 4)* a `withdrawn` row, or the chain passes through a `pruned` row), the risk is reported, not closed: whether it still matters is a judgment.

**Flaws** *(release 3)*. A Flaw records a problem a reviewer found in the idea: who raised it (its **reviewer**, in its `reviewed` provenance), what kind of problem it is (its **type**), and the entries it is about (its **targets**, named by its `targets` link, §4). It is off the ladder, like a risk: no move or entry merge takes a Flaw ("FL-2 is a Flaw: fix, accept or reject it"), no link sets one aside, and no link but `targets` may be on a Flaw or point to one. `cite` does not apply to a Flaw, and a fix may not be a Flaw. The type is written in the heading, before the headline (`**FL-3 — gap: No rollback is described**`, §9), and a Flaw keeps it for its whole life:

| Type | Means | Targets |
|---|---|---|
| `contradiction` | Two entries cannot both hold | Exactly two, at least one in this idea; the only type that may name an entry of another idea |
| `inconsistency` | Entries that can both hold but disagree in a way a reader trips on: two names for one thing, numbers or units that do not match, scope stated two ways | One or more |
| `error` | An entry is wrong: against the repository, a source, arithmetic or a stated fact | One or more |
| `gap` | Something the problem needs that no entry covers: a requirement, a case, a question, a risk | None, or the entries whose coverage falls short |
| `unsupported` | An entry claims more than its provenance and links show | One or more |

A Flaw is **open** while it is under `## Flaws` (not under `### Fixed`) and its state is not `accepted`. Its **state** is its latest `state` note (`open` or `accepted`), or `open` without one. It is closed in one of three ways, each recorded with the person's name and reason (§5): **fixed** (it moves under `### Fixed` with a `fixed by` note naming its **fix**, the entry that settles it), **accepted** (it stays, with a `state` note; a contradiction cannot be accepted) or **rejected** (it leaves the file as a `rejected` History row). A fixed Flaw whose fix stops standing is reopened, or re-added if it was pruned (§5).

**Fixes** *(release 3)*. A fix is of one of two kinds, decided when the fix is checked and never stored:

*   **(a) a change made in the same report**: the fix is a new entry of the report, the entry a move in the report produced (a demoted or corrected entry), or a new entry that `supersedes` a target; followed forward, it stands and is not a Flaw. An existing entry the report did not add or move is not a fix, and a target that still stands with the identifier the Flaw cites is never one.
*   **(b) a target taken down**: the fix, followed forward, ends where one of the Flaw's targets, followed forward, ends, and that entry no longer stands (discarded, set aside, invalidated from another idea, a closed risk, gone through a `pruned` row, or *(release 4)* withdrawn: it ends at a `withdrawn` row). A contradiction is fixed only this way. A target that ends at a `withdrawn` row is gone, for a Flaw as for a risk; such a fix always stands.

A fix **stands** while: for (b), always (nothing brings back an entry taken down, §4); for (a), the fix, followed forward, stands, or is set aside by `supersedes` and the superseding entry, followed forward, stands; and, when the fix is the entry a move of a target produced, it is not a conclusion (re-promoting a demoted target undoes the fix). A target in an archived idea is not taken down.

**Provenance.** Every entry says where it came from, with a date:

| Kind | Meaning | Source given |
|---|---|---|
| `reviewed` | Raised by a reviewer *(release 3)*. Only on Flaws, and every Flaw has it except a re-added Flaw, which is `derived` from the pruned one (§5) | The reviewer, named as a person is (no `, ` and no `; `) |
| `stated` | A person said it. This covers only what they actually said: invented detail beneath their headline is a separate `derived` entry | The person's name |
| `discovered` | Found by looking | The file, command or place |
| `derived` | Reasoned from other entries | `from` and the entries it was reasoned from |
| `assumed` | Taken as true for now | none |
| `imported` | Taken from another document | A citation *(release 5)*: a source of the idea (§9), the passage (a timestamp and speaker, a heading, an id in the page or a line range), a hash of that passage, the date and the reason the entry rests on it |

A new entry with `imported` provenance may be of any kind a new entry can have (`D` entries are never new, §5). A conclusion with `imported` provenance, new or reached by a move, must carry a `confirmed by` note naming the person who agreed to it (§11, invariant 10); for an import, that is the person who approved it. A claim taken from a person speaking in a recorded source is `imported`, not `stated`: `stated` is for what a person says in the session, and the passage of an imported entry names the speaker. The form of a passage, and how the writer finds it in the source, are in [`idea-sources.md`](idea-sources.md), "A citation". A new imported requirement always carries a `priority` note, even for `must`.

**Notes** are dated facts about an entry, appended to its tail. Each note kind on an entry is a history of its own: the latest one counts (except `also in`, where each note counts), and earlier ones stay as a record.

| Note | On | Meaning |
|---|---|---|
| `confirmed by` | conclusions | Who agreed to it, and when. Optional, except on an imported conclusion. If the conclusion is later moved, the note moves with it and records that it was once confirmed |
| `priority` | requirements | The requirement's priority, and when and why it was set. No note means `must` |
| `reopened` | questions and Flaws | Written by the writer when the question's answer stopped standing, or a fixed Flaw's fix stopped standing (§5) |
| `state` | risks and Flaws | The risk's state (`open`, `mitigated` or `accepted`), when, why, and for `accepted` who. On a Flaw *(release 3)*: `accepted` or `open` (an acceptance withdrawn), each with when, who and why |
| `fixed by` | Flaws | *(release 3)* The entry that settles the Flaw (its fix), when, who decided and why. Its entry is a citation. The latest counts; earlier ones stay as a record |
| `set aside` | any kind | Written by the writer when a `kills` or `supersedes` link to the entry is recorded (§4): when, and by which entry. A set-aside entry stays where it is but is no longer standing. In a resolved idea, it is also written when an entry of an active idea kills this one (§5), and then names that entry with its idea |
| `also in` | any kind | *(release 5)* A further passage the entry rests on: a citation as in `imported` provenance, whose reason says how. The passage may say the same as the entry, or something else it needs. Unlike other notes, every `also in` note counts, not only the latest, and none replaces the provenance line. One may take the place of an earlier citation of the entry, which stays as a record but is no longer compared with its source ([`idea-sources.md`](idea-sources.md), "Citing again"). One source may be cited many times, by many entries or by one, each time with its own reason; no citation is joined with another or dropped as a repeat |
| `invalidated by` | any kind | Written by the writer, only in a resolved idea, when an entry of an active idea invalidates this one (§5): when, and by which entry. The entry stays where it is but is no longer standing. The `invalidates` link limits which kinds can carry it |

### 4. Links

A link is a typed pointer from one entry to others. Links make the reasoning traceable: what a conclusion rests on, what an option meets, what a risk threatens.

| Link | Meaning | Allowed on | Points to |
|---|---|---|---|
| `rests on` | This entry is only as good as those | any kind | entries, in this idea or another |
| `supports` | This entry is evidence for those | any kind | entries, in this idea or another |
| `narrows` | This entry limits the scope of those | any kind | entries, in this idea or another |
| `kills` | This entry rules those out, and sets them aside | any kind | standing questions, options or insights, in this idea |
| `supersedes` | This entry replaces those, and sets them aside | any kind | standing entries of the same kind, in this idea |
| `contradicts` | Retired in release 3: read, followed forward and cited, but no report writes it, and in a migrated idea it has no effect | any kind | entries, in this idea or another |
| `targets` | This Flaw is about those *(release 3)* | flaws | standing requirements, assumptions, questions, options, insights, conclusions or risks, in this idea; for a contradiction, also in another idea that is active or resolved |
| `addresses` | This option is a candidate answer to those | options | questions in this idea, or this idea's own ID (the whole problem) |
| `meets` | This answer satisfies those requirements | options and conclusions | requirements, in this idea or another |
| `fails` | This answer does not satisfy those requirements | options and conclusions | requirements, in this idea or another |
| `threatens` | This risk could harm those | risks | entries, in this idea or another |
| `mitigates` | This entry reduces those risks | any kind | risks, in this idea or another |
| `answered by` | This question was answered by that entry (added by *answer*) | questions | one standing insight or conclusion, in this idea or another |
| `forked to` | This question became its own idea (added by *fork*) | questions | one idea ID |
| `forked from` | This idea started as that question (added by *fork*) | the idea itself, under its title | one question in another idea |
| `invalidates` | This entry shows that one no longer holds (added by *take-down from another idea*, §5) | insights and assumptions | one standing requirement, assumption, insight or conclusion in another idea that is resolved |

**Links on and to Flaws** *(release 3)*. A Flaw carries only `targets` links, and no other link may point to a Flaw. A contradiction carries exactly one `targets` link, with exactly two different entries (also once followed forward), at least one in its own idea, written with the Flaw. An `inconsistency`, `error` or `unsupported` Flaw has at least one target, written with it; a gap may have none. An open Flaw other than a contradiction may gain targets later with `link FL-n · targets · E`; a contradiction, a fixed Flaw and an accepted one may not ("FL-1 is a contradiction: its two targets are fixed when it is raised"). Following a target forward stops at a `pruned` row: a pruned target is gone, as for risks (§3). Otherwise targets follow forward as every citation does.

Links are only ever added, never edited or removed. "Allowed on" and "Points to" are checked when the link is written, against the kinds at that moment; a link to an entry in another idea is checked against that idea's file. Later, a link to an entry that moved still holds: it is followed forward through History (§6). A link or note that was allowed when written stays allowed when its entry is moved (§11, invariant 7).

**Links that set aside.** A `kills` or `supersedes` link changes its targets: the writer adds a `set aside` note to each, and they stop standing. A set-aside question no longer counts as open. Because this changes what is already in the file, these two links are accepted only in a reconciling report (§10). A link cannot set aside its own entry. A set-aside entry can still be moved, for example killed into `Discarded`; nothing un-sets it. A *take-down from another idea* (§5) also writes a `kills` link to an entry of a resolved idea, whose `set aside` note then names the killing entry with its idea; no report writes one otherwise.

**Flaws** *(release 3; this paragraph replaces release 2's "Contradictions")*. A contradiction is recorded as a Flaw of type `contradiction` with two targets (§3). An open Flaw holds back what it bears on: a conclusion cannot be confirmed while an open Flaw targets the conclusion or an entry of its dependency set (the entries it depends on, followed transitively and across ideas, as [`idea-import.md`](idea-import.md) defines it), whether the Flaw is in this idea or in another active idea; and an idea cannot be resolved while it has any open Flaw, with or without targets, or while an open Flaw of another active idea targets an entry of the idea or of its dependency set (§5, §8). A Flaw targets a conclusion when one of its targets, followed forward, is that conclusion. A target set aside by a `kills` or `supersedes` link in the same report counts, for that report, as the entry whose link set it aside; one set aside by `supersedes` earlier counts as the entry that superseded it. A contradiction one of whose targets is in an abandoned or superseded idea neither gates nor counts. Accepted and fixed Flaws gate nothing. Open questions never block anything. Requirements of any priority, `won't` included, contradict like any other entries.

**Release 2's contradictions** *(release 3)*. Release 2 recorded a contradiction with a `contradicts` link; a pair of standing entries joined by one, followed forward, each side's idea active or resolved and at least one active, was an *open conflict*, which blocked every confirmation in its ideas and their resolving. Release 3 retires the link: no report writes it, and in a *migrated* idea (one whose file has `## Flaws`, §9) it has no effect. An idea file without `## Flaws` was written by an earlier release and is *not yet migrated*; its open pairs are *legacy conflicts*. The writer migrates the whole ideas folder at its first write: every legacy conflict becomes exactly one open contradiction Flaw, `reviewed` by `release 2 contradicts link` ([`idea-hostile-review.md`](idea-hostile-review.md), "Migrating release 2's contradictions"), and the `contradicts` links stay in the files as a record.

**What `idea check` reports beyond the invariants** (it never fails on these):

*   **warning:** a standing conclusion that `fails` a standing `must` requirement; a resolved question answered from another idea whose answer no longer stands; an open contradiction Flaw that targets the entry answering a resolved question here (the answer followed forward) *(release 3; release 2 read `contradicts` links)*; a pruned question whose answer was taken down from another idea, and that has not been re-added (§5); *(release 3)* an idea not yet migrated, with each legacy conflict; a standing conclusion targeted by an open Flaw; a fixed Flaw whose fix was taken down from another idea (invariant 14); a pruned Flaw whose fix no longer stands and that has not been re-added; *(release 4)* a standing conclusion whose dependency set reaches a withdrawn entry (one that ends at a `withdrawn` row, §5);
*   information: a risk in another idea, not closed, that threatens an entry here; an entry set aside by an entry that no longer stands (this covers a kill from another idea); an entry invalidated by an entry that no longer stands, which stays invalidated (neither is listed when the idea that took the entry down cannot be read: invariant 4 already fails the citation); an entry that `rests on` an entry now discarded; an entry that `rests on` an entry taken down from another idea; a risk whose threatened entries are all gone; *(release 3, in place of release 2's pairs that contradict each other)* each open and accepted Flaw, by type; an open Flaw whose targets are all gone; an open contradiction of another active idea that targets an entry here; in a migrated idea, each `contradicts` link ("release 2 link, no longer in effect"), and each one between two resolved ideas (not migrated); *(release 4)* any other standing entry that cites a withdrawn entry, by a link or its `derived` from-list.

**Citations.** A citation is an identifier in one of these places: a link line, the `from` list of a `derived` provenance, the identifier in a `reopened` note, the identifier in a `set aside` note, the identifier in an `invalidated by` note, the identifier in a `fixed by` note *(release 3)*, and the *Old* and *New* columns of History. The identifier in a `set aside` note may name another idea. Every citation must name an allocated identifier (§6). An identifier anywhere else (headlines, body text, reasons, History notes) is prose: it is not checked and does not count as a link.

### 5. Changes to entries

Every change to an idea is one of these, applied by the writer, which also updates the header and History in the same write. All but *prune*, *fork* and the closing changes arrive in a report (§10).

| Change | What happens | History row | Counted in `movements` |
|---|---|---|---|
| **add** | A new entry is filed at the end of its kind's section with the next number for its prefix. `D` entries cannot be added, only reached by a move | none | no |
| **link** | A link line is appended to a live entry's tail | none | no |
| **move** | A live entry's content is re-filed under a new kind with the next number for that prefix. Provenance, body and tail are unchanged; the headline is unchanged unless the move gives a new one. A move to `D` adds the first body line `Invalidated: <reason>` or `Killed: <reason>` | old → new, with the move's operation; if the headline changed, the note ends `(was: "<old headline>")` | yes |
| **merge** | One entry is removed because it says the same as another standing entry of the same kind. The removed entry's tail is dropped, except that the removed entry's citations that are still compared, its `imported` provenance first, each as an `also in` note without its `in place of` *(release 5; before it, only its `also in` notes)*, and its `invalidates` links and `kills` links into another idea, are appended to the kept entry, in order; citations to it follow forward to the kept entry | removed → kept, `merged`, note keeps the removed headline | no |
| **answer** | An open question moves, with its number, into `Resolved`, and gains an `answered by` link, to an entry in this idea or another | none | no |
| **prune** | An answered question is removed to save space. *(release 3)* A fixed Flaw whose fix stands and leads to an entry of this idea is removed likewise | removed → answering entry, `pruned`, note is exactly its headline. For a Flaw: removed → its fix followed forward, `pruned`, note `<reviewer>; <type> of <targets>: <headline>` (`<reviewer>; <type>: <headline>` with no target), its targets as cited, joined by `, ` | no |
| **fork** | An open question becomes a new idea; both sides gain a fork link | none | no |
| **confirm** | A conclusion gains a `confirmed by` note | none | no |
| **prioritize** | A requirement gains a `priority` note | none | no |
| **risk state** | A risk gains a `state` note (`open`, `mitigated` or `accepted`) | none | no |
| **close risk** | The risk is removed, as `closed`, or as `happened` with the entry it caused | removed → `-`, `closed`; or removed → caused entry, `happened`; the note keeps its headline and the reason | no |
| **set aside** | Done by the writer, never asked for: each target of a new `kills` or `supersedes` link gains a `set aside` note | none | no |
| **reopen** | Done by the writer, never asked for: a resolved question whose answer no longer stands goes back to `Open questions` with its number and gains a `reopened` note (below) | none | no |
| **re-add** | Done by the writer, never asked for: a pruned question whose answer no longer stands comes back as a new question (below) | none | no |
| **cite** | A standing entry gains an `also in` note | none | no |
| **fix** *(release 3)* | `flaw FL-n → fixed by E` · person · reason: an open Flaw moves into `### Fixed`, in number order, and gains a `fixed by` note naming E as it is once the report is applied. An accepted Flaw is fixed only after its acceptance is withdrawn (`→ open`, which may be earlier in the same report) | none | no |
| **flaw state** *(release 3)* | `flaw FL-n → accepted` or `→ open` · person · reason: the Flaw gains a `state` note | none | no |
| **reject** *(release 3)* | `flaw FL-n → rejected` · person · reason: the Flaw is removed | removed → `-`, `rejected`, note `<person>: <reason> (was: "<type> of <targets>: <headline>")`, its targets as cited; `<type>: <headline>` when it has no target | no |
| **withdraw** *(release 4)* | `withdraw E` · person · reason: a live entry that should never have been there, other than a Flaw, is removed from the file, with its own links and notes, as a pruned entry is. Accepted only in a staging file's merge (§10, §13) | removed → `-`, `withdrawn`, note `<person>: <reason> (was: "<headline>")` | no |
| **reopen a Flaw**, **re-add a Flaw** *(release 3)* | Done by the writer, never asked for: a fixed Flaw whose fix stopped standing goes back under `## Flaws`; a pruned one comes back once as a new Flaw (below) | none | no |
| **take-down from another idea** | An entry of this idea takes down an entry of a resolved idea, in the way the legal moves allow for that entry's kind, but without moving it. `invalidate`, for a requirement, assumption, insight or conclusion: this entry gains an `invalidates` link to it, and it gains an `invalidated by` note. `kill`, for a question, option or insight: this entry gains a `kills` link to it, and it gains a `set aside` note naming this entry with its idea. `close`, for a risk: the risk is closed, as *close risk* closes one. In the same write, the resolved idea's Resolution gains a line with the reason. Nothing else in the resolved idea changes | none in this idea; for `close`, the resolved idea's `closed` row | no |

**Legal moves.** A move records one of five operations, and only these pairs are allowed:

| Operation | From → To | Meaning |
|---|---|---|
| `promoted` | `A`→`I`, `I`→`CN`, `O`→`CN` | The entry earned a higher rung. `O`→`CN` is choosing an option |
| `demoted` | `CN`→`I`, `CN`→`Q`, `CN`→`O`, `I`→`Q`, `I`→`A` | The entry claimed more than it had earned. `CN`→`O` puts a choice back up for weighing |
| `invalidated` | `R`, `A`, `I`, `CN` → `D` | Evidence shows it is false, or, for a requirement, that it does not apply |
| `killed` | `Q`, `O`, `I` → `D` | Ruled out: not false, but not pursued. `O`→`D` is rejecting an option |
| `reframed` | `A`→`Q`, `Q`→`O` | Better put another way: an assumption that should be asked rather than taken as true, or a question that is really a candidate answer |

A Flaw is never moved and never merged (§3), and merging entries refuses the two targets of an open contradiction ("FL-1 records that I-3 and I-4 contradict; fix or reject FL-1 first") *(release 3)*.

A question is never promoted: it is settled only by *answer*, with an insight or conclusion recorded as its own entry, so every settled question shows what settled it. A requirement can only be invalidated; to drop one from scope, set its priority to `won't`, which keeps it visible. A resolved question cannot be moved or forked. Risks and discarded entries cannot be moved. A move to `Q` should give the entry a question headline.

**Preconditions.** Besides the legal pairs: *merge* needs two standing entries of the same kind, neither a resolved question; *answer* needs an open question and a standing insight or conclusion, in this idea or another; *confirm* needs a standing conclusion; *prioritize* a standing requirement and a priority different from its current one; *risk state* a standing risk and a state different from its current one; *close risk* a standing risk, and for `happened` a standing entry in this idea that it caused; a `kills` or `supersedes` link needs standing targets. *cite* needs a standing entry. *Take-down from another idea* needs a standing insight or assumption here that was in the file before the report; a standing entry of a resolved idea, of a kind the directive takes down; and a contradiction Flaw of this idea, open when the take-down is applied, that targets both, written before or in the same report *(release 3; release 2 needed a `contradicts` link)*. *(release 3)* *fix* needs an open Flaw and a fix of kind (a) or (b) (§3), checked once the report is applied; a contradiction only (b). *flaw state* `accepted` needs an open Flaw that is not a contradiction; `open` needs an accepted Flaw. *reject* needs an open or accepted Flaw. A fixed Flaw cannot be accepted or rejected. Confirming a conclusion is a *confirm*, a move to `CN`, or adding a conclusion, with or without a `confirmed by` note. It needs, once the report is applied, no open Flaw targeting the conclusion or an entry of its dependency set (§4), so a report may fix a Flaw and confirm in one write *(release 3; this replaces release 2's open-conflict precondition)*. *(release 4)* *withdraw* needs a live entry, under any section, that is not a Flaw (a Flaw is rejected instead), is not a question with a `forked to` line (the other idea's `forked from` would be left without a match), carries no `invalidates` link and no `kills` link into another idea, and carries no `invalidated by` note and no `set aside` note naming an entry of another idea (an entry of a take-down, in either direction, invariant 12); its subject is never a placeholder: a staged entry is dropped, not withdrawn. *answer* also accepts a resolved question whose answer stopped standing earlier in the same report: it gains its new `answered by` line and no `reopened` note. A link written by a report to an entry the same report withdraws is refused ("I-new1 links to I-8, which this import withdraws"): a correction supersedes the entry or withdraws it, not both. Anything else is refused.

**When an answer stops standing.** A question's answer *stands* while its latest `answered by` link, followed forward through History, ends at a standing insight or conclusion. When a report makes it end anywhere else (a question, an option, an assumption, a discarded entry or *(release 4)* a `withdrawn` row), the writer reopens the question in the same write: it returns to `Open questions` with its number, in number order, keeps its `answered by` line as a record, and gains `*reopened:* <date> · answer now <identifier>`, or *(release 4)* `answer now -` when the answer was withdrawn. A conclusion demoted to an insight still answers the question, so nothing reopens. An answer set aside by a `supersedes` link stands if the entry that superseded it stands. An answer in another idea can change without this idea being written: the writer checks such answers on each report to this idea and reopens the question then, and `idea check` warns in between. If the question is answered again, it gains a second `answered by` line, and the latest one counts. An answer is **taken down from another idea** when it does not stand because an entry on its chain (the answer followed forward and, for an answer set aside by `supersedes`, the entry that superseded it, in turn) is taken down from another idea (§3). The chain follows a supersession only within the answer's idea: a `set aside` note naming an entry of another idea is a kill, never a supersession. It is handled like an answer in another idea: the next report to the question's idea reopens the question, and `idea check` warns until then. A resolved idea receives no reports, so its question stays under `Resolved`, with the warning, until the idea is restored.

**Pruned questions are not lost.** A question in `Resolved` may be pruned only while its answer stands, and only if it was answered from this idea. If a later report makes that answer stop standing (it stood before the report and does not after it), the writer re-adds the question in the same write, once: a new question at the end of `Open questions`, with the pruned question's headline (its History note is exactly that headline), provenance `` `derived` · from <pruned identifier> · <date> ``, and a `reopened` note. The writer's result names it. A pruned question whose answer was taken down from another idea is re-added at the next report to its idea, although its answer did not stand before that report, unless it was re-added already. `idea check` warns until then.

**When a fix stops standing** *(release 3)*. On every report, after reopening and re-adding questions, the writer checks each fixed Flaw: one whose fix no longer stands (§3) goes back under `## Flaws`, in number order, keeps its `fixed by` notes as a record, and gains `*reopened:* <date> · fix now <fix followed forward>`, or *(release 4)* `fix now -` when the fix was withdrawn. Its state is open. If it is fixed again, it gains a second `fixed by` note, and the latest counts. This happens each time, like reopening a question. A fix in a resolved idea is not checked until the idea is restored (invariant 14).

**Pruned Flaws are not lost** *(release 3)*. A pruned Flaw's fix is its row's *New*; it was of kind (b) when that entry, followed forward, ends where one of the note's targets, followed forward, ends, and then it is never re-added (so a contradiction never is). A pruned Flaw whose fix of kind (a) stood before a report and does not after it is re-added once, in the same write; one whose fix is taken down from another idea is re-added at the next report to its idea, and `idea check` warns until then. The re-added Flaw is a new Flaw at the end of `## Flaws`: heading `<type>: <headline>` from the History note, provenance `` `derived` · from <pruned FL> · <date> ``, the body `Raised by <reviewer>; re-added because its fix <E> no longer stands.`, a `targets` link to each target named in the note that, followed forward, still stands (none if none does), and a `reopened` note. The writer reads the note it wrote itself: the reviewer up to the first `; `, the type up to ` of ` or `: `, the targets up to the next `: `, and the headline after it. A re-added Flaw's reviewer, for its own pruned note later, is the one in its predecessor's note. Release 2's re-add of pruned questions reads only `pruned` rows whose *Old* is a question.

**Forking.** Only an open question that has not been forked already can be forked. The new idea's `Problem` is the question's headline unless the person words it differently. A forked question stays open in its idea and can be answered like any other, including by a conclusion in the idea it was forked to (`answer Q-7 by CN-2 in IDEA-002`).

### 6. Identity: identifiers, History and lineage

**Numbering.** Each prefix is numbered separately within an idea (`Q-1`, `Q-2`, …; `RK-1`, …). An identifier is **allocated** if it heads an entry or appears in History's *Old* column. A new entry gets one more than the highest allocated number of its prefix, so a number is never handed out twice within an idea. An entry deleted from the file by hand (a change made outside the writer and adopted) leaves no History row, so its number is no longer allocated and may be handed out again. Identifiers are never renumbered, so `CN-3 in IDEA-004` names the same content for good.

**History** has one row for every identifier that stopped being live, saying where its content went: *Old*, *New*, operation, date, and a note. History is never edited or reordered.

**Following forward.** To find where an identifier's content is now, follow History rows from *Old* to *New* until reaching a live identifier. For a `pruned` row, *New* is the entry that answered it. For a `closed` row, *New* is `-`, and following stops there: the risk is closed. *(release 3)* A `rejected` row's *New* is `-` too, and following stops there: the Flaw was rejected. A `pruned` row of a Flaw leads to its fix. For a `happened` row, *New* is the entry the risk caused. *(release 4)* A `withdrawn` row's *New* is `-`, and following stops there: the entry was withdrawn. Every citation resolves this way, so links never break.

*(release 4)* **Quick undo.** A quick undo puts an idea file back exactly as it was before its latest merge, while nothing in the checkout cites what that merge handed out; the numbers it handed out are then not allocated, as no file names them. This is the one way a number comes free. Every other write keeps History append-only and links add-only; a quick undo writes an earlier file back, and a withdraw adds a row ([`idea-undo-and-reviewers.md`](idea-undo-and-reviewers.md)).

**Lineage.** An entry's lineage is the chain of History rows leading back to its first identifier; the kinds along it are the kinds the entry has been. **Thrash** is a move that reverses an earlier move in the same lineage: a `demoted` or `invalidated` row after a `promoted` one, or a `promoted` row after a `demoted` one. Thrash is counted from History and shown beside `movements`. No threshold triggers anything.

**Other ideas.** An entry in another idea is cited as `CN-3 in IDEA-004`, and is followed forward through that idea's History.

### 7. Header fields and counters

| Field | Meaning |
|---|---|
| `id` | The idea's ID |
| `title` | One line |
| `status` | See §2 |
| `opened` | Date opened |
| `updated` | Date of the last change |
| `last_progress` | Date a conclusion was last added (new or by promotion), a question was last answered, or a Flaw was last fixed *(release 3)* |
| `update_count` | Number of reports applied |
| `reports_since_progress` | Reports applied since `last_progress` last moved |
| `movements` | Number of History rows whose operation is `promoted`, `demoted`, `invalidated`, `killed` or `reframed` |
| `resolves_into` | What this thinking is for: references outside the idea, such as `SPEC-014` or `docs/designs/retry.md`. Free text to the grammar; the plugin uses it (see `idea-plugin.md`) |
| `budget_lines` | Size budget for the file, in lines; the plugin warns past it |

How counters change:

| Event | `updated` | `update_count` | `reports_since_progress` | `last_progress` | `movements` |
|---|---|---|---|---|---|
| A report with progress (adds a conclusion, new or by promotion, answers a question, or fixes a Flaw) | today | +1 | set to 0 | today | + move rows added |
| A report without progress | today | +1 | +1 | unchanged | + move rows added |
| Any other change to an active idea (prune, fork, retitle, budget, `resolves_into`) | today | unchanged | unchanged | unchanged | unchanged |
| Opening an idea, or the new idea of a fork | today | 0 | 0 | today | 0 |
| Resolve, archive, restore | today | unchanged | unchanged | unchanged | unchanged |
| An entry of a resolved idea taken down from another idea | today | unchanged | unchanged | unchanged | unchanged |
| Migrating an idea written by an earlier release *(release 3)* | today | unchanged | unchanged | unchanged | unchanged |

Reopening and re-adding happen inside a report and add nothing beyond what that report adds. No Flaw change is a move, so none counts in `movements` *(release 3)*. *(release 4)* A withdraw is not a move and not progress: a report of withdraws only is a report without progress.

### 8. Resolution

The `Resolution` section is the idea's closing record, one line per event, oldest first:

*   **resolved**: the date and the person's summary, then one line for each of these that applies: questions left open (each with the idea it was forked to, if it was); risks not closed, in this idea or in another idea that threatens this one's entries (each with its state); conclusions that fail a `must` requirement; *(release 3)* accepted Flaws (`flaws accepted · FL-2, FL-5`);
*   **abandoned**: the date and the reason;
*   **superseded**: the date, the replacing idea and the reason;
*   **restored**: the date;
*   **invalidated**, **killed** or **closed**: the date, the entry, the entry in another idea that took it down, and the reason (§5). The idea keeps its status; if its main conclusion fell, the person also archives it as superseded.

An idea with an open Flaw cannot be resolved; it can be archived *(release 3; release 2 said this of an open conflict)*.

## Part 2: The written form

### 9. The idea file

Notation: `"…"` is literal text, `[…]` is optional, `{…}` repeats zero or more times, `NL` is a line break. Lines are UTF-8. The writer separates blocks (header, title, each heading, each entry, each table) with one blank line.

```ebnf
idea-file      = header title-line [forked-from] contract
                 problem requirements assumptions questions options insights
                 conclusions risks [flaws] discarded [sources] resolution history ;
                 (* [flaws]: absent only in a file release 3 has not yet written;
                    [sources]: absent only in a file release 5 has not yet written *)

header         = "---" NL
                 "id: " json-string NL            (* "IDEA-001" *)
                 "title: " json-string NL
                 "status: " json-string NL        (* active | resolved | abandoned | superseded *)
                 "opened: " json-date NL
                 "updated: " json-date NL
                 "last_progress: " json-date NL
                 "update_count: " integer NL
                 "reports_since_progress: " integer NL
                 "movements: " integer NL
                 "resolves_into: " json-string-array NL
                 "budget_lines: " integer NL
                 "---" NL ;
                 (* each value is one line of JSON, which is also YAML; fields in exactly this order *)

title-line     = "# " idea-id " — " title NL ;    (* title: the header's title, unquoted *)
forked-from    = "*forked from:* " entry-id " in " idea-id NL ;
contract       = "Reading this file makes you current. If you cannot answer "
                 "'what is the next open question?' from this file alone, the file has failed." NL ;

problem        = "## Problem" NL text-line { text-line } ;
requirements   = "## Requirements" NL ( empty | entry-R { entry-R } ) ;
assumptions    = "## Assumptions" NL ( empty | entry-A { entry-A } ) ;
questions      = "## Open questions" NL ( empty | entry-Q { entry-Q } )
                 "### Resolved" NL ( empty | entry-Q { entry-Q } ) ;
options        = "## Options" NL ( empty | entry-O { entry-O } ) ;
insights       = "## Insights" NL ( empty | entry-I { entry-I } ) ;
conclusions    = "## Conclusions" NL ( empty | entry-CN { entry-CN } ) ;
risks          = "## Risks" NL ( empty | entry-RK { entry-RK } ) ;
flaws          = "## Flaws" NL ( empty | entry-FL { entry-FL } )
                 "### Fixed" NL ( empty | entry-FL { entry-FL } ) ;   (* release 3 *)
discarded      = "## Discarded" NL ( empty | entry-D { entry-D } ) ;
sources        = "## Sources" NL ( empty | source { source } ) ;                  (* release 5 *)
resolution     = "## Resolution" NL ( empty | resolution-line { resolution-line } ) ;
history        = "## History" NL ( empty | history-table ) ;
empty          = "*(none yet)*" NL ;

entry-X        = heading-X NL provenance NL { body-line NL } { tail-line NL } ;
                 (* entry-R uses prefix R, entry-A prefix A, and so on: an entry's prefix
                    must match its section. Tail lines are in the order they were added. *)
heading-X      = "**" X "-" number " — " headline "**" ;
heading-FL     = "**FL-" number " — " flaw-type ": " headline "**" ;   (* release 3 *)
flaw-type      = "contradiction" | "inconsistency" | "error" | "gap" | "unsupported" ;
number         = nonzero-digit { digit } ;
headline       = text, one line, not ending in "*" ;

source         = "**S-" number " — " title "**" NL                              (* release 5 *)
                 "*address:* " source-address NL { "*also at:* " source-address NL }
                 "*type:* " source-type NL ;
source-address = path-name | url | "none · " text ;      (* the stored form *)
path-name      = "`" { any character but "`" and a line end } "`" ;    (* a path or a branch, not empty *)
                 (* url: a scheme, ":" and no space or control character *)
source-type    = type-name [ " · " media-type ] [ " · generated" ] ;
type-name      = lowercase { lowercase | digit | "_" } ;

body-line      = text-line | blank ;              (* trailing blank lines belong to no entry *)
tail-line      = link-line | note-line ;

provenance     = "`stated` · " person " · " date
               | "`discovered` · " location " · " date
               | "`derived` · from " entry-ref { ", " entry-ref } " · " date
               | "`assumed` · - · " date
               | "`imported` · " source-citation " · " date " · " reason        (* release 5 *)
               | "`imported` · " old-citation " · " date
               | "`reviewed` · " reviewer " · " date ;       (* release 3; only on FL *)
reviewer       = person ;                       (* and without "; " *)

link-line      = "*" link-name ":* " refs
               | "*addresses:* " address { ", " address }
               | "*answered by:* " entry-ref
               | "*forked to:* " idea-id
               | "*invalidates:* " entry-id " in " idea-id ;  (* only by a take-down, §5 *)
link-name      = "rests on" | "supports" | "narrows" | "kills" | "supersedes" | "contradicts"
               | "meets" | "fails" | "threatens" | "mitigates" | "targets" ;
                 (* "contradicts" is retired in release 3: an existing line is still read,
                    no report writes one *)
address        = entry-id | idea-id ;            (* a question here, or this idea's own ID *)

note-line      = "*confirmed by:* " person " · " date
               | "*priority:* " priority " · " date " · " reason
               | "*reopened:* " date " · answer now " ( entry-ref | "-" )     (* "-": withdrawn, release 4 *)
               | "*set aside:* " date " · " ( "killed by " | "superseded by " ) entry-id [ " in " idea-id ]
               | "*state:* " ( "open" | "mitigated" ) " · " date " · " reason
               | "*state:* accepted · " date " · " person " · " reason
               | "*also in:* " source-citation " · " date [ replaced ] " · " reason   (* release 5 *)
               | "*also in:* " old-citation " · " date
               | "*invalidated by:* " date " · " entry-id " in " idea-id
               | "*fixed by:* " date " · " entry-ref " · " person " · " reason       (* release 3, on FL *)
               | "*reopened:* " date " · fix now " ( entry-ref | "-" )                (* on FL *)
               | "*state:* open · " date " · " person " · " reason                   (* on FL *)
               | "*state:* accepted · " date " · " person " · " reason ;            (* on FL too *)
                 (* the parser reads a tail with the entry's kind: on a risk, `state` keeps
                    the forms above; on a Flaw, only its two; `reopened` reads "answer now"
                    on a question and "fix now" on a Flaw *)
priority       = "must" | "should" | "could" | "won't" ;

refs           = entry-ref { ", " entry-ref } ;
entry-ref      = entry-id [ " in " idea-id ] ;
entry-id       = prefix "-" number ;
prefix         = "R" | "A" | "Q" | "O" | "I" | "CN" | "RK" | "FL" | "D" ;
idea-id        = "IDEA-" digit digit digit { digit } ;

resolution-line = "- " date " · resolved · " summary NL
                | "- " date " · left open · " open-item { ", " open-item } NL
                | "- " date " · risks not closed · " risk-item { ", " risk-item } NL
                | "- " date " · fails a must · " failure { ", " failure } NL
                | "- " date " · abandoned · " reason NL
                | "- " date " · superseded by " idea-id " · " reason NL
                | "- " date " · restored" NL
                | "- " date " · flaws accepted · " entry-id { ", " entry-id } NL   (* release 3 *)
                | "- " date " · " ( "invalidated" | "killed" | "closed" ) " · " entry-id
                  " by " entry-id " in " idea-id " · " reason NL ;
open-item      = entry-id [ " (forked to " idea-id ")" ] ;
risk-item      = entry-ref " (" ( "open" | "mitigated" | "accepted" ) ")" ;
failure        = entry-id " fails " entry-id ;

history-table  = "| Old | New | Operation | Date | Note |" NL
                 "|---|---|---|---|---|" NL
                 history-row { history-row } ;
history-row    = "| " entry-id " | " ( entry-id | "-" ) " | " operation " | " date " | " note " |" NL ;
operation      = "promoted" | "demoted" | "invalidated" | "killed" | "reframed"
               | "merged" | "pruned" | "closed" | "happened" | "rejected"
               | "withdrawn" ;                                  (* release 4 *)
pruned-flaw-note = reviewer "; " flaw-type [ " of " entry-ref { ", " entry-ref } ] ": " headline ;
rejected-note  = person ": " reason " (was: \"" flaw-type [ " of " entry-ref { ", " entry-ref } ]
                 ": " headline "\")" ;
withdrawn-note = person ": " reason " (was: \"" headline "\")" ;     (* release 4 *)

date           = digit digit digit digit "-" digit digit "-" digit digit ;   (* local time *)

source-citation = "S-" number ", " passage " · " hash ;                          (* release 5 *)
old-citation   = "S-" number ", " passage ;      (* only written by the migration to release 5 *)
replaced       = " · in place of S-" number ", " passage [ " · " hash ] ;  (* no hash for an old-citation *)
hash           = [ "file " ] "sha256:" 16-hex ;
```

*(release 5)* **Sources and citations.** A source is one document the idea cites: its title, its address, any other addresses it has been read at, and its type. `generated` marks one produced from other documents. The addresses a person or agent may enter, and the one form the writer stores each in, are in [`idea-sources.md`](idea-sources.md), "Addresses". Sources are in number order, and a source is never removed; one that nothing cites any more stays. A source is not an entry: no link, move or History row names one, and an `S-n` written in prose is prose.

In a citation, the part after the passage tells the two forms apart: a hash, or, in one the migration wrote, a date. No part holds ` · `, so each is where the last ends. The writer refuses a reason that starts like a hash, or with `in place of S-`. The hash is of the passage alone, or, with `file`, of the bytes of a file that is not text.

**Free text.** `person`, `location`, `passage`, `reason`, `summary`, `note` and `title` are single lines of text. None may contain ` · `; `person` may not contain `, `. The writer refuses text that breaks this rather than escaping it. A headline and the title of a source do not end in `*`.

`link-name` does not include `invalidates`, so no report writes it except through a take-down (§10); a `link` directive or a new entry may not write a `kills` link into another idea either. The `also in` note cites a source, not an entry (§4): its passage and reason are prose, like a provenance's. The identifiers in a pruned or rejected Flaw's History note are prose to invariant 4, as every History note is; only the writer reads them, to re-add a pruned Flaw *(release 3)*.

**Order.** Within each section, and within `Resolved`, entries are in number order. A new or moved entry has the highest number of its prefix, so it goes last; a reopened question goes back to its number's place.

**Where an entry ends.** An entry runs from its heading to the next line that is an entry heading, a `##` or `###` heading, or the end of its section. Its body is the lines after the provenance, up to the first tail line; blank lines inside the body are kept, and blank lines after the last body or tail line are separators.

**Escaping.** In body text and problem text, a line that begins with `\`, `*`, `#` or `|` is written with one extra leading backslash: `\**R-9 — not an entry**`, `\\path`. When the file is read, one leading backslash is removed. This keeps any text, including lines that look like headings, tail lines or `*(none yet)*`, from being read as structure, and round-trips exactly. In a History note, `|` is written `\|`.

### 10. Reports

A report is what the agent sends the writer for one turn: new entries and directives. A directive is one line. An entry runs from its heading to the next entry heading or directive. Blank lines between items are ignored.

```ebnf
report         = { staged-source | new-entry | directive } ;

staged-source  = "**S-new" number " — " title "**" NL                           (* release 5 *)
                 "*address:* " given-address NL "*type:* " source-type NL
                 [ "*same as:* S-" number NL ] ;
given-address  = source-address
               | url [ " · " path-name ] " · " given-branch ;  (* a repository and a path, or a link to a file;
                                                                  url may be git's short form, git@host:path *)
given-branch   = "branch " path-name | "default branch" [ " " path-name ] ;
staged-citation = "S-new" number ", " passage [ " · " hash ] ;    (* the writer writes the hash anew *)

new-entry      = new-heading NL provenance NL { body-line NL } { new-tail-line NL } ;
new-heading    = "**" new-prefix "-new" number " — " headline "**" ;
new-prefix     = "R" | "A" | "Q" | "O" | "I" | "CN" | "RK" | "FL" ;   (* no D: discarding is a move *)
                 (* for FL (release 3): "**FL-new" number " — " flaw-type ": " headline "**",
                    with `reviewed` provenance *)
new-tail-line  = "*" link-name ":* " refs
               | "*addresses:* " address { ", " address }
               | "*confirmed by:* " person " · " date            (* on a new CN *)
               | "*targets:* " refs                              (* on a new FL, release 3 *)
               | "*also in:* " ( ( staged-citation | source-citation ) " · " date " · " reason | old-citation )    (* release 5 *)
               | "*priority:* " priority " · " date " · " reason ; (* on a new R; omit for must
                                                                    (except on an imported requirement,
                                                                    which always carries one) *)
placeholder    = new-prefix "-new" number ;                     (* I-new1, RK-new2 … *)

directive      = move | merge | answer | link | confirm | prioritize | risk-state | close-risk
               | cite | take-down | flaw | withdraw ;
move           = "**move " entry-id arrow move-target [ " as \"" headline "\"" ] "** · "
                 operation " · " reason ;
move-target    = "A" | "Q" | "O" | "I" | "CN" | "D" ;
merge          = "**merge " entry-id arrow entry-id "** · " reason ;
answer         = "**answer " entry-id " by " entry-ref "**" ;
link           = "**link " entry-id "** · " link-name " · " refs
               | "**link " entry-id "** · addresses · " address { ", " address } ;
confirm        = "**confirm " entry-id "** · " person ;
prioritize     = "**prioritize " entry-id "** · " priority " · " reason ;
risk-state     = "**risk " entry-id arrow ( "open" | "mitigated" ) "** · " reason
               | "**risk " entry-id arrow "accepted** · " person " · " reason ;
close-risk     = "**risk " entry-id arrow "closed** · " reason
               | "**risk " entry-id arrow "happened as " entry-id "** · " reason ;
cite           = "**cite " entry-id "** · " staged-citation [ replaced ] " · " reason ;   (* release 5 *)
take-down      = "**" ( "invalidate" | "kill" | "close" ) " " entry-id " in " idea-id
                 " by " entry-id "** · " reason ;    (* the second entry-id: no placeholder *)
flaw           = "**flaw " entry-id arrow "fixed by " entry-ref "** · " person " · " reason
               | "**flaw " entry-id arrow ( "accepted" | "open" | "rejected" ) "** · "
                 person " · " reason ;                  (* release 3 *)
withdraw       = "**withdraw " entry-id "** · " person " · " reason ;
                 (* release 4: only from a staging file, at its merge; never a placeholder *)
arrow          = " → " | " -> " ;
```

Anywhere in a report, an `entry-id` may be a placeholder, except the subject of a take-down (after `by`), which must already be in the idea. The writer adds today's date to every note and History row a directive creates. A take-down changes another idea and records the person's decision, so it is accepted only in a reconciling report.

*(release 3)* A new Flaw carries `reviewed` provenance and, unless it is a gap without targets, a `targets` tail line; it only adds, so it needs no reconciling report. A `contradicts` link is no longer written by a report, on a new entry or by `link`: a contradiction is recorded as a contradiction Flaw. In a `flaw` directive the fix E is cited as in a link (a placeholder of the same report is allowed) and means the entry as it stood when the report began, followed through moves made earlier in the same report; the `fixed by` note stores it as it is once the report is applied.

*(release 5)* Staged sources, imported entries and `cite` stand only in a report sent to the writer for staging (§13); a report to an idea holds none of them. There, the provenance of an imported entry, and each `also in` line, has a `staged-citation`, or a citation that an entry of the target has and that still counts, word for word but for its `replaced`: with its hash and reason, or an old one with neither. A `cite` names an entry of the target, not a staged one, and `replaced` names a citation that entry has. A staged source's address is as the agent gives it, and the writer converts it.

A new imported requirement must carry a `priority` tail line. A new imported conclusion in a report sent to the writer for staging (§13) needs no `confirmed by` line, and may not carry one: the merge adds it.

**How a report is applied.** The writer applies a report in these steps, under the lock, and writes nothing if any step fails:

1.  **Parse** the whole report and check its form, the free-text rules and that every placeholder used is defined. A heading with a real number is refused: a report cannot rewrite an existing entry. A correction is a new entry that `supersedes` the old one, or a move.
2.  **Number placeholders** in order of first appearance, per prefix, each one more than the highest allocated number of its prefix. Then replace each placeholder everywhere in the report, prose included, with its number.
3.  **File new entries** at the end of their sections, in report order.
4.  **Apply directives** in report order. Every identifier in the report means the entry as it stood when the report began, or a new entry; the writer follows it through moves made earlier in the same report. A move takes the next allocated number of its target prefix when it is applied. A take-down changes a copy of the resolved idea, which the later steps read.
5.  **Rewrite this report's links, and set aside.** Links written by this report (on new entries or by `link` directives) that name an entry this report moved are stored under the entry's new identifier. Links written by earlier reports are never rewritten; they resolve through History. Then each target of a `kills` or `supersedes` link this report wrote gains a `set aside` note.
6.  **Reopen and re-add** questions whose answer stood before this report and does not after it, questions answered from another idea whose answer no longer stands, and questions whose answer was taken down from another idea (§5), in number order; then *(release 3)* Flaws whose fix stopped standing, and pruned Flaws whose fix stopped standing (§5).
7.  **Update the header** (§7).
8.  **Check** that the result satisfies every invariant in §11 for this idea, and for each idea a take-down changed, and invariant 12 for each idea named by a take-down link (an `invalidates` link, or a `kills` link into another idea) that this idea held before the report or holds after it. If not, refuse the whole report and name the broken invariant.

**Who may send what.** These are accepted only in a *reconciling* report, sent by the agent that has read the whole file, because they change what is already in the file or record a person's decision:

*   `move`, `merge`, `answer`, and `risk … → closed` or `→ happened`;
*   `kills` and `supersedes` links, on new entries or by `link`, because they set entries aside;
*   `confirm`, `prioritize` and `risk … → accepted`, and on new entries a `confirmed by` note or a `priority` note;
*   a take-down from another idea (`invalidate`, `kill` or `close`), because it changes another idea and records the person's decision;
*   *(release 3)* the `flaw` directive in all four forms, because it records a person's decision;
*   *(release 4)* `withdraw`, accepted only in the reconciling report a staging file makes at its merge (§13), with its preview, its check and the person's approval; `idea record` refuses it with the hint to stage it.

Everything else only adds, and is always accepted. (The plugin marks a reconciling report with a flag; see `idea-plugin.md`.)

**Decisions belong to the person.** `confirm`, a risk state of `accepted`, and any priority record a person's decision. The grammar records who and when; it cannot check that the person really decided. Requiring a reconciling report keeps them from arriving unread; the plugin's skill also has the agent ask the person first.

### 11. Invariants

`idea check` verifies these on every idea; a report that would break one is refused.

1.  The file matches §9: header fields present, in order, with the right value types; sections present and in order; every entry in the section of its prefix; free text within its rules. *(release 3)* A Flaw's heading has a valid type; the `## Flaws` section, when present, is between `## Risks` and `## Discarded`, with `### Fixed` inside it; a file with a `rejected` row or an `FL` identifier has the section.
2.  `id` matches the file name, and `status` matches the folder: `active` and `resolved` in the ideas folder, `abandoned` and `superseded` in `.archive/`.
3.  No live identifier heads two entries; no idea ID is used by two files.
4.  Every citation names an allocated identifier: in this idea, or in the named idea for `in IDEA-NNN`.
5.  Every History row's *Old* is not live; its *New* is allocated, or `-` on a `closed`, `rejected` or *(release 4)* `withdrawn` row. The *Old* of every `closed` and `happened` row is a risk. *(release 3)* The *Old* of every `rejected` row is a Flaw and its *New* is `-`; the *Old* of every `pruned` row is a question or a Flaw. *(release 4)* The *New* of every `withdrawn` row is `-`, and its *Old* is not a Flaw.
6.  Every row with operation `promoted`, `demoted`, `invalidated`, `killed` or `reframed` is a legal pair from §5; every `merged` row joins two identifiers of the same prefix; `movements` equals the number of rows with those five operations.
7.  Each kind-specific link and note sits on an entry whose lineage includes a kind §3 or §4 allows: `addresses` on options; `invalidates` on insights and assumptions; `meets` and `fails` on options or conclusions; `threatens` on risks; `state` notes on risks and Flaws; `priority` on requirements; `confirmed by` on conclusions; `answered by` and `forked to` on questions; `reopened` on questions and Flaws; `targets` and `fixed by` on Flaws *(release 3)*.
8.  A question is in `Resolved` exactly when the last of its `answered by` and `reopened` lines is an `answered by`, and then its answer stands (for an answer in another idea, or for an answer taken down from another idea (§5), a failure here is a warning instead, §4).
9.  Every `forked to` has a matching `forked from` in the named idea, and the reverse.
10. Every conclusion with `imported` provenance carries a `confirmed by` note. (So promoting an imported insight needs a `confirm` in the same report.)
11. Every `set aside` note that names an entry of this idea names an entry that, followed forward, carries a `kills` or `supersedes` link to this entry, or *(release 4)* ends at a `withdrawn` row (nothing un-sets an entry).
12. Every `invalidated by` note, and every `set aside` note naming an entry of another idea, names an entry that, followed forward, carries the matching link to this entry (`invalidates` or `kills`); and every `invalidates` link, and every `kills` link into another idea, names an entry that, followed forward, carries the matching note naming this one.
13. *(release 3)* Every Flaw's provenance is `reviewed`, or `derived` from exactly one identifier whose History row is a `pruned` Flaw; no other kind has `reviewed` provenance. A contradiction has exactly one `targets` link, naming exactly two different entries, at least one in its own idea; an `inconsistency`, `error` or `unsupported` Flaw has at least one target; a Flaw other than a contradiction names only entries of its own idea; a Flaw carries no link but `targets` and no note but `state`, `reopened` and `fixed by`, and no entry links to a Flaw.
14. *(release 3)* A Flaw is under `### Fixed` exactly when the last of its `fixed by` and `reopened` notes is a `fixed by`, and then its fix stands (§3); its latest `state` note is not `accepted` then, nor on a contradiction ever. When the fix does not stand because it was taken down from another idea (the idea is resolved), a failure here is a warning instead, as invariant 8 does for questions; the Flaw reopens at the idea's next report once it is restored. *(release 4)* A fix of kind (b) that is a withdrawn target stands.
15. *(release 5)* Sources are numbered from 1, with no number missing or used twice, and no two have the same address, `also at` lines included ([`idea-sources.md`](idea-sources.md), "Addresses"). Two sources whose address is `none · …` never have the same one.
16. *(release 5)* Every citation of a source names one in the file, and an `in place of` names the source, passage and hash of a citation above it in the entry.

The plugin adds its own checks on the index and on changes made outside the writer; see `idea-plugin.md`.

### 12. Judgments: not in the grammar

These are written in the idea standard and reviewed by the fresh-reader check, not enforced: whether an insight has enough evidence; whether a conclusion was really confirmed; whether a `stated` entry says only what the person said (from release 2 this one is the agent's rule when writing, and the reviewer no longer judges it, since it cannot know what was said); whether an option really meets or fails a requirement; whether a requirement's priority is right; whether a risk is mitigated enough; whether the links make sense; and whether the file passes the re-entry test. For imports: whether an imported entry says only what its passage says; whether its passage lets a reader find the words; whether the reason in a citation says what the entry takes from the passage, and whether the passage bears it out *(release 5)*; and whether the kind an imported entry claims is supported by the source (an aside is not a requirement; a suggestion is an option; a conclusion is a decision the source records as made). *(release 3)* For Flaws: whether a Flaw is right, and whether its type fits, is the person's judgment at review; whether a fix really settles it is the person's judgment when fixing, recorded with their reason. Neither consistency check judges a Flaw.

### 13. Import staging files

An **import staging file** holds an import the person has not yet approved: proposed new entries, proposed changes to entries already in the **target** idea (or `new`, for an import that opens an idea), and the effects the merge would have. The plugin design says where it is kept and which commands change it ([`idea-import.md`](idea-import.md)). It is written in an idea file's notation, so the person reads it like an idea, but it is not an idea file: its header, title line, intro line and last two sections differ, and its headings and citations use placeholders (§10), which an idea file may not hold. Nothing in it has a history: an item can be dropped or replaced without a trace, because nothing in it is live yet.

**Header.** `key: <JSON value>` lines between two `---` lines, in this order:

1.  `id`: `"IMPORT-NNN"` (three or more digits).
2.  `target`: an idea ID, or `"new"`.
3.  `title`: for a target, the target's title; for `new`, the proposed title.
4.  `created`: a date.
5.  `updated`: a date.
6.  `sources`: the titles of the staged sources that the entries and the changes cite, in order of first use in the file. *(release 5; before it, document names.)*
7.  `target_digest`: the SHA-256 (64 lowercase hexadecimal characters) of the target file when Effects were last computed; `""` for `new`.
8.  `last_used`: an object with the keys `R`, `A`, `Q`, `O`, `I`, `CN`, `RK`, `FL` and `C`, each the highest number used so far in this file for that prefix, dropped and replaced items included. *(release 3)* A release 2 staging file lacks `FL`, which then reads as 0 and is written at the next staging command.
9.  `resolves_into`: for `new` only, the `resolves_into` list of the idea the merge opens (§7), from `--resolves-into`.
10. `budget_lines`: for `new` only, the size budget of the idea the merge opens.
11. `for_review` *(release 3)*: `true`, present only on an import for review, which may stage no conclusion, `confirm` or move to `CN`.
12. `review` *(release 3)*: `"hostile"`, present only on a staging file created by a hostile review.

Keys 11 and 12 are optional and come last, in that order, each present only when set; a file with neither is read as release 2 wrote it.

**Exact form.** After the header come, in order:

1.  a blank line;
2.  the title line, with the header's whole title: `# IMPORT-NNN — Import into IDEA-NNN: <title>` for a target, `# IMPORT-NNN — New idea: <title>` for `new`;
3.  a blank line;
4.  the intro line, verbatim: for a target, `Nothing in this file is in IDEA-NNN yet. It is merged when the person approves it.`; for `new`, `Nothing in this file is an idea yet. It becomes one when the person approves it.`;
5.  a blank line;
6.  for `new` only: `## Problem`, a blank line, the problem's lines (escaped as in an idea file, §9), a blank line;
7.  the sections `## Requirements`, `## Assumptions`, `## Open questions`, `## Options`, `## Insights`, `## Conclusions`, `## Risks` and *(release 3)* `## Flaws` (staged Flaws, without `### Fixed`; absent in a release 2 staging file), each written as in an idea file: the heading, a blank line, then each entry followed by a blank line, or `*(none yet)*` and a blank line. There is no `### Resolved`: a staged question can be answered only by a change, which takes effect at merge. There is no `Discarded`, `Resolution` or `History` section: nothing in a staging file has a history;
8.  *(release 5)* `## Sources`, a blank line, then each staged source followed by a blank line. The section is absent when nothing is staged there;
9.  `## Changes to IDEA-NNN` (for `new`, `## Changes`), a blank line, one line per change in `C-n` order or `*(none yet)*`, and a blank line;
10. `## Effects`, a blank line, and the effects lines. The file ends with a line break after the last one.

```ebnf
change-line    = "- C-" number " · " directive ;        (* a G§10 directive, one line *)
effects        = new-line { source-line } changes-line reopens-line readds-line aside-line
                 flaws-line blocked-line { warning-line } size-line ;
new-line       = "- New entries: " ( "none" | number-map { ", " number-map } ) ;
number-map     = placeholder " → " entry-id ;
source-line    = "- Source: S-new" number " → S-" number                       (* release 5 *)
                 " (" ( "known" [ " as " title ] | "new" [ ", same " ( "file name" | "title" ) " as S-" number ] ) ") · "
                 source-address { " · " mark } ;
mark           = "not as on the remote branch" | "default branch not known"
               | "default branch taken to be " path-name ;
changes-line   = "- Changes: " ( "none" | change { "; " change } ) ;
change         = id ": " how " (C-" number ")" ;
reopens-line   = "- Reopens: " ( "none" | id { ", " id } ) ;
readds-line    = "- Re-adds: " ( "none" | id " (from " id ")" { ", " id " (from " id ")" } ) ;
aside-line     = "- Set aside: " ( "none" | id { ", " id } ) ;
flaws-line     = "- Flaws reopened: " ( "none" | flaw-effect { ", " flaw-effect } ) ;   (* release 3 *)
flaw-effect    = entry-id " (fix now " ( entry-ref | "-" ) ")" | entry-id " → " entry-id " (re-added)" ;
conflicts-line = "- Open conflicts added: " ( "none" | conflict { "; " conflict } ) ;
                 (* release 2's line in place of flaws-line: still read; the next staging
                    command writes the release 3 form *)
conflict       = entry-ref " contradicts " entry-ref ;
blocked-line   = "- Blocked: " ( "none" | "the whole file" | item { ", " item } ) ;
warning-line   = "- Warning: " text ;                  (* one line per warning *)
size-line      = "- Size after merge: " number " of " number " lines" ;
```

Here `id` is a staged entry's placeholder or an identifier of the target, `item` is a placeholder or `C-n`, and `how` is one of the phrases under **Effects** below. The new-line lists the staged entries in staging-file order (below).

A staged entry is written as a new entry of a report is (§10), with its placeholder in place of an identifier. It may not carry a `confirmed by` note: the merge adds the approver's.

*(release 5)* **Staged sources.** A staged source is written as in a report (§10), with its address in the stored form (§9) and a last line the writer adds: `*read:* <date> · text sha256:<64 digits>`, then ` · file sha256:<64 digits>` for a file that is not text, ` · given` when the agent gave the text, and any marks of its Effects line. The digits of the text name the writer's copy of it. The writer puts a hash in every citation of a staged source. `S-newN` numbers follow the highest in the file; a staged source is never removed from it, so none is reused. A staging file of releases 2 to 4 that cites a document by name can still be shown and discarded, and nothing else: its items are staged again from the document.

**Placeholders.** Each staged entry is headed by a placeholder (§10), which is its item ID for as long as it is staged: `I-new1`, `RK-new2`. The prefix fixes the kind. A new placeholder takes the number after `last_used` for its prefix, so placeholders are numbered per prefix in order of addition and never reused after a drop or a replace. A staged entry is added at the end of its section; the entries one report adds go there in placeholder-number order, whatever order the report gives them. So within a section entries are always in placeholder order. Links between staged entries, and from staged entries to the target's entries, use placeholders and the target's real IDs; a staged entry may cite a placeholder staged after it.

**Staging-file order.** Where staged entries are numbered (in Effects, and at merge), they are taken in section order (`R`, `A`, `Q`, `O`, `I`, `CN`, `RK`, then `FL`, release 3), then by position within the section. A citation never changes that order: in the example below, `Q-new1` cites `I-new2`, and `I-new1` still becomes I-2. Final numbers appear only in Effects, as they would be if merged now. Because nothing else in a staging file uses final numbers, a change to the target never renumbers it.

**Changes** lists proposed changes to entries already in the target. Each is a line `- C-n · ` followed by one report directive of §10, which must parse as one: `cite`, `link`, `move`, `merge`, `answer`, `confirm`, `prioritize`, `risk`, *(release 3)* `flaw`, in all four forms, on a staged Flaw or a Flaw of the target, or *(release 4)* `withdraw`, on an entry of the target (not in a hostile review's staging file, which holds only Flaws). A staged `contradicts` link is refused *(release 3)*. Lines are in increasing `C-n` order. A take-down from another idea is not allowed in a staging file, because a merge writes only its target. Directives may name staged entries and existing entries. `C-n` numbers are the staging file's own, taken after `last_used`'s `C`, so they are not reused after a drop. For `new`, the section holds only directives between staged entries (an `answer`, a `link` or a `move` of a staged entry). The name in a staged `confirm`, `risk … accepted`, *(release 3)* `flaw` or *(release 4)* `withdraw` directive may be any name: the merge replaces it with the approver's.

**Effects** is written by the writer only. It is what applying the staging file to the target as it is now would do, with each number the merge would give a staged entry written as its placeholder. It lists:

*   new entries, each placeholder with the number it would get;
*   *(release 5)* staged sources, each with the source of the target it is, or the number it would get, and its address ([`idea-sources.md`](idea-sources.md), "Matching a staged source at the merge");
*   changes to existing entries, each with what happens to it (`how`) and the change that does it:
    *   `cite`: `also in`;
    *   `answer Q by X`: `answered by X`;
    *   `move`: `<operation> to <new ID>`, for example `demoted to O-3`;
    *   `merge X → Y`: on X, `merged into Y`;
    *   `link`: `<link name> <targets>`, for example `supports A-1`;
    *   `confirm`: `confirmed`;
    *   `prioritize`: `priority <priority>`;
    *   `risk`: the new state (`open`, `mitigated`, `accepted`, `closed`, or `happened as <entry>`);
    *   `flaw` *(release 3)*: `fixed by <E>`, `accepted`, `open` or `rejected`;
    *   `withdraw` *(release 4)*: `withdrawn`, followed by `, linked from <refs>` when standing entries, here or in other ideas the writer can read, cite the entry once the merge is applied (a link, an answer, a fix, or a `derived` from-list): `withdrawn, linked from O-5, Q-1 in IDEA-006`;
*   questions reopened, and questions re-added with the pruned question each comes from (§5);
*   entries set aside;
*   *(release 3)* Flaws the merge would reopen (`FL-3 (fix now D-4)`; *(release 4)* `fix now -` when the fix is withdrawn) and re-add (`FL-3 → FL-9 (re-added)`), in place of release 2's open conflicts added;
*   blocked items: items the merge would refuse, or `the whole file` when a refusal belongs to no item, in which case the line reads `- Blocked: the whole file` whatever else is blocked;
*   warnings the merge would add: those the result has and the target does not; *(release 5)* and, for each source of the target that the import has read again, the citations whose passage has changed or is gone;
*   the size after the merge against the budget.

**Merging.** A merge turns the staging file into a report (§10): the staged entries in staging-file order, each a new entry headed by its placeholder, then each change's directive in `C-n` order. *(release 5)* Each `S-newN` in a citation is replaced by the source it is matched with, which is added to the target's Sources section when it is new. The approver's name is written in every confirmation: `*confirmed by:* <approver> · <date>` on every staged conclusion, and the approver in every staged `confirm`, `risk … accepted`, *(release 3)* `flaw` and *(release 4)* `withdraw` directive. Staged Flaws are numbered in staging-file order, kept and rejected-at-staging alike: a Flaw rejected at staging is created and removed in the same write. The report is applied to the target as a reconciling report, or, for `new`, to the idea the merge opens, in the same write.

This example is a staging file against IDEA-001, after an agent staged a wiki page and the person dropped one proposed change. The page conflicts with CN-1, so the agent staged a contradiction Flaw beside the new insight. *(changed in release 3: release 2 staged a `contradicts` link on I-new2 and wrote `- Open conflicts added: I-new2 contradicts CN-1` in place of `- Flaws reopened`; release 3 still reads such a file.)*

```text
---
id: "IMPORT-002"
target: "IDEA-001"
title: "Retry policy for batch jobs"
created: "2026-12-15"
updated: "2026-12-15"
sources: ["Retry solutioning"]
target_digest: "9c1e4b7a0d2f6e8c3b5a7d9f1e0c2b4a6d8f0e1c3b5a7d9f2e4c6b8a0d1f3e5c"
last_used: {"R": 0, "A": 0, "Q": 1, "O": 2, "I": 2, "CN": 0, "RK": 0, "FL": 1, "C": 3}
---

# IMPORT-002 — Import into IDEA-001: Retry policy for batch jobs

Nothing in this file is in IDEA-001 yet. It is merged when the person approves it.

## Requirements

*(none yet)*

## Assumptions

*(none yet)*

## Open questions

**Q-new1 — Does CN-1 still hold, given I-new2?**
`derived` · from I-new2, CN-1 · 2026-12-15

## Options

**O-new1 — Honour Retry-After in the job and cap the wait at the remaining window.**
`imported` · S-new1, Options · sha256:a793ab8fcc2afce5 · 2026-12-15 · The page proposes it as its second option, with the cap.
*addresses:* Q-1

**O-new2 — Pass the remaining window to the vendor client as a deadline.**
`imported` · S-new1, Options · sha256:a793ab8fcc2afce5 · 2026-12-15 · The page proposes it as its third option.
*addresses:* Q-1

## Insights

**I-new1 — The vendor client accepts a per-call deadline since version 3.2.**
`imported` · S-new1, Vendor behaviour · sha256:630ba09448af5221 · 2026-12-15 · The section names the version that brought the deadline.
*supports:* A-1

**I-new2 — The vendor now sends Retry-After on every 429.**
`imported` · S-new1, Vendor behaviour · sha256:630ba09448af5221 · 2026-12-15 · The section reports it from the vendor's own release notes.

## Conclusions

*(none yet)*

## Risks

*(none yet)*

## Flaws

**FL-new1 — contradiction: I-new2 and CN-1 cannot both hold**
`reviewed` · import · 2026-12-15
The page says the vendor now sends Retry-After on every 429; CN-1 retries with a fixed wait.
*targets:* I-new2, CN-1

## Sources

**S-new1 — Retry solutioning**
*address:* https://wiki.example.org/pages/4711
*type:* wiki_page · text/html
*read:* 2026-12-15 · text sha256:3660315a9af3df255d8f19ab077e4797822b41488a0e2a04bc6af71213c23274 · given

## Changes to IDEA-001

- C-1 · **cite R-1** · S-new1, Constraints · sha256:e225063b944e4b1d · The page gives the same 30-minute window, and names the team that set it.
- C-2 · **answer Q-2 by I-new1**

## Effects

- New entries: Q-new1 → Q-3, O-new1 → O-3, O-new2 → O-4, I-new1 → I-2, I-new2 → I-3, FL-new1 → FL-1
- Source: S-new1 → S-1 (new) · https://wiki.example.org/pages/4711
- Changes: R-1: also in (C-1); Q-2: answered by I-new1 (C-2)
- Reopens: none
- Re-adds: none
- Set aside: none
- Flaws reopened: none
- Blocked: none
- Warning: Q-1 is resolved by CN-1, which I-new2 contradicts
- Warning: CN-1 stands with an open Flaw: FL-new1
- Size after merge: 228 of 1000 lines
```

## Choices made in this grammar

*   **Options as entries on the ladder, not a separate list of alternatives.** Choosing is promotion, so an option's history, links and provenance carry into the conclusion. *Rejected:* an "alternatives" table per question, which would duplicate entries and lose links.
*   **MoSCoW priority on requirements, not a separate Criterion kind.** Requirements describe the problem whether hard or soft; one kind with a priority keeps `meets` and `fails` pointing at one place. *Rejected:* Criterion as its own kind (Devon's call).
*   **Risks off the ladder, attached by links.** A risk's life (open, mitigated, accepted, closed) is a different axis from maturity. *Rejected:* risks as ladder entries that move.
*   **Closing a risk moves it to History** rather than leaving a closed entry in the file, so a long-lived idea's `Risks` section shows only live concerns. The headline and reason stay in History. *Rejected:* a `closed` state note, which would leave dead risks in the reading path.
*   **Notes appended, never edited.** Every decision keeps its trail, at the cost of a few lines. *Rejected:* rewriting a single priority or state field in place, which loses when and why it changed.
*   **`kills` and `supersedes` set their targets aside** rather than only pointing at them, so a killed or superseded question stops counting as open. The target stays where it is, with a note, so the reader sees it and why. *Rejected:* links with no effect (Devon's call: a superseded question kept counting as open), and links that move their target, which would make one link do two things.
*   **Merge is not a move.** It joins duplicates rather than changing what an entry claims, so it does not count toward `movements`.

## Limits

*   **Files only grow.** History, discarded entries and appended notes count toward the size budget. Pruning answered questions and forking are the controls; `budget_lines` warns.
*   **Following History into other ideas** depends on those ideas' files being present and valid; `idea check` reports a citation it cannot resolve.
*   **Dates are local dates**, not times. Two reports on one day are ordered by their place in the file, not by their dates.
*   **Free text cannot contain ` · `.** Rare in practice; the writer refuses rather than guesses.

## Example

An idea after three reports.

*   **Day 1:** the agent recorded a requirement, an assumption and a question.
*   **Day 2:** Devon decided the job should retry, which answered the question.
*   **Day 3:** the agent found that the vendor client already retries. The assumption was invalidated, and the conclusion that rested on it was demoted back to a question. The agent also recorded a softer requirement, the option of adding no retry of our own, and a risk.

```markdown
---
id: "IDEA-001"
title: "Retry policy for batch jobs"
status: "active"
opened: "2026-12-13"
updated: "2026-12-15"
last_progress: "2026-12-14"
update_count: 3
reports_since_progress: 1
movements: 2
resolves_into: ["docs/designs/batch-retries.md"]
budget_lines: 1000
---

# IDEA-001 — Retry policy for batch jobs

Reading this file makes you current. If you cannot answer 'what is the next open question?' from this file alone, the file has failed.

## Problem

Batch jobs fail on transient vendor errors, and nobody has decided which layer should retry them.

## Requirements

**R-1 — A batch run must finish within its 30-minute window.**
`stated` · Devon · 2026-12-13

**R-2 — Retries should show in the job log.**
`stated` · Devon · 2026-12-15
*priority:* should · 2026-12-15 · Useful for support, not essential.

## Assumptions

*(none yet)*

## Open questions

**Q-1 — Which layer should retry 429 responses?**
`stated` · Devon · 2026-12-13
*answered by:* CN-1
*reopened:* 2026-12-15 · answer now Q-2

**Q-2 — Should the job retry 429 responses itself, up to three times?**
`stated` · Devon · 2026-12-14
*rests on:* A-1, R-1
*confirmed by:* Devon · 2026-12-14

### Resolved

*(none yet)*

## Options

**O-1 — Add no retry of our own; rely on the vendor client.**
`derived` · from I-1 · 2026-12-15
*addresses:* Q-1
*meets:* R-1
*fails:* R-2

## Insights

**I-1 — The vendor client already retries 429 responses three times.**
`discovered` · vendor/client.py · 2026-12-15
The retry happens inside the client library, before our code sees the error.
*narrows:* Q-2

## Conclusions

*(none yet)*

## Risks

**RK-1 — Retrying in the job on top of the client's retries could trip the vendor's rate limit.**
`derived` · from I-1 · 2026-12-15
*threatens:* Q-2

## Flaws

*(none yet)*

### Fixed

*(none yet)*

## Discarded

**D-1 — The vendor client does not retry failed calls.**
`assumed` · - · 2026-12-13
Invalidated: The client retries 429 responses three times (I-1).

## Sources

*(none yet)*

## Resolution

*(none yet)*

## History

| Old | New | Operation | Date | Note |
|---|---|---|---|---|
| A-1 | D-1 | invalidated | 2026-12-15 | The client retries 429 responses three times (I-1). |
| CN-1 | Q-2 | demoted | 2026-12-15 | It rested on A-1, which no longer holds. (was: "The job retries 429 responses itself, up to three times.") |
```

The day-3 report that produced it:

```markdown
**I-new1 — The vendor client already retries 429 responses three times.**
`discovered` · vendor/client.py · 2026-12-15
The retry happens inside the client library, before our code sees the error.
*narrows:* CN-1

**R-new1 — Retries should show in the job log.**
`stated` · Devon · 2026-12-15
*priority:* should · 2026-12-15 · Useful for support, not essential.

**O-new1 — Add no retry of our own; rely on the vendor client.**
`derived` · from I-new1 · 2026-12-15
*addresses:* Q-1
*meets:* R-1
*fails:* R-new1

**RK-new1 — Retrying in the job on top of the client's retries could trip the vendor's rate limit.**
`derived` · from I-new1 · 2026-12-15
*threatens:* CN-1

**move A-1 → D** · invalidated · The client retries 429 responses three times (I-new1).
**move CN-1 → Q as "Should the job retry 429 responses itself, up to three times?"** · demoted · It rested on A-1, which no longer holds.
```

How the writer applied it (§10):

1.  Placeholders were numbered in order of appearance: `I-new1` → `I-1`, `R-new1` → `R-2`, `O-new1` → `O-1`, `RK-new1` → `RK-1`, and replaced everywhere, including in the move's reason.
2.  The four new entries were filed.
3.  `A-1` moved to `D-1`, with the body line `Invalidated: <reason>`. `CN-1` moved to `Q-2` (the next `Q` number) with its new question headline; its provenance and tail, including `confirmed by`, came with it.
4.  The `narrows` and `threatens` links written in this report named `CN-1`, which this report moved, so they are stored as `Q-2`.
5.  Q-1's answer, CN-1, now led to Q-2, a question, so Q-1 was reopened.
6.  `update_count` went to 3, `reports_since_progress` to 1 (no conclusion added, no question answered), and `movements` to 2.

What `idea check` says: no failures and no warnings (O-1 fails R-2, but R-2 is only `should`, and O-1 is not a conclusion). Q-2 rests on A-1, which followed forward is D-1, a discarded entry; that is listed for the person to look at. Re-entry: the problem is in `Problem`; there are no conclusions yet; the open questions are Q-1 and Q-2. Q-1 is the one to work next, with O-1 as its candidate answer and RK-1 as a reason to be wary of Q-2.

## Decisions made

Devon's decisions on this grammar, 2026-12-15:

1.  Link rules stay permissive (§4); no restrictions until real use shows a need. The links added for options, requirements and risks are typed by what they mean.
2.  Conclusions may carry an optional `confirmed by` note (§3).
3.  A question whose answer falls below insight reopens on its own (§5); an answer demoted from conclusion to insight still stands.
4.  Resolved ideas stay in the ideas folder; only abandoned and superseded ideas move to `.archive/` (§2).
5.  A `contradicts` link records a conflict between entries (§4); resolving conflicts is out of scope until release 2, where an open conflict blocks confirming and resolving (§4).
6.  A demoted conclusion keeps its `confirmed by` note (§3); a resolved idea can be superseded directly (§2).
7.  Constraints are renamed **Requirements**, with an optional MoSCoW priority; there is no separate Criterion kind (§3).
8.  **Options** are on the bottom rung and address a question or the whole idea; chosen means promoted to a conclusion, rejected means killed (§3, §5).
9.  **Risks** are off the ladder, threaten any entry, have open, mitigated, accepted and closed states, and close into History (§3).
10. The whole grammar is in release 1.
11. Prefixes: `R` requirement, `O` option, `RK` risk.
12. Choosing an option and answering the question it addresses stay separate steps (§3), normally sent in the same report.
13. A conclusion that fails a `must` requirement is a warning, never a block on resolving (§3, §8).

14. A question can be answered by an entry in another idea, so a forked question can be answered by the conclusion of the idea it was forked to (§4, §5).
15. `idea check` and resolving look across ideas: a risk in one idea that threatens another idea's entries is listed when that idea is checked or resolved (§4, §8).
16. `kills` and `supersedes` set their targets aside (§3, §4).
17. `confirm`, `prioritize` and accepting a risk need a reconciling report, as do `kills` and `supersedes` links (§10).
18. New moves: assumption to question and question to option (`reframed`); a risk can close as `happened`, pointing to the entry it caused (§3, §5).

Decisions 14–18 came from the adversarial review, 2026-12-15.

Made in the round-2 review, within those decisions: a pruned question whose answer stops standing is re-added to the file rather than only named (§5); a move can give the entry a new headline (§5); merges are not counted as moves (§5); risk states are one `state` note kind, and risk directives are written `risk RK-n → state` so that "close" and "reopen" keep one meaning each (§10); a report is applied in a fixed order (§10).

Devon's decisions for release 2 ([`idea-import.md`](idea-import.md), 2026-12-15):

19. An import may create every kind a new entry can have, conclusions included; an imported conclusion is confirmed by the person who approves the import (§3; OQ1).
20. Another source that says the same as an entry is recorded with an `also in` note, added by a `cite` directive (§3, §10; OQ2).
21. A recorded contradiction is not an inconsistency, but while an idea has an open conflict no conclusion can be confirmed in it and it cannot be resolved; archiving is not blocked (§4, §5, §8; OQ7).
22. Competing requirements, `won't` included, conflict like any other entries. A contradiction with an entry of a resolved idea is an open conflict of the active idea, settled there by a take-down from another idea that leaves the old idea resolved. Adding a conclusion is confirming one (§4, §5; OQ9).

Devon's decisions on take-downs, 2026-12-16 (OQ15–OQ18 and OQ20):

23. A `close` take-down removes the risk from the resolved idea with a `closed` History row, as *close risk* does; an insight of a resolved idea may be invalidated or killed, as with a move; the entry that takes down must already be in the active idea before the report; the record in the resolved idea is a Resolution line, not a History row, because the entry taken down stays live; only insights and assumptions carry `invalidates` (§5, §8, §11).

Devon's decisions for release 3 ([`idea-hostile-review.md`](idea-hostile-review.md), 2026-12-17), which change 5, 21 and 22:

24. A problem found in the idea is a Flaw (`FL`), with one of five types, a reviewer and targets; it is closed by the person, fixed, accepted or rejected, each with their name and reason (§3, §5).
25. A contradiction is a Flaw with two targets; the `contradicts` link and open conflicts are retired, and the first write by release 3 turns every open conflict into a contradiction Flaw (§4).
26. An open Flaw blocks confirming a conclusion whose dependency set holds one of its targets, and resolving its idea; an open contradiction in another active idea blocks the same (§4, §5, §8; OQ1, OQ6, OQ9, OQ10).
27. A contradiction cannot be accepted; rejecting one removes it and unblocks both sides, in both ideas when it spans two (§5; OQ2).
