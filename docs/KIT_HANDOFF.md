# Kit handoff: archimedes_lever

Kit · v3.2.0 · 2026-12-30

Updated: 2026-12-30. Release in this commit: `v3.2.0`. The tag comes from `release.yml` after the merge. What changed: `docs/CHANGELOG.md`. Test record: `docs/releases/3.2.0-fleet-test.json`.

## Done (since 2026-12-14)

- `v2.2.0` (2026-12-18): UI/brand moved to Anax (`anax_stub.py`), docs-only CI detector (`scripts/docs_only.sh`), `toolchain.json`, `draft_fast`, `check_ps51_types.py`, `check_built_strings.py`, auto `--kit-install` in `scripts/check.sh`, `reusable-ps51.yml` content-last.
- `v2.3.0` (2026-12-19, PR #639): round standard (`scripts/check_round.py`), `docs/rules/python.md`, rule-guard audit cuts, docs-only CI skip, deny rules.
- `v2.3.1` (2026-12-19, PR #643): `docs/rules/python.md` stdin `-c` loader, `UNCONTROLLED.` DoD header marking (transition accepts old `UNCLASSIFIED.`), round intake builds the next round (#642).
- `v2.4.0` (2026-12-20, PRs #644, #645): warn-only Rule C7 naming, warn-only Rule C8 ASCII STE100 comments, warn-only `go.md` header check, stale `docs/standards/fleet-modules.md` cleanup. All 5 active apps passed fleet test; 3 frozen.
- `v3.0.0` (2026-12-22, PRs #646 to #649, #651, #652): hard checks, PowerShell tests on 5.1 only, agent instructions in strict ASD-STE100.
- `v3.1.0` (2026-12-30, PR #656): go.md always shows the current round (`scripts/check_round.py`), and a change of only go.md is docs only.
- `v3.2.0` (2026-12-30, PR #658): a round does what the Administrator asked for (round skill items 8 to 13, `scripts/check_round.py` (g) to (l)).

## Do not

- Edit `docs/NEXT_PROMPT.md` with kit-specific status: it is the template with `{{PROJECT_NAME}}` placeholders.

## Next coordinator

- Plugin (`release.md` "Plugin skills"): copy `audit` `full-audit.md` item 3, and `instructions` without the "Pressure" table and with strict ASD-STE100. `delegate` waits: two versions of it would make sessions act in two ways.
- After the tag: make sure that `v3.2.0` and `v3.2` are on origin. Sync one app after the other: Kanon, Schima, Archon (after its Round R19 repair), Ion (after its script merge), Anax (after its Teams round; its main is frozen for all else). Chrysos had no fleet test of 3.2.0. The Administrator paused Nomos and Poros on 2026-12-22.
- One word for a round with a skipped step: the round skill says NEEDS REVIEW, and the next Anax engine shows NOT COMPLETE. Make them the same in the next kit change.
- `scripts/sync_fleet.sh` turns on auto-merge; its switch `--no-auto-merge` does not. For an app that waits, open no sync pull request with auto-merge.
- Proposal, not approved: `.claude/skills/deliver/identity.md` names the new banner in place of the Fulcrum card, and the blue triangle in place of the red triangle emoji.
- Audit item 17: `scripts/session_checkin.sh` currently prints a reminder to run `--kit-install`; auto-install runs in `scripts/check.sh`.
- Unverified from 2026-12-14 (other repos): anax `fetch_file` SHA-256 (item 9) and lane speed (item 13); kanon weekly ps51/local-checks (item 14), T21/D4 tests (item 16), round e-mail rule exception after 2026-12-24 (item 11); branch-cleanup re-enablement (item 15).
- Unverified from 2026-12-14: ion Run-Tests empty result line; open bundle text mismatches (Kanon, Ion, Archon).

## Needs the Administrator

1. Runner VM: add vCPUs when home (audit item 1, option B).
2. Confirm whether `rhope-ops/logs` central log row for `v2.4.0` is logged.
3. `nomos`, `poros` (paused) and `chrysos`: add `RHOPE_READ_TOKEN` secret (`ps51` fails without it after the engine relock) and `local-checks.yml` (after the VM upgrade).
4. Open choices from 2026-12-14: anax clean-up round key (`Y` moves items, `Enter` keeps them); schima DECISIONS row "Round id stays R03" superseded by R04 (confirm).
5. Older open check: Incident column of `docs/reviews/2026-12-10-check-incident-map.md`; drift check between account and kit skill copies.
