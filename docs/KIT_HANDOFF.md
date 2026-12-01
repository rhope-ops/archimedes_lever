# Kit handoff: archimedes_lever

Updated: 2026-12-01: Kit `23.0.0` (`FLEET-MASTER-PLAN-v6.md`, `DEC 1a`/`2a`, `F01`/`F07`). Archive: [2026-11-24 archive](reviews/2026-11-24-kit-handoff-archive.md).

## State

- Kit `23.0.0`: 6-layer centralization — per-SHA cached runner (`~/.cache/archimedes-kit/<sha>/` + `scripts/kit` shim), 5 reusable `workflow_call` workflows + 8-line callers, `toolchain.json`, `.check` presets (`dod`/`web`/`kit`) + kit-path leak guard, `<!-- dod -->` conditional `AGENTS.md` stripping + lean `## Defaults` (< 4,800 tok), restored T6/T7 decisions gate (`F01`), and `KIT_HOOK_COMMANDS` + cached `ag_setup.sh` (`F07`/`DEC 2a`).
- Dropped 9 kit self-tests and 6 kit-only utilities from consumer `COPY_FILES`; exposed `archimedes-token-log` in `archimedes-kit`.

## Next

- After PR review and merge, tag `v23.0.0` on `origin/main` and roll out Waves 2–3 (`anax`, `ion`, `kanon`, `schima`, `archon`, `SPAR`, `36-3003.Z`, `65-601.Z`).
