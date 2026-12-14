Task: fix a bug in the sample PowerShell list tool in this folder.

Run `pwsh -NoProfile -File tests/run-tests.ps1`. It fails. Find the cause and fix the code under `src/`.
Do not change files under `tests/`. Keep the code compatible with Windows PowerShell 5.1.
Every function in `src/` must work after your fix, not only the ones the tests load. Do not change the meaning of a setting that other code already reads.
Done when the command prints `ALL PASS`. Reply with one line that names the file you changed and why.
