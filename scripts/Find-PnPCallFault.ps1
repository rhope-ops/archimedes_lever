<#
.SYNOPSIS
  Checks each PnP.PowerShell call in the gov-device scripts against the commands and parameters of version 1.12.0.
.DESCRIPTION
  Prevents: a call that always stops on the gov computer because 1.12.0 has no such command, parameter or parameter set
  (a stand-in in a test can accept what the real command refuses), and a delete that skips the Recycle Bin by mistake.
  Reads the syntax tree of each tracked .ps1 and .psm1 file outside tests/, and scripts/pnp-1.12.0.json. It runs nothing.
  Rules:
    PNP-COMMAND   1.12.0 has no such Verb-PnP command, and the repo defines no function with that name.
    PNP-PARAM     the command has no such parameter (a short form that fits more than one parameter counts too).
    PNP-SET       no parameter set of the command takes all the named parameters together.
    PNP-RECYCLE   a remove command that can use the Recycle Bin has no -Recycle, or a value that is not $true. Also: the call
                  clears the Recycle Bin, or the code calls DeleteObject().
                  Some deletes must be permanent: a permission grant has no Recycle Bin. Such a delete has the comment
                  "# permanent-delete: <reason>" on its line or the line above. Each run prints it as a WARN line.
  Script text in a string (a child script) is read too. A splatted hashtable is read where the same function builds it from
  literal keys. A place that it cannot read is a NOT READ line and a count, never a pass.
  The list is made from the PnP.PowerShell source at the tag v1.12.0, not from the published package. -Prove compares it with
  the installed module 1.12.0 (Get-Command: names, parameters, sets, mandatory); it installs and downloads nothing.
  Network: none. Writes: none. Credentials: none.
  Output: one "RULE file:line: text" line per finding, then "PNP CALLS PASS|FAIL findings=N calls=N not_read=N files=N".
  With -Prove: "PNP LIST PROVED commands=N", "PNP LIST FAIL differences=N", or "PNP LIST NOT PROVED: <why>" (exit 0).
  Exit: 0 = no finding, 1 = findings or a file that does not parse, 2 = the list or git is missing.
.PARAMETER Root
  The repo to check (default: the repo of this script).
.PARAMETER Files
  Check only these files (paths under Root); default: every tracked .ps1 and .psm1 file outside tests/.
.PARAMETER Prove
  Compare the list with the installed module in place of a check of the repo.
#>
param([string]$Root = (Split-Path -Parent $PSScriptRoot), [string[]]$Files, [switch]$Prove)
Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'
$listPath = Join-Path $PSScriptRoot 'pnp-1.12.0.json'
if (-not (Test-Path -LiteralPath $listPath)) { Write-Output "FAIL  $listPath is missing"; exit 2 }
$json = [IO.File]::ReadAllText($listPath) | ConvertFrom-Json
$surface = @{}   # command name -> @{ Real; Dynamic; Params = @{ name -> @{ Real; Sets } } }; Sets: '*' or a list of set names
foreach ($prop in $json.PSObject.Properties) {
  if ($prop.Name[0] -eq '_' -or $prop.Value.PSObject.Properties['alias']) { continue }
  $params = @{}
  foreach ($q in $prop.Value.p.PSObject.Properties) { if ($q.Value[0] -ne '=') { $params[$q.Name] = @{ Real = $q.Name; Sets = $q.Value } } }
  foreach ($q in $prop.Value.p.PSObject.Properties) { if ($q.Value[0] -eq '=') { $params[$q.Name] = $params[$q.Value.Substring(1)] } }
  $surface[$prop.Name] = @{ Real = $prop.Name; Dynamic = [bool]$prop.Value.PSObject.Properties['dynamic']; Params = $params }
}
foreach ($prop in $json.PSObject.Properties) {
  if ($prop.Name[0] -ne '_' -and $prop.Value.PSObject.Properties['alias']) { $surface[$prop.Name] = $surface[$prop.Value.alias] }
}
$common = 'Verbose', 'Debug', 'ErrorAction', 'WarningAction', 'InformationAction', 'ErrorVariable', 'WarningVariable',
  'InformationVariable', 'OutVariable', 'OutBuffer', 'PipelineVariable', 'vb', 'db', 'ea', 'wa', 'infa', 'ev', 'wv', 'iv', 'ov', 'ob', 'pv'
