# Releases

Release notes for every release of the `idea` plugin, one file per tag (`v0.1.0.md`, …).

## Release process

Every release gets its notes written here, in the repository. The notes are the text of the GitHub release, and setting them to `ready` on `trunk` publishes it: the workflow [`release.yml`](../../.github/workflows/release.yml) makes the tag and the release. Nobody tags by hand.

### The header

Each notes file starts with a header, which says whether and how the release is published. The tag is the file's name.

```
<!-- release
status: draft
commit:
title: idea X.Y.Z
-->
```

| Field | What it is |
|---|---|
| `status` | `draft`: not published yet. `ready`: publish it, or it is already published. `skipped`: never published, on purpose. |
| `commit` | The full 40-character hash of the commit on `trunk` to tag. A draft may leave it empty. |
| `title` | The title of the GitHub release. |

A blank line, a line of 80 dashes and another blank line follow the header. Everything below the header is the text of the release. Plain links in it, `[text](path)`, are relative to this folder; the workflow turns them into links to the files as they stand at the tag.

### Steps

1.  **Write the notes** in `docs/releases/vX.Y.Z.md`, with `status: draft`, following the earlier files. Cover:
    *   what the plugin does, in a sentence or two;
    *   what is new or changed, by feature, in the user's terms;
    *   install or upgrade steps, including anything a team must do together;
    *   known limits;
    *   how it was tested;
    *   links to the specs.
2.  **Bump** `plugins/idea/.claude-plugin/plugin.json` to the same version.
3.  **Update the user guide** in `docs/guide/` (see "Keeping the user guide current" below). `tests/test_guide.py` must pass. The tag then holds the guide for that release.
4.  **Freeze the specs:** copy the release's specs and reviews into `docs/spec-history/vX.Y.Z/`, and add a row to `docs/spec-history/README.md`.
5.  **Let the checks pass.** They run by themselves on every push ([`checks.yml`](../../.github/workflows/checks.yml)); nobody runs them by hand. Take the test count for the notes' "how it was tested" from that run's log.
6.  **Run the full suite in real Claude Code.** Claude runs [`e2e/phase5.py`](../../e2e/README.md) from a signed-in Claude Code session, on the commit that is to be released, with `--fail-on-skip`. Every required check must pass. If one fails, fix the cause, and run its scenario and every other one that the fix could change again. Write the result in the notes, under how it was tested: the commit, the date, the Claude Code version, how many scenarios passed, and every target that was missed. After the run, only documents may change before the release.
7.  **Land everything on `trunk`.** Nothing is published while the notes say `draft`.
8.  **Publish:** in a second commit on `trunk`, set `status: ready` and put the hash of step 7's commit in `commit`. Pushing it starts the release workflow.
9.  **Look at the run** in the repository's Actions tab, and at the release it made.

### What the workflow does

It starts when a push to `trunk` changes a notes file, a workflow or the release script, and can be started by hand from the Actions tab. For every release that is `ready` and has no GitHub release yet, it:

1.  **Checks the commit:** it is on `trunk`, its `plugin.json` has the release's version, and every file the notes link to exists at it. A notes file with a wrong header stops the run.
2.  **Runs the checks on that commit:** everything `checks.yml` runs, the load check in real Claude Code included when the commit has it.
3.  **Can run the full suite again, which is optional.** When the repository has the secret `CLAUDE_CODE_OAUTH_TOKEN`, it runs [`e2e/phase5.py`](../../e2e/README.md) on that commit, and a failed check stops the release. The repository has no such secret (Devon, 2027-01-01), so the step is skipped and the run says so; step 6 of "Steps" is where the suite runs.
4.  **Publishes:** creates the tag at that commit, then the release with the notes' title and text. The highest version is marked as GitHub's latest, whatever order releases are published in.

Every release waiting in a run must pass before any is published. Once published, a release is left alone: the workflow never moves or overwrites a tag, and never edits a release, so a later change to its notes file does not reach GitHub.

*   **If a run fails,** nothing was published, or only part of it if the last job failed. Fix the cause and push, or re-run the failed jobs; a release that has its tag and not its text is completed.
*   **To withdraw a release,** set its notes to `skipped` on `trunk` first, then delete it on GitHub. One that still says `ready` would be published again.
*   **A release that is not meant to be published** keeps its notes with `skipped`. 0.1.0 is one: 0.2.0 was the first release on GitHub.

## Keeping the user guide current

The guide in `docs/guide/` describes one release. At each release, and whenever the plugin changes:

*   **Describe the current release only,** in the present tense, and name it, with the Claude Code version it was tested with, in `docs/guide/README.md`. What a team must change between releases goes in `docs/guide/upgrading.md`; plans go only in the roadmap; measurements go only in the release notes.
*   **Explain and link; do not copy rules.** A list of conditions, flags or thresholds lives in a spec, and the guide links to its section. Keep a rule in the guide only when the reader can see it happen or act on it.
*   **One home per fact;** other pages link to it. The guide's glossary defines and links; it states no rules.
*   **Say what is enforced.** Distinguish what the writer refuses from what Claude is instructed to do.
*   **When the import design's "Gates" changes,** reread "What waits for a check" in `docs/guide/consistency-checks.md`; no test can check it.
*   **Regenerate the example** in `docs/guide/ideas.md` with the writer if the file format changes. `tests/test_guide.py` says what else it checks.
