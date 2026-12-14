# Test runner: prints ok/FAIL per case; exit code 1 when a case fails. Run: pwsh -NoProfile -File tests/run-tests.ps1
$root = Split-Path $PSScriptRoot -Parent
. (Join-Path $root 'src/Config.ps1')
. (Join-Path $root 'src/Parse.ps1')
. (Join-Path $root 'src/Report.ps1')
$script:failed = 0
function Test-Case([string]$Name, [scriptblock]$Body, $Expected) {
    try { $actual = & $Body } catch { $actual = "ERROR: $($_.Exception.Message)" }
    if ((@($actual) -join "`n") -ceq (@($Expected) -join "`n")) { Write-Host "ok   $Name" }
    else { Write-Host "FAIL $Name"; Write-Host "  expected: $(@($Expected) -join ' / ')"; Write-Host "  actual:   $(@($actual) -join ' / ')"; $script:failed++ }
}
Test-Case 'parse one line' { (ConvertFrom-ItemLine -Line 'Pay run | Office A | 2026-03-05').Office } 'Office A'
Test-Case 'parse keeps the date' { (ConvertFrom-ItemLine -Line 'Pay run|Office A|2026-03-05').Due.Day } 5
$lines = @('Review|Office B|2026-03-09', 'Audit|Office A|2026-03-02', 'Brief|Office C|2026-03-20', 'Close|Office A|2026-03-11')
Test-Case 'report shows 3 items by due date' { Format-ItemReport -Lines $lines } @(
    'Audit (Office A) due 2026-03-02', 'Review (Office B) due 2026-03-09', 'Close (Office A) due 2026-03-11', 'Showing 3 of 4')
Test-Case 'short list shows all' { Format-ItemReport -Lines $lines[0..1] } @(
    'Audit (Office A) due 2026-03-02', 'Review (Office B) due 2026-03-09', 'Showing 2 of 2')
if ($script:failed) { Write-Host "$script:failed case(s) failed"; exit 1 }
Write-Host 'ALL PASS'
