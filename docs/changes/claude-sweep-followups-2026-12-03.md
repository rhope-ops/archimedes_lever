MAJOR
- AGENTS.md hard rule "Rule text": an IMMUTABLE line changes only in its scope, with the Administrator's approved text (the Administrator, 2026-12-03).
- `.claude/settings.json`: 12 Bash deny rules stop the read allow rules from reading secrets (`.env` files, SSH keys, `.pem`/`.key` files, the name denylist, the environment).
- `.claude/settings.json`: the allow rules for `scripts/session_checkin.sh` and `python3 scripts/first_use_check.py` match the exact command or the command with arguments only.

Projects: take the new AGENTS.md and `.claude/settings.json` at the next kit-update (`scripts/sync_merge.py`). Nothing else.
