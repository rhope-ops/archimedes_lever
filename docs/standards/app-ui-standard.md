# App UI Standard (v2.0)

**Applies to:** All Rhope-Ops apps (Anax, Ion, Kanon, Archon, Schima, Nomos, Poros, and every future app).
**Single source of truth:** This document supersedes conflicting layout, button, and shell rules in `docs/brand/workspace-shell.md`.
**Approved decisions:** DEC 3, 4, 17, 20, 24 (`docs/plans/2026-12-05-fleet-overhaul-sonnet-checklist.md`) and Q1–Q10 + Standard Q1–Q4 (`docs/plans/2026-12-06-fleet-screenwalk-and-e2e-plan.md`).
**Enforcement:** `.claude/skills/app-ui/SKILL.md` (synced skill) + `scripts/usaf_palette.py` + `scripts/check_app_ui.py` + `scripts/build_teams_card.py --check` (automated in `scripts/check.sh`) + Playwright `verify` checks + independent review.

---

## 1. USAF 1.3.0 Tokens & Color Semantics (DEC 3)

- Use `docs/brand/usaf.css` and `docs/brand/usaf.json` (USAF Light & Dark 1.3.0 tokens) exclusively in all app CSS and HTML.
- `docs/brand/fulcrum.css` and `docs/brand/fulcrum.json` are for social previews and kit tiles **only**. Never import or reference `fulcrum.css`, `fulcrum.json`, `--fulcrum-*`, `--fm-*`, or `.fm-fulcrum` in app code (`scripts/usaf_palette.py` fails the build).
- **One meaning per color:**
  - `Blue` (`--usaf-blue`): primary action CTA and links only.
  - `Info` (`--usaf-info`) / `Tint` (`--usaf-tint`): progress bars, percentages, and running state only.
  - `Gold` (`--usaf-gold`): the `3 px` accent rule under the top band or active stage only.
  - `Chip` (`--usaf-chip`): `YOUR TURN` status chip fill only.
  - `Green` / `Amber` / `Red`: passed/success, warning/skip/needs review, failed/error/close/destructive — always paired with a word or icon (WCAG 1.4.1).
  - **Selected navigation/tab state (Option D3):** `Face` fill + `FaceInk` bold text + `2 px Ink` outline. Never use `Blue`, `Info`, or `Yellow` for selected items.

---

## 2. Option C Seamless Top Band & Side-Rail Shell (DEC Q6b)

Every operational HTML WebUI app (`app/*.html`, `engine/admin/*.html`) uses one seamless shell:

- **Top Band (`64 px` height, full viewport width, `z-index` above rail and canvas):**
  - Background `--usaf-band` (`#0B2545` Light / `#08101C` Dark), text `--usaf-band-ink`, bottom border `3 px solid var(--usaf-gold)`.
  - **Left cluster:** `40 × 40 px` canonical app tile (`*-app-element-white.svg` / `*-app-element-blue.svg` or `*-app-blue.svg`) + single-line identity `AppName - Subtitle - Version/Round #` (never repeat `AppName` twice).
  - **Right cluster:** optional compact update indicator + one vertically centered `40 × 40 px` red `X` Close button (`right: 16 px`, centered inside the `61 px` band above the gold rule). Never float the close button with `position: fixed`, never place it inside `.main`, and never label it `"✕ Close"`.
- **Left Side Rail (`208 px` width = `13 × 16`, USAF Navy `--usaf-band`, directly under the Top Band with zero seam):**
  - **Navigation only:** no duplicate app logo, app name, or subtitle in the rail.
  - Task-first nav items (`40 px` height, `4 px` gap, Option D3 selected state). `Settings` lives on the footer cogwheel, never in the nav list.
  - **Locked 4-icon footer bar** (`4 × 40×40 px` buttons, `8 px` gaps, `1.8–2.2 px` stroke SVGs):
    1. **Refresh / Sync** (`F5`)
    2. **Sun / Moon** theme toggle — scope `.rail-icon-btn .ico-sun { display: none; }` (higher specificity than `.rail-icon-btn svg`) so Sun and Moon **never** render together in either theme.
    3. **`?`** Help & Shortcuts (`F1`) + Replay Tutorial
    4. **Cogwheel** Settings (`Ctrl+,`, Option D3 active state when open)
  - Compact single-line status indicator beneath the footer icons.

---

## 3. Uniform 18-Group Buttons & Anti-Sprawl Caps (DEC 3 + Standard Q3)

### Button Style setting
Saved in `%LOCALAPPDATA%\Anax\ui-prefs.json` (`buttonStyle: "default" | "icons"`):

