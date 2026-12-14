# Settings of the list tool (invented sample app).
function Get-ToolConfig {
    [CmdletBinding()]
    param()
    @{ MaxItem = 3; Separator = '|'; DateFormat = 'yyyy-MM-dd' }
}
