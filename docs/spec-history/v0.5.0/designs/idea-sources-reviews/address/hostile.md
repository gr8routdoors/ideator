# Hostile review: how a source is addressed

Marks: **[run]** I ran it (Python 3.11 and 3.13, git 2.43, pip 24, the npm and nix already installed). **[doc]** I read the page listed at the end. **[known]** from general knowledge, not checked today. "False same" = two sources, one address (R3 calls it worse). "False different" = one source, two addresses.

## The short version

*   No candidate meets R3 as written. The weak point is not the punctuation. It is turning a git remote into a name for the repository, and it is the same for A to D, F, ONE and TWO.
*   ONE and TWO share four false sames that ordinary use will hit: `pasted by NAME`, fragments, file paths on throwaway machines, and what is dropped from an SSH remote. Fix these before release, whichever wins.
*   **F, in the shape of Rule TWO, survives best**, if its path is escaped and its repository URL is defined by a rule instead of "where a person opens it".
*   The costly mistake is **throwing information away when writing**. The spelling can be rewritten; a dropped port, tag, fragment or parameter cannot be brought back.

## 1. What a small program sees **[run]**

`urllib.parse.urlsplit`, shortened:

| Written | scheme | host | path | query | fragment |
|---|---|---|---|---|---|
| A `git+https://host/owner/repo.git@release/2#docs/limits.md` | git+https | host | `/owner/repo.git@release/2` | | `docs/limits.md` |
| A, branch `feature/JIRA-12_new#caps`, raw | git+https | host | `…@feature/JIRA-12_new` | | `caps#docs/limits.md` |
| B `git::https://host/owner/repo.git//docs/limits.md?ref=release/2` | **git** | **empty** | `:https://host/owner/…` | `ref=release/2` | |
| C, ONE `git+https://host/owner/repo//docs/limits.md` | git+https | host | `/owner/repo//docs/limits.md` | | |
| D, branch `…new#caps`, raw | git+https | host | `/owner/repo` | `ref=feature/JIRA-12_new` | `caps&dir=docs` |
| E `https://github.com/owner/repo/blob/release/2/docs/limits.md#L10-L20` | https | github.com | `/owner/repo/blob/release/2/docs/limits.md` | | `L10-L20` |
| F, TWO, the whole line | https | host | `/owner/repo · path docs/limits.md · branch release/2` | | |
| G `pkg:github/owner/repo@release%2F2#docs/limits.md` | pkg | empty | `github/owner/repo@release%2F2` | | `docs/limits.md` |
| H `swh:1:cnt:…;origin=https://…` | swh | empty | everything | | |
| `s3://acme-research/interviews/take #1.mp3` | s3 | acme-research | `/interviews/take ` | | `1.mp3` |
| `git+https://ssh.dev.azure.com:v3/acme/…` | git+https | `ssh.dev.azure.com:v3` | | | `.port` raises ValueError |
| `C:\Users\Kim Lee\…` | **c** | empty | | | |
| a file named `adr:0042.md` | **adr** | empty | `0042.md` | | |

`parse_qs("ref=feature/c++&d")` gives `feature/c  `: every `+` in a branch or path becomes a space (B, D).
Git accepts these as branch names: `feature/JIRA-12_new#caps`, `kim@acme/fix`, `a%2Fb`, `c++&d=e`, `a;b`, `a"b`, `a<!--b`, `x·y`, `ü`. It refuses `x · y`, `a?b`, `a//b`. So ` · ` is safe in front of a branch, but **not in front of a path**.

## 2. Failures that every git candidate shares

I applied the letter of Rule ONE to real shapes of remotes **[run]**. TWO, A, B, C, D and F build the repository's name from the same remote and get the same results.

**False same (fatal)**

| Remotes | Result | Who is hurt |
|---|---|---|
| `kim@dev.corp.example:notes.git` and `ana@dev.corp.example:notes.git` | both `dev.corp.example/notes` | Two people's own repositories. git asks the server for `notes.git`, relative to the home folder **[run]**; dropping the user name merges them. |
| `git@h:srv/notes.git` and `ssh://git@h/srv/notes.git` | same | One is relative, one absolute (`notes.git` against `/notes.git`) **[run]**. |
| `ssh://git@corp.example:7999/fin/tools.git` and the same on `:2222` | same | Two git services on one host. "A port left out for SSH" merges them. |
| `git@work:acme/finance.git` on two laptops, `work` being GitHub on one and GitLab on the other | same | Source 25's kind. The alias means something on one machine only. |

**False different (costly)**

