# Builds the report: the first MaxItems items by due date, then a count line.
function Format-ItemReport {
    [CmdletBinding()]
    param([Parameter(Mandatory)][string[]]$Lines)
    $cfg = Get-ToolConfig
    $items = @($Lines | ForEach-Object { ConvertFrom-ItemLine -Line $_ } | Sort-Object Due)
    $shown = @($items | Select-Object -First $cfg.MaxItems)
    $out = @(foreach ($i in $shown) { '{0} ({1}) due {2}' -f $i.Name, $i.Office, $i.Due.ToString($cfg.DateFormat) })
    $out += ('Showing {0} of {1}' -f $shown.Count, $items.Count)
    $out
}
