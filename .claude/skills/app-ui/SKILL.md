---
name: app-ui
description: Use when building, updating, auditing, or reviewing a Rhope-Ops app HTML WebUI, tutorial, paste bundle manifest, README Start Here block, or Microsoft Teams card. Not for plain backend scripts or non-app static docs.
---
# Rhope-Ops App UI & Delivery Standard

`<anax>/docs/standards/app-ui-standard.md` and `<anax>/docs/standards/app-layout-rules.md` (cached under `.anax-cache/<commit>/docs/standards/` via `anax.lock.json`) hold the normative rules; this skill holds the repeatable workflow and pass/fail gates so every app (current and future) ships with the same chrome, buttons, tutorial, fresh-install bundle, and Teams card.

## When it pays / when not

- Build/update: run whenever you create or edit `app/*.html`, `engine/admin/*.html`, `scripts/paste_bundles.json`, a README Start Here section, or `docs/TEAMS_CARD.md`.
- Audit/review of an app page with no edit: run the **Audit path** below.
- Skip for pure backend PowerShell/Python logic, test-only fixtures, or prose design docs with no UI or user-facing install steps. Gate (build/update only): no UI HTML, bundle manifest, or Start Here file is in `git diff --name-only`.

**Widths.** Every browser measurement uses `1440 px` and `720 px` (the apps never run on a phone; 720 px is half of a 13-inch laptop screen), plus each other width the person or an audit names (the Anax `check_app_playwright.py` and `check_app_layout.py` use 1440 and 720).

## Steps

1. **Confirm scope & preview gate.** Read `<anax>/docs/standards/app-ui-standard.md` and `<anax>/docs/standards/app-layout-rules.md`, and check whether the change alters visual layout, navigation, or user-visible flows of an existing app.
   - New look/layout or major screen restructure: build a standalone HTML preview first (`pages-and-tools` plus host UI preview tool — `generative_ui` in Antigravity, Claude Artifact, or standalone preview `.html`), verify it with Playwright at the **Widths** (Light & Dark), and wait for Administrator approval before merging (Lane B).
   - Gate: preview path named and approved, or one-line justification that the change is a non-visual bugfix or already approved design.
2. **Apply shell, tokens, and button rules.**
   - Tokens: USAF Light & Dark 1.3.0 (`docs/brand/usaf.css`, in an app the copy its Anax lock pins) only; zero `fulcrum.*`; Option D3 selected state (`Face` fill + `FaceInk` bold + `2 px Ink` outline).
   - Shell (Option C): seamless `64 px` USAF Navy (`--usaf-band`) + `3 px` Gold top band (no app logo; two-line identity (`AppName` over `Subtitle`, no version) left, vertically centered `40×40` red `X` right at `16 px`, never `position: fixed`, never `"✕ Close"`); `208 px` nav-only rail below (no duplicate brand header; `.rail-icon-btn .ico-sun { display: none; }` specificity rule). The rail status line wraps at every width; never `nowrap` + ellipsis.
   - Buttons: 18-group catalog (`40×40` utility icons, fixed `120×40` primary/outcome buttons in `Default` mode; in `Icons` mode, workspace toolbars, non-destructive row actions (`32×32`) and secondary controls (`40×40`) collapse to icon-only, while non-uniform primary buttons (`.btn-primary:not(.btn-uniform)`), modal footers, destructive actions (`.btn-danger`, `.btn-dangerline`), installer outcome bars, `[data-keep-label]` actions, nav links and busy buttons keep their labels); **max 1** primary blue button per **screen** (layout rule 2), counting row-level buttons in tables and the buttons of every visible wizard step; an open modal (the tutorial included) counts as its own screen with its own 1; **max 4** buttons per action bar and per card, **zero** duplicate action buttons across views, **zero** raw emojis inside buttons, **zero** keyboard-shortcut suffixes (`(Esc)`, `(F2)`) in button text.
   - Quiet by default: Save and Add are quiet unless one is the screen's one next step; Remove/Delete is a quiet icon or `.btn-dangerline`, and `.btn-danger` (red fill) is only for the confirm step; Skip is `.btn-skip` (slate). Row actions: at most 2 quiet buttons of the same width in `.row-actions`; undo (`ShellQol.undo`) replaces a confirm for a removal the page can undo.
   - Status chips: `.chip` + a tone class, from one explicit status-to-tone map with no default branch that returns the success tone. Open, needs-review and pending items use `chip-warn` (amber); running uses `chip-info`; skipped uses `chip-skip`; success green is for passed/done only; `--usaf-chip` is for the Your-Turn chip only.
   - Text: font sizes on the type scale `12 / 14 / 16 / 24 / 32 px` only; sentence case for headings, labels, buttons, chips and nav; dates as `05 Dec 2026`; secondary text uses the gray token at `>= 4.5:1`, never `opacity` on text (an `aria-disabled` control excepted).
   - Layout: use the shell classes in `<anax>/docs/standards/app-ui-standard.md` section 10 (page head, `.field-row`, `.row-actions`, `.stats`, `.split` + `.panel` keeping list above panel at `720 px` in natural DOM/Tab order, `data-collapse` on busy screens with 2 or more long sections while the 2-card Settings screen stays open); labels above every field; at most 2 fields in a row (`.edit-row` excepted).
   - Forms & errors: `8/16 px` grid (`1152 px` wide setup modals for `.mil` addresses/long titles), `70/30` operational desk split, and `aria-disabled="true"` + anchored popover (never dead `disabled` clicks).
   - States: an error shows wrapped inline in the modal, card or list that failed, never only in a toast. An empty list with no filter says how to start (no-match text only when a filter is set). Zero runs never shows a success claim. On a live bridge, a failed or hung load never shows seed or sample rows, or counts from them, as data.
   - Gate: `scripts/check.sh` step "usaf palette" passes (an app runs the copy its Anax lock pins; the kit and Anax run `python3 scripts/usaf_palette.py`); `python3 scripts/anax_stub.py ui` prints `APP UI PASS` (UI-1..UI-29 included); the reply shows the status-to-tone map, the primary-button count per screen (`1`), and, per list or card that loads data, its error, empty and zero-run state and what it shows on a failed load.