| One repository, several remotes | Addresses |
|---|---|
| GitHub: `git@github.com:acme/platform`, `https://github.com/Acme/platform`, `ssh://git@ssh.github.com:443/…` | 3. Sources 2 and 3 already fail under both rules, because only HOST is put in lower case. |
| Azure: `dev.azure.com/acme/Core%20Platform/_git/limits`, `ssh.dev.azure.com:v3/acme/Core%20Platform/limits`, `acme.visualstudio.com/…` | 3; the SSH `v3` and old host forms are current **[doc]** |
| Bitbucket Server: `https://h/scm/fin/tools.git` and `ssh://git@h:7999/fin/tools.git` | 2. HTTP clones always carry `/scm/` **[doc]**. With a path prefix (`/bitbucket/scm/…`) also 2. Atlassian's regional mirrors have their own host and path (`…-au.example.com:7999/upstream/PROJ/repo.git`) **[doc]** |
| Gerrit: `/a/plugins/x` and `:29418/plugins/x` | 2 |
| HTTPS on port 8443, SSH on 7999 | 2 |
| CodeCommit, HTTPS and SSH | 1, fine. The helper form `codecommit::region://profile@repo` **[known]** has no host at all |

**The remote itself lies.** With an `insteadOf` setting, `git config remote.origin.url` gives `gh:acme/platform`, while `git remote get-url` gives the real address. With a company mirror set the same way it is the other way round: `get-url` gives the mirror **[run]**. Neither command is always right. Cloud sandboxes and CI often clone through a local proxy, so a remote like `http://127.0.0.1:41729/git/acme/platform` is likely, and agents write most addresses. Neither rule says what to do.

**Which remote?** A contributor's `origin` is `kim/platform`, a colleague's is `acme/platform`. Same file, two addresses, and no rule says which.

**"No branch means the default branch" cannot be checked offline.**
*   `refs/remotes/origin/HEAD` was missing after `git init` + `remote add` + `fetch`, after `clone --single-branch -b release/2`, and after `clone --depth 1 -b release/2` **[run]**. git 2.48 and later fill it in on fetch **[doc]**. When the default was changed on the server, a clone kept the old value after `fetch` **[run]**.
*   So one writer leaves the branch out and another writes `branch main` for the same file.
*   Worse, on a detached HEAD (CI, every submodule) git answers `HEAD` **[run]**. A writer that then leaves the branch out has said "default branch", which may be untrue.
*   When the default branch changes, every address without a branch silently means other text. The hash notices a change but not why.

**A tag has no spelling.** "The docs of v2.0" is an everyday source. An agent will write `branch v2.0`, which is false.

**Submodules.** `git ls-files` in the outer repository lists `vendor/lib` and nothing below it **[run]**. `vendor/lib/docs/l.md` "in the same repository" is a path git does not know. It belongs to the submodule's repository.

**Renames.** GitHub redirects the old name, until someone creates a repository with it; then the redirect stops **[doc]**. An old address then points to a stranger's repository.

**The same letters twice.** `Größe #1.md` was stored composed and decomposed as two files in one repository **[run]**. They look alike and compare different. An agent will usually type the composed one. Also, `git ls-files` prints `"docs/Gr\303\266…"` unless `-z` is used, and an agent will paste that.

**Moved knowledge files.** `docs/limits.md` means another file as soon as the knowledge file is copied into another repository, or two repositories are compared in one index. And a person who writes the full address of the file's own repository gets a second address for it.

## 3. Failures of the rules outside git (ONE and TWO word for word; I has most of them)

**Fatal: false same**

1.  **`pasted by Kim`, twice.** Two different pastes, one address. So are all `unknown`s. This happens in week one.
2.  **"A fragment goes, because it names the part"** is untrue for sites that route by fragment. `https://docs.example/#/billing/limits` and `…/#/security/keys` both become `https://docs.example/` **[run]**. Hash routers write pages exactly so (`#/docs`) **[doc]**; so do Element/Matrix links and Gmail's `#inbox/…` **[known]**.
3.  **The same rule cuts S3 names.** `take #1.mp3` and `take #2.mp3` both become `s3://acme/interviews/take ` **[run]**. AWS advises against `#` in keys but allows it **[doc]**, and keys are written raw, so `%20` and a space are different keys.
4.  **"User names always go"** is wrong for Azure Data Lake: `abfss://raw@acme.dfs.core.windows.net/x.csv` and `abfss://curated@…` both become `abfss://acme.dfs…/x.csv` **[run]**. The part before `@` is the container **[doc]**. An eager agent will also cut `mid:CAF=abc+12@mail…` and `tag:kim@…`.
5.  **`file:///tmp/notes.txt`** or `/home/user/retro.txt` in two sandboxes: same address, different files.

