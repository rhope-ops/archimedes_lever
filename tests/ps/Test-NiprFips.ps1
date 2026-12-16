<#
.NOTES
  UNCLASSIFIED. Not for public release. For use on DoD systems by authorized users.
  Use of this script implies it is within the scope of your official duties.
  License: U.S. Government work (17 U.S.C. 105). See LICENSE.
.SYNOPSIS
  Proves that each NIPR-FIPS banned *Managed crypto class throws under Windows FIPS policy.
.DESCRIPTION
  Purpose:     Verifies on a FIPS-enabled Windows PowerShell 5.1 runner that instantiating each
               explicit *Managed class banned by scripts/nipr_guard.py (NIPR-FIPS) throws
               InvalidOperationException, while ::Create(), *CryptoServiceProvider and
               Get-FileHash -Algorithm SHA256 succeed. On hosts where Windows FIPS policy is
               disabled, verifies all 7 types resolve and prints SKIP.
  Prevents:    Silent drift between NIPR-FIPS static rules and real Windows PS 5.1 FIPS behavior.
  Inputs:      None.
  Outputs:     PASS/FAIL lines ending with 'NIPR-FIPS PS51 TEST PASS' (or SKIP when FIPS is off).
  How to run:  powershell.exe -NoProfile -NonInteractive -File tests/ps/Test-NiprFips.ps1
  Run target:  Windows PowerShell 5.1 (ps51 runner) and PowerShell 7.
  Network:     none.
  Writes:      none.
  Credentials: none.
#>
Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'

$bannedClasses = @(
    'System.Security.Cryptography.SHA1Managed',
    'System.Security.Cryptography.SHA256Managed',
    'System.Security.Cryptography.SHA384Managed',
    'System.Security.Cryptography.SHA512Managed',
    'System.Security.Cryptography.RIPEMD160Managed',
    'System.Security.Cryptography.AesManaged',
    'System.Security.Cryptography.RijndaelManaged'
)

$fipsOn = $false
try {
    $fipsOn = [bool][System.Security.Cryptography.CryptoConfig]::AllowOnlyFipsAlgorithms
} catch {
    $fipsOn = $false
}

$failed = 0
$allowedOk = $true
try {
    $h1 = [System.Security.Cryptography.SHA256]::Create()
    try { $null = $h1.ComputeHash([byte[]]@(1, 2, 3)) } finally { $h1.Dispose() }
    $h2 = New-Object System.Security.Cryptography.SHA256CryptoServiceProvider
    try { $null = $h2.ComputeHash([byte[]]@(1, 2, 3)) } finally { $h2.Dispose() }
    $ms = New-Object System.IO.MemoryStream (, [byte[]]@(1, 2, 3))
    try { $null = Get-FileHash -InputStream $ms -Algorithm SHA256 -ErrorAction Stop } finally { $ms.Dispose() }
    Write-Host 'PASS NIPR-FIPS allowed forms succeed: SHA256::Create, SHA256CryptoServiceProvider, Get-FileHash'
} catch {
    Write-Host ("FAIL NIPR-FIPS allowed form threw: {0}" -f $_.Exception.Message)
    $allowedOk = $false
    $failed++
}

if (-not $fipsOn) {
    $missing = @()
    foreach ($cls in $bannedClasses) {
        if ($null -eq ($cls -as [type])) { $missing += $cls }
    }
    if ($missing.Count -gt 0 -and $PSVersionTable.PSVersion.Major -eq 5) {
        Write-Host ("FAIL NIPR-FIPS: missing .NET types on PS 5.1: {0}" -f ($missing -join ', '))
        exit 1
    }
    if ($failed -gt 0 -or -not $allowedOk) { exit 1 }
    Write-Host 'SKIP NIPR-FIPS banned-class throw check: Windows FIPS policy is off on this host'
    exit 0
}

foreach ($cls in $bannedClasses) {
    $threw = $false
    $errType = ''
    try {
        $obj = New-Object -TypeName $cls
        if ($null -ne $obj -and ($obj -is [System.IDisposable])) { $obj.Dispose() }
    } catch {
        $ex = $_.Exception
        while ($null -ne $ex.InnerException -and ($ex -is [System.Reflection.TargetInvocationException])) {
            $ex = $ex.InnerException
        }
        $errType = $ex.GetType().FullName
        if ($ex -is [System.InvalidOperationException]) { $threw = $true }
    }
    if ($threw) {
        Write-Host ("PASS NIPR-FIPS banned class throws under FIPS: {0}" -f $cls)
    } else {
        Write-Host ("FAIL NIPR-FIPS banned class did not throw InvalidOperationException: {0} (got: {1})" -f $cls, $errType)
        $failed++
    }
}

if ($failed -gt 0 -or -not $allowedOk) {
    Write-Host ("NIPR-FIPS PS51 TEST FAIL ({0} failure(s))" -f $failed)
    exit 1
}
Write-Host 'NIPR-FIPS PS51 TEST PASS'
exit 0