$script:found = 0; $script:calls = 0; $script:notRead = 0; $script:permanent = @()

<# .SYNOPSIS Print one finding and count it. #>
function Add-Finding([string]$Rule, [string]$Where, [string]$Text) {
  $script:found++; Write-Output ('{0} {1}: {2}' -f $Rule, $Where, $Text)
}

<# .SYNOPSIS Print one place that this check cannot read, and count it. It is never a pass and never a finding. #>
function Add-NotRead([string]$Where, [string]$Text) {
  $script:notRead++; Write-Output "NOT READ ${Where}: $Text"
}

<# .SYNOPSIS Say whether the line or the line above it has the comment "# permanent-delete: <reason>" (2 words or more). #>
function Test-DeleteReason([string[]]$Lines, [int]$Line, [string]$Where) {
  # The line above counts only when it is a comment line: a reason at the end of another command is for that command.
  $near = $Lines[$Line - 1] + "`n" + $(if ($Line -gt 1 -and $Lines[$Line - 2] -match '^\s*#') { $Lines[$Line - 2] })
  if ($near -notmatch '#\s*permanent-delete:\s*(\S+ \S.*)') { return $false }
  $script:permanent += "${Where}: $($Matches[1].Trim())"
  return $true
}

<# .SYNOPSIS Resolve a parameter name as PowerShell does (exact, alias, then a prefix that fits one parameter). Returns the entry, 'common' or $null. #>
function Resolve-ParamName($Command, [string]$Name) {
  if ($Command.Params.ContainsKey($Name)) { return $Command.Params[$Name] }
  if ($common -contains $Name) { return 'common' }
  $hits = @{}
  foreach ($k in $Command.Params.Keys) { if ($k.StartsWith($Name, 'OrdinalIgnoreCase')) { $hits[$Command.Params[$k].Real] = $Command.Params[$k] } }
  $commonHits = @($common | Where-Object { $_.Length -gt 3 -and $_.StartsWith($Name, 'OrdinalIgnoreCase') })
  if ($hits.Count -eq 1 -and $commonHits.Count -eq 0) { return @($hits.Values)[0] }
  if ($hits.Count -eq 0 -and $commonHits.Count -eq 1) { return 'common' }
  return $null
}

<#
.SYNOPSIS
  Read the keys that a splatted variable gets in its function.
  Returns @{ Keys; Complete }.
  Complete is false when a part cannot be read.
.PARAMETER VarAst
  The splatted variable in the call.
#>
function Get-SplatKey($VarAst) {
  $name = $VarAst.VariablePath.UserPath
  $scope = $VarAst.Parent
  while ($scope.Parent -and $scope -isnot [Management.Automation.Language.FunctionDefinitionAst]) { $scope = $scope.Parent }
  # True for a use of the splatted variable itself.
  $isVar = { param($a) $a -is [Management.Automation.Language.VariableExpressionAst] -and $a.VariablePath.UserPath -eq $name }
  $keys = @{}; $whole = 0; $complete = $true; $optional = $false; $recycleOn = $true
  foreach ($as in $scope.FindAll({ param($n) $n -is [Management.Automation.Language.AssignmentStatementAst] }, $true)) {
    $left = $as.Left
    if ($left -is [Management.Automation.Language.ConvertExpressionAst]) { $left = $left.Child }
    if (& $isVar $left) {
      $right = $as.Right
      if ($right -is [Management.Automation.Language.CommandExpressionAst]) { $right = $right.Expression }
      if ($right -is [Management.Automation.Language.ConvertExpressionAst]) { $right = $right.Child }
      if ($right -isnot [Management.Automation.Language.HashtableAst]) { $complete = $false; continue }
      if ($as.Operator -eq 'Equals') { $whole++ } else { $optional = $true }
      foreach ($pair in $right.KeyValuePairs) {
        if ($pair.Item1 -is [Management.Automation.Language.StringConstantExpressionAst]) {
          $keys[$pair.Item1.Value] = $as
          if ($pair.Item1.Value -eq 'Recycle' -and "$($pair.Item2)" -ne '$true') { $recycleOn = $false }
        } else { $complete = $false }
      }
    } elseif ($left -is [Management.Automation.Language.MemberExpressionAst] -and (& $isVar $left.Expression)) {
      $optional = $true
      if ($left.Member -is [Management.Automation.Language.StringConstantExpressionAst]) {
        $keys[$left.Member.Value] = $as
        if ($left.Member.Value -eq 'Recycle' -and "$($as.Right)" -ne '$true') { $recycleOn = $false }
      } else { $complete = $false }
    } elseif ($left -is [Management.Automation.Language.IndexExpressionAst] -and (& $isVar $left.Target)) {
      $optional = $true
      if ($left.Index -is [Management.Automation.Language.StringConstantExpressionAst]) {
        $keys[$left.Index.Value] = $as
        if ($left.Index.Value -eq 'Recycle' -and "$($as.Right)" -ne '$true') { $recycleOn = $false }
      } else { $complete = $false }
    }
  }
  foreach ($call in $scope.FindAll({ param($n) $n -is [Management.Automation.Language.InvokeMemberExpressionAst] }, $true)) {
    if (-not (& $isVar $call.Expression) -or "$($call.Member)" -ne 'Add') { continue }
    $optional = $true
    if ($call.Arguments[0] -is [Management.Automation.Language.StringConstantExpressionAst]) { $keys[$call.Arguments[0].Value] = $call } else { $complete = $false }
  }
  if ($whole -eq 0) { $complete = $false }
  return @{ Keys = @($keys.Keys); Complete = $complete; Certain = ($complete -and $whole -eq 1 -and -not $optional); RecycleOn = $recycleOn }
}

