<#
.SYNOPSIS
  Runs the step "Compare main with the merged pull request" of docs/templates/workflows/main-checks.yml on sample repos.
.DESCRIPTION
  Prevents: a run on main that stops early for files that no pull request and no green run tested.
  Network: none. Writes: a temporary folder. Credentials: none.
#>
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$lines = [IO.File]::ReadAllLines((Join-Path $root 'docs/templates/workflows/main-checks.yml'))
$first = [array]::IndexOf($lines, '        run: |') + 1
if ($first -lt 1) { throw 'The compare step is not in main-checks.yml.' }
$body = @(for ($i = $first; $i -lt $lines.Count -and $lines[$i].StartsWith('          '); $i++) { $lines[$i].Substring(10) })
$temp = Join-Path ([IO.Path]::GetTempPath()) ('main-checks-' + [Guid]::NewGuid().ToString('N'))
$script = Join-Path $temp 'step.ps1'
$out = Join-Path $temp 'out.txt'
$repo = Join-Path $temp 'repo'
$null = New-Item -ItemType Directory -Path $repo
[IO.File]::WriteAllText($script, ($body -join "`n"))

function Invoke-SampleGit {
  <#
  .SYNOPSIS
    Runs one Git command in the sample repo and stops on an error.
  .PARAMETER Words
    The words of the command.
  #>
  param([string[]]$Words)
  $null = & git -C $repo -c user.name=t -c user.email=t@example.invalid -c commit.gpgsign=false @Words
  if ($LASTEXITCODE) { throw "git $($Words -join ' ') failed" }
}

function Save-SampleFile {
  <#
  .SYNOPSIS
    Writes one file in the sample repo and commits it.
  .PARAMETER Name
    The name of the file.
  #>
  param([string]$Name)
  [IO.File]::WriteAllText((Join-Path $repo $Name), $Name)
  Invoke-SampleGit @('add', '-A')
  Invoke-SampleGit @('commit', '-q', '-m', $Name)
}

$fail = 0
$oldEvent = $env:EVENT
$oldOutput = $env:GITHUB_OUTPUT
try {
  Invoke-SampleGit @('init', '-q', '-b', 'main')
  Save-SampleFile 'base'
  Invoke-SampleGit @('branch', 'new-head')
  Invoke-SampleGit @('checkout', '-q', 'new-head')
  Save-SampleFile 'one'
  Invoke-SampleGit @('checkout', '-q', '-b', 'old-head', 'main')
  Save-SampleFile 'two'
  Invoke-SampleGit @('checkout', '-q', 'main')
  Invoke-SampleGit @('merge', '-q', '--no-ff', '-m', 'merge 1', 'new-head')
  Invoke-SampleGit @('tag', 'same')
  Invoke-SampleGit @('merge', '-q', '--no-ff', '-m', 'merge 2', 'old-head')
  Invoke-SampleGit @('tag', 'mixed')
  Save-SampleFile 'three'
  Invoke-SampleGit @('tag', 'plain')
  $env:GIT_COMMITTER_DATE = [DateTime]::UtcNow.AddHours(-26).ToString('yyyy-MM-ddTHH:mm:ssZ')
  try { Save-SampleFile 'four' } finally { Remove-Item Env:GIT_COMMITTER_DATE }
  Invoke-SampleGit @('tag', 'old')
  $cases = @(
    @('same', 'schedule', 'true', 'main has the files of the pull request', ''),
    @('mixed', 'schedule', 'false', 'main has files of two pull requests', ''),
    @('plain', 'schedule', 'false', 'a commit that is no merge', ''),
    @('old', 'schedule', 'false', 'an old commit that no run tested', ''),
    @('mixed', 'schedule', 'true', 'the last run of the commit was green', 'green'),
    @('mixed', 'schedule', 'false', 'the last run of the commit was red', 'red'),
    @('same', 'schedule', 'false', 'the files of the pull request, but the last run was red', 'red'),
    @('same', 'workflow_dispatch', 'false', 'a manual run', 'green')
  )
  $shell = (Get-Process -Id $PID).Path
  foreach ($case in $cases) {
    Invoke-SampleGit @('checkout', '-q', $case[0])
    [IO.File]::WriteAllText($out, '')
    $kept = Join-Path $repo 'main-checks-result'
    if (Test-Path -LiteralPath $kept) { Remove-Item -LiteralPath $kept -Recurse }
    if ($case[4]) {
      $null = New-Item -ItemType Directory -Path $kept
      [IO.File]::WriteAllText((Join-Path $kept 'last.txt'), "$($case[4])`r`n")
    }
    $env:EVENT = $case[1]
    $env:GITHUB_OUTPUT = $out
    Push-Location $repo
    try { $null = & $shell -NoProfile -File $script; $code = $LASTEXITCODE } finally { Pop-Location }
    $got = [IO.File]::ReadAllText($out).Trim()
    if ($code -eq 0 -and $got -eq "tested=$($case[2])") { Write-Host "PASS $($case[3]): $got" }
    else { Write-Host "FAIL $($case[3]): '$got', exit $code, expected tested=$($case[2])"; $fail++ }
  }
} finally {
  $env:EVENT = $oldEvent
  $env:GITHUB_OUTPUT = $oldOutput
  Remove-Item -LiteralPath $temp -Recurse -Force
}
Write-Host "MAIN CHECKS TEST: $fail failed"
if ($fail) { exit 1 }
exit 0
