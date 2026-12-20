MINOR
Rules C7 and C8 warn-only checks, unified go.md header warning, and stale fleet-modules reference cleanup (`OPUS-REC`, 2026-12-20; target `v2.4.0`).
- `docs/code-standard.md`: updated C7 (unified fleet naming) and C8 (ASCII `.ps1`/`.psm1` comments, ASD-STE100 prose sentences `<=25` words); both warn-only in `v2.4.0`.
- `scripts/code_standard.py` and `scripts/code_standard_test.py`: added warn-only `c7` (frozen PS approved verbs, hyphenless PS names, `snake_case` `.ps1`/`.psm1` filenames, non-`snake_case` Python `def` names with stdlib exemptions) and `c8` (non-ASCII `.ps1`/`.psm1` comments, prose comment sentences `>25` words with exemptions) checks and unit tests.
- `scripts/check_round.py`: added a warn-only check for the unified `go.md` header line `Updated: YYYY-MM-DD (Round R<N>, Anax engine-v<N>, kit <X.Y.Z>, build <id>).`.
- `docs/standards/fleet-modules.md`: removed the stale `Invoke-AnaxBridgeSmoke` reference.
A project must do nothing for this release: all new checks are warn-only in `v2.4.0`. Ratchet promotion is planned for `v2.4.1`.
