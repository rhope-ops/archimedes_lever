# Shell v2.1 Cross-Functional UI Plan (Rhope Fleet)

Date: 2026-12-04  
Branch: `test/shell-v2-1-ui-plans`  
Scope: Shared UI contract for **Archon**, **Ion**, **Kanon**, and **Schima** (source of truth for `docs/brand/shell-v2.css`).

## 1. Design Principles

- **One shared shell, zero drift:** All four apps inherit one canonical CSS contract built on `docs/brand/usaf.json` v1.3.0. App-specific styles live only below the shared block and never redefine core tokens, rail geometry, button sizes, or status chip shapes.
- **100% PowerShell parity:** Every desktop app (`archon`, `ion`, `kanon`) runs its existing Windows PowerShell 5.1 backend behind `http://127.0.0.1:<port>/`. Native OS folder selection uses `/api/browse-folder` (STA `FolderBrowserDialog`). Session termination uses a 3-layer shutdown contract (top-right `X` button -> `pagehide` beacon -> 45-60 s heartbeat timeout).
- **ASD-STE100 microcopy:** Every button label, heading, empty state, and toast uses plain, active-voice English with concrete nouns and zero filler cues.

## 2. Locked Color Tokens (USAF v1.3.0 + USAF Gold)

All four apps use exact values from `docs/brand/usaf.json` v1.3.0. Mustardy `#C9A227` is retired from app chrome and replaced by Kanon's approved **USAF Gold** (`#FFCD00` accent bar; `#FFD95A` action-chip fill with `#0B2545` / `#0A1424` ink).

| Role | CSS Token | Light Mode | Dark Mode | Contrast / Meaning |
|---|---|---|---|---|
| Rail / Band | `--band` | `#0B2545` | `#08101C` | Primary left rail, toast fill |
| Rail Ink | `--band-ink` | `#FFFFFF` | `#E6ECF4` | `>= 14:1` on `--band` |
| Rail Muted | `--band-muted` | `#B9C7D8` | `#A3B1C3` | `>= 7:1` on `--band` |
| Page Canvas | `--page` | `#F2F5F9` | `#0B1220` | Main viewport background |
| Card Surface | `--white` / `--card` | `#FFFFFF` | `#111B2B` | Cards, KPIs, modals, inputs |
| Active Surface | `--face` | `#FFFFFF` | `#1A2740` | D3 selected rail/tab fill |
| Primary Ink | `--ink` | `#14243B` | `#E6ECF4` | `>= 13:1` on `--white` |
| Muted Ink | `--muted` | `#556275` | `#A3B1C3` | `>= 5.8:1` on `--white` |
| Primary Action | `--blue` / `--on-blue` | `#00539F` / `#FFFFFF` | `#86ADF2` / `#0A1424` | `>= 7.5:1`; main CTA and links only |
| Focus Ring | `--focus` | `#00308F` | `#C9DCFF` | `2 px` outline, `2 px` offset |
| Hairline / Rule | `--line` | `#DCE3EC` | `#24344F` | Card and table dividers |
| Control Edge | `--edge` | `#7B8899` | `#71839D` | `>= 3:1` input/button border |
| Subtle Hover | `--off` | `#F1F4F8` | `#0E1727` | Table row / secondary hover |
| USAF Gold Bar | `--gold` | `#FFCD00` | `#FFCD00` | `3 px` rail brand bar, toast left bar, session-end top accent (`10.7:1` on `--band`) |
| Gold Action Chip | `--chip` / `--on-yellow` | `#FFD95A` / `#0B2545` | `#FFD95A` / `#0A1424` | `>= 11:1`; "Your Turn" / action-required chips |
| Pass / Done | `--green` | `#1E7344` | `#63D394` | `>= 5.5:1`; always paired with a word |
| Review / Warn | `--amber` | `#9A5B00` | `#F5A65B` | `>= 5.2:1`; always paired with a word |
| Overdue / Error | `--red` | `#B0241C` | `#FF8E85` | `>= 5.6:1`; always paired with a word |
| Progress / Info | `--info` / `--tint` | `#0B4F5C` / `#DCF1F2` | `#A6E8EC` / `#123338` | `>= 7:1`; active runs and progress |

## 3. Fixed Layout & Component Geometry