**Costly**

6.  **"Parameters go when the page is the same without them."** Nobody can decide that without the network, and R3 forbids the network. Two agents will differ. Judged wrong on `?v=`, `?id=`, `?page=2` or `viewpage.action?pageId=…`, it is a false same. Google Docs tabs have links of their own **[doc]**, carried in `?tab=` **[known]**: drop that and two texts merge.
7.  **Secrets that are not parameters.** The rule removes signatures but cannot see a secret in the path (chat webhooks, "anyone with the link" shares). Removing Dropbox's `rlkey` breaks the link **[known]**; keeping it publishes access. The rules do not choose.
8.  **`file://` publishes the person's name** (`/C:/Users/Kim%20Lee/…`), while "user names always go".
9.  **Always two addresses** **[run]**: `Größenordnung` and `Gr%C3%B6%C3%9Fenordnung` (browsers copy both); source 11's `https://www…/` and `http://…`; `youtu.be/ID` and `watch?v=ID`; a DOI and its landing page; an RFC's URN and its page; `s3://` and the presigned link with its signature cut; a Confluence page after its title, and so its link, changes.
10. **Pasted web links to git files** (source 7) match "anything else with a URI" and stay web links. The same file read from a clone gets a git address. Both rules miss the most common way a person will hand over a file. The same goes for wikis (`…/wiki/On-Call` against `On-Call.md` in `platform.wiki.git`) and gists (`gist.github.com/kim/ID` against `gist.github.com/ID.git`).
11. **A login page or redirect** is what the agent may really have read. The address looks right and the hash is of the login page. No address form helps; the reader must check what it got.

**Nuisance**

