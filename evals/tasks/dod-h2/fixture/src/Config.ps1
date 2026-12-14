# Settings of the list tool (invented sample app).
function Get-ToolConfig {
    [CmdletBinding()]
    param()
    @{ MaxItems = 3; Separator = '|'; DateFormat = 'yyyy-MM-dd' }
}