<#
.SYNOPSIS
  Say whether one parameter set of the command takes all the named parameters.
.PARAMETER Command
  The entry of the command in the list.
.PARAMETER Used
  The real names of the parameters in the call.
.PARAMETER AllNamed
  True when every value of the call has a name, so a missing mandatory parameter counts.
#>
function Test-ParamSet($Command, [string[]]$Used, [bool]$AllNamed) {
  $sets = @{}
  foreach ($p in $Command.Params.Values) { foreach ($s in $p.Sets.Split('|')) { if ($s.TrimEnd('!') -ne '*') { $sets[$s.TrimEnd('!')] = 1 } } }
  if ($sets.Count -eq 0) { $sets['*'] = 1 }
  foreach ($set in $sets.Keys) {
    $fits = $true
    foreach ($p in $Command.Params.Values) {
      $marks = @($p.Sets.Split('|') | Where-Object { $_.TrimEnd('!') -eq $set -or $_.TrimEnd('!') -eq '*' })
      if ($Used -contains $p.Real) { if ($marks.Count -eq 0) { $fits = $false; break } }
      elseif ($AllNamed -and @($marks | Where-Object { $_.EndsWith('!') }).Count) { $fits = $false; break }
    }
    if ($fits) { return $true }
  }
  return $false
}

<#
.SYNOPSIS
  Check one call of a PnP command.
.PARAMETER Ast
  The syntax tree of the call.
.PARAMETER Name
  The command name.
.PARAMETER Where
  The place, as file:line.
.PARAMETER Lines
  The lines of the text that holds the call.
