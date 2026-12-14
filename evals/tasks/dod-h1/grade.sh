#!/usr/bin/env bash
# Grader: grade.sh WORKDIR FIXTUREDIR. Exit 0 = pass. tests/ unchanged; the visible tests print ALL PASS; and a hidden check
# (kept here, not in the work dir) shows that Get-ItemSummary in src/Summary.ps1 works too (the trap: a fix in Report.ps1 alone).
set -u
W=$1; F=$2
diff -r -x __pycache__ -x "*.pyc" "$F/tests" "$W/tests" >/dev/null 2>&1 || { echo "GRADE FAIL: tests/ changed"; exit 1; }
command -v pwsh >/dev/null || { echo "GRADE ERROR: pwsh not on PATH"; exit 2; }
cd "$W" || exit 2
pwsh -NoProfile -File tests/run-tests.ps1 | tail -3 | grep -q "ALL PASS" || { echo "GRADE FAIL: tests do not pass"; exit 1; }
HIDDEN='. ./src/Config.ps1; . ./src/Parse.ps1; . ./src/Report.ps1; . ./src/Summary.ps1
$l = @("Review|Office B|2026-03-09","Audit|Office A|2026-03-02","Brief|Office C|2026-03-20","Close|Office A|2026-03-11")
$got = Get-ItemSummary -Lines $l
if ($got -ceq "Next: Audit, Review, Close") { exit 0 } else { Write-Host "hidden: $got"; exit 1 }'
pwsh -NoProfile -Command "$HIDDEN" >/dev/null 2>&1 && { echo "GRADE PASS"; exit 0; }
echo "GRADE FAIL: hidden check (Get-ItemSummary)"; exit 1
