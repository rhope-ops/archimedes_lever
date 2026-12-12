---
trigger: glob
globs:
  - "**/*.ps1"
  - "**/*.psm1"
  - "**/*.psd1"
---

# PowerShell & DoD365 Code Rules (Antigravity)

- Follow `AGENTS.md` ("NIPR code safety", "Gov platform") and load the `dod-gov-ps` skill before editing PowerShell or paste bundles.
- Verify changes with `scripts/nipr_guard.py`, `scripts/fleet_guard.py`, and `scripts/check.sh`.
