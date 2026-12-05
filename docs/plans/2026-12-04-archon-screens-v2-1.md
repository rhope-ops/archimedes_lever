# Archon Desk — Screen-by-Screen Plan (Shell v2.1)

Date: 2026-12-04  
Branch: `test/shell-v2-1-ui-plans`  
Source audited: `archon/app/archon.html`, `archon/scripts/gov/Archon.WebBridge.ps1`

## Backend Route Inventory (100% Preserved)
- `GET /api/state` · `POST /api/refresh` · `POST /api/create` · `POST /api/claim` · `POST /api/advance` · `POST /api/return` · `POST /api/closeout` · `POST /api/word` · `POST /api/mail` · `POST /api/ping` · `POST /api/done`
- **New Shell v2.1 route:** `POST /api/browse-folder` (STA `FolderBrowserDialog` for local cover-sheet / closeout archive folder selection).

## Rail Structure (4 Primary Items + 4-Icon Footer + Top-Right `X`)
1. **eSSS Queue** (`view-queue`) — pill badge shows count of active open packages (`muted` when `0`).
2. **Routing Steps** (`view-routing`) — no badge.
3. **Cover Sheet & Mail** (`view-paperwork`) — no badge.
4. **Automated Flows** (`view-flows`) — no badge.
- Footer icons: Sync (`/api/refresh`), Theme, Help/Tutorial (`helpModal`, `tutorialModal`), Settings (`view-settings`).
- Top-right `X`: `POST /api/done` (instant PnP disconnect + clean exit).

---

## Screen 1: eSSS Queue (`view-queue`)
- **User goal:** Find, filter, claim, and open active staff packages (80% daily workflow).
- **Page Header:** Title `eSSS Queue`, subtitle `Active staff packages awaiting action or tracking.` Right: Primary CTA `New Package` (opens `560 px` Create Package modal -> `/api/create`) + Secondary `Refresh` (`/api/refresh`).
- **KPI Strip (4 uniform cards):** Open Packages · Your Turn (highlighted with `.chip-gold` count note) · Overdue (`--red`) · Closed This Month.
- **Primary Workspace:**
  - Toolbar row: `txtFilter` search (`260 px`, `36 px` height) + Status filter select (`All`, `Your Turn`, `In Routing`, `Returned`, `Closed`).
  - Queue Table (`32 px` header / `40 px` rows): Package ID · Title · Current Office · Status (`.chip-gold` for Your Turn, `.chip-ok` On Track, `.chip-warn` Returned, `.chip-err` Overdue) · Days Open (right-aligned) · Actions (`.btn-sm` `Claim` -> `/api/claim`, `Open` -> switches to `view-routing`).
  - **Empty State:** Standard dashed box with `No packages match this filter` + `New Package` CTA.
- **Modals:** Create Package (`560 px`: `txtNewTitle`, `txtNewRoute`, `chkPasAck` -> `/api/create`).

## Screen 2: Routing Steps (`view-routing`)
- **User goal:** Inspect the selected package's routing chain and advance, return, or close it out.
- **Page Header:** Title `<Package ID> — Routing Steps`, subtitle `Step-by-step coordination chain and action controls.` Right: Primary CTA `Advance Step` (`/api/advance`), Secondary `Return` (opens `440 px` Return Reason modal with `txtRetReason` -> `/api/return`), Secondary `Close Out` (opens `440 px` Confirm modal -> `/api/closeout`).
- **Primary Workspace:**
  - Selected Package Summary card (`16 px` pad) with current status chip and owner.
  - Routing Chain Table (`32 px` / `40 px`): Step # · Office · Action Required · Status chip · Timestamp.
  - **Empty State:** When no package is selected, standard empty state directing user back to `eSSS Queue`.

## Screen 3: Cover Sheet & Mail (`view-paperwork`)
- **User goal:** Generate the formatted Word eSSS cover sheet and create an Outlook coordination draft without sending automatically.
- **Page Header:** Title `Cover Sheet & Mail`, subtitle `Build Word cover sheets and Outlook drafts for the active package.` Right: Primary CTA `Generate Word Cover Sheet` (`/api/word`) + Secondary `Open Outlook Draft` (`/api/mail`).
- **Primary Workspace:**
  - 2-column grid (`16 px` gap):
    - Left card: **Word Cover Sheet** — output folder input (`36 px`) + **`Browse Folder...`** (`/api/browse-folder`) + summary preview of fields written via `Word.Application`.
    - Right card: **Outlook Coordination Draft** — recipient/subject preview + draft-only guarantee badge (`Never auto-sent`).
- **Error State:** Clear inline alert banner (`--red` left border) if Word/Outlook COM is unavailable, with copyable plain-text fallback.

## Screen 4: Automated Flows (`view-flows`)
- **User goal:** Inspect and launch Archon's companion Power Automate flow definitions and status.
- **Page Header:** Title `Automated Flows`, subtitle `Standard-connector notification and reminder flows for Archon.` Right: Secondary `Export Flow Package`.
- **Primary Workspace:** Flow status table (`32 px` / `40 px`): Flow Name · Trigger · Connector Scope · Status chip (`.chip-ok` Ready / `.chip` Optional) · Action button.

## Screen 5: Settings (`view-settings`)
- **User goal:** Configure SharePoint site URL, default local export folder, and UI diagnostics.
- **Page Header:** Title `Settings`, subtitle `SharePoint connection, local export folder, and bridge status.` Right: Primary CTA `Save Settings`.
- **Primary Workspace:**
  - Connection card: SharePoint Site URL input + connection chip (`.chip-ok` Live / `.chip` Local Demo).
  - Local Storage card: Default Export Folder input + **`Browse Folder...`** (`/api/browse-folder`).
  - Diagnostics card: Bridge port, PS 5.1 version, `-WinForms` fallback note.
