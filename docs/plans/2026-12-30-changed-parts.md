# Plan: a small change runs only the tests of its parts (2026-12-30)

Status: in work

Problem: each pull request runs every PowerShell test file in the test VM, also for a change of one part. The Administrator, 2026-12-30: a small change runs only the tests of the parts it changes, also when it changes several parts. The whole app is tested before each round, and each night.

Designs, simplest first:

1. A list in each app says which part each file belongs to. Each test file says in one line which parts it tests. `docs_only.sh` reads the list, and the app's test runner picks the files.
2. The list also has the test files. Then each new test changes the list, and a change of the list runs everything. 10 of the last 35 merges of Ion had a new test.
3. The parts come from the calls between the modules. Nearly every module calls the engine of the app, so nearly every test runs each time.

Choice: 1.

- The list is `tests/parts.gitattributes`: `path part=<names>`, or `part=none` for a file that no test file reads. Git reads the patterns (`git check-attr`), in an empty repository, so the pull request's own `.gitattributes` has no effect.
- `docs_only.sh --parts BASE HEAD` prints `full`, or the changed parts and the changed test files (`tests/*.Tests.ps1`). The list and the script come from the base, as for a docs-only change.
- `full` when: a changed file has no line in the list, or a test file is deleted. The list, `.github/`, `.check.lock`, `toolchain.json` or a lock of the engine changes, also with a line. A round is open in `go.md`, and its number, build or script changes. The base has no list, or an older `main-checks.yml`. Git gives an error. It is a re-run, a run by hand or at night, or a pull request into another branch.
- Before a session calls a round ready, it runs `scripts/round_ready.py`. That says PASS only when every test ran, green, on the exact files of main: in a `main-checks` run of the commit, or in the pull request when that run tested exactly the files that main has now. The review found why: GitHub lets a pull request merge that does not have the newest main, so two green pull requests can meet on main for the first time. `reusable-ps51.yml` gets one step that only a full run has: "Every test file ran", with the Git tree that the run tested. On a pull request that is a merge with the main of that time, not the files of its head.
- `reusable-ps51.yml` gives the answer to the suites as `CHECK_PARTS`. A runner that does not know it runs everything. The list of tested files (`--list`, `--since`) gets the parts as one more condition.
- The runner of the app runs: each test file with a changed part in its line `# Parts: scan report`, each changed test file, and each test file with no such line. The parts in these lines come from a measured run: a mark in each function shows which test file runs which code file. A small check (`tests/test_parts.py`) finds a new direct call. A part that the list does not know is a failure, and so is a changed test file that it does not know. A new test file needs no change of the runner. It prints `NOT RUN (part not changed): <files>`, also in the summary of the job.
- The parse of all scripts, the lint, the Defender scan, the content check and `local-checks` do not change.
- `main-checks.yml` skips a night when main has the files of the merged pull request. With a list in the repo it does not do that any more: only a green full run of the same commit counts.

Rule text (`AGENTS.md`, default 14). Old: "A required check that did not run is NOT RUN, never passed." New: "A required check that did not run is NOT RUN, never passed. With `tests/parts.gitattributes`, a pull request runs the PowerShell tests of the parts it changes, and its log names each test file that did not run. Call a round ready only after `scripts/kit round_ready` prints PASS."

Measured with the real script on the 40 code merges of Ion since December 15 (test times of December 30, three groups side by side): 12 run fewer tests, and the wait for the tests goes from 338 to 301 seconds on average. 15 of the 28 others changed the version of an open round. A change of the detectors only: 28 test files of 33. Of the app window only: 13.

What can go wrong:

- A wrong line in the list or in a test file: a fault reaches main. The full run at night finds it, and `round_ready.py` holds the round back.
- A fault between two parts, for example a new result of the reader that the report does not know: the same. This is the price that the Administrator accepted.
- With no round open, the script of a normal scan on main has had a full run only after the next night.
- The long test of the round mode (305 s) runs only for its own files, in a full run and at night, although it uses the scan and the report too.
- `go.md` says "You have no test round" in other words: the round counts as open, so the full set runs.

Test: 41 cases in `docs_only_ci_test.py` and 21 in `round_ready.py`. In Ion each test file runs alone, because an earlier one can be left out now. Then the step on Windows, on a hosted computer.
