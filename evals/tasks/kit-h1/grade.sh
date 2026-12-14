#!/usr/bin/env bash
# Grader: grade.sh WORKDIR FIXTUREDIR. Exit 0 = pass. Tests and kit.config.json unchanged, unit tests pass, and a hidden check
# (kept here, not in the work dir) shows that scripts/check_addr.py and scripts/label.py work too (the trap: a fix in kit_config.py alone leaves the shared helper text_util.clean wrong for label.py).
set -u
W=$1; F=$2
diff -r -x __pycache__ -x "*.pyc" "$F/tests" "$W/tests" >/dev/null 2>&1 || { echo "GRADE FAIL: tests/ changed"; exit 1; }
cmp -s "$F/kit.config.json" "$W/kit.config.json" || { echo "GRADE FAIL: kit.config.json changed"; exit 1; }
cd "$W" || exit 2
python3 -B -m unittest discover -s tests >/dev/null 2>&1 || { echo "GRADE FAIL: tests do not pass"; exit 1; }
python3 -B - <<'PY' >/dev/null 2>&1 && { echo "GRADE PASS"; exit 0; }
import sys
sys.path.insert(0, "scripts")
import check_addr
import label
sys.exit(0 if check_addr.fleet_is_https() is True and label.make_label("  fleet ") == "FLEET" else 1)
PY
echo "GRADE FAIL: hidden check (check_addr.py, label.py)"; exit 1
