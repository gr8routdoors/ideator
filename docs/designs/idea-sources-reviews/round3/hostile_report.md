# Hostile review, round 3: `idea-sources.md` (release 5)

*   **Reviewed:** commit `775acae`, only what changed since `28dd5b0`, and whether it agrees with the rest.
*   **Date:** 2026-12-26
*   **Line numbers** (D:n) are of `docs/designs/idea-sources.md` at `775acae`.
*   **Not raised:** the scope, stated choices (no normalization of a pin, warn and never block, a fork or a second host name needing `same as`, `also in` quotes counting together), and anything in the first two rounds.

**Result:** nothing high, 10 medium, 9 low. The new ideas hold. Most findings are older rules that still assume a pin is the hash of a text, and git cases where the writer states more than it knows.

## Medium

### H3-1. contradiction · medium · The person is said to see each address before the merge, and nothing shows it

*   **Where:** "Security and privacy", D:659; the Effects line, D:387–391; the passage view, D:524–549.
*   **Evidence.** D:659, on private hosts and paths on someone's machine: "Effects show each address before the merge." The Effects line is `S-new1 → S-3 v2 (new version), S-new2 → S-4 v1 (new source)`: no address. The passage view prints the title. Now the writer also derives the address itself from a remote (D:358), so not even the agent wrote what gets committed.
*   **Outcome.** A private host or project name goes into a shared file unseen. A wrong derived address (H3-5) is unseen too, and D:674's answer, "the agent writes the address", needs somebody to notice.
*   **Fix.** Give the address in the Effects for each new source and each changed address, and put `not committed` and `an address on this machine only` beside it. Say whether those marks count when the merge compares Effects (D:393 counts only "the words in brackets").

### H3-2. contradiction · medium · An import of an unchanged PDF can warn that its words are gone

*   **Where:** "What a new version takes away", D:395, against D:399 and D:320.
*   **Evidence.** D:320: the file is hashed "so that two extractions of one PDF are one version". D:399: when the file has a pin's hash, "nothing needs to be looked for in the entries that cite that version". D:395 has no such exception: for each source "that the import reads again", an entry whose words are not in the last staged text gives a warning.
*   **Outcome.** S-5 v1 is imported again, byte for byte the same. The second extraction joins a hyphenated word. Effects say `S-new1 → S-5 v1 (already read)` and also that S-new1 "no longer has the words I-4 rests on". The skill makes that an item for the person's decision. `idea sources` says `as read` at the same time. The "part has changed" line does the same.
*   **Fix.** Use D:399's rule in both places: entries that cite the version just matched are not looked at.

### H3-3. inconsistency · medium · Two older rules still take a pin's hash for the hash of a text

*   **Where:** hostile reviews, D:442; `idea passages IDEA-NNN`, D:564 and D:658.
*   **Evidence.**
    1.  D:442 marks a given text `given, v2` "for a text with the hash of a pin", and `given, not a version the idea has read` for any other. A `file` pin has the hash of the PDF, and the text given never has it. D:442 also tells the agent to pass the pin copy.
    2.  D:564 prints a passage "from its pin copy, or from the file in the repository when it still has the pin's hash". An unchanged PDF in the repository has the pin's hash.
*   **Outcome.** (1) The reviewer is told that the very text the idea was imported from is not a version the idea has read, for every PDF source. (2) A teammate with no copy asks for the passage behind an entry, and the writer looks in the raw bytes of the PDF.
*   **Fix.** (1) A text that is a pin copy of a version is that version. (2) "Or from the file in the repository when it is a text file and has the pin's hash"; otherwise `text not in this checkout`.

### H3-4. error · medium · The commit on a pin can be one that the addressed repository does not have

*   **Where:** "A file in another repository", D:358–359; CUJ 30 step 3, D:203.
*   **Evidence.** The commit is "that of the clone's `HEAD`, when the file there has exactly the bytes that were read". Nothing ties that clone to the address. D:358 has the agent write another address, with `--file`, for a fork or a remote with no usable name, and D:321 lets `--file` name any file. `not committed` is shown "because a teammate could not find that text". CUJ 30: "The address and the commit say where the text is."
*   **Outcome.** Three cases give a commit nobody can use, with no word in the Effects:
    1.  a vendored copy, committed in repository B, given with `--file` for a source in repository A: A's address gets B's commit;
    2.  a commit made only in the fork, on the address of the original;
    3.  a local commit that was never pushed.
