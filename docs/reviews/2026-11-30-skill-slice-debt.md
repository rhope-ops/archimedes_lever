# Fleet debt: skill-slice guard, --summary, TOKEN LOG DRIFT (2026-11-30)

Changes (and the `selftest skill_slice_guard` line in scripts/check.sh): AGENTS.md "Skills" gets the sentence `Enforced: a PreToolUse hook blocks a shell slice of a SKILL.md.`; new PreToolUse hook `scripts/skill_slice_guard.py` (Bash only); `scripts/token_log.py --summary`; a TOKEN LOG DRIFT line in `scripts/session_checkin.sh`. Plan: [2026-11-30-metrics-plan.md](2026-11-30-metrics-plan.md).

Measured on 2026-11-30 on each local clone (search of instruction files for a shell slice of a SKILL.md; the guard acts only on an agent's Bash tool call, so scripts and CI are not affected):

| Repo | Fails today | Fix plan |
|---|---|---|
| archimedes_lever | nothing | none |
| anax | nothing | none; gets the hook with the next kit sync |
| ion | nothing | none; sync held by the Administrator (overhaul plan step 5) |
| kanon | nothing | none; gets the hook with the next kit sync |
| schima | nothing | none; gets the hook with the next kit sync |

Behavior change: last week 87 of 174 skill loads (50%) were shell slices (token log, 2026-11-23 to 2026-11-30). After the sync those calls are blocked and the agent loads the skill with the Skill tool; expect more tokens per skill load and no missed steps.

TOKEN LOG DRIFT: prints in every repo whose installed hook names another log repo than its own kit.config.json. Today every new container installs `rhope-ops/token-logs` from the newest kit release tag, so the line prints until the Administrator publishes a kit release tag with `rhope-ops/logs`.

debt-check: 57120a223313
