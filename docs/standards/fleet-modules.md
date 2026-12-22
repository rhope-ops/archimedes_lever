# Fleet-first reuse and shared modules standard

Synced from `rhope-ops/archimedes_lever` (`COPY_FILES`). Every DoD365 repository checks this catalog before authoring new scripts, UI chrome, packaging logic, or PowerShell runtime helpers (`AGENTS.md` Default 2).

## Three-step workflow

1. **Lookup:** Check the shared catalog below before building any UI shell, modal, theme switcher, offline ZIP writer, HTTP loopback server, SharePoint connector, PII masker, config store, paste bundler, Teams card, or Power Automate package builder.
2. **Upstream-vs-specialize:**
   - **Shared behavior** belongs upstream in `rhope-ops/archimedes_lever` (kit templates and gates), `rhope-ops/anax` (PowerShell runtime engine), or `rhope-ops/schima` (Power Automate Flow schema packager). Update it once upstream and sync downstream locks.
   - **App behavior** lives in thin domain modules (`app/src/<slug>.manifest.json` + `<slug>.css` + `<slug>.body.html` + `<slug>.js`, `scripts/gov/<App>-WebBridge.ps1`, `scripts/<App>-FlowSpec.ps1`) that wrap upstream defaults without forking them.
3. **Verify:** Run `python3 scripts/check_fleet_reuse.py`, `python3 scripts/anax_stub.py html --check`, `python3 scripts/anax_stub.py ui`, and `bash scripts/check.sh`.

## Shared module catalog

The Anax rows (app shell, UI standards and UI checks, ZIP store, HTML assembler, WebBridge, shared config, PnP, Flow ZIP and updater, prerequisite check, uninstall) live in Anax: `<anax>/docs/standards/anax-modules.md` (kit v2.2.0 with engine-v88). The rows below are the kit and Schima modules.

| Area | Canonical owner & path | Downstream interface | What apps must not duplicate |
|---|---|---|---|
| Reuse enforcer | `archimedes_lever` `scripts/check_fleet_reuse.py` | Synced `COPY_FILES` (`FR-1`..`FR-6`) | Local exemptions or duplicated gates |
| Teams welcome card | `archimedes_lever` `scripts/build_teams_card.py` + `docs/templates/TEAMS_CARD.md` (the source); apps run the copies their Anax lock pins (engine-v88 or later) | `docs/TEAMS_CARD.md` checked by `--check` (`scripts/check.sh` "teams card") | Hand-maintained Teams welcome posts |
| Anax paste bootstrapper | `archimedes_lever` `scripts/anax_stub.py` | `paste_bundles.json` + `anax.lock.json` | Local `scripts/build_paste_bundles.py` forks |
| Schima Flow stub | `archimedes_lever` `scripts/schima_stub.py` | `schima.lock.json` + domain `*-FlowSpec.ps1` | Local `scripts/build_flow_package.py` or Logic Apps JSON envelopes |
| PS 5.1 analyzer & CI | `archimedes_lever` `PSScriptAnalyzerSettings.psd1`, `.github/workflows/reusable-ps51.yml` | Thin `.github/workflows/ps51.yml` caller + `tests/webbridge_smoke.ps1` | Custom inline analyzer settings or duplicate PS workflows |
| WebBridge smoke test | `archimedes_lever` `.github/workflows/reusable-ps51.yml` runs `tests/webbridge_smoke.ps1` (Anax runs its own contract test) against `Start-AnaxWebBridge` (`engine/lib/Anax-WebBridge.ps1`) | Thin `tests/webbridge_smoke.ps1` caller | Per-app loopback test harnesses |
| App colour tokens | `anax` `docs/brand/usaf.json` + `usaf.css` (engine lock); Fulcrum (`docs/brand/fulcrum.*`) is kit-only, for the kit site and social cards (retired from apps and Anax, 2026-12-17) | `scripts/anax.lock.json` | Local palettes or any `fulcrum.*` token in app code |
| Canonical Flow packager | `schima` `schima/packager.py`, `Studio.ps1` | `python3 scripts/schima_stub.py build` | Hand-built `$schema` Logic Apps workflow envelopes |

## Function index

`anax` `docs/standards/fleet-api.json` (engine lock; an app reads it from `.anax-cache/<commit>/docs/standards/fleet-api.json` via `scripts/anax.lock.json`) lists every public function in `anax` `engine/lib/*.ps1` with its purpose, the app-local names it replaces, and its status (`shipped` or `planned`). The kit keeps its own copy for kit checks; it is not synced to apps.

## Enforced checks (`FR-1`..`FR-6`)

- **FR-1 (`app-shell` manifest required):** Every built `app/*.html` and `engine/admin/*.html` must have a matching `*/src/<slug>.manifest.json`, and app domain JS (`app/src/**/*.js`) must not duplicate `CRC-32` ZIP writers (`zip-store.js` handles ZIP generation).
- **FR-2 (No forked Anax runtime):** Downstream PowerShell files (excluding `engine/` in `anax`, `schima/` in `schima`, and `tests/`) must not directly instantiate `HttpListener`, fork `ZipFile`/`ZipArchive` flow packagers, or define private `Mask-Pii`/`Redact-Pii` functions. One exception: a line `fleet-zip-read: <SHA-256> <path>` in `.check` permits one exact file that only reads a flow zip. The check then gives the warning `FR-2-READ`. If the text of the file changes, the check fails. A change of line ends has no effect. The check does not know if the script also makes a .zip file. A person must read the script first. The Administrator must approve each line and each new SHA-256.
- **FR-3 (No local bundler forks):** Downstream apps must not keep `build_paste_bundles.py` or `build_flow_package.py`; use `scripts/anax_stub.py` and `scripts/schima_stub.py`.
- **FR-4 (Thin stubs only):** Synced `scripts/anax_stub.py` and `scripts/schima_stub.py` stay thin wrappers without hardcoded Logic Apps Flow schema JSON envelopes inside app Python scripts.
- **FR-5 (Catalog integrity):** `docs/standards/fleet-modules.md` must exist in synced repos, and the upstream kit must contain every cataloged template and check tool.
- **FR-6 (Use the Anax function):** An app `.ps1` under `scripts/gov` or `src` must not define a function whose name matches a `replaces` pattern of a `shipped` entry in `docs/standards/fleet-api.json`; call the Anax function instead. An app with `scripts/anax.lock.json` reads the locked copy (`.anax-cache/<commit>/`, SHA-256 from the lock; `ANAX_DIR` when set). FR-6 fails when the lock does not list the file (relock to engine-v88 or later), when the cached copy is missing (`python3 scripts/anax_warm.py --app-root .`), or when its SHA-256 or JSON is wrong (or it lists no functions). An app with no `scripts/anax.lock.json` has no Anax list: FR-6 does not check it.