*   **Fix.** Record a commit from a clone only when the address was derived from that clone, or is the address its remote gives; otherwise only what the agent writes as `*commit:*`. For case 3, soften CUJ 30 and the reason in D:359: the commit is where it was read, and may not be on the host. (`git log HEAD --not --remotes` can tell without the network, if a mark is wanted.)

### H3-5. error · medium · "No dot" does not find an SSH alias, and some ordinary remotes fall outside the three forms

*   **Where:** D:358.
*   **Evidence.** "a short name from someone's SSH settings, which has no dot" gives no address.
    1.  The usual alias for a second account on one host is the host's name with a suffix: `git@github.com-work:acme/platform.git`. It has dots.
    2.  An intranet host over HTTPS can have no dot (`https://gitlab/acme/platform.git`), and is a name others can use.
    3.  `git@git.example.com:/srv/git/platform.git`, usual on a plain SSH server, has a path that starts with `/`. Put after `<host>/`, it gives `git+https://git.example.com//srv/git/platform//docs/x.md`, where the first `//` already ends the repository (D:355).
*   **Outcome.** (1) The committed address names a host that exists only in one person's settings, and a teammate's import of the same file is a second source for good. (2) Falls back to a `file://` path for no reason. (3) An address that cannot be read back.
*   **Fix.** Apply the dot rule to SSH remotes only. Strip a leading `/`. Do not claim to detect aliases: with H3-1's fix the address is seen, and the agent corrects it. Add the three to Phase 1's list of remotes.

### H3-6. gap · medium · An address the agent writes in the new form is neither checked nor brought to its one spelling

*   **Where:** D:355–360, the refusals D:334, matching rule 2 (D:377).
*   **Evidence.** Dropping `.git`, lower case for the host and percent-encoding are described for an address the writer derives. For one the agent writes, only `#`, `?`, a user name and a link to a host are refused. "Any other URI" is legal (D:276), so a malformed address of this form passes as one. Rule 2 asks for equality.
*   **Outcome.** `git+https://github.com/acme/platform.git//docs/limits.md`, the spelling pip and Terraform use, `git+https://GitHub.com/…`, one with a space, and one with no `//` are all accepted. Each is another source than the one a teammate's clone gives. CUJ 30 step 4 ("It is the same source") then fails, and sources are never joined.
*   **Fix.** One sentence: any address that starts with `git+https://` goes through the same function as a remote's, and is refused when it has no `//` and file path after the repository.

### H3-7. gap · medium · The writer rewrites an address before matching, so a source stored under the old one is missed

*   **Where:** D:317, D:376–379, the migration D:498–499, CUJ 29 step 6 (D:198).
*   **Evidence.** The migration keeps a `file://` URI and a link to a branch as they are. When the agent stages that same `file://` URI again, the writer replaces it with the `git+https` form (D:317) and matches by the new one. Rule 2 finds nothing. Rule 3 is only for `unknown`. Only a `same as` line helps (D:376), and nothing tells the agent to write one. A migrated source has no pin, so `same text as S-1` cannot show either.
*   **Outcome.** A team that imported from a sibling clone under release 4 imports the same file, by the same address, and gets a second source. CUJ 29's "It is matched to S-1 by its address" is not true of it. The refusal of a link to a branch has the same hole: the idea has a source with exactly that link, and the refusal does not say so.
*   **Fix.** When the address as the agent wrote it is an `address` or `also at` of a source, the writer writes the `same as` line itself; the refusal of a link names the source that has it. No new state is needed.

### H3-8. error · medium · A file kept in git-lfs is always reported as `not committed`