| Mode | Sizing |
|---|---|
| **Default** | Utility / nav / Back / Close: `40 × 40 px` icon-only. Outcome (`Success`, `Skip`, `Failure`) and primary (`Run`, `Install`, `Next`, `Open`, `Export`): fixed `120 × 40 px` Icon + 1 word. |
| **Icons** | Every button is `40 × 40 px` icon-only with `aria-label` and hover `title`. |

### Mandatory 18-group catalog (`docs/previews/2026-12-05-icon-button-preview.html`)

| Group | Action | Color class | Default mode | Icon |
|---|---|---|---|---|
| 1 | Close / End Session | `btn-danger` | `40×40` icon | `X` |
| 2 | Back | neutral | `40×40` icon | chevron-left |
| 3 | Next / Forward | `btn-primary` | `120×40` `Next` | chevron-right |
| 4 | Success (Pass) | `btn-success` | `120×40` `Success` | check |
| 5 | Skip | `btn-warn` | `120×40` `Skip` | skip-forward |
| 6 | Failure (Fail) | `btn-danger` | `120×40` `Failure` | `X` |
| 7 | Refresh / Re-check | neutral | `40×40` icon | refresh |
| 8 | Reset / Start Over | neutral | `40×40` icon | rotate-ccw |
| 9 | Save | `btn-primary` | `40×40` icon | save |
| 10 | Open in Browser / App | neutral | `120×40` `Open` | external-link |
| 11 | Browse / Open Folder | neutral | `40×40` icon | folder |
| 12 | Copy to Clipboard | neutral | `40×40` icon | copy |
| 13 | Download / Export | `btn-primary` | `120×40` `Export` | download |
| 14 | Add Item | `btn-primary` | `40×40` icon | plus |
| 15 | Edit Item | neutral | `40×40` icon | edit |
| 16 | Remove / Delete | `btn-danger` | `40×40` icon | trash |
| 17 | Undo / Redo | neutral | `40×40` icon | undo |
| 18 | Change Site | neutral | `40×40` icon | globe |

### Hard anti-sprawl rules
1. **Max 1 primary blue button** (`btn-primary` / `btn-pri`) per card, modal footer, or section action bar *(automated in `scripts/check_app_ui.py`)*.
2. **Max 4 buttons** per action bar / button row — split or group larger sets into dedicated sections or dropdowns *(automated in `scripts/check_app_ui.py`)*.
3. **Zero duplicate action buttons** performing the same action across views — Settings owns settings actions; Dashboard owns task actions *(verified in screen walk / review)*.
4. **Zero raw emojis in buttons** (`🛡️`, `💾`, `🔄`, `🖨`, `▶`, `⚠`, `✕` as text) — use crisp `1.8–2.2 px` stroke SVGs (`currentColor`) *(automated in `scripts/check_app_ui.py`)*.
5. **Zero keyboard-shortcut text in button labels** — never write `(Esc)`, `(Enter)`, `(F2)`, or `(Ctrl+...)` inside button text; keep hotkeys working and document them in `?` Help *(automated in `scripts/check_app_ui.py`)*.

---

## 4. Mandatory First-Run Full-Walkthrough Tutorial (DEC 4 + Standard Q2)

Every HTML app and Anax Admin MUST ship a first-run tutorial with all 5 behaviors:

1. **Auto-launches FIRST on first run** (before Initial Setup or main workspace use) whenever the persisted completion flag is absent.
2. **Full-size `128 × 128 px` app logo** on Step 1 (`usaf` Dark / `usaf-light` Light) with `"This is <AppName>. Let's get started."`.
3. **Live view-switching walkthrough:** walks every primary navigation screen section by section, switching the live view behind the modal on each step and explaining every key field.
4. **Clean setup handoff:** concludes by handing off directly to Initial Setup (`wingPrefix`, NIPR Power Automate URL, org/site configuration, and Power Automate flow export/import).
5. **Dual replay entry points:** a working **Replay Tutorial** action in both `?` Help and Settings.

---

## 5. Spatial Grid, Long-Title Tables, Inline Errors & No Dead Clicks (DEC 24 + Standard Q3)

- **Grid:** All spacing, card padding, modal widths, and scroll heights use `8 px` / `16 px` multiples (`0 px` horizontal page scroll at `375 px` and `1440 px`; interactive targets `>= 24 × 24 px`; `prefers-reduced-motion` honored).
- **Wide modals for emails & publication titles:** Setup/intake modals use `min(1152px, 92vw)` width and `448 px` scroll bodies so long `.mil` Org Box addresses and publication titles never clip.
- **70/30 operational workspace:** Desk/queue home views use a `70/30` split (wide primary queue/table with multi-line wrapping + `320 px` action/follow-up sidebar), never squeezed 50/50 cards that wrap titles awkwardly.
- **Full wrapped inline errors:** Form, intake, and SharePoint errors render inside a wrapped inline alert box inside the active modal/card (`overflow-wrap: anywhere`), never truncated inside a narrow single-line toast.
- **No Dead Clicks (DEC 24):** Never set native `disabled` or `pointer-events: none` on action buttons that users may try to click. Use `aria-disabled="true"` with muted styling; clicking opens an anchored popover stating **why** it cannot run yet and the **one step** to unlock it (auto-dismisses after 5 s, click-away, or `Esc`).

