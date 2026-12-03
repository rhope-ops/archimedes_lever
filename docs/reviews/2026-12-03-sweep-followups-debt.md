# Fleet debt: sweep follow-ups 2026-12-03

- Scope: "Rule text" gains the IMMUTABLE clause; `.claude/settings.json` gains 12 Bash deny rules and 2 narrower script allow rules.
- Measured: 2026-12-03, with this branch's scripts.

| Change | Fails today | Fix plan |
|---|---|---|
| AGENTS.md hard rule "Rule text": "(an IMMUTABLE line changes only in its scope, with the Administrator's approved text)" | Nothing: text only, no check reads it | Projects take the text at the next kit-update. |
| `.claude/settings.json` deny rules for secret paths and environment dumps | Nothing: `scripts/check_blocks.py` checks only its own `DENY` list, which does not change; `python3 scripts/check_blocks.py --settings` gives BLOCKS PASS. A wildcard test of the rules blocks 11 of 11 secret-reading commands and lets 9 of 10 normal commands through (the one blocked: `jq -r .env_name`, which fails safe). | Projects take the rules at the next kit-update (`scripts/sync_merge.py`). |
| `.claude/settings.json` script allow rules with a space before `*` | Nothing: an allow rule fails no check | Same kit-update. |

debt-check: 31fd97f9da16
