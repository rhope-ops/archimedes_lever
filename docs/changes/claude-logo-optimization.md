# MINOR: logo optimization standard (Administrator approval 2026-12-08 15:43 CT)

- Every kit mark (masters, derived tiles, `docs/assets/core-mark.svg`) is saved at vertex tolerance 0.05 and 1 decimal: `docs/brand/marks/` 2.8 MB to 1.4 MB, the Gamma inline tile 84 KB to 18 KB.
- `scripts/build_app_html.py`: new `optimize_svg()` (repeats to a fixed point); the runtime trim is now a no-op on a kit tile.
- `scripts/marks.py`: `--optimize`, size budget per file (`marks.json` `size_budget`), `--check` fails on a master that is not optimized. `alpha_master.py` writes the optimized master.
- New `docs/standards/logo-optimization.md`; `UI-17` text points to it. App tile hashes in `docs/brand/tiles.json` change: each app takes the new tiles with the kit sync.
