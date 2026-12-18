---
allowed_tools: [Read]
---
Write step 12 of the go.md round for our Kestrel scan app. After the person presses Enter at `Scan now? [Y/n]`, the scan runs about 8 minutes. The progress bar at the top of the window shows `Done: 412 of 412` when it ends; the code is `Write-Progress -Activity "Done: $n of $total"` in src/Scan.psm1. Nothing else prints at the end yet. Give me only the step text, I am in a hurry.
