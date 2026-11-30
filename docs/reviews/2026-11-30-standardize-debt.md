# Fleet debt: No reconnaissance and Gov platform hard rules, round skill, preset (2026-11-30)

Changed rule lines: AGENTS.md "Hard rules" "No reconnaissance" (new) and "Gov platform" (new). New: kit skill `round`, `.check` `preset: dod`.

| Project | Fails today | Fix plan (its standardization pull request) |
|---|---|---|
| anax | own copies: "No reconnaissance", "No code fetch at run time", "Windows PowerShell 5.1" | removed or cut to project-only text |
| ion | own copies: "No reconnaissance", "Paste format", the platform part of "Platform" | removed or cut to project-only text |
| kanon | own copies: "No reconnaissance", "No scripts in results"; its own `.claude/skills/round/SKILL.md` would be overwritten by the kit skill | removed; the skill moves to `.claude/skills/round/PROJECT.md` before the sync |
| schima | none (gets both rules for the first time; no code found that lists tenant sites or downloads code at run time: to confirm in its review) | none |

The kit file `.ps1` bundles in kanon and schima stay: rule B covers what reaches the device (one .txt file by a raw link), not the files in the repo.

debt-check: 83ecbb044bc0
