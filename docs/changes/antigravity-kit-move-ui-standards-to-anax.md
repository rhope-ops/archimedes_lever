MINOR
Move `docs/standards/app-ui-standard.md` and `docs/standards/app-layout-rules.md` ownership from the kit to Anax (Phase 3 of `docs/plans/2026-12-10-unify-shell-in-anax.md`: the UI shell, the UI checks and the UI standards have one release chain). Update `.claude/skills/app-ui/SKILL.md`, `.claude/skills/verify/SKILL.md`, `.agents/rules/ui-and-html.md`, `AGENTS.md` Default 10, `scripts/sync_baseline.py` (`MOVED_FILES`; a sync of `rhope-ops/anax` does not name the Anax-owned standards and app-shell files as leftovers) and `scripts/new_app.py`.
Release gate: release this kit change only after Anax releases the engine tag that holds `rhope-ops/anax#407`. Before that tag, an app has no locked copy of the standards.
Projects, in this order:
1. Wait for the Anax engine tag that holds `rhope-ops/anax#407`.
2. Relock to that tag: `python3 scripts/anax_stub.py lock <that tag>`. Make sure that `.anax-cache/<commit>/docs/standards/app-ui-standard.md` and `app-layout-rules.md` exist.
3. Then run the kit sync and delete the old copies of `docs/standards/app-ui-standard.md` and `docs/standards/app-layout-rules.md` that it names.
Do not delete before you relock. Anax keeps its own canonical copies; do not delete them in `rhope-ops/anax`.
