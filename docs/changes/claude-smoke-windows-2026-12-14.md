PATCH
The check_blocks self-test "a hook whose script is missing says so in one line and does not block" failed on Windows
machines with WSL (the windows-latest runner of the release smoke, run 49301689239). It ran the hooks with a bare
`bash`, and Windows looks in its system folder before PATH, so it started the WSL launcher
`C:\Windows\System32\bash.exe`, which fails when no Linux is installed. scripts/check_blocks.py now runs the hooks in
the bash on PATH by its full path (Git Bash on Windows), and a failing hook is named with its exit code and last line.
A new self-test case imitates the Windows lookup and fails with the old code.
The AGENTS.md cap line in that run is a soft warning that Linux gives too; it did not fail the run.
Projects: nothing to do; the next kit sync brings the fixed scripts/check_blocks.py.