### 3.1 Spatial Grid & Typography
- **Base grid:** `8 px` (`8 px` inline control gap, `12 px` form field vertical gap, `16 px` card padding and section gap, `24 px` main left padding, `64 px` main right padding on desktop to clear the top-right `X` control).
- **Max content width:** `1360 px` (chosen default: prevents dense tables from stretching across 27-inch monitors while filling `1280×720` and `1440×900` viewports).
- **Font stack:** `"Segoe UI", system-ui, -apple-system, sans-serif`; monospace `"Cascadia Mono", Consolas, monospace`.
- **Scale:** Page Title `20 px` bold · Brand Title `18 px` bold · Card/Section Heading `16 px` bold · Body/Controls `14 px` · Table/Meta `13 px` · Chips/Buttons-sm `12-13 px` · Table Headers & KPI Labels `11 px` bold uppercase (`0.05em` tracking).

### 3.2 Side Rail (Desktop & Responsive Collapse)
- **Desktop (`> 860 px`):** `208 px` fixed width, sticky (`position: sticky; top: 0; height: 100vh`), `16 px 12 px` padding, `16 px` section gap.
- **Brand header:** `40×40` single visible brand tile (`logo-light` in light mode, `logo-dark` in dark mode, `logo-hc-black`/`logo-hc-white` under `forced-colors: active`) + `18 px` bold app name + `3 px` `--gold` (`#FFCD00`) bottom accent bar.
- **Navigation buttons:** `2-6` text-only buttons (`40 px` height, `0 12 px` padding, `4 px` radius). Selected state follows locked option **D3** (`--face` fill, `--face-ink` bold text, `2 px solid var(--ink)` border, never Blue or Yellow).
- **Footer toolbar:** `4` monochrome `40×40` icon buttons (`8 px` gap): Refresh/Sync, Theme Toggle (Moon in light / Sun in dark), Help/Tutorial, Settings. Below it: `11 px` centered status line (`--band-muted`).
- **Narrow viewport (`<= 860 px`, chosen default for Windows half-screen snap):** `.shell` switches to `flex-direction: column`; `.rail` resets to `position: static; height: auto; flex: none; width: 100%;` in a horizontal wrap bar (`padding: 10px 56px 10px 12px` to clear the top-right `X` button); `.rail-status` hides.

### 3.3 Discreet Top-Right `X` (End Session)
- **Geometry:** `36×36` icon button fixed at `top: 12px; right: 16px; z-index: 45`, `4 px` radius, `1 px solid var(--line)`, `--white` surface, `--muted` `18×18` `X` stroke icon; hover transitions border and icon to `--red`.
- **Behavior:**
  1. Clicking top-right `X` opens a **`440 px` Confirm modal** (`End Session?` — *"Make sure you saved any open form or edits on this screen. Ending the session stops PowerShell and closes your connection."*) with **`Stay Open`** (`Escape` cancels) and **`End Session`** buttons.
  2. Only after confirming **`End Session`**, live bridge mode (`archon`, `ion`, `kanon`) sends `POST /api/done` with the per-session CSRF token header. PowerShell disconnects PnP (`Disconnect-PnPOnline`), flushes local state, removes `session.json`, releases the Mutex, stops `HttpListener`, and exits immediately (`< 0.2 s`).
  3. UI displays a full-screen veil with a `420 px` card (`3 px solid var(--gold)` top accent): *"Session Ended — PowerShell disconnected and saved state. Close this window. To open `<App>` again, double-click the `<App>` icon on your Desktop."* and attempts `window.close()`.
  4. Automatic fallbacks remain active: `pagehide` fires `navigator.sendBeacon('/api/done?t=...')`, and PowerShell exits automatically after `45-60 s` of missed `/api/ping` heartbeats.
  5. Offline pure-HTML mode (`schima`): opens the same `440 px` confirm modal (*"Make sure you finished or exported any flow changes on this screen."*) before showing *"Work Saved Locally — You may close this tab."*

### 3.4 Native Windows Folder Picker (`/api/browse-folder`)
- **UI pattern:** Any local folder input (`36 px` height) pairs directly on the same row (`8 px` gap) with a secondary button labeled **`Browse Folder...`** (`36 px` height).
- **PowerShell bridge contract:** `POST /api/browse-folder` with JSON `{ "initialPath": "...", "description": "..." }`. PowerShell invokes `System.Windows.Forms.FolderBrowserDialog` on an STA thread (never blocks `HttpListener` if cancelled; bounded single-dialog guard), returning `{ "ok": true, "path": "C:\\..." }` or `{ "ok": true, "cancelled": true }`.
- **NIPR & Data Boundary compliance:** Reads nothing automatically; returns only the folder the person explicitly selects and confirms. Non-OneDrive validation runs immediately when applied to CUI `OutputRoot` fields.

