# Releases

Release notes for every release of the `idea` plugin, one file per tag (`v0.1.0.md`, …).

## Release process

Every release gets its notes written here, in the repository, before it is tagged. The notes are the text of the GitHub release.

1.  **Write the notes** in `docs/releases/vX.Y.Z.md`, following the earlier files. Cover:
    *   what the plugin does, in a sentence or two;
    *   what is new or changed, by feature, in the user's terms;
    *   install or upgrade steps, including anything a team must do together;
    *   known limits;
    *   how it was tested;
    *   links to the specs.

    A comment at the top names the tag, the target commit and the release title.
2.  **Bump** `plugins/idea/.claude-plugin/plugin.json` to the same version.
3.  **Update the user guide** in `docs/guide/` (see "Keeping the user guide current" below). `tests/test_guide.py` must pass. The tag then holds the guide for that release.
4.  **Freeze the specs:** copy the release's specs and reviews into `docs/spec-history/vX.Y.Z/`, and add a row to `docs/spec-history/README.md`.
5.  **Run the checks** on the release commit, as CI does ([`.github/workflows/checks.yml`](../../.github/workflows/checks.yml)), and confirm the workflow is green on `trunk` for Python 3.9 and 3.13:

    ```bash
    python3 -m pip install -r requirements-dev.txt
    ruff check
    ruff format --check
    pyright
    python3 -m unittest discover -s tests -t .
    ```

    Record the test count in the notes' "how it was tested".
6.  **Land everything on `trunk`.**
7.  **Publish the release on GitHub.** Use Releases → Draft a new release:
    *   choose the tag `vX.Y.Z` and the commit on `trunk`, creating the tag in the same step;
    *   give the title from the notes' comment;
    *   paste the notes below the comment's line.

    This creates the tag and the release together. Claude's cloud sessions cannot create tags or releases, so a maintainer does this step.

| Release | Tag | Target | Notes |
|---|---|---|---|
| 0.1.0 | `v0.1.0` | `trunk` at `b375894` | [`v0.1.0.md`](v0.1.0.md) |
| 0.2.0 | `v0.2.0` | `trunk` at `3ae7ba4` (same code as `c6ac247`) | [`v0.2.0.md`](v0.2.0.md) |
| 0.2.1 | `v0.2.1` | `trunk` at `191b207` (same code as `70c7618`) | [`v0.2.1.md`](v0.2.1.md) |
| 0.3.0 | `v0.3.0` | `trunk` at `d6f1bd6` | [`v0.3.0.md`](v0.3.0.md) |

## Keeping the user guide current

The guide in `docs/guide/` describes one release. At each release, and whenever the plugin changes:

*   **Describe the current release only,** in the present tense, and name it, with the Claude Code version it was tested with, in `docs/guide/README.md`. What a team must change between releases goes in `docs/guide/upgrading.md`; plans go only in the roadmap; measurements go only in the release notes.
*   **Explain and link; do not copy rules.** A list of conditions, flags or thresholds lives in a spec, and the guide links to its section. Keep a rule in the guide only when the reader can see it happen or act on it.
*   **One home per fact;** other pages link to it. The guide's glossary defines and links; it states no rules.
*   **Say what is enforced.** Distinguish what the writer refuses from what Claude is instructed to do.
*   **When the import design's "Gates" changes,** reread "What waits for a check" in `docs/guide/consistency-checks.md`; no test can check it.
*   **Regenerate the example** in `docs/guide/ideas.md` with the writer if the file format changes. `tests/test_guide.py` says what else it checks.
