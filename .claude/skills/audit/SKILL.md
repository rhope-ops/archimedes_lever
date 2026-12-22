---
name: audit
description: Use when a run is slower than baseline, before adding a baseline or repeated process, on an audit-due signal, or before release.
---

# Slow runs and the full audit

The check-in line AUDIT DUE points here. A `PROJECT.md` beside this skill overrides this file. Two procedures: a slow run (one operation slower than its baseline: read only that section), and the full audit.

## A slow run

A slowdown that nobody looks at grows: agents add steps, and each one seems small. So each repeatable process compares its time with a baseline, and a slowdown starts this section. Warn only: a slowdown never fails a check (the Administrator, 2026-11-16).

### Where times are compared

| Process | Compared | Baseline in `.check.state.json` |
|---|---|---|
| `scripts/check.sh` (full lane) | Wall time and each step | `timings.check.seconds`, `timings.check.steps` |
| `scripts/check.sh --fast` | Each step (its total depends on what changed) | `timings.check.steps` |
| `scripts/session_checkin.sh` | Its run time | `timings.checkin.seconds` |
| Pre-push hook | The content check run | `timings.push-guard.seconds` |

Slower means both: over `max_slowdown` (default +25%) and over `min_slowdown_seconds` (default 0.5 s), per timing. The second limit stops noise on a step of 0.1 s.

### Steps

1. Confirm. Get 3 runs of the slow process. A run the hook makes next counts as one: do not run a lane by hand that the hook runs next. A slowdown in 1 of 3 runs is noise (a shared CPU): say so in the report and stop. `CHECK_SERIAL=1 scripts/check.sh` times each step alone.
2. Find the cause. List what changed since the baseline: `git log --stat <baseline commit>..HEAD -- <files of the slow step>`. Profile the slow step (`time`, `python3 -X importtime`, `python3 -m cProfile -s cumtime`) and name the top 3 costs. Compare with a scratch worktree at the baseline commit (`git worktree add <scratch dir> <commit>`).
3. Fix the cause. A skipped test, a removed check or a raised limit is not a fix.
4. Prove it. Give the median of 3 runs before and after, the command and the machine (cores) in the report.
5. Record a baseline in `.check.state.json`, in the same branch as the fix.

When the cause is spread over many files (layers of small additions), stop and propose the full audit (below) to the Administrator.

### Record a baseline

- Check lanes: run the full lane 3 times and record the median wall time and step timings in `.check.state.json`.
- Commit the change to `.check.state.json`, with the before and after numbers, the 3 run times and the machine (`nproc` cores) in the commit message.
- Record only on a quiet machine: a run while other agents or lanes share the CPU is not a measurement. When a lane gains or loses a step, record its baseline again in the same pull request.
- A new baseline after a fix, or for a new step, is routine. A slower baseline with no fix (accepting the cost) needs the Administrator's approval: put it under Suggest in the end-of-turn summary, with the numbers.

### Time a new repeatable process

- A command people or hooks run: add a timing with its `cmd` to `timings` in `.check.state.json`, then record it.
- An agent procedure (deliver, a review, an audit): write its phase times (request, fix proven, first push, review done, merged) in the report when the Administrator or an audit asks. A review or an audit lists its hand steps in its report. A hand step with the same program and subcommand as in the latest report of the same kind in docs/reviews/ gets a Suggest item for a script, unless a docs/DECISIONS.md row declined it. A proposal for a script goes under Suggest.

## The full audit

The full periodic audit (bloat, drift and assumptions) is in `full-audit.md` beside this file. Read it only when the Administrator asks for the full audit, says yes to AUDIT DUE, or before a release. When the check-in says AUDIT DUE, tell the Administrator and ask. The Administrator may set other due values in `.check` (`audit-every-days:`, `audit-every-commits:`).
