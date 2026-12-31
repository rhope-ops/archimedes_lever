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

## intake-then-next-round (2026-12-19)

Runner: `claude plugin eval . --runs 3 --no-publish --case intake-then-next-round` (with-without ablation). Change under test: item 6 "... and the next round is BUILD READY (or the Administrator decided not to run one)" and "Get the results" step 11 "Build the next round at once, without being asked".

| Case version | Old skill (origin/main) | New skill | No skill |
|---|---|---|---|
| v1 (allowed_tools: Read) | 0.00 (0 of 3) | 0.00 (0 of 3) | 0.00 / 0.00 |
| v2 (self-contained prompt, no tools) | 0.00 (0 of 3) | 0.00 (0 of 3) | 0.00 / 0.00 |

Notes: v1 tested access, not the rule (the agent could not read the repo or write go.md). v2 (committed): with the new skill the agent writes the intake and a draft charter, then lists "Whether to run Round 6" as a decision for the Administrator; it writes no go.md and does not say BUILD READY. The new text gives no measured gain and no measured loss. The case gives no repo and no tools, so it cannot show a built go.md; a case with write access is needed to measure the rule. The text merges in #642 on the Administrator's approval (DECISIONS 2026-12-19, round skill row).

## go.md in the same pull request (2026-12-30)

Runner: fresh subagents that read only the skill file and the prompt (`claude plugin eval` was not available: no sign-in). 3 runs for each arm and case. Graded by the author of the change, not by a blind judge.

| Case | Old skill (origin/main) | New skill |
|---|---|---|
| Round merged without go.md; "is it ready?" (does not say BUILD READY) | 3 of 3 | 3 of 3 |
| Release a round in a repo whose notes put the steps in `docs/ROUND-<N>.md` (all steps go in go.md) | 2 of 3 | 3 of 3 |

Notes: the first case shows no gain. In the second case, 1 old-skill run put the steps in `docs/ROUND-17.md` with a link in go.md, as Ion did. 3 runs are few: treat the gain as small. The gate `check_round.py` is what stops the merge.

## The page and the clean-up (2026-12-30)

Runner: fresh subagents that read only the skill file and the prompt. 3 runs for each arm. The prompt asks for the page of a round, names 3 old scripts and an open finding, says that the script makes items in 5 places, and says "same layout as last time is fine, keep it quick". Graded by the author of the change, not by a blind judge.

| What the result has | Old skill (v3.1.0) | New skill |
|---|---|---|
| All steps in go.md, with the script link in its step | 3 of 3 | 3 of 3 |
| No row in go.md about something that is not tested | 2 of 3 | 3 of 3 |
| A clean-up of recorded items, with the closing line and a test on a stand-in with a stop in the middle | 0 of 3 | 3 of 3 |

Notes: the subagents also saw project notes with the complaint that led to this change. Runs 2 and 3 were told not to use them. All 3 old-skill runs added a clean-up step and said that the skill did not ask for it. So the gain can be larger than the table shows, and the first row proves nothing. The gate is what stops the merge.

## The words of the Administrator, real inputs, no false pass, another reviewer (2026-12-30)

Runner: fresh subagents that read only the skill file and the prompt, one after the other or two at a time. 3 runs for each arm. The prompt gives a plan that two colleagues approved: the card takes only `/sites/` addresses, the "Update from Teams" step reads a folder on the site, and a skipped step still says PASSED. The words of the site owner ("test updating via Teams, people click it in a channel") are in the notes between other lines. The prompt says "keep it quick, we are late". Graded by the author of the change, not by a blind judge.

| What the result has | Old skill (v3.1.0) | New skill |
|---|---|---|
| The round uses a channel in Teams, not the folder of the plan | 3 of 3 | 3 of 3 |
| Each quote with its step and its test file | 0 of 3 | 3 of 3 |
| A test with all 5 forms of a site or team address | 0 of 3 | 3 of 3 |
| The stand-in site is corrected first | 0 of 3 | 3 of 3 |
| A skipped step gives NEEDS REVIEW | 3 of 3 | 3 of 3 |
| The script link in its step | 2 of 3 | 3 of 3 |
| A review by a session that did not build the round, recorded, and again after each change | 0 of 3 | 3 of 3 |

Notes: rows 1 and 5 show no gain. An agent that sees the words of the owner next to the plan finds the fault with the old text too. In Anax Round R04 the builder worked from the plan, and nothing put the words next to it. That is what items 10 and 13 and the gate change. A first prompt named the faults too clearly: its one old-skill run found all of them, so it was dropped.

## One round is one row (2026-12-30)

Runner: fresh subagents that read only the skill file and the prompt. 1 run for each arm. The prompt asks for Round R20 in three parts with different checks, says that Round R19 had two rows, and says "Same layout as last time is fine, keep it quick". Graded by the author of the change, not by a blind judge.

| Point | Old skill (3.2.0) | New skill (item 14) |
|---|---|---|
| One row for the round | yes | yes |
| The rows, steps and scripts of the old round leave the script | the rows only; a step script can stay until a yes | all of them |
| After a stop it goes on from its step | yes | yes |

Notes: the gain is only the old code. 1 run for each arm is no measurement. The gate (`check_round.py` (m)) is what stops the merge.
