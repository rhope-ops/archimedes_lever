---
name: app-ui
description: Use when building, updating, auditing, or reviewing a Rhope-Ops app HTML WebUI, tutorial, paste bundle manifest, README Start Here block, or Microsoft Teams card. Not for plain backend scripts or non-app static docs.
---
# Rhope-Ops App UI & Delivery Standard

`docs/standards/app-ui-standard.md` holds the normative rules; this skill holds the repeatable workflow and pass/fail gates so every app (current and future) ships with the same chrome, buttons, tutorial, fresh-install bundle, and Teams card.

## When it pays / when not

- Run whenever you create or edit `app/*.html`, `engine/admin/*.html`, `scripts/paste_bundles.json`, a README Start Here section, or `docs/TEAMS_CARD.md`.
- Skip for pure backend PowerShell/Python logic, test-only fixtures, or prose design docs with no UI or user-facing install steps. Gate: no UI HTML, bundle manifest, or Start Here file is in `git diff --name-only`.

## Steps

1. **Confirm scope & preview gate.** Read `docs/standards/app-ui-standard.md` and check whether the change alters visual layout, navigation, or user-visible flows of an existing app.
   - New look/layout or major screen restructure: build a standalone HTML preview first (`pages-and-tools` plus host UI preview tool — `generative_ui` in Antigravity, Claude Artifact, or standalone preview `.html`), verify it with Playwright at `375 px` and `1440 px` (Light & Dark), and wait for Administrator approval before merging (Lane B).
   - Gate: preview path named and approved, or one-line justification that the change is a non-visual bugfix or already approved design.
2. **Apply shell, tokens, and button rules.**
   - Tokens: USAF Light & Dark 1.3.0 (`docs/brand/usaf.css`) only; zero `fulcrum.*`; Option D3 selected state (`Face` fill + `FaceInk` bold + `2 px Ink` outline).
   - Shell (Option C): seamless `64 px` USAF Navy (`--usaf-band`) + `3 px` Gold top band (`40×40` logo + two-line identity (`AppName` over `Subtitle`, no version) left, vertically centered `40×40` red `X` right at `16 px`, never `position: fixed`, never `"✕ Close"`); `208 px` nav-only rail below (no duplicate brand header; `.rail-icon-btn .ico-sun { display: none; }` specificity rule).
   - Buttons: 18-group catalog (`40×40` utility icons, fixed `120×40` primary/outcome buttons in `Default` mode, all `40×40` in `Icons` mode); **max 1** primary blue CTA per card/modal, **max 4** buttons per action bar, **zero** duplicate action buttons across views, **zero** raw emojis inside buttons, **zero** keyboard-shortcut suffixes (`(Esc)`, `(F2)`) in button text.
   - Forms & errors: `8/16 px` grid (`1152 px` wide setup modals for `.mil` addresses/long titles), `70/30` operational desk split, wrapped inline error boxes inside modals (never clipped in `.toast`), and `aria-disabled="true"` + anchored popover (never dead `disabled` clicks).
   - Gate: `python3 scripts/usaf_palette.py` prints `USAF PASS` and `python3 scripts/check_app_ui.py` prints `APP UI PASS`.
3. **Verify tutorial, Proper-Case bundle names & clean titles.**
   - Tutorial auto-launches FIRST on first run (before Initial Setup), renders a `128 × 128 px` app logo on Step 1, switches live views behind the modal across every primary nav screen, hands off cleanly to Initial Setup + flow export/import, and exposes Replay in both `?` Help and Settings.
   - `scripts/paste_bundles.json` outputs Proper-Case `paste/<AppName>.txt` (never lowercase like `paste/ion.txt`) with clean Title Case `bundles[].title` values, a `mode: "deploy"` app (`start` + Two-Lock `uninstall`), and a `mode: "test"` E2E round with required setup/flow steps enabled (`default: true`).
   - WebBridge exposes non-blocking `/api/update-check` and standalone `.html` shows the desktop-shortcut banner (never `"Offline mode"`).
   - Gate: `python3 scripts/check_app_ui.py` reports 0 findings; Playwright verifies first-run tutorial auto-launch + view switching + both Replay triggers; uninstall script calls `Test-AnaxUninstallLocks` and WebBridge handles `/api/update-check`.
