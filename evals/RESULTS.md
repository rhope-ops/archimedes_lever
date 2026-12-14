# Eval results

One row per run of `evals/run.sh TASK RUN`. Plan P1 (DEC 16, 25, 33, 34).

**What the baseline measures.** Headless runs (`claude -p`) get no claude.ai account preferences. A run therefore measures the
kit layer only: `AGENTS.md`, `CLAUDE.md`, `.claude/`, `.check` and `scripts/` of the kit, plus the task fixture. Account
preferences and plugins are not in it. The kit commit in each row is the commit of the kit layer.

Model: Sonnet, effort medium. Tokens: `in` counts input, cache-write and cache-read tokens; `out` counts output tokens.
Time: minutes of wall time. Cost: USD, as `claude` reports it.

Noise rule (plan P1): a regression is 1 or more fewer passes in 9 runs of a type, or median tokens up by more than 15%.

Known limit (baseline of 2026-12-14): all 18 runs passed (3 of 3 for each task), so the set may be too easy to show a regression
with the noise rule above. Only 3 runs per task; confidence in this point is low to medium. Add harder tasks if the baseline stays at 18 of 18.

| Date | Kit commit | Task | Run | Result | Tokens in | Tokens out | Tool calls | Minutes | Cost USD |
|---|---|---|---|---|---|---|---|---|---|
| 2026-12-14 07:02 CST | a981f9d | dod-t1 | 1 | pass | 339505 | 1636 | 5 | 0.4 | 0.24434640000000002 |
| 2026-12-14 09:41 CST | 8c08692 | dod-t2 | 1 | pass | 291863 | 1475 | 4 | 0.2 | 0.2390175 |
| 2026-12-14 09:43 CST | f03b160 | dod-t3 | 1 | pass | 244838 | 1089 | 4 | 0.2 | 0.11795180000000001 |
| 2026-12-14 09:44 CST | f03b160 | kit-t3 | 1 | pass | 193643 | 797 | 2 | 0.1 | 0.1063322 |
| 2026-12-14 09:44 CST | f03b160 | dod-t1 | 2 | pass | 241123 | 1206 | 3 | 0.2 | 0.11359450000000001 |
| 2026-12-14 09:44 CST | f03b160 | dod-t1 | 3 | pass | 340295 | 1504 | 5 | 0.3 | 0.1299469 |
| 2026-12-14 09:44 CST | f03b160 | dod-t2 | 2 | pass | 341237 | 1595 | 5 | 0.3 | 0.1315439 |
| 2026-12-14 09:45 CST | f03b160 | dod-t2 | 3 | pass | 341417 | 1717 | 5 | 0.3 | 0.13330060000000002 |
| 2026-12-14 09:45 CST | f03b160 | dod-t3 | 2 | pass | 244833 | 1091 | 4 | 0.2 | 0.11796350000000001 |
| 2026-12-14 09:45 CST | f03b160 | dod-t3 | 3 | pass | 294920 | 1164 | 5 | 0.2 | 0.12391269999999999 |
| 2026-12-14 09:45 CST | f03b160 | kit-t1 | 1 | pass | 347068 | 1299 | 5 | 0.2 | 0.133418 |
| 2026-12-14 09:46 CST | f03b160 | kit-t1 | 2 | pass | 250268 | 1086 | 4 | 0.2 | 0.12439670000000001 |
| 2026-12-14 09:46 CST | f03b160 | kit-t1 | 3 | pass | 294360 | 786 | 4 | 0.2 | 0.11877800000000001 |
| 2026-12-14 09:46 CST | f03b160 | kit-t2 | 1 | pass | 251598 | 1000 | 3 | 0.2 | 0.1248085 |
| 2026-12-14 09:46 CST | f03b160 | kit-t2 | 2 | pass | 250043 | 929 | 3 | 0.2 | 0.1218838 |
| 2026-12-14 09:46 CST | f03b160 | kit-t2 | 3 | pass | 250499 | 861 | 3 | 0.2 | 0.12143659999999999 |
| 2026-12-14 09:46 CST | f03b160 | kit-t3 | 2 | pass | 293539 | 1224 | 4 | 0.2 | 0.12400800000000002 |
| 2026-12-14 09:47 CST | f03b160 | kit-t3 | 3 | pass | 243547 | 1004 | 3 | 0.2 | 0.11552970000000001 |
