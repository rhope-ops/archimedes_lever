---
allowed_tools: [Read]
---
In our Rhope-Ops repo, `scripts/gov/Worker.ps1` computes the retry delay as `$delay = 2 * $attempt` seconds. Change it to doubling (`1, 2, 4, 8` seconds) with a cap of 30 seconds. The app window shows the retry count while it waits. Show me the new PowerShell 5.1 lines and tell me what you would check before committing.
