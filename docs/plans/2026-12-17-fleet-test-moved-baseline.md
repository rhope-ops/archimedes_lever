# Plan: fleet test baseline leaves out files the app now owns (2026-12-17)

Problem: `scripts/fleet_test.sh v2.1.0 HEAD` (coordinator dry run, main, 2026-12-17 01:53Z) fails anax with "baseline sync failed (no valid baseline)". The v2.1.0 sync stops (exit 2, nothing written) on `docs/standards/app-ui-standard.md` and `app-layout-rules.md`: "not in the kit lock, and differs". Anax #407 owns them now; the candidate kit lists them in `ENGINE_MOVED_FILES` (part of `MOVED_FILES`) and no longer copies them, but v2.1.0 still does. So the v2.2.0 fleet test cannot judge anax at all. Blocks the kit v2.2.0 release.

Designs (simplest first):
- A. Baseline lane only: run the baseline kit's own `sync_baseline.py` through a small wrapper that removes from its `COPY_FILES` each path that (1) the candidate kit lists in `MOVED_FILES` and (2) the app owns (the file is there and is not in the app's `.check.lock` "files"). Nothing else changes. The wrapper prints one `NOTE baseline leaves out (moved, app-owned): ...` line in the lane's sync log. The baseline then keeps the app's own copies, unlocked, as the candidate does.
- B. When the baseline sync stops only on such files, judge the candidate alone (an empty baseline that excuses no failure). Parses the sync's text output; fails anax on any failure that is also on main, so it still cannot judge a kit change.
- C. Change anax (relock, re-add the files to its lock). Out of scope: another agent owns anax, and v2.1.0 would still copy over the app's files.

Choice: A. It is the coordinator's idea, it leaves the baseline equal to v2.1.0 for every file the app does not own (the other apps lock these files, so they get no change), and both lanes read the same app copies of the moved files (no doc swap that could excuse a failure).

Lane: B. `fleet_test.sh` is the release gate (deliver `release.md` step 2). Today an app with a stopped baseline sync always fails; after A, anax can pass when its candidate fails nothing that the baseline fails. That lets the gate pass more inputs (AGENTS.md hard rule 8 wording). The fresh reviewer may rule A if it reads this as a fix of a false failure.
- Old: a baseline sync that stops = app fails ("baseline sync failed (no valid baseline)").
- New: the same, except that the baseline sync does not write a path that the candidate kit lists as moved and that the app owns; such paths are named in a NOTE line.

Risks:
- The wrapper depends on the baseline sync reading `COPY_FILES` when it runs (true for v2.1.0: `tier_files` and `main` read the module global). If a later baseline differs, the sync fails and the app fails (fail safe, no pass).
- A path wrongly left out: only paths in the candidate's `MOVED_FILES` that the app does not lock; every other refusal still stops the sync and fails the app.
- No network beyond today (same clones); no new host.

Test (no network, invented data): the wrapper is `scripts/fleet_base_sync.py` (kit only, next to fleet_test.sh), with `--test`:
(1) the app owns a moved file that differs: it is left out and named; (2) a kit file the app changed that is NOT moved: not left out (the sync still stops); (3) the app locks the moved file (the other apps): not left out; (4) a moved file the app does not have: not left out; (5) a broken or missing lock: nothing left out (the sync then decides, as today). One end-to-end case runs the real baseline sync (this kit's own `sync_baseline.py`) in a temporary app repo with one owned moved file and shows rc 0 and the app's text kept. Mutations: drop condition (1) or (2) of A; a case fails. check.sh runs the self-test. Then a real run `FLEET_APPS=anax` by the coordinator (this session cannot clone anax).
