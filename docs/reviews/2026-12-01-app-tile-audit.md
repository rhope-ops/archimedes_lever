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

## Fix (open, needs the Administrator)

1. Rebuild `<mark>-svg.zip` (12 SVGs) and `<mark>-png.zip` (64 PNGs) for rho, delta, sigma, gamma and epsilon from the kit,
   the same layout as the 12-01 alpha and core zips; upload 12 files to the 6 folders above.
2. Old zips: 12 project zips + 1 old Core pair (14 files) go to Superseded by hand.
3. Repos: give each app session the missing file names above; Sofos and ICF take the v3 set into docs/brand/.
