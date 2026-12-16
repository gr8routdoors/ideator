# Release 2 build notes

Append-only notes on building release 2 from [`idea-import.md`](idea-import.md): each ambiguity in the spec, the reading chosen (the smallest one consistent with the rest of the spec), and each correction made to the spec or the grammar. "G§n" is a section of [`idea-grammar.md`](idea-grammar.md).

## Phase 1

### Step 1: the grammar

1.  **G§13's example digest.** The spec's example of a staging file has `target_digest: "9c1e…"`, but step 3 makes the header's validator require 64 lowercase hexadecimal characters, and step 6 asks for the G§13 example to round-trip. G§13 shows the example with a full 64-character digest; the spec's own example is left as it is (it is illustrative). *Correction to the example as copied into the grammar.*
2.  **"Release 1 implements all of this document."** The grammar's preamble said this; after the release 2 items it would be wrong. It now says release 1 implements the document as it stood before release 2, and lists what release 2 adds. *Correction.*
3.  **"Who owns what"** now lists the import staging file's text among what the grammar owns, since G§13 holds it (grammar item 10).
4.  **Where the release 2 decisions go in "Decisions made".** Item 11 says the list "gains Devon's release 2 decisions on the grammar: OQ1, OQ2, OQ7 and OQ9". They are appended at the end of the section as decisions 19–22, after the paragraph on the round-2 review, so that paragraph's "within those decisions" still refers to 1–18.
5.  **G§13's scope.** Step 1 lists "Header", "Exact form" (with its EBNF), "Placeholders" (with staging-file order), "`Changes`", "`Effects`" and the example; item 10 adds "how a merge turns the file into a report … with the approver's name in every confirmation". G§13 holds those, and a short opening paragraph. It does not hold "Same but for numbers", "Mergeable" or the staging commands, which are machinery (`idea-import.md` stays their home). The Effects list in G§13 gives what Effects lists, not how the writer computes it (a copy of the target and a stand-in name), which is machinery too.
6.  **G§8's new line kinds.** Item 5 says G§8's "list of lines gains" the invalidated/killed/closed line and that G§8 "gains" the sentence on open conflicts; the sentence is placed after the list as a paragraph of its own.
7.  **Item 6's sentence on `link-name`** ("does not, so no report writes it …") and the free-text sentence on `also in` are written as a paragraph after G§9's free-text rules, since an EBNF block cannot hold prose beyond comments.