3. **Verify tutorial, Proper-Case bundle names & clean titles.**
   - Tutorial auto-launches FIRST on first run (before Initial Setup), renders a `128 × 128 px` app logo on Step 1, switches live views behind the modal across every primary nav screen, hands off cleanly to Initial Setup + flow export/import, and exposes Replay in both `?` Help and Settings.
   - `scripts/paste_bundles.json` outputs Proper-Case `paste/<AppName>.txt` (never lowercase like `paste/ion.txt`) with clean Title Case `bundles[].title` values, a `mode: "deploy"` app (`start` + Two-Lock `uninstall`), and a `mode: "test"` E2E round with required setup/flow steps enabled (`default: true`).
   - WebBridge exposes non-blocking `/api/update-check` and standalone `.html` shows the desktop-shortcut banner (never `"Offline mode"`).
   - Gate: `python3 scripts/anax_stub.py ui` reports 0 `check_app_ui.py` findings; Playwright verifies first-run tutorial auto-launch + view switching + both Replay triggers; uninstall script calls `Test-AnaxUninstallLocks` and WebBridge handles `/api/update-check`.
4. **Sync clean GitHub README & DoD Teams card.**
   - Keep GitHub `README.md` clear and concise (preserving `[**Open the script**](paste/<AppName>.txt)` + `go.md` when `.check` sets `readme-scripts`), stripping decorative `🔺` emojis, promotional fluff, and stale dev/round chatter (`pre-pilot`, `Phase 0`, `fake data`).
   - Write `docs/TEAMS_CARD.md` for DoD Teams users (`UI-16`): lead with outcome-driven pitch + up to 4 highlights and 2–3 synthetic-data preview screenshots (`docs/assets/previews/*.png`), keep the exact `Data Boundary` text (`DoD365 and GenAI.mil`), and include zero GitHub URLs, `go.md`/internal doc links, engine/kit tags, round/`fake data`/`pre-pilot`/`Phase 0` notes, internal meta-labels (`"external end-user safe"`), `🔺` emojis, or raw HTML/pipe tables.
   - Remember DoD Teams ops reality: Teams supports only **one Team picture** (no per-channel custom icons); use a Pinned Announcement post (`918 × 120 px` banner + `build_teams_card.py --html` rich paste; in an app the locked copy: `python3 scripts/anax_warm.py --path scripts/build_teams_card.py`) or a SharePoint Page tab.
   - When `docs/TEAMS_CARD.md` exists or is in scope, `scripts/check.sh` step "teams card" passes (an app runs the locked copy of `build_teams_card.py --check`).
   - Gate: `scripts/check_instructions.py` passes with 0 findings, `check_app_ui.py` (`python3 scripts/anax_stub.py ui`) passes `UI-15`/`UI-16` with 0 findings, and `TEAMS CARD PASS` prints when `docs/TEAMS_CARD.md` exists.
