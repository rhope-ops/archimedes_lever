# Schima Studio — Screen-by-Screen Plan (Shell v2.1)

Date: 2026-12-04  
Branch: `test/shell-v2-1-ui-plans`  
Source audited: `schima/app/schima.html`, `schima/tests/test_wave1c_studio_ui.py`, `schima/tests/test_schima_palette.py`

## Architecture & Persistence Model (100% Preserved)
- **Pure offline single-file HTML studio:** Runs directly in Edge on NIPR with zero local server required (`connect-src 'none'`). Uses native `<input type="file">` for importing Site Schema JSON, Hub Bundles, and `.schima.json` recipes, and browser downloads for exporting Legacy `.zip` and Solution `.zip` Power Automate packages.
- **No `/api/browse-folder` needed:** Browser file chooser + download folder already cover 100% of Schima's file operations without a PowerShell bridge.
- **Top-right `X` (End Session):** Confirms all work is saved in `localStorage`, shows the clean *"Work Saved Locally — You may close this tab."* card (with `3 px` USAF Gold `#FFCD00` top accent), and attempts `window.close()`.

## Rail Structure (2 Primary Items + 4-Icon Footer + Top-Right `X`)
1. **Build a Flow** (`view-build`) — no badge.
2. **My Flows** (`view-dash`) — pill badge = saved flow count (muted when `0`).
- Footer icons: Refresh (`renderAll()`), Theme (Light default, Dark toggle), Help/Tutorial (`helpModal`, `tutorialModal`), Settings (`view-set`).
- Top-right `X`: Clean local-save confirmation overlay.

---

## Screen 1: Build a Flow (`view-build`)
- **User goal:** Build, validate, simulate, and export a standard-connector NIPR Power Automate flow in 3 plain-English steps (or switch to Advanced Block Builder).
- **Page Header:** Title `Build a Flow`, subtitle `Create standard-connector NIPR flows with plain-English blocks.` Right: Primary CTA `Export Flow Package` + Secondary `Dry-Run Test` (`simModal`, `760 px`) + Secondary `Mode: Guided / Blocks`.
- **Primary Workspace:**
  - **3-Step Wizard Bar:** Step 1 `Pick a Job` (built-in templates + blank) -> Step 2 `Fill in the Blanks` (2-column layout: left = plain-English preview + token editors; right = sticky `280 px` Dynamic Values tray) -> Step 3 `Review & Export` (guardrail check + Legacy `.zip` / Solution `.zip` download + binder card).
  - **Status chips unified:** All validation/guardrail badges use Shell v2.1 `4 px` semantic chips (`.chip-ok` Valid, `.chip-warn` Review, `.chip-err` Blocked, `.chip-gold` Action Needed) instead of `999 px` pills.
  - **Modals:** Simulation (`simModal`, `760 px`), Technical Details (`detailsModal`, `760 px`), Printable Binder (`binderModal`, `760 px`).

## Screen 2: My Flows (`view-dash`)
- **User goal:** Manage saved flows, track review cadence, bulk-export, or share sanitized `.schima.json` recipes.
- **Page Header:** Title `My Flows`, subtitle `Saved flows, review dates, and sanitized recipe sharing.` Right: Primary CTA `New Flow` (switches to `view-build`) + Secondary `Import Recipe` (`importRecipeFile`).
- **KPI Strip (4 uniform Shell v2.1 cards):** Saved Flows · Ready to Export · Needs Review (`.chip-gold` when `> 0`) · Standard Connectors Only.
- **Primary Workspace:**
  - Toolbar: `searchFlows` (`260 px`, `36 px` height) + Status filter + Mass-action bar when rows selected.
  - Flows Table (`32 px` / `40 px`): Flow Name · Owner Role · Review Due · Status chip (`4 px` rect) · Actions (`.btn-sm` `Edit`, `Export`, `.btn-danger` `Delete`).
  - **Empty State:** Standard dashed box with `No saved flows yet` + `Build a Flow` CTA.

## Screen 3: Settings (`view-set`)
- **User goal:** Switch between Local and Hub mode, import SharePoint site schemas (`loadSiteSchemaFile`) or Hub bundles (`importHubBundleFile`), and set default owner/backup roles and review cadence.
- **Page Header:** Title `Settings`, subtitle `Local vs. Hub mode, site schema import, and default flow metadata.` Right: Primary CTA `Save Defaults`.
- **Primary Workspace:**
  - **Mode & Schema Card:** Local / Hub toggle + Site Schema JSON import (`loadSiteSchemaFile`) + Hub Bundle import (`importHubBundleFile`).
  - **Defaults Card:** `ownerRole`, `backupRole`, `reviewMonths`, `sanitizeShare` toggle (strips site URLs, list IDs, Teams IDs, recipients, paths before sharing).
