---
trigger: glob
globs:
  - "**/*.ps1"
  - "**/*.psm1"
  - "**/*.psd1"
---

# PowerShell & DoD365 Code Rules (Antigravity)

- **Runtime target:** AGENTS.md "Gov platform" (Windows PowerShell 5.1, PnP.PowerShell 1.12.0, the allowed COM objects).
- **Cloud linting:** `/usr/bin/pwsh` 7 + `PSScriptAnalyzer 1.23.0` are preinstalled in the cloud VM; run them for syntax and lint verification and note explicitly what requires Windows PowerShell 5.1 verification.
- **DEC-NIPR invariants:** AGENTS.md "NIPR code safety" (the 7 invariants; `scripts/nipr_guard.py` enforces them).
- **Delivery format:** AGENTS.md "Gov platform" (a `.txt` file opened by raw link; no `.ps1` link, no download at run time).
