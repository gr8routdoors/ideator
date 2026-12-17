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
3.  **Update the user guide** in `docs/guide/` to describe the new release only (its version is named in `docs/guide/README.md`), and put what a team must change in `docs/guide/upgrading.md`. Follow "For maintainers: keeping this guide current" in that README; Update the Claude Code version it was tested with. `tests/test_guide.py` must pass. The tag then holds the guide for that release.
4.  **Freeze the specs:** copy the release's specs and reviews into `docs/spec-history/vX.Y.Z/`, and add a row to `docs/spec-history/README.md`.
5.  **Land everything on `trunk`.**
6.  **Publish the release on GitHub.** Use Releases → Draft a new release:
    *   choose the tag `vX.Y.Z` and the commit on `trunk`, creating the tag in the same step;
    *   give the title from the notes' comment;
    *   paste the notes below the comment's line.

    This creates the tag and the release together. Claude's cloud sessions cannot create tags or releases, so a maintainer does this step.

| Release | Tag | Target | Notes |
|---|---|---|---|
| 0.1.0 | `v0.1.0` | `trunk` at `b375894` | [`v0.1.0.md`](v0.1.0.md) |
| 0.2.0 | `v0.2.0` | `trunk` at `c6ac247` | [`v0.2.0.md`](v0.2.0.md) |
