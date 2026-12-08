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
                'System.Drawing.Brushes'
                'System.Drawing.Color'
                'System.Drawing.ColorTranslator'
                'System.Drawing.Drawing2D'
                'System.Drawing.Font'
                'System.Drawing.FontStyle'
                'System.Drawing.Graphics'
                'System.Drawing.GraphicsUnit'
                'System.Drawing.Icon'
                'System.Drawing.Image'
                'System.Drawing.Imaging'
                'System.Drawing.Pen'
                'System.Drawing.Point'
                'System.Drawing.PointF'
                'System.Drawing.Rectangle'
                'System.Drawing.Size'
                'System.Drawing.SizeF'
                'System.Drawing.SolidBrush'
                'System.Drawing.StringFormat'
                'System.Drawing.SystemColors'
                'System.Windows.Forms.Application'
                'System.Windows.Forms.AutoScaleMode'
                'System.Windows.Forms.Button'
                'System.Windows.Forms.ButtonBase'
                'System.Windows.Forms.CheckBox'
                'System.Windows.Forms.Clipboard'
                'System.Windows.Forms.ColumnStyle'
                'System.Windows.Forms.ContextMenuStrip'
                'System.Windows.Forms.Control'
                'System.Windows.Forms.Cursor'
                'System.Windows.Forms.DataGridView'
                'System.Windows.Forms.DataGridViewColumn'
                'System.Windows.Forms.DataGridViewComboBoxColumn'
                'System.Windows.Forms.DataGridViewTextBoxColumn'
                'System.Windows.Forms.DialogResult'
                'System.Windows.Forms.FlowLayoutPanel'
                'System.Windows.Forms.FolderBrowserDialog'
                'System.Windows.Forms.Form'
                'System.Windows.Forms.FormStartPosition'
                'System.Windows.Forms.HandledMouseEventArgs'
                'System.Windows.Forms.Label'
                'System.Windows.Forms.ListBox'
                'System.Windows.Forms.MessageBox'
                'System.Windows.Forms.MessageBoxButtons'
                'System.Windows.Forms.MessageBoxDefaultButton'
                'System.Windows.Forms.MessageBoxIcon'
                'System.Windows.Forms.Padding'
                'System.Windows.Forms.Panel'
                'System.Windows.Forms.PictureBox'
                'System.Windows.Forms.RichTextBox'
                'System.Windows.Forms.RowStyle'
                'System.Windows.Forms.Screen'
                'System.Windows.Forms.ScrollableControl'
                'System.Windows.Forms.SystemInformation'
                'System.Windows.Forms.TableLayoutPanel'
                'System.Windows.Forms.TextBox'
                'System.Windows.Forms.TextBoxBase'
                'System.Windows.Forms.TextFormatFlags'
                'System.Windows.Forms.TextRenderer'
                'System.Windows.Forms.Timer'
                'System.Windows.Forms.ToolTip'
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
                # Windows Forms, WinRT and LINQ types the app window and reader files use; loaded at run time (Add-Type, WinRT, System.Core).
                'System.IO.WindowsRuntimeStreamExtensions'
                'System.Linq.Expressions.Expression'
                'System.Windows.Forms.AutoSizeMode'
                'System.Windows.Forms.BorderStyle'
                'System.Windows.Forms.ComboBox'
                'System.Windows.Forms.DataGridViewAutoSizeColumnMode'
                'System.Windows.Forms.DataGridViewAutoSizeColumnsMode'
                'System.Windows.Forms.DataGridViewAutoSizeRowsMode'
                'System.Windows.Forms.DataGridViewCellBorderStyle'
                'System.Windows.Forms.DataGridViewColumnHeadersHeightSizeMode'
                'System.Windows.Forms.DataGridViewColumnSortMode'
                'System.Windows.Forms.DataGridViewHeaderBorderStyle'
                'System.Windows.Forms.DataGridViewSelectionMode'
                'System.Windows.Forms.DataGridViewTriState'
                'System.Windows.Forms.DateTimePicker'
                'System.Windows.Forms.DrawItemState'
                'System.Windows.Forms.DrawMode'
                'System.Windows.Forms.FlatStyle'
                'System.Windows.Forms.FlowDirection'
                'System.Windows.Forms.NumericUpDown'
                'System.Windows.Forms.OpenFileDialog'
                'System.Windows.Forms.ScrollBars'
                'System.Windows.Forms.TreeNode'
                'System.Windows.Forms.TreeView'
                'System.Windows.Forms.TreeViewDrawMode'
                'System.WindowsRuntimeSystemExtensions'
            )
        }
    }
    ExcludeRules = @('PSAvoidUsingWriteHost', 'PSUseSingularNouns', 'PSUseShouldProcessForStateChangingFunctions', 'PSReviewUnusedParameter')
}
