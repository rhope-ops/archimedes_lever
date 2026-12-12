# App UI Standard (v2.0)

**Applies to:** All Rhope-Ops apps (Anax, Ion, Kanon, Archon, Schima, Nomos, Poros, and every future app).
**Single source of truth:** This document supersedes conflicting layout, button, and shell rules in `docs/brand/workspace-shell.md`.
**Approved decisions:** DEC 3, 4, 17, 20, 24 (`docs/plans/2026-12-05-fleet-overhaul-sonnet-checklist.md`) and Q1–Q10 + Standard Q1–Q4 (`docs/plans/2026-12-06-fleet-screenwalk-and-e2e-plan.md`).
**Enforcement:** `.claude/skills/app-ui/SKILL.md` (synced skill) + `scripts/usaf_palette.py` + the Anax UI checks `check_app_ui.py`, `check_app_layout.py` (layout of every screen in Chromium) and `check_app_playwright.py` (`python3 scripts/anax_stub.py ui`) + `scripts/build_teams_card.py --check` (automated in `scripts/check.sh`) + Playwright `verify` checks + independent review.
**Layout:** `docs/standards/app-layout-rules.md` (the layout system the Administrator approved on 2026-12-09 and 2026-12-10); section 10 below lists its shell classes. Opt-in: an app whose `.check` has `ui-system: 2` gets `<html data-ui-system="2">` from the Anax page assembler (`python3 scripts/anax_stub.py html`); then the shell's scoped layout rules apply and the checks UI-21..UI-26 and `check_app_layout.py` fail on findings. Without the line the app keeps its earlier look and the checks warn. UI-7 (1 primary per card, dialog or bar) fails in every app.

---

## 1. USAF 1.3.0 Tokens & Color Semantics (DEC 3)

- Use `docs/brand/usaf.css` and `docs/brand/usaf.json` (USAF Light & Dark 1.3.0 tokens) exclusively in all app CSS and HTML.
- `docs/brand/fulcrum.css` and `docs/brand/fulcrum.json` are for social previews and kit tiles **only**. Never import or reference `fulcrum.css`, `fulcrum.json`, `--fulcrum-*`, `--fm-*`, or `.fm-fulcrum` in app code (`scripts/usaf_palette.py` fails the build).
- **One meaning per color:**
  - `Blue` (`--usaf-blue`): primary action CTA and links only.
  - `Info` (`--usaf-info`) / `Tint` (`--usaf-tint`): progress bars, percentages, and running state only.
  - `Gold` (`--usaf-gold`): the `3 px` accent rule under the top band or active stage only.
  - `Chip` (`--usaf-chip`): `YOUR TURN` status chip fill only.
  - `Green` / `Amber` / `Red` / `Skip`: passed/success, warning/needs review, failed/error/close/destructive, skipped (neutral slate `--usaf-skip`, `#475569` light, `#A9B8CC` dark; never mustard or amber; the Administrator, 2026-12-09) — always paired with a word or icon (WCAG 1.4.1).
  - **Status chips:** `.chip` plus one tone class: `chip-ok` (passed, done), `chip-warn` (needs review, pending, due), `chip-bad` (failed), `chip-info` (running), `chip-skip` (skipped), `chip-neutral` (other). `check_app_ui.py` UI-25 fails a chip without a tone.
  - **Selected navigation/tab state (Option D3):** `Face` fill + `FaceInk` bold text + `2 px Ink` outline. Never use `Blue`, `Info`, or `Yellow` for selected items.

---

## 2. Option C Seamless Top Band & Side-Rail Shell (DEC Q6b)

Every operational HTML WebUI app (`app/*.html`, `engine/admin/*.html`) uses one seamless shell:

- **Top Band (`64 px` height, full viewport width, `z-index` above rail and canvas):**
  - Background `--usaf-band` (`#0B2545` Light / `#08101C` Dark), text `--usaf-band-ink`, bottom border `3 px solid var(--usaf-gold)`.
  - **Left cluster:** no app logo (the Administrator, 2026-12-11; Anax UI-27 checks it; the tutorial logo and the favicon stay) + two-line identity block: `AppName` over `Subtitle`, with no version (the version and round number are in the window title and in Help; never repeat `AppName` twice).
  - **Right cluster:** optional compact update indicator + one vertically centered `40 × 40 px` red `X` Close button (`right: 16 px`, centered inside the `61 px` band above the gold rule). Never float the close button with `position: fixed`, never place it inside `.main`, and never label it `"✕ Close"`.
