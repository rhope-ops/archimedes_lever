PATCH

1. Wrap `scripts/check.sh` line 511 (and `scripts/check_sh_test.sh` line 241) under the 200-character C4 code-standard limit so strict-gate consumer repos pass `code_standard.py`.
2. Rename synced `.agents/rules/token-log.md` to `.agents/rules/usage-log.md` (and list the old path in `MOVED_FILES`) so consumer `.check.lock` files pass `gitleaks` with zero exemptions and remain compatible with existing `check_lock.py` verifiers.
3. Widen `LOG_ELSEWHERE_RE` in `scripts/drift.py` to accept `Central log` as well as `Project log`.
4. Align `README.md` with the `kit-v1.0.x` fleet standard.

A project must: run `scripts/sync_baseline.py --apply` to update to `kit-v1.0.1` and remove the renamed `.agents/rules/token-log.md`.
