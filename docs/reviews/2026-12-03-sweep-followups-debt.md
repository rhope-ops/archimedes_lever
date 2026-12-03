# Fleet debt: sweep follow-ups 2026-12-03

- Scope: the hard rule "NIPR code safety" loses its "IMMUTABLE"/"(cannot be changed)" label; `.claude/settings.json` loses 4 read allow rules and narrows 2 script allow rules.
- Measured: 2026-12-03, with this branch's scripts.

| Change | Fails today | Fix plan |
|---|---|---|
| AGENTS.md hard rule "NIPR code safety" (label only; the 7 invariants and `scripts/nipr_guard.py` checks do not change) | Nothing: no check reads the label; `python3 scripts/nipr_guard.py --root <repo>` gives NIPR GUARD PASS in the 9 DoD repos (2026-12-03) | Projects take the text at the next kit-update. |
| `.claude/settings.json`: 4 read allow rules removed, 2 script allow rules narrowed | Nothing: an allow rule fails no check; `python3 scripts/check_blocks.py --settings` gives BLOCKS PASS. Those reads ask again, as before rhope-ops/archimedes_lever#324. | None. Allow lists are not synced to projects. |

debt-check: ccdf8a952cec
