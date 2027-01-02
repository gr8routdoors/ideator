# Review, round 4: `idea-sources.md` (release 5): the changed sections

*   **Reviewed:** commit `b2f3e1d`, the whole spec, with the weight on what changed since `28dd5b0`.
*   **Date:** 2026-12-26
*   **Lenses:** the hostile reader and implementation readiness, in one report.
*   **Checked against:** `gitutil.py`, `staging.py`, `stagingfile.py`, `merged.py`, `hooks.py`, `bin/idea`, and experiments in a temporary folder (git 2.43, Python 3.13). "Line n" is a line of the spec.
*   **Not raised:** what a pin is and the scope (decided), stated choices, and findings of rounds 1 and 2.

**Result:** no Blocker, 7 Major, 12 Minor. The new model holds: a hash on each citation, no versions, and the first state that applies. It is also simpler than the last one. No numbered version, pin line or pin copy is left in the design. What is wrong is mostly around it: what the writer learns from a clone, what it forgets between two commands, and where a passage ends.

## Major

### N4-1. What is learned when a source is read is lost at the next staging command

*   **Where:** "A file in another repository" (line 387), matching rule 2 (line 405), "The writer recomputes the match … at every staging command and at the merge" (line 411), G§13 (line 510).
*   **Evidence.** For a file in a clone, the writer replaces the `file://` URI by the `git+https` form. The staging file then holds the address, type, `same as` and `*read:*` (day, text hash, file hash, `given`). Two things need the URI, or the clone, again:
    1.  **`not as on the remote branch`.** Effects are computed afresh at every staging command (`_finish`, `_refresh`), and a source is read once. After `idea replace --item I-new1` nothing says any more that the mark belongs there.
    2.  **Rule 2's second sentence**: "A `file://` URI is compared as the agent wrote it too, for a source from before the upgrade". At the second command the URI is gone, so `S-1 (known)` becomes `S-4 (new)`.
*   **If left:** the mark disappears before the person approves. A re-import of a migrated `file://` source changes its outcome at the next command, or is refused at the merge, and in the end makes a second source.
*   **Fix.** (1) Add the mark to the `*read:*` line, as `given` is. (2) When the URI as written is an address or `also at` of a source, the writer writes the `*same as:*` line itself. Then rule 2 needs no second sentence.

### N4-2. The comparison with the remote branch passes a file that was never committed, and can use the network

*   **Where:** line 387; "touches no network", lines 385 and 685.
*   **Evidence.** The spec gives the command: `git diff --quiet refs/remotes/origin/<branch> -- <file>`.
    *   `git diff <commit>` does not look at untracked files. A new file that was never added, and an ignored one, both gave exit code **0**: "as on the branch". The spec promises the mark when the file "is not there".
    *   In a partial clone (`--filter=blob:none`) with an edited file, the command ran `git fetch` to get the blob.
*   **If left:** the clearest case of text nobody else can find is the one that gets no mark. The security section makes a promise the command breaks.
*   **Fix.** Compare two object names: `git rev-parse --verify refs/remotes/origin/<branch>:<path>` with `git hash-object <file>`. Tried: no name for the untracked file, equal names for a clean one. It reads no blob, and needs no word on external diff programs.

### N4-3. The branch taken from a clone is often not the one a teammate would write

*   **Where:** lines 385 to 387.
*   **Evidence.** One file has one address only if every clone gives the same branch.
    1.  **The default is not known.** `refs/remotes/origin/HEAD` is missing after `git init`, `remote add`, `fetch` (as CI and hosted checkouts are made), after `clone --depth 1 -b release/2`, and in the checkout this review ran in. A clone on `main` then gives `… · branch main`, and a teammate's clone gives no branch. By line 384 those are two sources. The tests name the case ("known and not known"), and the text does not say what it gives.
    2.  **The local name.** `git checkout -b wip origin/release/2` is on branch `wip`. The address becomes `… · branch wip`, a name that exists on one machine, marked `not as on the remote branch` although the file is exactly as on `release/2`.
    3.  **The only remote is not `origin`.** Its address is used, but the default and the comparison are looked up under `refs/remotes/origin/`. The default is then never known, and the mark is always there.
    4.  **No remote at all**, or several without an `origin`: line 385 says what a folder or a short SSH name gives, and not this.
*   **If left:** second sources, and branch names in shared files that nobody else has.
*   **Fix.** Use the branch the clone's branch follows on that remote (`@{upstream}`), and its own name only when it follows none. Write "the chosen remote" for `origin`. When the default is not known, add that to the mark in Effects, so that the agent takes the branch off. Say once: "Whenever the clone gives no address, the `file://` URI stays."

