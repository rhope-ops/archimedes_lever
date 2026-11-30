# Plan: turn and session metrics, skill-load hook, band and pane learning view

Approved by the Administrator: 2026-11-30 ~10:00 CST (question dialogs in session "Kit · Skills, mods and plugins review · 2026-11-30").
Evidence: review doc https://claude.ai/artifact/2UhYe3wd6dWXhNYhwskGxB; baseline https://claude.ai/artifact/FmNHVu5owzV7VwGAycgMbD.

## Decisions (scope: kit, archimedes_plugins, the Administrator's account text)
- S1–S4 approved: a metrics line in turn-summary; `token_log.py --summary`; the session line in the handoff skill; load turn-summary before each summary.
- A approved: a PreToolUse hook blocks a shell slice of a `skills/*/SKILL.md`; AGENTS.md "Skills" default gets `Enforced: a PreToolUse hook blocks a shell slice of a SKILL.md.`
- B approved: the check-in TOKEN LOG line also reports drift between the installed hook's `token_log_repo` and the kit's.
- C approved: account preference line "When a turn reaches 50 API calls, stop: report progress and the remaining steps, then delegate the rest or ask."
- Band: steps from the task list; a better time estimate. Pane: a learning view (numbers next to a baseline, review verdicts and fix rounds, per-turn history, skills with load method, agent briefs with results).
- Drift, shown to the Administrator: S1 names `~/.claude/hooks/token_log.py` (the installed copy), because projects have no `scripts/token_log.py`.

## Steps
| # | Work | Who (model) | Lane | State |
|---|---|---|---|---|
| 1 | Kit: S2, S3, A, B, AGENTS.md line; tests | worker (sonnet), branch claude/sweet-hawking-3k82zj | B | open |
| 2 | Mods: task-progress (steps, ETA), then agents-pane (learning view); tests | worker (sonnet), same branch name in archimedes_plugins | C (UI: preview first) | open |
| 3 | Fresh review of each PR | reviewer (opus) | — | open |
| 4 | Account text: turn-summary skill file and preferences (S1, S4, C) as copy blocks | orchestrator | — | open |
| 5 | Kit release tag so new containers get the hook changes and the `logs` target | the Administrator | — | open |
