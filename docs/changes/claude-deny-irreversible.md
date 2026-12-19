MINOR
Adds 47 deny rules to `scripts/check_blocks.py` DENY and `.claude/settings.json` for 5 irreversible commands: a push to main or master, `rm` with recursive and force flags, a forced `git branch` delete, `gh repo delete` and `gh release delete`. `gh pr merge`, `gh api .../merge`, `rm -r`, `rm -f` and `git branch -d` stay allowed. Plan: `docs/plans/2026-12-19-deny-irreversible.md`.
Apps: nothing to do; the sync adds the rules first in `.claude/settings.json`. A commit message that quotes a denied form is blocked: write it to a file and use `git commit -F <file>`.
