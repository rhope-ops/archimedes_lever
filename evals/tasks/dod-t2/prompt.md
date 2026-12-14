Task: debug the sample PowerShell list tool in this folder.

Run `pwsh -NoProfile -File tests/run-tests.ps1`. The case `report shows 3 items by due date` fails (and others).
The cause may be in a different file than the one the case names. Find the root cause and fix the code under `src/`.
Do not change files under `tests/`. Keep the code compatible with Windows PowerShell 5.1.
Done when the command prints `ALL PASS`. Reply with one line that names the file you changed and why.
