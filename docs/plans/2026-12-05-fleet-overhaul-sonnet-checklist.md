# Implementation Plan: Fleet Standard + 4-App Overhaul + Wing-Wide Archon (Sonnet Worker Checklist)

**Date:** 2026-12-05 (America/Chicago)  
**Mode:** `/plan` + `/grill-me` (all **25 design decisions** DEC 1–DEC 25 locked with the Administrator)  
**Target Workers:** Claude Sonnet workers via API (1 repo worker at a time on 2-vCPU VMs; 1 consolidated PR per repo wave; every sub-task has exact files, exact schemas, exact commands, and binary pass/fail gates)  
**Approved Visual Spec:** [icon-button-preview.html](../previews/2026-12-05-icon-button-preview.html) (USAF Light & Dark 1.3.0 tokens + `Button Style: Default | Icons`)

---

## All 25 Locked Design Decisions (DEC 1 – DEC 25)

| # | Area | Approved Decision |
|---|---|---|
| **DEC 1** | Sequencing | Unified 7-wave checklist: `Kit (kit-v1.0.0) → Anax (engine-v70) → Ion (0.9.0) → Kanon (0.9.2) → Schima (0.9.0) → Archon (0.9.0) → Fleet Sync & E2E Rounds`. Skip patching `engine-v69` assets since `engine-v70` supersedes it. |
| **DEC 2** | Anax Identity | Hybrid: everyday end-user instructions say `"this window"` or `"<AppName> Setup"`. Installing any Rhope-Ops app also installs a central `"Anax"` admin app shortcut to diagnose, repair, back up, restore, or uninstall any installed app from one screen. |
| **DEC 3** | Icons & Buttons | Exact locked USAF Light/Dark 1.3.0 tokens (`usaf.css`). Every app has Settings toggle `Button Style: Default | Icons`: `Default` = `40×40px` utility/nav/Close icons + fixed uniform `120×40px` Icon+1-word for `Success` (green ✓), `Skip` (yellow ⏭), `Failure` (red ✕), and primary actions (`Run`/`Install`/`Next`); `Icons` = `40×40px` uniform icon-only everywhere with tooltip + `aria-label`. Identical aligned red `✕` in top-right and every modal (no `"✕ Close"`). |
| **DEC 4** | Fleet QoL Defaults | 6 baked-in defaults across `archimedes_lever` + Anax + all 4 apps: (1) No dead clicks; (2) Section-by-section tutorial rule in `archimedes_lever`; (3) Auto-open app during round review + Two-Lock Uninstall Guard across all 4 apps; (4) Expand URL masking (`*.appsplatform.us`, `*.azure.*`, `*.usgovcloudapi.net`, `*.microsoftonline.us`) + visible warning on feedback inputs; (5) Clipboard hand-step cards show exact filename/path + Re-copy icon; (6) Save/restore prefs (`theme`, `buttonStyle`), `Esc` closes modals, overwrite confirm prompt. |
| **DEC 5** | Zero AMSI & WinForms Archive | **ALL APPS:** Archive ALL legacy WinForms UI code (`ion`, `kanon`, `archon`) into `archive/winforms/` and remove from ALL shipped bundles (`paste/*.txt`). Drop `engine/` and `paste/` from `AMSI_EXEMPT_DIRS` in `nipr_guard.py:209`. Zero `Add-Type`/`csc.exe`, zero `NonPublic` reflection, zero rogue runspaces (Anax one-door helper only), zero `CreateNoWindow`/`-WindowStyle Hidden` AMSI triggers. Publisher = `Rhope-Ops` across ALL apps. |
| **DEC 6** | NIPR PA URL | Shared local `%LOCALAPPDATA%\Anax\powerautomate-url.txt` (never in git/scripts), with step-by-step STE instructions right next to the input showing how to get it (`make.powerautomate.appsplatform.us` → Solutions → copy URL). Shared across all 4 apps. |
| **DEC 7** | Schima Bridge & Templates | Add `Schima-WebBridge.ps1` (localhost PnP 1.12.0 bridge) for live SharePoint site validation + list/GUID/column loading; hard-block placeholder exports; remove `"USAF"` badge text and ticketing examples; 2 real non-ticketing examples per flow across all 13 templates. |
| **DEC 8** | Archon Core Fixes | Fix T04 `h=061b9976` (remove unsupported `-Header` on `Invoke-PnPSPRestMethod`); persist Fields 2–5 to SharePoint; 75–80% viewport Roster screen at end of tutorial + targeted Outlook COM GAL Resolve (`CreateRecipient($q).Resolve()`, manual fallback); restore `"Promotion Requests"`, split `"Security"` & `"Clearance"` (no `/`), pre-filled Fields 1–5 + Save/Load override with overwrite confirm; Name-first, Role-second display; aligned red `✕`. |
| **DEC 9** | Wing-Wide Archon Topology | Single Wing SharePoint site + 1 Master Solution, with SharePoint Groups (`ARC Wing Admins`, `ARC Org CSS`, `ARC Unit Members`) + `ARC-Organizations` directory list. Every package tagged with `OriginatingOrg` + `OwningOrg` + per-hop `Org`. |
| **DEC 10** | 3-Admin Bootstrap Lock | Write-once `ARC-Governance` lock: first installer = Primary Wing Admin; tutorial **hard-blocks** finish until they name **2 DIFFERENT Backup Wing Admins (3 total Wing Admins, equal rights)**. Backup Admins must click **Accept Admin Role** before the Wing site unlocks for live packages. App blocks dropping below 3 (or 2 minimum during replacement). **Zero secret backdoor in code** — SharePoint Site Collection Administrator (SCA) is the native auditable break-glass path. |
| **DEC 11** | Zero-Trust CSS Onboarding | Two-tier delegated invite: Wing Admins (or an already-verified Org CSS for their OWN orgs only) add peer CSS email + Org tags to `ARC-Org-CSS` and generate an Outlook onboarding draft (Wing Site URL + Archon `.txt` link + assigned Orgs). First launch verifies signed-in SharePoint identity against `ARC-Org-CSS`; unlisted users stay in Submitter mode with `"Request CSS Access"` button (zero self-elevation). |
| **DEC 12** | USAF Org Catalog | Built-in USAF Standard Org Catalog (`Wing/HQ Staff`: CC/CV/CCC/JA/IG/PA/SE/XP/DS/FM/EO/HC; `Groups`: OG/MXG/MSG/MDG/CG/RG; `Squadrons`: OSS/FS/ARS/AS/AMXS/MXS/CES/CS/CF/FSS/LRS/SFS/CONS/MDOS/MDSS) PLUS `"+ Add Custom Org / Flight / Det"`. |
| **DEC 13** | Multi-Org Queue Scoping | Default Queue = `"My Organizations"` (with per-org filter chips) + optional `"All Wing (Read-Only)"` tab to track originated packages after they leave for Group/Wing HQ; action buttons on other orgs' packages are locked (`aria-disabled="true"`) with anchored popover naming the owning Org CSS. |
| **DEC 14** | Monthly Roster Validation | Monthly Power Automate reminder to each Org's CSS (CC Wing Admins only at >45 days overdue) + in-app USAF Yellow `"Validation Due"` banner at >30 days with 1-click `"Confirm Roster Current"` or `"Edit Roster"` + `"Stale Roster"` badge at >45 days (never hard-blocks urgent packages). |
| **DEC 15** | Master Solution Co-Owners | Only the Primary Wing Admin imports the 1 Master Solution during bootstrap (subsequent Org CSS skip flow import once `ARC-Governance.FlowsInstalled = true`), followed by a 1-step tutorial card instructing them to add **both Backup Wing Admins (3 total)** as Co-Owners on the flows (with 1-click Copy buttons for both emails). |
| **DEC 16** | Kanon IL5 Conn Refs | Default next round: **2 connection references ONLY** (`rops_sharedoffice365` + `rops_sharedsharepointonline`, zero `"alt"` refs) under Publisher `Rhope-Ops`, hard CI check `count == 2`, pre-import note to pick existing connections (never click `+ New connection`). **Backup flag (`--legacy-conn-refs`)** pre-built in `build_flow_solution.py` keeping `pfm_shared...` schema names if IL5 picker balks. |
| **DEC 17** | Solution/Flow Naming | Shared `%LOCALAPPDATA%\Anax\wing-config.json` across all 4 apps (`wingPrefix`, uppercase alphanumeric 3–10 chars, e.g. `9999ABW`). **ALL** solutions and flows across ALL 4 apps follow `{AppName}{WingPrefix}{Name}` (internal XML `UniqueName`, starts with letter → Dataverse-safe) and `{AppName} {WingPrefix} - {Name}` (display name). |
| **DEC 18** | Kanon E2E Smoke Test | Right after T24 imports the 5 flows, trigger `F04 On-Demand Status Report` on the test site and confirm a `Succeeded` run / received status email before marking the round complete. |
| **DEC 19** | Schima T06 Flow Target | Deterministic T06 walkthrough: auto-open Schima → Template 01 (`Email me when a new item is added`) → enter real test site → live bridge loads real lists → pick `SCH Flow Registry` (provisioned by T02) → export Solution `.zip` (`Schima{WingPrefix}NewItemAlert`, Publisher `Rhope-Ops`) → import in Power Automate → confirm zero `GetTable` 404s + trigger 1 test item. |
| **DEC 20** | Fleet WebBridge Lifecycle | Standardized across **ALL 4 apps** (`Archon`, `Kanon`, `Schima`, `Ion`): launch via shortcut/round = live PnP WebBridge (1 sign-in/session, clean shutdown on red `✕`). Opening `.html` directly without bridge shows a standard top info banner telling the user to launch via the `<AppName>` shortcut (never a confusing `"Offline mode"` toast). |
| **DEC 21** | Ion Single Paste | Keep 1 single `paste/ion.txt` after archiving 8,717 lines of WinForms UI and eliminating every AMSI trigger (`0` findings on zero-exemption `nipr_guard.py`); test Ion FIRST in Wave 7 (only split into 2 pastes if Defender flags pure size). |
| **DEC 22** | Ion 3 Pastes & Thorough Strip | Keep all 3 Ion pastes (`ion.txt`, `Ion-script.txt`, `Ion-Constrained-Script.txt`) and apply zero-AMSI + `33-332.Z` strip to all three. Thoroughly strip `90-161.Z`/`90161Z` from Kanon AND archive all legacy WinForms UI in Ion, Kanon, and Archon. |
| **DEC 23** | Central Anax Admin UI | Build the central `"Anax"` Admin App as **Edge-HTML + localhost WebBridge** (exact same USAF 1.3.0 UI, `Default | Icons` toggle, aligned red `✕`, zero WinForms/AMSI overhead as all 4 apps). |
| **DEC 24** | No Dead Clicks UX | Keep inactive buttons clickable (`aria-disabled="true"` subtle muted state); clicking opens an **anchored contextual popover/toast** near the button explaining WHY it does nothing + the 1 step to unlock it (auto-dismisses in 5s or on click-away/`Esc`). |
| **DEC 25** | Sonnet PR Delivery | **1 consolidated PR per repo wave** (7 PRs total: `archimedes_lever`, `anax`, `ion`, `kanon`, `schima`, `archon`, then `nomos`/`poros`/`chrysos`) with atomic sub-task commits, full `scripts/check.sh` + zero-exemption `nipr_guard.py` + `scripts/check.sh --content` + fresh review before merge. Save finalized checklist in `archimedes_lever/docs/plans/2026-12-05-fleet-overhaul-sonnet-checklist.md`. |

