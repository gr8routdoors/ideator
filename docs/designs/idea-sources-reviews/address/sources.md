# Sources to write addresses for

1.  A file `docs/limits.md` in the repository the knowledge file is in; lines 10 to 20.
2.  A file `docs/api.md` in github.com's `acme/platform`, default branch `main`, read from a clone whose remote is `git@github.com:acme/platform.git`; the section under the heading "Rate limits".
3.  The same file as 2, read by a colleague whose remote is `https://github.com/Acme/platform` (capital A).
4.  The same file as 2, on the branch `release/2`.
5.  `services/billing/README.md` in a GitLab project in nested groups, self-hosted, remote `ssh://git@git.corp.example:7999/finance/tools/billing.git`, branch `feature/JIRA-12_new#caps`.
6.  A file with spaces and other characters, `docs/Überblick & Ziele (v2)/Größe #1.md`, in github.com's `acme/platform`.
7.  The link a person pasted: `https://github.com/acme/platform/blob/feature/limits/docs/x.md#L10-L20`. The branch may be `feature` or `feature/limits`.
8.  A page of GitHub's wiki of `acme/platform`, `https://github.com/acme/platform/wiki/On-Call`, section "Escalation".
9.  A Confluence page, copied from the browser: `https://acme.atlassian.net/wiki/spaces/ENG/pages/123456789/On+Call+Guide?focusedCommentId=987&atlOrigin=eyJpIjoi`.
10. A Google Doc, copied from the browser: `https://docs.google.com/document/d/1AbCdEf/edit?usp=sharing&ouid=1122#heading=h.abc123`.
11. A web page, `https://www.example.org/policies/retention/?utm_source=mail#section-3`, that also answers at `http://example.org/policies/retention`.
12. A Wikipedia article, `https://de.wikipedia.org/wiki/Größenordnung#Geschichte`.
13. A PDF on the web, `https://www.example.org/reports/2026/annual.pdf`, page 7.
14. The same PDF, kept in the knowledge file's own repository at `assets/annual.pdf`, page 7.
15. A YouTube video, shared as `https://youtu.be/dQw4w9WgXcQ?si=AbC&t=95`, from 1:35 to 2:10; a colleague has `https://www.youtube.com/watch?v=dQw4w9WgXcQ&list=PL123`.
16. An audio file in S3, `s3://acme-research/interviews/2026-03-02 Ana.mp3`, 12:40 to 13:05; the person was given a presigned HTTPS link to it with a signature.
17. An image at `https://cdn.example.org/img/plan.png?v=3`, the upper left quarter.
18. A meeting transcript, a text file on the person's desktop, `C:\Users\Kim Lee\Desktop\retro.txt`, at 00:14:20.
19. Text pasted into the chat by Kim, with no address.
20. A Slack message, `https://acme.slack.com/archives/C0123/p1711111111000200?thread_ts=1711110000.000100&cid=C0123`.
21. A paper known by its DOI, 10.1000/xyz123, section 4.2.
22. An RFC, by its URN, `urn:ietf:rfc:3986`, section 3.5; someone else read `https://www.rfc-editor.org/rfc/rfc3986.html`.
23. An e-mail, with the Message-ID `<CAF=abc+12@mail.example.org>`.
24. A document in a knowledge base with URIs of its own, `kb://acme/team-a/doc/42?rev=9`.
25. A spreadsheet, `finance/Budget 2026.xlsx`, in another repository over SSH with a host alias in the person's SSH settings: remote `git@work-github:acme/finance.git`; sheet "Q1", cells B2 to D9.
26. A file on an FTP server, `ftp://ftp.example.org/pub/specs/v1.txt;type=a`, lines 5 to 9.
27. A file in a repository on Azure DevOps, remote `https://acme@dev.azure.com/acme/Core%20Platform/_git/limits`, path `/docs/limits.md`, branch `main` (default).
28. A gist, `https://gist.github.com/kim/0a1b2c3d`, file `notes.md`.
