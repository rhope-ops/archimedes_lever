# Drive Brand folders: dry run (2026-11-30)

Plan step 3 (docs/reviews/2026-11-30-logo-pass-plan.md). Listed 2026-11-30 ~12:05 America/Chicago with the Drive search
`parentId = <Brand folder>` over the 7 Brand folders: 80 items (7 Superseded folders + 73 files).
The kit (`docs/brand/marks/`) is the single home of the marks; Drive holds a copy for people who need files.

## Writes (52)

| Folder | Move to its Superseded folder, renamed "(superseded, from docs/brand/marks 2026-11-30)" | Upload |
|---|---|---|
| anax/Brand | 15: every `rho-v2.1-*` file (SVG and PNG; fulcrum, notext, usaf, usaf-notext, one-black, one-white) | `rho-svg.zip`, `rho-png.zip` |
| kanon/Brand | 15: every `kanon-delta-N1-*` file | `delta-svg.zip`, `delta-png.zip` |
| schima/Brand | 2: `sigma-app-light.svg`, `sigma-app-dark.svg` (old light/dark mapping) | `sigma-svg.zip`, `sigma-png.zip` |
| core/Brand | 3: `core-fulcrum.svg`, `core-fulcrum-512.png`, `core-fulcrum-1024.png` (Core without σ) | the same 3 names from the current Core, `core-svg.zip`, `core-png.zip` |
| ion/Brand | 0 | `gamma-svg.zip`, `gamma-png.zip` |
| icf/Brand | 0 | `epsilon-svg.zip`, `epsilon-png.zip` |
| sofos/Brand | 0 | `epsilon-svg.zip`, `epsilon-png.zip` |

Totals: 35 moves, 17 uploads. Kept as they are: each `<mark>-fulcrum.svg` and its 512/1024 PNG (they match the kit masters),
the social cards and the description files.

Zip contents: `<mark>-svg.zip` = the 8 SVGs of `docs/brand/marks/<mark>/` (fulcrum, usaf, black, white, small-fulcrum,
small-usaf, app-blue, app-cream); `<mark>-png.zip` = the 32 PNGs of `python3 scripts/marks.py --png` for that mark
(full marks 512 and 1024, small 16–48, tiles 16–512).

Undo: every move is a rename plus a folder change; nothing is deleted.