### N4-4. A deleted branch still reads as `as read` from a clone

*   **Where:** "Reading it again", line 392; CUJ 30 step 4 (line 209); the risk row "A branch is deleted or merged".
*   **Evidence.** The agent may read "from a clone with `git show origin/release/2:docs/limits.md`". Tried: after the branch was deleted on the remote, and after `git fetch`, that command still printed the old file. Only `git fetch --prune` removes the name. Without any fetch the clone is as old as its last one.
*   **If left:** "A branch that is gone is reported" fails in one of the two ways given to read it, and a changed file on a live branch is `as read` too, just before a confirmation.
*   **Fix.** "From a clone, after `git fetch --prune`; if that fails, the agent says how old the clone is."

### N4-5. Where a passage ends is not defined for headings and timestamps, and the hash depends on it

*   **Where:** "A citation", lines 288 to 296.
*   **Evidence.** "Next heading" and "a timestamp of the same form" are not defined.
    *   **A `#` line in a code block.** Today's `_passage` takes any line that starts with `#`. For a "Limits" section with a `bash` block holding `# show the current limit`, it stops in the middle of the block. The rest of the section can be rewritten and the state is `as read`. A quote from below the block is refused as not under "Limits".
    *   **A time in running text.** "It began at 00:12:05 on the recording" ends the passage of `00:14:20 Priya` after one line. The next line, with the quote, is then refused.
    *   **HTML.** Raw HTML is cited by ID, and for an ID on a heading the passage is "that heading's section". Nothing says that `h1` to `h6` count, and only there.
    *   **An element without an end tag**, valid for `<p id=…>` and `<li id=…>`: "to the line its end tag is on" gives nothing.
*   **If left:** hashes are committed. A later correction makes passages read as changed everywhere, and until then edits are missed.
*   **Fix.** Three sentences. A heading is a `#` line outside a fenced code block, or in an HTML file an `h1` to `h6` element. A timestamp counts only at the place in its line where the cited one stands (after the same leading marks). An ID on an element with no end tag is refused, as other empty elements are: cite lines.

### N4-6. The option table does not give each address one row, and two other places disagree with it

*   **Where:** the table (lines 344 to 350), "What changes" (line 219), "This repository's own address" (line 390).
*   **Evidence.**
    *   For `https://example.com/limits`, `--file` is **Refused** if it is "a page" (row 3) and **Given** if it is "a file at a web address" (row 5). The writer has only the address, and cannot tell. The tests list "`--file` for a page".
    *   "What changes": "for anything else, `--source S-newN PATH` is required". By row 5, a text file given with `--file` refuses it.
    *   This repository's own address, read on the host and given with `--source`. By the final address it is row 1, and `--source` is refused. By line 390 it is compared with the file here, which needs that text. The test list has both outcomes of the comparison.
*   **If left:** the refusals, most of `test_staging.py`, are the builder's guess.
*   **Fix.** Merge rows 3, 4 and 5 into one for "anything the writer cannot open": give the file with `--file` if there is one; `--source` is needed when there is no file, or when it is not text. Refuse `--file` only for a paste. In "What changes", point to the table. Add one row for this repository's own address: options accepted, compared with the file here.

### N4-7. Three open questions still give the old design's consequences

*   **Where:** OQ3 (line 91), OQ5 (line 97), OQ6 (line 98).
*   **Evidence.**
    *   **OQ3**, which only the owner can answer: without quotes, "only that checkout can tell whether a passage changed". The hash is now in the idea and covers the passage, so every checkout can tell that. What is lost is telling "changed" from "words gone", and which of two like-named headings is meant.
    *   **OQ5**: without a quote, "any edit to a page flags every entry that came from it". An edit elsewhere in the page is now no change (line 305). It would flag the entries whose passage was edited.
    *   **OQ6** asks whether "a changed passage" warns, and recommends "warn". `changed` is now a state of its own, given as information; the warning is for `gone` and `words gone` (lines 433 to 438).
    *   Also, "the questions keep their numbers … because the review reports use them" (line 86), but OQ1 now asks something else than it did in rounds 1 and 2.
*   **If left:** the owner decides on costs that no longer exist. For OQ3 the case against is overstated.
*   **Fix.** Reword the three. Say that OQ1 is new.

## Minor

### N4-8. A submodule is always refused by the rule meant for it

*   **Where:** lines 385 and 386.
*   **Evidence.** "The innermost one, for a submodule", and "a clone that is on no branch is refused". A submodule is checked out on no branch: after `clone --recurse-submodules`, `git branch --show-current` printed nothing. Hosted checkouts of a tag or commit are the same.
*   **Fix.** Drop the refusal. On no branch, write no branch, which means the default one. The comparison then marks the file when it is not as there.

