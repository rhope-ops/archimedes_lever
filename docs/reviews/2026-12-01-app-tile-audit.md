# App tile audit: Drive Brand zips and app repos (2026-12-01)

Request: the blue/yellow and blue/white app tiles are not in the Drive Brand folders; Sofos cannot find the right icons.
Listed 2026-12-01 ~09:50 America/Chicago. Kit source: `docs/brand/marks/<mark>/` on origin/main 5acf23e.
Rule for which tile to use: docs/DECISIONS.md "App logos v3" (2026-11-30) and the `scripts/marks.py` header.

Tile names (kit): `app-element-blue` = blue tile, yellow element (#00308F, #FFCD00): default app icon at 32 px and up.
`app-blue` = blue tile, white letter: 16 and 24 px icons and the dark-mode band. `app-white` = white tile, blue letter:
the light-mode band. `app-element-white`, `app-hc-black`, `app-hc-white` complete the set. `app-cream` is retired.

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
