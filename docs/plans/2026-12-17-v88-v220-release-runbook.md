# Runbook: Anax engine-v88 and kit v2.2.0 (2026-12-17)

Goal: when AG says Anax is done, cut engine-v88, relock and sync the apps, delete leftover files. Order: DEC 2026-12-16.
Done: ion, schima, archon, kanon main: `anax.lock.json` tag `engine-v88`. All 5 active apps: `.check.lock` `2.2.0`, no leftover file, CHECK PASS.
Source: read-only checks on kit `21197c6`, app mains of 2026-12-16 (ion `91357dc`, schima `b36b084`, archon `6eb55f2`, kanon `12d011d`, anax `d393e5a`).

## Pre-checks (run 2026-12-17)

1. `python3 scripts/release_smoke.py --check-runs 1` (full-history checkout, kit `21197c6`): RELEASE SMOKE FAIL, 2 problems.
   `.agents/hooks.json` names `scripts/ag_setup.sh` and `scripts/first_use_check.py`; a fresh cached clone has neither before install.
   Both calls have a `[ ! -f <file> ] ||` test and run after `check.sh --kit-install` in the same hook, so the hook does not fail open.
   The static path scan in `command_paths()` does not see that test. Came in with `a8af1878` (after v2.1.0). check.sh in the clone: CHECK PASS.
   Fix before the release PR (`release.yml` job `smoke` must pass): kit PR #601 leaves out only the 2 exact guarded SessionStart calls.
   With it: RELEASE SMOKE PASS. Lane B (the check passes more inputs, hard rule 8) and a rule-freeze exception (Project rules).
2. Fleet test `scripts/fleet_test.sh v2.1.0 21197c6f <new dir>` (dry run, current main): 4 of 5 pass. ion, kanon: the same project-check
   FAIL on base and candidate. schima: tool says fail; cause: both lanes ran at once ("Another copy of Schima is already
   running"); alone: CHECK PASS. For the release record, run with `FLEET_JOBS=1`, or run schima again alone.
3. Release pace: v2.1.0 tag `e2df2f1` was cut 2026-12-14 09:03 CT. A MINOR release needs 7 days: v2.2.0 not before 2026-12-21 09:03 CT,
   unless the Administrator writes the `extra_release` words in their own message (`release.md` step 1). Given in this session:
   "I APPROVE THE EARLY-RELEASE" (2026-12-16 21:36 CST, 2026-12-17T03:36Z). The release session copies these words and time.

## Apps

Active (`scripts/sync_fleet.sh` APPS): anax, archon, ion, kanon, schima. Frozen 26-12-08, no sync, no relock: nomos, poros, chrysos.
Relock (each app clone, new branch; the app's `docs/MAINTAINER_GUIDE.md` steps): copy the stub from anax `docs/make-an-app.md` at
`engine-v88`; `python3 scripts/anax_stub.py lock engine-v88`; the app's build (ion: `python3 scripts/flow_unpacked.py && python3
scripts/anax_stub.py build --no-ps1-twin`); `python3 scripts/anax_stub.py verify` ends `problems=0`; add a DECISIONS row. anax: no relock.
Sync (kit session, after the v2.2.0 tag): `scripts/sync_fleet.sh v2.2.0 --dry-run`, then `scripts/sync_fleet.sh v2.2.0`.
Leftover files to delete by hand after the sync (the sync names them; it does not delete a moved file). Found on main now:

| App | Engine-moved (UI standards, app shell; now read from the v88 lock) | Kit #599 UI move | Old UI checks |
|---|---|---|---|
| ion, schima, kanon | `docs/standards/{app-layout-rules,app-ui-standard,ui-before-after}.md`, `docs/templates/app-shell/{palette.css,shell-chrome.html,shell-option-c.css,shell-runtime.js,zip-store.js}` (8) | `docs/brand/{tiles.json,usaf.css,usaf.json}`, `docs/templates/TEAMS_CARD.md` (4) | none |
| archon | the same 8 | the same 4 | `scripts/check_app_layout.py`, `scripts/check_app_layout_probe.js` |
| anax | keep: anax holds the canonical copies | keep | none |

Not found in any app: `scripts/build_teams_card.py`, `scripts/usaf_palette.py`, `scripts/build_teams_card_test.py`, `docs/brand/marks/`,
every `KIT_ONLY_FILES` path. Run the search again on the day: a sync PR can add or remove files.

## Order

| # | Step | Who | Administrator yes? |
|---|---|---|---|
| 1 | Merge kit #601 smoke fix (pre-check 1) | kit session | Yes (Lane B + freeze exception) |
| 2 | AG says Anax done; cut `engine-v88` by the Anax release steps | Anax session | Per Anax rules |
| 3 | Check v88 locks the 6 #599 paths: `python3 scripts/engine_files.py --lock` in anax at the v88 commit | kit session | No |
| 4 | Merge kit #599 (UI move 3b) | kit session | Yes (Lane B) |
| 5 | Relock ion, schima, archon, kanon to engine-v88 (one PR each, Lane A) | app sessions | No |
| 6 | Kit v2.2.0 release PR, fleet test on its head, merge; `release.yml` tags | kit session | `extra_release` given 2026-12-16 21:36 CST |
| 7 | `scripts/sync_fleet.sh v2.2.0` (auto-merge sync PRs, Lane A) | kit session | No |
| 8 | Delete leftover files (table above), one PR per app, Lane A | app sessions | No |
| 9 | Master AG prompt | coordinator | No |

Risks: steps 5 and 7 can both touch an app in one day: do step 5 first, then sync. A guard change in any step is Lane B.
