MINOR
Hard rule text restored and clarified (the Administrator approved the exact text, 2026-12-07 15:34-15:38 CT; docs/DECISIONS.md row 2026-12-07):
- Rule 2: "is, or can look like, reconnaissance", "retry loops that map access by trial" and "Any doubt: ask the Administrator first" are back; normal app use (a people or GAL lookup for a name the person types or picks; the app's own lists) is allowed.
- Rule 3: "tokens in URLs" is back; an app may keep its Power Automate trigger URL in its device config file, never committed, logged, shown or sent back.
- Rule 6: no run-time code download; an installed app may show "Update available" from a version file in a configured NIPR channel, and the person re-pastes the new .txt.
- Rule 8: "and the scripts they run (e.g. scripts/nipr_guard.py, the content check)" is back.
- scripts/check.sh AGENTS.md cap: kit section 1,650 tokens, whole file 2,200 tokens (was 1,500 / 2,000).
Projects: sync to the next kit release (AGENTS.md hard rules 2, 3, 6, 8 and the cap check change).
