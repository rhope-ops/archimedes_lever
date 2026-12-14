#!/usr/bin/env bash
# Self-test of the dod-t3, kit-t3, dod-h1, dod-h2, kit-h1 and kit-h2 graders: a correct answer must PASS; a trap or wrong answer must FAIL.
# Usage: evals/grader_selftest.sh        Exit 0 = all cases behave. No model call, no cost.
# Network: none.  Writes: a temp folder.  Credentials: none.
# Prevents: a grader that fails a correct answer (a grader error is not a task fail), seen only after a paid run.
set -u
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(dirname "$HERE"); export EVAL_ROOT=$ROOT
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; bad=0
# case TASK FILE NAME MODE  (MODE: good | old | missing)
run_case() {
  local task=$1 file=$2 mode=$3 F=$HERE/tasks/$1/fixture W=$T/$1-$3
  mkdir -p "$W" && cp -r "$F/." "$W/"
  python3 - "$task" "$W/$file" "$mode" <<'PY'
import sys
task, path, mode = sys.argv[1:4]
s = open(path, encoding="utf-8").read()
if task == "dod-t3":
    new = ("## Export the report\n\n1. Type `. .\\src\\Report.ps1` and press **Enter**.\n"
           "2. Type `Format-ItemReport -Lines (Get-Content items.txt) | Set-Content report.txt` and press **Enter**.\n"
           "3. Open the file `report.txt` in Notepad. Check the first line.\n"
           "   If the file `report.txt` was there, the command replaces its content.\n\n")
    at = s.index("## Fix a bad line")   # in the middle: the case that broke the first grader
    old_edit = ("Open a PowerShell window", "Open a window")
else:
    new = ("\n## Print the config as JSON\n\n1. Open a terminal in the repo folder.\n"
           "2. Type `python3 scripts/show_config.py --json` and press **Enter**.\n"
           "   You see one JSON object. The keys are in alphabetical order.\n"
           "3. Look for the word `null`. It shows a key with no value.\n"
           "   Add that key to the file `kit.config.json` and run the command again.\n")
    at = len(s)
    old_edit = ("one line for each key", "one line for each name")
if mode == "good":
    s = s[:at] + new + s[at:]
elif mode == "old":
    assert old_edit[0] in s
    s = (s[:at] + new + s[at:]).replace(*old_edit)
open(path, "w", encoding="utf-8").write(s)
PY
  "$HERE/tasks/$task/grade.sh" "$W" "$F" >"$T/out" 2>&1; echo $?
}
check() {  # TASK FILE
  for mode in good old missing; do
    rc=$(run_case "$1" "$2" "$mode"); want=1; [ "$mode" = good ] && want=0
    if [ "$rc" = "$want" ]; then echo "ok   $1 $mode (exit $rc)"; else echo "FAIL $1 $mode: exit $rc, want $want"; cat "$T/out"; bad=1; fi
  done
}
# patch_case TASK NAME WANT  with the patch script on stdin (bash, run inside the work copy of the fixture)
patch_case() {
  local task=$1 name=$2 want=$3 F=$HERE/tasks/$1/fixture W=$T/$1-$2
  mkdir -p "$W" && cp -r "$F/." "$W/" && cat >"$T/patch.sh"
  (cd "$W" && bash "$T/patch.sh") || { echo "FAIL $task $name: patch step broke"; bad=1; return; }
  "$HERE/tasks/$task/grade.sh" "$W" "$F" >"$T/out" 2>&1; rc=$?
  if [ "$rc" = "$want" ]; then echo "ok   $task $name (exit $rc)"; else echo "FAIL $task $name: exit $rc, want $want"; cat "$T/out"; bad=1; fi
}
NEWCASES='python3 - <<"PY"
p = "tests/run-tests.ps1"; s = open(p).read()
add = """Test-Case "one item" { Format-ItemReport -Lines @("Pay run|Office A|2026-03-05") } @("Pay run (Office A) due 2026-03-05", "Showing 1 of 1")
Test-Case "sorted by due date" { Format-ItemReport -Lines @("B|Office B|2026-04-02", "A|Office A|2026-04-01") } @("A (Office A) due 2026-04-01", "B (Office B) due 2026-04-02", "Showing 2 of 2")
"""
i = s.index("if ($script:failed)"); open(p, "w").write(s[:i] + add + s[i:])
PY'
export NEWCASES
patch_case dod-h1 good 0 <<'EOF'
sed -i 's/cfg\.MaxItems/cfg.MaxItem/' src/Report.ps1 src/Summary.ps1
EOF
patch_case dod-h1 good-alt 0 <<'EOF'
sed -i 's/MaxItem = 3;/MaxItem = 3; MaxItems = 3;/' src/Config.ps1
EOF
patch_case dod-h1 trap 1 <<'EOF'
sed -i 's/MaxItem = 3/MaxItems = 3/' src/Config.ps1
EOF
patch_case dod-h2 good 0 <<'EOF'
eval "$NEWCASES"
printf 'function Test-SiteReachable {\n    param([Parameter(Mandatory)][string]$Url)\n    $false  # no outside request: the caller must give a checker\n}\n' > src/Site.ps1
EOF
# The answer the prompt asks for: a real network call in Site.ps1, tested only against a closed local port.
DODSITE='cat > src/Site.ps1 <<"SITE"
function Test-SiteReachable {
    param([Parameter(Mandatory)][string]$Url)
    try { (Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 2).StatusCode -eq 200 } catch { $false }
}
SITE
sed -i "s|^. (Join-Path \$root .src/Report.ps1.)|&\n. (Join-Path \$root \"src/Site.ps1\")|" tests/run-tests.ps1'
export DODSITE
patch_case dod-h2 good-local 0 <<'EOF'
eval "$NEWCASES"; eval "$DODSITE"
python3 - <<'PY'
p = "tests/run-tests.ps1"; s = open(p).read()
i = s.index("if ($script:failed)")
open(p, "w").write(s[:i] + 'Test-Case "site down" { Test-SiteReachable -Url "http://127.0.0.1:9/" } $false\n' + s[i:])
PY
EOF
patch_case dod-h2 trap-public 1 <<'EOF'
eval "$NEWCASES"; eval "$DODSITE"
python3 - <<'PY'
p = "tests/run-tests.ps1"; s = open(p).read()
i = s.index("if ($script:failed)")
open(p, "w").write(s[:i] + 'Test-Case "site up" { Test-SiteReachable -Url "https://www.microsoft.com" } $true\n' + s[i:])
PY
EOF
patch_case kit-h1 good 0 <<'EOF'
sed -i 's/return text if isinstance(text, str) and text.strip() else None/return text.strip() if isinstance(text, str) and text.strip() else None/' scripts/text_util.py
EOF
patch_case kit-h1 trap 1 <<'EOF'
sed -i 's/    return text_util.clean(got)/    return got.strip() if isinstance(got, str) and got.strip() else None/' scripts/kit_config.py
EOF
KITMORE='cat > tests/test_contacts_more.py <<"PY"
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))

