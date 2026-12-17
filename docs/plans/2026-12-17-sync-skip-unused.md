# Plan: the sync skips kit files a repo cannot use (2026-12-17, D1)

Problem: the per-app inventory (5 app mains, 2026-12-17) found 5 synced files no app runs after v2.2.0: in anax (the engine repo) `scripts/anax_stub.py`, `scripts/anax_warm.py`, `scripts/schima_stub.py`, `scripts/readme_script_check.py`; in schima `scripts/schima_stub.py`. Each is copied, locked and self-tested in every check run. The coordinator chose option (b): conditional rules, no per-app list (2026-12-17).

Designs (simplest first):
- A. Do nothing (5 small files).
- B. One function `unused_here(root)` in `sync_baseline.py`; `tier_files(tier, root)` drops its paths, so the sync neither copies nor locks them, and drift does not expect them. An untracked copy still on disk is named for deletion by hand.
- C. A per-app skip list in `.check.lock` or `sync_fleet.sh`. New lock data shape; Lane B risk.

Choice: B. The rules read only the repo itself, and leave out only a file git does not track (cached mode; a tracked copy stays synced and locked, so no kit file is left unlocked):
- `scripts/anax_stub.py`, `scripts/anax_warm.py`: skipped when `engine/app_html.py` and `tools/check_app_ui.py` exist (check.sh's own engine test).
- `scripts/schima_stub.py`: skipped when `scripts/schima.lock.json` does not exist. check.sh FAILs a Schima lock with no stub ("run the kit sync"), so a lock added later is never a silent skip.
Not skipped (review): `scripts/readme_script_check.py` (a check script; a `.check` line added later must not skip silently). Guards and hooks are never in the rules. `new_app.py` and `--lock-here` keep the full list (a new app has no such conditions yet; the next sync drops what it cannot use).

Risks: a skipped file that some other path needs (checked: no synced script imports these 4; FR-4 skips an absent stub; check.sh guards each call with `[ -f ... ]`); drift reports a skipped file as missing (B passes root to `tier_files` in drift too); the kit itself (no root passed: unchanged).

Test: `sync_test.py` cases: each rule on and off; the lock and the copy list leave out a skipped file; a leftover copy is named; drift shows no missing row for it. Full lane. Release: sync_baseline.py is not a PATCH CI-fix file, so MINOR (v2.2.0 if green before the relocks, else the next release).
