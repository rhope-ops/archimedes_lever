MINOR
Host and recon rule set (the Administrator approved the exact text, 2026-12-07 16:40-16:55 CT; docs/DECISIONS.md row 2026-12-07):
- Rule 2: gov-device code sends no request outside DoD365 (only the app's own 127.0.0.1 window); one on-screen request to the address the person typed or saved; own-session reads show on screen only; group and flow limits (own groups on the selected site, no saved member lists, no `-AsAdmin`).
- Rule 4: exception for the tenant host `usaf.dps.mil` and the Teams prefix `https://dod.teams.microsoft.us/`; examples use `https://usaf.dps.mil/sites/<site>`; public .mil page addresses as links in docs and help only.
- scripts/nipr_guard.py: NIPR-RECON catches tenant-wide PnP listings, Entra/M365 group cmdlets, tenant search, Graph users/groups/devices, `getusereffectivepermissions`, host posture reads and `Get-PnPFlow -AsAdmin`; catch and allow tests added.
- scripts/check.sh AGENTS.md cap: kit section 2,000 tokens, whole file 2,400 tokens (was 1,650 / 2,200).
Projects: sync AGENTS.md hard rules 2 and 4, the guard and the cap check at the next kit release. Then fix in each app repo: invented hosts (next batch PR), Ion-Constrained.ps1 summary line, Anax net-bookmark and GitHub version reads, Kanon T11 and rade-release.json. These appear only after sync because the new guard may flag existing code.
