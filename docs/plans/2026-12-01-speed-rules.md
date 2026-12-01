# Speed and batch rules: proposal (2026-12-01)

Status: texts 1-6 and 8 approved by the Administrator (question dialog, 2026-12-01: "Approve all but 7"); text 7 declined. Scope: the kit, then every kit-synced repo by kit update.

## Why

The Administrator reported hours and days between rounds, late questions and serial work (session of 2026-12-01). Causes found in the rule text:

| Cause | Where |
|---|---|
| CI speed-ups need a separate request (workflow files are guard files) | AGENTS.md hard rule "Guards and checks"; deliver skill, "Merge lanes" last bullet |
| A complaint is read as "not a request" | PREFERENCES.md "Scope" line 2 (written for rules, read for requests) |
| No rule says to make work or checks faster; the parallel search runs only in an asked audit | audit skill |
| "One worker at a time by default" | delegate skill, "When to delegate" |
| Heavy work (more than 5 agents or a workflow) waits for plan approval | PREFERENCES.md line 52 (change approved 2026-12-01) |
| A turn stops at 50 API calls and waits | PREFERENCES.md line 49 |
| Questions are limited to 3 topics and nothing says to keep working while one is open | AGENTS.md "Decisions" |

## Exact texts

1. AGENTS.md Defaults, new bullet after "Delivery" (first sentence is the Administrator's own text, 2026-12-01):
   - **Batch delivery.** When a task has more than one pull request for the same release, put them on one release branch with one pull request and one check run; start independent workers at the same time; ask every foreseeable question in the first round. Make work and checks as fast as they can be at no cost and with no weaker check (parallel jobs, a split, a cache): when a check, build or round runs over 5 minutes, fix its slowest step in the same task and report the times before and after.
2. AGENTS.md Defaults, "Decisions" (replaces the current line):
   - **Decisions.** Make routine decisions yourself; ask the Administrator (preference format, else 2–4 options, recommendation first) only on content approval, source authority and "The Administrator's approval", and keep doing all work that an open question does not block. A complaint about slow or wasted work is a request to fix it. Record decisions with date and scope in docs/DECISIONS.md; search it and ask before changing an approved design, source or value.
3. AGENTS.md hard rule "Guards and checks", new sentence after the first sentence:
   - A change that only makes checks run faster (parallel jobs, a split, a cache) and runs the same checks at no new cost needs no separate request.
4. deliver skill, "Merge lanes", last bullet (replaces it):
   - A script that `scripts/check.sh`, `scripts/check.local.sh` or a hook runs, and a workflow file, is a guard file: lane B when the Administrator asked for it, or when it only makes checks faster with the same checks at no new cost, and it weakens no guard and widens no access; else lane C.
5. delegate skill, "When to delegate", third bullet (replaces it):
   - Start every independent worker at the same time, each in its own worktree (`isolation: "worktree"`; elsewhere `git worktree add ../<repo>-<topic> -b <branch>`), with files that do not overlap another worker's.
6. PREFERENCES.md line 52 (approved 2026-12-01), the clause after "Outside a repo:":
   - use the lowest model tier that gives the same result; use parallel agents and workflows by default when they make the work or checks faster; state the models, the agent count and the hours in the turn report.
7. PREFERENCES.md line 49 (replaces it):
   - When a turn reaches 50 API calls, post a one-line progress report and continue.
8. PREFERENCES.md "Scope", line 2, add at the end:
   - A complaint about slow or wasted work is a request to fix it, not a rule.

## Rollout

One kit pull request (lane C: hard-rule text; the Administrator's merge approves the texts). No version tag (the Administrator, 2026-12-01: "just merge them"). Then one kit-update pull request in each kit-synced repo, synced from the kit merge commit, all started at the same time.
