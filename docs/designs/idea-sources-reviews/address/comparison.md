# How to address a source and a part of it: comparison

Read: `requirements.md` and `sources.md` only. Case numbers (#5) are from `sources.md`.
Evidence marks: **[doc]** read in the specification or the tool's own docs or source code; **[run]** tried here with git 2.43 / Python 3.13; **[me]** my judgement. Links are at the end.

## 1. The short answer

*   A file in git: **three plain fields**, `repo` (an ordinary URL), `path`, and `branch` only when it is not the default. A file in the same repository: `path` alone.
*   Everything else: **one field, `url`**, the source's own URL in whatever scheme it has, without its fragment.
*   No address at all: say so (`none`), do not invent one.
*   The part: **in the citation, in words with a fixed grammar** (`lines 10-20`, `page 7`).
*   Two addresses are compared by **a rule applied when comparing**, not by comparing the stored characters.
*   This is candidate F, sharpened. How sure: part beside the address 95%, branch beside it 90%, not the host's web page as the address 90%, **fields rather than one git string 70%**. Only the last is a close call.

## 2. Facts that decide it

**F1. Tools agree on the repository, and on nothing after it.** `git+https://host/owner/repo` means the same to SPDX, pip, npm and Nix. What follows does not **[doc]**:

| Tool | Branch | Path inside the repository | What `#x` means |
|---|---|---|---|
| SPDX 2.3, in-toto | `@branch` | `#docs/a.md` | the path |
| pip | `@branch` | `#subdirectory=docs` (a folder) | options |
| npm | `#branch` | `::path:` inside the fragment | the commit or branch |
| Nix | `?ref=` | `?dir=` (a folder) | an output of the flake |
| Terraform, go-getter, Kustomize | `?ref=` | `//docs` | nothing defined |
| Docker, older form | `#branch:dir` | same | branch and folder |
| Docker, newer form | `?branch=` | `?subdir=` | – |
| Package URL | `@version` | `#docs/a.md` | the path |

So a string that holds the repository *and* the path will be misread by most tools, whichever form is picked.

**F2. Tools that must *store* this use fields.** These precedents for F are missing from the candidate list, and they are strong:
*   Python's `direct_url.json`: `url`, `vcs_info.requested_revision`, `subdirectory`. It says of the one-string form: "it is not formally specified how to merge the parts of this data structure into a single URL". This comes from the community that made `git+https://…@rev`.
*   npm's `package.json`: `"repository": {"type": "git", "url": "git+https://github.com/npm/cli.git", "directory": "workspaces/libnpmpublish"}`.
*   Docker moved from `#ref:dir` to named parameters: "URL queries are more structured and recommended over URL fragments".
*   W3C Web Annotation: a `source` and, beside it, a `selector`.

**F3. `git+https` is not a registered scheme.** IANA lists `git`, `ssh`, `pkg`, `swh`, `ipfs` (provisional) and `doi`, `urn`, `mid`, `mailto`, `ftp`, `file`, `tag`, `ni` (permanent). No `git+…`, no `s3`, no `kb`. It is a custom, though a wide one. SPDX 3 no longer spells it out: `downloadLocation` is just a URI there, and a search of the SPDX 3 model finds no `git+` **[run]**.

**F4. Fragments are the wrong place, by the standards' own words.**
*   RFC 3986, 3.5: "The semantics of a fragment identifier are defined by the set of representations that might result from a retrieval action", and "the fragment identifier is not used in the scheme-specific processing of a URI".
*   RFC 8820, 2.5: other specifications "MUST NOT define structure within the fragment identifier" (except to define a reusable one for media types).
*   Web Annotation, 4.2.1: "It is RECOMMENDED to use FragmentSelector … rather than using the IRI with a fragment directly."
*   The published fragments disagree about the same thing. `#line=10,20` means lines **11 to 20** (RFC 5147, "Positions are counted from zero"); RFC 7763 says the same for Markdown ("`#line=10` identifies the eleventh line"). GitHub writes `#L10-L20`, GitLab `#L10-20`, SWHID `lines=10-20`, all three meaning 10 to 20.

**F5. Branch names hold every awkward character but a space.** git accepts `feature/JIRA-12_new#caps`, `a@b`, `a%2Fb`, `größe`, `a&b=c` and refuses `with space` **[run]**. `git+https://h/o/r@feature/x#caps#docs/a.md` is not even valid RFC 3986 (two `#`) **[run]**.

**F6. `git remote get-url` can hand out a password.** It expands the user's private `insteadOf` settings **[doc]**. With `url."https://user:tok3n@github.com/".insteadOf git@github.com:` it printed `https://user:tok3n@github.com/acme/platform.git`; `git config --get remote.origin.url` printed the harmless original **[run]**. Whatever format wins: read the configured value and always drop the user part.

**F7. What opens on a phone.** GitHub-flavoured Markdown turns only `http://`, `https://`, `ftp://` (and `www.`) text into links, and only at a line start or after whitespace or `*`, `_`, `~`, `(`. The sanitiser library GitHub-style pipelines use lets through `http`, `https`, `mailto` and relative links. So by specification `git+https://…`, `pkg:`, `swh:`, `s3:`, `doi:`, `urn:` are dead text there **[doc]**. (GitHub's live renderer was not reachable to confirm.)

**F8. Renames.** GitHub redirects the web and git addresses of renamed or transferred repositories, but stops as soon as someone reuses the old name; renamed branches redirect in file pages, not in raw links or `git pull`. GitLab: redirects last "as long as the original path is not claimed by another group, user, or project" **[doc]**. No address format cures this. The hash finds the change; a person or agent edits the one source entry.

## 3. The candidates

"Valid" is against RFC 3986 **[run]**.

**A. pip/SPDX: `git+https://host/o/r.git@release/2#docs/limits.md`.** Valid. The only *published* form whose own example is a file in a git repository (`…/MyProject#src/Class.java`); in-toto uses it for files too. pip clones the right repository and ignores the path; npm takes the path for a branch. A `#` in a branch must be `%23`; pip decodes it, SPDX's rules do not mention it. The path sits in the fragment, so **any step that drops fragments makes all files of a repository one source**, a false "same" (R3). Not clickable. Git only. SPDX recommends `refs/heads/<branch>`, forbids user names.

**B. go-getter: `git::https://host/o/r.git//docs/limits.md?ref=release/2`.** Valid by accident: it parses as scheme `git`, path `:https://…` **[run]**. `//` is a convention, not a standard ("It is a convention, not a real path element", Kustomize's source). go-getter splits on the raw text and does not look at `#`, so a fragment ends up in the path; it also cuts `https://web.archive.org/web/2020/https://example.org/a` in two **[run]**. Not clickable. Meant for folders.

**C. `git+https://host/o/r//docs/limits.md`, branch beside.** Valid. Its fault: it joins pip's front half to go-getter's back half, and **no tool found reads the whole**. pip, SPDX and Nix take `/o/r//docs/limits.md` as the repository; go-getter's prefix rule does not match `git+https` and it has no getter of that name; Kustomize accepts only ssh, file, https, http **[doc]**. A file `docs/a@b.md` becomes revision `b.md` in pip's parser **[run]**. Any path clean-up turns `//` into `/` and loses the split **[run]**. RFC 7595: "Schemes SHOULD avoid improper use of `//`" (said of the start of a URI; the empty segment itself is legal). In its favour: the fragment stays free for a part, and dropping fragments does no harm. Not clickable.

**D. Nix: `git+https://host/o/r?ref=release/2&dir=docs`.** Valid. Named parameters, so the least ambiguous string. But `dir` means a folder with a `flake.nix`; a file would need an invented key. A host that uses queries in repository URLs clashes. Not clickable.

**E. The host's page: `https://github.com/o/r/blob/release/2/docs/limits.md#L10-L20`.** Valid, and the only git form that opens the document in one tap. Bad as identity: branch and path run together (#7); each host has its own form, and nothing in `ssh://git@git.corp.example:7999/…` says which software runs there, so a small program cannot build it; the default branch must be named, so the address breaks when it is renamed. **Good as an extra link.** One help for #7: git cannot hold both `feature` and `feature/limits` **[run]**, so with a clone at hand its list of branches settles the split. Without one: ask.

**F. Plain URL and fields.** Valid, no invented syntax, needs no escaping in path or branch. The URL opens the repository page; the document is then a few taps away. Fields are named by us, so nobody else's tool reads the set, but the `repo` value alone is readable by every git tool.

**G. Package URL: `pkg:github/o/r@release%2F2#docs/limits.md`.** Valid, a real standard (ECMA-427), IANA provisional. Identifies *packages*. The `github` type defines the version as "a commit or tag" and lowercases owner and name. "There is no support for … host and port", so a self-hosted GitLab on port 7999 does not fit `github`; the newer `git` type puts the host in the namespace and marks it case-sensitive, but drops the transport. No web pages. Not clickable.

**H. SWHID: `swh:1:cnt:…;origin=…;path=…;lines=10-20`.** Valid, ISO/IEC 18670. It names *content*: a new version of the file is a new identifier, which is the hash's job here (settled point 2), not the address's. Software content only.

**I. Outside git: the URL as it stands.** Right for every scheme; see the rules in section 6.

**Added by me:**
*   **J. `ni:///sha-256;…` (RFC 6920)**, a permanent, published name for bytes. It would give pasted text (#18, #19) an address. Not worth it: unreadable, and the citation already holds a hash.
*   **K. The Python/npm record** (F2): the same as F, which moves F from "made up" to "how others store it".
*   **L. An `also` line** for a second address of the same source. This is the honest answer to #11, #14, #22 and to self-hosted ssh/https, which no spelling rule can decide.

## 4. Inside the address or beside it?

**Branch, for inside:** one string to copy; it cannot get lost; SPDX, pip, Nix and Terraform all do it.
**Branch, for beside:** the tools use three different marks for it (F1); names contain `/ # @ % &` (F5); it is optional; when a branch is merged away, one short line changes and the diff says exactly that; git takes it verbatim.
**Decision: beside, on the source** (not the citation), as a file on another branch is another text. It *is* part of the comparison: #2 and #4 are different sources. When it is absent, "default branch" is meant, and the tool leaves it out when the clone's `refs/remotes/origin/HEAD` names the same branch. Known gap: with that ref missing, one person writes `main` and another nothing: a false "different", the harmless kind.

**Part, for inside:** one tap lands on the spot; Media Fragments and `#page=` are standards that browsers follow.
**Part, for beside:** the source stands once and has many parts (settled point 1); fragments depend on the file type and disagree (F4); there is none for a heading in general, or for a cell in an `.xlsx` (RFC 7111 covers `text/csv` only); lines in git have no portable one.
**Decision: beside.** A tool can *generate* a deep link from address and part; the reverse is guesswork.

## 5. Requirements against the serious candidates

"A–" is A without `@branch`, branch beside. All rows but R2 assume the part is beside.

| | A / A– | C | D | E | **F** | G | H |
|---|---|---|---|---|---|---|---|
| R1 any source | git only, needs I | git only, needs I | git only, needs I | web hosts only | git; I for the rest | packages; host and port poorly | software only |
| R2 any part | no: fragment is taken | fragment free, but F4 | fragment is free | yes, per host | in the citation | no: taken | lines, bytes |
| R3 same = same | good; **false "same" if fragments are dropped** | good; breaks if `//` is collapsed | good if parameters are sorted | poor | **good, field by field** | good on github only | no: changes with content |
| R4 a person opens it | no | no | no | **best** | repository page; document with `link` | no | through an archive site, if archived |
| R5 agent, small program | yes; must escape | yes; must escape | yes; must escape | not for unknown hosts | **easiest; nothing to escape in path or branch** | needs the type rules | needs content hashing |
| R6 readable, one line | **one line**; `%C3%9C…` | **one line**; `%C3%9C…` | one long line | one line | 2–3 short lines, names as they are | one line, `%2F` | long hash |
| R7 safe | user part must go | same | same | session parameters | user part must go | **no place for a user** | origin may hold one |
| R8 lasting | string grammar is frozen | same | parameters can grow | host decides | **fields can be added** | type list grows | content never lies; address dies |
| R9 standards | **published (SPDX 2.3)**, scheme unregistered | a mix nobody reads | Nix only | host's own | plain registered URLs; field names ours, with precedent | ECMA standard, other purpose | ISO standard, other purpose |

## 6. Recommendation: the exact rules

**Fields of a source.** One per line, `name: value`, value runs to the end of the line. Exactly one of these sets:
1.  `path` alone: a file in this repository, from the repository root, with `/`.
2.  `repo` + `path` (+ `branch` if not the default).
3.  `url`.
4.  `none` + a few words on where the text came from.

Optional with any: `link` (a page to open; **never compared**), `also` (another address of the same source, may repeat; **compared**).

**`repo`.** From `git config --get remote.<name>.url`. `user@host:x/y` becomes `ssh://git@host/x/y`. Drop every user part except the literal `git` of ssh, and always the password. On hosts known to serve the same path both ways (start with github.com, gitlab.com, bitbucket.org, codeberg.org) write `https://host/x/y` without `.git`. Elsewhere keep the remote's own scheme and port: the web address of an ssh host is a guess. A host without a dot is a private alias (#25): stop and ask.
**`path`, `branch`.** Exactly as git has them, never percent-encoded, best in backticks so Markdown leaves `__init__` alone. Read names with `git ls-files -z`: without `-z`, git prints `"docs/\303\234berblick…` **[run]**. Refuse names with a line break or a backtick.
**`url`.** As copied, then: take the fragment off and turn it into the part (keep it if it starts with `/` or `!`: there it is the page itself); drop `utm_*` and the like; **refuse** a URL with a signature or token (`X-Amz-Signature`, `token`, …) and ask for the plain address. Never `file:`: RFC 8089 says it works "only if it is local", and it shows a person's name.

**Comparing.** Both sides are normalised at that moment, nothing is rewritten:
*   All URLs: scheme and host in lower case, default port off, `%XX` upper case, unreserved `%XX` decoded, dot segments out, empty path is `/` (RFC 3986, 6.2.2–6.2.3), non-ASCII letters in NFC as UTF-8 `%XX` (RFC 3987).
*   `repo`: also ignore the user part, a last `/` and `.git`; ignore letter case on github.com and bitbucket.org only (the Package URL types for both say "not case sensitive").
*   `path`, `branch`: exact, after NFC. Case counts.
*   A short list of hosts whose documents have an ID: Confluence Cloud, Google Docs, YouTube, Slack, `doi:` = `https://doi.org/` (case ignored).
*   **Not** merged: `http`/`https`, `www.`, last `/` of a web page, unknown parameters, ssh and https on unknown hosts. The tool may say "possibly the same"; a person confirms with `also`.

I wrote this as about 70 lines of standard-library Python and ran it on the cases: all 18 same/different checks and the refusal of the ssh alias came out as intended **[run]** (the refusal of signed links was not part of it). Known holes: `host:x` and `host:/x` are treated alike on plain ssh servers; the ID list needs upkeep.

**The part.** `whole` · `lines 10-20` (from 1, both ends in) · `heading Rate limits` (exact text; if it repeats, the path `API > Rate limits`) · `anchor section-3` (an HTML ID or any fragment, verbatim) · `page 7` (counted from the file's first page as 1, as in RFC 8118, not the printed number) · `time 00:12:40-00:13:05` · `region 0,0,50,50 %` (left, top, width, height, as `xywh=percent:`) · `cells Q1!B2:D9`. Write a plain hyphen; accept the en dash.

**Each case**

| # | Address | Part |
|---|---|---|
| 1 | `path: docs/limits.md` | `lines 10-20` |
| 2, 3 | `repo: https://github.com/acme/platform` · `path: docs/api.md` | `heading Rate limits` |
| 4 | the same + `branch: release/2` | same |
| 5 | `repo: ssh://git@git.corp.example:7999/finance/tools/billing.git` · `path: services/billing/README.md` · `branch: feature/JIRA-12_new#caps`; add `link` if the web page is known | – |
| 6 | `repo` as 2 · `path: docs/Überblick & Ziele (v2)/Größe #1.md` | – |
| 7 | with a clone: `repo` · `path` · `branch`, split by the branch list. Without: `url:` the pasted link, no fragment | `lines 10-20` |
| 8 | `url: https://github.com/acme/platform/wiki/On-Call` (a wiki is also the git repository `platform.wiki.git`; use the page, `also` for the other) | `heading Escalation` |
| 9 | `url: https://acme.atlassian.net/wiki/spaces/ENG/pages/123456789/On+Call+Guide`; compared up to the ID | – |
| 10 | `url: https://docs.google.com/document/d/1AbCdEf/edit` | `anchor heading=h.abc123` |
| 11 | `url: https://www.example.org/policies/retention/`; the `http` one goes in `also` | `anchor section-3` |
| 12 | `url: https://de.wikipedia.org/wiki/Größenordnung` (equal to its `%C3%B6` form) | `anchor Geschichte` |
| 13 | `url: https://www.example.org/reports/2026/annual.pdf` | `page 7` |
| 14 | `path: assets/annual.pdf`; `also:` the URL of 13 only if a person says so | `page 7` |
| 15 | `url: https://www.youtube.com/watch?v=dQw4w9WgXcQ`; both links compare equal | `time 00:01:35-00:02:10` |
| 16 | `url: s3://acme-research/interviews/2026-03-02%20Ana.mp3`; never the signed link | `time 00:12:40-00:13:05` |
| 17 | `url: https://cdn.example.org/img/plan.png?v=3` | `region 0,0,50,50 %` |
| 18 | `none: retro.txt, a file on a person's computer`; better, commit it and use `path` | `time 00:14:20` |
| 19 | `none: pasted into the chat by Kim` (a name in a public repository: ask) | `whole` |
| 20 | `url:` as copied (the two parameters open the thread); compared without them | `whole` |
| 21 | `url: https://doi.org/10.1000/xyz123` (Crossref: "always be displayed as a full URL link") | `heading 4.2 …` |
| 22 | `url: urn:ietf:rfc:3986` · `link:` or `also:` the rfc-editor page | `heading 3.5. Fragment` |
| 23 | `url: mid:CAF=abc+12@mail.example.org` (no angle brackets, RFC 2392) | `whole` |
| 24 | `url: kb://acme/team-a/doc/42?rev=9`, whole, as nobody but its owner knows what `rev` does | – |
| 25 | `repo: https://github.com/acme/finance` after asking what `work-github` is · `path: finance/Budget 2026.xlsx` | `cells Q1!B2:D9` |
| 26 | `url: ftp://ftp.example.org/pub/specs/v1.txt;type=a` (Chrome dropped FTP: add `link`) | `lines 5-9` |
| 27 | `repo: https://dev.azure.com/acme/Core%20Platform/_git/limits` (without `acme@`) · `path: docs/limits.md` | – |
| 28 | `repo: https://gist.github.com/kim/0a1b2c3d` · `path: notes.md` ("Every gist is a Git repository") | – |

**The strongest argument against this.** An address in three lines is not an address. It cannot be pasted into a chat, used as a key in a database, searched for in one go, or given to another tool as "the URI". Every program that wants one string will glue the fields together in its own way, and then the made-up format exists after all, several times over and unspecified. An agent can also change `path` and forget `branch`. And A, which is published and does have one string, was there to be used. *My answer:* partly true, so fix it now: **define one derived string, never stored in files**, and take the published one for it: `git+https://github.com/acme/platform@refs/heads/release/2#docs/api.md` (SPDX 2.3, percent-encoded). Fields to string is mechanical; string to fields too, if the encoding is kept.

**Runner-up: A–**, `git+https://github.com/acme/platform#docs/api.md` with the branch beside. I would choose it if (a) the address must live in single-string slots that this project does not control, such as a knowledge base's URI column, *and* (b) everything that handles it is known not to drop fragments. If (b) cannot be promised, C is the safer single string, at the price that no other tool reads it. If opening from a phone outranks everything, add `link` as a required line; still do not make E the identity.

## 7. What a later change would cost

**Free after release, no file touched** (provided release 1 already keeps and reports fields and parts it does not know, instead of failing):
*   a new URL scheme; a new optional field; a new kind of part; a new kind of address (`vcs: hg`);
*   a comparison rule that recognises more, or a new host in a list, because nothing normalised is stored. Entries already doubled stay double until merged;
*   the derived one-string form; deep links; when `link` is written.

**Cheap: a script, one line or so per source.** Turning F into A, C or D: no network, no lost information, citations and hashes untouched, because they point to the source's number and hash the content. The tool can read both forms for good. The real price is a pull request in every repository.

**Dear, needs a person or the network:** coming back from E (branch and path are mixed); splitting sources that a too generous rule merged (which text did each citation mean?). That is the practical reason to start strict and loosen later.

**Fixed for good; settle these before release:** what `path` is relative to; what a missing `branch` means; names unencoded in fields and encoded in URLs; lines from 1 with both ends in; how pages are counted; how a heading is matched and where its section ends; which bytes are hashed. The last three silently change every hash. Also put a format version in the file.

## 8. Not verified

*   How GitHub's and GitLab's live sites render these strings, whether `github.com/o/r//docs/x.md` opens, and `/blob/HEAD/…`: the pages and the rendering service could not be reached. F7 rests on the specification and library source.
*   GitLab's rule on letter case in project paths, so case is kept there. That github.com and bitbucket.org ignore case comes from the Package URL project; for github.com, `git ls-remote …/PyPA/PIP.git` also answered like `pypa/pip` **[run]**.
*   RFCs, W3C Media Fragments, IANA, Atlassian, Slack, Google, AWS and Crossref were read through a page reader that returns short quotes, not full text. The DOI handbook was read through a library mirror. SharePoint and Notion links were not studied; they fall under "URL as it stands".
*   Atlassian's text on IDs surviving renames is about Data Center; I apply it to Cloud, whose URL also holds the ID. That a Confluence URL opens without its title was not tested, so the title is stored.
*   Other tools' behaviour was read from their code and docs, not by running them, apart from pip's and go-getter's splitting rules, which I re-created.
*   git's newer "reftable" storage was not available here for the `feature`/`feature/limits` test.

## 9. Sources

RFCs, all at https://www.rfc-editor.org/rfc/ : rfc3986, rfc3987, rfc5147, rfc7111, rfc7595, rfc7763, rfc8089, rfc8118, rfc8141, rfc8820, rfc2392 (`.html`)
IANA schemes https://www.iana.org/assignments/uri-schemes/uri-schemes-1.csv
SPDX 2.3 §7.7 https://github.com/spdx/spdx-spec/blob/support/2.3/chapters/package-information.md · SPDX 3 https://github.com/spdx/spdx-3-model/blob/main/model/Software/Properties/downloadLocation.md
in-toto https://github.com/in-toto/attestation/blob/main/spec/v1/resource_descriptor.md
pip https://github.com/pypa/pip/blob/main/docs/html/topics/vcs-support.md, code `src/pip/_internal/vcs/versioncontrol.py` · Python direct URL https://github.com/pypa/packaging.python.org/blob/main/source/specifications/direct-url-data-structure.rst
npm https://github.com/npm/cli/blob/latest/docs/lib/content/configuring-npm/package-json.md, https://github.com/npm/npm-package-arg/blob/main/lib/npa.js
Terraform https://github.com/hashicorp/web-unified-docs/blob/main/content/terraform/v1.11.x/docs/language/modules/sources.mdx · go-getter https://github.com/hashicorp/go-getter (README, `source.go`, `get.go`) · Kustomize https://github.com/kubernetes-sigs/kustomize/blob/master/examples/remoteBuild.md, `api/internal/git/repospec.go`
Nix https://github.com/NixOS/nix/blob/master/src/nix/flake.md · Docker https://github.com/docker/docs/blob/main/content/manuals/build/concepts/context.md
Package URL https://github.com/package-url/purl-spec (docs/specification/standard, types) · SWHID https://github.com/swhid/specification (Chapters 5, 6)
git https://github.com/git/git/tree/master/Documentation (`urls`, `git-check-ref-format`, `git-remote`, `config/url`)
W3C https://www.w3.org/TR/media-frags/ · Web Annotation https://github.com/w3c/web-annotation (the W3C Recommendation of 23 February 2017, https://www.w3.org/TR/annotation-model/) · text fragments https://github.com/WICG/scroll-to-text-fragment
GitHub https://github.com/github/docs (permanent links, wikis, gists, renaming, transferring, autolinks) · GFM https://github.com/github/cmark-gfm/blob/master/test/spec.txt · sanitiser https://github.com/gjtorikian/html-pipeline, https://github.com/gjtorikian/selma · GitLab https://github.com/gitlabhq/gitlabhq/tree/master/doc/user (repository, markdown)
Confluence https://support.atlassian.com/confluence/kb/the-differences-between-various-url-formats-for-a-confluence-page/ · Google https://developers.google.com/workspace/docs/api/concepts/document · Slack https://docs.slack.dev/reference/methods/chat.getPermalink · Crossref https://crossref.org/display-guidelines · AWS https://docs.aws.amazon.com/prescriptive-guidance/latest/presigned-url-best-practices/overview.html
