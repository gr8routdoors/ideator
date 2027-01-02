# Review, round 3: `idea-sources.md` (release 5): readiness and comprehension of the added sections

**Reviewed:** what commit 775acae changes against 28dd5b0, and whether the rest of the document, the brief and the roadmap agree with it. **Personas:** `comprehension.md`, then `implementation_readiness.md` with its standard (Mode: REVIEW).
**Checked against:** `gitutil.py`, `document.py`, `staging.py`, `bin/idea`, and small experiments in a temporary folder (Python 3.13, git 2.43). "Line n" is a line of the spec.
**Counts:** 0 Blocker, 8 Major, 8 Minor.

**Short answer.** The shape is right, a new reader can follow it, and it fits the code. A developer could not yet build it without guessing in four places: what exactly a part is a hash of, how far an HTML ID reaches, what an address looks like once written, and who supplies the commit. Two rules from earlier rounds were written when every pin was of a text, and give wrong answers for a pin of a file (RC3-6, RC3-7).

## Paraphrase

**What this proposes.** Beside its quote, each citation carries 12 digits of a hash of the cited passage, so the writer can tell that the words around the quote were edited. That is reported quietly, and blocks nothing. A file that is not text is identified by its own bytes, and its extracted text serves only for finding quotes. A file in another repository gets one address for everybody, with no branch or commit; the commit is on the pin. The writer derives the address from a local clone, or the agent writes it and gives the file with `--file`. For a document built from other artifacts, the agent cites those artifacts.

**How the existing system works, per this document.** Unchanged since round 2: only the writer changes idea files; an import is staged, checked, reviewed and merged; a source today is a name in free text.

No section failed to paraphrase.

## Document kinds against options, pin and marks

What the text gives for a staged source. **Bold** cells have no answer, or two.

| Document | `--source` | `--file` | Pin is of | Commit | Marks |
|---|---|---|---|---|---|
| Text file in this repository (path or `file://`) | Refused | Refused | The file | None | None |
| PDF in this repository | Required | **Not said** | The file | None | `file`, `given` |
| Text file in a clone, by `file://` | Refused | Refused | The file | `HEAD`, if the bytes match | None |
| PDF in a clone, by `file://` | Required | **Not said** | The file | `HEAD`, if the bytes match | `file`, `given` |
| Text file elsewhere on this machine | Refused | Refused | The file | None | None |
| PDF elsewhere on this machine | Required | **Not said** | The file | None | `file`, `given` |
| `file://` with no file here | Required | **Allowed by line 321, but line 334 refuses without `--source`** | The text, or the file | None | `given` |
| `git+https://`, a text, read on the host | Required | Not needed | The text | `*commit:*`, as given | `given` |
| `git+https://`, a text, with `--file` | Refused | Required | The file | **Not said** (RC3-4) | None |
| `git+https://`, a PDF, with `--file` | Required | Given | The file | **Not said** (RC3-4) | `file`, `given` |
| This repository's own `git+https://` address | **Refused (a file here), or compared (line 362)** | **The same** | The file here | None | **Follows from the option** |
| Web page | Required | Not needed | The text | **`*commit:*` not refused** | `given` |
| Web PDF, downloaded | Required | Optional | The file with `--file`, otherwise the text | **`*commit:*` not refused** | `file`, `given` |
| Paste | Required | **Not said** | The text | **`*commit:*` not refused** | `given` |

## Findings

### Major

**RC3-1. What a part is a hash of is not exact.** (*A citation*, line 292; *Finding a passage*, line 345)
*Evidence:* four things are open.
*   *The heading line.* The one passage function there is, `_passage` in `staging.py`, returns the heading with its section. Hashed that way, "Limits" renamed to "Retry limits" gives `9ff1820b658f` and then `1f6332fa051a`; without the heading both are `dc5df01780e9`. Line 297 says a renamed heading changes nothing, so the heading must be left out. "The section under it" only hints at that, and an ID on a heading is said to run "from there".
*   *The ends.* Trimmed or not gives another hash (`0ef48c79b72f`).
*   *White space.* "Spaces and line breaks" does not settle tabs and no-break spaces. Three plausible readings of one text gave three hashes.
*   *Lines.* `split("\n")` and `splitlines()` count differently when a text holds a form feed, which text extracted from a PDF often does. That moves `lines 10–20`.

