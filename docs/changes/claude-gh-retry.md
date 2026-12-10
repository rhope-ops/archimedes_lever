PATCH
`writer_check.sh` and `sync_fleet.sh` retry a GitHub 5xx or network error 3 times (`ghr`), then print the error. A failed call is no longer read as an empty answer: `sync_fleet.sh` stops that app ("cannot read open PRs") instead of taking it as "no open PR", and the writer check blocks the push with a WARN when it cannot read a PR's files, instead of skipping that PR in silence (2026-12-10: GitHub answered 503 for about a minute).
A project must: nothing; the next sync brings it.
