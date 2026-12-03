MAJOR
- AGENTS.md hard rule "IMMUTABLE NIPR code safety (cannot be changed)" is now "NIPR code safety". It stays a hard rule; "Rule text" governs it like the others (the Administrator, 2026-12-03). Scripts, docs and the round skill name it the same way.
- `.claude/settings.json`: the read allow rules `grep -n *`, `grep -nE *`, `cat -n *` and `jq -r *` are removed again (they could read secrets without a prompt). The allow rules for `scripts/session_checkin.sh` and `python3 scripts/first_use_check.py` match the exact command or the command with arguments only.

Projects: take the new AGENTS.md at the next kit-update. `scripts/sync_merge.py` merges only deny rules, hooks and the sandbox block, so a project's allow list does not change; a project that copied the 4 read rules removes them by hand.
