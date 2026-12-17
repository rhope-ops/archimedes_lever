# Plan: the sync skips 3 kinds of kit files a repo cannot use (2026-12-17, D1)

Problem: the per-app inventory (5 app mains, 2026-12-17) found 5 synced files no app runs after v2.2.0: in anax (the engine repo) `scripts/anax_stub.py`, `scripts/anax_warm.py`, `scripts/schima_stub.py`, `scripts/readme_script_check.py`; in schima `scripts/schima_stub.py`. Each is copied, locked and self-tested in every check run. The coordinator chose option (b): conditional rules, no per-app list (2026-12-17).

Designs (simplest first):
- A. Do nothing (5 small files).
- B. One function `unused_here(root)` in `sync_baseline.py`; `tier_files(tier, root)` drops its paths, so the sync neither copies nor locks them, and drift does not expect them. A copy still on disk is named as a leftover to delete by hand.
- C. A per-app skip list in `.check.lock` or `sync_fleet.sh`. New lock data shape; Lane B risk.

Choice: B. The rules read only the repo itself:
- `scripts/anax_stub.py`, `scripts/anax_warm.py`: skipped when `engine/app_html.py` exists (the engine repo runs its own copies; check.sh takes the engine branch).
- `scripts/schima_stub.py`: skipped when `scripts/schima.lock.json` does not exist (nothing to fetch).
- `scripts/readme_script_check.py`: skipped when `.check` has no `readme-scripts:` line (check.sh runs the step only with that line).
A repo that later adds the lock file or the `.check` line gets the file at its next sync. Guards and hooks are never in the rules. `new_app.py` and `--lock-here` keep the full list (a new app has no such conditions yet; the next sync drops what it cannot use).

Risks: a skipped file that some other path needs (checked: no synced script imports these 4; FR-4 skips an absent stub; check.sh guards each call with `[ -f ... ]`); drift reports a skipped file as missing (B passes root to `tier_files` in drift too); the kit itself (no root passed: unchanged).

Test: `sync_test.py` cases: each rule on and off; the lock and the copy list leave out a skipped file; a leftover copy is named; drift shows no missing row for it. Full lane. Release: sync_baseline.py is not a PATCH CI-fix file, so MINOR (v2.2.0 if green before the relocks, else the next release).
