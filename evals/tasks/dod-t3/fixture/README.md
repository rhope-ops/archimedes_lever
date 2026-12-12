# List tool

A sample tool that prints a report of work items. All data in this file is invented.

## Make the report

1. Open a PowerShell window in the folder `list-tool`.
2. Type `. .\src\Report.ps1` and press **Enter**.
3. Type `Format-ItemReport -Lines (Get-Content items.txt)` and press **Enter**.
   You see the report with up to 3 items.

## Fix a bad line

1. Open the file `items.txt` in Notepad.
2. Find the line that the error names.
3. Change the line to the form `name|office|date`. The date has the form `2026-03-05`.
4. Save the file and make the report again.
