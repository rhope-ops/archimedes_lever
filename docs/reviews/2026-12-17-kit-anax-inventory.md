# Kit and Anax inventory: unused, misplaced and duplicate files

As of 2026-12-17 (America/Chicago). Read-only audit; no file is cut or moved here.
Heads: kit `main` c2e7f59; kit PR #599 head (`claude/ui-move-locked-checks`) is the target state for the 6 UI files;
Anax `main` f91e40a; Anax PR #449 head (`claude/v88-pretag-fixes`). Apps at their default-branch heads.
Scope rule (DEC, the Administrator): the kit holds rules, checks and agent tooling; Anax holds the engine and all UI
(app shell, palette, logos, Teams cards, tiles, UI standards).

## Method

1. `git ls-files` of the kit (540 files) and Anax (435 files). Every file is in one row below: an action row
   (sections 2 to 6), or a folder row of the coverage tables (section 8).
2. Readers: a scan of every tracked text file of 10 repos (kit, anax, ion, archon, kanon, schima, nomos, poros,
   chrysos, logs) for the full path, the base name and (for `.py`) the module name. Hits in
   `docs/plans/`, `docs/reviews/`, `docs/changes/`, `docs/releases/`, `docs/CHANGELOG.md`, `docs/DECISIONS.md` and
   `log/` count as history, not as live readers.
3. Second pass for readers by folder, glob or built name: `engine_files.py` `BRAND_MARKS_DIR`, `app_html.py`
   `{mark}-usaf.svg`, manifest `slug`, `release_guard.py` `docs/releases/*` and `docs/changes/*`, eval `graders/`,
   `tests/logo-fixtures/*.svg`, `paste/*.sha256.json`, the sync lists (`COPY_FILES`, `ADVANCED_FILES`,
   `ENGINE_MOVED_FILES`, `MOVED_FILES`, `KIT_ONLY_FILES`), the Anax lock list (`engine_files.py` `APP_HTML`), and
   the app locks (`scripts/anax.lock.json`).
4. Each UNUSED, MISPLACED and DUPLICATE row was confirmed with an exact `git grep -F` over all 10 repos
   (history docs included). The row gives the term and the hit count.
5. Readers outside git (PR bodies, claude.ai uploads, people) count as readers: such a file is not cut.

Confidence: high for counts and greps; medium for the home of a file (a judgment against the scope rule).

## 1. Counts per class

| Class | Kit files | Anax files | App files (reverse check) |
|---|---|---|---|
| UNUSED: cut | 2 | 4 (+2 after a round check, +17 low-value notes) | 14 (old agents) |
| MISPLACED: move | 85 | 2 | 0 |
| DUPLICATE: one master | 37 | 1 (+7 kept by design, A10) | 53 (leftover UI copies) |
| STALE POINTER: fix text | 5 | 1 | 0 |
| Fulcrum (skipped; removal child session_01PyXpdRXQpW1JwJ1MwHfHWe) | 18 | 17 | not counted |
| USED-RIGHT-HOME | 393 | 391 | not counted |

The 85 kit MISPLACED files are mostly the marks pipeline (81 files). The 37 kit DUPLICATE files are the 6 UI
files and their test, the kit `fleet-api.json`, `nipr-hygiene.md`, and 28 account-skill files.

## 2. Kit: action rows

