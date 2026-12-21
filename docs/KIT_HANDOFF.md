# Kit handoff: archimedes_lever

Kit · v2.4.0 + SEC-FIX · 2026-12-21

Updated: 2026-12-21. Current release: `v2.4.0` (tag `v2.4` -> `160d30ed`). Full release notes: `docs/CHANGELOG.md`; fleet test record: `docs/releases/2.4.0-fleet-test.json`.

## Done (since 2026-12-14)

- `v2.2.0` (2026-12-18): UI/brand moved to Anax (`anax_stub.py`), docs-only CI detector (`scripts/docs_only.sh`), `toolchain.json`, `draft_fast`, `check_ps51_types.py`, `check_built_strings.py`, auto `--kit-install` in `scripts/check.sh`, `reusable-ps51.yml` content-last.
- `v2.3.0` (2026-12-19, PR #639): round standard (`scripts/check_round.py`), `docs/rules/python.md`, rule-guard audit cuts, docs-only CI skip, deny rules.
- `v2.3.1` (2026-12-19, PR #643): `docs/rules/python.md` stdin `-c` loader, `UNCONTROLLED.` DoD header marking (transition accepts old `UNCLASSIFIED.`), round intake builds the next round (#642).
- `v2.4.0` (2026-12-20, PRs #644, #645): warn-only Rule C7 naming, warn-only Rule C8 ASCII STE100 comments, warn-only `go.md` header check, stale `docs/standards/fleet-modules.md` cleanup. All 5 active apps passed fleet test; 3 frozen.
- `SEC-FIX` (2026-12-21, branch `antigravity/sec-fix-and-handoff`, PATCH for `v2.4.1`): `SECURITY.md` replaces `"the Administrator"` with `"maintainers"` (AGENTS.md Default 9); change note in `docs/changes/antigravity-sec-fix-and-handoff.md`.

## Do not

- Touch `nomos`, `poros`, or `chrysos`: frozen (the Administrator, 2026-12-14). Sync PRs nomos #56, poros #53, chrysos #51 closed; branches `claude/kit-2-1-0-sync` kept, do not delete.
- Edit `docs/NEXT_PROMPT.md` with kit-specific status: it is the template with `{{PROJECT_NAME}}` placeholders.

## Next coordinator (next MINOR `v2.5.0` and open audit items)

- Next MINOR (`v2.5.0`) header transition: drop old `UNCLASSIFIED.` acceptance from FG-HEADER and C1 T3 (`scripts/code_standard.py`) after apps move to `UNCONTROLLED.`.
- Next MINOR (`v2.5.0`) ratchet: promote warn-only Rule C7, Rule C8, and `go.md` header checks once active apps are clean.
- Audit item 6: deny writes to kit guard paths in synced repos (fresh review).
- Audit item 17: `scripts/session_checkin.sh` currently prints a reminder to run `--kit-install`; auto-install runs in `scripts/check.sh`.
- Gap: `POWERSHELL_UPDATECHECK=Off` is not set in `scripts/` or `.github/`.
- Unverified from 2026-12-14 (other repos): anax `fetch_file` SHA-256 (item 9) and lane speed (item 13); kanon weekly ps51/local-checks (item 14), T21/D4 tests (item 16), round e-mail rule exception after 2026-12-24 (item 11); branch-cleanup re-enablement (item 15).
- Unverified from 2026-12-14: ion Run-Tests empty result line; open bundle text mismatches (Kanon, Ion, Archon).

## Needs the Administrator

1. Runner VM: add vCPUs when home (audit item 1, option B).
2. Confirm whether `rhope-ops/logs` central log row for `v2.4.0` and `SEC-FIX` is logged.
3. Frozen repos (`nomos`, `poros`, `chrysos`), when ready: add `RHOPE_READ_TOKEN` secret (`ps51` fails without it after the engine relock) and `local-checks.yml` (after the VM upgrade).
4. Open choices from 2026-12-14: anax clean-up round key (`Y` moves items, `Enter` keeps them); schima DECISIONS row "Round id stays R03" superseded by R04 (confirm).
5. Older open check: Incident column of `docs/reviews/2026-12-10-check-incident-map.md`; drift check between account and kit skill copies.
