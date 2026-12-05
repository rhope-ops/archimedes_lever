# App UI Standard

**Applies to:** All Rhope-Ops apps (Anax, Ion, Kanon, Schima, Archon) and future apps.
**Approved decisions:** DEC 3, 4, 17, 20, 24 (docs/plans/2026-12-05-fleet-overhaul-sonnet-checklist.md).
**Enforcement:** Automated check via `scripts/usaf_palette.py` (fulcrum-in-app rule); peer review for all others.

---

## 1. USAF 1.3.0 Tokens Only (DEC 3)

- Use `docs/brand/usaf.css` and `docs/brand/usaf.json` (USAF Light & Dark 1.3.0 tokens) in all app CSS and HTML.
- `docs/brand/fulcrum.css` and `docs/brand/fulcrum.json` are for social previews and kit tiles **only**. Never import or reference `fulcrum.css`, `fulcrum.json`, or any `--fulcrum-*` custom property in app CSS or HTML.
- Automated check: `scripts/usaf_palette.py` fails if any file under `app/`, `src/`, or at the repo root (excluding `docs/brand/fulcrum.*`, `docs/previews/`, and social-preview scripts) references `fulcrum.css`, `fulcrum.json`, or `--fulcrum-`.

---

## 2. Button Style Toggle & Uniform Widths (DEC 3)

The user setting **Button Style: Default | Icons** is saved in `%LOCALAPPDATA%\Anax\ui-prefs.json` (`buttonStyle: "default" | "icons"`).

### Default mode

| Button type | Size |
|---|---|
| Utility / nav / Close (icon-only) | `40 × 40 px` |
| `Success` (green ✓), `Skip` (yellow ⏭), `Failure` (red ✕) | `120 × 40 px` fixed, Icon + 1 word |
| Primary actions: `Run`, `Install`, `Next` | `120 × 40 px` fixed, Icon + 1 word |

### Icons mode

All buttons are `40 × 40 px` icon-only with `aria-label` and a tooltip.

### Close button

An identical `40 × 40 px` red ✕ button appears in the top-right header and in every modal. Never label it `"✕ Close"`. `Esc` closes any open modal.

Reference: `docs/previews/2026-12-05-icon-button-preview.html` (18-group catalog).

---

## 3. Section-by-Section Tutorial Rule (DEC 4)

Every app's first-run tutorial:

1. Walks every screen section by section.
2. Explains every field on each screen.
3. Ends with hands-on setup: `wingPrefix`, the NIPR Power Automate URL, and a live site check or roster build as applicable.
4. Ends with flow export and import (the user exports the solution `.zip`, imports it in Power Automate, and confirms it runs).

---

## 4. No Dead Clicks (DEC 24)

- Never disable a button with `disabled` or `pointer-events: none`. Use `aria-disabled="true"` with a subtle muted visual state.
- Clicking an `aria-disabled` button opens an **anchored contextual popover or toast** near the button that:
  - States **why** the button does nothing now.
  - States the **one step** to unlock it.
  - Auto-dismisses after 5 seconds or on click-away or `Esc`.

---

## 5. WebBridge Lifecycle & Standalone Banner (DEC 20)

- **Launched via shortcut or round step:** starts a live localhost PnP WebBridge (1 sign-in per session, clean shutdown on the red ✕ button).
- **Opened as a plain `.html` file without a running bridge:** displays a standard top info banner:

  > To use **\<AppName\>**, launch it from the **\<AppName\>** shortcut on your desktop.

  Never show `"Offline mode"` or any confusing toast.

---

## 6. Two-Lock Uninstall Guard (DEC 4)

A destructive uninstall or full reset requires both conditions to be true:

1. `ANAX_MODE=uninstall` is set in the environment.
2. The shared helper `Test-AnaxUninstallLocks` confirms the target site matches the exact site stored in `Config\<APP>-restore-test-site.txt`.

The function name for the check is `Test-AnaxUninstallLocks`.

---

## 7. Publisher & Solution/Flow Naming (DEC 17)

| Item | Value |
|---|---|
| Publisher (all apps) | `Rhope-Ops` |
| Shared config file | `%LOCALAPPDATA%\Anax\wing-config.json` |
| `wingPrefix` format | Uppercase alphanumeric, 3–10 characters (example: `9999ABW`) |
| Internal `UniqueName` (XML) | `{AppName}{WingPrefix}{Name}` (must start with a letter; Dataverse-safe) |
| Display name | `{AppName} {WingPrefix} - {Name}` |

The `wingPrefix` is shared across all four apps via `wing-config.json`.
