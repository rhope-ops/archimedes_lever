#!/usr/bin/env bash
# Kit lint runner (T1 of the v89 plan, rhope-ops/anax docs/plans/2026-12-17-v89-unification.md): one PowerShell lint for
# the fleet. A parser pass (a parse error is a finding) and PSScriptAnalyzer with the synced PSScriptAnalyzerSettings.psd1
# (repo root; Windows PowerShell 5.1 syntax, commands and types). The settings file is required: without it the lint stops.
# Usage: scripts/ps_lint.sh [PATH...]   PATH: a .ps1/.psm1 file, or a folder (every .ps1/.psm1 below it).
#        No PATH: every tracked .ps1 and .psm1 file (git ls-files).
#        scripts/ps_lint.sh --test      self-test: a planted finding and a parse error FAIL, a clean file PASSes.
# Pass = last line "LINT findings=0"; exit 1 on any finding, on 0 files, or when pwsh or PSScriptAnalyzer is missing.
# Needs: pwsh 7 and PSScriptAnalyzer 1.23.0, in the module path or at $PSSA (default /opt/psmods/PSScriptAnalyzer/PSScriptAnalyzer.psd1).
# Prevents: a PowerShell file that does not parse, or that breaks a PSScriptAnalyzer rule for Windows PowerShell 5.1, reaching main.
# Synced to each app. The name is not lint.sh, because anax and kanon own a scripts/lint.sh with their own list of files.
# Such a script builds or lists its files and calls this one. The ps51 job of an app does not need it: it lints on its own.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
PSSA="${PSSA:-/opt/psmods/PSScriptAnalyzer/PSScriptAnalyzer.psd1}"; export PSSA
export POWERSHELL_TELEMETRY_OPTOUT=1 POWERSHELL_UPDATECHECK=Off  # pwsh 7 calls a public host at start (as check.sh sets it)

# lint: run the parser pass and PSScriptAnalyzer on the paths.
lint() {   # $1 settings file; $2.. paths; prints the table and the LINT lines; returns 1 on a finding
  local settings=$1; shift
  # Windows: Windows PowerShell 5.1, the version of the gov computer; elsewhere pwsh 7 (a quick look).
  local ps=pwsh; [ "${OS:-}" = Windows_NT ] && ps=powershell.exe
  command -v "$ps" > /dev/null || { echo "LINT FAIL: $ps is missing"; return 1; }
  [ -f "$settings" ] || { echo "LINT FAIL: no $settings (the kit sync writes it)"; return 1; }
  LINT_SETTINGS=$settings LINT_PATHS="$(printf '%s\n' "$@")" "$ps" -NoProfile -NonInteractive -Command '
$ErrorActionPreference = "Stop"
# The same choice as the check.sh gate: the $PSSA file when it is 1.23.0, else 1.23.0 from the module path.
if ((Test-Path -LiteralPath $env:PSSA) -and "$((Import-PowerShellDataFile -LiteralPath $env:PSSA).ModuleVersion)" -eq "1.23.0") { Import-Module $env:PSSA }
else { Import-Module PSScriptAnalyzer -RequiredVersion 1.23.0 -ErrorAction SilentlyContinue }
if (-not (Get-Command Invoke-ScriptAnalyzer -ErrorAction SilentlyContinue)) { "LINT FAIL: PSScriptAnalyzer is not installed (set PSSA or install the module)"; exit 1 }
# One version for the fleet (the ps51 workflow hashes the same 1.23.0 files): another version has other rules.
$v = (Get-Command Invoke-ScriptAnalyzer).Module.Version
if ("$v" -ne "1.23.0") { "LINT FAIL: PSScriptAnalyzer $v is loaded; the fleet uses 1.23.0"; exit 1 }
$paths = @($env:LINT_PATHS -split "`n" | Where-Object { $_ })
foreach ($p in $paths) { if (-not (Test-Path -LiteralPath $p)) { "LINT FAIL: no such path: $p"; exit 1 } }
$files = @(foreach ($p in $paths) {
  if (Test-Path -LiteralPath $p -PathType Container) { Get-ChildItem -LiteralPath $p -Recurse -File -Include *.ps1, *.psm1 }
  else { Get-Item -LiteralPath $p }
})
if ($files.Count -eq 0) { "LINT FAIL: no .ps1 or .psm1 file to lint"; exit 1 }
$all = foreach ($f in $files) {
  $t = $null; $e = $null
  [void][System.Management.Automation.Language.Parser]::ParseFile($f.FullName, [ref]$t, [ref]$e)
  # A file that does not parse gets its parse errors only (PSScriptAnalyzer would report the same errors again).
  if (@($e).Count -gt 0) { foreach ($x in $e) { [pscustomobject]@{ RuleName = "ParseError"; Severity = "Error"; ScriptName = $f.Name; Line = $x.Extent.StartLineNumber; Message = $x.Message } } }
  else { Invoke-ScriptAnalyzer -Path $f.FullName -Settings $env:LINT_SETTINGS }
}
if (@($all).Count -gt 0) { $all | Format-Table RuleName, Severity, ScriptName, Line, Message -AutoSize -Wrap | Out-String -Width 220 }
"LINT files=" + $files.Count
"LINT findings=" + @($all).Count
if (@($all).Count -gt 0) { exit 1 }
'
}