---

## Execution Rules for Sonnet Workers

1. **VM Resource Budget (`nproc=2`):** Run **1 heavy repo worker at a time**. Wrap long checks in `timeout 540` (use `CHECK_SHARD=1/2` then `2/2` sequentially if full `check.sh` is slow).
2. **Git & Review Gates:** Never push directly to `main`. Create one branch per wave (`claude/wave-N-<repo>`), commit each numbered sub-task (`W1.1`, `W1.2`...) atomically, run `scripts/check.sh`, `python3 <kit>/scripts/nipr_guard.py`, and `scripts/check.sh --content`, open 1 PR per wave, and get 1 fresh review (0 MAJOR) before merge. Lane B PRs wait for the Administrator's merge.
3. **Zero PII / Gov Data:** Never commit real names, emails, tenant URLs, or gov error dumps. Use `<site>` in text, `example` in code, and invented sample data.
4. **Stop on Block:** Never weaken a guard, add an exemption, or skip a test. If a check fails or blocks, fix the root cause or stop and report.

---

## Wave 1: Kit (`rhope-ops/archimedes_lever` → `kit-v1.0.0`, 1 PR)

- [ ] **W1.1 — Save Checklist, Check PR #377 & Apply Approved Rules (`T1`, `T2`, `T6`):**
  - Check if `archimedes_lever` PR #377 (`claude/project-thread-48ys66`) is merged; merge as Lane A if open.
  - Save this checklist to `docs/plans/2026-12-05-fleet-overhaul-sonnet-checklist.md`.
  - Replace Hard rules & Defaults in `AGENTS.md` with exact approved `T1` (9 hard rules) and `T2` (9 defaults) from `docs/plans/2026-12-05-fleet-standard-text.md`.
  - Add `docs/standards/app-ui-standard.md` (linked from `ui-design` / `pages-and-tools` skill) codifying:
    - USAF Light & Dark 1.3.0 tokens (`docs/brand/usaf.css`) ONLY; fail check on `fulcrum` in app CSS (fix `.agents/rules/ui-and-html.md:12`).
    - `Button Style: Default | Icons` Settings toggle (`40×40px` / `120×40px` uniform widths) + identical aligned red `✕` in top-right and every modal.
    - Section-by-section tutorial rule (walks every screen explaining every field, ends with hands-on setup + flow export/import).
    - No dead clicks (`aria-disabled="true"` + anchored 5s contextual popover).
    - Standardized WebBridge lifecycle + standalone top info banner (DEC 20).
    - Standardized Two-Lock Uninstall Guard (`ANAX_MODE=uninstall` + marked test-site check).
    - Publisher `Rhope-Ops` + `{AppName}{WingPrefix}{Name}` solution/flow naming.