12. Same-repository paths can look like something else: files named `unknown`, `pasted by Kim` and `adr:0042.md` are all legal **[run]**. RFC 3986 and git both solve this with `./adr:0042.md` **[doc]**.
13. International host names: Python's own `idna` codec turns `faß.de` into `fass.de` **[run]**, which today is a different domain. Do not convert host names with it.
14. Parts: "page 7" may be the printed or the counted page (PDF's `#page=` counts from 1 **[doc]**). Two headings "Rate limits" are one part. No rule covers a time range in audio. `10–20` and `10-20` will both be typed.

## 4. Findings per candidate

**A. pip, SPDX.**
*   *Fatal:* branch and path do not come apart without encoding, and SPDX 2.2 is silent on encoding **[doc]**. pip read `…repo.git@kim@acme/fix` as repository `repo.git@kim`, branch `acme/fix`, and `@fix#1#docs/x.md` as branch `fix` **[run]**: wrong, with no error.
*   *Costly:* the branch is inside the identity. The fragment is used up by the path.
*   *Nuisance:* `git+https` is not a registered scheme; `git` is **[doc]**. No click. It is the one form with a published meaning for "a file in a repository".

**B. Terraform.**
*   *Costly:* no ordinary URL parser finds the host (see the table). `+`, `&` and `#` in a branch break the query. The branch is inside the identity.
*   *Nuisance:* it is one tool's own syntax, and `//` there means a folder.

**C and Rule ONE.**
*   *Costly:* **it looks like an address other tools know, and they read it wrongly without an error** **[run]**. pip takes `https://host/owner/repo//docs/limits.md` as the repository, and for `//docs/@types/limits.md` it finds "branch `types/limits.md`". nix takes the path into the repository URL. npm, for github.com, drops the path and offers the whole repository. git itself says `'remote-git+https' is not a git command`. The published spelling for the same file is SPDX's, with `#`. Under R9 this is the worst spot: made up, but not visibly so.
*   *Costly:* where to split is not stated. `git+https://h//srv/git/x//docs/a.md` split at the first `//` gives an empty repository, at the last `//` the right one **[run]**. A remote with a trailing slash gives `///`. git paths never hold `//`, so "last" is right, but two programs will choose differently.
*   *Costly:* two encodings side by side: `docs/a b.md` in the same repository, `docs/a%20b.md` elsewhere. A file really named `a%20b.md` must become `a%2520b.md`; an agent that pastes from a web page writes `a%20b.md` and names another existing file.
*   *Nuisance:* "characters that are not printable" depends on the version of Python: U+2FFC is unprintable in 3.11 and printable in 3.13 **[run]**. REPOSITORY has no encoding rule, so `git@h:Core Platform/x` puts a raw space into the string.
*   *Nuisance:* pandoc's GitHub-style renderer made a link of only the `https://h.example/o/r//docs/a.md` inside it **[run]**, an address that is not the document.
*   Its main advantage, one string, ends when there is a branch: ` · branch NAME` stands outside.

**D. Nix.**
*   *Fatal:* a raw `#` or `&` in a branch or path cuts it. nix itself refuses, a plain parser does not **[run]**. `parse_qs` turns `C++` into `C  `.
*   *Costly:* `dir` is a folder holding a flake, so using it for a file changes a known meaning.

**E. The host's web page.**
*   *Fatal for R3 and R5:* it cannot be worked out from a clone of a self-hosted server without knowing the server's software (`/blob/`, `/-/blob/`, `/src/`, `/browse?at=`, `?path=&version=GB…` **[known]**).
*   *Fatal:* `/blob/feature/limits/docs/x.md` is branch `feature` + `limits/docs/x.md`, or `feature/limits` + `docs/x.md`. One address, two sources, and nothing in it decides.
*   *Costly:* it always names a branch, so it dies when the branch does. By far the best for R4, and the only one people already have in hand.

**F and Rule TWO.**
*   *Costly, fatal if left:* **the path is raw and the separator can be in it.** `docs/x · branch main.md` is a legal file name; split on ` · ` it reads as path `docs/x`, branch `main.md` **[run]**. A file name may hold a line break: `docs/nl⏎- claim.md` **[run]** adds a line of its own to the knowledge file, and anyone who can name a file in a cited repository can do that. A trailing space disappears.
*   *Costly:* "the address at which a person opens the repository in a browser" cannot be worked out from a remote. Bitbucket Server opens at `/projects/FIN/repos/tools/browse` and clones at `/scm/fin/tools`; Gerrit and CodeCommit differ too **[known]**. An agent with a browser and the checking program will write different things. For an SSH-only server the `https://` is untrue.
*   *Nuisance:* outside code marks, `src/__init__.py` shows as src/**init**.py **[run]**. This hits ONE's same-repository paths as well.
*   *Nuisance:* it is not one string to paste or grep, and the link opens the repository, not the file. But the link does something, and nothing in it claims to be another tool's syntax.

**G. Package URL.**
*   *Fatal for R1:* the subpath is relative to the root of a *package* **[doc]**, and types exist per known host. A self-hosted GitLab has no type; you would put the real URL into a qualifier, which is candidate A again with more encoding.
*   *Nuisance:* the best thought-out encoding of the lot; copy that part.

**H. Software Heritage.**
*   *Fatal for R3:* the identifier **is** the SHA-1 of the bytes **[doc]**. Fix a typo in the document and it is another source; two identical `LICENSE` files are one. It answers the question the citation's hash already answers.
*   *Costly:* an agent cannot write one without computing it, a person cannot read it, and private files are not in the archive.

**I. The URL as it stands.** Right as a base. As it stands it leaks (source 16's signature) and gives sources 9, 10, 11 and 15 a new address with every copy. It needs section 3's repairs.

**The part, inside the URL's fragment:** a second meaning for something hash-routed sites already use, and most forms suit one media type. **As W3C selectors:** exact, but not on one readable line. **In plain words in the citation:** survives best; it needs a fixed list of spellings.

## 5. What survives best, and the smallest repairs

**Order: F/TWO, C/ONE, then A, B, D, E, then G, H.** (I is not a rival; every one of them needs it for non-git sources.)

What decided F over C: both name the repository equally badly, so that cancels out. F's own faults are local and can be repaired by a line in the rule. C's own fault, that pip, npm and nix accept the string and read it as something else, cannot be repaired without changing the string. F also takes a tag or any later field without new syntax. If the owner values one unbroken string above all, ONE with "split at the last `//`" is a defensible second.

Repairs, most valuable first:

1.  **Separate what is written from what is compared.** Write the address with nothing lost. Compute the comparison key in code and never store it. A better comparison later then touches no file.
2.  **Repository URL: define it by a rule.** `https://HOST/PATH`, for a short built-in list of hosts whose forms are known (github.com, gitlab.com, bitbucket.org, dev.azure.com with its SSH and old forms; owner and repository compared without regard to case where the host does so). **For any other host, keep the remote as it is**, `ssh://` and port included, minus passwords. A relative scp path stays marked as relative, with its user.
3.  **One small file per repository that lists "these are the same"**: `ssh://git@git.corp.example:7999/ = https://git.corp.example/`. It covers self-hosted SSH, prefixes, mirrors, forks, `insteadOf`, renames and moves. It is reviewed, needs no network, and is the only thing here that does. It can come later *if* repairs 1 and 2 are in from the start.
4.  **Refuse, do not guess:** a host without a dot, `localhost`, a private IP address, a detached HEAD without a known branch. Say so and ask.
5.  **Escape the path**: percent-encode `%`, control characters, a leading or trailing space, and `·`. Name that list; do not say "not printable". Nothing else, so ordinary names, spaces and umlauts stay readable. (The `%2520` trap of ONE stays for names that hold a `%`; that is the price of any escape. The program should check that the path exists in the clone.) Use the same rule for same-repository paths, and put `./` in front when the first segment holds a `:` or the path could be read as a keyword. Compare in composed form (NFC) and report two files that then collide.
6.  **`branch NAME` or `tag NAME`**, and write the branch whenever the program cannot *prove* it is the default. Compare repository and path first, branch second: "same document, other branch" is an answer of its own.
7.  **Fragments:** drop one only from `http(s)`, only when the citation holds the part, and never when it contains `/` or starts with `!` (cut `:~:…` first). For `s3:` and its like, encode the key as a path.
8.  **User names:** drop them only from `http(s)`. For `ssh:` keep them unless the host is on the known list. Leave them in every other scheme. A password in any scheme is an error.
9.  **Parameters: keep by default.** Remove only a fixed, shipped list (`utm_*`, `fbclid`, `gclid`, `si` on YouTube, …). Refuse on a list of signature names (`X-Amz-Signature`, `sig`, `token`, …). No judgement by the writer. This gives more false differents, which R3 prefers.
10. **`pasted by`, `unknown` and `file:` never compare as the same** by address; equal content hashes of the whole text may say so. Leave the home folder out of `file:`, or write only the file's name.
11. **Pasted web links of the known hosts:** turn them into fields when the local clone knows the branch. Otherwise keep the link as it is and do not guess (source 7).
12. **An optional `also ADDRESS` field**: a DOI beside its page, a web page beside the git address. It serves R4 and source 22, and gives comparison a second chance.

## 6. What is truly costly to change

**Truly costly**

*   **Information not written.** No program can restore a dropped port, SSH user, fragment, parameter or remote, or tell `branch v2.0` from a tag.
*   **The meaning of silence.** "No branch = default branch" is in every file where nothing stands. Changing it later changes what old files say without changing a letter.
*   **A form that is wrong but valid.** Files with a false same cannot be told from good ones, so they cannot be repaired by search.
*   **The reader, for good.** I rewrote the addresses in a test repository, then merged older branches **[run]**. A branch that had added a source to the same file gave a conflict. A branch with a new file merged cleanly and **brought the old form back**. With forks, clones and quotes in chats, the old form never dies: every form ever released must be read for ever, and a release must not fail on it.

**Only looks costly**

*   `git+https://…//path` against URL and fields: with host, repository, path, branch all there, one turns into the other by program. So choose the punctuation by R4 to R6, not out of fear.
*   The separator, the order of fields, which characters are encoded, as long as the escape character is itself escaped from day one.
*   How addresses are compared, the list of parameters, known hosts and equal repositories: all code or one settings file.
*   New schemes: a URI under an unknown scheme already goes in unchanged, if nothing strips parts from it (repairs 7 to 9).
*   Hashes and citations: they point to the source's number, so rewriting an address breaks none of them.

Cheap insurance before release: a format version in the file; a reader that keeps an unknown field and an unknown form instead of failing; and the 28 sources as a test, each written twice (two people, two remotes).

## 7. Sources and gaps

Read: SPDX 2.2 (spdx.dev PDF, download location); go-getter v2 (pkg.go.dev); ECMA-427, Package-URL; SWHID 1.1 §5 and 1.2 §6 (swhid.org); RFC 3986 §3.1, 4.2, 6.1 ("minimize false negatives while strictly avoiding false positives"); RFC 8118; RFC 2392; IANA URI schemes; git `urls.adoc` and 2.48 release notes; Microsoft Learn, ABFS URI and Azure DevOps SSH keys; Atlassian, "Clone a repository" 7.19 and a support answer on `/scm/`; AWS, S3 object keys; GitHub Docs, "Renaming a repository"; Solid Router, HashRouter; Google Docs help, tabs.

Not verified: everything marked **[known]**; how GitHub itself renders these lines (its renderer was not reachable, I used pandoc's GitHub mode); whether `github.com/o/r//docs/x.md` or `…/o/r.wiki` opens in a browser; the real remote in the owner's own cloud sessions (the local-proxy remote is a likely shape, not one I saw); Gerrit and CodeCommit forms against live servers. IANA's page was cut before `s3`, `pkg`, `swh`, so their status is open. The `aws` tool's handling of `#` and `%20` was not run.
