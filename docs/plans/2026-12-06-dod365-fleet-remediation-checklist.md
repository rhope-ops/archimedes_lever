# DoD365 Fleet Granular Batched Remediation Checklist

**Date:** 2026-12-06 (America/Chicago)  
**Source Audit:** `dod365-fleet-sme-audit.md`  
**Scope:** All 9 DoD365 repositories (`archimedes_lever`, `anax`, `schima`, `archon`, `kanon`, `ion`, `nomos`, `poros`, `chrysos`) + `rhope-ops/logs` & Gmail cleanup.

---

## Locked Administrator Decisions (SME Grill Q1–Q8)

| # | Topic | Locked Decision |
|---|---|---|
| **G1** | Modularity & Sequencing | Extract the **full plug-and-play core first** (`app-shell` HTML assembler + `21-webbridge.ps1` + `Anax-FlowZip.ps1` + `Anax-PnP.ps1` + `schima/packager.py`), then migrate all apps onto it in one uniform pass. |
| **G2** | Flow Packaging & Publisher (`B5`, `M9`) | Unify all apps on `UniqueName="RhopeOps"`, `CustomizationPrefix="rops"`, `OptionValuePrefix=89127`, shared `rops_shared*` connection refs inside `schima/packager.py` (retiring `ion`/`kanon` duplicate builders); keep Legacy `.zip` default for `schima`/`archon` and Solution `.zip` for `kanon`/`ion` until the IL5 A/B trial on Archon. |
| **G3** | Kit Packaging & Hygiene (`M1`, `M6–M8`) | Keep `mode: cached`, clean the 4 split-brain repos (delete tracked kit `.py` copies, upgrade inline `check.yml` to reusable), scrub all `Lane C` / `RADE` / `90-161.Z` / `SPAR` / `36-3003.Z` / `65-601.Z` / `GEMINI.md` / `shell-v2.css` drift, and auto-warm the kit cache in `env-setup.sh`. |
| **G4** | CI, PSSA `1.23.0` & Playwright (`M5`) | Standardize all 8 downstream repos on `reusable-check.yml` + shared `PSScriptAnalyzerSettings.psd1` + `ps51.yml` (adding `nomos`/`poros`/`chrysos`), fix `schima/ps51.yml` & `ion/check.local.sh`, install `PSSA 1.23.0` in VM & CI, and run Playwright contract checks in CI with cached Chromium. |
| **G5** | Cleanroom & A/B Trials (`6C–6D`) | Run **3 Cleanroom audits** (`sync_merge.py` in Batch 1, unified `Anax-PnP.ps1` masker in Batch 2, `kanon/build_flow_package.py` `literal()` before retiring it in Batch 4B) + include **Archon IL5 Legacy-vs-Solution A/B** and **Anax DPI Default-vs-Icons A/B** in gov rounds. |
| **G6** | Legacy `RADE` Cutover (`M8`) | **Hard cutover in `engine-v72`:** drop all `$env:RADE_*`, `rade-installed/`, `rade-made/1`, and `Rade.*` shims immediately (clean fresh reinstall expected); move `ion/rade/` -> `ion/scripts/gov/`. |
| **G7** | Early-Stage Repos (`B8`, `M11`) | **Foundation + starter Option C `app/{nomos,poros,chrysos}.html` shells** built via `app-shell` + `21-webbridge.ps1` so all 7 apps + `anax-admin` share one UI skeleton immediately. |
| **G8** | PR Batching (`archimedes_lever`) | **Combine Wave 1 and Wave 1b** (`nipr_guard`, App UI Standard v2.0, `app-shell` assembler, `check_app_playwright.py`, `anax_stub.py`, `PSScriptAnalyzerSettings.psd1`, `reusable-ps51.yml`, kit hygiene scrub, `sync_merge.py` cleanroom, plus G9–G14) into **ONE single `archimedes_lever` Lane B PR** before cutting the kit release tag. |
| **G9** | Fleet-First Rule & Reuse Gate | Update `AGENTS.md` Default 2 (`docs/standards/fleet-modules.md` + `scripts/check_fleet_reuse.py` in `check.sh`), failing downstream app builds if they hand-roll `app/*.html` without `app/src/*.manifest.json`, duplicate `HttpListener`/`Zip`/PII maskers, or keep local `build_paste_bundles.py`. |
| **G10** | Round Links (`UI-15`) & Stress Gate | Enforce exact `paste/<slug>.txt` matching across `README.md`/`go.md`/`paste_bundles.json` (`UI-15`), fail Playwright on any outbound non-local request (air-gap proof), and stress-test 120-char pub titles / 60-char `.mil` emails / 240-char wrapped inline alerts. |
| **G11** | New-App Scaffolder (`new_app.py`) | Ship kit-only `scripts/new_app.py` generating Day-0 green starter app repos (Option C shell, thin `WebBridge.ps1`, Two-Lock `Uninstall.ps1`, CI workflows, `tests/webbridge_smoke.ps1`, `README.md`, `TEAMS_CARD.md`) so future apps start compliant. |
| **G12** | Cross-Repo Lock Audit (`drift.py --locks`) | Extend `scripts/drift.py --locks` to print one matrix verifying `.check.lock`, `anax.lock.json`, `schima.lock.json`, workflow `@<SHA>` pins, `app-shell` builds, and `TEAMS_CARD.md` freshness across all 8 downstream repos. |
| **G13** | WebBridge HTTP Contract (`reusable-ps51.yml`) | Run live loopback HTTP smoke assertions (`GET /api/health` `200`, missing `X-Anax-Token` `401`, bad `Host`/`Origin` `403`, `>1 MB` `413`, `/api/shutdown` clean exit + Mutex release) against `21-webbridge.ps1` and app `*-WebBridge.ps1` wrappers in CI. |
| **G14** | Config Schema Recovery & Batch Teams Staging | Add `schemaVersion = 1` + atomic write + `.bak`/`.corrupt` auto-recovery to `19-shared-config.ps1`, plus `scripts/stage_teams_bundles.py` (`bundles-manifest.json` + SHA-256) and `Publish-AnaxUpdate.ps1 -ManifestPath` batch upload. |

