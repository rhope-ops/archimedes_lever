---
trigger: glob
globs:
  - "**/*.ps1"
  - "**/*.psm1"
  - "**/*.psd1"
---

# PowerShell & DoD365 Code Rules (Antigravity)

- **Runtime target:** Government device scripts target **Windows PowerShell 5.1** using only `PnP.PowerShell 1.12.0`, project modules, built-in .NET Framework / WinRT classes, and allowed COM objects (`Word.Application`, `Outlook.Application`, `WScript.Shell`, `Scripting.Dictionary`).
- **Cloud linting:** `/usr/bin/pwsh` 7 + `PSScriptAnalyzer 1.23.0` are preinstalled in the cloud VM; run them for syntax and lint verification and note explicitly what requires Windows PowerShell 5.1 verification.
- **DEC-NIPR invariants:** Repos with `dod-security: on` or `nipr-safe: on` must pass all 7 `scripts/nipr_guard.py` invariants:
  - No `-ExecutionPolicy Bypass` / `Unrestricted` or `Unblock-File`.
  - No inline C# / `csc.exe` (except narrow DPI-awareness and AppUserModelID P/Invoke).
  - No `%TEMP%` `.ps1` writes, no hardcoded tenant/OneDrive paths.
  - No `iex` / `[ScriptBlock]::Create` / TLS downgrade.
  - Reviewer comments required above `-WindowStyle Hidden` / `.lnk` creation.
  - Bounded timeouts with `UseDefaultCredentials = $false`.
- **Delivery format:** Scripts for gov devices are delivered as `.txt` files opened by raw link, never as `.ps1` links or runtime downloads.
