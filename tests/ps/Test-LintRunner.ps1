<#
.SYNOPSIS
  Runs the self-test of scripts/ps_lint.sh with this PowerShell version on Windows.
.DESCRIPTION
  Prevents: a lint runner that passes a file with a finding. scripts/ps_lint.sh uses powershell.exe on Windows.
  Needs: bash (Git for Windows) and PSScriptAnalyzer 1.23.0. Network: none. Writes: a temporary folder. Credentials: none.
#>
$ErrorActionPreference = 'Stop'
$bash = @(Get-Command bash -CommandType Application -ErrorAction SilentlyContinue | Where-Object { $_.Source -notmatch 'System32|WindowsApps' })[0]
if (-not $bash) { Write-Output 'FAIL bash is missing'; exit 1 }
Push-Location (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))
try { & $bash.Source scripts/ps_lint.sh --test; $rc = $LASTEXITCODE } finally { Pop-Location }
if ($rc) { Write-Output 'LINT RUNNER fail'; exit 1 }
Write-Output 'LINT RUNNER pass'