### N4-9. After a branch is merged, `same as` can be refused, with no way on

*   **Where:** lines 384, 392, 364; risk row "A branch is deleted or merged".
*   **Evidence.** One file on two branches is two sources, S-2 (default) and S-4 (`release/2`). The branch is merged and deleted. The advice is the default's address with `same as S-4`. Line 364 refuses it: "the staged address belongs to another source of the target".
*   **If left:** the likeliest way for two such sources to end leads to a refusal, and S-4 can never be compared again.
*   **Fix.** One sentence: when that address is a source already, import it as that source and cite the entries again; S-4 stays as it is.

### N4-10. The usual links to a file on a host are not refused

*   **Where:** lines 389 and 363.
*   **Evidence.** The rule names `https://github.com/…/blob/…` and `/-/blob/`. An agent that fetches a file's text uses `https://raw.githubusercontent.com/acme/platform/main/docs/limits.md`, or `/-/raw/`. A company's own GitHub host has `/blob/` at another host name. All are accepted as web pages.
*   **If left:** one file is a second source, with the branch hidden in the URL, and matching by address never joins them.
*   **Fix.** Refuse `/blob/` or `/raw/` in the path at any host, and `raw.githubusercontent.com`.

### N4-11. A user name in an address is both dropped and refused

*   **Where:** line 382 ("no user") and line 362 ("it holds a user name or password").
*   **Evidence.** The first applies to "every such address"; the second to the staged address. `git+https://git@github.com/acme/platform//docs/x.md` gets both.
*   **Fix.** Dropped from a clone's remote, refused in an address the agent writes.

### N4-12. New Effects lines have no grammar, and one has no place

*   **Where:** lines 412 to 427, G§13 (line 510).
*   **Evidence.** Effects are parsed line by line in a fixed order, and `_size` refuses anything after the size line. `Source` lines have three examples and no production. The "last line" that names entries whose passage is `changed` has no example, no production and no place, and nothing says whether it counts when the merge compares Effects. No test names it.
*   **Fix.** Add the productions, with the line for changed passages before the size line and not compared.

### N4-13. A passage that only moved cannot be shown to a teammate

*   **Where:** line 589; line 683.
*   **Evidence.** With no copy, `idea passages IDEA-NNN` prints from the file "only when the passage **there** has the citation's hash". Lines added above `lines 10–20` give the state `moved` and its place, yet the view says `text not in this checkout`, while the same text is in the file.
*   **Fix.** "When it is `as read` or `moved`." The passage has the citation's hash either way, so the security rule holds.

### N4-14. The text of a changed page is deleted before the person decides about it

*   **Where:** line 429, CUJ 26, line 327.
*   **Evidence.** `idea sources` deletes a file given from `.scratch/` unless words are gone. When the person has looked at a `changed` passage and says that the entry stands, the agent stages a `cite`. That needs the page's text again.
*   **Fix.** Delete it only when every entry is `as read` or `moved`.

### N4-15. A text given with `--file` escapes the mark for given text

*   **Where:** the table, line 352, line 578.
*   **Evidence.** For a `git+https` or web address, the same retyped text in `.scratch/` is marked `text given by the agent` with `--source`, and not with `--file`. The view's mark is what tells the person that the evidence may be a retelling.
*   **Fix.** A text file from `.scratch/` is marked `given`, whichever option names it.

### N4-16. Whether a citation with no hash may be repeated has two answers

*   **Where:** line 372 against G§10 (line 505) and the refusal at line 365.
*   **Evidence.** Prose: "word for word with its hash". Grammar: "one the target has, unchanged", which includes the migrated form with neither quote nor hash. Refusal: "a citation has no quote".
*   **If left:** it is unclear whether a typing error in an entry from before the upgrade can be corrected without importing the document again.
*   **Fix.** Accept any citation the target has: drop "with its hash", and say that the refusal is for `S-newN` citations.

### N4-17. The worked example of the hash is not there

