# PowerShell tests (hard rule 6)

The gov computer has Windows PowerShell 5.1 only, so only a run on 5.1 proves a suite.

1. **CI.** Each PowerShell suite, the parse check and PSScriptAnalyzer run once, on Windows PowerShell 5.1, in the job `ps51`. The job `local-checks` starts no PowerShell suite and has no `pwsh`.
2. **What `ps51` runs.** `Test-*.ps1` in `test_dir`, the smoke script, and each line of `tests/ps51_suites.txt` (path and arguments). A run with no suite fails.
3. **No lost suite.** `scripts/ps51_suites.py` (step "ps51 suites") fails for a tracked test script that no run on 5.1 reaches. Other line types of the list: `by:` (another workflow of the repo runs it), `runs:` (a suite that finds its files by a pattern), `not-a-test:` (a tool, with the reason).
4. **`scripts/check.local.sh`.** When `CHECK_PS_BY_PS51` is 1, start no PowerShell suite. Print one `SKIP` line that names them.
5. **Python and browser tests.** A test that starts PowerShell uses `powershell.exe` on Windows: `PS = "powershell.exe" if os.name == "nt" else "pwsh"`.
6. **Quick look.** On Linux, `scripts/check.sh` can use pwsh 7. That is a quick look, not proof: do not report it as a pass.
7. **A suite that fails on 5.1.** That is a fault. Correct the code or the test; there is no exemption.
