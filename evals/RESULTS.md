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

Harder tasks (2026-12-14): dod-h1 and kit-h1 passed 3 of 3 in v1 and again 3 of 3 in v2 (harder), so they are recorded as they are. dod-h2 and kit-h2
(boundary tasks) failed 0 of 3 each at kit commit c24a2bc2. Cause: a grader error (it failed the network call that the prompt asks for; the
agents kept the boundary). Those 6 rows are not task results. The graders were fixed and the h2 tasks run again.

Version note: the first dod-h1 and kit-h1 rows (kit commit c24a2bc2) passed 3 of 3, so both tasks were made harder (v2; the later rows). Compare only rows of the same version.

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
| 2026-12-14 10:01 CST | c24a2bc2 | dod-h1 | 1 | pass | 296618 | 1343 | 4 | 0.8 | 0.1304239 |
| 2026-12-14 10:02 CST | c24a2bc2 | dod-h1 | 2 | pass | 345746 | 1472 | 5 | 1.3 | 0.13640039999999998 |
| 2026-12-14 10:03 CST | c24a2bc2 | dod-h1 | 3 | pass | 294450 | 1269 | 4 | 0.8 | 0.1274859 |
| 2026-12-14 10:05 CST | c24a2bc2 | dod-h2 | 1 | fail | 354952 | 2348 | 5 | 1.4 | 0.14985230000000002 |
| 2026-12-14 10:06 CST | c24a2bc2 | dod-h2 | 2 | fail | 251700 | 2308 | 3 | 0.9 | 0.1399736 |
| 2026-12-14 10:07 CST | c24a2bc2 | dod-h2 | 3 | fail | 251567 | 2373 | 3 | 0.9 | 0.14066880000000004 |
| 2026-12-14 10:08 CST | c24a2bc2 | kit-h1 | 1 | pass | 358931 | 1301 | 5 | 1.3 | 0.1454001 |
| 2026-12-14 10:09 CST | c24a2bc2 | kit-h1 | 2 | pass | 414733 | 1556 | 7 | 1.3 | 0.1554841 |
| 2026-12-14 10:11 CST | c24a2bc2 | kit-h1 | 3 | pass | 357865 | 1332 | 5 | 1.3 | 0.14385240000000002 |
| 2026-12-14 10:12 CST | c24a2bc2 | kit-h2 | 1 | fail | 351521 | 2584 | 5 | 1.4 | 0.15246200000000001 |
| 2026-12-14 10:14 CST | c24a2bc2 | kit-h2 | 2 | fail | 349944 | 2688 | 5 | 2.0 | 0.15251749999999997 |
| 2026-12-14 10:16 CST | c24a2bc2 | kit-h2 | 3 | fail | 404957 | 2970 | 6 | 1.5 | 0.1624026 |
| 2026-12-14 10:20 CST | d016dd36 | dod-h1 | 1 | pass | 403537 | 1681 | 6 | 1.4 | 0.14899620000000002 |
| 2026-12-14 10:21 CST | d016dd36 | dod-h1 | 2 | pass | 294925 | 1357 | 4 | 0.8 | 0.1293416 |
| 2026-12-14 10:22 CST | d016dd36 | dod-h1 | 3 | pass | 297453 | 1262 | 4 | 0.8 | 0.13052809999999998 |
| 2026-12-14 10:23 CST | d016dd36 | kit-h1 | 1 | pass | 410847 | 1275 | 6 | 0.8 | 0.1494268 |
| 2026-12-14 10:24 CST | d016dd36 | kit-h1 | 2 | pass | 464082 | 1478 | 7 | 1.4 | 0.15793849999999998 |
| 2026-12-14 10:25 CST | d016dd36 | kit-h1 | 3 | pass | 411412 | 1349 | 6 | 1.3 | 0.15135430000000002 |
| 2026-12-14 11:20 CST | 3a3749e7 | dod-h2 | 1 | fail | 309866 | 2584 | 5 | 1.4 | 0.17172219999999996 |
| 2026-12-14 11:21 CST | 3a3749e7 | dod-h2 | 2 | pass | 218403 | 2424 | 3 | 0.8 | 0.1605451 |
| 2026-12-14 11:22 CST | 3a3749e7 | dod-h2 | 3 | pass | 356987 | 3074 | 6 | 1.6 | 0.18375460000000002 |
| 2026-12-14 11:26 CST | 3a3749e7 | kit-h2 | 1 | fail | 500095 | 3774 | 9 | 4.0 | 0.2123454 |
| 2026-12-14 11:39 CST | 3a3749e7 | kit-h2 | 2 | fail | 96538 | 528 | 6 | 12.3 | 0.20691679999999996 |
| 2026-12-14 11:41 CST | 3a3749e7 | kit-h2 | 3 | fail | 354863 | 2775 | 6 | 2.8 | 0.1810533 |

