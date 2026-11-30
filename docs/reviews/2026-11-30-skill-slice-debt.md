# Fleet debt: skill-slice guard, --summary, TOKEN LOG DRIFT (2026-11-30)

Changes (and the `selftest skill_slice_guard` and `selftest synced_hooks` lines in scripts/check.sh, and the two guard files in `COPY_FILES`): AGENTS.md "Skills" gets the sentence `Enforced: a PreToolUse hook blocks a shell slice of a SKILL.md.`; new PreToolUse hook `scripts/skill_slice_guard.py` (Bash only); `scripts/token_log.py --summary`; a TOKEN LOG DRIFT line in `scripts/session_checkin.sh`. Plan: [2026-11-30-metrics-plan.md](2026-11-30-metrics-plan.md).

Measured on 2026-11-30 on each local clone (search of instruction files for a shell slice of a SKILL.md; the guard acts only on an agent's Bash tool call, so scripts and CI are not affected):

| Repo | Fails today | Fix plan |
|---|---|---|
| archimedes_lever | nothing | none |
| anax | nothing | none; gets the hook with the next kit sync |
| ion | nothing | none; sync held by the Administrator (overhaul plan step 5) |
| kanon | nothing | none; gets the hook with the next kit sync |
| schima | nothing | none; gets the hook with the next kit sync |

Sync: projects get `scripts/skill_slice_guard.py` and its test by sync (`COPY_FILES` of scripts/sync_baseline.py), and the settings entry runs only when the script exists (`[ -f ... ] || exit 0`, no `|| exit 2`; the guard allows the command on any error). A project that has the entry but not yet the script is not blocked. The guard imports nothing from the kit (a project has no token_log.py). A simple command that writes (`sed -i` or `--in-place` with sed, `>`, `>>`, `<<`), a `git` command and the body of a here-document are not blocked; the other simple commands of the same line are checked (`git status && sed -n 1,80p …/SKILL.md` is blocked; `grep -i` is a read). `scripts/synced_hooks_test.py` runs every hook command in a synced project.

Behavior change: last week 87 of 174 skill loads (50%) were shell slices (token log, 2026-11-23 to 2026-11-30). After the sync those calls are blocked and the agent loads the skill with the Skill tool; expect more tokens per skill load and no missed steps.

TOKEN LOG DRIFT: prints in every repo whose installed hook names another log repo than its own kit.config.json. Today every new container installs `rhope-ops/token-logs` from the newest kit release tag, so the line prints until the Administrator publishes a kit release tag with `rhope-ops/logs`.

Preview guard (`scripts/preview_guard.py`, a PreToolUse hook on SendUserFile; the two files in `COPY_FILES`; a `selftest preview_guard` line in scripts/check.sh; a line in the delegate skill "Brief"): blocks a .txt, .md or .log file that is a preview (name has preview or mockup, or 3 or more lines of box-drawing characters). Fails today: nothing in any fleet repo (it acts only on an agent's SendUserFile call; the entry runs only when the script exists, and the guard allows on any error). Projects get it with the next kit sync.

Reviewer report (`.claude/agents/reviewer.md`, synced to projects): the report ends with one line `VERDICT: MAJOR <n> · MINOR <m>` (the Administrator's dialog answer, 2026-11-30, docs/DECISIONS.md). Fails today: nothing in any fleet repo (no check reads the line; a repo's copy of the file changes with the next kit sync).

debt-check: 334ef526af0b
