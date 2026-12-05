# Kit handoff: archimedes_lever

Updated: 2026-12-05 — Kit `25.1.2` (Fleet remediation Waves 1–3 Lane A/B/C + NIPR-AMSI guard merged; ready for kit release + Wave 4 fleet sync).

## State

- `KIT_VERSION` is `25.1.2` (`docs/changes/` holds unreleased change notes, including MAJOR rule changes from PR #370, ready to roll into the next kit release `26.0.0`).
- **Merged on `origin/main`:**
  - PR #362 — Fleet remediation plan (`docs/plans/2026-12-05-fleet-remediation.md`).
  - PR #366 — Wave 2 workflow twin drift fixes & release pins.
  - PR #367 — Lane C S3 CodeQL weekly schedule.
  - PR #369 — Wave 3 Lane A docs cleanup (stale repo names, links, plans/reviews).
  - PR #370 — Lane C rules/settings alignment (S1/S9/DEC 3/PREFERENCES dedupe/`preset: dod`).
  - PR #371 — Lane C test speed & duplicate E501 removal (S4/S7/S12).
  - PR #372 — Wave 2 script cleanup (`sync_test` `setUpClass`, batched content scan, `check_settings` migration removal, probe deletion).
  - PR #373 — Wave 1 `check.sh` concurrency semaphore, 3-way CI sharding (`CHECK_SHARD`), fast-lane changed-only `shellcheck`, `check_sh_test.sh` & `bloat_check` timing fixes.
  - PR #374 — Permanent `NIPR-AMSI` static guard in `scripts/nipr_guard.py`.

## Next

- Cut one kit release PR per DEC 4 (roll `docs/changes/` into `docs/CHANGELOG.md`, bump `KIT_VERSION` to `26.0.0`, tag `v26.0.0`).
- Run Wave 4 `kit-update` fleet sync across `anax`, `archon`, `ion`, `kanon`, and `schima` (`mode: "cached"`).
