MINOR
Docs-only PR, no reviewer step (DEC 2026-12-16, the Administrator): AGENTS.md Defaults 11 and the deliver skill ("Small change", "Merge lanes"). A PR whose changed files are all `.md` files under `docs/` or `.agents/rules/`, none under `docs/brand/`, `docs/account-skills/`, `docs/templates/` or `docs/rules/`, needs no fresh review. It merges by its lane when CI is green; the guards still run. A change to `AGENTS.md`, `CLAUDE.md` or a skill is never docs-only.
Projects: no action. The kit sync updates AGENTS.md and the skill.
