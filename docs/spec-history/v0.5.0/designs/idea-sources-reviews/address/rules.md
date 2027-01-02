# Two rules for writing an address

Both write a source once, on lines of its own, and the part in the citation. Neither is a preference.

## Rule ONE

*   A file in the same repository: its path from the repository's root, as it is named: `docs/a b.md`.
*   A file in another git repository: `git+https://HOST/REPOSITORY//PATH`. HOST in lower case, a port left out for SSH and kept for HTTPS unless it is 443. REPOSITORY as the remote has it, whole, without `.git`. `git+https` is written for SSH remotes too. A space, `%`, `#`, `?` and characters that are not printable are percent-encoded in PATH; other characters stay. A branch follows as ` · branch NAME` when it is not the default branch.
*   A file on this machine only: `file://` and the path, percent-encoded.
*   Anything else with a URI, under any scheme: the URI. A fragment goes, because it names the part. Parameters go when the page is the same without them; user names, passwords, tokens and signatures always go.
*   Pasted text: `pasted by NAME`. Nothing known: `unknown`.
*   The part, in the citation: `lines 10–20`; a heading's text; `#id`; a timestamp as it stands in the text; `page 7`; other parts in plain words.

## Rule TWO

*   A file in the same repository: its path from the repository's root, as it is named: `docs/a b.md`.
*   A file in another git repository, three fields: `REPOSITORY-URL · path PATH · branch NAME`. REPOSITORY-URL is the ordinary HTTPS address at which a person opens the repository in a browser, `https://HOST/REPOSITORY`, without `.git`, HOST in lower case, also for SSH remotes. PATH as the file is named, nothing encoded. The branch only when it is not the default branch.
*   A file on this machine only: `file://` and the path, percent-encoded.
*   Anything else with a URI, under any scheme: the URI. A fragment goes, because it names the part. Parameters go when the page is the same without them; user names, passwords, tokens and signatures always go.
*   Pasted text: `pasted by NAME`. Nothing known: `unknown`.
*   The part, in the citation: `lines 10–20`; a heading's text; `#id`; a timestamp as it stands in the text; `page 7`; other parts in plain words.