*Outcome:* parts are committed. A second guess, in a later version, makes every section read as changed.
*Fix:* one sentence: the passage's lines (split at `\n`), without the heading line for a heading passage, joined with one space between words (`" ".join(text.split())`), in UTF-8. Add one worked example with its 12 digits, which is also the first test. Say whether the passage view still prints the heading.

**RC3-2. The passage of an HTML ID fails for the most common anchor, and is open for an element with no end tag.** (*Finding a passage*, line 345)
*Evidence:*
*   For an empty element the passage ends at the next heading "of any level". An anchor usually stands just before its heading: `<a id="limits"></a>`, then `## Limits`, then the text. By the rule the passage is the anchor and a blank line, so every quote under that heading is refused.
*   `<p id="limits">…` and `<li id="a">…` need no end tag in valid HTML. `html.parser` reports a start and no end for either, and the spec says "to its end tag".
*   Not said: that an end tag is matched by counting nested elements of the same name, and which headings count. In a Markdown file with an HTML anchor they are `#` lines, in HTML `h1` to `h6`.

`html.parser` itself is good enough: `getpos()` and `get_starttag_text()` give places in the raw text. An end tag's length has to be found by looking for its `>`.
*Outcome:* the new form is refused where it is most useful, and two builders write different parts for one element.
*Fix:* two cases. (a) An element with content and a matching end tag: from tag to tag. (b) Anything else (a heading, an empty element, no end tag): the section it opens, to the next heading of the same or a higher level; when only white space stands between it and a heading, it is that heading's section. A heading is a `#` line or `h1` to `h6`.

**RC3-3. `--source` and `--file` have cells with no answer and cells with two.** (*Reading a source*, lines 317 to 334; *The commands*; *What changes*)
*Evidence:* the table above.
*   Line 332 refuses an option "for a text the writer reads itself"; a PDF the writer can open is not a text, so `--file` for it is neither allowed nor refused.
*   Line 321 lets `--file` stand in for `--source`; line 334 refuses a `file://` URI "with no file and no `--source`".
*   This repository's own address becomes a path, for which options are refused, but line 362 compares "the text that was read, from another clone", which can only come from an option.
*   *What changes* still says `--source` is required for anything the writer does not read, which is not so for a text given with `--file`.

*Outcome:* the refusals, which are most of `test_staging.py`, are the builder's choice.
*Fix:* put a table like the one above in the spec in place of part of the prose. Two rules fill it: `--file` is accepted only when the address is not a file on this machine and not a paste; `--source` is required exactly when the bytes the writer has are not text, or it has none. For this repository's own address, an option is accepted and its bytes must equal the file's.

**RC3-4. Who supplies the commit is not settled when the file comes with `--file`.** (*A file in another repository*, lines 358 to 360)
*Evidence:* the bullet on clones covers a `file://` address. For an address the agent wrote, with `--file` pointing into a clone, the spec does not say whether the writer asks that clone for its commit. It is the way given for forks, so asking would put the fork's commit on the original's address, where it may not exist. `*commit:*` is accepted by the grammar on every staged source, a paste and a local file included, with no rule for when it disagrees with the clone. `idea replace` can change the commit, but the spec does not say whether leaving the line out keeps or removes one the writer found, or what happens to it when the address changes.
*Outcome:* a commit that cannot be found at the address, which is the one thing the commit is for.
*Fix:* the writer sets the commit only when it wrote the address itself. In every other case it is the `*commit:*` line or none. The line is refused unless the address is `git+https://` as the agent wrote it, and is replaced together with the address.

