# Ion App — Screen-by-Screen Plan (Shell v2.1)

Date: 2026-12-04  
Branch: `test/shell-v2-1-ui-plans`  
Source audited: `ion/app/ion.html`, `ion/src/app/Ion-WebBridge.ps1`, `ion/src/app/Ion-WebBridge-Routes.ps1`

## Backend Route Inventory (100% Preserved)
- `GET /api/state` · `POST /api/refresh` · `POST /api/scan` · `POST /api/scan/status` · `POST /api/scan/pause` · `POST /api/scan/cancel` · `POST /api/site/add` · `POST /api/site/remove` · `POST /api/finding/add` · `POST /api/remediate` · `POST /api/breach/add` · `POST /api/breach/select` · `POST /api/breach/anchor` · `POST /api/breach/close` · `POST /api/breach/tool` · `POST /api/complaint/add` · `POST /api/training/add` · `POST /api/settings` · `POST /api/ping` · `POST /api/done`
- **New Shell v2.1 route:** `POST /api/browse-folder` (STA `FolderBrowserDialog` for `txtScanTarget` local folder selection and `txtOutputRoot` non-OneDrive CUI results folder).

## Rail Structure (6 Primary Items + 4-Icon Footer + Top-Right `X`)
1. **Today** (`view-today`) — no badge.
2. **Scan & Sites** (`view-scan`) — no badge.
3. **Findings** (`view-findings`) — pill badge = open findings count (muted when `0`).
4. **Breach & 33-332** (`view-breach`) — pill badge = active breach count (muted when `0`).
5. **Complaints** (`view-complaints`) — no badge.
6. **Training** (`view-training`) — no badge.
- Footer icons: Sync (`/api/refresh`), Theme, Help/Tutorial, Settings (`view-settings`).
- Top-right `X`: `POST /api/done` (cancels any active scan cleanly, disconnects PnP, saves state, exits).

---

## Screen 1: Today (`view-today`)
- **User goal:** Immediate daily privacy posture overview and 1-click jump to urgent work.
- **Page Header:** Title `Today`, subtitle `Unit privacy posture, open findings, and active 33-332 clocks.` Right: Primary CTA `Start Scan` (jumps to `view-scan`) + Secondary `Log Breach` (jumps to `view-breach`).
- **KPI Strip (4 uniform cards):** Open Findings · Active Breaches (`.chip-gold` when `> 0`) · Sites Registered · Last Scan Age.
- **Primary Workspace:** 2-column grid (`16 px` gap): Left = Action Queue card (overdue clocks + uncontained findings); Right = Recent `.xlsx` Scan Reports card (`OutputRoot` list, non-OneDrive badge).

## Screen 2: Scan & Sites (`view-scan`)
- **User goal:** Select a SharePoint site or local/mapped folder and run, pause, resume, or cancel an STA PII scan.
- **Page Header:** Title `Scan & Sites`, subtitle `Run PII scans on selected SharePoint sites or local folders.` Right: Primary CTA `Start Scan` (`/api/scan`) + Secondary `Pause / Resume` (`/api/scan/pause`) + Destructive `Cancel` (`/api/scan/cancel`).
- **Primary Workspace:**
  - **Target & Progress card:** `txtScanTarget` (`36 px`) + **`Browse Folder...`** (`/api/browse-folder`) + unchecked local/mapped drive quick-pick pills (zero auto-read until checked and started) + live progress bar (`--info` on `--track` with `1 px solid --edge`) polling `/api/scan/status`.
  - **Site Register card:** Inline add row (`txtSiteLabel`, `txtSiteUrlReg`, `Add Site` -> `/api/site/add`) + Site Register table (`32 px` / `40 px`) with `.btn-sm` `Select` and `.btn-sm.btn-danger` `Remove` (`/api/site/remove`).
  - **Empty State:** Standard empty state when no sites are registered yet.