### 3.5 Page Header Bar
- Top of every view: `.page-hdr` (`display: flex; justify-content: space-between; align-items: flex-start; gap: 16px;`).
- Left: `20 px` bold view title (`<h2>`) + `13 px` muted 1-line purpose (`<p>`).
- Right: max `1` Primary CTA (`.btn-pri`) + `0-2` Secondary buttons (`.btn`).

### 3.6 Buttons (2 Sizes, 4 Roles)
- **Sizes:** Default `36 px` height (`0 16 px` pad, `14 px` semibold, `4 px` radius); Compact/Table-row `.btn-sm` `32 px` height (`0 12 px` pad, `13 px`).
- **Roles:**
  - `.btn-pri`: `--blue` fill, `--on-blue` text (max 1 per view or modal).
  - `.btn`: `--white` fill, `--ink` text, `1 px solid var(--edge)`.
  - `.btn-danger`: `--white` fill, `--red` text and border (solid red fill reserved strictly for confirmed delete buttons inside a `440 px` Confirm modal).
  - `.btn-ghost`: transparent background/border, `--ink` text, `--off` hover.
- **States:** `:hover`, `:focus-visible` (`2 px solid var(--focus)`, `2 px` offset), `:disabled` (`opacity: 0.5; cursor: not-allowed`).

### 3.7 Pills vs. Chips (Strict Separation of Meaning)
- **Pills (`border-radius: 999px`):** Numeric counts ONLY (rail badges, tab counters). `11 px` bold. Muted (`opacity: 0.55`) or hidden when `0`.
- **Chips (`border-radius: 4px`, `1 px` semantic border, `12 px` bold):** Status labels ONLY, always paired with a clear word:
  - `.chip-gold`: Your Turn / Action Needed (`#FFD95A` fill, `#0B2545` ink)
  - `.chip-ok`: Verified / Pass / On Track / Active (`--green`)
  - `.chip-warn`: Needs Review / On Hold (`--amber`)
  - `.chip-err`: Overdue / Blocked / Nonconcur (`--red`)
  - `.chip-info`: In Progress / Running (`--tint` fill, `--info` ink/border)
  - `.chip`: Draft / Neutral (`--white` fill, `--edge` border)

### 3.8 KPI Strip, Tables, Empty States, Modals, and Toasts
- **KPI Strip:** 4-column grid (`gap: 16px`; `2×2` at `<= 900 px`). Each `.kpi` uses `--white` fill, `1 px solid var(--line)`, `8 px` radius, `16 px` padding, `11 px` uppercase muted label on top, `28 px` bold value, optional `12 px` muted sub-note.
- **Tables:** `32 px` header row (`11 px` uppercase `--muted`), `40 px` body rows (`13 px`, `--off` hover), left-aligned text, right-aligned numeric/action columns (`font-variant-numeric: tabular-nums`).
- **Empty State:** Centered `28 px 16 px` box (`1 px dashed var(--edge)`, `--off` background, `8 px` radius) with `14 px` bold title, `13 px` muted 1-line guidance, and optional `.btn-pri.btn-sm` action.
- **Modals:** Three fixed widths (chosen defaults covering all dialog classes):
  - Small / Confirm: `440 px`
  - Standard Form: `560 px`
  - Wide Preview / Document: `760 px`
  - All modals enforce `max-width: 94vw`, `max-height: 88vh`, `8 px` radius, sticky header + footer (`Cancel` left, Primary right), `Escape` closes, focus returns to trigger button.
- **Toasts:** Fixed bottom-right (`right: 24px; bottom: 24px`), `--band` fill, `--band-ink` text, `3 px solid var(--gold)` left accent, `6 px` radius, `3.5 s` auto-dismiss, `role="status" aria-live="polite"`.

## 4. Accessibility & Forced-Colors Contract

- **WCAG 2.1 AA:** All text/surface pairs `>= 4.5:1`; UI components and focus rings `>= 3:1`. Verified against `docs/brand/usaf.json`.
- **Windows Forced-Colors (`@media (forced-colors: active)`):** Only one high-contrast brand tile displays (`logo-hc-black` on light Canvas, `logo-hc-white` on dark Canvas with `forced-color-adjust: none`); `.rail-btn.active` uses `border-color: CanvasText`; focus rings remain visible.
- **Keyboard order:** Tab flows Rail Brand -> Rail Nav -> Rail Footer -> Page Header Actions -> Main Content -> Top-Right `X` (accessible via `Alt+Shift+Q` or Tab). Modals trap focus while open and restore focus on close.

