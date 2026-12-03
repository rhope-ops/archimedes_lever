PATCH
- `.claude/settings.json`: a deny rule `Bash(git *--no-index*)` stops `git diff --no-index` (allowed by `Bash(git diff *)`) from reading any file outside git, such as SSH keys or a `.env` file, without a prompt.
- `.claude/settings.json`: `Bash(bash scripts/session_checkin.sh*)` becomes an exact rule plus a rule with a space before `*` (it runs outside the sandbox).

Projects: take the deny rule at the next kit-update (`scripts/sync_merge.py` merges deny rules). Nothing else.