*Also carries forward prior locked decisions: Desktop QoL Q1–Q10 (DPI, AUMID, `-WindowStyle Hidden -File`, flicker-free progress, single copyable log, 18-group buttons, Option C top band, Kanon T22 restoration, bookmarkable `paste/<name>.txt`, Two-Lock uninstall) and Standard Q1–Q4 (App UI Standard v2.0, `128×128` auto-launch live walkthrough tutorial, `8/16px` grid / `1152px` modals / `70/30` desk / wrapped inline errors / DEC 24, 6-section Start Here Teams cards).*

---

## Batch 0 — Pre-Flight, VM Toolchain & Ready Preview Sign-Offs

**Target:** Cloud VM environment + Administrator UI approval gates (no repo merges yet).

- [x] **0.1 VM `PSScriptAnalyzer 1.23.0` + Kit Cache Warmup (`M5`, `G3`, `G4`):** Installed pinned `PSScriptAnalyzer 1.23.0` (verified `30/30 OK` vs `ion/scripts/pssa-1.23.0.sha256` & `ion/scripts/check.local.sh --fast` exit `0`) and updated ``env-setup.sh`` with PSGallery `.nupkg` fallback + `~/.cache/archimedes-kit/` warmup.
- [ ] **0.2 Preview Approval Gate #1 — Kanon Restored UI (Q8):** Administrator reviews and approves `kanon_restored_preview.html` (verified: `375px`/`1440px` Light & Dark, `0` errors, `0px` hScroll, `0` targets `<24px`, `76/76` WCAG AA pass, Sun/Moon exclusive).
- [ ] **0.3 Preview Approval Gate #2 — Microsoft Teams Start Here Cards (Standard Q4):** Administrator reviews and approves `teams_card_preview.html` (verified: `375px`/`1440px` Light & Dark, `0` errors, `0px` hScroll, `0` control targets `<24px`, `49/49` WCAG AA pass) before `docs/TEAMS_CARD.md` is generated in app repos.
- [x] **0.4 Harvest Running Wave 1 Round 2 Reviewer (`de91de43...`):** Complete — all 7 Round 1 MAJORs confirmed closed; **2 new MAJOR** and **5 MINOR** folded into Batch 1A below.

**Exit Gate (Batch 0):** `pwsh -Command "Get-Module -ListAvailable PSScriptAnalyzer"` returns `1.23.0`; Administrator confirms approval (or changes) on both previews.

---

## Batch 1 — `rhope-ops/archimedes_lever` Combined Modular Core + Kit Hygiene Release