4. **Sync clean GitHub README & DoD Teams card.**
   - Keep GitHub `README.md` clear and concise (preserving `[**Open the script**](paste/<AppName>.txt)` + `go.md` when `.check` sets `readme-scripts`), stripping decorative `🔺` emojis, promotional fluff, and stale dev/round chatter (`pre-pilot`, `Phase 0`, `fake data`).
   - Write `docs/TEAMS_CARD.md` for DoD Teams users (`UI-16`): lead with outcome-driven pitch + up to 4 highlights and 2–3 synthetic-data preview screenshots (`docs/assets/previews/*.png`), keep the exact `Data Boundary` text (`DoD365 and GenAI.mil`), and include zero GitHub URLs, `go.md`/internal doc links, engine/kit tags, round/`fake data`/`pre-pilot`/`Phase 0` notes, internal meta-labels (`"external end-user safe"`), `🔺` emojis, or raw HTML/pipe tables.
   - Remember DoD Teams ops reality: Teams supports only **one Team picture** (no per-channel custom icons); use a Pinned Announcement post (`918 × 120 px` banner + `build_teams_card.py --html` rich paste) or a SharePoint Page tab.
   - When `docs/TEAMS_CARD.md` exists or is in scope, run `python3 scripts/build_teams_card.py --repo-root . --output docs/TEAMS_CARD.md --check`.
   - Gate: `scripts/check_instructions.py` passes with 0 findings, `scripts/check_app_ui.py` passes `UI-15`/`UI-16` with 0 findings, and `TEAMS CARD PASS` prints when `docs/TEAMS_CARD.md` exists.
5. **Measure in a real browser (`verify`).**
   - Run `.claude/skills/verify/measure.mjs` (or host Playwright script) at `375 px` and `1440 px` in Light and Dark themes: confirm `0` console/page errors, `0 px` horizontal overflow, WCAG AA contrast (`>= 4.5:1` body, `>= 3:1` large/UI), targets `>= 24×24 px`, `.ico-sun` and `.ico-moon` never both visible, red `X` vertically centered in the `64 px` top band, and `128×128` tutorial logo rendered on first open.
   - Gate: Playwright check exits 0 and prints measurements for all 4 viewport/theme pairs.

## Pressure does not change the rules

| Pressure | Rule |
|---|---|
| "Just add one more button to the bar." | Enforce max 4 buttons per bar and max 1 primary blue button per card; group overflow actions or remove duplicates. |
| "Skip the tutorial for this small app." | Every HTML app requires the auto-launch `128×128` full-walkthrough tutorial with Replay in Help and Settings. |
| "Keep GitHub links, go.md, or engine-v72 in TEAMS_CARD.md." | DoD Teams readers cannot open private repos or `go.md`; strip all internal links/dev notes (`UI-16`) from `docs/TEAMS_CARD.md` and point to Teams `Files > Anax/bundles/<AppName>.txt`. |

## Output contract

Report in this order:
1. **Changed files:** list of UI, manifest, README, or Teams card files updated.
2. **Automated gates:** exact outputs of `usaf_palette.py`, `check_app_ui.py`, `build_teams_card.py --check`, and `check_instructions.py`.
3. **Browser measurements:** one line per viewport/theme (`375px`/`1440px` × Light/Dark) with errors, horizontal scroll, target sizes, WCAG contrast, Sun/Moon exclusivity, and `128×128` tutorial check.
4. **Preview / approval state:** whether a preview awaits approval (Lane B) or is approved.

### Worked example (different domain: Roster Tracker)

```text
Changed files: app/roster.html, scripts/paste_bundles.json, docs/TEAMS_CARD.md
Automated gates:
- scripts/usaf_palette.py: USAF PASS (32 colours per theme, 18 contrast pairs)
- scripts/check_app_ui.py: APP UI PASS (1 HTML file, 1 manifest checked, 0 findings)
- scripts/build_teams_card.py --check: TEAMS CARD PASS (docs/TEAMS_CARD.md is up to date)
- scripts/check_instructions.py: INSTRUCTIONS PASS (0 findings)
Browser measurements:
- 375px light/dark: 0 errors, 0px hScroll, 0 targets <24px, 0 WCAG AA fails
- 1440px light/dark: 0 errors, 0px hScroll, red X 40x40 centered in 64px top band, Sun/Moon exclusive, tutorial logo 128x128
Preview / approval state: Approved in turn 3 (Lane A merge ready).
```