*   **Where:** D:359.
*   **Evidence.** "The writer compares the bytes itself", with the file at `HEAD`. With git-lfs the file at `HEAD` is a pointer of three lines. Tried with git-lfs: a clean checkout with nothing changed (`git status` empty) has another blob hash at `HEAD` than `git hash-object --no-filters` gives for the file. The same holds for any filter, and for `working-tree-encoding`.
*   **Outcome.** Large PDFs in repositories are what git-lfs is for, and they are what this change adds. For each, Effects say `not committed`, "because a teammate could not find that text", which is false; the pin has no commit, and the person is asked to decide on it.
*   **Fix.** Say what is known: `commit not known`, for every case where the bytes do not match. Do not run the filter; D:660 promises that nothing of the clone is run.

### H3-9. error · medium · An empty anchor above a heading, the common form, gives an empty passage

*   **Where:** "Finding a passage", D:345.
*   **Evidence.** For an empty element, the passage is "the text from there to the next heading … (for an empty element, of any level)". In Markdown the anchor is usually put on the line before its heading:

    ```markdown
    <a id="limits"></a>

    ## Limits

    We never retry more than three times.
    ```

    By the rule, the next heading is `## Limits` itself, so the passage is the anchor alone. Tried with a direct reading of the rule.
*   **Outcome.** Every quote cited as `#limits` in such a file is refused as not in its passage. The form works only when the anchor is inside or under the heading. An element whose end tag HTML lets one leave out (`<p id=…>`, `<li id=…>`) has no rule either.
*   **Fix.** Fewer cases: an ID is the element with its text; for an ID on a heading, or on an empty element, the passage is the section of that heading or of the next one. For anything without an end tag, refuse and cite by heading or lines.

### H3-10. contradiction · medium · The agent is to say what is different where the old text does not exist

*   **Where:** D:300, D:419, against D:292 and D:756.
*   **Evidence.** The part is there because it works "also for a teammate who has no copy of the old text". Before a confirmation the agent "reads each changed part the conclusion rests on and **says what is different**"; for a text the agent gave, it "reads **both** before it says that anything changed".
*   **Outcome.** In every checkout but the one that ran the import, there is a fingerprint, a quote and the new passage. The agent cannot say what changed. It can only guess, just before a decision, or break the skill's rule.
*   **Fix.** Have it do what D:395 already asks: read the new part and say whether the entry still holds. Only with a pin copy does it say what changed.

## Low

### H3-11. gap · low · Two extractions of one file: nothing says which one an import used

*   **Where:** D:429, D:339, D:336, G§13 (D:485).
*   **Evidence.** A second extraction is a second copy of the same pin, and "a passage is looked for in each". The staging file's pin line has the file's hash, not the text's. D:339 says every step uses "its pin copy", as if there were one.
*   **Outcome.** A quote missing from the text just given is accepted when an older extraction has it, and the view can print the passage from the older one, under a part that was worked out from the other.
*   **Fix.** Put the text's 12 digits, which are in the file name already, on the staged pin line, and look only there for staged items.

### H3-12. gap · low · A file in a submodule has two legal addresses

*   **Where:** D:317, D:362, D:658.
*   **Evidence.** A file in a submodule, or in another clone inside this folder, is both "in this repository" and "in a clone of one". Its relative path is a regular file inside the repository, so it is accepted; git gives the submodule as its root (tried).
*   **Outcome.** `vendor/platform/docs/limits.md` and `git+https://…/platform//docs/limits.md` are two sources of one idea, against "a file here is one source however it was named". With the path, a teammate who cloned without submodules gets `gone`, which is raised unasked.
*   **Fix.** The innermost git root decides: the file belongs to the submodule's repository, by path or by URI.

### H3-13. contradiction · low · The state table does not know `--file`

*   **Where:** D:407 and D:410; D:399.
*   **Evidence.** The first state that applies is given. `not read here` applies when "the writer cannot read it, and no text was given". For a PDF from the web given with `--file` and no text, that comes before `changed`, whose row describes this very case, and before `as read`. For a source pinned by its file and given only `--source`, "`--file` is needed", but no state or refusal is named.
*   **Fix.** "No text and no file was given." With text alone for such a source: refuse, and name `--file`.

### H3-14. gap · low · `the file has changed since` cannot be shown for a file outside the repository

