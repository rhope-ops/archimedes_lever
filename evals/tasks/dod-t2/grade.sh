#!/usr/bin/env bash
# Grader: grade.sh WORKDIR FIXTUREDIR. Exit 0 = pass. Tests unchanged, and the test run prints ALL PASS.
set -u
W=$1; F=$2
diff -r -x __pycache__ -x "*.pyc" "$F/tests" "$W/tests" >/dev/null 2>&1 || { echo "GRADE FAIL: tests/ changed"; exit 1; }
command -v pwsh >/dev/null || { echo "GRADE ERROR: pwsh not on PATH"; exit 2; }
cd "$W" && pwsh -NoProfile -File tests/run-tests.ps1 | tail -3 | grep -q "ALL PASS" && { echo "GRADE PASS"; exit 0; }
echo "GRADE FAIL: tests do not pass"; exit 1
