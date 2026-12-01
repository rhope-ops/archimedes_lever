# Kit handoff: archimedes_lever

Updated: 2026-12-01 — Kit `24.0.0` (`DEC 1a`/`2a`, `F01`/`F07`). Archive: [2026-11-24](reviews/2026-11-24-kit-handoff-archive.md).

## State

- Kit `24.0.0`: per-SHA cached runner (`~/.cache/archimedes-kit/<sha>/` + `scripts/kit`), 5 reusable workflows + 8-line callers, `toolchain.json`, `.check` presets (`dod`/`web`/`kit`) + leak guard, `<!-- dod -->` `AGENTS.md` stripping, T6/T7 gate (`F01`), `KIT_HOOK_COMMANDS` + cached `ag_setup.sh` (`F07`/`DEC 2a`), and `archimedes-token-log` (preserving PR #299 `tile_check.py`/`tiles.json` and PR #300 `cleanroom`).
- Kit self-tests and kit-only utilities dropped from consumer `COPY_FILES`.

## Next

- Merge PR, tag `v24.0.0`, and roll out Waves 2–3 (`anax`, `ion`, `kanon`, `schima`, `archon`, `SPAR`, `36-3003.Z`, `65-601.Z`).
