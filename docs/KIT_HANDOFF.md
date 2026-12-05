# Kit handoff: archimedes_lever

Updated: 2026-12-05 — Kit `26.0.0` (41 change notes rolled into `docs/CHANGELOG.md`, `KIT_VERSION` and `toolchain.json` bumped to `26.0.0`; ready to tag `v26.0.0` and run Wave 4 fleet sync).

## State

- `KIT_VERSION` and `toolchain.json` are `26.0.0` (`docs/changes/` cleared after rolling all 41 unreleased notes into `docs/CHANGELOG.md`).
- **Merged on `origin/main` (Waves 1–3 + NIPR guards):**
  - PR #362 — Fleet remediation plan (`docs/plans/2026-12-05-fleet-remediation.md`).
  - PR #366 — Wave 2 workflow twin drift fixes & release pins.
  - PR #367 — Lane C S3 CodeQL weekly schedule.
  - PR #369 — Wave 3 Lane A docs cleanup (stale repo names, links, plans/reviews).
  - PR #370 — Lane C rules/settings alignment (S1/S9/DEC 3/PREFERENCES dedupe/`preset: dod`).
  - PR #371 — Lane C test speed & duplicate E501 removal (S4/S7/S12).
  - PR #372 — Wave 2 script cleanup (`sync_test` `setUpClass`, batched content scan, `check_settings` migration removal, probe deletion).
  - PR #373 — Wave 1 `check.sh` concurrency semaphore, 3-way CI sharding (`CHECK_SHARD`), fast-lane changed-only `shellcheck`, `check_sh_test.sh` & `bloat_check` timing fixes.
  - PR #374 — Permanent `NIPR-AMSI` static guard in `scripts/nipr_guard.py`.
  - PR #375 — Wave 2 leftovers (`sliced_skills` dedupe, `social_preview` `fulcrum.json` primitives, `NIPR-RECON` guard) and `KIT_HANDOFF.md` refresh.

## Next

- Merge the `v26.0.0` release PR after fresh `0 MAJOR` review + green public CI, then tag `v26.0.0` on the merge commit and push `refs/tags/v26.0.0`.
- Run Wave 4 `kit-update` fleet sync to `v26.0.0` across `anax`, `archon`, `ion`, `kanon`, and `schima` (`mode: "cached"`).