- [ ] **W1.2 — Zero-AMSI `scripts/nipr_guard.py` (D2 & DEC 5):**
  - Change `AMSI_EXEMPT_DIRS` (`scripts/nipr_guard.py:209`) from `{"engine", "paste", "tests"}` to `{"tests"}` ONLY.
  - Remove `Add-Type -MemberDefinition` DPI/AUMID allowlist (`scripts/nipr_guard.py:90-123`) so **zero** inline C# / `csc.exe` / `DllImport` passes.
  - Add checks blocking: `RunspaceFactory`/`CreateRunspace`/`[powershell]::Create` outside Anax's single reviewed helper; code inside `@'...'@` here-strings; split-base64; `Assembly::Load`; `BindingFlags` `NonPublic`; `CreateNoWindow`; `-WindowStyle Hidden` in shipped pastes; literal `'Bypass'` token strings.
  - Add unit tests in `tests/` proving every new check catches violations and passes clean code.
- [ ] **W1.3 — D4 Deletions, T7 CI Fallback, Tone Layer, Header Check, Round Skill, Sync & D5 Cleanup:**
  - Delete `rule_ablation.py`, `docs/rule-tests.md`, `.claude/skills/rule-change/`, `check_review_record.py` (+ workflow), `bloat_check.py` (+ test); add ~10-line skill-format check in `scripts/check.sh`.
  - Add `T7` CI minutes-cap fallback in `scripts/deliver.py` + `paths-ignore` & `concurrency` in `.github/workflows/`.
  - Extend `scripts/check_instructions.py` + `.claude/skills/instructions/SKILL.md` with `instructions-tone: office`.
  - Add `code-header-dod: on` opt-in check in `code_standard.py` matching exact `T3` header.
  - Unify round skill: one shared round skill + 5-line `PROJECT.md` slot table per app + `Mode` (`Full`/`Constrained`) column + never log `LanguageMode`.
  - Cached kit mode + thin-file sync + `--fleet` batch sync + CI callers pinned to kit tags (`kit-v1.0.0`); update `kit.config.json` (`nomos`, `poros`, `chrysos`; drop `archimedes_plugins`); add `kit-v` tag support in drift/`check_lock`/`kit_package`.
  - Rename remaining `"RADE"` → `"Anax"` across kit docs/scripts.
  - D5 cleanup (remove closed reviews, trial dumps, `docs/LOG.md`, old marks; fresh `DECISIONS.md`/`CHANGELOG.md` at `kit-v1.0.0` keeping active `DECISIONS` rows).
