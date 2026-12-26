# Hostile review: STRING or FIELDS

The code was throwaway, standard library only, and is not kept here. `table.py` prints the result table, `break.py -v` the forgotten rules, `convert.py` the conversions, `cost.py` the costs, `later.py` what can still be learned later.
[run] = came out of that code or a request made today. [judgement] = my opinion.

## Verdict

**FIELDS, with two repairs, and a link that the program makes.** [judgement]

    https://github.com/acme/platform · [`docs/api.md`](https://github.com/acme/platform/blob/release%2F2/docs/api.md) · branch `release/2`
    https://github.com/acme/platform · [`docs/api.md`](https://github.com/acme/platform/blob/HEAD/docs/api.md) · default branch

1.  The branch is always said: `branch …` or `default branch`. Leaving it out is refused.
2.  A `%2F` or `%20` in a path or branch is questioned, because it was probably copied from a link.
3.  The path may be a Markdown link. The program makes it and refuses one that disagrees with the parts. The parts are the truth. The link can be added or removed in every file later, without loss (56 of 56 both ways where the host's form is known, [run]), so it need not be decided now.

When both are written correctly on a host whose web form is known, the two options hold the same facts and do equally well. [run] The difference is in what happens when somebody makes a mistake, and on hosts that are not known.

## Result table

54 rows: 25 sources with an address and two without one, then hard cases (H). Sources 1, 14 and 19 are settled in context.md and left out; 2 and 3 share a row. Clones are real local ones, with the remote, upstream branch and `origin/HEAD` set. [run]

*   **texts**: distinct texts out of all the ways people met the source.
*   **same()**: over all pairs that should be the same. "ask" = it answers "cannot tell without the network".
*   **asked**: what the program had to have answered. *ends?* = where the branch ends (`git ls-remote <repo> 'refs/heads/*'`), and with it which is the default.

| Case | STRING: round trip | texts | same() | asked | FIELDS: round trip | texts | same() | asked | FIELDS+ differs |
|---|---|---|---|---|---|---|---|---|---|
| 02+03 GitHub, default branch, two clones | yes | 1 of 5 | yes | ends? | yes | 1 of 5 | yes | ends? |  |
| 04 GitHub, release/2 | yes | 1 of 5 | yes | ends? | yes | 1 of 5 | yes | ends? |  |
| 05 nested groups, unknown SSH server | yes | 1 of 2 | yes | – | yes | 1 of 2 | yes | – |  |
| 06 spaces, &, #, umlauts | yes | 1 of 3 | yes | ends? | yes | 1 of 3 | yes | ends? |  |
| 07 pasted link, plain slash in branch | yes | 1 of 4 | yes | ends? | yes | 1 of 4 | yes | ends? |  |
| 08 GitHub wiki page | yes | 1 of 1 | – | – | yes | 1 of 1 | – | – |  |
| 09 Confluence | yes | 1 of 1 | – | – | yes | 1 of 1 | – | – |  |
| 10 Google Doc | yes | 1 of 1 | – | – | yes | 1 of 1 | – | – |  |
| 11 web page | yes | 2 of 2 | ask | – | yes | 2 of 2 | ask | – |  |
| 12 Wikipedia | text only | 2 of 2 | yes | – | text only | 2 of 2 | yes | – |  |
| 13 PDF on the web | yes | 1 of 1 | – | – | yes | 1 of 1 | – | – |  |
| 15 YouTube | yes | 1 of 2 | yes | – | yes | 1 of 2 | yes | – |  |
| 16 S3 object | yes | 1 of 1 | – | public address? | yes | 1 of 1 | – | public address? |  |
| 17 image, version in query | yes | 1 of 1 | – | – | yes | 1 of 1 | – | – |  |
| 18 file on a desktop | no address | – | – | published where? | no address | – | – | published where? |  |
| 20 Slack | yes | 1 of 1 | – | – | yes | 1 of 1 | – | – |  |
| 21 DOI | yes | 1 of 1 | – | – | yes | 1 of 1 | – | – |  |
| 22 RFC by URN and by page | yes | 2 of 2 | **false different** | – | yes | 2 of 2 | **false different** | – |  |
| 23 e-mail | yes | 1 of 1 | – | – | yes | 1 of 1 | – | – |  |
| 24 knowledge base | yes | 1 of 1 | – | – | yes | 1 of 1 | – | – |  |
| 26 FTP | yes | 1 of 1 | – | – | yes | 1 of 1 | – | – |  |
| H wiki page with /blob/ in its URL | yes | 1 of 1 | – | – | yes | 1 of 1 | – | file or page? |  |
| 25 SSH host alias | no address | – | – | real host? | no address | – | – | real host? |  |
| 27 Azure DevOps, default | yes | 1 of 3 | yes | default? | yes | 1 of 3 | yes | default? |  |
| 28 gist, one file of it | yes | 1 of 1 | – | – | yes | 1 of 1 | – | which file? |  |
| H branch feature/a#b | yes | 1 of 3 | yes | ends? | yes | 1 of 3 | yes | ends? |  |
| H branch a@b | yes | 1 of 3 | yes | ends? | yes | 1 of 3 | yes | ends? |  |
| H branch x%2Fy (literal) | yes | 1 of 3 | yes | ends? | yes | 1 of 3 | yes | ends? | no address; –; –; ends?, REFUSED |
| H branch x/y | yes | 1 of 3 | yes | ends? | yes | 1 of 3 | yes | ends? |  |
| H branch called HEAD | no address | – | – | REFUSED | yes | 1 of 1 | – | – |  |
| H branch called blob | yes | 1 of 3 | yes | ends? | yes | 1 of 3 | yes | ends? |  |
| H path with % | yes | 1 of 3 | yes | ends? | yes | 1 of 3 | yes | ends? |  |
| H path holding %20 literally | yes | 1 of 3 | yes | ends? | yes | 1 of 3 | yes | ends? | no address; –; –; ends?, REFUSED |
| H path holding a space there | yes | 1 of 3 | yes | ends? | yes | 1 of 3 | yes | ends? |  |
| H path with ü composed | yes | 1 of 3 | yes | ends? | yes | 1 of 3 | yes | ends? |  |
| H path docs/@types/a.md | yes | 1 of 3 | yes | ends? | yes | 1 of 3 | yes | ends? |  |
| H file at the root | yes | 1 of 3 | yes | default? | yes | 1 of 3 | yes | default? |  |
| H file at the root, release/2 | yes | 1 of 3 | yes | ends? | yes | 1 of 3 | yes | ends? |  |
| H folder called blob | yes | 1 of 3 | yes | ends? | yes | 1 of 3 | yes | ends? |  |
| H self-hosted GitLab, link and SSH clone | yes | 2 of 2 | yes | ends? | yes | 2 of 2 | yes | ends? |  |
| H GitHub Enterprise, link and SSH clone | yes | 2 of 2 | ask | – | yes | 2 of 2 | yes | file or page? |  |
| H GitHub Enterprise, default branch | yes | 2 of 2 | ask | – | yes | 2 of 2 | yes | file or page? |  |
| H known host: SSH clone and link | yes | 1 of 2 | yes | ends? | yes | 1 of 2 | yes | ends? |  |
| H Bitbucket Cloud | yes | 1 of 2 | yes | ends? | yes | 1 of 2 | yes | ends? |  |
| H Codeberg, default branch | yes | 1 of 2 | yes | ends? | yes | 1 of 2 | yes | ends? |  |
| H Azure, & and + in path, branch a+b | yes | 1 of 2 | yes | default? | yes | 1 of 2 | yes | default? |  |
| H cloned GitHub wiki | yes | 1 of 1 | – | – | yes | 1 of 1 | – | – |  |
| H default branch renamed, stale clone | yes | 2 of 2 | ask | – | yes | 2 of 2 | ask | – |  |
| H link to a branch now deleted | yes | 1 of 1 | – | ends?, which branch? | yes | 1 of 1 | – | ends?, which branch? |  |
| H two servers on one host | yes | 1 of 1 | – | – | yes | 1 of 1 | – | – |  |
| H backtick in names | yes | 1 of 1 | – | – | yes | 1 of 1 | – | – |  |
| H link to a commit | no address | – | – | which branch? | no address | – | – | which branch? |  |
| H clone without origin/HEAD | yes | 1 of 1 | – | default? | yes | 1 of 1 | – | default? |  |
| H path with ü decomposed (same page) | yes | 1 of 1 | – | – | yes | 1 of 1 | – | – |  |

"text only" for Wikipedia: `ö` and `%C3%B6` are seen as the same, but two texts stay in use. That fault, and the RFC under two names, belong to the shared code, not to an option.

**Summary** [run]

| | STRING | FIELDS | CHECKED | FIELDS+ |
|---|---|---|---|---|
| One text for all, of cases met in two or more ways | 24 of 31 | 24 of 31 | 24 of 31 | 22 of 29 |
| Pairs: same / ask / false different | 79 / 4 / 1 | 81 / 2 / 1 | 81 / 2 / 1 | 75 / 2 / 1 |
| False same, over all pairs of different cases (about 1,600) | 0 | 0 | 0 | 0 |
| Cases with a question | 30 | 33 | 33 | 33 |
| Cannot be written | branch `HEAD` | none | branch `HEAD` | a literal `%20` or `%2F` in a name (2 cases) |

*   The three extra questions of FIELDS are the gist's file, "file or page?" for the wiki page with `/blob/`, and the same for GitHub Enterprise (two cases; STRING asks nothing there and pays later).
*   CHECKED is my repair of STRING: the page's URL, with ``· branch `x` `` beside it whenever it is not the default. FIELDS+ is FIELDS with repairs 1 and 2.
*   FIELDS+ should warn and take a yes for a literal `%20`, not refuse as my code does. [judgement]

## What each costs

| | STRING | FIELDS | CHECKED | FIELDS+ |
|---|---|---|---|---|
| Own lines of code | 58 | 52 | 66 on top of STRING | 29 on top of FIELDS |
| parse | 26 | 13, and 5 to know a file link | 28 | 11 more |
| write | 6 | 4, and 5 for the backticks | 2 | 2 |
| from_clone | 2 | 2 | 2 | 2 |
| from_link | 8, and 2 | 8 | 9 | 2 |
| same | 2 | 2 | 2 | 2 |
| one_uri and back | 4 | 5 | 11 | 5 |
| Table of web forms (`web_link`, 17) | in the **file format** | only to show a link | in the file format | only to show a link |
| SPDX form (`spdx.py`, 20) | in the file format | only for the engine | in the file format | only for the engine |
| Characters, all 25: median, longest | 48, 113 | 47.5, 120 | 48, 149 | 48.5, 120 (with link 193) |
| Characters, the 9 git files: median, longest | 64, 113 | 69, 120 | 75, 149 | 72, 120 (with link 134, 193) |

Shared by all: 192 lines (clone facts, link shapes, cleaning of other URLs, comparison). [run] Shared `clone_facts` is 21 lines, `split_link`, `split_ref` and `finish` 36, `compare` 22; the thin functions above call them.

**Rules a hand editor or agent must know** [judgement]

*   STRING, 8: `/blob/`, not `/raw/` or `/tree/`; `HEAD` for the default; `%2F` in a branch; encode space, `#`, `?`, `%`; no `#L10` or `?…`; another form for each of GitLab, Bitbucket, Azure (where `&` and `+` need encoding too) and Codeberg; SPDX's form for an unknown server, with `%40`; no known web form for "the default branch" on Codeberg.
*   FIELDS, 5: the URL is the repository's alone; the path as git has it; the branch as git has it, only if not the default; the order and the backticks; two backticks round a name that holds one.

## What goes wrong when a rule is forgotten

Each mistake was made on every case it fits, and the option's own parser judged the text. The lists differ between options, so compare rows, not totals. The counts are of my cases, not of how often agents err. [run]

| Forgotten | STRING | FIELDS | CHECKED | FIELDS+ |
|---|---|---|---|---|
| Pasted browser link stored as it is (27) | **8 wrong, 10 `main` frozen, 3 parts lost**, 4 right, 2 refused | 25 refused, 2 parts lost | 24 refused, 3 parts lost | 25 refused, 2 parts lost |
| Slash of the branch left plain (12) | **8 wrong**, 4 harmless | cannot happen | harmless or refused | cannot happen |
| Branch or path copied encoded from a link | does not apply | **19 of 19 wrong** | does not apply | 19 refused |
| Path or branch not encoded | 2 wrong, 6 refused, 3 harmless | cannot happen | 1 wrong | cannot happen |
| Branch forgotten, default form written (17) | **17 wrong** | **17 wrong** | **17 wrong** | 17 refused |
| `main` written though it is the default (17) | 17 frozen | 17 frozen | 17 frozen; 17 refused if only in the URL | 16 frozen, 1 refused |
| Path forgotten (34) | cannot happen | 26 refused, 8 parts lost | cannot happen | 26 refused, 8 parts lost |
| Branch left in the repository's URL (17) | does not apply | 13 refused, 4 wrong | does not apply | 17 refused |
| **Wrong in silence, all rows** | 44 | 40 | 18 | **0** |

*wrong* = another branch or path than was meant. *frozen* = right until the default is renamed. *parts lost* = a page's URL, with no repository, branch or path that a program can see.

*   **STRING's plain slash hides best.** The link still opens the right page (facts.md), so nobody notices, while the program reads branch `release`, path `2/docs/api.md`, and `same()` says "different" from the right one. [run] It is a false "different", the milder kind, and a private read then fails aloud. [judgement]
*   **STRING cannot tell an address from a paste.** `…/blob/feature/limits/docs/x.md` is a finished, legal STRING address for branch `feature`. The other three refuse the same text. [run]
*   **Plain FIELDS is no better on the count: 40 against 44.** Its worst mistake, the branch left out, points at another version and looks normal. Only the repair makes the difference. In fairness, its 19 encoded names point at nothing, so the first read of them fails aloud; the 17 forgotten branches do not.
*   **No option catches `main` frozen.** Only the question "is it the default?" does.

## Repairs tried

1.  **STRING with a mark in the URL** (`refs%2Fheads%2Frelease%2F2`), so that a paste could be told apart. `raw.githubusercontent.com` answers 200, GitLab.com 404. [run] It fails as a rule for all hosts. The github.com page itself could not be tried (the network settings here blocks other people's repositories there).
2.  **STRING with the branch beside it (CHECKED).** This removes the slash and paste mistakes (44 wrong to 18), and makes GitHub Enterprise links readable. It is then no longer one string, says the branch twice, and still keeps eight rules and the web forms of five hosts in the file format.
3.  **STRING with a program that asks for the branch on every entry.** As good as the others, as long as everything goes through the program. Nothing in the file shows when it did not. [judgement]
4.  **FIELDS with repairs 1 and 2.** 40 wrong to 0. What stays silent: `main` frozen, and a path forgotten on an unknown server.

**After repair, is the other one still better?** Repaired STRING is better than plain FIELDS. Repaired FIELDS is better than repaired STRING, by a modest margin. [judgement]

## What cannot be worked out later without the network

| Fact | STRING | FIELDS |
|---|---|---|
| Where the branch ends, once a plain slash is stored | **Lost**, 2 to 4 readings in the cases. With the network it can be found while the branch exists; after that, no more | Always there |
| Repository, branch and path of a link to a server not known then | **Lost for each source.** Worse: when a setting later says "git.corp.example is GitHub Enterprise", old addresses are read as branch `release`, path `2/docs/api.md` | Always there; the same setting then gives the page |
| The web page on a server whose software is not known | There, if a link was pasted | **Lost, but once for each host**: one line of settings brings it back. The link form keeps it |
| The file's name in a gist | **Lost** (`#file-notes-md`) | There |
| Whether `main` was meant as "the default" or as `main` | Lost in both | Lost in both; `default branch` in words shows at least that somebody chose |
| Whether a repository's address ended in `.git`, which some plain servers need | Lost in both, my code strips it. Keep it for unknown servers | the same |
| The host behind an SSH alias, the server behind a stale `origin/HEAD` | Lost in both unless asked at entry | the same |

**Conversion by program, there and back** [run]

| From | To | Without loss | Lost |
|---|---|---|---|
| FIELDS | STRING | 57 of 58 | branch called `HEAD` |
| STRING | FIELDS | 53 of 57 | two GitHub Enterprise links, the gist, the self-hosted GitLab's page |
| FIELDS+ | with link | 56 of 56 | – |
| with link | FIELDS+ | 53 of 56 | the page on three unknown hosts |

These are correctly written addresses. STRING addresses with a plain slash convert without an error and wrongly. **So FIELDS can still become STRING later, and STRING cannot always become FIELDS.** This is the main reason for the verdict.

## The three worst faults of each

**STRING**
1.  A plain slash, or a pasted link, is a legal address for something else, and the page opens.
2.  The web forms of hosts become part of the file format. A link to a server that is not known is stored without its parts, for good.
3.  Eight rules, two of them about encoding, and a second form (SPDX) that no tool in facts.md reads whole.

**FIELDS**
1.  A tap opens the repository, not the file; on a branch the person must also switch branch. This misses a stated need unless the link is added, and with it the git line is about twice as long (median 134 characters against 64).
2.  The engine's one URI field needs a second format anyway, `git+https://…@branch#path`, and nobody can click that.
3.  As proposed, a forgotten branch is silent, and so is an encoded path. Both need the repairs.

## The strongest case against the verdict

*   Most sources are plain URLs, where the options are identical: of 25, 9 are files in a repository. FIELDS adds a second shape for a third of them.
*   The URL is what people paste, tap and send on, and what the engine takes. FIELDS with a link carries STRING's text **as well as** the parts, so nothing is saved, only checked.
*   If every address enters through the program and it demands the branch for each repository link, STRING's silent faults go away, and there is one string everywhere. Someone who trusts that discipline, works on GitHub and GitLab.com only, and puts the tap first, should choose STRING.
*   The STRING faults are mostly false "different"; the task calls that the milder error. FIELDS's own worst fault gives a wrong version.

I still hold to FIELDS+, because discipline cannot be checked in the file afterwards, and because the way back stays open. [judgement]

## Limits

*   Bitbucket, Azure DevOps, Codeberg and GitHub Enterprise forms are published or remembered ones, not tried. Pages on github.com could not be opened from here today; I rely on facts.md. GitLab.com's `/blob/HEAD/` was tried again: 200.
*   On an unknown host, `same()` takes SSH and HTTPS with the same host and repository path as the same repository. Two different servers behind one name could make that a false "same". It answers "ask" for two ports of one scheme.
*   Forks, tags, submodules and Bitbucket Data Center are not covered.
*   The cases and the list of mistakes are mine; a different list would give other counts.