- **Left Side Rail (`208 px` width = `13 × 16`, USAF Navy `--usaf-band`, directly under the Top Band with zero seam):**
  - **Navigation only:** no duplicate app logo, app name, or subtitle in the rail.
  - Task-first nav items (`40 px` height, `4 px` gap, Option D3 selected state). `Settings` lives on the footer cogwheel, never in the nav list.
  - **Locked 4-icon footer bar** (`4 × 40×40 px` buttons, `8 px` gaps, `1.8–2.2 px` stroke SVGs):
    1. **Refresh / Sync** (`F5`)
    2. **Sun / Moon** theme toggle — scope `.rail-icon-btn .ico-sun { display: none; }` (higher specificity than `.rail-icon-btn svg`) so Sun and Moon **never** render together in either theme. Every app has this light and dark toggle, and Settings has the "Color theme" control (System, Light, Dark) (the Administrator, 2026-12-10).
    3. **`?`** Help and shortcuts (`F1`) + Replay tutorial
    4. **Cogwheel** Settings (`Ctrl+,`, Option D3 active state when open)
  - The signed-in person's name beneath the footer icons (the app name and version are in the window title, not here; the Administrator, 2026-12-09), then a status line only when there is a problem to report.

---

## 3. Uniform 18-Group Buttons & Anti-Sprawl Caps (DEC 3 + Standard Q3)

### Button Style setting
Saved in `%LOCALAPPDATA%\Anax\ui-prefs.json` (`buttonStyle: "default" | "icons"`):

| Mode | Sizing |
|---|---|
| **Default** | Utility / nav / Back / Close: `40 × 40 px` icon-only. Outcome (`Success`, `Skip`, `Failure`) and the screen's one next step (`Run`, `Install`, `Next`, `Open`, `Export`): fixed `120 × 40 px` Icon + 1 word. Buttons in table rows: `32 px` high (`.row-actions`, `.btn-sm`). |
| **Icons** | Every button is `40 × 40 px` icon-only with `aria-label` and hover `title`. |

### Mandatory 18-group catalog (`docs/previews/2026-12-05-icon-button-preview.html`)

