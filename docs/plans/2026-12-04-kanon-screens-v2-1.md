# Kanon App — Screen-by-Screen Plan (Shell v2.1)

Date: 2026-12-04  
Branch: `test/shell-v2-1-ui-plans`  
Source audited: `kanon/app/kanon.html`, `kanon/scripts/gov/90161Z-WebBridge.ps1`, `kanon/scripts/gov/90161Z-WebBridge-Routes.ps1`

## Backend Route Inventory (100% Preserved)
- `GET /api/state` · `POST /api/refresh` · `POST /api/draft/add` · `POST /api/draft/advance` · `POST /api/action` (`start_review`, `approve_number`, `start_coord`, `remind`, `send_back`, `hold_resume`, `send_css`, `record_sig`, `closeout`, `start_change`) · `POST /api/coord/answer` · `POST /api/review/respond` · `POST /api/tool` (DAF 673, DAF 399, Both, `Test-Publication.ps1`) · `POST /api/office/add` · `POST /api/admin/acting` · `POST /api/settings` · `POST /api/ping` · `POST /api/done`
- **New Shell v2.1 route:** `POST /api/browse-folder` (STA `FolderBrowserDialog` for selecting local DAF Form 673/399 export directory or local draft `.docx` folder).

## Rail Structure (5 Primary Items + 4-Icon Footer + Top-Right `X`)
1. **Home** (`view-home`) — no badge.
2. **Drafts & Review** (`view-drafts`) — pill badge = active drafts count (muted when `0`).
3. **Coordination** (`view-coord`) — no badge.
4. **Published** (`view-published`) — pill badge = active published products count.
5. **Forms & Tools** (`view-forms`) — no badge.
- Footer icons: Sync (`/api/refresh`), Theme, Help/Tutorial, Settings (`view-settings`).
- Top-right `X`: `POST /api/done` (disconnects PnP cleanly, flushes `kanon-state.json`, stops PowerShell).

---

## Screen 1: Home (`view-home`)
- **User goal:** Daily Publications & Forms Manager (PFM) dashboard showing active drafts, pending endorsements, overdue reviews, and upcoming currency expirations.
- **Page Header:** Title `Home`, subtitle `Publication pipeline, coordination status, and annual review health.` Right: Primary CTA `New Draft` (jumps to `view-drafts` / opens `560 px` New Draft modal -> `/api/draft/add`) + Secondary `Sync SharePoint` (`/api/refresh`).
- **KPI Strip (4 uniform cards):** Active Drafts · Pending Endorsements (`.chip-gold` when `> 0`) · Published Products · Annual Reviews Due.
- **Primary Workspace:** 2-column grid (`16 px` gap): Left = Action Needed card (drafts awaiting PFM step or overdue endorsements); Right = Recent Activity & Waivers/Guidance summary.

## Screen 2: Drafts & Review (`view-drafts`)
- **User goal:** Create publications and drive them through all 13 canonical `PFM Process Steps` (`Drafting with SMEs` -> `Final build and posting`).
- **Page Header:** Title `Drafts & Review`, subtitle `Track active drafts across all 13 DAFMAN 90-161 workflow steps.` Right: Primary CTA `New Draft` (`/api/draft/add`) + Secondary `Start Interim Change` (`/api/action` `start_change`).
- **Primary Workspace:**
  - Filter row: `txtPubFilter` search (`260 px`) + Stage filter select.
  - Drafts Table (`32 px` / `40 px`): Pub Number · Title · OPR · Process Step · Action Status chip (`.chip-ok` On Track, `.chip-warn` On Hold, `.chip-gold` Your Turn, `.chip-err` Overdue).
  - **13-Step Action Workbench card** for the selected draft: `txtActionParam` (wave/note/posted URL) + canonical action buttons (`Start Review`, `Approve Number`, `Start Coordination`, `Remind Endorsers`, `Send Back`, `Hold / Resume`, `Send to CSS`, `Record Signature`, `Close Out` -> `/api/action`) + `Advance Step` (`/api/draft/advance`).
  - **Empty State:** Standard empty state with `New Draft` CTA.

## Screen 3: Coordination (`view-coord`)
- **User goal:** Track and record office endorsements (`PFM Endorsements`) and OPR review responses (`PFM Reviews`).
- **Page Header:** Title `Coordination`, subtitle `Formal coordination waves, endorser answers, and OPR review responses.` Right: Primary CTA `Remind Endorsers` (`/api/action` `remind`).
- **Primary Workspace:**
  - **Endorsements Table** (`32 px` / `40 px`): Publication · Office · Wave (`Privacy Review`, `Formal Coordination`, `Legal`) · Suspense · Status chip (`.chip-ok` Concur, `.chip-warn` Concur With Comment, `.chip-err` Nonconcur, `.chip` Not Started) · Inline Record Answer action (`/api/coord/answer`).
  - **Reviews & OPR Responses Table** (`32 px` / `40 px`): Review item · Due Date · OPR Response (`/api/review/respond`).

## Screen 4: Published (`view-published`)
- **User goal:** Browse the live `PFM Product Index`, check annual review dates, waivers, and guidance, and start revisions or interim changes.
- **Page Header:** Title `Published`, subtitle `Active wing publications, annual review dates, and waivers.` Right: Primary CTA `Start Revision / Change` (`/api/action` `start_change`).
- **Primary Workspace:**
  - Published Products Table (`32 px` / `40 px`): Number · Title · OPR · Effective Date · Next Review Due · Status chip (`.chip-ok` Active) · Posted Link.
  - Waivers & Guidance collapsible cards below.

## Screen 5: Forms & Tools (`view-forms`)
- **User goal:** Export selected-draft **DAF Form 673**, **DAF Form 399**, or **Both**, and run `Test-Publication.ps1` pre-flight validation.
- **Page Header:** Title `Forms & Tools`, subtitle `Generate DAF Form 673/399 packages and run pre-flight publication checks.` Right: Primary CTA `Export DAF 673 & 399` (`/api/tool`).
- **Primary Workspace:**
  - Draft selector dropdown (`DraftIndex`) + Output Folder input (`36 px`) + **`Browse Folder...`** (`/api/browse-folder`).
  - Tool action buttons: `Export DAF Form 673`, `Export DAF Form 399`, `Export Both`, `Run Pre-Flight Check` (`/api/tool`) + live pre-flight result panel (`760 px` modal or inline card with `.chip-ok` / `.chip-err` rule rows).

## Screen 6: Settings (`view-settings`)
- **User goal:** Configure SharePoint site URL, Acting PFM Admin (`PFM Settings`), and Coordination Offices (`PFM Offices`).
- **Page Header:** Title `Settings`, subtitle `SharePoint site link, Acting Admin delegation, and office directory.` Right: Primary CTA `Save Site URL` (`/api/settings`).
- **Primary Workspace:**
  - **SharePoint Connection card:** `txtSiteUrl` + Save (`/api/settings`).
  - **Acting Admin card:** `txtActingEmail` (zero `.mil` placeholders in repo) + `txtActingEnd` + Save (`/api/admin/acting`).
  - **Coordination Offices card:** Inline add (`txtOffSym`, `txtOffRole`, `txtOffEmail` -> `/api/office/add`) + Offices table (`32 px` / `40 px`).