**RC3-5. From a remote to an address, and the written form of an address, are not fully given.** (*A file in another repository*, lines 355 to 362)
*Evidence:* addresses are matched as equal strings, so each of these makes two sources of one file, or none.
*   *Which remote.* With `url.….insteadOf` set, `git config --get remote.origin.url` gave `gh:acme/platform.git` and `git remote get-url origin` gave `https://github.com/acme/platform.git`. By the rule for hosts without a dot, the first gives no address.
*   *Forms not listed.* `git@host:/srv/git/p.git`: copied as it stands, the leading slash puts `//` right after the host, where the form ends the repository. `http://` and `git://`.
*   *Encoding.* "Characters that a URI does not allow are percent-encoded" leaves `#` and `?` as they are, since a URI allows them, and line 334 then refuses the writer's own address for `docs/C#.md`.
*   *One spelling.* For `docs/@a+b.md`, Python's `quote` writes `docs/%40a%2Bb.md`; an agent will write `docs/@a+b.md`. Nothing says that an address the agent writes is brought to the same form, or what happens to one with `.git`, a capital in the host, or a `.` or `..` part.

*Fix:* name the command (`git remote get-url`). Accept `https`, `http`, `ssh` and `user@host:path`, and nothing else. Strip leading slashes and `.git`. Pass every `git+https` address, whoever wrote it, through one function that decodes each part of the path and encodes it again with a stated set of safe characters. State the check for this repository's own address as equality after that function.

**RC3-6. A hostile review marks the text of a pinned PDF as a version the idea has not read.** (*Hostile reviews, bundles and withdrawing*, line 442)
*Evidence:* the marks compare the given text's hash with the pins: `given, v2` for "a text with the hash of a pin", otherwise `given, not a version the idea has read`. For a file that is not text the pin is now of the file, so no text can have its hash. The same bullet has the agent pass the pin copy's path; for a PDF that very copy gets the wrong mark.
*Outcome:* the reviewer is told that the right text is an unknown one.
*Fix:* a text is version n when it has the hash of pin n, or is one of the pin copies kept for it.

**RC3-7. Importing an unchanged PDF again can warn that its words are gone.** (*What a new version takes away*, line 395; *Keeping the text*, line 429)
*Evidence:* two extractions of one PDF are one version by design. But the Effects look for every standing entry's quotes in "the last staged text" of each source the import reads again, with no exception for `already read`. A second extraction with another hyphen or column order gives `S-new1 no longer has the words I-4 rests on` for a file whose bytes are the same. The added words `text given by the agent` do not say that nothing changed. `idea sources` already has the right rule at line 399: nothing is looked for in entries that cite the version whose hash the file has.
*Outcome:* a false warning, put to the person as a decision.
*Fix:* apply that rule here too, for words and for parts.

**RC3-8. The rule for generated documents fails for the first example it gives.** (*Generated documents*, lines 366 to 370)
*Evidence:* "a report from data" often says something that is in none of the data: a total, a percentile, a trend. The agent is to cite the artifact and not the document, and cites the document only when the artifacts "cannot be found or read". Here they can be read and hold no words that make the claim, while every citation needs a quote that does (line 286).
*Outcome:* the agent quotes a row of numbers that does not support the entry, or is stuck between two rules.
*Fix:* "When they cannot be found or read, or none of them says it in words that can be quoted, cite the document, marked `generated`." An example of one claim from two artifacts (a provenance and a `cite`) would help too.

### Minor

**RC3-9. The phases lag behind the additions.** (*Detailed Implementation Plan*)
*   OQ1 is to be answered "before Phase 2", but Phase 1 builds and tests the address of a clone. *Fix:* before Phase 1, or move that function to Phase 2.
*   Phase 0 "decides whether parts are kept" with no bar, unlike its other measurements. *Fix:* a number, or "Devon decides from the counts", as for the view.
*   Phase 2's list for `bin/idea` names `--source`, `--item` and `--withdraw-from`, and not `--file`, which its tests use. `clear_scratch` there deletes only `--source` files; the spec does not say whether a PDF given to `stage` with `--file` from `.scratch/` is deleted.
*   No test in any phase names the ` · generated` mark, a `*commit:*` line the agent gives, or the Effects line on changed parts.

Otherwise each phase can still be built and pushed alone.
*Outcome:* rework in Phase 1, and code without tests.

