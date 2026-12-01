# App tile guard: fleet debt at kit 23.0.0 (2026-12-01)

debt-check: e7985316b440

New check: `scripts/tile_check.py` (step "app tiles" of `scripts/check.sh`). Briefs for each repo: [2026-12-01-app-tile-audit.md](2026-12-01-app-tile-audit.md).

The Administrator chose "Tile map + check" (dialog, 2026-12-01). `scripts/tile_check.py` was run on a copy of each repo's
main (with docs/brand/tiles.json and the script copied in, as a sync does). Each finding below fails the project's
check.sh "app tiles" step after the 23.0.0 sync until it is fixed.

| Repo (head) | Findings | Fixed by |
|---|---|---|
| anax (21b7414) | docs/engine.md names rho-app-dark.svg and rho-app-light.svg | Anax brief: also change docs/engine.md to the role names |
| kanon (fccbbbe) | assets/logo/90161Z-app-dark.svg and 90161Z-app-light.svg (old mark name and old mapping); scripts/logo_png.py names them | Kanon brief below |
| ion (4851174) | missing gamma-app-element-blue.svg | Ion brief |
| schima (b4b9a4d) | missing sigma-app-element-blue.svg, sigma-app-hc-black.svg | Schima brief |
| archon (ad07ccb) | missing alpha-app-element-blue.svg, alpha-app-hc-black.svg | Archon brief |
| sofos-source (2fc552a) | 2 retired files, 4 missing tiles, 2 files name retired tiles | Sofos prompt |
| icf-source (c4f2384) | 2 retired files, 4 missing tiles, 3 files name retired tiles (also docs/product/ui.md) | ICF prompt |

Done for each repo: after the kit 23.0.0 sync, `python3 scripts/tile_check.py` prints TILES PASS.

## Kanon brief

```
Remove the old Kanon tiles. The kit's app tile check (kit 23.0.0, scripts/tile_check.py) fails on them.

Findings: assets/logo/90161Z-app-dark.svg and assets/logo/90161Z-app-light.svg (the old mark name and the old light/dark mapping) and their render files; scripts/logo_png.py names them.
Rule: kit docs/brand/marks/marks.json "tiles": icon = delta-app-element-blue (32 px and up), icon_small and dark = delta-app-blue, light = delta-app-white, contrast = delta-app-hc-black. The delta tiles in assets/logo/ already match the kit.

Steps:
1. Find what still uses the 90161Z-app-* files (scripts/logo_png.py and its outputs). Change it to the delta tiles above.
2. Remove assets/logo/90161Z-app-dark.svg, 90161Z-app-light.svg and their .render.json files.
3. After the kit 23.0.0 sync, run python3 scripts/tile_check.py: it must print TILES PASS. Run scripts/check.sh.
```
