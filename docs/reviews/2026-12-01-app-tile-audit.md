# App tile audit: Drive Brand zips and app repos (2026-12-01)

Request: the blue/yellow and blue/white app tiles are not in the Drive Brand folders; Sofos cannot find the right icons.
Listed 2026-12-01 ~09:50 America/Chicago. Kit source: `docs/brand/marks/<mark>/` on origin/main 5acf23e.
Rule for which tile to use: docs/DECISIONS.md "App logos v3" (2026-11-30) and the `scripts/marks.py` header.

Tile names (kit): `app-element-blue` = blue tile, yellow element (#00308F, #FFCD00): default app icon at 32 px and up.
`app-blue` = blue tile, white letter: 16 and 24 px icons and the dark-mode band. `app-white` = white tile, blue letter:
the light-mode band. `app-element-white`, `app-hc-black`, `app-hc-white` complete the set. `app-cream` is retired.

## Correction: header tiles (2026-12-01, ~11:15 America/Chicago)

The Administrator: "APP-ELEMENT-BLUE: DARK MODE / APP-ELEMENT-WHITE: LIGHT MODE". The dark-mode and light-mode band or
header tile is the ELEMENT tile (the letter with its element), not the plain letter tile. The prompts and briefs below
that name `app-blue` for dark mode or `app-white` for light mode are wrong on that point and superseded. The roles are
in `docs/brand/marks/marks.json` "tiles": icon and dark = app-element-blue; light = app-element-white; icon_small (16 and
24 px) = app-blue; contrast theme = app-hc-black / app-hc-white.

## Drive Brand zips (downloaded and opened)

| Folder | Zips (date) | Tiles inside | Matches kit |
|---|---|---|---|
| Anax/Brand | rho-svg, rho-png (11-30) | app-blue, app-cream | No: app-blue differs; cream retired |
| Kanon/Brand | delta-svg, delta-png (11-30) | app-blue, app-cream | No: app-blue differs |
| Schima/Brand | sigma-svg, sigma-png (11-30) | app-blue, app-cream | No: all 8 SVGs differ |
| Ion/Brand | gamma-svg, gamma-png (11-30) | app-blue, app-cream | No: app-blue and both small marks differ |
| ICF/Brand | epsilon-svg, epsilon-png (11-30) | app-blue, app-cream | No: app-blue differs |
| Sofos/Brand | epsilon-svg, epsilon-png (11-30) | app-blue, app-cream | No: app-blue differs |
| Archimedes_Lever/Brand | core-svg, core-png (12-01) + old pair (11-30) | full v3 set (6 tiles) | Yes (new pair) |
| Archon/Brand | alpha-svg, alpha-png (12-01) | full v3 set (6 tiles) | Yes |

Cause: the 6 project zips were built from the 2026-11-30 dry run (8 SVGs with app-blue and app-cream), before
"App logos v3" retired cream and added the element and white tiles. They were not rebuilt. The 12 old zips and the old
Core pair cannot be moved or renamed by the Drive connector (canEdit, canMove and canTrash false).

## App repos (tile files against the kit)

| Repo | Tile files | Missing from v3 |
|---|---|---|
| anax | blue, white, element-blue, hc-black (all match kit) | hc-white file (referenced 2 times) |
| kanon | full v3 set (match kit) + legacy 90161Z-app-dark/light | none |
| ion | blue, white, hc-black, hc-white (match kit) | element-blue |
| schima | blue, white (match kit) | element-blue; hc-black, hc-white (referenced) |
| archon | blue, white (match kit) | element-blue |
| sofos-source | docs/brand/epsilon-app-dark.svg, epsilon-app-light.svg (cream, retired) | the whole v3 set |
| icf-source | the same 2 old files | the whole v3 set |

Sofos-source header mark: `site/styles/30-components.css` and `site/tests/cosmic-theme.test.mjs` still name the cream tile
for the light theme (2026-11-30 mapping).

## Fix

Approval: the Administrator's dialog answers, 2026-12-01: "Yes, upload 12", "Same names; you move old", and for the
repos "give me a prompt for both. they're being handled in AG now". Tile use, in the Administrator's words: "the tile
with a WHITE letter is for the dark mode background and the default on taskbar/shortcuts. the tile with a BLUE letter
is for light mode." (Logo Studies › App logos; matches App logos v3: element-blue at 32 px and up, blue at 16 and 24 px.)

1. Done 2026-12-01 ~09:59 America/Chicago: `scripts/marks.py --check` PASS; `scripts/marks.py --png` rendered 448 PNGs;
   recipe test: the rebuilt alpha and core zips match the 12-01 Drive copies (names, flat layout, SVG bytes; 12/12, 64/64).
   Uploaded 12 zips (rho, delta, sigma, gamma to their folders; epsilon to ICF and Sofos). Each has 12 SVGs or 64 PNGs,
   6 tile kinds, app-element-blue and app-white, no cream. Drive sizes match the local files; the Sofos epsilon-svg.zip
   was downloaded again and its SHA-256 matches.
2. Open (the Administrator, by hand): move the 12 old 11-30 project zips and the old 11-30 Core pair to each folder's
   Superseded folder. Each folder now holds 2 files of each name; the old copy is the one dated 30 Nov.
3. Open: the Sofos and ICF prompts below run in AG. Ion, Schima, Archon and Anax gaps (table above) go to their sessions.

## Prompt for the Sofos session (AG)

```
Replace the Sofos app tiles with the v3 Epsilon tiles from the kit. The cream tile is retired.

Source (public): https://github.com/rhope-ops/archimedes_lever/tree/main/docs/brand/marks/epsilon
Also in Drive: Sofos › Brand › epsilon-svg.zip and epsilon-png.zip (the copies dated 1 Dec 2026).

Use:
- Dark theme header and the 16 and 24 px icons: epsilon-app-blue.svg (white letter on USAF blue).
- Light theme header: epsilon-app-white.svg (blue letter on white).
- Default icon at 32 px and up (favicon, taskbar, shortcuts): epsilon-app-element-blue.svg (white letter, yellow element on blue).
- Windows contrast theme (forced-colors): epsilon-app-hc-black.svg and epsilon-app-hc-white.svg.
Rule: docs/DECISIONS.md "App logos v3" in rhope-ops/archimedes_lever (the Administrator, 2026-11-30).

Steps:
1. Copy the 6 epsilon-app-*.svg files byte for byte into docs/brand/. Remove docs/brand/epsilon-app-light.svg (cream) and docs/brand/epsilon-app-dark.svg.
2. Change the header mark in site/styles/30-components.css and its test in site/tests/cosmic-theme.test.mjs to the mapping above.
3. Change the favicon in the site build to epsilon-app-element-blue.svg.
4. Rebuild site/dist, run scripts/check.sh, and show a light and a dark screenshot in the pull request.
This is a UI change: show the Administrator the preview before the merge.
```

## Prompt for the ICF session (AG)

```
Replace the ICF app tiles with the v3 Epsilon tiles from the kit. The cream tile is retired.

Source (public): https://github.com/rhope-ops/archimedes_lever/tree/main/docs/brand/marks/epsilon
Also in Drive: ICF › Brand › epsilon-svg.zip and epsilon-png.zip (the copies dated 1 Dec 2026).

Use:
- Dark theme header and the 16 and 24 px icons: epsilon-app-blue.svg (white letter on USAF blue).
- Light theme header: epsilon-app-white.svg (blue letter on white).
- Default icon at 32 px and up (favicon, taskbar, shortcuts): epsilon-app-element-blue.svg (white letter, yellow element on blue).
- Windows contrast theme (forced-colors): epsilon-app-hc-black.svg and epsilon-app-hc-white.svg.
Rule: docs/DECISIONS.md "App logos v3" in rhope-ops/archimedes_lever (the Administrator, 2026-11-30).

Steps:
1. Copy the 6 epsilon-app-*.svg files byte for byte into docs/brand/. Remove docs/brand/epsilon-app-light.svg (cream) and docs/brand/epsilon-app-dark.svg.
2. Find every place that names epsilon-app-light or epsilon-app-dark (styles, tests, build scripts) and change it to the mapping above.
3. Change the favicon in the site build to epsilon-app-element-blue.svg.
4. Rebuild the site, run scripts/check.sh, and show a light and a dark screenshot in the pull request.
This is a UI change: show the Administrator the preview before the merge.
```

## Correction (2026-12-01, ~10:40 America/Chicago)

The Administrator: "why do you keep saying the tiles are missing? they're in the Logo Studies page. Archon is the only
one that needs its tiles and i've approved that one for final implementation." The "missing" rows in the repo table above
mean only that a repo does not hold a copy of that file; the tiles exist in the kit and on Logo Studies. The Ion and
Schima briefs below are withdrawn. Archon gets its tiles in this session; the Anax engine finding stays open for the
Administrator.

## Briefs for the Anax, Ion, Schima and Archon sessions (2026-12-01)

Finding (code reading of rhope-ops/anax 21b7414, not run): the Anax engine takes only `logo` and `logoDark` from an app
bundle (`engine/anax_build.py:924`). For an app's own icon files, `engine/ps/03-files.ps1:222-223` uses the `logo` shapes
(the light-mode `app-white` tile, blue letter) at 16, 24, 32, 48 and 256 px. The rule wants the white-letter tiles there.
Anax itself is right (`engine/window.json`: logo = white, logoDark = blue, logoIcon = element-blue, logoMark = hc-black).
Order: Anax first; Ion, Schima and Archon after the Anax engine release that reads the new keys.

### Anax

```
Let an app bundle set its own taskbar icon and contrast mark, as Anax does for itself.

Rule (the Administrator, 2026-12-01, and kit docs/DECISIONS.md "App logos v3"): the tile with a WHITE letter is the dark-mode tile and the default icon on the taskbar and shortcuts (<mark>-app-element-blue at 32 px and up, <mark>-app-blue at 16 and 24 px). The tile with a BLUE letter (<mark>-app-white) is the light-mode tile only.

Defect: engine/anax_build.py:924 reads only logo and logoDark from an app bundle. engine/ps/03-files.ps1:222-223 then uses the app's logo shapes (the light-mode tile) for the icon files at 16, 24, 32, 48 and 256 px. Ion, Schima and Archon get a blue-letter taskbar icon.

Steps:
1. Accept two more app keys, logoIcon and logoMark, with the same checks as logo and logoDark (SVG masters, drawn at run time).
2. Icon files for an app: 16 and 24 px from logoDark; 32, 48 and 256 px from logoIcon. If an app has no logoIcon, use logoDark (never logo).
3. Contrast theme for an app: use its logoMark when set, else the current behaviour.
4. Add a test that builds an app bundle with all 4 keys and checks which shapes each icon size uses.
5. Release a new engine version and name it in the pull request, so Ion, Schima and Archon can move their lock to it.
6. docs/engine.md names rho-app-dark.svg and rho-app-light.svg (retired names): change them to rho-app-blue.svg (dark) and rho-app-white.svg (light). After the kit 23.0.0 sync, python3 scripts/tile_check.py must print TILES PASS.
This changes what users see: show the Administrator the icons at 16, 32 and 256 px before the merge.
```

### Ion

```
Add the missing v3 Gamma tile and use it as the taskbar icon after the Anax engine release that reads logoIcon and logoMark.

Source (public): https://github.com/rhope-ops/archimedes_lever/tree/main/docs/brand/marks/gamma (also Drive: Ion › Brand › gamma-svg.zip, dated 1 Dec 2026).
Rule: white-letter tiles = dark mode and the default icon (gamma-app-element-blue at 32 px and up, gamma-app-blue at 16 and 24 px); gamma-app-white = light mode only (kit docs/DECISIONS.md "App logos v3"; the Administrator, 2026-12-01).

Steps:
1. Copy gamma-app-element-blue.svg byte for byte into assets/. The other 5 gamma tiles there already match the kit.
2. After Anax releases the engine with logoIcon and logoMark: move scripts/anax.lock.json to that release.
3. In scripts/paste_bundles.json, paste_bundles_audit.json and paste_bundles_round.json add "logoIcon": "assets/gamma-app-element-blue.svg" and "logoMark": "assets/gamma-app-hc-black.svg". Keep logo (white) and logoDark (blue).
4. Rebuild the bundles, run scripts/check.sh, and show the taskbar icon in the pull request.
```

### Schima

```
Add the missing v3 Sigma tiles and use them after the Anax engine release that reads logoIcon and logoMark.

Source (public): https://github.com/rhope-ops/archimedes_lever/tree/main/docs/brand/marks/sigma (also Drive: Schima › Brand › sigma-svg.zip, dated 1 Dec 2026).
Rule: white-letter tiles = dark mode and the default icon (sigma-app-element-blue at 32 px and up, sigma-app-blue at 16 and 24 px); sigma-app-white = light mode only (kit docs/DECISIONS.md "App logos v3" and "High contrast"; the Administrator, 2026-12-01).

Steps:
1. Copy sigma-app-element-blue.svg, sigma-app-hc-black.svg and sigma-app-hc-white.svg byte for byte into docs/assets/logo/. sigma-app-blue.svg and sigma-app-white.svg there already match the kit.
2. Check each place in the repo that names sigma-app-hc-black or sigma-app-hc-white: it must point to these files.
3. After Anax releases the engine with logoIcon and logoMark: move scripts/anax.lock.json to that release.
4. In scripts/paste_bundles.json add "logoIcon": "docs/assets/logo/sigma-app-element-blue.svg" and "logoMark": "docs/assets/logo/sigma-app-hc-black.svg". Keep logo (white) and logoDark (blue).
5. Rebuild the bundles, run scripts/check.sh, and show the taskbar icon in the pull request.
```

### Archon

```
Add the missing v3 Alpha tiles and use them after the Anax engine release that reads logoIcon and logoMark.

Source (public): https://github.com/rhope-ops/archimedes_lever/tree/main/docs/brand/marks/alpha (also Drive: Archon › Brand › alpha-svg.zip, dated 1 Dec 2026).
Rule: white-letter tiles = dark mode and the default icon (alpha-app-element-blue at 32 px and up, alpha-app-blue at 16 and 24 px); alpha-app-white = light mode only (kit docs/DECISIONS.md "App logos v3" and "High contrast"; the Administrator, 2026-12-01).

Steps:
1. Copy alpha-app-element-blue.svg, alpha-app-hc-black.svg and alpha-app-hc-white.svg byte for byte into docs/assets/logo/. alpha-app-blue.svg and alpha-app-white.svg there already match the kit.
2. After Anax releases the engine with logoIcon and logoMark: move scripts/anax.lock.json to that release.
3. In scripts/paste_bundles.json add "logoIcon": "docs/assets/logo/alpha-app-element-blue.svg" and "logoMark": "docs/assets/logo/alpha-app-hc-black.svg". Keep logo (white) and logoDark (blue).
4. Rebuild the bundles, run scripts/check.sh, and show the taskbar icon in the pull request.
```

## Kit guard (kit 23.0.0)

The Administrator chose "Tile map + check" (dialog, 2026-12-01). Fleet debt and fix plan (Kanon's legacy 90161Z-app-dark/light files are not a kit mark, so the check leaves them as they are):
[2026-12-01-app-tile-debt.md](archive-index.md#2026-12-01-app-tile-debt-md).
