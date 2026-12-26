# How should a source be addressed? Requirements and candidates

A tool keeps **knowledge files**: Markdown files in a git repository. A claim in such a file is often taken from a document, the **source**. The file lists its sources once each, and every claim taken from one has a **citation**: which source, which part of it, a hash of that part, a date and a short reason. The text format below is about to be fixed. It is costly to change after release, because files in many repositories will hold it.

The question: **what is the best way to write where a source is, and which part of it is meant, for any kind of source?**

## What is settled

1.  A source may be cited by several claims and by one claim several times, for different parts. The source stands in the file once, under its own short number; a citation points to that number and names the part.
2.  Each citation holds a content hash (part of a SHA-256) of the cited part, or of the whole file when it is not text. The hash tells whether the part has changed. The address does not need to.
3.  For a file in a git repository, the **branch** may be recorded. It is optional: without one, the repository's default branch is meant. **No commit is recorded.**
4.  The hash and the part belong to the citation. Where the branch is written is open.
5.  A source also has a title and a type, each on a line of its own, so a further line or field is possible.

## What it has to do

*   **R1, any source.** A file in the same repository as the knowledge file; a file in another repository (public or private host, self-hosted, over HTTPS or SSH, nested groups, a port, a monorepo); a wiki page; an online document (Google Docs, SharePoint, Notion, Confluence); an ordinary web page; a PDF, on the web or in a repository; audio, video, images; a chat or a meeting transcript; pasted text with no address at all; a document in a knowledge base with its own URIs; things under other schemes (`s3:`, `ftp:`, `file:`, `doi:`, `urn:`, `mailto:`/`mid:`, `ipfs:` …).
*   **R2, any part.** Lines, a heading, an HTML ID, a timestamp or a time range, a page, a region of an image, a cell range.
*   **R3, same source, same address.** When a document is brought in again, by another person, on another machine, from another kind of clone, the tool must see that it is the same source. It compares text, by a fixed rule, and makes **no network call**. A false "same" is worse than a false "different".
*   **R4, a person can open it.** Someone reading the knowledge file, on GitHub or in a chat on a phone, wants to get to the document.
*   **R5, an agent and a small program can write and read it.** An AI agent writes most addresses. The program that checks them uses only Python's standard library, can run local `git` commands, and works out the address of a file in a local clone from the clone's remote and branch.
*   **R6, readable.** The address stands on one line of a Markdown file that people read and review in diffs.
*   **R7, safe.** No password, token or session in it. Repositories holding such files can be public.
*   **R8, lasting.** Files and pages are renamed and moved, branches are merged and deleted, hosts redirect. A new kind of source or scheme should fit later without rewriting existing files.
*   **R9, honest about standards.** Where a published standard does the job, prefer it. Where something is made up, know it, and know what other tools make of the same characters.

## Candidates

In no order, and not a complete list. Add better ones, combine them, or change them.

*   **A. pip and SPDX.** `git+https://host/owner/repo.git@release/2#docs/limits.md` (SPDX package download location; pip's VCS URLs use the fragment for `subdirectory=`).
*   **B. Terraform and go-getter.** `git::https://host/owner/repo.git//docs/limits.md?ref=release/2`
*   **C. A scheme with a double slash.** `git+https://host/owner/repo//docs/limits.md`, with the branch beside it as a field, not in the string.
*   **D. Nix flakes.** `git+https://host/owner/repo?ref=release/2&dir=docs`
*   **E. The host's own web page.** `https://github.com/owner/repo/blob/release/2/docs/limits.md#L10-L20`, whatever the host's form is.
*   **F. A plain URL and typed fields.** `https://host/owner/repo` as the address, then `path docs/limits.md` and `branch release/2` as fields of their own.
*   **G. Package URL.** `pkg:github/owner/repo@release%2F2#docs/limits.md`
*   **H. Software Heritage identifiers.** `swh:1:cnt:…;origin=https://host/owner/repo;path=/docs/limits.md`
*   **I. For sources outside git:** the URL as it stands, for every scheme; or a URL and typed fields.
*   **For the part of a source:** in the URL's fragment (RFC 7111 and RFC 5147 fragments, W3C Media Fragments `#t=`, PDF `#page=`, URL text fragments `#:~:text=`); as W3C Web Annotation selectors; or in the citation, in plain words (`lines 10–20`, `00:14:20`, `page 7`, a heading's text).
