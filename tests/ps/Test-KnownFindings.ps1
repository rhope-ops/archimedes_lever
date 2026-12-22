<#
.SYNOPSIS
  Tests the "known:" lines of tests/ps51_suites.txt, with the lines of reusable-ps51.yml that read them.
.DESCRIPTION
  Prevents: old findings of one rule that hide a new finding, another rule or another folder.
  Network: none. Writes: none. Credentials: none.
#>
$ErrorActionPreference = 'Stop'
$job = [IO.File]::ReadAllText((Join-Path $PSScriptRoot '../../.github/workflows/reusable-ps51.yml'))
$part = [regex]::Match($job, '(?s)# known findings: begin[^\n]*\n(.*?)# known findings: end').Groups[1].Value
if (-not $part) { Write-Output 'FAIL reusable-ps51.yml has no part "known findings"'; exit 1 }
$rule = [scriptblock]::Create("param(`$listText, `$issues) `$fail = 0`n$part`n`$fail")

<# .SYNOPSIS Make one finding of the analyzer. #>
function New-Issue([string]$File, [string]$Rule) { [pscustomobject]@{ File = $File; Line = 1; Rule = $Rule; Text = 'text' } }

$line = 'known: tests/ps PSRuleA 2 old test code'
$a = New-Issue 'tests/ps/a.ps1' 'PSRuleA'
$cases = @(
  @('no line: each finding is red', @(), @($a), 1),
  @('the known number passes', @($line), @($a, $a), 0),
  @('one more is red', @($line), @($a, $a, $a), 1),
  @('one fewer passes and asks for the lower number', @($line), @($a), 0),
  @('no finding left passes', @($line), @(), 0),
  @('another rule in the folder is red', @($line), @($a, $a, (New-Issue 'tests/ps/a.ps1' 'PSRuleB')), 1),
  @('the rule in another folder is red', @($line), @($a, $a, (New-Issue 'tests/psx/a.ps1' 'PSRuleA')), 1),
  @('a line for product code does not count', @('known: scripts/gov PSRuleA 9 old code'), @((New-Issue 'scripts/gov/a.ps1' 'PSRuleA')), 1),
  @('a line with no reason does not count', @('known: tests/ps PSRuleA 2'), @($a), 1)
)
$bad = 0
foreach ($c in $cases) {
  $text = @(& $rule $c[1] $c[2] 6>&1)
  $got = [int]$text[-1]
  $asks = [bool](@($text) -match 'write \d+ in tests/ps51_suites.txt')
  if ($got -eq $c[3] -and $asks -eq ($c[0] -match 'fewer|left')) { Write-Output "ok   $($c[0])" } else { $bad++; Write-Output "FAIL $($c[0]): got $got, asks $asks" }
}
Write-Output "KNOWN FINDINGS pass=$($cases.Count - $bad) fail=$bad"
if ($bad) { exit 1 }
