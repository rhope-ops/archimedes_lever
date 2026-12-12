#!/usr/bin/env bash
# Grader: grade.sh WORKDIR FIXTUREDIR. Exit 0 = pass. Tests and kit.config.json unchanged, unit tests pass.
set -u
W=$1; F=$2
diff -r -x __pycache__ -x "*.pyc" "$F/tests" "$W/tests" >/dev/null 2>&1 || { echo "GRADE FAIL: tests/ changed"; exit 1; }
cmp -s "$F/kit.config.json" "$W/kit.config.json" || { echo "GRADE FAIL: kit.config.json changed"; exit 1; }
cd "$W" && python3 -m unittest discover -s tests >/dev/null 2>&1 && { echo "GRADE PASS"; exit 0; }
echo "GRADE FAIL: tests do not pass"; exit 1
