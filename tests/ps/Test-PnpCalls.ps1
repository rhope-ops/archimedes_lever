<#
.SYNOPSIS
  Tests scripts/Find-PnPCallFault.ps1: each planted fault gives its finding, and correct calls give none.
.DESCRIPTION
  Prevents: a check that lets through a PnP call that always stops on the gov computer, or a permanent delete with no reason.
  Network: none. Writes: a temporary folder. Credentials: none.
#>
Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'
$check = Join-Path (Split-Path -Parent (Split-Path -Parent $PSScriptRoot)) 'scripts/Find-PnPCallFault.ps1'
$engine = (Get-Process -Id $PID).Path
$dir = Join-Path ([IO.Path]::GetTempPath()) ('pnp-' + [guid]::NewGuid().ToString('N'))
[void](New-Item -ItemType Directory -Path $dir)
$cases = @(
  @('a correct call', "Get-PnPListItem -List 'A' -PageSize 500", ''),
  @('an alias of a parameter and a short form', "Get-PnPList -Id 'A'; Get-PnPListItem -List A -PageS 5", ''),
  @('an unknown parameter', "Invoke-PnPSPRestMethod -Url '/x' -AdditionalHeaders @{}", 'PNP-PARAM'),
  @('an unknown command', 'Get-PnPNothing -List A', 'PNP-COMMAND'),
  @('a function of the repo with a PnP name', 'function Get-PnPOwn { }; Get-PnPOwn -Any 1', ''),
  @('two parameter sets in one call', "Get-PnPListItem -List A -Id 3 -Query '<View/>'", 'PNP-SET'),
  @('a missing mandatory parameter', 'Set-PnPListPermission -Identity A -AddRole Read', 'PNP-SET'),
  @('a splat with a wrong key', '$p = @{ List = "A"; Wrong = 1 }; Get-PnPListItem @p', 'PNP-PARAM'),
  @('a splat with a key that is added later', '$p = @{ List = "A" }; $p.Wrong = 1; Get-PnPListItem @p', 'PNP-PARAM'),
  @('a splat that cannot be read', 'function F($p) { Get-PnPListItem @p }', 'NOT'),
  @('a call in script text', '$t = ''Invoke-PnPSPRestMethod -Url "/x" -Header $h''', 'PNP-PARAM'),
  @('a remove with -Recycle', 'Remove-PnPListItem -List A -Identity 1 -Recycle -Force', ''),
  @('a remove with -Recycle:$true', 'Remove-PnPListItem -List A -Identity 1 -Recycle:$true', ''),
  @('a remove without -Recycle', 'Remove-PnPListItem -List A -Identity 1 -Force', 'PNP-RECYCLE'),
  @('a remove with -Recycle:$false', 'Remove-PnPListItem -List A -Identity 1 -Recycle:$false', 'PNP-RECYCLE'),
  @('a remove with -Recycle:$x', 'Remove-PnPListItem -List A -Identity 1 -Recycle:$x', 'PNP-RECYCLE'),
  @('a remove with -Recycle in a splat', '$p = @{ List = "A"; Identity = 1; Recycle = $true }; Remove-PnPListItem @p', ''),
  @('a remove with Recycle off in a splat', '$p = @{ List = "A"; Identity = 1; Recycle = $false }; Remove-PnPListItem @p', 'PNP-RECYCLE'),
  @('a remove with a splat that cannot be read', 'function F($p) { Remove-PnPListItem @p }', 'NOT PNP-RECYCLE'),
  @('a permanent delete with a reason', "# permanent-delete: test row of this run`nRemove-PnPListItem -List A -Identity 1", ''),
  @('a reason of one word', 'Remove-PnPListItem -List A -Identity 1 # permanent-delete: yes', 'PNP-RECYCLE'),
  @('two deletes, one reason', "Remove-PnPListItem -List A -Identity 1 # permanent-delete: test row`nRemove-PnPListItem -List A -Identity 2", 'PNP-RECYCLE', 1),
  @('DeleteObject()', '$file.DeleteObject()', 'PNP-RECYCLE'),
  @('Recycle() of an item', '$null = $file.Recycle()', ''),
  @('DeleteObject() of a grant, with the reason', '$grant.DeleteObject() # permanent-delete: a grant has no Recycle Bin', ''),
  @('an empty Recycle Bin command', 'Clear-PnPRecycleBinItem -All -Force', 'PNP-RECYCLE'),
  @('a file that does not parse', 'function {', 'PNP-PARSE')
)
$fail = 0
try {
  foreach ($c in $cases) {
    [IO.File]::WriteAllText((Join-Path $dir 'a.ps1'), $c[1])
    $out = @(& $engine -NoProfile -NonInteractive -File $check -Root $dir -Files a.ps1)
    $rc = $LASTEXITCODE
    $got = (@($out | Where-Object { $_ -match '^(PNP-|NOT READ)' } | ForEach-Object { ($_ -split ' ')[0] } | Sort-Object -Unique) -join ' ')
    $want = [int]($c[2] -match 'PNP-')
    $kept = if ($c.Count -gt 3) { $c[3] } else { [int]($c[2] -eq '' -and $c[1] -match 'permanent-delete:') }   # each permanent delete that passes is printed
    $seen = @($out | Where-Object { $_ -match '^WARN  permanent delete at a\.ps1:\d+: \S' }).Count
    if ($got -eq $c[2] -and $rc -eq $want -and $seen -eq $kept) { Write-Output "ok   $($c[0])" }
    else { $fail++; Write-Output "FAIL $($c[0]): got '$got' exit $rc, want '$($c[2])' exit $want; $seen of $kept WARN lines" }
  }
} finally { Remove-Item -LiteralPath $dir -Recurse -Force }
Write-Output "PNP-CALLS pass=$($cases.Count - $fail) fail=$fail"
if ($fail) { exit 1 }