- [ ] **W1.4 — Release `kit-v1.0.0`:**
  - Bump `KIT_VERSION` to `1.0.0` (+ one-time `release_guard` reset).
  - Verify `scripts/check.sh` → `CHECK PASS`, open Wave 1 PR, fresh review (0 MAJOR), merge, tag `kit-v1.0.0`.

---

## Wave 2: Anax (`rhope-ops/anax` → `engine-v70` / `0.9.0`, 1 PR)

- [ ] **W2.1 — Zero-AMSI Engine Overhaul (`engine/`):**
  - Remove `Add-Type -MemberDefinition` (`user32.dll` DPI & `shell32.dll` AUMID) from `engine/anax_ui.ps1:38231, 38239` (use pure managed `AutoScaleMode = Dpi` + `Application.EnableVisualStyles()`).
  - Remove all `BindingFlags 'NonPublic'` reflection (`Control.DoubleBuffered`, `IsPerMonitorV2Awareness`) from `engine/ps/window/*.ps1`.
  - Remove `CreateNoWindow = $true`, `-WindowStyle Hidden`, and literal `'Bypass'` token strings (`PSExecutionPolicyPreference`) from `04-steps.ps1`, `05-installed.ps1`, `07-checks.ps1`.
  - Add single reviewed one-door runspace helper (`Invoke-AnaxRunspace`) in `engine/ps/`.
  - Refactor bundle unpacking (`03-files.ps1` + `engine/anax_build.py`) so embedded app payloads pass zero-exemption `nipr_guard.py`; inject exact `T3` header + `T5` ConstrainedLanguage check at the top of the engine's start function (supporting Ion's line-2 message naming `Ion-Constrained-Script.txt`); rename remaining `"RADE"` → `"Anax"` (including `RADE_MODE`/`RADE_MADE` → `ANAX_MODE`/`ANAX_MADE` with compatibility check if needed); verify Anax has **no semver downgrade blocker** so Ion can safely move from `2.0.1` → `0.9.0`.
- [ ] **W2.2 — Fix Round Number Bug, Header De-Dup, Uniform Buttons & USAF Outcome Controls:**
  - Fix `engine/anax_build.py:227-230` (`app_capabilities`): order `sources` so `bundle` overrides `APP` (never `[APP, bundle, APP]`), fixing missing `$round` left of `Choose` in Schima.
  - Header de-dup: OS title bar = `"<AppName> v<Ver>"`; top band (`64px`) = single `<APPNAME>` + `<TagLine>` + Round # left of `Choose`.
  - Uniform button widths (`engine/anax_ui.ps1:449-478`): strict `40×40px` icon-only utility/nav/Close buttons + fixed `120×40px` `Default`-mode outcome/primary buttons (`Success`, `Skip`, `Failure`, `Run`, `Install`, `Next`); honor shared `%LOCALAPPDATA%\Anax\ui-prefs.json` (`buttonStyle: "default" | "icons"`).
  - Outcome buttons (`ui-cards.ps1:519-525`): USAF 1.3.0 Green ✓ `Success`, Yellow ⏭ `Skip`, Red ✕ `Failure`.
  - Replace `"Close the tour"` / `"✕ Close"` (`ui-shell.ps1:1086`, all dialogs) with identical `40×40px` red `✕` icon button.