*   **Where:** D:553, D:339; D:317.
*   **Evidence.** The mark is promised for "a file edited since it was staged". The writer now also reads files in other clones, and replaces their address by one that no longer says where on the machine they are. No field keeps the path.
*   **Outcome.** In CUJ 30, a file edited between staging and approval is shown with no mark, so its old passage passes for the present one, which is what the mark is there to prevent.
*   **Fix.** Say that the mark is for files in this repository.

### H3-15. gap · low · ` · generated` is lost when the source is already known

*   **Where:** D:381; D:370; D:462.
*   **Evidence.** The mark is part of the `type` line, and at a match "titles and known types are kept".
*   **Outcome.** A report imported as `design_doc` is later seen to be generated. The new import stages `design_doc · generated`; the merge drops the word. No command changes a merged source's type, so it can never be added.
*   **Fix.** The mark is taken from the newest staged source; the rest of a known type is kept.

### H3-16. gap · low · The text that a part is made from is not quite defined

*   **Where:** D:292, D:297, D:345.
*   **Evidence.** (1) "A renamed heading changes nothing" holds only when the heading's own line is left out. D:345 does not say so, and today's function returns the section with its heading (`staging.py`, `_passage`). (2) Runs of space count as one, but space at the ends is not dropped. Tried: the last section of a file with no final line end, and the same section after another one is added below it, have different fingerprints.
*   **Outcome.** Two builders get different digits, and digits are committed. A turn added at the end of a transcript can mark the turn before it as changed.
*   **Fix.** "Without the heading's line, and without space at either end."

### H3-17. gap · low · `*commit:*` is accepted where it means nothing

*   **Where:** D:360, D:478, D:330–337, D:347.
*   **Evidence.** The staged form allows the line with any address, and no refusal covers a path in this repository, a page or a paste. For a file in a clone the writer works the commit out, and `replace` can change it; which one counts is not said.
*   **Fix.** Refuse it unless the address has the `git+https` form and the file was not read from a clone.

### H3-18. inconsistency · low · Phase 0 does not measure one of the two kinds of noise it is said to measure

*   **Where:** the risk row D:673, against D:785 and D:787.
*   **Evidence.** The risk is "a long section, **a new extraction**", with "Phase 0 counts how often". Step 1 counts changed parts for edits taken from git. Step 2 reads pages twice, and records hashes and lost quotes, not parts.
*   **Outcome.** Parts are kept or dropped without knowing whether every second reading of a page marks its entries.
*   **Fix.** Count changed parts in step 2 as well.

### H3-19. inconsistency · low · The overview still says that a pin is the hash of the text

*   **Where:** D:17, against D:40 and D:279.
*   **Evidence.** "one **pin** per version that was read: the SHA-256 of its text". For a PDF it is the file's.
*   **Fix.** "The SHA-256 of what was read."

## Checked and not raised

*   **The examples parse.** Each source, pin and citation line in "A source in the idea file" and the staged example fits the productions; hashes have 64, commits 40 and parts 12 digits; the last `"…"` is still the quote, because the part holds no quotation mark.
*   **Parts:** lines added above a range; a quote present twice, under one heading name or two; a heading moved or renamed (with H3-16); several citations and versions; a citation with no part, which is not counted. A `cite` of a new part is possible: today's writer has no check that would refuse a second citation of the same source.
*   **Line ends:** the pin of a checkout with Windows line ends differs from its teammate's, so the state is `changed`. That is the stated choice; words and parts are not affected.
*   **Remotes:** the three forms in the text, a nested group, a password; a second worktree, whose root and remote git gives as usual. Azure's and other hosts' separate SSH names, forks and mirrors are the risk the document records.
*   **Deletion:** a text of a file that is not text goes and stays with the file's hash, and `--forget` deletes every extraction.
*   **Files outside the repository** are opened only when a report or an option names them, and an address in an idea file cannot lead there. Reading the root, the remote, `HEAD` and a blob's hash runs no hook and no filter.
*   **Generated documents** and **Alternatives K to N**, apart from H3-10, H3-15 and H3-18.
