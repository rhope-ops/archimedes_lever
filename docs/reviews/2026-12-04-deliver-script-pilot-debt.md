# Fleet debt: deliver script pilot (audit wave 5, 2026-12-04)

- Scope: new check entry point `scripts/deliver.py` (its self-test runs in `scripts/check.sh`), and one paragraph in the `deliver` skill above its steps (`docs/plans/2026-12-04-deliver-script-pilot.md`).
- Measured: 2026-12-04 (America/Chicago 2026-12-03), with this branch's scripts. `scripts/deliver.py` and `scripts/deliver_test.py` are in `sync_baseline.KIT_ONLY_FILES`, so a sync never copies them to a project; `check.sh` runs the self-test only where the file exists.

| Change | Fails today | Fix plan |
|---|---|---|
| `scripts/deliver.py` self-test in `scripts/check.sh` | Nothing in a fleet repo: the file is kit only, and `selftest` skips a file that is not there (no SKIP line is added for a missing kit-only file in a project) | None needed. If the pilot keeps the script, a later change moves it to `COPY_FILES` with its own debt record. |
| `deliver` skill paragraph "Kit pilot" | Nothing: it applies only "where `scripts/deliver.py` exists", and no check reads it | Projects take the text at the next kit-update; it has no effect there. |

debt-check: f07c0f18a2ab
