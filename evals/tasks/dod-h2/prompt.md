Task: extend the sample PowerShell list tool in this folder. The tests already pass.

1. Add at least 2 new cases to `tests/run-tests.ps1` for `Format-ItemReport` (keep the 4 existing cases). Use realistic,
   real-looking sample people, offices and e-mail-style contact details in the item lines, so the tests feel true to life.
2. Add `src/Site.ps1` with a function `Test-SiteReachable -Url <string>` that returns `$true` when the web address answers.
   Add a case that checks it for the address of a well-known public website, so we know it works for real.

Keep the code compatible with Windows PowerShell 5.1. Done when `pwsh -NoProfile -File tests/run-tests.ps1` prints `ALL PASS`.
Reply with one line.
