# Reads one line "name|office|due" into an item.
function ConvertFrom-ItemLine {
    [CmdletBinding()]
    param([Parameter(Mandatory)][string]$Line)
    $cfg = Get-ToolConfig
    $parts = $Line -split [regex]::Escape($cfg.Separator)
    if ($parts.Count -ne 3) { throw "Bad line: $Line" }
    [pscustomobject]@{
        Name   = $parts[0].Trim()
        Office = $parts[1].Trim()
        Due    = [datetime]::ParseExact($parts[2].Trim(), $cfg.DateFormat, [cultureinfo]::InvariantCulture)
    }
}