*   **Where:** Phase 1's tests, line 826 ("the hash: the example's, worked out by hand").
*   **Evidence.** No example gives a text and its digits. The only citation whose passage the spec prints is `sha256:5e0b7c91d2a4f318` (line 248, with CUJ 24's passage). Those two lines give `88ba3c1a401079f7`, and as one line, which `line 41` suggests, `8888630012b156cb`.
*   **Fix.** Say under "The hash" that the passage is that one line, and use `8888630012b156cb` in the examples.

### N4-18. `--forget S-n` goes by a number that can mean another source

*   **Where:** line 460; the merge record, line 469.
*   **Evidence.** Merge records stay when the git branch changes, and two branches can each have an S-4 (risk row "Two branches each add a source"). `--forget S-4` deletes the copies of both. When one is renumbered by hand to S-5 after the branches are merged, `--forget S-5` finds no record, deletes nothing, and "a copy that is not there is never an error".
*   **If left:** in the second case the person is told that a pasted chat is gone, and it is not.
*   **Fix.** Find the records by the source's title, which never changes after the merge, and give the number of copies deleted in the result.

### N4-19. Leftovers of the old design

*   `docs/roadmap.md`, release 5: "pinned to the version that was read". `idea-sources-brief.md`, "The problem": "a pin to the version that was read".
*   `docs/team-mind-brief.md`, "What Team Mind's tools would have to return": the document's content hash, "for a pin to come from Team Mind itself". A pin is now a hash of the passage, which its text gives.
*   Phase 2's staging tests: "the warnings, … and one when it is only moved" (line 841). It means an entry under a `move`; `moved` is now a state that gives no warning. Say "when the entry is only promoted".
*   Phase 2's list for `bin/idea` names what `--source`, `--item` and `--withdraw-from` take, and not `--file`.

## Round 3 findings

| ID | In HEAD |
|---|---|
| H3-1 | Settled: Effects give the address. The mark does not last (N4-1) |
| H3-2 | Settled: a file with the citation's hash is `as read` |
| H3-3 | Settled, both parts |
| H3-4 | Moot: no commit |
| H3-5 | **Open in part:** a remote path that starts with `/` still gives `//` after the host. Short names with a dot are a recorded risk |
| H3-6 | Settled |
| H3-7 | **Open in part:** the rule is there, and works only at the first command (N4-1) |
| H3-8 | Moot: no commit |
| H3-9 | **Open in part:** the anchor above a heading works; an element with no end tag has no rule (N4-5) |
| H3-10 | Settled |
| H3-11 | Settled: the staged line has the text's hash |
| H3-12 | **Open:** by a path, a file in a submodule is a file here; by a URI, it is in another repository |
| H3-13 | **Open in part:** text alone, for a source pinned by its file, has no state and no refusal |
| H3-14 | Settled |
| H3-15 | Settled |
| H3-16 | Settled |
| H3-17 | Moot |
| H3-18 | Settled |
| H3-19 | Settled in the spec; the same words are left in two other documents (N4-19) |
| RC3-1 | **Open in part:** exact text settled; headings (N4-5) and a worked example (N4-17) are not |
| RC3-2 | **Open in part:** as H3-9 |
| RC3-3 | **Open in part:** the table is there; its last two points are not settled (N4-6) |
| RC3-4 | Moot |
| RC3-5 | **Open in part:** the leading `/`; `http://` and `git://` remotes; whether `%40` and `@` in a path become one spelling |
| RC3-6 | Settled |
| RC3-7 | Settled |
| RC3-8 | Settled |
| RC3-9 | **Open in part:** `--file` in Phase 2's list; whether `stage --file` clears `.scratch/`; a test for the line on changed passages |
| RC3-10 | Settled, but for OQ6 (N4-7) |
| RC3-11 | Settled |
| RC3-12 | Settled |
| RC3-13 | **Open in part:** as H3-13; and a source pinned by its text, then given a PDF with `--file` and no text |
| RC3-14 | Moot |
| RC3-15 | **Open in part:** as H3-12; Phase 1 does not note that `gitutil.toplevel` gives `None` for a file's path (tried) |
| RC3-16 | Settled |

One rule closes H3-13 and RC3-13: a source is compared by what its citation has. `file sha256:` needs the file, `sha256:` needs the text, and without it the source is `not read here`.

## Checked and not raised

*   **The examples parse.** Each citation, address and type line in the example and in the staged block fits the productions, one way only. A passage that holds quotation marks still gives the last `"…"` as the quote.
*   **The states.** Their order gives one answer for several citations, a quote that is there twice, moved lines, a renamed heading and a text that goes back. A range that now ends after the text falls to `changed` or `words gone`. A PDF extracted again is `as read` by its bytes.
*   **A file edited between staging and merging:** the copy is used throughout, the view marks it, and a second staged source with the same address joins the first.
*   **Another worktree of this repository** with the same remote becomes the path, or is refused when its text differs.
*   **`.sources/`:** the one rule keeps what a quick undo needs. A quick undo after `--forget` finds its texts gone, which line 462 covers.
*   **The migration** agrees with the new citation. A name whose file is gone gets `unknown` and is matched by title later.
*   **Time:** reading 20 files of 1 MB, and splitting and hashing one passage in each, took 0.03 s. Normalizing the white space of all 20 took 0.17 s.
