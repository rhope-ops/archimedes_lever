# Enforce relative-only `.txt` script links on private repos

- **Level:** PATCH (`25.1.2`)
- **Change:** `scripts/readme_script_check.py` now supports `readme-scripts: <N> relative` in `.check`, which hard-fails any `raw.githubusercontent.com` `.txt` link in `README.md`, `go.md`, or `audit-instructions:` files so future rounds/pushes cannot re-introduce broken HTTP 404 links on private repos. Updated `.claude/skills/round/SKILL.md` step 1 to match.
- **A project must:** Set `readme-scripts: 1 relative` in `.check` on private repos and sync to Kit `v25.1.2`.
