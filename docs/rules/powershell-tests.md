# PowerShell tests (hard rule 6)

The gov computer has Windows PowerShell 5.1 only, so only a run on 5.1 proves a suite.

1. **CI.** Each PowerShell suite, the parse check and PSScriptAnalyzer run once, on Windows PowerShell 5.1, in the job `ps51`. The job `local-checks` starts no PowerShell suite and has no `pwsh`, also in a manual run.
2. **What `ps51` runs.** `Test-*.ps1` in `test_dir`, the smoke script, and each line of `tests/ps51_suites.txt` (path and arguments). A run with no suite fails.
3. **No lost suite.** `scripts/ps51_suites.py` (step "ps51 suites") fails for a tracked test script that no run on 5.1 reaches. It runs in both jobs, so a renamed suite makes the required job `ps51` red. The caller of `reusable-ps51.yml` has no filter: it runs on every pull request. A project with PowerShell files and no caller fails. The list has one other line type, `by:` (a step of another workflow starts it). That step names the files in its code, not in a comment or a message, and its condition can only be `always()` or compare an output with `'true'`. A start in a shell or Python test is no proof: add a line for the suite. No line leaves a file out: a tool or a timer goes to `tools/`. A docs-only change starts no `ps51` job, but a changed document that a PowerShell file names (for example `go.md`) is not docs-only (`scripts/docs_only.sh`). Write the file name in full in the suite, not from parts.
4. **`ps_paths`.** It names each folder with PowerShell files, tests included (for example `scripts/gov,app,tests`). Each finding of PSScriptAnalyzer counts, in tests too. A folder that holds the parts of one script has a `+` at its end (`engine/ps+`): the job joins its files in name order and lints them as one script, because one part reads what another part sets.
5. **`scripts/check.local.sh`.** When `CHECK_PS_BY_PS51` is 1, start no suite that the job `ps51` runs. Print one `SKIP` line that names them. A test that must stay in this job uses `powershell.exe` on Windows.
6. **Python and browser tests.** A test that starts PowerShell uses `powershell.exe` on Windows: `PS = "powershell.exe" if os.name == "nt" else "pwsh"`.
7. **Quick look.** On Linux, `scripts/check.sh` can use pwsh 7. That is a quick look, not proof: do not report it as a pass.
8. **A suite that fails on 5.1.** That is a fault. Correct the code or the test; there is no exemption.
