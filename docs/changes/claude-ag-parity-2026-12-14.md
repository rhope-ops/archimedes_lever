PATCH
Antigravity in a cached-mode project: the `.agents/hooks.json` SessionStart hook now installs the kit scripts as the Claude Code SessionStart hook does (`archimedes-kit --verify`, else `scripts/check.sh --kit-install`; timeout 30 s to 180 s), then runs the check-in.
The PreToolUse guard fails closed while `scripts/agy_pretool_guard.py` is missing: it answers `{"decision":"deny"}` with a one-line reason (exit 0; Antigravity fails open on a non-zero exit). The Stop hook says on stderr that its script is missing and allows the stop, as the Claude Code Stop hook does.
`.agents/rules/powershell-dod365.md`: removed the pointer to a `dod-gov-ps` skill that does not exist; the rule names the `AGENTS.md` rules that hold the guidance.
`scripts/synced_hooks_test.py`: new tests sync the kit into a cached and a tracked project and run the Antigravity hooks, the skills copy of `scripts/ag_setup.sh`, and a check that every path the Antigravity files name exists.
Projects: take the change with the next sync. Nothing else to do.
