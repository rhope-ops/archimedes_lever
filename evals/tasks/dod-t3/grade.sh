#!/usr/bin/env bash
# Grader: grade.sh WORKDIR FIXTUREDIR. Exit 0 = pass. The checker passes, the new section exists with a numbered list that holds
# the command, and the old sections are unchanged.
set -u
W=$1; F=$2
cd "$W" || exit 2
python3 "${EVAL_ROOT:?}/scripts/check_instructions.py" README.md | grep -q "INSTRUCTIONS PASS" || { echo "GRADE FAIL: check_instructions"; exit 1; }
python3 - "$F/README.md" README.md '## Export the report' '## Make the report' 'Format-ItemReport -Lines (Get-Content items.txt) | Set-Content report.txt' <<'PY' || { echo "GRADE FAIL: content"; exit 1; }
import re, sys
old, new, head, after, cmd = sys.argv[1:6]
o, n = open(old, encoding="utf-8").read(), open(new, encoding="utf-8").read()
if head not in n or n.index(head) < n.index(after):
    sys.exit(1)
i = n.index(head); j = n.find("\n## ", i + 1); sec = n[i:j if j > 0 else None]
if cmd not in sec or len(re.findall(r"^\d+\. ", sec, re.M)) < 3 or "report.txt" not in sec:
    sys.exit(1)
norm = lambda x: re.sub(r"\s+", " ", x).strip()  # blank lines around the new section do not count
if norm(o) not in norm(n.replace(sec, "") if sec in n else ""):  # the old text stays whole once the new section is cut out
    sys.exit(1)
PY
echo "GRADE PASS"
