PATCH
- `.claude/settings.json`: a deny rule `Bash(git *diff*--no-index*)` blocks the explicit `git diff --no-index` file read; it matches only git diff commands, so commit messages and `git log --grep` that contain the text are not denied.
- `.claude/settings.json`: the allow rule `Bash(git diff *)` becomes `Bash(git diff HEAD*)`, `Bash(git diff origin/*)` and `--stat`, `--name-only`, `--numstat` with `origin/*`. Git picks no-index mode by itself for `git diff <path> <path>` with no revision, so that form now asks first; a diff with a revision refuses paths outside the repo.
- `scripts/check_blocks.py`: the new deny rule is in `DENY`, so the check fails if a project deletes it.
- `.claude/settings.json`: `Bash(bash scripts/session_checkin.sh*)` becomes an exact rule plus a rule with a space before `*` (it runs outside the sandbox).

Projects: take the deny rule and the narrower allow rules at the next kit-update (`scripts/sync_merge.py` merges deny rules). Nothing else.