**RC3-10. "Part" has three meanings.** (*Terms*, line 45, and throughout)
*Evidence:* the term is defined as the fingerprint. The text then says that the agent "reads those parts" and that a part "has been edited around their words", where it is the passage. The release also has Parts A, B and C, and an address has a "first part". OQ6 still asks whether "a changed passage" warns, which now fits the quiet `part changed` as well as `words gone`.
*Outcome:* a first-time reader has to work out the sense each time; "part changed" beside "Part A" is hard to say aloud.
*Fix:* drop the term. Call it the passage's *fingerprint*, and the state `passage changed`. In OQ6 say "words that are gone".

**RC3-11. The `generated` mark can be lost at the merge.** (*Matching*, line 381)
*Evidence:* "Titles and known types are kept", and ` · generated` is at the end of the type. An idea that has the document as `design_doc` keeps that when a new version is staged as `design_doc · generated`.
*Outcome:* the mark is shown in the review and is gone from the idea.
*Fix:* the mark is taken over when either side has it.

**RC3-12. `idea passages IDEA-NNN` may print a PDF's bytes as text.** (*The passage view*, line 564; *Security*, line 658)
*Evidence:* it prints "from the file in the repository when it still has the pin's hash". Until this commit that could only be a text. A PDF in the repository now has its pin's hash, and a teammate without a pin copy takes that path.
*Fix:* add "for a pin that is not of a `file`"; otherwise `text not in this checkout`.

**RC3-13. `idea sources` has cells with no state for the new pins.** (*Has a source changed?*, lines 399 to 411)
*Evidence:*
*   The last pin is of a file the writer cannot open, and only `--source` is given. "`--file` is needed", but `not read here` requires that no text was given, and nothing else says whether it is refused.
*   The last pin is of a text (a web PDF first imported without the file), and a PDF comes with `--file`. Its hash is no pin's, so it reads as `changed` whether it changed or not. The next import makes a new version for the same reason.
*   `--file` for a source in the repository.

*Fix:* refuse the first and third with the reason. For the second say `pinned by its text; give the text`.

**RC3-14. "Not committed" is wrong for files in Git LFS and for SHA-256 repositories.** (line 359)
*Evidence:* the writer compares the file's bytes with the blob at `HEAD`. With a clean filter, as Git LFS uses, the blob is a pointer: a committed PDF in such a setup did not match. In a SHA-256 repository the blob's name has 64 digits, while `gitutil.blob_sha` always computes SHA-1, so nothing matches, although the grammar allows 64-digit commits.
*Outcome:* the person is told that a teammate could not find a file that is committed. PDFs are what LFS is used for.
*Fix:* say in Effects `could not confirm the commit`, and let `blob_sha` use SHA-256 when `HEAD`'s blob name has 64 digits. No LFS support is needed.

**RC3-15. A file in two repositories, and a helper that does not take a file.** (line 317; `gitutil.py`)
*Evidence:* a file in a submodule or in a nested worktree is under this repository's root and in a clone of its own; the text gives a rule for each and no order. Also, `gitutil.toplevel` returned `None` for every path of an existing file, because it runs `git -C <file>`; it has to be given the folder.
*Fix:* the innermost repository decides (`rev-parse --show-toplevel` in the file's folder). This also settles a submodule's address, which teammates share. Note the helper in Phase 1.

**RC3-16. The time limit does not hold for HTML passages by ID.** (*Non-Functional Requirements*)
*Evidence:* `idea sources` is to take under a second for 20 changed sources of 1 MB. `html.parser` alone took 4.5 s for 20 such pages here. Joining white space in 20 texts of 1 MB took 0.2 s with `split` and `join`, and 0.8 s with a regular expression.
*Fix:* except HTML IDs from the limit, and say that session start does not compute parts. The text says only that it does not raise them.

## What agrees

The grammar, the example block, invariants 15 and 16, *Data*, *Risks*, Alternatives K to N, CUJ 30, *Part C* step 6, the brief, the roadmap and `team-mind-brief.md` agree with the new sections, apart from the findings above. The citation line fits `document.py`: a quote may not hold ` · `, so the provenance only splits into three pieces where it had two. The deletion rule holds for `<64>-<12>.txt`, since it goes by the first number.
