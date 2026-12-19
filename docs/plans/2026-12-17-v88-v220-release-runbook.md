# Runbook: Anax engine-v88 and kit v2.2.0 (2026-12-17)

Goal: when AG says Anax is done, cut engine-v88, relock and sync the apps, delete leftover files. Order: DEC 2026-12-16.
Done: ion, schima, archon, kanon main: `anax.lock.json` tag `engine-v88`. All 5 active apps: `.check.lock` `2.2.0`, no leftover file, CHECK PASS.
Source: read-only checks on kit `21197c6`, app mains of 2026-12-16 (ion `91357dc`, schima `b36b084`, archon `6eb55f2`, kanon `12d011d`, anax `d393e5a`).
Dry run 2026-12-17 (kit `d47c7f8`, ion `ffdd1b7`, kanon `28949dd`, anax `6a27b41`, #446 `eda0574`): gaps G1-G10 and evidence in
`docs/reviews/2026-12-17-v88-v220-dry-run.md`. The steps below include its fixes.

## Pre-checks (run 2026-12-17)

1. `python3 scripts/release_smoke.py --check-runs 1` (full-history checkout, kit `21197c6`): RELEASE SMOKE FAIL, 2 problems.
   `.agents/hooks.json` names `scripts/ag_setup.sh` and `scripts/first_use_check.py`; a fresh cached clone has neither before install.
   Both calls have a `[ ! -f <file> ] ||` test and run after `check.sh --kit-install` in the same hook, so the hook does not fail open.
   The static path scan in `command_paths()` does not see that test. Came in with `a8af1878` (after v2.1.0). check.sh in the clone: CHECK PASS.
   Fix before the release PR (`release.yml` job `smoke` must pass): kit PR #601 leaves out only the 2 exact guarded SessionStart calls.
   With it: RELEASE SMOKE PASS. Done: #601 merged (`ef9a51e`).
2. Fleet test `scripts/fleet_test.sh v2.1.0 21197c6f <new dir>` (dry run, current main): 4 of 5 pass. ion, kanon: the same project-check
   FAIL on base and candidate. schima: tool says fail; cause: both lanes ran at once ("Another copy of Schima is already
   running"); alone: CHECK PASS. Fixed: #604 runs the Schima lanes one at a time.
3. Release pace: v2.1.0 tag `e2df2f1` was cut 2026-12-14 09:03 CT. A MINOR release needs 7 days: v2.2.0 not before 2026-12-21 09:03 CT,
   unless the Administrator writes the `extra_release` words in their own message (`release.md` step 1). Given in this session:
   "I APPROVE THE EARLY-RELEASE" (2026-12-16 21:36 CST, 2026-12-17T03:36Z). The release session copies these words and time.

## Apps

Active (`scripts/sync_fleet.sh` APPS): anax, archon, ion, kanon, schima. Frozen 26-12-08, no sync, no relock: nomos, poros, chrysos.
Relock: exact commands in "Steps" below. Do not copy the stub from anax `docs/make-an-app.md`: the kit syncs `scripts/anax_stub.py` (G3).
Sync (kit session, after the v2.2.0 tag): `scripts/sync_fleet.sh v2.2.0 --dry-run`, then `scripts/sync_fleet.sh v2.2.0`.
Leftover files to delete by hand after the sync. `sync_fleet.sh` does not show the list (G6): run the dry run of step 8. Found on main now
(the dry run of 2026-12-17 names the same files):

| App | Engine-moved (UI standards, app shell; now read from the v88 lock) | Kit #599 UI move | Old UI checks |
|---|---|---|---|
| ion, schima, kanon | `docs/standards/{app-layout-rules,app-ui-standard,ui-before-after}.md`, `docs/templates/app-shell/{palette.css,shell-chrome.html,shell-option-c.css,shell-runtime.js,zip-store.js}` (8) | `docs/brand/{tiles.json,usaf.css,usaf.json}`, `docs/templates/TEAMS_CARD.md` (4) | none |
| archon | the same 8 | the same 4 | `scripts/check_app_layout.py`, `scripts/check_app_layout_probe.js` |
| anax | keep: anax holds the canonical copies | keep | none |

Not found in any app: `scripts/build_teams_card.py`, `scripts/usaf_palette.py`, `scripts/build_teams_card_test.py`, `docs/brand/marks/`,
every `KIT_ONLY_FILES` path. Run the search again on the day: a sync PR can add or remove files.

## Steps

| # | Step | Who | Administrator yes? |
|---|---|---|---|
| 1 | Done: kit #601 smoke fix merged | kit session | Given |
| 2 | Before the tag, in #446: the kit main `scripts/usaf_palette.py` (with `--app-root`) and the 6 entries out of Anax `.check.lock` (G2); reword the comment at `docs/templates/app-shell/shell-runtime.js:333` so it has no word "disabled" (G4). Then cut `engine-v88` by the Anax release steps | Anax child session (G2, G4 fixes); Anax session (tag) | Yes (#446 is Lane B) |
| 3 | Check v88 (commands A) | kit session | No |
| 4 | Merge kit #599 (UI move 3b) | kit session | Yes (Lane B): the session confirms the Administrator's yes for the #599 head commit before the merge |
| 5 | Relock ion, schima, archon, kanon to engine-v88 (commands B), one PR each | app sessions | Archon and Schima: yes for the `.check` change on the relock PR head (G1, Lane B); others no |
| 6 | Kit v2.2.0 release PR (deliver `release.md` step 2), fleet test on its head, merge; `release.yml` tags | kit session | `extra_release` given 2026-12-16 21:36 CST |
| 7 | Sync (commands C); add label `large-change` to the 5 sync PRs (G5) | kit session (sync); coordinator (label) | Label only (pr-guard `large-change`) |
| 8 | Delete leftover files (commands D), one PR per app, Lane A | app sessions | No |
| 9 | Master AG prompt | coordinator | No |

A. Step 3, in an anax clone (expect `6`, then `USAF PASS`):
```
git fetch origin tag engine-v88 && git checkout engine-v88
python3 scripts/engine_files.py --lock | grep -cE '"path": "(scripts/usaf_palette\.py|scripts/build_teams_card\.py|docs/brand/tiles\.json|docs/brand/usaf\.json|docs/brand/usaf\.css|docs/templates/TEAMS_CARD\.md)"'
python3 scripts/usaf_palette.py --app-root .
grep -c ' disabled ' docs/templates/app-shell/shell-runtime.js
```
The last line must print `0`. Any other result: stop; the v88 gaps G2 or G4 are open.

B. Step 5, in each app clone on a new branch `claude/relock-engine-v88` (in this order):
```
python3 scripts/anax_stub.py lock engine-v88
python3 scripts/anax_stub.py html
```
Then ion: `python3 scripts/flow_unpacked.py && python3 scripts/anax_stub.py build --no-ps1-twin && python3 scripts/build_paste.py`.
Schima, archon, kanon: `python3 scripts/anax_stub.py build`. Kanon also: rebuild the round bundles that name the old engine,
`python3 scripts/build_readme.py`, and update `tests/test_kanon_webbridge_routes.py` (`tutorialDone`) and the `RADE_DIR`
cases (v88 has no `RADE_DIR`) (G4). Archon: `.check` `content-max-bytes: 4500000`; Schima: add `content-max-bytes: 2500000`
(G1, Lane B: in the relock PRs only; the session merges after the Administrator's yes for its head commit. Ask also whether the rule freeze to 26-12-24 covers an app `.check` limit). Then in each app:
```
python3 scripts/anax_stub.py verify
python3 scripts/anax_stub.py html --check && python3 scripts/anax_stub.py build --check
bash scripts/check.sh
```
`verify` ends `problems=0`; `check.sh` ends `CHECK PASS`. Add a `docs/DECISIONS.md` row that names engine-v88. anax: no relock.

C. Step 7, in the kit session. First attach anax, archon, ion, kanon, schima with push access, and set a noreply `user.email` (G7):
```
scripts/sync_fleet.sh v2.2.0 --dry-run
scripts/sync_fleet.sh v2.2.0
```
On each sync PR the first ps51 run must show `PASS Schima cache filled and verified` (ion, archon, kanon; G8).

D. Step 8, in each app clone after its sync PR merged, with a kit clone at `v2.2.0` in `<kit>`:
```
python3 <kit>/scripts/sync_baseline.py --baseline <kit>
```
Delete each file the line "These files moved or were renamed in the kit" names (archon: 14, the others: 12; anax: none).

Risks: steps 5 and 7 can both touch an app in one day: do step 5 first, then sync; without it the 3 locked UI steps only WARN
(soft) in the sync PR. A guard change in any step is Lane B. Bundle sizes come from #446, not the final v88: run step 5 again
if v88 changes the engine.
