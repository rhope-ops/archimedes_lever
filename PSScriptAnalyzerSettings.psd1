# Canonical PSScriptAnalyzer settings for the DoD365 fleet, synced by archimedes_lever (COPY_FILES).
# Severities Error, Warning, and ParseError fail lint; syntax, commands, and types target Windows PowerShell 5.1.
# Excluded rules (fleet baseline):
#   PSAvoidUsingWriteHost - operator console summaries are for a person to read.
#   PSUseSingularNouns - helper names read clearer in plural form; style only.
#   PSUseShouldProcessForStateChangingFunctions - internal gov helpers do not expose -WhatIf/-Confirm.
#   PSReviewUnusedParameter - event callbacks and test mocks declare fixed parameter signatures.
@{
    Severity     = @('Error', 'Warning', 'ParseError')
    Rules        = @{
        PSUseCompatibleSyntax   = @{ Enable = $true; TargetVersions = @('5.1') }
        PSUseCompatibleCommands = @{
            Enable         = $true
            TargetProfiles = @('win-8_x64_10.0.17763.0_5.1.17763.316_x64_4.0.30319.42000_framework')
        }
        PSUseCompatibleTypes    = @{
            Enable         = $true
            TargetProfiles = @('win-8_x64_10.0.17763.0_5.1.17763.316_x64_4.0.30319.42000_framework')
            # Built-in .NET Framework 4.x assemblies loaded at runtime via Add-Type -AssemblyName (PSSA IgnoreTypes needs exact names).
            IgnoreTypes    = @(
                'Microsoft.VisualBasic.FileIO.FileSystem'
                'System.Drawing.Bitmap'
                'System.Drawing.Color'
                'System.Drawing.Drawing2D'
                'System.Drawing.Font'
                'System.Drawing.Graphics'
                'System.Drawing.GraphicsUnit'
                'System.Drawing.Image'
                'System.Drawing.Imaging'
                'System.Drawing.Pen'
                'System.Drawing.Rectangle'
                'System.Drawing.Size'
                'System.Drawing.SizeF'
                'System.Drawing.SolidBrush'
                'System.Windows.Forms.Button'
                'System.Windows.Forms.Clipboard'
                'System.Windows.Forms.DialogResult'
                'System.Windows.Forms.FolderBrowserDialog'
                'System.Windows.Forms.Form'
                'System.Windows.Forms.Label'
                'System.Windows.Forms.ListBox'
                'System.Windows.Forms.MessageBox'
                'System.Windows.Forms.MessageBoxButtons'
                'System.Windows.Forms.MessageBoxIcon'
                'System.Windows.Forms.TextBox'
                # WinRT types the Anax OCR helper uses on the work computer (built-in Windows 10 APIs, not .NET Framework).
                'Windows.Graphics.Imaging.BitmapAlphaMode'
                'Windows.Graphics.Imaging.BitmapDecoder'
                'Windows.Graphics.Imaging.BitmapFrame'
                'Windows.Graphics.Imaging.BitmapPixelFormat'
                'Windows.Graphics.Imaging.ColorManagementMode'
                'Windows.Graphics.Imaging.ExifOrientationMode'
                'Windows.Graphics.Imaging.SoftwareBitmap'
                'Windows.Media.Ocr.OcrEngine'
                'Windows.Media.Ocr.OcrResult'
                # WinRT, LINQ and Windows Forms types the reader files and app dialogs use; loaded at run time (Add-Type, WinRT, System.Core).
                'System.IO.WindowsRuntimeStreamExtensions'
                'System.Linq.Expressions.Expression'
                'System.Windows.Forms.OpenFileDialog'
                'System.WindowsRuntimeSystemExtensions'
            )
        }
    }
    ExcludeRules = @('PSAvoidUsingWriteHost', 'PSUseSingularNouns', 'PSUseShouldProcessForStateChangingFunctions', 'PSReviewUnusedParameter')
}