**Branch:** `antigravity/nipr-qol-allowlist-and-plan` (single combined **Lane B PR**, per G8 -> tag **`kit-v1.2.0`**).  
**Closes:** `M1`, `M7`, `M10`, `O1` (HTML/CI halves), `O2` (Cleanroom #1), `O3`, plus Wave 1 Q1–Q2, Standard Q1–Q4, Round 2 review findings (`2 MAJOR, 5 MINOR`), and **G9–G14**.

### 1A. Wave 1 Foundation & Round 2 Review Closure
- [x] `scripts/nipr_guard.py`: Strict narrow P/Invoke allowlist (`user32.dll` DPI + `shell32.dll` AUMID in `engine/` & `.txt`), explicit `-WindowStyle Hidden -File` with `# SECURITY-REVIEWER:`, quote-aware here-string state machine, backtick-aware `_code_part`, and all 7 Round 1 security review MAJORs fixed (`8/8` fleet repos `NIPR GUARD PASS`).
- [x] `docs/standards/app-ui-standard.md` (v2.0), `docs/brand/workspace-shell.md` (retired notice), `.claude/skills/app-ui/{SKILL.md,evals/evals.json}`, `.agents/rules/ui-and-html.md`, `AGENTS.md` (Default 10), `scripts/check_app_ui.py` (baseline UI-1..UI-10), `scripts/build_teams_card.py` + `docs/templates/TEAMS_CARD.md` (`8/8` rendered cards `INSTRUCTIONS PASS`), `scripts/check_blocks.py` (`PLACEHOLDER_TOOLS`).
- [x] **1A.1 Hard Cutover Narrowing (`G6`):** Removed legacy `Rade` namespace from `_is_allowed_ui_pinvoke` in `scripts/nipr_guard.py` (`Anax.Dpi`/`Anax.Aumid` only, negative `Rade.Dpi` test passing).
- [x] **1A.2 Close Round 2 `nipr_guard.py` 2 MAJORs (`de91de43`):** Split `_step_ps_char`/`_step_ps_quoted` stacked lexer, `here_closers` slice propagation across `_code_part`/`_joined_lines`/`_scan_helper_braces`, `RE_ANAX_RUNSPACE_HELPER` statement-start + no-trailing-code guard, 10 new regression tests passing, `ruff` + `code_standard.py` `0` debt.
- [x] **1A.3 Close Round 2 5 MINORs (`de91de43`) + `UI-11..UI-15`:** Fixed `BAR_PRIMARY_SCOPES`, non-dict manifest root rejection, `no_comments` in UI-5/UI-8, `name+label` in UI-10 (`flows?`), quoted backreference in UI-12 (`RE_ON_ATTR_XSS`), added `UI-15` `README.md`/`go.md` link check (`check_app_ui.py --test` all passing), and `build_teams_card.py` `--repo-url` override + `.git` strip (`8/8` tests passing).

### 1B. Plug-and-Play HTML App Shell & Assembler (`O1`, `M1`, `M3`, `M4`)
- [x] **1B.1** Create `docs/templates/app-shell/palette.css` sourced directly from `docs/brand/usaf.css` (Light + Dark 1.3.0, OS `@media (prefers-color-scheme: dark)` support without hardcoded `data-theme="light"` lock; renamed from `tokens.css` to prevent `.check.lock` `gitleaks` false positive).
- [x] **1B.2** Create `docs/templates/app-shell/shell-option-c.css`: seamless `64px` USAF Navy (`--usaf-band`) + `3px` Gold top band, vertically centered `40×40` red `X` Close button (`16px` inset, never `position: fixed`), `208px` nav-only side rail, `.rail-icon-btn .ico-sun { display: none; }` specificity guard, unified `[data-button-style="icons"]` + `.btn-uniform .btn-lbl` 18-group catalog, D3 `.seg`, wide `min(1152px,92vw)` / `448px` modals, `70/30` desk split, `.inline-alert` (`overflow-wrap: anywhere`), `<=860px` & `<=640px` (`375px`-safe) breakpoints, `@media (prefers-reduced-motion: reduce)`, and `@media (forced-colors: active)`.
- [x] **1B.3** Create `docs/templates/app-shell/shell-chrome.html`: skip link (`#mainContent`), Option C `<header>`, `<nav class="rail">` with locked 4-icon footer, exact DEC 20 `#standaloneBanner`, DEC Q5 `#updateBanner`, standard `helpModal`, `tutorialModal` (`128×128` logo slot), `endSessionModal`, `sessionEndedVeil`, `#disabledPopover` (`aria-live="polite"`), `#toastEl`, and optional shared Settings card (`buttonStyle`, `wingPrefix`, `powerAutomateUrl`, STE box).
- [x] **1B.4** Create `docs/templates/app-shell/shell-runtime.js` (`window.RhopeShell`): `esc()` (incl. `'`), `toast()`, inline alert, unified `rhope_ui_prefs_v1` + `matchMedia` dark fallback + `/api/prefs` sync, capture-phase `[aria-disabled="true"]` interceptor + anchored DEC 24 popover, WCAG 2.2 modal controller (filter disabled/hidden, strict Tab wrap + outside-focus recapture, opener restore, `Esc`, includes `sessionEndedVeil`), auto-launch live view-switching `128×128` tutorial engine (setup handoff + dual Help/Settings Replay), WebBridge lifecycle (`apiPost`, `/api/ping`, `pagehide` `sendBeacon`, `/api/shutdown`, non-blocking `/api/update-check` & `/api/update-launch`), and universal hotkeys (`F1`, `F5`, `Esc`, `Ctrl+1..N`, `Ctrl+,`, `Ctrl+F`).
- [x] **1B.5** Create `docs/templates/app-shell/zip-store.js` (shared `crc32` + `buildStoredZipBytes`, replacing 95 duplicated LOC across Archon & Schima).
- [x] **1B.6** Create stdlib-only `scripts/build_app_html.py` (with `--check` + unit tests): reads `app/src/<app>.{manifest.json,css,body.html,js}`, inlines `docs/brand/marks/<app>/*` 4-variant SVG logos and canonical `app-shell/*` partials into one zero-dependency offline `app/<app>.html`; wire `--check` into `scripts/check.sh`.
- [x] **1B.7** Retire `docs/brand/shell-v2.css`, `docs/brand/shell-v2-spec.html`, and `scripts/build_fleet_preview.py`; update `README.md`, `docs/FILES.md`, and `docs/tools.md`.
- [x] **1B.8** Render 1 Playwright-verified starter preview artifact (`app_shell_starter_preview.html`) from `build_app_html.py` covering the starter shell for `nomos`/`poros`/`chrysos` (Lane B preview gate for Batch 5).

### 1C. Hardened Static & Playwright Gates, Reuse Enforcer, Scaffolder & Synced Stubs/CI (`B8`, `M5`, `M10`, `O3`, `G9–G14`)
- [x] **1C.1 (`G10`)** Upgrade `scripts/check_app_ui.py` for `<script>` template scanning, native `disabled` (DEC 24), `onclick="...${esc(..."` XSS (`B2`), `.app-top-band`, `prefers-reduced-motion`, skip link, `--chip` exclusivity, `data-button-style`, `.row` limits, and `UI-15` `README.md`/`go.md` link matching.
- [x] **1C.2** Add hardened `scripts/anax_stub.py` (`HttpsRedirects` + `GH_TOKEN` + atomic PID temp write + `--test`) and `scripts/schima_stub.py` (`--test`) to kit `COPY_FILES`.
- [x] **1C.3** Add canonical `PSScriptAnalyzerSettings.psd1` (Windows PS 5.1 `PSUseCompatibleSyntax`, `Commands`, `Types`, unified rule excludes + fleet WinForms/Drawing `IgnoreTypes`) to kit `COPY_FILES`.
- [x] **1C.4 (`G10`)** Add shared `scripts/check_app_playwright.py` (tests every repo HTML app at `375px`/`1440px` × Light/Dark: `0` errors, `0` outbound non-local requests [air-gap], `0px` hScroll, `0` WCAG AA fails, `0` controls `<24px`, Sun/Moon exclusive, centered `40×40` red `X` in `64px` band, `128×128` tutorial auto-launch + view-switching + dual Replay, `Default | Icons` toggle, modal Tab trap, plus 120-char/60-char/240-char long-text stress assertions) and wire PSSA `1.23.0` + cached Chromium Playwright into `.github/workflows/reusable-check.yml`.
- [x] **1C.5 (`G13`)** Add `.github/workflows/reusable-ps51.yml` (Windows Defender scan of `paste/*.txt` + PS 5.1 `[Parser]::ParseFile` + pinned PSSA `1.23.0` + repo PS unit tests + live WebBridge HTTP contract smoke tests `tests/webbridge_contract.ps1` / `tests/webbridge_smoke.ps1`).
- [x] **1C.6 (`G9` Fleet-First Rule & Reuse Enforcer):** Update `AGENTS.md` Default 2 to approved fleet-first wording, create synced `docs/standards/fleet-modules.md`, and add synced `scripts/check_fleet_reuse.py` (`FR-1`..`FR-5`, `--test`, wired into `scripts/check.sh`).
- [x] **1C.7 (`G11`–`G12`, `G14`)** Add kit-only `scripts/new_app.py` (single-command Day-0 app repo generator + `--test`), `scripts/drift.py --locks` cross-repo lock/workflow/build/card matrix + tests, and `scripts/stage_teams_bundles.py` (`bundles-manifest.json` + SHA-256 + `--test`).

### 1D. Kit Hygiene Scrub & Cleanroom Trial #1 (`M7`, `G3`, `G5`)
- [x] **1D.1** Remove retired **`Lane C`** from `.claude/skills/deliver/SKILL.md:12,39,49-58,106`, `.claude/skills/data-change/SKILL.md:26`, `docs/account-skills/ship/SKILL.md:72`, and `docs/KIT_HANDOFF.md:11-14`.
- [x] **1D.2** Remove legacy repo/product names (`90-161.Z`, `SPAR`, `ICF`, `RADE`) from `.claude/skills/handoff/SKILL.md:48`, `docs/brand/usaf.{json,css}`, `docs/brand/fulcrum.{json,css}`, `docs/brand/marks/marks.json`, and `docs/brand/social-cards.json`.
- [x] **1D.3** Fix broken cleanroom links in `.claude/skills/cleanroom/SKILL.md:8` (deleted in `e00180e8`), stale `scripts/check.sh` header comment, and stale `README.md:100` PR-script description.
- [x] **1D.4** Update `scripts/sync_baseline.py` (`COPY_FILES` + `MOVED_FILES`/`KIT_ONLY_FILES` so sync flags retired `GEMINI.md` and `docs/brand/shell-v2.*` in downstream repos).
- [x] **1D.5 Cleanroom Trial #1 (`G5`):** Run full cleanroom audit (`.claude/skills/cleanroom/SKILL.md`) on `scripts/sync_merge.py` (288 LOC), add >=1,000 seeded random fuzz tests to `scripts/sync_test.py`, and save report in `docs/reviews/2026-12-06-cleanroom-sync-merge.md`.

### 1E. Combined Gate & Release
- [x] **1E.1** Run full `bash scripts/check.sh`, `ruff`, `code_standard.py`, all self-tests (`nipr_guard`, `check_app_ui`, `check_fleet_reuse`, `build_app_html`, `build_teams_card_test`, `new_app`, `stage_teams_bundles`, `drift`), `nipr_guard.py` on all 8 repos, and a fresh independent adversarial review (`0 MAJOR`).
- [x] **1E.2** Commit with GitHub noreply identity, push once, open **1 combined Lane B PR** on `rhope-ops/archimedes_lever` *(PR opened 2026-12-06; awaiting Administrator merge -> tag **`kit-v1.2.0`** -> warm `~/.cache/archimedes-kit/`)*.

**Exit Gate (Batch 1):** Combined Lane B PR opened (`0 MAJOR` independent review); `bash scripts/check.sh` `0` failures; `0` `Lane C`/`90-161.Z`/`SPAR` hits in kit `COPY_FILES`; synthetic `app-shell` & `new_app.py` builds pass `check_app_ui.py`, `check_fleet_reuse.py`, and `check_app_playwright.py`.

---

## Batch 2 — `rhope-ops/anax` `engine-v72` + Shared PS Runtime Libraries + Update Round

**Target:** `rhope-ops/anax` (1 Lane B PR -> tag **`engine-v72`**).  
**Closes:** `B1`, `B3`, `B4` (engine half), `B6`, `M2`, `M8` (engine half), `m1` (shared lib), `O1` (PS half), `O2` (Cleanroom #2), `G13–G14`, plus Desktop QoL Q1–Q7.

### 2A. Kit Sync & Cleanroom Trial #2 (`Anax-PnP.ps1`)
- [ ] **2A.1** Sync `anax` to `kit-v1.2.0` (`sync_baseline.py --apply`), fix unlogged `AGENTS.md` lock mismatch, replace `Maintainer` -> `the Administrator` in `.check:12-13` & `README.md:100`, scrub `RADE_OFFLINE`/`90-161.Z` in `check.local.sh` & `README.md:22`.
- [ ] **2A.2 Cleanroom Trial #2 (`G5`):** Cleanroom-build unified outbound masker (`ConvertTo-AnaxSafe` / `Get-AnaxErrorFact` — 250 ms regex timeouts, `sharepoint-mil`, `appsplatform`, `azure`, `usgovcloudapi`, `C:\Users\<id>`, UNC, SSN/DODID, fail-closed `<MASK-ERROR>`, seeded fuzz tests) inside `engine/lib/Anax-PnP.ps1` alongside `Invoke-AnaxPnPRetry` (`Retry-After` + exponential backoff) and shared list/column helpers. Save cleanroom report in `docs/reviews/`.

### 2B. Shared Runtime Libraries (`B1`, `B4`, `M2`, `m1`, `O1`, `G13`, `G14`)
- [ ] **2B.1 (`G13`)** Create `engine/lib/Anax-WebBridge.ps1` (`Start-AnaxWebBridge`, ~350 LOC): `Local\Rhope-<App>-WebBridge` `Mutex` with guaranteed `try/finally`, 3-retry `TcpListener(0)`->`HttpListener`, CSPRNG 128-bit `X-Anax-Token` (header-only on `/api/*`, `?t=` on `/` only), strict `Host` (`127.0.0.1:<port>`) + `Origin` validation, `Cache-Control: no-store`, CSP header, 1 MB UTF-8 bounded `Read-AnaxJsonBody` (`413`/`400`), PS 5.1-safe `ConvertTo-AnaxJson`, Edge `--app` launcher + `-NoBrowser`, `BeginGetContext` + `WaitOne(500)` + `IsListening` idle timeout, built-in `/api/health`, `/api/ping`, `/api/shutdown` (`/api/done`), `/api/config` (`19-shared-config.ps1`, UTF-8 no-BOM), `/api/browse-folder` (STA via `Invoke-AnaxRunspace`), `/api/update-check`, `/api/update-launch`, plus live HTTP contract test suite in `tests/webbridge_contract.ps1` (`200`/`401`/`403`/`413`/shutdown + Mutex release).
- [ ] **2B.2** Refactor `engine/admin/Anax-AdminBridge.ps1` onto `Start-AnaxWebBridge` (**closes `B1`** unauthenticated CSRF, remote runner launch, fixed `-Port`, missing `Mutex`/timeout/body cap).
- [ ] **2B.3** Create `engine/lib/Anax-FlowZip.ps1` (shared site-bound GUID + `SiteUrl` + `wingPrefix` ZIP rewriter with proper `MemoryStream` disposal, atomic temp cleanup, allowlist-only copy — replacing 660 LOC across Ion/Kanon/Archon).
- [ ] **2B.4 (`G14`)** Fix `engine/ps/19-shared-config.ps1:156-158` (`Test-AnaxUninstallLock`, **closes `B4` engine root cause**): accept normalized full URL OR extracted site name matching `14-sp-restore.ps1:241-244`; make `19-shared-config.ps1` dot-sourceable; add `schemaVersion = 1` + atomic write + `.bak`/`.corrupt` auto-recovery + unit tests in `tests/`.

### 2C. Hard `RADE` Cutover & Bundle Builder (`G6`, `M8`)
- [ ] **2C.1 Hard Cutover (`G6`):** Remove `$env:RADE_*` mirror in `03-files.ps1:272-277`, remove `rade-installed/` fallback in `05-installed.ps1:101,180` & `17-uninstall.ps1:88`, change `rade-made/1` -> `anax-made/1` (`17-uninstall.ps1:58`), rename `Test-InRadeFolder` -> `Test-InAnaxFolder`, `Connect-RadeSite` -> `Connect-AnaxSite` (`16-site-scripts.ps1:34,49`, `20-updates.ps1:398,426`), and `Rade.Dpi`/`Rade.Aumid` -> `Anax.Dpi`/`Anax.Aumid`.
- [ ] **2C.2** Fix `engine/anax_build.py:439,1114-1115`: remove `@@RADE_REPO@@`, `raw.githubusercontent.com/.../go.md`, and `/main/rade-release.json`; fold `duplicate_sources()` validation from `kanon/scripts/build_paste_bundles.py:48-65` directly into `anax_build.py`.

### 2D. Update Framework Hardening, Batch Teams Publish & Standalone Round (`B3`, `B6`, `G4`, `G5`, `G14`)
- [ ] **2D.1** Fix `engine/admin/Anax-UpdateCheck.ps1:226` (**closes `B3`**): share exact tenant-host allowlist (`$sitePrefix` + `/sites/` or `/teams/`) with `20-updates.ps1:35`.
- [ ] **2D.2** Fix `20-updates.ps1:302-304,552-574` & `Anax-UpdateCheck.ps1:139-141` (**closes `B6`**): require monotonic `[version]$rVer >= [version]$iVer` (no downgrades), re-verify `Test-AnaxBundleText` + SHA-256 right before `Start-Process` on `pending.ps1`, and normalize pasted Teams URLs containing `/Shared Documents/` (`20-updates.ps1:37`). Add `-ManifestPath <bundles-manifest.json>` batch mode to `Publish-AnaxUpdate.ps1` (`G14`).
- [ ] **2D.3** Wire `tests/updates_unit.ps1` + `tests/webbridge_contract.ps1` into `anax/.github/workflows/window.yml` (`ps51-core`) and add `Anax-AdminBridge.ps1`, `Anax-UpdateCheck.ps1`, `Publish-AnaxUpdate.ps1` to `anax/scripts/lint.sh` (pinned PSSA `1.23.0` + synced `PSScriptAnalyzerSettings.psd1`).
- [ ] **2D.4** Build standalone gov-device test round `paste/anax-update-round.txt` + `go.md` steps exercising update check/download/verify/launch + DPI `Default` vs `Icons` A/B telemetry (`$ui.Check` `SCALE` at 100%/125%/150%).

### 2E. Desktop QoL & `anax-admin.html` (`Q1–Q7`, `M3`, `M4`)
- [ ] **2E.1** Restore `Anax.Dpi` (`SetThreadDpiAwarenessContext` / `SetProcessDPIAware`) & `Anax.Aumid` (`SetCurrentProcessExplicitAppUserModelID`) in `engine/anax_ui.ps1`, delete dead `[Rade.Dpi]` block in `10-window.ps1`, restore `-WindowStyle Hidden -File` with `# SECURITY-REVIEWER:` comment on GUI launchers.
- [ ] **2E.2** Fix installer visual defects: `Get-AppSubtitle` header de-dup (no doubled app names), `BufferedGraphicsManager` flicker-free progress bars, single `RichTextBox` selectable/copyable multi-line log without UI lag, unified 18-group buttons (`40×40` / `120×40`, zero `(Esc)`/`(Enter)` shortcut text, B1/B5 layout self-check), and Uninstall missing-site interactive prompt (never dead-end when Repair is unavailable).
- [ ] **2E.3** Migrate `engine/admin/anax-admin.html` onto `app-shell` (`scripts/build_app_html.py`): Option C top band, `<=4` buttons per `.band-actions`/`.app-actions`, `128×128` auto-launch tutorial, `/api/update-check` banner, responsive `375px` layout, authenticated `X-Anax-Token` calls.
- [ ] **2E.4** Generate `anax/docs/TEAMS_CARD.md` (after Batch 0.3 approval).

**Exit Gate (Batch 2):** `anax` passes `bash scripts/check.sh`, `window.yml` (Win PS 5.1 + `updates_unit.ps1` + logo), `check_app_ui.py` (`0`), `check_app_playwright.py` (`anax-admin.html`), `nipr_guard.py` (`0`), fresh independent review (`0 MAJOR`), PR merged, **`engine-v72`** tagged.

---

## Batch 3 — `rhope-ops/schima` Canonical Flow Packager + Studio Migration

**Target:** `rhope-ops/schima` (1 PR, must land before Batch 4 so Archon/Kanon/Ion lock to updated `schima_stub.py`).  
**Closes:** `B4` (Schima), `B5` (canonical publisher), `M2`–`M5` (Schima), `M9` (Legacy ZIP sort + README), `m4`.

- [ ] **3.1** Sync `schima` to `kit-v1.2.0` + `engine-v72`; delete obsolete `docs/brand/workspace-shell.md` and redundant `scripts/build_paste_bundles.py` (78 LOC).
- [ ] **3.2 Canonical Publisher & Legacy ZIP Fix (`B5`, `M9`, `G2`):** In `schima/schima/packager.py`, lock `publisher_unique_name="RhopeOps"`, `publisher_prefix="rops"`, `option_value_prefix=89127`, shared `rops_shared*` refs (update `schima/__main__.py:64` default from `SchimaPublisher`); fix `build_zip_bytes` (`L694-698`) so Legacy packages place `manifest.json` first with `ZIP_STORED`; add minified `Workflows/*.json` option; verify Button invoker auth rewrite & `shared_flowmanagement` ban.
- [ ] **3.3 CI & README Fixes (`M5`, `M9`):** Fix `schima/.github/workflows/ps51.yml:113-116` (`$env:ANAX_MODE = 'uninstall'` instead of `$env:RADE_MODE`), add synced `PSScriptAnalyzerSettings.psd1`, update `schima/README.md:8` to accurately describe Legacy default.
- [ ] **3.4 Runtime Migration (`B4`, `M2`, `m4`):** Update `SCHIMA-T05-uninstall-r1.ps1:94,176` to fixed `Test-AnaxUninstallLock` + `$env:ANAX_MODE`; replace `SCHIMA-Common.ps1` masking/retry with `Anax-PnP.ps1`; migrate `Schima-WebBridge.ps1` (510 LOC) onto `Start-AnaxWebBridge` (`Anax-WebBridge.ps1`, fixing blocking `GetContext()` dead idle timeout, Win-1252 POST decoding, missing `Mutex`/`Host`/`Origin`/body cap).
- [ ] **3.5 Studio HTML Migration (`M3`, `M4`):** Migrate `schima/app/schima.html` (5,199 LOC) onto `app-shell` (`scripts/build_app_html.py`) + `zip-store.js`: Option C top band, USAF 1.3.0 `--usaf-*` tokens (zero hardcoded `#D9A900`), 18-group `.btn-uniform .btn-lbl` buttons (clearing all 20 static/JS emojis, `(F2)`, overflowing `Icons` toggle, and 5–8 button rows), capture-phase DEC 24 `aria-disabled` (remove native `disabled` at `L3348,4959`), `128×128` live view-switching tutorial + Replay in Settings & Help, DEC 20 & `/api/update-check` banners, escape `ppr.message` at `L4518` & remove remaining inline JS string handlers.
- [ ] **3.6** Emit bookmarkable `paste/schima.txt` + generate `docs/TEAMS_CARD.md`.

**Exit Gate (Batch 3):** `check.sh`, `check_app_ui.py` (`0`), `check_app_playwright.py` (`375/1440px` Light/Dark), `ps51.yml` (real uninstall pass!), fresh review (`0 MAJOR`), PR merged & Schima packager commit/tag recorded for Batch 4 `schima_stub.py`.

---

## Batch 4 — Active App Fleet Migration (PARALLEL: `archon`, `kanon`, `ion`)

**Execution:** 3 parallel branches/PRs (1 focused PR per repo) once Batch 2 (`engine-v72`) and Batch 3 (`schima`) merge.

### Batch 4A — `rhope-ops/archon`
- [ ] **4A.1** Sync `kit-v1.2.0` + `engine-v72` + updated `schima_stub.py`; delete leftover tracked cached kit `.py` copies & stale `docs/brand/workspace-shell.md`; migrate inline `check.yml` -> `reusable-check.yml`.
- [ ] **4A.2 Security & Uninstall Blockers (`B2`, `B4`):** Replace HTML-attribute JS-context XSS sinks (`archon.html:1183,1648,1766`) with `data-*` + delegated listeners; fix `ARCHON-T07-uninstall-r1.ps1:42-43,49,70` (`-Base`, `-Prefix`, `-SiteUrl`, `$chk.Ok`, `OneDrive\Anax`, `Test-AnaxUninstallLock`).
- [ ] **4A.3 Flow Packager & Manifest (`B5`, `B7`, `G2`, `G5`):** Recompile `ARC-F01..F03` via updated `schima_stub.py` (`RhopeOps`/`rops`/`89127`), emitting BOTH `--format legacy` and `--format solution` for **IL5 A/B Trial #3**; add `mode: "deploy"` (`start` + `uninstall`) to `scripts/paste_bundles.json` + bookmarkable `paste/archon.txt`.
- [ ] **4A.4 PowerShell Migration (`M2`, `M9`, `m1`):** Migrate `Archon.WebBridge.ps1` (1,155 LOC) onto `Anax-WebBridge.ps1` + `Anax-FlowZip.ps1` + `Anax-PnP.ps1` (fixes 100% CPU spin `L1044`, listener leak `L1113`, Win-1252 POST decoding, UTF-8 BOM, linear retry `Archon.Common.ps1:237`).
- [ ] **4A.5 HTML Migration (`M3`, `M4`):** Migrate `archon/app/archon.html` (2,066 LOC) onto `app-shell` + `zip-store.js`: Option C top band, USAF 1.3.0 `--usaf-*` tokens (remove `--chip` yellow on standalone banner `L80`!), wire all 87 buttons to `.btn-uniform .btn-lbl` + `localStorage` persistence, replace 4 native `disabled` sites + 4 multi-primary cards/modals + 5 `✕` close buttons + unlabelled `#txtRetReason`, `128×128` live view-switching tutorial, `375px` table overflow wrappers, `/api/update-check`.
- [ ] **4A.6** Generate `docs/TEAMS_CARD.md`; pass `check.sh`, `check_app_ui.py` (`0`), `check_app_playwright.py`, `ps51.yml`, fresh review (`0 MAJOR`), merge.

### Batch 4B — `rhope-ops/kanon`
- [ ] **4B.1 Cleanroom Trial #3 (`B7`, `G5`):** Fix `kanon/scripts/build_flow_package.py:58` (`literal()` `@` + `@{` WDL escaping) and complete Cleanroom verification (`docs/reviews/`) before retiring `build_flow_{solution*,package,payload}.py` (998 LOC) onto `schima/packager.py` (`RhopeOps`/`rops`/`89127`, Solution `.zip` default).
- [ ] **4B.2 Kit Sync & Hygiene (`M5–M8`, `m2`, `G6`):** Sync `kit-v1.2.0` + `engine-v72` + `schima_stub.py`; delete redundant `scripts/build_paste_bundles.py` and dead code in `scripts/build_readme.py`; scrub `90-161.Z`, `RADE`, `Lane C`, `PFM`, `raw.githubusercontent.com` in `AGENTS.md`, `.check`, and `.claude/skills/{deliver,verify,round}/PROJECT.md`; remove hardcoded `/opt/psmods/` from `scripts/lint.sh`.
- [ ] **4B.3 Release, Manifest & Hard `RADE` Cutover (`B7`, `G6`):** Fix `kanon/.github/workflows/release.yml:121` (`Kanon-T24-full-flows-r*.zip`); add `start` script to `mode: "deploy"` in `paste_bundles.json` + bookmarkable `paste/kanon.txt`; migrate all 10 `kanon/scripts/gov/` scripts (`src/site-common.ps1`, `T16..T33`, `build_task_scripts.py`) to `$env:ANAX_*` / `anax-made/1` only.
- [ ] **4B.4 Runtime & R56 Defect Fixes (`B4`, `M2`, `m1`):** Migrate `Kanon-WebBridge.ps1` + `Routes` (1,946 LOC) onto `Anax-WebBridge.ps1` (fixes `Mutex`/`$tempRoot`/listener leaks `L1154-1201`), `Kanon-T24-zip-r8.ps1` onto `Anax-FlowZip.ps1` (adds `pfm_SiteUrl` injection & `MemoryStream` disposal), `Kanon-T27-uninstall` + `T33` onto `Test-AnaxUninstallLock`; fix **R56 duplicate publication intake error**, full wrapped error output, per-OPR Org Box persistence, and PDF/DOCX intake format guidance & metadata extraction.
- [ ] **4B.5 Restored Kanon UI Migration (`Q8`, `M3`, `M4`):** Migrate `kanon/app/kanon.html` (1,194 LOC) onto `app-shell` implementing the approved `kanon_restored_preview.html` layout: 70/30 operational desk restored from T22, `1152px` wide OPR + Org Box setup modal, Option C top band, `128×128` auto-launch tutorial BEFORE onboarding, fix 3 multi-primary cards/modals + 9-button `.row` `L253` + 5 unlabelled inputs/2 orphan labels + `#B91C1C`/`#D9A900`, `/api/update-check`.
- [ ] **4B.6** Generate `docs/TEAMS_CARD.md`; pass `check.sh`, `check_app_ui.py` (`0`), `check_app_playwright.py`, `ps51.yml`, fresh review (`0 MAJOR`), merge.

### Batch 4C — `rhope-ops/ion`
- [ ] **4C.1 Kit Sync & Flow Consolidation (`B5`, `m2`, `G2`):** Sync `kit-v1.2.0` + `engine-v72` + `schima_stub.py`; retire `ion/scripts/build_flow_solution*.py` (629 LOC, eliminating `ion`/`51000`/`ion_shared*` collision, banned `shared_flowmanagement`, and missing Button invoker auth rewrite) onto `schima/packager.py`; delete redundant `ion/scripts/build_paste_bundles.py` (188 LOC incl. dead `APP_FILES` & `--check` write side effect).
- [ ] **4C.2 Hard `RADE` Cutover, Uninstall & CI Fixes (`B4`, `B7`, `M5`, `M9`, `G6`):** Move `ion/rade/` -> `ion/scripts/gov/`; update `.github/workflows/{ps51,release}.yml` (`scripts/gov/**`, remove `rade-release.json`); migrate `Install-IonAuditSite` + `provision_audit_site.ps1` onto `Anax-PnP.ps1` (adds missing 429/503 retries), `Install-IonFlowZip` onto `Anax-FlowZip.ps1`, and `Uninstall-IonApp` onto `Test-AnaxUninstallLock` + `$env:ANAX_MODE`; set `Set up the Audit Site`, `Prepare the Ion flows`, `Import the Ion flows` to `default: true` (`UI-10`); standardize bookmarkable `paste/ion.txt`; wire `tests/test_ion_html_app.py` into `ion/scripts/check.local.sh`.
- [ ] **4C.3 WebBridge Migration (`M2`, `m2`):** Migrate `Ion-WebBridge.ps1` + `Routes` (1,342 LOC) onto `Anax-WebBridge.ps1` (adds `powerAutomateUrl` `https://` validation, removes dead `/api/scan/pause` + 5 unused `Scan*` state keys, adds `/api/update-check`).
- [ ] **4C.4 HTML Migration (`M3`, `M4`):** Migrate `ion/app/ion.html` (944 LOC) onto `app-shell`: fixes **Sun + Moon specificity bug (`UI-5`)**, Option C top band, `128×128` auto-launch live view-switching tutorial, labels all 11 unlabelled inputs, `esc()` single-quote hardening, full `.btn-uniform .btn-lbl` coverage, `prefers-reduced-motion`.
- [ ] **4C.5** Update `ion/README.md:30` (`Speak with your WCO` -> unified `Rhope-Ops`) + generate `docs/TEAMS_CARD.md`; pass `check.sh`, `check_app_ui.py` (`0`), `check_app_playwright.py` (with explicit Sun/Moon exclusivity assertion), `ps51.yml`, fresh review (`0 MAJOR`), merge.

**Exit Gate (Batch 4):** All 3 repos green on `check.sh`, `check_app_ui.py` (`0`), `check_app_playwright.py`, and `ps51.yml`, merged to `main`.

---

## Batch 5 — Early-Stage Fleet Foundation + Starter Option C Shells (PARALLEL: `nomos`, `poros`, `chrysos`)

**Execution:** 3 parallel PRs (1 per repo, per `G7`) once Batch 1b starter preview is approved and Batch 2 (`engine-v72`) merges.  
**Closes:** `B8`, `M5`, `M6`, `M8`, `M11`, `m3`.

Repeat for **each** of `rhope-ops/nomos`, `rhope-ops/poros`, `rhope-ops/chrysos`:
- [ ] **5.1 Kit Sync & Clean Slate:** Sync `kit-v1.2.0` + `engine-v72`; delete retired `GEMINI.md` and leftover tracked cached kit `.py` files; restore missing `.agents/rules/` in `nomos`.
- [ ] **5.2 CI & Hardened Stub (`B8`, `M5`):** Migrate inline `check.yml` -> `reusable-check.yml`; add `.github/workflows/ps51.yml` calling `reusable-ps51.yml`; replace outdated 58-LOC `scripts/anax_stub.py` with synced 92-LOC hardened stub.
- [ ] **5.3 Canonical Identity & Manifests (`B8`, `M11`):** Update `scripts/paste_bundles.json` (`rhope-ops/SPAR` -> `rhope-ops/nomos`, `rhope-ops/36-3003.Z` -> `rhope-ops/poros`, `rhope-ops/65-601.Z` -> `rhope-ops/chrysos`); scrub `SPAR`/`36-3003.Z`/`65-601.Z`/`CRM` in `AGENTS.md`, `check.local.sh`, `round/PROJECT.md`; emit bookmarkable `paste/{nomos,poros,chrysos}.txt` with `mode: "deploy"` + `mode: "test"`.
- [ ] **5.4 Starter Option C WebUI + Thin WebBridge (`G7`):** Create `app/src/{nomos,poros,chrysos}.{manifest.json,css,body.html,js}` -> build `app/{nomos,poros,chrysos}.html` via `scripts/build_app_html.py`; add minimal `scripts/gov/{Nomos,Poros,Chrysos}-WebBridge.ps1` (~40 LOC calling `Start-AnaxWebBridge` from `Anax-WebBridge.ps1`) + Two-Lock `Uninstall` script (`Test-AnaxUninstallLock`).
- [ ] **5.5 Start Here & Teams Card (`m3`):** Standardize `README.md` Start Here (`**Rhope-Ops**` casing + script links) and generate `docs/TEAMS_CARD.md`.

**Exit Gate (Batch 5):** All 3 repos pass `check_lock.py --verify`, `check.sh`, `check_app_ui.py` (`0`), `check_app_playwright.py`, `ps51.yml`, `TEAMS CARD PASS`, fresh review (`0 MAJOR`), merged to `main`.

---

## Batch 6 — Gov-Device Fresh-Install E2E, A/B Trials, Central Log & Gmail Cleanup

**Target:** Live DoD365 gov device + `rhope-ops/logs` + Administrator Gmail.

- [ ] **6.1 Stage Teams Bundles:** Upload all 8 built `.txt` bundles (`anax-update-round.txt`, `ion.txt`, `kanon.txt`, `archon.txt`, `schima.txt`, `nomos.txt`, `poros.txt`, `chrysos.txt`) to Teams `Files > Anax/bundles/`.
- [ ] **6.2 Gov-Device E2E & A/B Rounds (`G5`):**
  - Run `anax-update-round.txt` (verify fresh install, update check/launch, DPI at 100%/125%/150% `Default` vs `Icons` A/B, taskbar icon, hidden console, flicker-free progress, multi-line log copy, missing-site uninstall prompt).
  - Run Archon fresh install + **IL5 Legacy-vs-Solution A/B** on `ARC-F01..F03` (`make.powerautomate.appsplatform.us`).
  - Run full fresh-install + uninstall E2E rounds for `ion`, `kanon` (verifying R56 fix + restored T22 UI), `schima`, and smoke install/uninstall for `nomos`, `poros`, `chrysos`.
- [ ] **6.3 Central Log (`rhope-ops/logs`):** Append sanitized milestone/decision rows to `log/LOG.md` via PR (`scripts/check.sh` + `check_content.py` pass) and merge.
- [ ] **6.4 Gmail Round Cleanup (`AGENTS.md` Default 6):** Once sanitized Ion I8 (`1a24b9753533d4f3`) and Kanon R56 (`1a24bc5a99e725f3`) round results are merged to `origin/main`, trash processed round e-mails and `rhope-ops` notifications and report exact counts.

**Final Fleet Exit Criteria:** **9/9** DoD365 repos green on `check.sh`, `check_lock.py --verify`, `nipr_guard.py`, `check_app_ui.py`, `check_app_playwright.py`, `ps51.yml`, and `TEAMS CARD PASS`, with **0** `BLOCKER`s and **100%** fresh-install + uninstall E2E pass on gov device.
