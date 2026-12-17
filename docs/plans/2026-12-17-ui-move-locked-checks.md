# Plan: app checks run the locked Anax copy after the UI move (kit v2.2.0, engine-v88)

Status: cleared by fresh review (draft 3, 0 MAJOR; its 3 MINOR folded in). Lane A guard fix, hard rule 8. Plan PR 7 later moves these behind `anax_stub.py check`.

## Problem
UI move item 3 stops syncing `scripts/usaf_palette.py`, `docs/brand/usaf.{json,css}`, `scripts/build_teams_card.py`, `docs/templates/TEAMS_CARD.md`, `docs/brand/tiles.json`. Anax engine-v88 must add these 6 paths to its lock (`scripts/engine_files.py`). `check.sh` runs "usaf palette", "teams card", "app tiles" only when local files exist: an app that deletes the leftovers loses 3 checks with no message. Once the files leave `COPY_FILES`, `.check.lock` no longer hashes a local copy either. The warm-up runs only for apps with pages or `paste_bundles.json`, so FR-6 (#593) can fail on a fresh clone. Marks: apps never had `docs/brand/marks/` synced ("generated marks" runs only where `marks.json` exists: kit, Anax); no app check is lost.

## Designs (simplest first)
1. One resolver, `python3 scripts/anax_warm.py --path <rel>...` (reads `scripts/anax.lock.json` itself with the commit and path checks of `anax_stub.tool_path`; never loads or fetches the tool): prints each verified cached path (SHA-256 against `scripts/anax.lock.json`), or one FAIL line and exit 1. check.sh runs the cached `usaf_palette.py --app-root DIR` (fulcrum scan of the app, which must be a folder; tokens next to the script) and the app's own synced `tile_check.py --tiles <cached tiles.json>` (a kit file hashed by `.check.lock`, so its root is the app). `build_teams_card.py` already takes `--repo-root` and reads its template next to itself.
2. `anax_stub.py check <name>` (plan PR 7): larger, needs Anax tool changes.
3. Keep syncing the files: undoes the move.

## Choice
Design 1: small, no new host (the warm-up already fetches from GitHub, SHA-256 checked), fails closed.

## Rules (app = has `scripts/anax.lock.json`, not the engine repo)
- The resolver only checks the cache (SHA-256 against the lock) and never fetches or skips: the warm-up fetches first, alone; the steps run in parallel.
- Lock lists all files a step needs: run ONLY the locked copies. Any missing or wrong cache file: FAIL. A local leftover is never run; WARN "delete the leftover".
- Lock lists none or only some of them (pre-v88 or partial): FAIL "relock to engine-v88 or later", local copy or not.
- `ANAX_DIR` or `RADE_DIR` set: read `<dir>/<rel>` (as `anax_stub.py` and `anax_app.py`; no hash, so a WARNING line, as `anax_app.py` prints); a missing file there: FAIL.
- No lock: only the kit (`kit.config.json`) and Anax (`engine/app_html.py`) run their own local files, as now; any other repo never runs a local leftover. A repo with `docs/TEAMS_CARD.md` or app pages (`app/`, `engine/admin/`) and no lock: FAIL "lock Anax engine-v88". A repo with neither (logs, Schima) has no app UI: no tiles or fulcrum step, as for any repo without the files today.
- Warm-up: also runs when only `scripts/anax.lock.json` exists.

## Risks
- Anax v88 must lock the kit versions with the 2 flags: the flags land in the kit first; tell the coordinator the 6 paths and the order.
- `check.sh` is also edited by 2 other kit sessions: one helper, 3 step lines; merge main first.

## Test (offline fixtures in `scripts/check_sh_test.sh`; fake lock, cache written by the test)
(a) lock lists all, cache good: steps run the cached copies and PASS; a planted fulcrum in `app/x.css`, a stale `docs/TEAMS_CARD.md`, a retired tile each FAIL. (b) a cached script or data file with a wrong hash: FAIL; a data file missing with the script cached: FAIL. (c) lock lists, cache empty: FAIL. (d) local and locked both present: locked copy runs, WARN leftover; a local copy edited to exit 0 hides no finding. (e) lock lists none or some of the paths, local copy present or not: FAIL relock. (f) `ANAX_DIR` (and `RADE_DIR`) set: reads there; file missing there: FAIL. (g) no lock: no files and no UI: no step; `docs/TEAMS_CARD.md` or app pages: FAIL. Self-tests of `usaf_palette.py`, `tile_check.py`, `anax_warm.py` cover the flags and the resolver. Full `scripts/check.sh` passes in the kit.
