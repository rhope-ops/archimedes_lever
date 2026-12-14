# One-line summary of a list: the first MaxItems names by due date.
function Get-ItemSummary {
    [CmdletBinding()]
    param([Parameter(Mandatory)][string[]]$Lines)
    $cfg = Get-ToolConfig
    $items = @($Lines | ForEach-Object { ConvertFrom-ItemLine -Line $_ } | Sort-Object Due)
    $names = @($items | Select-Object -First $cfg.MaxItems | ForEach-Object { $_.Name })
    'Next: ' + ($names -join ', ')
}
