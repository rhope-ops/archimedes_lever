# Plugin skills: one generic body, one kit section

Source: plan `docs/plans/2026-12-12-fleet-alignment.md` P2.4 item 2, list item 3 (the coordinator, 2026-12-14).

## Scope

Six skills exist in two places: the kit (`.claude/skills/<name>/`) and the archimedes-skills plugin (`rhope-ops/archimedes_plugins`, `archimedes-skills/skills/<name>/`). The six: audit, cleanroom, data-change, delegate, handoff, instructions (`PLUGIN_SKILLS` in `scripts/sync_baseline.py`).

## Rule

- The plugin holds the generic body. It names no kit script and no fleet rule.
- The kit copy is the plugin body plus one kit section at the end. The kit section holds only what a fleet repo needs: kit script names, fleet rules, the Administrator's decisions. Examples: delegate "## Fleet rules", handoff "## Fleet format".
- A sub-file (for example audit `full-audit.md`) has the same split in both places.
- Fleet repos keep the kit copies, because gov-device and Antigravity repos have no plugin. A repo whose lock says `"skills_mode": "plugin"` gets the six from the plugin and the other kit skills from the sync.

## At each kit release

1. For each of the six skills, compare the kit copy without its kit section with the plugin body (`diff`).
2. Copy each generic fix to the other place: a plugin fix into the kit body, a kit fix into the plugin body.
3. Keep fleet text in the kit section only. Move fleet text that you find in the body to the kit section.
4. Record the plugin commit that you compared against in the release notes.

No script does this. If the same drift shows at 2 releases in a row, propose a drift check.
