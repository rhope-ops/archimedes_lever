# Agents test: `/code-review` vs kit `reviewer` vs `cross-lab-reviewer` (2026-12-12)

Plan 2026-12-12 fleet alignment, P4 step 2 (DEC 21): run each reviewer on 3 past PRs with known findings; keep what finds more MAJORs.

## Method

- PRs: 498 (release flow, 18 files), 507 (GitHub retry, 3 files), 530 (content-hook matcher, 2 files). Each is reviewed at the head its first fresh review saw (74b626f, 014dceb, 5e8d8c9), against its PR base.
- Known findings: the first-round findings in each PR's `Review:` line. 498: 5 MINOR (3 more in later rounds). 507: 4 MINOR. 530: 2 MINOR.
- Input per arm: the diff and the PR text with every review and finding line removed. Model: the session default (Opus tier). One run per arm and PR.
- `reviewer`: the kit agent, on a worktree at the base with the diff applied.
- `/code-review`: the built-in skill at medium, run by a general-purpose subagent. Target: a local branch `eval/pr<N>` (one commit on the PR base), so the branch diff is the PR diff.
- `cross-lab-reviewer`: BLOCKED. This container has no `gemini` CLI, and the Gemini API answers 401 through the proxy. The agent's own rule is to stop and return `BLOCKED: no Gemini host`, so it was not run another way.

## Results

| PR | Known | `reviewer` MAJOR / MINOR | Known found | `/code-review` MAJOR / MINOR | Known found |
|---|---|---|---|---|---|
| 498 | 5 MINOR | 1 / 2 | 1 of 5 | 4 / 4 | 2 of 5 |
| 507 | 4 MINOR | 0 / 6 | 3 of 4 | 3 / 6 | 4 of 4 |
| 530 | 2 MINOR | 0 / 1 | 0 of 2 | 3 / 5 | 2 of 2 |
| Total | 11 | 1 / 9 | 4 of 11 | 10 / 15 | 8 of 11 |

Matching: a finding counts as known when it names the same defect as a first-round finding (judged by the coordinator of this test, not blind). Cost per run (subagent tokens, from the task notices): `reviewer` 25k-49k; `/code-review` 75k-77k.

New findings that were not in the known list (not all checked against later history):
- 498: both arms found the known "guard fails on a merge commit" item as a MAJOR: the release guard refuses the merge commit (`commit_tested` is HEAD^2, the guard takes HEAD or HEAD^1); the `reviewer` arm rebuilt it in a temp repo. `/code-review` also found the `@v1.13` pin with no `v1.13` tag, and a manual rerun that fails after the release exists.
- 530: `/code-review` found a gap that is still open on `main` 8d80c08: the content hook does not match claude.ai connector tools named `mcp__<uuid>__<tool>`. Confirmed with `re.fullmatch`; fix in PR 546.

## Process faults found

- `/code-review` in a subagent reviews the session's own checkout, not the subagent's working folder. Two of the first 3 runs reviewed the wrong diff (an open PR of this session) and were discarded. A branch target fixes it.
- `cross-lab-reviewer` cannot run in a cloud session without a Gemini host.

## Decision input (DEC 21: keep what finds more MAJORs)

`/code-review` found 10 MAJOR to 1, and 8 of 11 known findings to 4, at about 2 times the tokens. `reviewer` checks things `/code-review` does not own: the lane, guard weakening, files outside the brief and rule text (AGENTS.md Default 11, hard rule 8).

REC: the fresh review of Lane A code and every Lane B change is `/code-review` at medium on the branch, plus `reviewer` for the lane and guard verdict. "Small change" keeps `reviewer` alone at the fast tier. `cross-lab-reviewer` stays and is optional; it needs a Gemini host. This changes Default 11, so it is Lane B.

Limits: n=1 run per arm and PR. The known lists come from the kit `reviewer` of the time, so they may favour the `reviewer` arm. Severity is each arm's own label: the merge-commit item was MINOR in the first review and MAJOR in both arms now, so MAJOR counts are not on one scale, and not every new MAJOR was proven.
