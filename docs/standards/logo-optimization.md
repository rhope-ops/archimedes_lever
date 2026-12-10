# Logo optimization standard

How every kit logo, favicon and tile SVG is stored and shipped (the Administrator, 2026-12-08). Goal: the smallest file that looks the same, saved once at the source, so no build step has to trim it again.

## Rules

1. **Optimize at the source.** The Fulcrum masters (`docs/brand/marks/<mark>/<mark>-fulcrum.svg`) are saved optimized. Run `python3 scripts/marks.py --optimize`, then `--write`, then `python3 scripts/tile_check.py --write`.
2. **Vertex tolerance 0.05.** A polyline vertex that lies within 0.05 units of the line between its kept neighbours is dropped. The view box is 512 units, so 0.05 is 0.0125 px at 128 px.
3. **One decimal.** Path, point and position numbers keep one decimal (paths are rounded, other geometry attributes are cut after the first decimal) (0.1 unit is 0.025 px at 128 px). `transform` factors keep every decimal.
4. **Only straight lines.** Only paths made of absolute `M`, `L` and `Z` are trimmed. Curves, arcs and relative commands stay as drawn.
5. **Fixed point.** The trim repeats until the text no longer changes (two passes for every kit mark). A second run changes nothing, so `scripts/build_app_html.py` only trims a mark that was not saved optimized (a safety net).
6. **Size budget.** One file may not exceed: full marks (fulcrum, usaf, usaf-light, black, white) 70,000 bytes; `app-element-*` tiles 32,000 bytes; small marks, plain letter tiles and contrast tiles 4,000 bytes. The budgets are in `docs/brand/marks/marks.json` (`size_budget`); `python3 scripts/marks.py --check` fails above them, and fails when a master is not optimized.
7. **No embedded images.** App HTML uses an inline SVG, never a base64 image. Check `UI-17` fails the build for a base64 data-URI over 20 KB (`docs/standards/app-ui-standard.md`).
8. **Same look.** Before a change to a mark or to this standard is merged, render old and new at 40, 128 and 512 px and attach one before/after preview. Pass: the only differences are one-pixel edge pixels (2026-12-08: at most 0.7 % of the pixels of any mark at 512 px differ by more than 16 levels, none visibly).

## Result (2026-12-08)

| Kit folder | Before | After |
|---|---|---|
| `docs/brand/marks/` (91 SVG files) | 2.8 MB | 1.4 MB |
| Gamma `usaf` tile (Ion, inline) | 84,155 bytes | 18,106 bytes |
| Sigma `usaf` tile (Schima) | 66,330 bytes | 13,884 bytes |
| Alpha `usaf` tile (Archon) | 36,199 bytes | 27,035 bytes |
| Delta `usaf` tile (Kanon) | 38,517 bytes | 36,865 bytes |
| Core `usaf` mark (kit family set) | 157,240 bytes | 67,174 bytes |

## Where the standard is enforced

- `scripts/svg_optimize.py`: `optimize_svg()` for the kit mark tools. `scripts/marks.py` and `alpha_master.py` call it, so the masters and the derived files use the rule.
- `scripts/build_app_html.py`: its own copy of `optimize_svg()` for the inline app logo, because the builder moves to Anax (Phase 2 of `docs/plans/2026-12-10-unify-shell-in-anax.md`). `python3 scripts/svg_optimize.py --test` proves that the two copies give the same result for every kit mark.
- `scripts/marks.py --check` (in `scripts/check.sh`, "generated marks"): derived files current, masters optimized, budgets kept.
- `scripts/tile_check.py`: each app holds the kit's tile bytes (SHA-256 in `docs/brand/tiles.json`).