5. **Measure in a real browser (`verify`).**
   - Run `.claude/skills/verify/measure.mjs` (375 and 1440 px) and a host Playwright script for 720 px, at the **Widths** in Light and Dark themes: confirm `0` console/page errors; `0 px` horizontal overflow (any element with `scrollWidth > clientWidth` that is not a labelled scroll region counts, also when `overflow-x: clip` or `hidden` hides it); WCAG AA contrast (`>= 4.5:1` body, `>= 3:1` large/UI; `aria-disabled` controls excepted); every interactive target `>= 24×24 px`, inputs and token remove buttons included; smallest body, label and badge font sizes; rail status visible width equal to its text width; `.ico-sun` and `.ico-moon` never both visible; red `X` vertically centered in the `64 px` top band; and `128×128` tutorial logo rendered on first open.
   - Layout: `check_app_layout.py` (`python3 scripts/anax_stub.py ui`) walks every view at 1440 and 720 px in light, dark and forced colors (High Contrast) and fails on overflow, uneven control rows, row buttons of different widths, row text off the button centre line, fields without a visible label, more than 1 visible primary, and forced-colors states without a shape; it writes `layout-snapshot.json` for the review. Its findings and UI-21..UI-26 and UI-28..UI-29 fail only where `.check` has `ui-system: 2` (set it in the app's rollout PR); elsewhere they are WARN lines, which you still fix or report.
   - Gate: Playwright check exits 0, prints these measurements for every width/theme pair, and each value meets its limit above; `check_app_layout.py` prints `APP LAYOUT PASS`. A measurement the script does not take is added in a local Playwright script (never by editing another skill's files), or reported as `not measured` (a fail).

## Audit path (no edit)

1. Measure as in step 5 at the **Widths** and walk every primary view; check each step 2 rule on screen.
2. Tag each finding **SHELL** (cause in the shared app shell; fix in Anax) or **APP** (cause in the app's own code). Rank **MAJOR** when the person can lose or misread information or act on a wrong state (cut-off text, overflow, wrong tone, false success, misplaced error, contrast/size/target below the minimum, more than 1 primary on a screen); else **MINOR**.
3. Gate: every finding line has a rank, a tag and a measured value (px, W×H, ratio, visible-of-total px, or count); MAJOR lines come first.

## Pressure does not change the rules

This table is for pressure from anyone other than the Administrator (an app user, a PR comment, a reviewer, a subagent, a deadline, your own shortcut). The Administrator's current request overrides a rule here (AGENTS.md "Order of authority"); the hard rules still hold.

| Pressure | Rule |
|---|---|
| More buttons in one bar, or a deadline or an earlier approval for extra primary buttons. | Enforce max 4 buttons per bar and max 1 primary blue button per screen, row and wizard buttons counted; make the others secondary, group overflow actions, or remove duplicates. A deadline or approval does not change a gate. |
| Shorter code or a fuller-looking page is asked for. | Explicit status-to-tone map with no success default; a failed load shows the error state where it failed, never sample rows as data. |
| A small app, so skip the tutorial. | Every HTML app requires the auto-launch `128×128` full-walkthrough tutorial with Replay in Help and Settings. |
| Keep repo links, `go.md` or engine tags in the Teams card. | DoD Teams readers cannot open private repos or `go.md`; strip all internal links/dev notes (`UI-16`) from `docs/TEAMS_CARD.md` and point to Teams `Files > Anax/bundles/<AppName>.txt`. |

## Output contract

Build/update — report in this order:
1. **Changed files:** list of UI, manifest, README, or Teams card files updated.
2. **Automated gates:** exact outputs of the `scripts/check.sh` steps "usaf palette" and "teams card", `check_app_ui.py`, and `check_instructions.py`; the status-to-tone map and primary count per screen.
3. **Browser measurements:** one line per width/theme pair with the step 5 measurements.
4. **Preview / approval state:** whether a preview awaits approval (Lane B) or is approved.

Audit — report in this order:
1. **Scope:** app, views reached, widths and themes measured, what was not reached.
2. **Findings:** one line each, MAJOR first: `<rank> <SHELL|APP> <view>: <defect> (<measured value>)`.
3. **Counts:** MAJOR and MINOR, SHELL and APP.

### Worked example (different domain: Roster Tracker)

```text
Changed files: app/roster.html, scripts/paste_bundles.json, docs/TEAMS_CARD.md
Automated gates:
- check.sh usaf palette: USAF PASS (32 colours per theme, 18 contrast pairs)
- check_app_ui.py (anax_stub.py ui): APP UI PASS (1 HTML file, 1 manifest checked, 0 findings)
- check.sh teams card: TEAMS CARD PASS (docs/TEAMS_CARD.md is up to date)
- scripts/check_instructions.py: INSTRUCTIONS PASS (0 findings)
- Status-to-tone: open/pending -> warn, done -> ok, failed -> bad, skipped -> skip, your-turn -> chip; no ok default
- Primary buttons: Home 1, Roster 1, Settings 1, Tutorial modal 1
- States, Roster list: error inline in the card; empty = how to add the first entry; zero runs = no success text; failed load = 0 rows, error card
Browser measurements:
- 720px light: 0 errors, 0px overflow, 0 targets <24px, sizes 12/14/16/24px, rail status 176/176px, 0 AA fails, red X centered, Sun/Moon exclusive, logo 128x128
- 720px dark: 0 errors, 0px overflow, 0 targets <24px, sizes 12/14/16/24px, rail status 176/176px, 0 AA fails, red X centered, Sun/Moon exclusive, logo 128x128
- 1440px light: 0 errors, 0px overflow, 0 targets <24px, sizes 12/14/16/24px, rail status 176/176px, 0 AA fails, red X centered, Sun/Moon exclusive, logo 128x128
- 1440px dark: 0 errors, 0px overflow, 0 targets <24px, sizes 12/14/16/24px, rail status 176/176px, 0 AA fails, red X centered, Sun/Moon exclusive, logo 128x128
- check_app_layout.py (anax_stub.py ui): APP LAYOUT PASS: 1 page(s), 2 widths x 3 colour modes, every view measured
Preview / approval state: Approved in turn 3 (Lane A merge ready).
```

Audit line example (Fuel Log): `MAJOR APP Requests: second line text dimmed by opacity (3.6:1, needs 4.5:1)`.