| # | File(s) | Class | Evidence (`git grep -F` over 10 repos) | REC | Lane |
|---|---|---|---|---|---|
| K1 | `.jscpd.json` | UNUSED | `jscpd`: 1 file (kit `docs/CHANGELOG.md` 1.5.0 row). No workflow, `check.sh` or hook runs jscpd. | Cut. | A |
| K2 | `docs/previews/2026-12-08-dropdown-chevron-preview.html` | UNUSED | `dropdown-chevron`: 1 file (a plan). | Cut. | A |
| K3 | `docs/fleet-delivery-sme-audit.md` | MISPLACED (in kit) | `fleet-delivery-sme-audit`: 1 file (`docs/reviews/2026-12-14-bloat-audit.md`). It is a review in `docs/`. | Move to `docs/reviews/2026-12-10-fleet-delivery-sme-audit.md`. | A |
| K4 | `docs/brand/workspace-shell.md` | MISPLACED (UI; superseded) | `workspace-shell`: 20 files; live readers: kit `README.md:21` and 1 Archon copy (DIFF). Its own line 1 says it is superseded by the Anax App UI Standard. | Move its "retired rules" list into Anax `app-ui-standard.md`, then cut it and the README mention. | A |
| K5 | `docs/brand/marks/**` (79 non-Fulcrum files: SVG tiles, `marks.json`, `alpha/alpha_master.py`), `scripts/marks.py`, `scripts/svg_optimize.py` | MISPLACED + DUPLICATE | All 79 are byte-identical in Anax (`git ls-files -s` blob compare). Anax locks its copy (`scripts/engine_files.py` `BRAND_MARKS_DIR`, `brand_mark_files()`). The kit holds the makers: `marks.py --check` (`check.sh:661`), `svg_optimize.py --test` (`check.sh:429`), `tile_check.py --write`, `new_app.py:90` (reads `KIT_ROOT/docs/brand/marks`). No check compares the two copies, so they can drift. | One master in Anax: move `marks.py`, `svg_optimize.py` and the masters; the kit `new_app.py` reads marks from the Anax cache. After engine-v88. | B (check.sh steps move) |
| K6 | `docs/standards/logo-optimization.md` | MISPLACED (UI standard) | `logo-optimization`: live readers kit `marks.py`, `svg_optimize.py`, `marks.json`; Anax `engine/app_html.py:200` and `app-ui-standard.md:156` cite it, but Anax has no copy (see A8). | Move to Anax `docs/standards/` with K5. | A (doc), with K5 |
| K7 | `docs/previews/2026-12-05-icon-button-preview.html` | MISPLACED (UI catalog) | `icon-button-preview`: Anax `docs/standards/app-ui-standard.md:56` names `<kit>/docs/previews/...`; 7 app copies of that standard repeat it. | Move to Anax `docs/previews/` and fix the pointer. | A |
| K8 | `docs/brand/tiles.json`, `docs/brand/usaf.css`, `docs/brand/usaf.json`, `docs/templates/TEAMS_CARD.md`, `scripts/build_teams_card.py`, `scripts/usaf_palette.py` | DUPLICATE | Blob compare: all 6 are the same in kit PR #599 and Anax PR #449 (`usaf_palette.py` differs from Anax `main` until #449 merges). PR #599 keeps the kit copies "for its kit-only tools (new_app.py, drift.py, fulcrum_palette.py)" (`sync_baseline.py` `ENGINE_MOVED_FILES` comment). No check keeps the two copies equal. | After engine-v88 and the Fulcrum removal: the kit tools read the Anax cache; cut the 6 kit copies and their kit selftests. | B |
| K9 | `scripts/build_teams_card_test.py` | DUPLICATE (diverged) | Kit (KIT_ONLY_FILES) blob 50f2c52 differs from Anax blob e61caa4. Anax locks its copy into apps (`APP_HTML`). | Cut the kit copy with K8. | B |
| K10 | `docs/standards/fleet-api.json` | DUPLICATE (stale) | Anax copy is generated (`scripts/build_fleet_api.py`, "do not edit by hand") and has 13 more entries. Kit reader `check_fleet_reuse.py:212` reads the kit root copy only in a repo without a lock; the kit has no `scripts/gov` or `src` `.ps1`, so FR-6 finds nothing in the kit with or without it. | Cut the kit copy; change the `check_fleet_reuse.py` docstring ("the kit holds one"). | B (guard input, hard rule 8) |
| K11 | `docs/nipr-hygiene.md` | DUPLICATE (of hard rules 2 to 4) | `nipr-hygiene`: 4 files; 1 live reader (`docs/github/README.md:27`). It says it "supplements" the hard rules; it restates them. | Cut; point `docs/github/README.md` to AGENTS.md. | A (no rule text changes) |
| K12 | `docs/account-skills/**` (28 files: 15 `SKILL.md`, skill-quality evals) | DUPLICATE (not verified) | Readers: `README.md:20`, `PREFERENCES.md`, `docs/FILES.md:33`, `check.sh:225` (docs-only filter). The archimedes-skills plugin (`rhope-ops/archimedes_plugins`, not attached) ships the same skill names. Not diffed. | Diff against the plugin; keep one master; the other becomes a pointer. | B (the Administrator's account skills) |

## 3. Kit: stale pointers

| # | Where | Points to | Evidence | REC | Lane |
|---|---|---|---|---|---|
| S1 | `AGENTS.md:68` (Project rules "Central log"), `docs/FILES.md:15` | `docs/LOG.md` | `git ls-files docs/LOG.md`: no file. `drift.py:235` and `ADVANCED_FILES` still name it for projects. | Change the rule to "git history holds the old `docs/LOG.md`". | B, and the rule freeze (to 12-24) |
| S2 | `docs/FILES.md:39`, `docs/FILES.md:43` | `.claude/rule-tests.md`, `.github/workflows/review-record.yml` | Both are in `MOVED_FILES`; not in the kit. | Remove the 2 rows. | A |
| S3 | `docs/tools.md:88, 99, 100, 112` | `scripts/rule_ablation.py`, `bloat_check.py`, `bloat_check_test.py`, `check_review_record.py` | None of the 4 exists in the kit (3 are in `MOVED_FILES`). | Remove the 4 rows. | A |
| S4 | `docs/check-config-schema.md:88-132` | `scripts/bloat_check.py` (11 line refs) | Not in the kit. | Name the current reader of the `audit-*` keys and `timings`. | A |
| S5 | `docs/threat-model.md:7` | `scripts/bloat_check.py` | Not in the kit (line 32 is history; keep). | Remove from the line 7 list. | A |

Not reproduced: the dry run (kit PR #606) named stale pointers to `reusable-ps51.yml` and `fleet-api.json` in
`docs/standards/fleet-modules.md`, and one in `app-ui-standard.md`. At the heads above, `reusable-ps51.yml` exists in
the kit, `tests/webbridge_smoke.ps1` exists in 4 apps, Anax has `docs/standards/fleet-api.json`, and every
`<kit>/` and `<anax>/` pointer in both standards names an existing file. Placeholder paths (`YYYY-MM-DD`), extension
points (`scripts/code_standard_gate.py`, `scripts/check_instructions_local.py`), negative examples (`paste/ion.txt`)
and eval fixtures were not counted.

## 4. Anax: action rows

| # | File(s) | Class | Evidence | REC | Lane |
|---|---|---|---|---|---|
| A1 | `.claude/agents/implementer.md`, `.claude/agents/scout.md` | UNUSED | Kit 2.1.0 removed both (`docs/CHANGELOG.md` 2.1.0: "delete ... (a sync does not delete files)"). `implementer.md`: 11 files, `scout.md`: 12 files; all are the kit-update skill, the changelog, reviews or old `.check.lock` lists. | Cut. | A (hard rule 8 path; cut on the Administrator's request; fresh review) |
| A2 | `assets/logo/rho-usaf-phrase.svg` | UNUSED | `rho-usaf-phrase`: 0 files. `app_html.py:353-361` builds only `{mark}-usaf-light`, `{mark}-usaf`, `{mark}-app-blue`, `{mark}-app-element-blue`. | Cut. | A |
| A3 | `docs/handoff/HANDOFF-2026-12-11.md` | UNUSED | `HANDOFF-2026-12-11`: 1 file (`docs/reviews/2026-12-12-spec-audit.md`). The handoff home is `docs/NEXT_PROMPT.md`. | Cut. | A |
| A4 | `rounds/python-rust-check/go.md`, `rounds/python-rust-check/check.txt` | UNUSED after its round | `python-rust-check`: 1 file (its own `go.md`). It is a "one-time test". | Cut when the Administrator confirms the round ran. | A |
| A5 | `docs/changes/*.md` (17 notes) | UNUSED (low) | `release_guard.py` (their reader) is kit-only (`KIT_ONLY_FILES`); Anax `check.sh:639` runs it only when the script exists. No Anax workflow reads `docs/changes`. | Keep as records, or fold into the engine release text and cut. | A |
| A6 | `docs/test-vm.md` | MISPLACED (fleet operations) | `test-vm`: 3 files (kit CHANGELOG, A3, itself). It describes the runners of all 8 fleet repos; the kit `docs/KIT_HANDOFF.md` names the VM. | Move to the kit `docs/`. | A |
| A7 | `docs/WORKING_WITH_AGENTS.md` | MISPLACED (agent guidance) | `WORKING_WITH_AGENTS`: 2 files (itself, kanon `docs/DECISIONS.md`). Kanon has its own copy (DIFF). | Move to the kit, or cut. | A |
| A8 | `engine/app_html.py:200` docstring | STALE POINTER | Names `docs/standards/logo-optimization.md`; Anax has no such file. | Fixed by K6. | A |
| A9 | `docs/ui-standard.md` (v1) and `docs/standards/app-ui-standard.md` (v2) | DUPLICATE (2 UI standards) | v1 live readers: `scripts/ui_tokens.py`, `scripts/check.local.sh:123`, `docs/make-an-app.md:167`, `docs/window-design.md`. v2 is the fleet standard. Both set button and gap rules. | Merge v1 into v2, one standard. | B (UI rule text) |
| A10 | `assets/logo/rho-*.svg` (7) and `docs/brand/marks/rho/*` | DUPLICATE (by design) | 7 blobs identical. `assets/logo/` is where the assembler reads Anax's own page marks (decision 2A); `docs/brand/marks/` is the lock master. | Keep both; a `check.local.sh` step can test that they match. | A |

Also kept (readers outside git): `docs/assets/previews/pr407-*` and `pr413-*` (24 PNG files). The bodies of Anax
PRs #407 and #413 link them (7 and 8 links).

## 5. Reverse check: shared items that are not where they need to be

| # | Item | Evidence | REC |
|---|---|---|---|
| R1 | 7 apps keep `docs/templates/app-shell/*` (35 files; 28 differ from Anax). | Ion, archon, kanon and schima (engine-v87) build from the locked Anax copy: `app_html.py:42` `DEFAULT_SHELL` is the engine root in `.anax-cache`. Nomos, poros and chrysos (engine-v76, kit before 2.0) run `build_app_html.py` only when it exists, and none has it. No app reads its own copy. | Cut in each app with the v88 relock. |
| R2 | 7 apps keep `docs/standards/app-ui-standard.md` and `ui-before-after.md`; 4 also keep `app-layout-rules.md` (18 files, most differ from Anax). | Option 3 (2026-12-16): apps read the standards from the Anax lock and delete their copies by hand (`sync_baseline.py` `MOVED_FILES` comment). | Cut with R1. |
| R3 | 7 apps keep `implementer.md` and `scout.md` (14 files). | Same as A1. | Cut with the kit v2.2.0 sync. |
| R4 | Nomos, poros and chrysos are on engine-v76 and a kit before 2.0. | `scripts/anax.lock.json` tag `engine-v76`; their `check.sh:353` still names `build_app_html.py`. Anax `docs/ag/NEXT.md` plans the app syncs and relocks after engine-v88. | Covered by the planned relocks; check R1 to R3 in the same PRs. |
| R5 | Kit `ENGINE_MOVED_FILES` and Anax `APP_HTML` do not match. | Kit (PR #599) names `docs/standards/ui-before-after.md`; Anax does not lock it. Anax locks `docs/standards/fleet-api.json`, `scripts/build_teams_card_test.py`, `tools/anax_check.py` and `tools/browser_launch.py`; the kit list does not name them. | Make the two lists match before kit v2.2.0, or say why in a comment. |
| R6 | The logo standard and the icon catalog are in the kit, but the Anax standard points to them. | K6, K7. | Move with K5. |
| R7 | Archon and schima keep each mark twice (`app/src/marks/<mark>/` and `docs/assets/logo/`). | Blob compare: 5 identical pairs in archon and 5 in schima. | App-side; check which copy the README uses. Low. |

No app copies engine code by hand: no app tracks a file under `engine/` or `tools/`, or an `Anax-*.ps1`. Every app
reads the engine through `scripts/anax_stub.py` and its lock.

## 6. Fulcrum (skipped; listed only)

Kit (18): `docs/brand/fulcrum.css`, `docs/brand/fulcrum.json`, `scripts/fulcrum_palette.py`, 14 files
`docs/brand/marks/*/*-fulcrum.svg` and `*-small-fulcrum.svg`, and `docs/assets/core-mark.svg` (byte-identical to
`docs/brand/marks/core/core-fulcrum.svg`; the social preview reads it).
Anax (17): `docs/brand/fulcrum.css`, `docs/brand/fulcrum.json`, `assets/logo/rho-fulcrum.svg`, and the same 14 marks
`*-fulcrum.svg` and `*-small-fulcrum.svg`; also Fulcrum references in `scripts/usaf_palette.py` and `scripts/check.sh`.

## 7. Before engine-v88 and kit v2.2.0

| Order | Items | Lane |
|---|---|---|
| Before kit v2.2.0 | R5 (the two lists match); S2, S3, S4, S5; K1, K2, K3 | A |
| Before engine-v88 | A1, A2, A3; K6 and K7 moved into Anax (so the v88 lock carries them) | A |
| With the v88 relocks | R1, R2, R3 in each app | A (app PRs) |
| After v88 and the Fulcrum removal | K5, K8, K9, K10 (one master in Anax; kit tools read the Anax cache) | B |
| The Administrator decides | K12 (account skills), A9 (one UI standard), S1 (AGENTS.md text, in the freeze), A4 (round ran?) | B |

## 8. Coverage: every tracked file

Folders hold the USED-RIGHT-HOME files plus the action files above. Each action file is in exactly one row of sections 2 to 6.

### Kit: 540 tracked files

| Folder | Files |
|---|---|
| `(root files)` | 20 |
| `.agents/` | 1 |
| `.agents/rules/` | 5 |
| `.claude/` | 1 |
| `.claude/agents/` | 6 |
| `.claude/skills/` | 37 |
| `.github/` | 3 |
| `.github/workflows/` | 14 |
| `docs/` | 16 |
| `docs/account-skills/` | 28 |
| `docs/assets/` | 3 |
| `docs/brand/` | 7 |
| `docs/brand/marks/` | 93 |
| `docs/changes/` | 31 |
| `docs/github/` | 3 |
| `docs/plans/` | 28 |
| `docs/previews/` | 2 |
| `docs/releases/` | 19 |
| `docs/reviews/` | 58 |
| `docs/rules/` | 1 |
| `docs/standards/` | 5 |
| `docs/templates/` | 10 |
| `evals/` | 62 |
| `scripts/` | 83 |
| `scripts/git-hooks/` | 2 |
| `tests/` | 2 |

### Anax: 435 tracked files

| Folder | Files |
|---|---|
| `(root files)` | 19 |
| `.agents/` | 1 |
| `.agents/rules/` | 5 |
| `.claude/` | 1 |
| `.claude/agents/` | 8 |
| `.claude/skills/` | 16 |
| `.github/` | 2 |
| `.github/workflows/` | 11 |
| `assets/logo/` | 10 |
| `docs/` | 21 |
| `docs/ag/` | 1 |
| `docs/assets/` | 1 |
| `docs/assets/previews/` | 29 |
| `docs/brand/` | 5 |
| `docs/brand/marks/` | 93 |
| `docs/changes/` | 17 |
| `docs/handoff/` | 1 |
| `docs/plans/` | 6 |
| `docs/reviews/` | 5 |
| `docs/rules/` | 1 |
| `docs/specs/` | 3 |
| `docs/standards/` | 6 |
| `docs/templates/` | 6 |
| `engine/` | 43 |
| `paste/` | 4 |
| `rounds/` | 8 |
| `schemas/` | 5 |
| `scripts/` | 27 |
| `scripts/git-hooks/` | 1 |
| `tests/` | 67 |
| `tools/` | 12 |
