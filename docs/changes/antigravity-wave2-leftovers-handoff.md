MINOR

- `scripts/token_log.py`: import `sliced_skills` and `SKILL_PATH` directly from `scripts/skill_slice_guard.py` (with an `ImportError` fallback for one-step upgrades) and add `skill_slice_guard.py` to `UPDATE_FILES`.
- `scripts/social_preview.py`: load Fulcrum Minimal primitive colours (`ink`, `cream`, `ember`, `gold`) from `docs/brand/fulcrum.json` instead of hardcoding hex values.
- `scripts/nipr_guard.py`: add `NIPR-RECON` no-reconnaissance static checks and self-tests (migrated from `anax/scripts/no_recon.py`, allowing localhost `Loopback` `TcpListener`, `/api/ping`, and `Get-AddedByHit`).
- `docs/KIT_HANDOFF.md`: update from stale `2026-12-03` / `25.1.0` to `2026-12-05` / `25.1.2` with merged Wave 1–3 PRs (#362, #366, #367, #369–#374) and next release/Wave 4 steps.

Projects must do nothing until the next kit release sync (Wave 4); after syncing, `anax` can drop its duplicate `scripts/no_recon.py`.