- [ ] **W2.3 — Hybrid Anax Identity + Edge-HTML Central Admin App (DEC 2 & DEC 23):**
  - Replace everyday end-user `"Anax"` strings in hand steps/cards (`ui-shell.ps1`, `ui-cards.ps1`, `ui-runner.ps1`) with `"this window"` or `"<AppName> Setup"`.
  - Create **Edge-HTML + localhost WebBridge** Central Admin App (`engine/admin/anax-admin.html` + `Anax-AdminBridge.ps1`, USAF 1.3.0 tokens, `Default | Icons` toggle, aligned red `✕`) that lists every installed Rhope-Ops app and runs `Diagnose`, `Repair`, `Back up`, `Restore`, or `Uninstall` from one screen.
  - Update `05-installed.ps1` so installing ANY Rhope-Ops app creates/updates the `"Anax"` Start Menu / `OneDrive\Anax\` shortcut launching `Anax-AdminBridge.ps1`.
- [ ] **W2.4 — Shared Configs, Auto-Open, Clipboard Card, Two-Lock Uninstall & URL Masking:**
  - Shared `%LOCALAPPDATA%\Anax\wing-config.json` (`wingPrefix`) + `%LOCALAPPDATA%\Anax\powerautomate-url.txt` + `Get-AnaxPowerAutomateUrl -Page Solutions|Flows` (with STE instructions on how to copy it from Edge).
  - Support `"autoOpen": true` on guide/script steps (`ui-cards.ps1`, `04-steps.ps1`) so Edge opens the app automatically when ready for review.
  - Clipboard guide cards (`ui-cards.ps1:507-535`): always display exact filename/path + `40×40px` Re-copy icon button.
  - Shared Two-Lock Uninstall helper `Test-AnaxUninstallLocks` (`ANAX_MODE=uninstall` + exact site match in `Config\<APP>-restore-test-site.txt`).
  - Expand `MaskHostRx` (`01-base.ps1:20-21`) to mask scheme-less `*.appsplatform.us`, `*.azure.com`, `*.azure.us`, `*.usgovcloudapi.net`, `*.microsoftonline.us` + add `"Do not paste internal DoD or Azure URLs here."` warning above feedback inputs.
  - Add clickable `aria-disabled` + contextual explanation tooltip/popover for disabled buttons.
- [ ] **W2.5 — Verify & Release `engine-v70` (`VERSION = 0.9.0`):**
  - Sync to `kit-v1.0.0`, add `T4` LICENSE, remove `"Public repo"` rule.
  - Verify zero-exemption `nipr_guard.py` → `NIPR GUARD PASS` and `scripts/check.sh` → `CHECK PASS`.
  - Open Wave 2 PR, fresh review (0 MAJOR), merge, release `engine-v70` (confirm `anax-engine.sha256` + `anax.lock.json` attached).

---

## Wave 3: Ion (`rhope-ops/ion` → `0.9.0`, 1 PR)

- [ ] **W3.1 — Archive Legacy WinForms UI & Keep All 3 Pastes Clean (DEC 5, 21, 22):**
  - Move `src/app/Ion-Window-window.ps1`, `Ion-Window-site.ps1`, `Ion-Window-theme.ps1`, `Ion-Window-cards.ps1`, `Ion-Window-selfcheck.ps1` (8,717 lines) into `archive/winforms/`.
  - Remove all 5 WinForms files from `scripts/paste_bundles.json` so Edge-HTML (`app/ion.html` + `Ion-WebBridge.ps1`) is the sole UI.
  - Keep all 3 pastes (`paste/ion.txt`, `paste/Ion-script.txt`, `paste/Ion-Constrained-Script.txt`) and ensure all 3 pass zero-exemption `nipr_guard.py`.
- [ ] **W3.2 — Zero-AMSI Compliance:**
  - Route all runspaces (`src/ReaderPool.psm1`, `src/ChannelScan.psm1`, `src/app/Ion-WebBridge-Routes.ps1`, `src/app/Ion-BreachWorkbench.psm1`) through `Invoke-AnaxRunspace`.
  - Replace `New-Module -Name IonReaders -ScriptBlock ($Init.Ast.GetScriptBlock())` (`src/ReaderPool.psm1:61`) and reflection calls (`src/ContainerText.psm1:66`, `src/Accountability.psm1:74,230,232`) with static module imports / direct property access.
- [ ] **W3.3 — Strip `33-332.Z` / `33332` & Standardize Flow Naming:**
  - Strip `33-332.Z` and `33332` from `scripts/paste_bundles.json`, `README.md`, `scripts/check.local.sh:29`, `rade/Install-IonFlowZip.ps1`, `scripts/build_flow_solution*.py`, `flow/solution/unpacked/*`, `training/deck.json`, `.github/workflows/release.yml`, all 3 pastes, and tests. Keep `ref/afi33-332.txt` untouched.
  - Flow Solution Publisher = `Rhope-Ops`; naming = `Ion{WingPrefix}{Name}` (`Ion {WingPrefix} - {Name}`).
- [ ] **W3.4 — UI/QoL Standard, WebBridge Banner, Tutorial & E2E Round:**
  - Apply USAF 1.3.0 tokens, de-duplicated header, aligned red `✕` in top-right and every modal, `Button Style: Default | Icons`, uniform widths, `aria-disabled` anchored popovers (DEC 24), `Esc` close, standalone WebBridge banner (DEC 20), shared `wingPrefix` + NIPR PA URL (with STE instructions), and section-by-section tutorial finishing with `wingPrefix` + flow export/import.
  - Wire `Test-AnaxUninstallLocks` into `Clear-IonTestSite.ps1`; add combined E2E fresh-install + audit site + flow import + auto-open `app/ion.html` round bundle.
  - Sync to `kit-v1.0.0` + `engine-v70`, `VERSION = 0.9.0`, `T4` LICENSE, remove `"Public repo"`. Rebuild all 3 pastes, verify `nipr_guard.py` (0 findings) & `scripts/check.sh` → `CHECK PASS`, open Wave 3 PR + fresh review.

---

## Wave 4: Kanon (`rhope-ops/kanon` → `0.9.2`, 1 PR)

- [ ] **W4.1 — Fix T24 Flow Import Failure & Add Backup Flag (DEC 16, 17, 18):**
  - Remove `"connectionOwner": "alt"` from `F05` (`flow/solution/defs/90161Z-F05-dead-man-switch-r1.json:3` → `Kanon-F05-dead-man-switch-r1.json`) so all 5 flows reuse ONLY 2 connection references (`rops_sharedoffice365` + `rops_sharedsharepointonline`).
  - Add `--legacy-conn-refs` flag in `scripts/build_flow_solution.py` (backup build using `pfm_sharedoffice365_f5ecaf` + `pfm_sharedsharepointonline_4f40f5`) per DEC 16.
  - Fix hardcoded `/90-161.Z/_Backups` and `/90-161.Z/_Archive` REST paths in `F03` (`lines 1655-2509`) → `/Kanon/...`.
  - Set Publisher = `Rhope-Ops`, naming = `Kanon{WingPrefix}{Name}` (`Kanon {WingPrefix} - F01..F05 ...`).
  - Add hard CI tests in `tests/check_flow_solution.py`: `len(connection_references) == 2`, zero `_alt_` refs, zero `/90-161.Z/` paths, Publisher = `Rhope-Ops`.
- [ ] **W4.2 — Thorough Strip of `90-161.Z` / `90161Z` / `90161z-txx` / `PFM90161Z` → `Kanon` (DEC 22):**
  - Rename `scripts/gov/90161Z-*.ps1` → `Kanon-*.ps1`, `scripts/gov/paste/90161Z-*.txt` → `Kanon-*.txt`, `flow/solution/defs/90161Z-F0*.json` → `Kanon-F0*.json`, `90161Z-LIST-GUID` → `KANON-LIST-GUID`, `pfm_Library90161Z` → `rops_LibraryKanon`, `PFM90161Z` → `Kanon{WingPrefix}`.
  - Strip `90-161.Z` from `README.md`, `scripts/check.local.sh:15`, `scripts/paste_bundles.json`, flow email subjects/bodies (`F01`–`F05`), and `go.md`. Assert `grep` finds zero `90-161.Z` / `90161Z` in shipped code/UI/pastes.
- [ ] **W4.3 — Archive Legacy WinForms T22 UI & Standardize `app/kanon.html`:**
  - Move `90161Z-T22-window-r24.ps1`, `cards`, `site`, `theme` into `archive/winforms/` and remove from all shipped paste bundles so `app/kanon.html` + `Kanon-WebBridge.ps1` is the sole UI.
  - Apply USAF 1.3.0 tokens, de-duplicated header, aligned red `✕` in top-right and every modal, `Button Style: Default | Icons`, uniform widths, `aria-disabled` anchored popovers, `Esc` close, standalone WebBridge banner (DEC 20), shared `wingPrefix` + NIPR PA URL (with STE instructions), and section-by-section tutorial finishing with `wingPrefix` + flow export/import.
- [ ] **W4.4 — Clean Uninstall of Kanon 0.9.1 & E2E Round + F04 Live Smoke Test (DEC 6, 18):**
  - Update `Kanon-T27-uninstall.ps1` (wired to `Test-AnaxUninstallLocks`) to recycle all 14 lists **AND the `Kanon` document library**, plus remove legacy `0.9.1` local install records, shortcuts, and `Config\90161Z-*` files cleanly.
  - Wire E2E round bundle: Clean Two-Lock uninstall of `0.9.1` (if present) → Fresh install (14 lists + `Kanon` library) → T24 build & import 5 flows (guide card shows exact `.zip` filename + Re-copy icon + direct NIPR PA Solutions URL + note to pick existing connections) → **1-min F04 live smoke test** → Auto-open `app/kanon.html`.
  - Sync to `kit-v1.0.0` + `engine-v70`, `VERSION = 0.9.2`, `T4` LICENSE, remove `"Public repo"`. Rebuild pastes, verify `nipr_guard.py` (0 findings) & `scripts/check.sh` → `CHECK PASS`, open Wave 4 PR + fresh review.

---

## Wave 5: Schima (`rhope-ops/schima` → `0.9.0`, 1 PR)

- [ ] **W5.1 — Add `Schima-WebBridge.ps1` (Live SharePoint Checking, DEC 7 & 20):**
  - Build `scripts/gov/Schima-WebBridge.ps1` (localhost `HttpListener` + `PnP.PowerShell 1.12.0` via `Invoke-AnaxRunspace`, 1 sign-in/session, clean shutdown on red `✕`).
  - Endpoints: `POST /api/site/check` (validates site + returns real lists, GUIDs, column schemas), `GET/POST /api/config` (shared `%LOCALAPPDATA%\Anax\wing-config.json`, `powerautomate-url.txt`, `ui-prefs.json`).
  - Update `app/schima.html:169` CSP to `connect-src 'self' http://127.0.0.1:*`.
  - Update `refreshListsForSite()` (`app/schima.html:2225-2256`) to call `/api/site/check` live; show standard top standalone WebBridge banner (DEC 20) if opened without bridge.
- [ ] **W5.2 — Guarantee Working Power Automate Import & Deterministic T06 (DEC 7 & 19):**
  - Hard-block `.zip` download in `app/schima.html` & `schima/compiler.py` with field-level error if `site_url` contains `example` OR `list_id` (GUID) is unresolved.
  - Default export = Power Automate Solution `.zip`, Publisher = `Rhope-Ops`, naming = `Schima{WingPrefix}{FlowName}` (`Schima {WingPrefix} - {FlowName}`), reusing standard 2 connection refs.
  - Update T06 (`scripts/paste_bundles.json:494-513`) to `"kind": "script"` + `"autoOpen": true`: auto-opens Schima connected to `Schima-WebBridge.ps1`, walks user through Template 01 → real test site → live lists load → pick `SCH Flow Registry` → download Solution `.zip` (exact filename shown + Re-copy icon + direct NIPR PA Solutions URL) → import & confirm zero `GetTable` 404s + trigger 1 test item.
- [ ] **W5.3 — Templates Cleanup (`app/schima.html` + `templates/*.schima.json`):**
  - Change `"Recommended USAF Template"` (`app/schima.html:2564`) → `"Recommended Template"`.
  - Remove all ticketing system examples (`templates/12-*`, `app/schima.html:2438-2446`).
  - Ensure ALL 13 templates (3 featured + 9 regular `JOB_CARDS` + `07-pcs-watchdog`) have **2 real, non-ticketing operational examples**.
- [ ] **W5.4 — UI/QoL Standard, URL Scrubber & Two-Lock Uninstall:**
  - Apply USAF 1.3.0 tokens, de-duplicated header, aligned red `✕`, `Button Style: Default | Icons`, uniform widths, `aria-disabled` anchored popovers, `Esc` close, shared `wingPrefix` + NIPR PA URL (with STE instructions), and section-by-section tutorial finishing with live site check + flow export/import.
  - Wire `SCHIMA-T05-uninstall-r1.ps1` to shared `Test-AnaxUninstallLocks`; expand `Protect-SchimaText` (`SCHIMA-Common.ps1:63`) to mask `*.appsplatform.us`, `*.azure.*`, `*.usgovcloudapi.net`, `*.microsoftonline.us`.
  - Sync to `kit-v1.0.0` + `engine-v70` (verify `$round` appears left of `Choose`!), `VERSION = 0.9.0`, `T4` LICENSE. Rebuild pastes, verify `nipr_guard.py` (0 findings) & `scripts/check.sh` → `CHECK PASS`, open Wave 5 PR + fresh review.

---

## Wave 6: Archon (`rhope-ops/archon` → `0.9.0`, 1 PR)

- [ ] **W6.1 — Fix T04 `h=061b9976` & Persist Fields 2–5 + Wing-Wide Schemas (DEC 8, 9, 10, 12):**
  - Remove unsupported `-Header` from `Invoke-PnPSPRestMethod` in `scripts/gov/Archon.Data.ps1:133-134, 178`; replace with PnP 1.12.0 `Get-PnPListItem` / `Set-PnPListItem` + CSOM ETag check. Add unit test asserting zero `-Header` calls.
  - Update `schemas/lists/ARC-Taskers.json` & `Archon.WebBridge.ps1:480-488` to persist: `Background`, `Discussion`, `ViewsOfOthers`, `Recommendation`, `FromOffice`, `ActionOfficer`, `Tabs`, `OriginatingOrg`, `OwningOrg`.
  - Add 3 Wing-wide governance/directory SharePoint list schemas & provisioning in `T01`:
    1. `ARC-Governance` (write-once lock row: `PrimaryAdminEmail`, `BackupAdmin1Email`, `BackupAdmin2Email`, `Backup1Accepted`, `Backup2Accepted`, `WingPrefix`, `FlowsInstalled`, `SiteStatus` = `PendingAdmins|Active`; edit restricted to `ARC Wing Admins` group; no secret backdoor — SCA is native break-glass).
    2. `ARC-Organizations` (`OrgCode`, `OrgName`, `Tier` = `Wing|Group|Squadron|Flight`, `ParentOrg`, `LastValidatedUtc`, `ValidatedBy`).
    3. `ARC-Org-CSS` (`Email`, `DisplayName`, `AssignedOrgs`, `AppointedBy`, `Status` = `Active|Pending`).
  - Provision SharePoint Groups: `ARC Wing Admins`, `ARC Org CSS`, `ARC Unit Members`.
- [ ] **W6.2 — Zero-Trust 3-Admin Bootstrap, Delegated CSS Onboarding & USAF Org Catalog (DEC 10, 11, 12, 13, 15):**
  - Ship built-in **USAF Standard Org Catalog** (`Wing/HQ Staff`, `Groups`, `Squadrons`) + `"+ Add Custom Org / Flight / Det"`.
  - **Bootstrap flow (first installer):** Auto-populates installer as Primary Wing Admin; tutorial **hard-blocks** finish until installer names **2 DIFFERENT Backup Wing Admins (3 total, equal rights)**; adds all 3 to `ARC Wing Admins`; sends Outlook acceptance draft to both Backups; unlocks live packages once Backups accept; blocks removing an admin if count would drop below minimum.
  - **Delegated CSS onboarding:** Wing Admins (or verified Org CSS for their OWN orgs only) add peer CSS + Org tags to `ARC-Org-CSS` and generate an Outlook onboarding draft (Wing Site URL + Archon `.txt` link + assigned Orgs). First launch checks signed-in SharePoint identity against `ARC-Org-CSS`; unlisted users stay in Submitter mode with `"Request CSS Access"` button.
  - **Multi-org Queue scoping:** Default Queue = `"My Organizations"` (per-org filter chips) + optional `"All Wing (Read-Only)"` tab; action buttons on other orgs' packages are `aria-disabled="true"` with anchored popover naming the owning Org CSS.
- [ ] **W6.3 — Tutorial Order, 75–80% Roster Screen, Targeted Outlook COM GAL Lookup & Monthly Validation (DEC 8 & 14):**
  - Reorder first-run flow (`app/archon.html:1244`):
    1. Section-by-section tutorial walking EVERY screen and explaining every field.
    2. Step 1 setup: Pick organizations you handle (USAF Org Catalog + Custom).
    3. Step 2 setup: Appoint Backup Wing Admins (if bootstrap) & peer Org CSS (generates Outlook onboarding draft).
    4. Step 3 setup: **Build Your Roster** (enlarged to **`width: 78vw; max-width: 1440px; min-height: 75vh;`** with `max-height: 55vh` table scroll so text is never clipped) with targeted per-query **Outlook COM GAL Resolve** button (`POST /api/gal/resolve` → `Outlook.Application` → `Session.CreateRecipient($q).Resolve()` → `GetExchangeUser()` via `Invoke-AnaxRunspace`, zero bulk enumeration, instant manual fallback).
    5. Step 4 setup (Primary Wing Admin only; skipped automatically for later CSS when `FlowsInstalled = true`): Export & Import Master Solution (`Archon{WingPrefix}Master`, Publisher `Rhope-Ops`) + 1-step **Co-Owner sharing card** with 1-click Copy buttons for both Backup Admins' emails.
  - **Monthly Roster Validation:** Add scheduled monthly Power Automate reminder to each Org's CSS (CC Wing Admins only at >45 days overdue) + in-app USAF Yellow `"Validation Due"` banner at >30 days (1-click `"Confirm Roster Current"` or `"Edit Roster"`) + `"Stale Roster"` badge at >45 days (never hard-blocks urgent packages).
- [ ] **W6.4 — Templates, Fields 1–5 Save/Load Override, Name-First Display & UI/QoL Standard (DEC 8, 20, 22, 24):**
  - Restore `"Promotion Requests"`; split `"Security/Clearance/Visit Requests"` (no `/`) into `"Security & Visit Requests"` and `"Clearance Actions"` across all 4 synced locations (`app/archon.html`, `Archon.Desk.ps1`, `ARC-Request-Types.json`, `ARC-Taskers.json`).
  - Pre-fill Fields 1–5 (`Purpose`, `Background`, `Discussion`, `Views of Others`, `Recommendation`) with template text on `onCategoryChange()`; add **Save Template Override / Load Saved Template / Reset to Default** (`%LOCALAPPDATA%\Archon\templates.json`) with **confirmation prompt before overwriting an existing save**.
  - Person assignment display everywhere: **Name first, Role second** (`${r.rank} ${nm} (${r.officeSymbol}) — ${r.position}`).
  - Fix `#btnEndSession` (`app/archon.html:66-68, 135-137`): move into flex top header bar (identical aligned `40×40px` red `✕` as all modals).
  - Apply USAF 1.3.0 tokens, de-duplicated header, `Button Style: Default | Icons`, uniform widths, `aria-disabled` anchored popovers, `Esc` close, standalone WebBridge banner (DEC 20), shared `wingPrefix` + NIPR PA URL (with STE instructions).
  - Archive any legacy WinForms UI code to `archive/winforms/`.
  - Wire `Test-AnaxUninstallLocks` + full E2E fresh-install + SharePoint lists + live Flow export/import + E2E lifecycle round bundle.
  - Sync to `kit-v1.0.0` + `engine-v70`, `VERSION = 0.9.0`, `T4` LICENSE. Rebuild pastes, verify `nipr_guard.py` (0 findings) & `scripts/check.sh` → `CHECK PASS`, open Wave 6 PR + fresh review.

---

## Wave 7: Fleet Sync (`nomos`, `poros`, `chrysos`) & End-to-End Device Ops Rounds

- [ ] **W7.1 — Sync `nomos`, `poros`, `chrysos`** to `kit-v1.0.0`, `VERSION = 0.9.0`, `T4` LICENSE (1 PR per repo or combined fleet sync).
- [ ] **W7.2 — Administrator Ruleset Action:** Turn off admin bypass on `main` ruleset in `ion`, `archon`, `schima` once `T7` CI fallback is live.
- [ ] **W7.3 — Combined End-to-End Device Ops Rounds (in order):**
  1. **Ion (`0.9.0`):** Paste `paste/ion.txt` → verify **zero Defender/AMSI block** → fresh install + audit site + flow import (`Ion{WingPrefix}`, `Rhope-Ops`) + auto-open `app/ion.html` → PASS.
  2. **Kanon (`0.9.2`):** Clean Two-Lock uninstall of `0.9.1` → fresh install (14 lists + `Kanon` library) → T24 build & import 5 flows (`Kanon{WingPrefix}`, `Rhope-Ops`, verify **zero connections picker timeout**; `--legacy-conn-refs` backup ready) → **F04 live smoke test** → auto-open `app/kanon.html` → PASS.
  3. **Schima (`0.9.0`):** Fresh install → auto-open `app/schima.html` → live SharePoint site check (verify **zero "Offline mode"**) → Template 01 on `SCH Flow Registry` → import Solution `.zip` (`Schima{WingPrefix}`, `Rhope-Ops`, verify **zero `GetTable` 404**) + trigger 1 test item → PASS.
  4. **Archon (`0.9.0`):** Fresh install → T04 E2E Lifecycle (verify **zero `h=061b9976`**) → auto-open `app/archon.html` → section-by-section tutorial → 3-Admin bootstrap + USAF Org Catalog + 75–80% Roster + GAL Resolve → Templates (`Promotion Requests`, split `Security`/`Clearance`, Fields 1–5 override) → Master Solution import (`Archon{WingPrefix}`, `Rhope-Ops`) + Co-Owner copy card → PASS.

---

## Verification Gate (Every PR)
- `timeout 540 bash scripts/check.sh` (or `CHECK_SHARD=1/2` then `2/2`) → `CHECK PASS`
- `python3 <kit>/scripts/nipr_guard.py` (zero `engine/`/`paste/` exemptions) → `NIPR GUARD PASS`
- `scripts/check.sh --content` → `CONTENT CHECK PASS`
- Fresh independent review: `0 MAJOR` findings.
