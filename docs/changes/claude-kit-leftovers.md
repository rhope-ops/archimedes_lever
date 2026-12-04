PATCH
- `scripts/sync_baseline.py`: a sync now copies `.github/workflows/reusable-branch-cleanup.yml`. The copied `branch-cleanup.yml` calls it by a local path, so in a project without it the daily run failed.
- `scripts/sync_baseline.py`: `docs/FIRST_USE.md` is added only on a first sync (no `.check.lock` yet). A synced project that deleted it keeps it deleted, and the sync prints one line that says so. A synced project that never had it does not get it either: copy it by hand if it is needed.
- `.claude/skills/personal-data/SKILL.md` and `scripts/git-hooks/pre-push`: the name-list step for Antigravity now points to `scripts/ag_setup.sh`, not GEMINI.md (removed from the fleet, 2026-12-04).

Projects: take the files at the next kit-update. Nothing else.
