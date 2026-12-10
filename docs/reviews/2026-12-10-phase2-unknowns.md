# Phase 2a unknowns: shell files and the app HTML tool

Date: 2026-12-10. Plan: docs/plans/2026-12-10-unify-shell-in-anax.md, "Unknowns settled in Phase 2a before code".
Method: read-only search of kit main 50aaa9b and Anax main f7f11ec. No code changed.

## Result

Unknown 1 stopped Phase 2a, as the plan says: 2 files are shared with non-UI checks. The Administrator chose 1A and 2A (2026-12-10 17:18 CST).
Unknown 2 is settled: Anax `tools/anax_app.py`, as the plan recommends.

## Unknown 1: files the shell and the UI checks use

| File | Role | Shared with a non-UI check |
|---|---|---|
| `docs/templates/app-shell/` (`palette.css`, `shell-option-c.css`, `shell-chrome.html`, `shell-runtime.js`, `zip-store.js`) | Shell | No. Guards name them as data only: `check_fleet_reuse.py:26-30`, `check_blocks.py:71`, `release_guard.py:49` |
| `scripts/build_app_html.py` | Builder and UI check | **Yes.** `scripts/marks.py:35` imports `optimize_svg` ("generated marks" check, `check.sh:618`) |
| `docs/brand/marks/<mark>/*.svg` | Logos for the builder (`build_app_html.py:330-334`) | **Yes.** `marks.py:38`, `tile_check.py:35` |
| `scripts/check_app_ui.py`, `check_app_layout.py` (+ probe .js), `check_app_playwright.py` (+ probe .js), `ui_shots.py`, `shell_lists_test.py` (+ .js) | UI checks and helpers | No |
| `docs/brand/usaf.json`, `usaf.css`, `scripts/usaf_palette.py`, `fulcrum_palette.py`, `tile_check.py` | Palette and tile checks | Not used by a UI check. They stay in the kit |

`check_app_ui.py` and `check_app_layout.py` import `ui_system_level`, `discover_manifests` and `process_repo` from `build_app_html.py`. They must move with it.

Callers to change in Phase 2c: `check.sh` (32-34, 378, 403-416, 589-607), `drift.py:387-415`, `new_app.py`, `sync_baseline.py:133-159, 185-187, 285-291`, `sync_test.py:508-521`, `check_fleet_reuse.py`, `check_blocks.py:71`, `release_guard.py:49`, `release_guard_test.py:111-112`, `reusable-check.yml:73-89`, `reusable-local-checks.yml:152-160`, `reusable-audit-due.yml:57`, `.github/pull_request_template.md:21`, `AGENTS.md:54`, `.claude/skills/app-ui/SKILL.md`, `.claude/skills/verify/SKILL.md:74`. Several are guard files (hard rule 8): the fresh review must confirm that no guard gets weaker.

## Unknown 2: the tool that builds app HTML from the Anax lock

- Today: the kit syncs `build_app_html.py` and the shell into each app. `find_shell_dir` (`build_app_html.py:74-86`) falls back to the kit's shell.
- No Anax tool builds app HTML. `engine/anax_build.py` builds paste bundles only.
- `tools/anax_app.py` reads `anax.lock.json`, fetches each locked file into a cache and checks its SHA-256 (`fetch_locked`, lines 335-356). Apps reach it through `scripts/anax_stub.py`, which passes every argument through, so a new subcommand needs no stub change.
- `engine_files.py` can list the shell files by name, as it lists `tools/anax_app.py` (lines 27, 61-63).

Smallest change (REC):
1. Anax: move the assembler to `engine/app_html.py` with a shell-folder argument and no kit fallback; move the shell files.
2. Anax: add the assembler and the shell files by name in `engine_files.py`; engine-v86 then locks them.
3. Anax: add `anax_app.py html [--check]` (fetch the locked files, then run the locked assembler on `--app-root`).
4. Kit (2c): apps run `python3 scripts/anax_stub.py html --check` in place of `build_app_html.py --check`; drop the script and the shell from `sync_baseline.py`.

## Decisions (the Administrator chose 1A and 2A, 2026-12-10 17:18 CST)

1. `optimize_svg` (about 90 lines, `build_app_html.py:114-206`), used by `marks.py`:
   - A. Move it to a kit module `scripts/svg_optimize.py`; `marks.py` imports it; Anax keeps its own copy in the assembler. **REC: A** (the kit marks check keeps working; 2 copies to keep the same).
   - B. Move `marks.py` and the mark masters to Anax too (wider than the plan).
   - C. Keep `build_app_html.py` in the kit for `marks.py` only (2 builders stay; this fails the plan's goal).
2. Brand marks for the app build (the kit fallback at `build_app_html.py:334`):
   - A. The masters stay in the kit; the kit sync puts each app's marks in `app/src/marks`; the Anax assembler reads only the app's own marks. **REC: A** (confidence medium: the sync of app marks is not checked yet).
   - B. Anax locks the marks with the shell.

## Start gate for Phase 2a (from the handoff)

- Open PRs: kit 0, Anax 0 (2026-12-10 17:15 CST). Archon, Ion, Kanon and Schima were not checked from this session.
- Anax `window` workflow: still no green run on main (the last 3 runs were on `claude/window-test-driver`, cancelled). It runs on the local runner.
