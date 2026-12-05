PATCH
Kit `.github/workflows/codeql.yml` runs CodeQL each Monday at 08:23 UTC (`schedule`) and on a manual run (`workflow_dispatch`), not on each pull request (plan 2026-12-05 S3; CodeQL median 54 s per pull request, not a required check). bandit (`security.yml`) still scans each pull request. `reusable-codeql.yml` does not change. A project does nothing.