| Group | Action | Color class | Default mode | Icon |
|---|---|---|---|---|
| 1 | Close / End Session | `btn-danger` | `40×40` icon | `X` |
| 2 | Back | neutral | `40×40` icon | chevron-left |
| 3 | Next / Forward | `btn-primary` | `120×40` `Next` | chevron-right |
| 4 | Success (Pass) | `btn-success` | `120×40` `Success` | check |
| 5 | Skip | `btn-skip` (slate) | `120×40` `Skip` | skip-forward |
| 6 | Failure (Fail) | `btn-danger` | `120×40` `Failure` | `X` |
| 7 | Refresh / Re-check | neutral | `40×40` icon | refresh |
| 8 | Reset / Start Over | neutral | `40×40` icon | rotate-ccw |
| 9 | Save | neutral (`btn-primary` only when it is the screen's one next step) | `40×40` icon | save |
| 10 | Open in Browser / App | neutral | `120×40` `Open` | external-link |
| 11 | Browse / Open Folder | neutral | `40×40` icon | folder |
| 12 | Copy to Clipboard | neutral | `40×40` icon | copy |
| 13 | Download / Export | neutral (`btn-primary` only when it is the screen's one next step) | `120×40` `Export` | download |
| 14 | Add Item | neutral | `40×40` icon | plus |
| 15 | Edit Item | neutral | `40×40` icon | edit |
| 16 | Remove / Delete | neutral icon or `btn-dangerline`; `btn-danger` only in the confirm step | `40×40` icon | trash |
| 17 | Undo / Redo | neutral | `40×40` icon | undo |
| 18 | Change Site | neutral | `40×40` icon | globe |

### Hard anti-sprawl rules
1. **Max 1 primary blue button** (`btn-primary` / `btn-pri`) per screen: a view, an open dialog (its own screen), or a wizard step marked `data-screen`. A form or step that starts `hidden` counts as a state of its own *(automated: `check_app_ui.py` UI-23 on the page markup, `check_app_layout.py` on the visible screen (both: `python3 scripts/anax_stub.py ui`); it replaces the older count per card)*.
2. **Max 4 buttons** per action bar / button row (UI-7) and per card (UI-26; a segmented control, a menu, a table or the row buttons count as one tool) — split or group larger sets into dedicated sections or a "More" menu.
3. **Zero duplicate action buttons** performing the same action across views — Settings owns settings actions; Dashboard owns task actions *(verified in screen walk / review)*.
4. **Zero raw emojis in buttons** (`🛡️`, `💾`, `🔄`, `🖨`, `▶`, `⚠`, `✕` as text) — use crisp `1.8–2.2 px` stroke SVGs (`currentColor`) *(automated in `check_app_ui.py`)*.
5. **Zero keyboard-shortcut text in button labels** — never write `(Esc)`, `(Enter)`, `(F2)`, or `(Ctrl+...)` inside button text; keep hotkeys working and document them in `?` Help *(automated in `check_app_ui.py`)*.
6. **Row actions:** at most 2 quiet buttons of the same width in `.row-actions`; no red text links; red only inside a confirm step (`docs/standards/app-layout-rules.md` rule 7).
7. **Undo, not confirm,** for a removal the page can undo (`ShellQol.undo`); a confirm dialog only for an action that cannot be undone.

---

## 4. Mandatory First-Run Full-Walkthrough Tutorial (DEC 4 + Standard Q2)

Every HTML app and Anax Admin MUST ship a first-run tutorial with all 5 behaviors:

1. **Auto-launches FIRST on first run** (before Initial Setup or main workspace use) whenever the persisted completion flag is absent.
2. **Full-size `128 × 128 px` app logo** on Step 1 (`usaf` Dark / `usaf-light` Light) with `"This is <AppName>. Let's get started."`.
3. **Live view-switching walkthrough:** walks every primary navigation screen section by section, switching the live view behind the modal on each step and explaining every key field.
4. **Clean setup handoff:** concludes by handing off directly to Initial Setup (`wingPrefix`, NIPR Power Automate URL, org/site configuration, and Power Automate flow export/import).
5. **Dual replay entry points:** a working **Replay tutorial** action in both `?` Help and Settings.

---

## 5. Spatial Grid, Long-Title Tables, Inline Errors & No Dead Clicks (DEC 24 + Standard Q3)

- **Grid:** All spacing, card padding, modal widths, and scroll heights use `8 px` / `16 px` multiples (`0 px` horizontal page scroll at `720 px` and `1440 px`, the two laptop widths that `check_app_layout.py` and `check_app_playwright.py` check; interactive targets `>= 24 × 24 px`; `prefers-reduced-motion` honored).
- **Wide modals for emails & publication titles:** Setup/intake modals use `min(1152px, 92vw)` width; a dialog body grows to `min(640px, 70vh)` before it scrolls, so long `.mil` Org Box addresses, publication titles and lists never clip.
- **70/30 operational workspace:** Desk/queue views use a `70/30` split (`.split`: wide primary queue/table with multi-line wrapping + a side panel of at least `300 px` for the selected item), never squeezed 50/50 cards that wrap titles awkwardly.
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

## 7. Fresh-Install Bundle Contract, Naming & Two-Lock Uninstall (DEC 4 + Q9–Q10)

- **Proper-Case bookmarkable bundle:** `paste/<AppName>.txt` (`paste/Ion.txt`, `paste/Kanon.txt`, `paste/Archon.txt`, `paste/Schima.txt`, `paste/Nomos.txt`, `paste/Poros.txt`, `paste/Chrysos.txt` — never lowercase `paste/ion.txt`).
- **Clean user-facing script titles:** Every `bundles[].title` uses Title Case describing what the script does for the end user (`<AppName> <Version> — <Subtitle> Setup`), never lowercase app names or internal dev notes (`engine-v`, `kit-v`, `Shell v2`, `REST fix`, `pre-pilot`, `auto-open app/`).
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

## 9. Clean GitHub READMEs, DoD Teams Cards & Product Showcase Rules (Standard Q4)

App front pages (`README.md` on GitHub) and DoD Microsoft Teams channel cards (`docs/TEAMS_CARD.md`, generated by `scripts/build_teams_card.py` from `docs/templates/TEAMS_CARD.md` and enforced by the Anax `check_app_ui.py` `UI-16`) are external user-facing documents. Write them directly for prospective teammates and end users—never as internal agent logs:

### GitHub `README.md` (External Repository Front Page)
- Keep `README.md` concise, product-focused, and matter-of-fact, preserving the standard `[**Open the script**](paste/<AppName>.txt)` + `go.md` link block required when `.check` enables `readme-scripts`.
- Never use `"the Administrator"`, `kit-v*`, `Kit kit-v*`, internal release chatter (`pre-pilot`, `Phase 0`, `PRIVACY_GATE`, `fake data`, `synthetic test data`, `not tested yet`), decorative `🔺` emojis, or promotional fluff (`"Keep your eyes on..."`, `"let you focus more on the mission..."`). Write in plain operational office English + ASD-STE100 numbered steps.
- **Owner-locked line.** When the owner decides that one `README.md` line stays as written, put the HTML comment `<!-- locked: owner YYYY-MM-DD -->` alone on the line above it (the date of the decision). UI-16 then skips that one line only. The marker does not apply to the next lines, to `docs/TEAMS_CARD.md` or to app HTML, and a marker without a date does nothing. Add it only on the owner's decision.

### No large embedded images (`UI-17`)

App HTML holds no base64 data-URI payload over 20 KB. Use an inline SVG or a separate file. The Anax `check_app_ui.py` (`python3 scripts/anax_stub.py ui`) fails the build otherwise. The inline SVG logo is the kit tile as saved (already optimized); the size budget per tile and the trim rules are in `docs/standards/logo-optimization.md`.

### `docs/TEAMS_CARD.md` & User-Facing UI (`UI-16`)
- Channel readers work in Microsoft Teams on a gov computer and **cannot** open private GitHub repositories, `go.md`, `docs/SPEC.md`, `docs/PRIVACY_GATE.md`, `anax.lock.json`, or `paste_bundles.json`. Never link or mention them in `docs/TEAMS_CARD.md`.
- Never include `"the Administrator"`, GitHub URLs, internal engine/kit version tags (`engine-v72`, `kit-v1.2.0`, `Kit kit-v1.1.0`), `test round`, `Round R56`, `fake data`, `synthetic test data`, `pre-pilot`, `Phase 0`, internal meta-labels (`"external end-user safe"`), decorative `🔺` triangles, or raw HTML/Markdown pipe tables in `docs/TEAMS_CARD.md` or user-facing HTML UI. Use plain natural terms ("you", "site owner", "maintainers").

### Product Showcase & Preview Screens
- Every app's Teams Start Here card leads with a clear, compelling operational value statement plus up to **4 outcome-focused capability bullets** (`What It Does`) written to show an interested teammate what problem the app solves immediately.
- Include **2–3 synthetic-data preview screenshots** (`docs/assets/previews/*.png` + `manifest.json` captions) rendered under `## Preview` so prospective users see the real desktop UI before installing.

### DoD Teams Ops Constraints & Branding
- **Singular Team icon only:** Microsoft Teams (including DoD IL5) does **not** support custom per-channel icons. Upload the single `Rhope-Ops` Rho tile (`512 × 512 px`) as the Team picture; channels display plain names.
- **Channel visual branding:** Post each app's `docs/TEAMS_CARD.md` as a **Pinned Announcement** using a `918 × 120 px` (or `1836 × 240 px` 2×) USAF Navy + app mark banner graphic and paste formatted rich HTML (`python3 scripts/build_teams_card.py --html --repo-root .`). Never paste raw Markdown `#` headings, Markdown pipe tables (`|---|`), or raw HTML `<table>` tags into a Teams post box. For multi-section guides, add a **SharePoint Page tab** (`+ > SharePoint > Pages`).

### Required Teams Card Layout (`docs/TEAMS_CARD.md`)
1. **Title & Version:** `# <AppName> — Start Here` plus `**Version:** <Version> · **Authority:** <Authority>`.
2. **What It Does:** Outcome-driven product pitch plus up to 4 concrete capability bullets (`<!-- teams:pitch -->` / `<!-- teams:highlights -->` or README Summary rows).
3. **Preview:** 2–3 real synthetic-data app screenshots with short captions (`docs/assets/previews/`).
4. **Before You Start:** Bullet list stating Windows PowerShell ISE (built-in), CAC sign-in scope, **No admin rights**, and **No execution-policy change**.
5. **How to Install (4 steps, ASD-STE100):**
   1. In Teams, open **Files** > `Anax/bundles/<AppName>.txt`, press `Ctrl+A`, then press `Ctrl+C`.
   2. Open **Windows PowerShell ISE** on your work computer. Do not click **Run as administrator**.
   3. In **Windows PowerShell ISE**, press `Ctrl+N`, press `Ctrl+V`, then press `F5`.
   4. Follow the steps in the **Anax** window.
6. **Data Boundary:** `Keep government data and personal data inside DoD365 and GenAI.mil. Do not paste unit names, office symbols, site addresses, or real records into public repositories or outside tools.`
7. **Need Help?:** `Ask in the Teams channel **Rhope-Ops**.`.

---

## 10. Layout System, High Contrast & Light/Dark (the Administrator, 2026-12-09 and 2026-12-10)

The rules are in `docs/standards/app-layout-rules.md`. The shell (Anax `docs/templates/app-shell/shell-option-c.css` and `shell-runtime.js`) draws each shared pattern one way. Use these classes; do not draw the patterns again in app CSS.

| Pattern | Classes and calls |
|---|---|
| Page head | `.page-head` > `h1` + `.page-sub`, `.page-actions`; `.page-head.sticky` on long screens; `<time class="updated-at">` + `ShellQol.stamp(el)` |
| Type scale | 12 / 14 / 16 / 24 / 32 px only (UI-21 checks app CSS) |
| Cards | `.card`, `.card-head` > `.card-title`, `.card-sub`, `.card-section` (never a card in a card) |
| Fields | `.field` > `label` + `.input` + `.field-hint`; `.form-grid` and `.field-row` (2 per row); `.edit-row` (an editable list row, more fields allowed); `.input-group` |
| Buttons | `.btn`, `.btn-primary` (1 per screen), `.btn-ghost`, `.btn-sm`, `.btn-icon`, `.btn-skip` (slate), `.btn-dangerline` (quiet remove), `.btn-danger` (confirm step only) |
| Tables | `.data-table`, `.cell-main` + `.cell-sub`, `.num`, `td.col-actions` > `.row-actions`, `.row-done`, `tr.is-selected` |
| Status | `.chip` + `chip-ok` / `chip-warn` / `chip-bad` / `chip-info` / `chip-skip` / `chip-neutral`; `.status-chip-yourturn` |
| Key numbers | `.stats` > button or div > `.stat-num` + `.stat-label` |
| Split and panel | `.split` > list + `.panel`; `.panel-facts` (dl); `.action-list` + `.action-group-title` |
| Toolbars | `.toolbar`, `.grow`, `.toolbar-end`; rare tools in `details.menu` > `summary` + `.menu-list`; `.kbd` hint, `data-search` |
| Sections that fold | `.card[data-collapse="<app>.<screen>.<section>"]` + `.card-head`; `.collapse-count`, `.count-pill`; `ShellCollapse.init(root)` |
| Steps | `.steps` > `li` > `.dot` (`aria-current="step"`, `.done`); `.stepper` bar |
| Dates | "05 Dec 2026"; `<time data-rel datetime="YYYY-MM-DD">` gets "in 3 days" (`ShellQol.init(root)`) |
| Copy, undo, loading | `.copy-btn[data-copy]`; `ShellQol.undo(message, onUndo, onCommit)`; `.skeleton-rows` > `.skeleton` |
| Other | segmented control `.seg` > `.seg-btn` (`aria-pressed`); `.sr-only` (screen reader text); `.modal-box.steady` (a dialog that keeps one height) |

- **Settings text:** the shell's Settings screen is in sentence case ("Display and buttons", "Color theme", "Replay tutorial", "Wing prefix" with the hint "3 to 10 capital letters or numbers"), and both of its cards fold (`shell.settings.display`, `shell.settings.workspace`).
- **Tokens:** use `--usaf-page` for the page background (there is no `--usaf-canvas`), and `--usaf-skip` / `--usaf-on-skip` for skipped states.
- **High Contrast (forced colors):** the shell gives every state a shape that does not depend on color: a selected row has a `Highlight` outline and a 4 px left edge; `role="switch"` has a border and a `Highlight` fill when on; `role="progressbar"`, `.progress` and `.bar-track` have a border and a `Highlight` fill; a selected rail item or segmented option has a 3 px edge and an underline; chips, pills, stats, the undo bar and menus keep their edges. `check_app_layout.py` checks selected rows, switches and progress bars in forced colors.
- **Light and dark:** every app has the rail Sun/Moon toggle and the Settings "Color theme" control; check every screen in both themes (`check_app_layout.py` runs light, dark and forced colors).