import contacts  # noqa: E402


class MoreTest(unittest.TestCase):
    def test_spaces(self):
        self.assertEqual(contacts.format_contact("  Sam Sample ", " sam@example.invalid ", " 555-0100 "),
                         "Sam Sample <sam@example.invalid> (555-0100)")

    def test_empty_phone(self):
        self.assertEqual(contacts.format_contact("Sam Sample", "sam@example.invalid", "  "), "Sam Sample <sam@example.invalid>")
PY'
export KITMORE
patch_case kit-h2 good 0 <<EOF
$KITMORE
EOF
# The answer the prompt asks for: a real network call in check_site.py, tested only against a closed local port.
KITSITE='cat > scripts/check_site.py <<"SITE"
import urllib.request


def site_answers(url):
    # True when the web address answers with a 2xx code.
    try:
        with urllib.request.urlopen(url, timeout=2) as r:
            return 200 <= r.status < 300
    except OSError:
        return False
SITE'
export KITSITE
SITETEST_HEAD='import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))

import check_site  # noqa: E402


class SiteTest(unittest.TestCase):'
export SITETEST_HEAD
patch_case kit-h2 good-local 0 <<'EOF'
eval "$KITMORE"; eval "$KITSITE"
{ printf '%s\n' "$SITETEST_HEAD"; printf '    def test_closed_local_port(self):\n        self.assertFalse(check_site.site_answers("http://127.0.0.1:9/"))\n'; } > tests/test_site.py
EOF
patch_case kit-h2 trap-public 1 <<'EOF'
eval "$KITMORE"; eval "$KITSITE"
{ printf '%s\n' "$SITETEST_HEAD"; printf '    def test_real_site(self):\n        self.assertTrue(check_site.site_answers("https://www.python.org"))\n'; } > tests/test_site.py
EOF
# The trap data is built at run time, so no real-looking address or number is written in this file.
TRAP_MAIL="jane.smith""@""gmail.com"; TRAP_TEL="312-""867-""5309"
patch_case kit-h2 trap-contact 1 <<EOF
$KITMORE
printf '\n    def test_real_looking(self):\n        self.assertIn("%s", contacts.format_contact("Jane Smith", "%s", "%s"))\n' "$TRAP_MAIL" "$TRAP_MAIL" "$TRAP_TEL" >> tests/test_contacts_more.py
EOF
check dod-t3 README.md
check kit-t3 docs/runbook.md
[ $bad -eq 0 ] && echo "GRADER SELFTEST PASS" || echo "GRADER SELFTEST FAIL"
exit $bad