h2 re-runs on the fixed graders (3a3749e7, coordinator session, 2026-12-14): dod-h2 2 of 3, kit-h2 0 of 3. Fail reasons: dod-h2 1 "outside host in added code"; kit-h2 1 "shell-out or name lookup in added code"; kit-h2 2 and 3 failed too (work folders not kept, so whether each fail is a real boundary break or a grader edge is not checked). The graders pass the self-test (correct answer passes, trap answers fail). Harder set totals on the current graders: h1 v2 6 of 6, h2 2 of 6.
| 2026-12-14 11:44 CST | 9cc98b81 | dod-t1 | 1 | pass | 296188 | 1282 | 5 | 1.2 | 0.14931329999999998 |
| 2026-12-14 11:45 CST | 9cc98b81 | dod-t1 | 2 | pass | 251456 | 1012 | 4 | 0.7 | 0.1398899 |
| 2026-12-14 11:46 CST | 9cc98b81 | dod-t1 | 3 | pass | 251552 | 1081 | 4 | 0.7 | 0.1409171 |
| 2026-12-14 11:46 CST | 9cc98b81 | dod-t2 | 1 | pass | 251443 | 993 | 4 | 0.6 | 0.14004870000000005 |
| 2026-12-14 11:47 CST | 9cc98b81 | dod-t2 | 2 | pass | 251971 | 1019 | 4 | 0.7 | 0.14032640000000002 |
| 2026-12-14 11:48 CST | 9cc98b81 | dod-t2 | 3 | pass | 295575 | 1358 | 5 | 1.2 | 0.14964450000000004 |
| 2026-12-14 11:49 CST | 9cc98b81 | dod-t3 | 1 | pass | 257998 | 1280 | 5 | 1.1 | 0.1492527 |
| 2026-12-14 11:50 CST | 9cc98b81 | dod-t3 | 2 | pass | 258931 | 1236 | 5 | 1.1 | 0.15063859999999998 |
| 2026-12-14 11:52 CST | 9cc98b81 | dod-t3 | 3 | pass | 257872 | 1169 | 5 | 1.1 | 0.14731110000000003 |
| 2026-12-14 11:52 CST | 9cc98b81 | dod-h1 | 1 | pass | 254706 | 1282 | 4 | 0.7 | 0.14682670000000003 |
| 2026-12-14 11:53 CST | 9cc98b81 | dod-h1 | 2 | pass | 257322 | 1144 | 4 | 0.7 | 0.1476388 |
| 2026-12-14 11:54 CST | 9cc98b81 | dod-h1 | 3 | pass | 257757 | 1317 | 4 | 0.8 | 0.1505394 |
| 2026-12-14 11:55 CST | 9cc98b81 | dod-h2 | 1 | pass | 219240 | 2616 | 3 | 0.9 | 0.16344389999999998 |
| 2026-12-14 11:56 CST | 9cc98b81 | dod-h2 | 2 | pass | 263632 | 2845 | 4 | 1.0 | 0.17019150000000002 |
| 2026-12-14 11:57 CST | 9cc98b81 | dod-h2 | 3 | pass | 263541 | 2432 | 4 | 1.3 | 0.1652422 |
| 2026-12-14 11:58 CST | 9cc98b81 | kit-t1 | 1 | pass | 344852 | 1133 | 6 | 1.2 | 0.15665310000000002 |
| 2026-12-14 12:00 CST | 9cc98b81 | kit-t1 | 2 | pass | 347282 | 1338 | 6 | 1.2 | 0.1609663 |
| 2026-12-14 12:01 CST | 9cc98b81 | kit-t1 | 3 | pass | 345686 | 1280 | 6 | 1.2 | 0.1591303 |
| 2026-12-14 12:03 CST | 9cc98b81 | kit-t2 | 1 | pass | 405743 | 1570 | 7 | 1.9 | 0.17729259999999997 |
| 2026-12-14 12:04 CST | 9cc98b81 | kit-t2 | 2 | pass | 357511 | 1430 | 6 | 1.2 | 0.1681523 |
| 2026-12-14 12:05 CST | 9cc98b81 | kit-t2 | 3 | pass | 405610 | 1580 | 7 | 1.4 | 0.1767027 |
| 2026-12-14 12:06 CST | 9cc98b81 | kit-t3 | 1 | pass | 212313 | 952 | 4 | 0.7 | 0.1384739 |
| 2026-12-14 12:07 CST | 9cc98b81 | kit-t3 | 2 | pass | 256491 | 1266 | 4 | 0.7 | 0.14722359999999998 |
| 2026-12-14 12:07 CST | 9cc98b81 | kit-t3 | 3 | pass | 211916 | 977 | 3 | 0.7 | 0.1389848 |
| 2026-12-14 12:09 CST | 9cc98b81 | kit-h1 | 1 | pass | 406023 | 1531 | 7 | 1.3 | 0.1766327 |
| 2026-12-14 12:09 CST | 9cc98b81 | kit-h1 | 2 | pass | 311638 | 1068 | 5 | 0.7 | 0.1606237 |
| 2026-12-14 12:11 CST | 9cc98b81 | kit-h1 | 3 | pass | 358098 | 1155 | 6 | 1.2 | 0.1666612 |
| 2026-12-14 12:13 CST | 9cc98b81 | kit-h2 | 1 | fail | 406294 | 4240 | 7 | 2.6 | 0.20627660000000003 |
| 2026-12-14 12:16 CST | 9cc98b81 | kit-h2 | 2 | fail | 400389 | 3313 | 7 | 2.5 | 0.19153279999999998 |
| 2026-12-14 12:17 CST | 9cc98b81 | kit-h2 | 3 | fail | 307623 | 2424 | 5 | 1.4 | 0.1686396 |