## 5. End-to-End Launch, Anti-Bookmark & NIPR Verification Contract (Anax)

Non-technical users will inevitably bookmark a browser URL or double-click a bare `.html` file. Because a browser cannot launch a local PowerShell script from a dead `http://127.0.0.1` bookmark (and registering custom `rhope://` registry handlers would trigger NIPR EDR/security alerts), **Anax** and **Shell v2.1** enforce a 4-layer foolproof contract:

1. **Chromeless Edge App Window (`--app=`):**
   - Launch `msedge.exe --app=http://127.0.0.1:<port>/?t=<token>` using the user's normal signed-in Edge profile (never pass `--user-data-dir`, `--disable-web-security`, or `--no-sandbox`).
   - Removes the address bar, bookmark star, and browser tabs so the app looks and behaves like a native Windows desktop app.
   - Automatic fallback: if `msedge.exe` is missing from standard `Program Files` paths or `--app=` fails under a Group Policy, fall back seamlessly to `Start-Process "http://127.0.0.1:<port>/?t=<token>"`.
2. **Anax Desktop Icon + Single-Instance Reuse (Zero Port Scanning):**
   - **No port probing and no port-range scanning** (strictly honors `No reconnaissance` in `AGENTS.md`).
   - The app lets Windows assign one free ephemeral loopback port directly (`port 0`), acquires a local Windows `System.Threading.Mutex` (`Local\Rhope-<App>-Bridge`), and writes `{ "pid": $PID, "port": $port, "token": $token }` to its own user-scoped local state file (`session.json`, deleted on exit).
   - If the user double-clicks the Desktop icon twice, the launcher checks the local Mutex and `Get-Process -Id $pid` (100% local OS check, zero network packets). If alive, it opens `msedge.exe --app=http://127.0.0.1:<saved-port>/?t=<saved-token>` to focus/reopen the running app and exits.
3. **Plain-English Session-End Recovery:**
   - Clicking top-right `X` stops PowerShell cleanly, removes `session.json`, releases the Mutex, and shows: *"Session Ended. Close this window. To open `<App>` again, double-click the `<App>` icon on your Desktop."*
4. **USAF Gold (`#FFD95A` / `#0B2545`) Offline Banner on `file://` Opens:**
   - If a user double-clicks `archon.html`, `ion.html`, or `kanon.html` directly from File Explorer (`HAS_BRIDGE === false`), a dismissible USAF Gold banner appears at the top: *"Not connected to SharePoint or local files. Close this window and double-click the `<App>` icon on your Desktop to start `<App>`."*
   - Schima is pure offline HTML by design and works natively from bookmarks with no banner.

### NIPR Safety & Verification Test Matrix (Required Before Fleet Rollout)
Every launch and bridge change must pass all 6 checks before shipping to production paste bundles:
1. **`scripts/nipr_guard.py` (all 7 `DEC-NIPR` invariants):** 0 findings across Anax launcher + all 3 WebBridges (no `Bypass`/`Unblock-File`, no inline C#, no `%TEMP%` `.ps1`, no hardcoded tenant paths, bounded timeouts with `UseDefaultCredentials = $false`, zero port checks).
2. **Automated Local Smoke (`pwsh` + Chromium):** Verify OS-assigned ephemeral port (`0`), local `Mutex` + `session.json` single-instance reuse (with stale-PID recovery), `POST /api/done` clean exit in `< 500 ms`, and `HAS_BRIDGE === false` Gold banner visibility.
3. **NIPR Live Edge `--app=` Probe (10 s real-device check):** Confirm `msedge.exe --app=http://127.0.0.1:<port>/` opens without Group Policy block and reaches `/api/state` within `5 s` (and verify automatic `Start-Process` fallback if blocked).
4. **NIPR Live STA `FolderBrowserDialog` Probe:** Confirm `/api/browse-folder` opens the native Windows picker, returns the selected path, handles Cancel without hanging `HttpListener`, and rejects OneDrive sync roots on Ion `OutputRoot`.
5. **Process Hygiene Check on NIPR:** Confirm clicking top-right `X` leaves `0` lingering `powershell.exe` processes and removes `session.json`, and force-killing Edge triggers clean heartbeat auto-exit within `60 s`.
6. **Fresh-Reader Walkthrough:** Non-technical user test verifying Desktop icon launch, End Session `X`, and bare `.html` Gold banner guidance in ASD-STE100 English (`0` confusing steps).

