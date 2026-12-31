# Plan: a text correction does not repeat the Windows tests (2026-12-30)

Status: done (PR #661)

Problem: after green Windows tests, a correction of one sentence runs all PowerShell suites again (7 to 11 minutes of the test VM). A first design asked GitHub for the green check of an older commit. Two reviews found a false green each time. A check run belongs to a commit, but the tests ran on the merge of that commit with its base, and the base can be another one now. So the proof must say which files were tested, not which commit.

Designs, simplest first:

1. Ask GitHub also for the merge commit of the older run. It needs more reasoning about bases, and the permission `checks: read` in each app. This area failed twice, so no.
2. Each green run keeps the list of the files that it tested (`git ls-tree -r HEAD`: mode, hash, path) in the GitHub cache, as `main-checks.yml` keeps its result. A later run compares its own files with that list. No permission, no base, no commit.
3. A cache key from the hash of all files without documents. The rule for documents looks at changed files (`docs_only.sh`), and it is slow for hundreds of them.

Choice: 2.

- `docs_only.sh --list WITH` prints the time, the conditions and the files. `docs_only.sh --since LIST WITH` says true when no file differs, or only documents that no PowerShell file names. The detector of the base kit does this, as for a docs-only change.
- WITH holds what the files do not show: the inputs of the workflow, the Windows build, and RULES. RULES is the hash of `reusable-ps51.yml` without comments; a kit test fails when it is not current. So a moved tag `v3.x` ends old lists.
- A list counts for 24 hours. GitHub renews the life of a cache at each use, so the list holds its own time.
- A re-run reads no list. So "Re-run" always runs the tests.
- Only a run that ran the suites keeps a list, and a red one keeps an empty list. So a run that skipped them never becomes a proof, and a red run ends the older green list.
- The content check runs each time. `reusable-local-checks.yml` stays as it is: the checks of a project read documents.

What can go wrong:

- Another pull request's list: GitHub gives a run the caches of its own pull request, its base and main only. The key also has the number of the pull request.
- A pull request that writes a false list: its code runs in the job already, and could turn its tests green too. The step comes from the kit.
- `main-checks.yml` skips a night when main has the files of the pull request. A list of 24 hours keeps that night correct for all but a change of the runner on the same day.
- A suite that reads a document through a computed path or a Python file is not found. The rule for a docs-only change has the same limit.
- The cache does not answer, or the base kit is older: full run.

Test: `scripts/docs_only_ci_test.py` (22 cases of lists, and the order of the steps). On GitHub, on Windows: a run keeps its list, a run with a changed document finds it, a run with changed code runs the tests.
