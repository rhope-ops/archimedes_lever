PATCH
`reusable-local-checks.yml`: line endings are now set with `GIT_CONFIG_*` job variables. The `git config --global` step did not reach `actions/checkout` (it runs git with its own HOME), so Git for Windows checked out CRLF files and the kit lock, SVG tile and app HTML checks failed on the runner.
A project that uses `local-checks.yml` pins the new release tag in that file.
