# Count of the lines that go into the export: the first MaxItem lines.
function Get-ItemExportCount {
    [CmdletBinding()]
    param([Parameter(Mandatory)][string[]]$Lines)
    $cfg = Get-ToolConfig
    @($Lines | Select-Object -First $cfg.MaxItem).Count
}
