# Where a source is: one string, or parts?

A tool keeps **knowledge files**: Markdown files in a git repository, edited mostly by an AI agent through a small program, read by people in diffs, in a terminal and on a phone. A claim in such a file is often taken from a document, the **source**. Each file lists its sources once, under a short number:

    **S-4 — Platform limits**
    *address:* …
    *type:* design_doc · text/markdown

A claim cites `S-4`, the part it rests on in plain words (`lines 10–20`, a heading, `page 7`, `00:14:20`), a hash of that part, a date and a reason.

## Settled, not to be reopened

1.  The part and its hash are in the citation, not in the address. The address names the whole document.
2.  For a file in a git repository the **branch** is recorded, and is optional: with none, the repository's default branch is meant, whatever that is when someone looks. **No commit** is recorded.
3.  A file in the same repository as the knowledge file is its path alone. Pasted text with no address says so in words. Neither is in question.

## What an address has to do

*   **Any source**: a file in another repository (GitHub, GitLab, Bitbucket, Azure DevOps, Codeberg; GitHub Enterprise or a server whose software is not known; HTTPS or SSH; nested groups; a port), a wiki page, an online document, a web page, a PDF, audio, video, images, a chat, an object in a store, a document in a knowledge base with URIs of its own, other schemes.
*   **Same source, same address.** Another person, on another machine, from another kind of clone or from the browser, brings the document in again; the program must see that it is the same. It uses Python's standard library, may run local `git`, and makes **no network call**. The agent beside it can make network calls. A false "same" is worse than a false "different".
*   **A person can open it**, also on a phone. **An agent can read the text**, for a private repository too.
*   **Readable** on one line in a diff. **Safe**: no password or token; the files can be public.
*   **Lasting**: files in many repositories will hold it. What is hard to change later matters more than what is easy.
*   Another tool, a knowledge engine, will later take in the knowledge files. It has **one field for a document's URI**, and accepts any URI for text that is sent to it. For files it opens itself it accepts `file://` and `https://`.

## The two options, each at its best

### STRING: one URL for every source

| Source | Address |
|---|---|
| A file on GitHub, default branch | `https://github.com/acme/platform/blob/HEAD/docs/api.md` |
| The same on a branch | `https://github.com/acme/platform/blob/release%2F2/docs/api.md` (a `/` in a branch is written `%2F`) |
| A file on GitLab | `https://gitlab.com/acme/tools/app/-/blob/release%2F2/docs/api.md` |
| Another host with a web form of its own | That form, as the person or agent gives it |
| A file in a clone from a server whose software is not known | `git+ssh://git@git.corp.example:7999/finance/billing@release%2F2#docs/api.md`, SPDX's published form |
| Anything else | Its own URL |

### FIELDS: a URL, and for a file in a repository its path and branch beside it

| Source | Address |
|---|---|
| A file on GitHub, default branch | ``https://github.com/acme/platform · `docs/api.md` `` |
| The same on a branch | ``https://github.com/acme/platform · `docs/api.md` · branch `release/2` `` |
| A file on GitLab | ``https://gitlab.com/acme/tools/app · `docs/api.md` · branch `release/2` `` |
| A file in a clone from a server whose software is not known | ``ssh://git@git.corp.example:7999/finance/billing.git · `docs/api.md` `` |
| Anything else | Its own URL |

Paths and branches between backticks are as git has them, not encoded.

Either option can be improved in its details, and a third that takes the best of both is welcome if it is really better and not only a compromise.
