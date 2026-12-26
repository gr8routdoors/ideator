# STRING or FIELDS: the address of a source

2026-12-26. Marks: **[run]** done here · **[doc]** read at the URL given · **[facts]** taken from `facts.md`, not repeated · **[judgement]**.
The prototype and its tests (`addr.py`, `t.py`, `t2.py`) were throwaway and are not kept here.

## 5. Verdict (first, because it is what you need)

**STRING, with four corrections to the draft.** FIELDS is a sound format, and is what most tools that *clone* use. It loses here because the knowledge engine has one URI field: FIELDS would need a published one-string form as well, so you would maintain both. It also loses the link a person can tap.

### Corrections to the STRING draft

1. **In the git form, write a `/` in the branch as it is.** The draft's `git+ssh://…@release%2F2#…` is not decoded by pip: it asks for a branch literally called `release%2F2` [run, pip 24.0]. SPDX does not mention encoding at all. Encode only `%`, `#`, `@`, `?` and white space there. `%2F` belongs in web links only.
2. **Use the git form also where the host's web form cannot say it.** Bitbucket Cloud answers 404 for a branch with a slash, as `/` and as `%2F`; the bug is from 2017 and open; the only workaround needs a commit [doc: https://jira.atlassian.com/browse/BCLOUD-20223]. Atlassian's own page says "Forward slashes are not supported in branch names" [doc: https://support.atlassian.com/bitbucket-cloud/docs/hyperlink-to-source-code-in-bitbucket/]. So the draft's row "another host: that form, as given" is not safe.
3. **`git@` is outside the letter of SPDX.** "Using user names and password in the `<host_name>` is not supported and should be considered as an error" [doc: SPDX 2.3 §7.7, https://raw.githubusercontent.com/spdx/spdx-spec/support/2.3/chapters/package-information.md]. Keep `git@` all the same, because without it SSH logs in under the person's local name. Python's direct_url standard allows exactly this `git` user [doc: https://raw.githubusercontent.com/pypa/packaging.python.org/main/source/specifications/direct-url-data-structure.rst]. Do not claim full SPDX conformance.
4. **Compare by a derived key, never by the text.** The key is worked out offline from the address and is not stored.

### The rule

1. The address is one URL. No password, token, signature, tracking parameter or part (`#L10`, `#heading`, `?plain=1`, `&t=`) is in it.
2. A file in git on a host whose web form is known (start with GitHub and GitLab, own servers included when a web link shows the form; add others later) is that host's file page: `/blob/`, `/-/blob/`. Never the raw link.
3. In a web link the branch is **exactly one segment**: a `/` in it is `%2F`. No branch is `HEAD`.
4. Any other file in git is `git+<ssh|https>://[git@]host[:port]/repo[@branch]#path`. No branch: no `@`.
5. Everything else is its own URL or URI; with none, words.
6. Encode only what would break the address (space `%` `#` `?`, and in rule 4 `@`); leave ü and 漢 as they are. Encode fully when handing it to another tool.
7. When a link or remote comes in, the agent settles the branch: `git ls-remote` for a plain slash, `--symref HEAD` for "is this the default?" (then `HEAD`). A commit in the link is replaced by the branch the person means. With no access, ask.
8. Same source = same host, repository path, and branch + `/` + file path, all decoded. Ignore scheme, user, `.git`, and an SSH port. On github.com ignore case in owner and repository.
9. Same repository and file but another branch: the program says "maybe the same", never "the same".
10. An SSH host alias is replaced by the real host, or refused.

### One example per kind

| Kind (number in sources.md) | Address |
|---|---|
| GitHub, default branch (2, 3) | `https://github.com/acme/platform/blob/HEAD/docs/api.md` |
| GitHub, branch (4); pasted link (7) | `https://github.com/acme/platform/blob/release%2F2/docs/api.md`; `…/blob/feature%2Flimits/docs/x.md` or `…/blob/feature/limits/docs/x.md`, once settled |
| GitHub, odd characters (6) | `https://github.com/acme/platform/blob/HEAD/docs/Überblick%20&%20Ziele%20(v2)/Größe%20%231.md` |
| GitLab, web link known | `https://gitlab.com/acme/tools/app/-/blob/release%2F2/docs/api.md` |
| Own server, SSH clone only (5) | `git+ssh://git@git.corp.example:7999/finance/tools/billing.git@feature/JIRA-12_new%23caps#services/billing/README.md` |
| SSH alias (25) | `https://github.com/acme/finance/blob/HEAD/Budget%202026.xlsx`, if the alias means github.com. (Source 25's `finance/Budget 2026.xlsx` may include the folder: then `…/HEAD/finance/Budget%202026.xlsx`.) |
| Azure DevOps (27) | `https://dev.azure.com/acme/Core%20Platform/_git/limits?path=/docs/limits.md`, with `&version=GB<branch>` for a branch; or the git form until the web form is added |
| Bitbucket Cloud | `git+https://bitbucket.org/acme/platform@release/2#docs/api.md` |
| Gist (28) | `https://gist.github.com/kim/0a1b2c3d`; the file is the part |
| GitHub wiki, Confluence, Wikipedia (8, 9, 12) | the page's URL, without query and fragment |
| Google Doc (10) | `https://docs.google.com/document/d/1AbCdEf/edit` |
| Web page, PDF, image (11, 13, 17) | `https://www.example.org/policies/retention/`; keep `?v=3` on the image, as an unknown parameter may matter |
| Video (15) | `https://www.youtube.com/watch?v=dQw4w9WgXcQ` |
| Object store (16) | `s3://acme-research/interviews/2026-03-02%20Ana.mp3`, never the signed link |
| Slack (20), DOI (21), RFC (22) | the message link; `https://doi.org/10.1000/xyz123`; `urn:ietf:rfc:3986` as given (the RFC Editor link stays "different") |
| E-mail (23), knowledge base (24), FTP (26) | `mid:CAF=abc+12@mail.example.org`; `kb://acme/team-a/doc/42`; `ftp://ftp.example.org/pub/specs/v1.txt` |
| Desktop file (18), pasted text (19) | words, or copy the file into the repository. A `file://` path shows the person's name and nobody else can open it. |

### Strongest case against this choice

* STRING has **two notations for one thing** and a table of hosts. Three people can write one file in an own GitLab as a web link, a `git+ssh` and a `git+https` address. A key hides that from the program, not from a reader. FIELDS has one notation for every git server and no table.
* A wrong branch boundary is invisible: `blob/feature/limits/…` looks finished. In FIELDS someone had to choose. The most prominent user of web links, Backstage, simply takes the first segment.
* The tools nearest in *mechanism* (Argo CD, Flux, GitLab `include:project`, Azure Pipelines, direct_url.json) use fields, and none of them needs an encoding rule.
* In the git form the file is in the fragment. A URI library that drops fragments turns every file of a repository into one document, a false "same" [run: `urldefrag` gives one address for two files].

If nobody had to tap the address and there were no single URI field, I would choose FIELDS.

### How sure

STRING over FIELDS: about 80%. The key (rule 8): 90%. SPDX's `@branch#path` over `?ref=&path=` for the git form: about 65%; see section 1.

**Check before the format is fixed:** (a) does the knowledge engine keep what follows `#`? If not, send it `git+ssh://…/billing.git?ref=release/2&path=docs/api.md` or use that form everywhere; (b) a `/blob/HEAD/` link to a private repository, on a phone, in the GitHub app; (c) `%2F` on the person's own GitLab or GitHub Enterprise.

### Alternatives considered

* **The git form for every git file, GitHub too** (`git+https://github.com/acme/platform@release/2#docs/api.md`). The best third: one notation, no `HEAD`, no `%2F`, no table, published, turns into fields trivially. It fails one requirement: no browser opens it. It is the fallback if "a person can open it" is dropped. [judgement]
* **STRING plus a branch field.** Two places for one fact; they can disagree. No. [judgement]
* **purl** (`pkg:github/o/r@v#path`): the version of its GitHub type is "commit or tag", not a branch [doc: https://raw.githubusercontent.com/package-url/purl-spec/main/types/github-definition.json]. No.

---

## 1. Precedent

| Tool | One string or fields | URL kind | Branch; what a missing one means | Branch with a slash |
|---|---|---|---|---|
| **Backstage** catalog location | One string: `url:http://github.com/backstage/backstage/blob/master/catalog-info.yaml` [doc 1] | **Web link**, turned into an API call with `?ref=` [doc 2] | In the link; none = error "Invalid GitHub URL" [doc 2] | Takes **one segment** as the branch [doc 2, 3]: plain slash breaks, `%2F` is meant to work |
| **Argo CD** | Fields: `repoURL`, `targetRevision`, `path` [doc 4] | Git URL | `HEAD` = default branch [doc 5] | As it is |
| **Flux** GitRepository | Fields: `url`, `ref.branch`, … [doc 6] | `https://` or `ssh://`; scp form refused | Missing = **`master`**, not the default branch | As it is |
| **Terraform** module | One string: `git::https://example.com/network.git//modules/vpc?ref=v1.2.0` [doc 7] | Git URL, HTTPS or SSH | `?ref=`; missing = `HEAD` | Query value |
| **Kustomize** | One string: `https://github.com/o/r//dir?ref=v1`; single files by raw link [doc 8] | Git URL, HTTPS or SSH | `?ref=`; `version` is a synonym | Query value |
| **GitHub Actions** `uses:` | One string: `{owner}/{repo}/{path}@{ref}` [doc 9] | Neither: host is implied | `@ref`, always given for another repository | Not stated |
| **GitLab CI** `include` | Fields: `project`, `file`, `ref` [doc 10]; `include:remote` takes a raw web link, public only | Path on the same server | Missing = `HEAD` of the project; `refs/heads/…` advised | As it is |
| **Renovate** presets | One string: `github>abc/foo//path/xyz#1.2.3` [doc 11] | Shorthand per platform; a raw link for other servers, `…?at=refs%2Fheads%2Fmain` | Missing = default branch | After `#` |
| **Docker** build context | One string: `myrepo.git#branch:dir`; now `?branch=…&subdir=…`, "more structured and recommended over URL fragments" [doc 12] | Git URL, HTTPS or SSH | Missing = default branch | As it is |
| **pre-commit** | Fields: `repo`, `rev` [doc 13] | Git URL | Required; "using a branch name … is not supported" | – |
| **SPDX** 2.3 | One string: `git+https://host/repo.git@master#/src/MyClass.cpp` [doc 14] | `git+https`, `git+ssh`, … | `@`, optional, no meaning for a missing one read; `refs/heads/<branch>` recommended | Not stated |
| **in-toto** resource (used by supply chain tools) | One string in one field `uri`, for **one file**: `git+https://…/bar@<commit>#prebuilts/Foo/Foo.apk` [doc 15] | SPDX style | Commit | – |
| **direct_url.json** | Fields: `url`, `vcs_info.requested_revision`, `subdirectory` [doc 16]. "Not formally specified how to merge the parts … into a single URL" | Git URL | `requested_revision` absent when none was asked for | As it is |
| **npm** | One string: `git+ssh://git@github.com:npm/cli.git#v1.0.27` [doc 17] | Git URL or shorthand | Missing = default branch | `#feature/branch` |
| npm's `hosted-git-info` (bundled) | Turns any GitHub or GitLab remote into a **web link**: `…/blob/HEAD/docs/a b.md`, `…/tree/release%2F2/docs/a.md` [run] | Web link from SSH or HTTPS | none → `HEAD` | **`%2F`** |
| **Nix** flakes | Both, on purpose: `git+ssh://git@github.com/NixOS/nix?ref=v1.2.3`, `?dir=`, and a set of attributes [doc 18] | `git+https`, `git+ssh`, shorthand | `ref` optional | Nested GitLab groups: `%2F` |
| **GitHub** permalinks | One string: web link with a commit; the normal link has the branch [doc 19] | Web link | – | – |
| GitHub code search | `repo:` and `path:` qualifiers, i.e. fields in a query [doc 20] | – | not looked up | – |
| **Azure Pipelines** | Fields: `repository` (alias), `type`, `name`, `ref`; then `file.yml@alias` [doc 21, 22] | Name plus service connection | Missing = **`refs/heads/main`**, not the default branch | `refs/heads/…` |

1 https://raw.githubusercontent.com/backstage/backstage/master/docs/features/software-catalog/well-known-annotations.md · 2 https://raw.githubusercontent.com/backstage/backstage/master/packages/integration/src/github/core.ts (GitLab: `…/src/gitlab/core.ts`) · 3 https://raw.githubusercontent.com/IonicaBizau/git-url-parse/HEAD/lib/index.js · 4 https://raw.githubusercontent.com/argoproj/argo-cd/master/docs/operator-manual/application.yaml · 5 https://raw.githubusercontent.com/argoproj/argo-cd/master/docs/user-guide/tracking_strategies.md · 6 https://raw.githubusercontent.com/fluxcd/source-controller/main/docs/spec/v1/gitrepositories.md · 7 https://raw.githubusercontent.com/hashicorp/terraform/v1.5.7/website/docs/language/modules/sources.mdx · 8 https://raw.githubusercontent.com/kubernetes-sigs/kustomize/master/examples/remoteBuild.md · 9 https://raw.githubusercontent.com/github/docs/main/content/actions/reference/workflows-and-actions/workflow-syntax.md · 10 https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/ci/yaml/_index.md · 11 https://raw.githubusercontent.com/renovatebot/renovate/main/docs/usage/config-presets.md · 12 https://raw.githubusercontent.com/docker/docs/main/content/manuals/build/concepts/context.md · 13 https://raw.githubusercontent.com/pre-commit/pre-commit.com/main/sections/advanced.md · 14 https://raw.githubusercontent.com/spdx/spdx-spec/support/2.3/chapters/package-information.md · 15 https://raw.githubusercontent.com/in-toto/attestation/main/spec/v1/resource_descriptor.md · 16 https://raw.githubusercontent.com/pypa/packaging.python.org/main/source/specifications/direct-url-data-structure.rst · 17 https://raw.githubusercontent.com/npm/cli/latest/docs/lib/content/configuring-npm/package-json.md · 18 https://raw.githubusercontent.com/NixOS/nix/master/src/nix/flake.md · 19 https://raw.githubusercontent.com/github/docs/main/content/repositories/working-with-files/using-files/getting-permanent-links-to-files.md · 20 https://raw.githubusercontent.com/github/docs/main/content/search-github/github-code-search/understanding-github-code-search-syntax.md · 21 https://learn.microsoft.com/en-us/azure/devops/pipelines/yaml-schema/resources-repositories-repository · 22 https://learn.microsoft.com/en-us/azure/devops/pipelines/process/templates

### What it adds up to [judgement]

There is a direction in three things and none in a fourth.

1. **String or fields follows the job.** Where a tool owns a schema and clones (Argo CD, Flux, GitLab, Azure, direct_url) it uses fields. Where one slot must hold any kind of source (Terraform, Kustomize, Docker, npm, Renovate, SPDX, in-toto, Backstage) it is one string. This task is the second: one address for a git file, a video or a mail.
2. **Pointers people open are web links** (Backstage, GitHub's permalinks). Pointers only a machine fetches are git URLs. Backstage, a catalogue of things of many kinds that people click and a program reads, is the closest relative.
3. **A missing branch usually means the default branch**, and `HEAD` is the usual word for it. The exceptions (Flux, Azure) hard-code a name. Record nothing, or `HEAD`, never a guessed `main`.
4. **SSH is always allowed and never required.** No tool above asks for SSH where HTTPS would do; the documents mostly show HTTPS. Git's source marks the scheme name `git+ssh` "deprecated - do not use" as something to give to git itself [doc: https://raw.githubusercontent.com/git/git/v2.43.0/connect.c], though git 2.43 still takes it [run]. Here it only labels an address; strip `git+` before cloning. Git does not understand `@branch#path` and passes it on as part of the repository name [run].
5. **No agreement on punctuation**: `@ref`, `?ref=`, `#ref`, `//path`, `#path`, `?dir=`. Only SPDX's form is a published standard for a *file* on a branch at any git server, and libraries exist that fetch one file from it (https://raw.githubusercontent.com/fredbi/go-vcsfetch/HEAD/README.md, "unreleased"; https://raw.githubusercontent.com/carabiner-dev/vcslocator/HEAD/README.md) [doc]. Newer practice leans to a query (Docker's recommendation, Nix, Terraform). RFC 3986 supports that: a fragment is split off before a fetch and should be excluded when two references are compared to decide on a network action [doc: https://www.rfc-editor.org/rfc/inline-errata/rfc3986.html §3.5, §6.1]. Hence only 65% on this point, and check (a) above.

---

## 2. Other cases for fields

The version is not recorded, and the part is in the citation. That removes most candidates.

| Kind | Needs more than one URL? | One-string form | Needed here? |
|---|---|---|---|
| Wiki page | No | Its URL. A page name in another space or language is another URL. | – |
| GitHub/GitLab wiki | No (it is also a git repository) | Page URL | – |
| Online doc, tabs | No | The document's URL. Google: a tab has an ID "appended in the URL" [doc: https://developers.google.com/workspace/docs/api/how-tos/tabs]; the tab is the part | No |
| Docs with versions | No | The version is in the path or query of the site (`?view=…`). Keep that parameter if the text differs. | Only as part of the URL |
| S3 version | No | `https://…/doc.txt?versionId=abc123` is parsed by AWS's SDK [doc: https://aws.amazon.com/blogs/devops/s3-uri-parsing-is-now-available-in-aws-sdk-for-java-2-x]; I found no official `s3://` form with a version | No: version not recorded |
| Google Cloud Storage version | No | `gs://my-bucket/pets/dog.png#1560468815691234` [doc: https://docs.cloud.google.com/storage/docs/using-versioned-objects] | No |
| **File inside an archive** | Really two things: archive and member | Only local customs: Java's `jar:<url>!/entry` [judgement, from memory], Terraform's `network.zip//modules/vpc` [doc 7] | No: the archive is the document, the member is the part |
| **File inside a container image** | Two things: image and path | I know of no standard form [judgement] | Very rare; cite the file's own source, or treat the path as the part |
| Mail attachment | No | `mid:message-id/content-id` names one body part [doc: https://www.rfc-editor.org/rfc/rfc2392.txt] | Attachment is the part, or that form |
| Media | No | Its URL; time or area is the part | – |
| Database record | Connection plus query | No standard form [judgement] | Give the URL of the record's page, or words |
| Shared drive | No | `file://host.example.com/Share/path/to/file.txt` [doc: https://www.rfc-editor.org/rfc/rfc8089 App. E.3.1, informative]; a cloud drive has a web link | Rare |
| Gist | Repository plus file | Page URL; file as the part | – |
| Subversion | No | Branch and path are already in the URL [doc 16: "In Subversion, branch or tag is part of url"] | – |

**Plainly: there is no other kind for which fields are needed here.** A file in git is the one common case. The two true "container plus member" cases, archive and image, are covered by the part in the citation. So fields would be a structure used by exactly one kind of source.

---

## 3. Head to head

### By kind of host

| | GitHub | GitLab.com | Own GitHub Enterprise / GitLab / Forgejo / Bitbucket DC / Azure | Server not known |
|---|---|---|---|---|
| **A person opens it** | STRING: one tap to the file. FIELDS: the repository's front page, then find branch and file | Same | STRING: a tap, if a web link was given. FIELDS: front page at best | Neither: `ssh://` and `git+ssh://` open nothing |
| **Agent reads text, private too** | Equal: both give `gh api …?ref=` or clone + `git show` [facts] | Equal | Equal; FIELDS is directly a clone URL, STRING needs one parse | Equal; FIELDS slightly simpler |
| **Same source, offline** | Equal | Equal | Equal **if** SSH and web share host and repository path (GitLab, GitHub Enterprise: yes [run]). Bitbucket DC and Azure write the repository differently per protocol and need a rule each. Otherwise a false "different" | Equal |
| **Readable** | STRING good; poor with spaces. FIELDS better | Same | Same | FIELDS better |
| **Safe** | STRING meets more pasted links | Same | Same | Equal |

Details of the hosts:

* **Forgejo/Gitea**: `/src/branch/HEAD/<path>` resolves to the default branch in the code, and renamed branches redirect [doc: https://raw.githubusercontent.com/go-gitea/gitea/main/services/context/repo.go, `getRefName`]. Read in Gitea's source, not tried; Forgejo is a fork and was not checked. Whether `%2F` works: unknown. Use the git form for a slash until tried.
* **Bitbucket Cloud**: slash broken, as above. `src/HEAD/`: I could not confirm it. Use the git form.
* **Azure DevOps**: `?path=…&version=GB<branch>` holds a slash with no trouble; tools read a missing `version` as "no ref" [doc: https://raw.githubusercontent.com/backstage/backstage/master/packages/integration/src/azure/AzureUrl.ts]. Not tried in a browser.
* **`%2F` on own servers**: Apache in front of a server refuses `%2F` with 404 by default [doc: https://httpd.apache.org/docs/2.4/mod/core.html, AllowEncodedSlashes]. In the other direction, GitLab 17.1 had a bug where the plain slash failed and `%2F` worked [doc: https://gitlab.com/gitlab-org/gitlab/-/issues/471995]. A real but local risk to the *link*, not to the address: the key still works.

### Line by line

**Private repositories and tokens.** A raw link of a private GitHub file carries `?token=` that works when signed out and expires [doc: https://github.com/orgs/community/discussions/23845]. That is what a browser shows after `?raw=true` or the Raw button. Store the file page, never the raw link; the prototype turns `raw.githubusercontent.com/…?token=…` into the clean page [run]. Also drop user names in HTTPS remotes (`https://acme@dev.azure.com`), `private_token`, `X-Amz-*`, `sig`. For known git hosts drop the whole query except Azure's `path` and `version` and Bitbucket DC's `at`. FIELDS is a little safer for git files, as a repository URL has no query; both face the same risk for "its own URL".

**Pasted plain slash (source 7).** Text alone cannot settle `feature` or `feature/limits`; FIELDS cannot be *written* until it is settled, STRING can but should not be. For **matching** it does not matter: compare branch + `/` + path as one text, and both readings agree [run]. This is safe because git refuses both branches at once [facts; run]. One hole: a **tag** `feature` and a branch `feature/limits` can exist together [run]; a false "same" then needs the same remaining path in both. Negligible. GitLab itself resolves by asking its list and taking the longest match [doc: https://gitlab.com/gitlab-org/gitlab/-/raw/master/lib/extracts_ref/ref_extractor.rb].

**`main` written out.** Neither option can know offline that `main` is the default. Agent checks with `ls-remote --symref`, writes `HEAD` (STRING) or nothing (FIELDS). Without that, rule 9 catches it as "maybe". Equal. FIELDS is slightly cleaner, as absence needs no magic word; a branch really called `HEAD` is the theoretical clash, and Argo CD documents the same choice [doc 5].

**`?plain=1`, `#L10`.** Dropped in both; the lines go to the citation. Equal.

**Default branch renamed.** `HEAD` or absent: nothing breaks. `main` written out: GitHub redirects file pages but **not raw links** and not git [doc: https://raw.githubusercontent.com/github/docs/main/content/repositories/configuring-branches-and-merges-in-your-repository/managing-branches-in-your-repository/renaming-a-branch.md]; GitLab redirects to the new default once the old branch is deleted [doc: https://gitlab.com/gitlab-org/gitlab/-/raw/master/doc/user/project/repository/branches/default.md]. STRING gains from the redirect for a person; FIELDS does not.

**Branch deleted.** Link 404, `ls-remote --exit-code` gives 2 [run]. Both still hold repository, branch and path, so the file can be sought on the default branch. A plain-slash link that was never settled cannot be settled any more: a reason to settle on entry.

**Web link and SSH for one file.** Store the web link when the host's form is known, whoever cloned how: SSH depends on a key and a port, the web link opens. A GitHub, GitLab or Azure SSH remote turns into it offline [run]. For an own server, a clone gives the git form and a colleague's browser gives the web link; both have the same key [run], and the program may replace the git form by the web link when it first sees one. SSH port against web port is ignored; two *web* ports on one host stay different.

**SSH alias (25).** `work-github` means nothing on another machine. `git ls-remote --get-url` applies git's own rewrites offline [run]. For SSH settings, `ssh -G` prints the resolved host; ssh is not installed here, so **not tried** [judgement]. If unresolved, ask. Equal in both.

**Cost of FIELDS.**
* *Text*: three values with separators and code spans. A branch may contain a backtick or `·` [run: `check-ref-format` accepts both], so it needs a quoting rule as well, though rarely.
* *Hand edits*: better than STRING. `docs/Überblick & Ziele (v2)/Größe #1.md` as it is, against `%20`, `%231`. Full encoding makes that path 70 characters, minimal encoding 49, plain 39 [run]. The clearest win for FIELDS.
* *Parsing*: easier for git files; but the reader must handle "URL alone" too. STRING needs about 45 lines for reading and writing all forms, standard library only; 140,000 random addresses over seven hosts, with `#`, `%`, `@`, `ü`, spaces and slashes, came back unchanged [run].
* *Phone*: no link to the file.
* *Knowledge engine*: one URI field, so a string form must be invented, documented and kept stable **as well**, or files of one repository share a URI. This decides it. Neither option gives the engine a file it can open by itself: a GitHub page is HTML, so text has to be sent, or a raw link derived for public files.

---

## 4. Later

**Hard to change once written in many repositories**
* STRING: the meaning of `HEAD`; "one segment is the branch"; the punctuation of the git form; what the key ignores. The key is code, not data, so it can be corrected without touching files, as long as nobody stores it.
* FIELDS: names, order and separators of the parts; what a missing branch means; **what was thrown away on entry**: the kind of host.

**Turning one into the other by a program, offline**

| | Lossless? |
|---|---|
| STRING → FIELDS | **Yes**, for GitHub, GitLab, Azure and the git form [run: 140,000 round trips], **provided** the branch was settled on entry (rules 3 and 7). An unsettled plain slash would be split wrongly without a sign. A web link of an unknown shape stays a URL, with no parts. |
| FIELDS → STRING, git form | Yes, always. |
| FIELDS → STRING, web link | github.com, gitlab.com: yes. **Own server: no.** `https://git.corp.example/finance/tools/billing` does not say GitLab, GitHub Enterprise or Forgejo. From a GitLab link taken apart and rebuilt, the prototype can only write the git form [run]. A setting per host would repair it. |

So STRING keeps the way to FIELDS open in full; the way back loses the tappable link on own servers. Choosing STRING is the cheaper mistake. Adding web forms for more hosts later is also only an offline rewrite of git-form addresses whose key does not change.

To protect this: mark the format's version once per file, reject on entry what the rule does not allow, and test the key with the pairs in `t.py`.

---

## Not checked

* `github.com` pages from here: my requests were refused by the network settings here (raw links and git worked). `/blob/HEAD/`, `%2F` and the redirect rest on `facts.md`.
* Private repositories in a browser, any phone, GitHub Enterprise, Bitbucket, Codeberg, Azure pages.
* SPDX was read in 2.3; the property page of version 3 only says "Uniform Resource Identifier".
* Some documents were read through a summarising fetch: Atlassian, Microsoft, AWS, Google, Apache, RFC pages and the GitLab issue. The rest were read as source text.
