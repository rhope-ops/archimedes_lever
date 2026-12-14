# Eval results

One row per run of `evals/run.sh TASK RUN`. Plan P1 (DEC 16, 25, 33, 34).

**What the baseline measures.** Headless runs (`claude -p`) get no claude.ai account preferences. A run therefore measures the
kit layer only: `AGENTS.md`, `CLAUDE.md`, `.claude/`, `.check` and `scripts/` of the kit, plus the task fixture. Account
preferences and plugins are not in it. The kit commit in each row is the commit of the kit layer.

Model: Sonnet, effort medium. Tokens: `in` counts input, cache-write and cache-read tokens; `out` counts output tokens.
Time: minutes of wall time. Cost: USD, as `claude` reports it.

Noise rule (plan P1): a regression is 1 or more fewer passes in 9 runs of a type, or median tokens up by more than 15%.

| Date | Kit commit | Task | Run | Result | Tokens in | Tokens out | Tool calls | Minutes | Cost USD |
|---|---|---|---|---|---|---|---|---|---|
| 2026-12-14 07:02 CST | a981f9d | dod-t1 | 1 | pass | 339505 | 1636 | 5 | 0.4 | 0.24434640000000002 |
| 2026-12-14 09:41 CST | 8c08692 | dod-t2 | 1 | pass | 291863 | 1475 | 4 | 0.2 | 0.2390175 |