if [ "${1:-}" = --test ]; then
  t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
  if command -v cygpath > /dev/null; then t=$(cygpath -m "$t"); fi  # Windows: powershell.exe needs C:/..., not /tmp/...
  printf 'function Get-Thing {\n    param([string]$Name)\n    return "x$Name"\n}\n' > "$t/clean.ps1"
  printf 'function Get-Thing {\n    param([string]$Text)\n    Invoke-Expression $Text\n}\n' > "$t/finding.ps1"
  printf 'function Get-Thing {\n    param([string]$Name\n}\n' > "$t/parse.ps1"
  fail=0
  # check: run lint on the paths and compare its exit code and last line with the expected ones.
  check() {   # $1 name, $2 expected exit (0 or 1), $3 expected last line, $4.. paths
    local name=$1 want=$2 last=$3 out rc; shift 3
    set +e; out=$(lint PSScriptAnalyzerSettings.psd1 "$@" 2>&1 | tr -d '\r'); rc=$?; set -e  # Windows pwsh: CRLF; pipefail gives lint's exit
    [ "$rc" -ne 0 ] && rc=1
    if [ "$rc" = "$want" ] && [ "$(printf '%s\n' "$out" | tail -1)" = "$last" ]; then echo "PASS  $name"
    else echo "FAIL  $name (exit $rc, want $want; last line: $(printf '%s\n' "$out" | tail -1))"; fail=1; fi
  }
  check "a clean file passes" 0 "LINT findings=0" "$t/clean.ps1"
  check "an Invoke-Expression finding fails" 1 "LINT findings=1" "$t/finding.ps1"
  check "a parse error fails" 1 "LINT findings=1" "$t/parse.ps1"
  check "a folder lints every file below it" 1 "LINT findings=2" "$t"
  check "a missing path fails and names it" 1 "LINT FAIL: no such path: $t/none.ps1" "$t/none.ps1"
  check "an empty folder fails (0 files)" 1 "LINT FAIL: no .ps1 or .psm1 file to lint" "$(mktemp -d -p "$t")"
  set +e; out=$(lint "$t/none.psd1" "$t/clean.ps1" 2>&1 | tr -d '\r'); rc=$?; set -e
  if [ "$rc" -ne 0 ] && [ "$out" = "LINT FAIL: no $t/none.psd1 (the kit sync writes it)" ]; then echo "PASS  a missing settings file fails"
  else echo "FAIL  a missing settings file fails (exit $rc: $out)"; fail=1; fi
  [ "$fail" = 0 ] && echo "lint self-test PASS" || { echo "lint self-test FAIL"; exit 1; }
  exit 0
fi

if [ $# -eq 0 ]; then
  mapfile -t paths < <(git ls-files '*.ps1' '*.psm1')
  [ ${#paths[@]} -gt 0 ] || { echo "LINT FAIL: no tracked .ps1 or .psm1 file"; exit 1; }
  set -- "${paths[@]}"
fi
lint PSScriptAnalyzerSettings.psd1 "$@"