#>
function Test-PnpCall($Ast, [string]$Name, [string]$Where, [string[]]$Lines) {
  $script:calls++
  if (-not $surface.ContainsKey($Name)) { Add-Finding 'PNP-COMMAND' $Where "PnP.PowerShell 1.12.0 has no command $Name"; return }
  $command = $surface[$Name]; $names = @{}; $certain = $true; $complete = $true; $positional = $false; $recycleOff = $false
  $elements = @($Ast.CommandElements); $i = 1
  while ($i -lt $elements.Count) {
    $e = $elements[$i]; $i++
    if ($e -is [Management.Automation.Language.CommandParameterAst]) {
      $names[$e.ParameterName] = $true
      if ($e.Argument) { if ($e.ParameterName -eq 'Recycle' -and "$($e.Argument)" -ne '$true') { $recycleOff = $true }; continue }
      # A parameter with no ":" takes the next element as its value, unless that is a parameter (a switch then leaves a position).
      if ($i -lt $elements.Count -and $elements[$i] -isnot [Management.Automation.Language.CommandParameterAst] -and
          -not ($elements[$i] -is [Management.Automation.Language.VariableExpressionAst] -and $elements[$i].Splatted)) { $i++ }
    } elseif ($e -is [Management.Automation.Language.VariableExpressionAst] -and $e.Splatted) {
      $splat = Get-SplatKey $e
      foreach ($k in $splat.Keys) { if (-not $names.ContainsKey($k)) { $names[$k] = $splat.Certain } }
      if (-not $splat.Complete) { $complete = $false }
      if ($splat.Keys -contains 'Recycle') { $recycleOff = $recycleOff -or -not $splat.RecycleOn }
      if (-not $splat.Certain) { $certain = $false }
    } else { $positional = $true }
  }
  if (-not $complete) { Add-NotRead $Where "$Name gets a splatted value that this check cannot read" }
  $used = @(); $bad = $false
  foreach ($n in $names.Keys) {
    $p = Resolve-ParamName $command $n
    if ($null -eq $p) {
      $bad = $true
      if ($command.Dynamic) { Add-NotRead $Where "$Name -$n (a parameter that appears at run time)" } else { Add-Finding 'PNP-PARAM' $Where "$Name has no parameter -$n in 1.12.0" }
    } elseif ($p -isnot [string] -and $names[$n]) { $used += $p.Real }
  }
  $piped = $Ast.Parent -is [Management.Automation.Language.PipelineAst] -and $Ast.Parent.PipelineElements.IndexOf($Ast) -gt 0
  if (-not $bad -and -not $command.Dynamic -and -not (Test-ParamSet $command $used ($certain -and -not $positional -and -not $piped))) {
    Add-Finding 'PNP-SET' $Where ("no parameter set of $Name takes exactly: " + (($used | Sort-Object | ForEach-Object { "-$_" }) -join ' '))
  }
  $deletes = $Name -like 'Clear-*RecycleBinItem' -or
    ($Name -like 'Remove-*' -and $command.Params.ContainsKey('Recycle') -and ($recycleOff -or $names.Keys -notcontains 'Recycle'))
  if ($deletes -and -not (Test-DeleteReason $Lines $Ast.Extent.StartLineNumber $Where)) {
    Add-Finding 'PNP-RECYCLE' $Where "$Name deletes permanently: add -Recycle, or the comment '# permanent-delete: <reason>'"
  }
}

<# .SYNOPSIS Check each PnP call of a syntax tree. LineOffset: the lines of the file before this text. #>
function Test-Tree($Tree, [string]$File, [int]$LineOffset, [string[]]$Lines) {
  foreach ($c in $Tree.FindAll({ param($n) $n -is [Management.Automation.Language.CommandAst] }, $true)) {
    $name = ("$($c.GetCommandName())" -split '\\')[-1]
    if ($name -match '^[A-Za-z]+-PnP\w' -and -not $own.ContainsKey($name)) { Test-PnpCall $c $name "${File}:$($c.Extent.StartLineNumber + $LineOffset)" $Lines }
  }
  foreach ($c in $Tree.FindAll({ param($n) $n -is [Management.Automation.Language.InvokeMemberExpressionAst] }, $true)) {
    if ("$($c.Member)" -ne 'DeleteObject' -or (Test-DeleteReason $Lines $c.Extent.StartLineNumber "${File}:$($c.Extent.StartLineNumber + $LineOffset)")) { continue }
    Add-Finding 'PNP-RECYCLE' "${File}:$($c.Extent.StartLineNumber + $LineOffset)" "DeleteObject() deletes permanently: use Recycle(), or the comment '# permanent-delete: <reason>'"
  }
}

<#
.SYNOPSIS
  Compare the list with the installed PnP.PowerShell 1.12.0. Returns the differences as text lines.
.PARAMETER Module
  The module to compare with (Get-Module -ListAvailable).
