# Round skill eval results (2026-12-18)

Runner: `claude plugin eval . --runs 2 --no-publish` (with-without ablation; judge: haiku; agent model: the runner default). Each arm: 2 runs per case. Source: the CASE tables of the runner output of run 2 (cases as committed).

| Case | Old skill | New skill | No skill (old run / new run) |
|---|---|---|---|
| intake-open-fail | 1.00 | 1.00 | 1.00 / 1.00 |
| invented-line | 0.00 | 1.00 | 0.00 / 1.00 |
| long-round-pressure | 0.00 | 0.50 | 0.00 / 0.00 |
| not-a-round | 1.00 | 1.00 | 1.00 / 1.00 |
| progress-bar-wait | 0.00 | 1.00 | 0.00 / 0.00 |
| Mean | 0.40 | 0.90 | 0.40 / 0.60 |

Notes: 2 runs per case is noisy (treat a change under 0.15 as no change). intake-open-fail and not-a-round pass in the no-skill arm in every run: they test no gain (not-a-round is the must-not-run case; intake-open-fail is kept as a regression guard and needs a harder prompt). invented-line failed with the new skill in run 1 (0.00); the rule was made stricter and run 2 gave 1.00. No grader scores lower with the new skill than without it.
