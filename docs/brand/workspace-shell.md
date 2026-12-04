# Rhope Workspace Shell (v2.0)

Approved 2026-11-28; updated 2026-12-04 (208 px USAF Navy side rail, Sofos 4-icon footer, no rail subtitle, 0 top/bottom chrome, 8 px / 16 px grid, unified icon roles, first-run tutorial, and Anax 2-slot active-on-top install layout).

## When to use which shell

| App shape | Shell | Example |
|---|---|---|
| Linear 2-step installer (`Choose / Check -> Install`) | **Anax Installer Shell**: 24 px inset, fixed-height 2-slot Install view (active teal box with substep bar on top, single last-completed row beneath) | Anax (`engine-v68+`) |
| Multi-view operational workspace | **Side-Rail Workspace Shell**: 208 px USAF Navy Left Side Rail + full-height Content Canvas (0 top band, 0 permanent bottom footer bar; transient toast on action only) | Archon, Kanon, Ion, Schima |

## Spatial Grid (`8 px` / `16 px` — exact integer scaling at 100/125/150/175/200% DPI)

- **Window size:** Min `960 × 640 px`, default `1280 × 768 px` (restore saved bounds when visible on an active monitor).
- **DPI math (WinForms):** `SetThreadDpiAwarenessContext(-2)`, `AutoScaleMode = None`, `GraphicsUnit.Pixel` (`Pt × Dpi / 72`), layout `Round(Px × Dpi / 96)`.
- **Left Side Rail (`208 px` = `13 × 16`, `12 px` padding, USAF Navy `Band` `#0B2545` Light / `#08101C` Dark):**
  - **Brand block:** `40 × 40 px` canonical tile (`app-element-blue` Dark, `app-element-white` Light; `app-hc-black` Light HC, `app-hc-white` Dark HC) + bold app name only. **No subtitle in the rail** (subtitle stays in the window title bar only).
  - **Primary navigation:** Task-first views (`40 px` row height, `4 px` gap), Option D3 active state (`Face` fill, `FaceInk` bold, `2 px Ink` outline; never Blue or Yellow). `Settings` is NOT in the text list (it lives on the footer cogwheel).
  - **Locked 4-icon footer bar (`4 × 40×40 px` buttons, `8 px` gaps = `184 px` inner width, Sofos `1.8 px` stroke SVGs):**
    1. **Refresh / Sync** (`F5`)
    2. **Sun / Moon** (Light ↔ Dark toggle; persisted in `%LOCALAPPDATA%\Rhope\ui-prefs.json` or `localStorage`; Windows HC overrides automatically)
    3. **`?`** (Help & Shortcuts `F1` + Replay First-Run Tutorial)
    4. **Cogwheel** (Settings `Ctrl+,`, Option D3 active state when open)
  - **Status line:** Single compact dot + mode + version beneath the 4-icon bar.
- **Window title bar, desktop shortcut, and taskbar icon:** `app-blue` at all sizes (HC: `app-hc-black` Light HC, `app-hc-white` Dark HC).
- **Content Canvas (`16 px` vertical, `24 px` horizontal padding; `16 px` card padding; `8 px` card radius; `4 px` control radius):**
  - **Buttons:** `36 px` primary (max 1 Blue CTA per view), `32 px` compact.
  - **Queue / Table:** `240 px` search input, `160 px` filter dropdown, `32 px` uppercase header, `40 px` rows, `Off` selected row, 2-column Detail Inspector below.
  - **Settings:** 2-card layout (`Connection & Storage` + `Behavior & Privacy`) + single Blue `Save Settings`.
  - **Help (`?`):** Standard shortcuts (`Ctrl+1..N`, `F5`, `F1`, `Ctrl+,`, `Ctrl+F`, `Esc`) + `Replay First-Run Tutorial`.
  - **First-Run Tutorial:** Opens with `usaf-1024` (Dark) / `usaf-light-1024` (Light) (HC: monochrome `white-1024` / `black-1024` in kit marks, tagged `hc-white-1024` / `hc-black-1024` in Drive zips) and `"This is <AppName>. Let's get started."`, tours each screen, and walks through 1 process end-to-end.
  - **Status chips (WCAG 1.4.1 — always word/symbol + color):** `YOUR TURN` (`#FFD95A` fill), Clean/Active (`✓` + Green outline), Due Soon (`⚠` + Amber outline), Late/Error (`✕` + Red outline), Running (`Tint` fill + Info outline).

## Tokens

Use the canonical tokens in [usaf.json](usaf.json) and [usaf.css](usaf.css) (USAF Light and USAF Dark v1.3.0, WCAG 2.1 AA contrast-checked).
