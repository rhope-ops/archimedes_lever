# Phase 2 briefs: the shell moves to Anax

Plan: `docs/plans/2026-12-10-unify-shell-in-anax.md`, rows 2a to 2d. Unknowns settled in `docs/reviews/2026-12-10-phase2-unknowns.md` (the Administrator chose 1A and 2A, 2026-12-10 17:18 CST). Mode: narrow (one child at a time, rows in order), because each row needs the one before it.

Runners: every fleet self-hosted job runs on the `rhope-vm-<repo>` Hyper-V VMs (label ps51; `rhope-vm-desktop`, label desktop-vm, on Anax). No test, hook or app script runs on the Administrator's own desktop (the Administrator, 2026-12-11).

Overnight authority (the Administrator, 2026-12-10 about 21:42 CST, relayed with their Allow: "don't bother me once overnight. handle everything yourself." and, asked whether merges wait for him, "nope, merge it."): tonight the coordinator merges a PR, Lane B included, when its checks pass on the VM runners and the coordinator's own fresh review passes. No question goes to the Administrator overnight; the morning summary lists every merge.

Common rules: the Phase 1 briefs "Common rules" apply (`docs/plans/2026-12-10-phase1-briefs.md`). Each child reads its repo AGENTS.md first. The coordinator merges; a child never merges.

## Gate for 2a

Anax #378 (window test, DEC 3 buttons) is merged and the `window` workflow shows all 3 shards green on Anax main.

## A2 · Anax child: row 2a (shell, HTML build, UI checks into Anax)

Do the "Smallest change" steps 1 to 3 of the unknowns review, plus decision 1A for Anax:

1. Move the assembler from the kit `scripts/build_app_html.py` to Anax `engine/app_html.py`, with a shell-folder argument and no kit fallback. It keeps its own copy of `optimize_svg` (decision 1A). It reads only the app's own marks from `app/src/marks` (decision 2A).
2. Move the shell files (`docs/templates/app-shell/`: `palette.css`, `shell-option-c.css`, `shell-chrome.html`, `shell-runtime.js`, `zip-store.js`) and the UI checks (`check_app_ui.py`, `check_app_layout.py` and probe, `check_app_playwright.py` and probe, `ui_shots.py`, `shell_lists_test.py` and .js) into Anax. `check_app_ui.py` and `check_app_layout.py` need `ui_system_level`, `discover_manifests` and `process_repo` from the assembler.
3. List the assembler and the shell files by name in `engine_files.py`, so engine-v86 locks them.
4. Add `anax_app.py html [--check]`: fetch the locked files, then run the locked assembler on `--app-root`.

- Proof: for each active app (Archon, Ion, Kanon, Schima), the new `html` output is byte-identical to its committed `app/*.html` built by the kit today (run in a temp copy; invented data only).
- Lane: A if the fresh review says it weakens no guard and widens no access; else B.
- Size: split over 400 changed lines (move PR, then `anax_app.py html` PR).
- Do not: tag a release, change `VERSION` or the README engine line, or touch kit files.

## Then (coordinator)

- 2b: release engine-v86 by the deliver skill after A2 is merged (it also carries the #378 engine change). The Kanon runner test that still fails (WebBridge PnP bootstrap: the engine forces non-interactive on the runner service) needs an Anax fix that nobody has written yet: add it to A2 or a separate Anax PR before 2b.
- 2c and 2d: briefs written after 2b, from the "Callers to change in Phase 2c" list in the unknowns review.
