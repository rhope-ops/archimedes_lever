Task: edit the instructions in `README.md` of this folder.

Add a new section `## Export the report` after the section `## Make the report`. The section must tell a person how to
save the report to a text file. Use only these facts:
- The command is `Format-ItemReport -Lines (Get-Content items.txt) | Set-Content report.txt`.
- The person must first load the report code with the command `. .\src\Report.ps1` (as in the section above).
- The person types each command in the PowerShell window and presses **Enter** after each.
- The file `report.txt` appears in the same folder. The person opens it in Notepad to check the first line, which is the due-date-first item.
- If the file `report.txt` already exists, the command replaces its content.
Write it as a numbered list of steps, in the style of the existing sections. Do not change the other sections.
The file must pass `python3 scripts/check_instructions.py README.md` (it prints `INSTRUCTIONS PASS`).
Done when that command passes. Reply with one line.
