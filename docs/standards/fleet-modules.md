# Fleet-first reuse and shared modules standard

Synced from `rhope-ops/archimedes_lever` (`COPY_FILES`). Every DoD365 repository checks this catalog before authoring new scripts, UI chrome, packaging logic, or PowerShell runtime helpers (`AGENTS.md` Default 2).

## Three-step workflow

1. **Lookup:** Check the shared catalog below before building any UI shell, modal, theme switcher, offline ZIP writer, HTTP loopback server, SharePoint connector, PII masker, config store, paste bundler, Teams card, or Power Automate package builder.
2. **Upstream-vs-specialize:**
   - **Shared behavior** belongs upstream in `rhope-ops/archimedes_lever` (kit templates and gates), `rhope-ops/anax` (PowerShell runtime engine), or `rhope-ops/schima` (Power Automate Flow schema packager). Update it once upstream and sync downstream locks.
   - **App behavior** lives in thin domain modules (`app/src/<slug>.manifest.json` + `<slug>.css` + `<slug>.body.html` + `<slug>.js`, `scripts/gov/<App>-WebBridge.ps1`, `scripts/<App>-FlowSpec.ps1`) that wrap upstream defaults without forking them.
3. **Verify:** Run `python3 scripts/check_fleet_reuse.py`, `python3 scripts/anax_stub.py html --check`, `python3 scripts/anax_stub.py ui`, and `bash scripts/check.sh`.

## Shared module catalog

| Area | Canonical owner & path | Downstream interface | What apps must not duplicate |
|---|---|---|---|
| Desktop WebUI chrome & CSS | `anax` `docs/templates/app-shell/{palette.css,shell-option-c.css,shell-chrome.html,shell-runtime.js}` (engine lock) | `app/src/<slug>.manifest.json` + `<slug>.{css,body.html,js}` | Top band, rail, close `X`, Sun/Moon toggle, tutorial modal, Tab trap, the layout system classes (page head, fields, row actions, chips, stats, split panel, folding sections, undo bar; Anax `app-ui-standard.md` section 10) |
| App UI & layout standards | `anax` `docs/standards/{app-ui-standard.md,app-layout-rules.md}` (engine lock) | Locked into `.anax-cache/<commit>/docs/standards/` via `anax.lock.json` | App-local UI rule forks or outdated kit copies |
| Offline ZIP store (JS) | `anax` `docs/templates/app-shell/zip-store.js` (engine lock) | Included automatically when manifest sets `includeZip: true` | Custom `CRC-32` tables or raw `PK\x03\x04` local header builders |
| Offline HTML assembler | `anax` `engine/app_html.py` (engine lock) | `python3 scripts/anax_stub.py html --check` | Hand-edited `app/*.html` or `engine/admin/*.html` |
| Static UI & round gate | `anax` `tools/check_app_ui.py` (engine lock) | `python3 scripts/anax_stub.py ui` (`UI-1`..`UI-29`) | Custom regex HTML/link validators |
| Browser matrix & stress gate | `anax` `tools/check_app_playwright.py` (+ `_probe.js`, engine lock) | `python3 scripts/anax_stub.py ui` (`1440/720px` Light/Dark + air-gap + long text) | Per-repo Playwright harnesses |
| Screen layout gate | `anax` `tools/check_app_layout.py` (+ `_probe.js`, engine lock) | `python3 scripts/anax_stub.py ui` (every view at `1440/720px` light, dark, forced colors; `layout-snapshot.json`) | Per-repo layout measurement scripts |
| Reuse enforcer | `archimedes_lever` `scripts/check_fleet_reuse.py` | Synced `COPY_FILES` (`FR-1`..`FR-6`) | Local exemptions or duplicated gates |
| Teams welcome card | `archimedes_lever` `scripts/build_teams_card.py` + `docs/templates/TEAMS_CARD.md` | `docs/TEAMS_CARD.md` checked by `--check` | Hand-maintained Teams welcome posts |
| Anax paste bootstrapper | `archimedes_lever` `scripts/anax_stub.py` | `paste_bundles.json` + `anax.lock.json` | Local `scripts/build_paste_bundles.py` forks |
| Schima Flow stub | `archimedes_lever` `scripts/schima_stub.py` | `schima.lock.json` + domain `*-FlowSpec.ps1` | Local `scripts/build_flow_package.py` or Logic Apps JSON envelopes |
| PS 5.1 analyzer & CI | `archimedes_lever` `PSScriptAnalyzerSettings.psd1`, `.github/workflows/reusable-ps51.yml` | Thin `.github/workflows/ps51.yml` caller + `tests/webbridge_smoke.ps1` | Custom inline analyzer settings or duplicate PS workflows |
| WebBridge loopback HTTP | `anax` `engine/lib/Anax-WebBridge.ps1` (`Start-AnaxWebBridge`) | App `scripts/gov/<App>-WebBridge.ps1` route handlers only | Raw `System.Net.HttpListener`, custom token headers, custom Edge launch |
| Shared atomic config & lock | `anax` `engine/ps/19-shared-config.ps1` | `Get-AnaxConfig`, `Set-AnaxConfig`, `Test-AnaxUninstallLock` | Per-app JSON config recovery or custom lock-check parsing |
| DoD365 PnP auth & masker | `anax` `engine/lib/Anax-PnP.ps1` | `Connect-AnaxSite`, shared PII redactor helpers | Local `Mask-Pii` / `Redact-Pii` regex forks |
| Flow ZIP & Teams updater | `anax` `engine/lib/Anax-FlowZip.ps1`, `engine/ps/20-updates.ps1` | `Import-AnaxFlowZip`, `tools/Publish-AnaxUpdate.ps1 -ManifestPath` | Local `[ZipArchive]` / `[ZipFile]` writers in app PS scripts |
| PnP prerequisite check | `anax` `Invoke-AnaxPrereqCheck` in `engine/lib/Anax-PnP.ps1` (still `planned` in the kit `fleet-api.json`) | Call the Anax function; list in `archimedes_lever` `docs/standards/fleet-api.json` | App-local `*-PrereqCheck` functions |
| App uninstall | `anax` `Invoke-AnaxAppUninstall` in `engine/lib/Anax-AppUninstall.ps1` (still `planned` in the kit `fleet-api.json`) | Call the Anax function; list in `archimedes_lever` `docs/standards/fleet-api.json` | App-local `*-Uninstall` functions |
| WebBridge smoke test | `archimedes_lever` `.github/workflows/reusable-ps51.yml` runs `tests/webbridge_smoke.ps1` (Anax runs its own contract test) against `Start-AnaxWebBridge`; no Anax function yet | Thin `tests/webbridge_smoke.ps1` caller | Per-app loopback test harnesses |
| Canonical Flow packager | `schima` `schima/packager.py`, `Studio.ps1` | `python3 scripts/schima_stub.py build` | Hand-built `$schema` Logic Apps workflow envelopes |

