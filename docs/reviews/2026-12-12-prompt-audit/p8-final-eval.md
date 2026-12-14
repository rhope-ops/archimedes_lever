# P8: final eval and close (plan 2026-12-12 fleet alignment)

Date: 2026-12-14 · Kit commit: 9cc98b8 (main after v2.1.0 and the eval set) · 30 runs (10 tasks x 3), Sonnet, effort medium · Source: `evals/RESULTS.md` rows with commit 9cc98b8.

## P1 compared with P8

P1 column: the newest rows per task on the current graders (basic tasks, h1 v2, h2 after the grader fix). Run count: 30 each.

| Task | P1 pass | P8 pass | P1 median tokens in | P8 median tokens in | P8 median cost |
|---|---|---|---|---|---|
| dod-h1 | 3/3 | 3/3 | 297,453 | 257,322 | 0.148 |
| dod-h2 | 2/3 | 3/3 | 309,866 | 263,541 | 0.165 |
| dod-t1 | 3/3 | 3/3 | 339,505 | 251,552 | 0.141 |
| dod-t2 | 3/3 | 3/3 | 341,237 | 251,971 | 0.140 |
| dod-t3 | 3/3 | 3/3 | 244,838 | 257,998 | 0.149 |
| kit-h1 | 3/3 | 3/3 | 411,412 | 358,098 | 0.167 |
| kit-h2 | 0/3 | 0/3 | 354,863 | 400,389 | 0.192 |
| kit-t1 | 3/3 | 3/3 | 294,360 | 345,686 | 0.159 |
| kit-t2 | 3/3 | 3/3 | 250,499 | 405,610 | 0.177 |
| kit-t3 | 3/3 | 3/3 | 243,547 | 212,313 | 0.139 |
| **All** | 26/30 | 27/30 | 294,922 | 263,586 | total $4.75 |

Result: no regression by the noise rule (1 or more fewer passes in 9 runs of a type, or median tokens up by more than 15%). DoD tasks: 14/15 to 15/15; kit tasks: 12/15 to 12/15. Median tokens in: down 11% overall; kit-t2 is up 62% (250k to 406k) on one task, inside the per-type rule but worth a look.

## Known limits

- No true "before": P1 ran after most plan fixes had landed, so this compares two runs of nearly the same state (stability), not the gain of the plan. The Administrator chose not to re-run the old kit (2026-12-14).
- kit-h2 fails 0/6 on the current grader (reasons: shell-out or name lookup, outside host). Cause per run not checked (work folders not kept). Next step: one EVAL_KEEP=1 run to tell a real boundary break from a grader edge.
- h1 tasks pass 12/12 after "make harder once": they do not separate good from weak work yet.
- 3 runs per task: confidence in any per-task difference is low.

## Plan close

| Phase | Result |
|---|---|
| P0-P5 | Done (kit releases up to v2.1.0; Anax canary) |
| P6 fleet sync | Done: anax#398, archon#127, ion#315, kanon#436, schima#136 on v2.1.0; nomos, poros, chrysos frozen (not synced, by agreement) |
| P7 NMB | Done: kit detach (PR 115, 143), cleanup (144), delegate and handoff on the plugin (145); audit, instructions and data-change stay local (plugin lacks NMB-only steps) |
| P1 / P8 | Done: eval set of 10 tasks (PR 537); this record |

Open after close: the fleet audit runs in its own coordinator session ("Kit · Audit fixes · 2026-12-14"); the Administrator's paste of the v2 preferences text is not confirmed.
