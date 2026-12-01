# App tile guard: fleet debt at kit 23.0.0 (2026-12-01)

debt-check: e7985316b440

New check: `scripts/tile_check.py` (step "app tiles" of `scripts/check.sh`). It fails when a file named like a kit tile
(`<mark>-app-<kind>.svg`) is not the kit's tile, or when a file is named, or a text file names, a retired tile of a kit
mark (`<mark>-app-cream`, `-ink`, `-light`, `-dark`). A repo holds only the tiles it uses; the full set is in the kit and
on Logo Studies (the Administrator, 2026-12-01: "why do you keep saying the tiles are missing? they're in the Logo
Studies page"). The first version also failed a repo without every tile of its mark; that part was removed before the merge.

Measured 2026-12-01 ~10:45 America/Chicago: `tile_check.py` run on a copy of each repo's main, with `docs/brand/tiles.json`
and the script copied in, as a sync does.

| Repo (head) | Findings | Fix |
|---|---|---|
| anax (21b7414) | docs/engine.md names rho-app-dark.svg and rho-app-light.svg | this session: change to rho-app-blue (dark) and rho-app-white (light) |
| sofos-source (2fc552a) | docs/brand/epsilon-app-dark.svg and epsilon-app-light.svg (retired) | this session: v3 tiles and the Ion README layout (the Administrator, 2026-12-01) |
| icf-source (c4f2384) | the same 2 files; docs/product/ui.md, site/styles/30-components.css, site/tests/cosmic-theme.test.mjs name them | this session, as Sofos |
| kanon, ion, schima, archon | none | — |

Done for each repo: after the kit 23.0.0 sync, `python3 scripts/tile_check.py` prints TILES PASS.