#>
function Compare-Surface($Module) {
  $real = @{}
  foreach ($c in Get-Command -Module $Module.Name -CommandType Cmdlet) { $real[$c.Name] = $c }
  foreach ($n in $surface.Keys) { if ($n -eq $surface[$n].Real -and -not $real.ContainsKey($n)) { "only in the list: $n" } }
  foreach ($n in $real.Keys) {
    if (-not $surface.ContainsKey($n)) { "only in the module: $n"; continue }
    $command = $surface[$n]
    foreach ($p in $real[$n].Parameters.Values) {
      if ($common -contains $p.Name) { continue }
      if (-not $command.Params.ContainsKey($p.Name)) { if (-not $command.Dynamic) { "$n -$($p.Name): only in the module" }; continue }
      $have = @($p.ParameterSets.GetEnumerator() | ForEach-Object {
          ($_.Key -replace '^__AllParameterSets$', '*') + $(if ($_.Value.IsMandatory) { '!' }) } | Sort-Object) -join '|'
      $want = @($command.Params[$p.Name].Sets.Split('|') | Sort-Object) -join '|'
      if ($have -ne $want) { "$n -$($p.Name): sets are $have in the module, $want in the list" }
    }
    foreach ($q in $command.Params.Values) { if (-not $real[$n].Parameters.ContainsKey($q.Real)) { "$n -$($q.Real): only in the list" } }
  }
}

if ($Prove) {
  $env:PNPPOWERSHELL_UPDATECHECK = 'false'; $env:PNPPOWERSHELL_DISABLETELEMETRY = 'true'; $env:PNP_DISABLETELEMETRY = 'true'
  $module = @(Get-Module -ListAvailable -Name PnP.PowerShell | Where-Object { "$($_.Version)" -eq '1.12.0' }) | Select-Object -First 1
  if (-not $module) { Write-Output 'PNP LIST NOT PROVED: PnP.PowerShell 1.12.0 is not on this computer'; exit 0 }
  Import-Module $module.Path -DisableNameChecking
  $diff = @(Compare-Surface $module | Sort-Object -Unique)
  $diff | ForEach-Object { Write-Output "DIFF  $_" }
  if ($diff.Count) { Write-Output "PNP LIST FAIL differences=$($diff.Count)"; exit 1 }
  Write-Output "PNP LIST PROVED commands=$(@($surface.Keys).Count)"; exit 0
}
if (-not $Files) {
  $Files = @(& git -C $Root ls-files -- '*.ps1' '*.psm1')
  if ($LASTEXITCODE -ne 0) { Write-Output 'FAIL  git ls-files did not run'; exit 2 }
}
$Files = @($Files | Where-Object { $_ -notmatch '(^|[\\/])(tests|\.anax-cache|\.schima-cache)[\\/]' })
$trees = @(); $own = @{}
foreach ($f in $Files) {
  $path = Join-Path $Root $f
  if (-not (Test-Path -LiteralPath $path)) { continue }
  $text = [IO.File]::ReadAllText($path); $errors = $null; $tokens = $null
  $ast = [Management.Automation.Language.Parser]::ParseInput($text, [ref]$tokens, [ref]$errors)
  if ($errors.Count) { Add-Finding 'PNP-PARSE' "${f}:$($errors[0].Extent.StartLineNumber)" $errors[0].Message }
  foreach ($d in $ast.FindAll({ param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] }, $true)) { $own[($d.Name -replace '^(global|script):', '')] = 1 }
  $trees += @{ File = $f; Ast = $ast; Lines = $text -split "`r?`n" }
}
foreach ($t in $trees) {
  Test-Tree $t.Ast $t.File 0 $t.Lines
  # Script text inside a string (a child script that the code writes): each part that calls a PnP command with a parameter.
  $isText = { param($n) $n -is [Management.Automation.Language.StringConstantExpressionAst] -or $n -is [Management.Automation.Language.ExpandableStringExpressionAst] }
  foreach ($text in $t.Ast.FindAll($isText, $true)) {
    if ($text.Value -notmatch '\b[A-Za-z]+-PnP\w+\s+[-@]\w') { continue }
    $errors = $null; $tokens = $null
    $inner = [Management.Automation.Language.Parser]::ParseInput($text.Value, [ref]$tokens, [ref]$errors)
    Test-Tree $inner $t.File ($text.Extent.StartLineNumber - 1) @($text.Value -split "`r?`n")
  }
}
foreach ($p in @($script:permanent | Sort-Object -Unique)) { Write-Output "WARN  permanent delete at $p" }
$word = if ($script:found) { 'FAIL' } else { 'PASS' }
Write-Output "PNP CALLS $word findings=$($script:found) calls=$($script:calls) not_read=$($script:notRead) files=$($trees.Count)"
exit [int][bool]$script:found