## Screen 3: Findings (`view-findings`)
- **User goal:** Triage and advance PII findings through `Open -> Contained -> Remediated -> Verified`.
- **Page Header:** Title `Findings`, subtitle `Track PII discoveries through containment and verified removal.` Right: Primary CTA `Log Finding` (toggles/opens `560 px` manual finding form -> `/api/finding/add`).
- **Primary Workspace:**
  - Filter row: `txtFindFilter` search + Status filter (`All`, `Open`, `Contained`, `Remediated`, `Verified`).
  - Findings Table (`32 px` / `40 px`): Location · Category · Severity chip (`.chip-err` High, `.chip-warn` Medium, `.chip-info` Low) · Workflow Status chip · Next Action button (`/api/remediate`).

## Screen 4: Breach & 33-332 (`view-breach`)
- **User goal:** Manage active privacy breaches against statutory 1-hour / 24-hour / 48-hour / 10-day clocks and generate DAFMAN 33-332 artifacts.
- **Page Header:** Title `Breach & 33-332`, subtitle `Statutory breach clocks, zero-PII drafts, DPIMS copy, and SAV/UEI packages.` Right: Primary CTA `Open Breach` (`/api/breach/add`) + Secondary `Close Breach` (opens `440 px` Confirm modal -> `/api/breach/close`).
- **Primary Workspace:**
  - Active Breach Selector bar (`/api/breach/select`) + **Statutory Clocks KPI strip** (1-hr US-CERT, 24-hr Command, 48-hr DPIMS, 10-day Notification — `.chip-gold` when due soon, `.chip-err` when overdue).
  - 2-column grid: Left = Clock Anchors form (`/api/breach/anchor` + `chkBreachAng`); Right = Workbench Tools card (`Zero-PII Draft`, `DPIMS Copy Text`, `Risk Assessment`, `Export SAV/UEI Package` -> `/api/breach/tool`).

## Screen 5: Complaints (`view-complaints`)
- **User goal:** Log aggregate privacy complaints across 4 statutory buckets and generate the annual privacy report summary.
- **Page Header:** Title `Complaints`, subtitle `Aggregate complaint log and annual privacy report totals.` Right: Primary CTA `Log Complaint` (`/api/complaint/add`).
- **Primary Workspace:** 4-bucket KPI strip + Add Complaint form (`txtComplaintSum` + bucket select) + Complaints table (`32 px` / `40 px`).

## Screen 6: Training (`view-training`)
- **User goal:** Track aggregate unit privacy training completion rates (zero individual PII).
- **Page Header:** Title `Training`, subtitle `Aggregate unit completion counts (no individual names).` Right: Primary CTA `Save Unit Row` (`/api/training/add`).
- **Primary Workspace:** Unit summary form (`txtTrainUnit`, `txtTrainTotal`, `txtTrainComp`) + Unit Compliance table (`32 px` / `40 px`) with `.chip-ok` (`>= 90%`) / `.chip-warn` (`< 90%`).

## Screen 7: Settings (`view-settings`)
- **User goal:** Configure non-OneDrive `OutputRoot`, default site, cadence, scan speed, SORN authorized folders, scan toggles, and enabled detection packs.
- **Page Header:** Title `Settings`, subtitle `Local CUI output path, scan behavior, and detection packs.` Right: Primary CTA `Save Settings` (`/api/settings`).
- **Primary Workspace:**
  - **CUI Output Path card:** `txtOutputRoot` (`36 px`) + **`Browse Folder...`** (`/api/browse-folder`, rejects OneDrive/SharePoint sync roots with clear error message).
  - **Unit & Scan Options card:** `txtUnitLabel`, `txtDefSiteUrl`, `txtCadenceDays`, Scan Speed select, SORN Authorized Folders textarea, boolean toggles (`chkCheckPerms`, hidden/lists, view counts, skip OCR, ANG mode).
  - **Detection Packs card:** Checkbox grid of `EnabledPacks`.
