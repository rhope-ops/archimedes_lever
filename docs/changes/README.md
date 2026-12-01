# Change notes

Purpose: each kit pull request that is not a release adds one note here. The release collects the notes.

A note is a file named `<branch>.md`. Replace each `/` in the branch name with `-`. Example: the branch `claude/kind-curie` gives `claude-kind-curie.md`.

- Line 1 is `MAJOR`, `MINOR` or `PATCH`.
- The next lines say what changed.
- The last lines say what a project must do. If a project must do nothing, write that.

Do not change `KIT_VERSION` or `docs/CHANGELOG.md` in a pull request that is not a release.
