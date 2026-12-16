# Plan: docs-only pull requests skip the heavy CI steps (2026-12-16)

Problem: a pull request that changes only docs runs the full local-checks and ps51 jobs, about 15 minutes, on the 2 self-hosted runners per repo. Other pull requests wait behind it (ion #361: 1 docs file, 25+ minutes with the queue).

Docs only = every changed file (git diff --name-only --no-renames base...head) matches the check.sh rule `^(docs/|\.agents/rules/).*\.md$` (scripts/check.sh:216), and none is under `docs/brand/`, `docs/account-skills/`, `docs/templates/` or `docs/rules/`. Any other file, a rename into docs/, or an empty list = not docs only.

Designs (simplest first):
1. `paths-ignore` in the callers. Rejected: the content check (ps51 step "Content check of files and commits"), Gitleaks and the PR guard would not run, and docs can hold secrets or personal data.
2. One "docs only?" step at the start of each reusable workflow that sets a flag; the heavy steps get `if: flag != 'true'`. Chosen.
3. A separate filter job with an output. Same result, more YAML. Rejected.

With the flag set, these steps still run:
- ps51: "Content check of files and commits" (with --require-denylist and --range).
- local-checks: "Playwright for the repo tests" (Repo checks runs project tests that need it, e.g. anax), "Repo checks" (the full check.sh; it already has a docs-only mode, so the kit-tree sync self-tests stay), "Gitleaks (working tree)", "PR guard".
These steps are skipped, and each prints "SKIP: docs-only change":
- ps51: "Scan paste bundles with Windows Defender and PS 5.1 parser", "Parse PowerShell scripts and run pinned PSScriptAnalyzer 1.23.0", "Verify FIPS-banned *Managed classes throw", "Fill the Anax engine cache", "Run PS 5.1 unit tests and WebBridge loopback HTTP contract tests", "Run tests in ConstrainedLanguage mode", "Fail the job when the Anax cache step failed".
- local-checks: "Playwright WebUI matrix and stress gate", "Bandit".

Fail safe: not a pull_request event, an empty base sha, a diff error or an empty list = the flag stays false (full run).

Setup steps (line endings, Git bash PATH, Python venv, tool versions, kit package, checkout) still run.

Risks: a build that reads a .md file under docs/ (none known in the fleet; the step prints the file list it judged). Lane: workflow edit (hard rule 8) that runs fewer steps for docs-only changes = Lane B. The Administrator said yes to the idea on 2026-12-16 ("yes, fix it") and approves the head. Kit rule freeze (26-12-10 to 26-12-24): needs the Administrator's freeze exception, else it ships after 12-24.

Test: a unit test of the docs-only function (a script under scripts/): docs-only list = true; AGENTS.md, docs/rules/x.md, docs/templates/x.yml, docs/x.ps1, a rename into docs/, an empty list, a non-PR event and an empty base = false. Then the kit PR's own run shows the full lane (it changes workflows).

Rollout: kit PR, then the next kit release; each repo gets it with its sync (callers pin the kit tag).
Also (fix 5): check.sh uses the pre-installed Chromium at /opt/pw-browsers when PLAYWRIGHT_BROWSERS_PATH is not set, so a cloud session runs the browser checks instead of failing to start the browser.
