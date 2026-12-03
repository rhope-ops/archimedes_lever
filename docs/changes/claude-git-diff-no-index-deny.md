PATCH
- `.claude/settings.json`: a deny rule `Bash(git *diff*--no-index*)` blocks the explicit `git diff --no-index` file read; it matches only git diff commands, so commit messages and `git log --grep` that contain the text are not denied.
- `.claude/settings.json`: the allow rule `Bash(git diff *)` becomes 6 exact commands with no wildcard (`git diff --stat`, `--cached`, `HEAD`, `origin/main...HEAD` and its `--stat`/`--name-only` forms). Git picks no-index mode by itself when it gets 2 paths (even `HEAD` or `origin/x` can be a real path), so any wildcard rule leaks file contents; every other git diff now asks first. A deny rule `Bash(git *diff*--output*)` stops `git diff --output=<file>` from writing a file anywhere.
- `scripts/check_blocks.py`: the new deny rule is in `DENY`, so the check fails if a project deletes it.
- `.claude/settings.json`: `Bash(bash scripts/session_checkin.sh*)` becomes an exact rule plus a rule with a space before `*` (it runs outside the sandbox).

Projects: take the deny rule and the narrower allow rules at the next kit-update (`scripts/sync_merge.py` merges deny rules). Nothing else.
