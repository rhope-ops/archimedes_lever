PATCH
Fleet audit item 7 (docs/plans/2026-12-14-audit-decisions.md): the Antigravity SessionStart hook (`.agents/hooks.json`) now also runs `scripts/first_use_check.py` (its lines show; it gets the hook input) and the skills copy (`scripts/ag_setup.sh --skills-only`: no installs, no network; only its WARN lines show). `ag_setup.sh` stops on an unknown argument. The check-in output stays discarded.
A project must do nothing; the next kit sync brings it.