---

## 6. WebBridge Lifecycle, Standalone Banner & NIPR Update Check (DEC 20 + DEC Q5)

- **Launched via shortcut or Anax:** binds `127.0.0.1` on an ephemeral OS port, performs one interactive CAC sign-in per session, and shuts down cleanly when the user confirms the red `X` Close button.
- **Opened standalone as a plain `.html` file:** displays the standard top info banner:
  > To use **\<AppName\>**, launch it from the **\<AppName\>** shortcut on your desktop.
  Never show `"Offline mode"` or an error toast.
- **Non-blocking update check (`engine-v72+`):** calls `/api/update-check` asynchronously on load; when a newer bundle is published in the configured Teams/SharePoint channel, shows a non-blocking top banner with a one-click `/api/update-launch` action.

---

## 7. Fresh-Install Bundle Contract & Two-Lock Uninstall (DEC 4 + Q9–Q10)

- **One bookmarkable bundle per app:** `paste/<name>.txt` (`paste/ion.txt`, `paste/kanon.txt`, `paste/archon.txt`, `paste/schima.txt`, `paste/nomos.txt`, `paste/poros.txt`).
- **Required `paste_bundles.json` entries for every active app:**
  1. A `mode: "deploy"` entry with a non-empty `start` script and a Two-Lock `uninstall` script (`ANAX_MODE=uninstall` AND `Test-AnaxUninstallLocks` verifying `Config\<APP>-restore-test-site.txt`).
  2. An end-to-end `mode: "test"` round where every required site-setup, flow-prep, and smoke-test step defaults to `"default": true`.
- **Safe upgrade packaging:** Flow/template packagers read ONLY explicit manifest/allowlisted files, never blind recursive scans over folders where Anax retains legacy files across upgrades.

---

## 8. Publisher & Solution/Flow Naming (DEC 17)

| Item | Value |
|---|---|
| Publisher (all apps) | `Rhope-Ops` |
| Shared config file | `%LOCALAPPDATA%\Anax\wing-config.json` |
| `wingPrefix` format | Uppercase alphanumeric, 3–10 characters (example: `9999ABW`) |
| Internal `UniqueName` (XML) | `{AppName}{WingPrefix}{Name}` (must start with a letter; Dataverse-safe) |
| Display name | `{AppName} {WingPrefix} - {Name}` |

---

## 9. Standardized 6-Section README & Microsoft Teams Start Here Card (Standard Q4)

Every app repository's `README.md` Quick Start and generated `docs/TEAMS_CARD.md` follow one consistent 6-section Start Here contract (template: `docs/templates/TEAMS_CARD.md`; generator/checker: `scripts/build_teams_card.py`):

1. **Title & Version:** `# <AppName> — Start Here`, `**Version:**`, `**Engine:**`, and governing authority (`AFI` / `DAFMAN` / `DAFH` / `DoD365 Standard Connectors`).
2. **Purpose:** 1–2 plain-English sentences describing what the app does.
3. **Requirements:** Bullet list explicitly stating Windows PowerShell ISE (built-in), CAC sign-in scope, **No admin rights**, and **No execution-policy change**.
4. **Quick Start (4 steps, ASD-STE100):**
   1. Open **Files** > `Anax/bundles/<name>.txt` in the Teams channel and copy all text (or open the bookmarkable `paste/<name>.txt` link below).
   2. Open **Windows PowerShell ISE** (do not click **Run as administrator**).
   3. Press `Ctrl+N`, press `Ctrl+V`, then press `F5`.
   4. Follow the guided setup window.
5. **Links:** Teams `Files > Anax/bundles/<name>.txt`, bookmarkable `paste/<name>.txt` (`https://github.com/<owner>/<repo>/blob/main/paste/<name>.txt` for private repos so users never hit a `raw.githubusercontent.com` 404; `https://raw.githubusercontent.com/<owner>/<repo>/main/paste/<name>.txt` for public repos), Repository README, and `go.md`.
6. **Support & Data Boundary:** Unified support line `Have concerns? Ask in the Teams channel **Rhope-Ops**.` plus the mandatory DoD365 / GenAI.mil Data Boundary notice.