## Function index

`anax` `docs/standards/fleet-api.json` (engine lock; an app reads it from `.anax-cache/<commit>/docs/standards/fleet-api.json` via `scripts/anax.lock.json`) lists every public function in `anax` `engine/lib/*.ps1` with its purpose, the app-local names it replaces, and its status (`shipped` or `planned`). The kit keeps its own copy for kit checks; it is not synced to apps.

## Enforced checks (`FR-1`..`FR-6`)

- **FR-1 (`app-shell` manifest required):** Every built `app/*.html` and `engine/admin/*.html` must have a matching `*/src/<slug>.manifest.json`, and app domain JS (`app/src/**/*.js`) must not duplicate `CRC-32` ZIP writers (`zip-store.js` handles ZIP generation).
- **FR-2 (No forked Anax runtime):** Downstream PowerShell files (excluding `engine/` in `anax`, `schima/` in `schima`, and `tests/`) must not directly instantiate `HttpListener`, fork `ZipFile`/`ZipArchive` flow packagers, or define private `Mask-Pii`/`Redact-Pii` functions.
- **FR-3 (No local bundler forks):** Downstream apps must not keep `build_paste_bundles.py` or `build_flow_package.py`; use `scripts/anax_stub.py` and `scripts/schima_stub.py`.
- **FR-4 (Thin stubs only):** Synced `scripts/anax_stub.py` and `scripts/schima_stub.py` stay thin wrappers without hardcoded Logic Apps Flow schema JSON envelopes inside app Python scripts.
- **FR-5 (Catalog integrity):** `docs/standards/fleet-modules.md` must exist in synced repos, and the upstream kit must contain every cataloged template and check tool.
- **FR-6 (Use the Anax function):** An app `.ps1` under `scripts/gov` or `src` must not define a function whose name matches a `replaces` pattern of a `shipped` entry in `docs/standards/fleet-api.json`; call the Anax function instead. An app with `scripts/anax.lock.json` reads the locked copy (`.anax-cache/<commit>/`, SHA-256 from the lock; `ANAX_DIR` when set). FR-6 fails when the lock does not list the file (relock to engine-v88 or later), when the cached copy is missing (`python3 scripts/anax_warm.py --app-root .`), or when its SHA-256 or JSON is wrong (or it lists no functions). An app with no `scripts/anax.lock.json` has no Anax list: FR-6 does not check it.
