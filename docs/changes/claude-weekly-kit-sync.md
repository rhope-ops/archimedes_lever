MINOR
- `.github/workflows/reusable-kit-sync.yml` and the caller template `docs/templates/workflows/kit-sync.yml`: each Monday (and on demand) GitHub takes the kit's newest release tag, runs `scripts/sync_baseline.py --apply` and `scripts/check.sh`, and opens one pull request when files change (a draft when the check fails or a MAJOR row is in range). It never merges (agent-use review item 1).
- `.claude/skills/deliver/SKILL.md` "Release" step 1: the Administrator's standing request for one release each Monday when `docs/changes/` holds a note (item 2; exact text approved 2026-12-03).
- `.claude/skills/kit-update/SKILL.md`: one line on which sync steps the workflow does.

Projects: add `.github/workflows/kit-sync.yml` from the template, pinned to the kit commit, at the next kit-update (a guard file: the Administrator asked for it on 2026-12-03).
