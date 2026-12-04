# Plan: deliver script pilot (audit wave 5, 2026-12-03)

Source: `docs/reviews/2026-12-04-proposals-sme-audit.md` section 7, decision 5A; the repeat report `docs/reviews/2026-12-04-proposals-wave4-repeats.md`. The Administrator chose "Pilot in the next session" (decision card, 2026-12-03 20:24 America/Chicago): build a script for deliver steps 0, 1 and 5-6, and log tokens over 3 deliveries before and after. Lane B, fresh review.

## Scope

- Script `scripts/deliver.py` with three subcommands, one per fixed step sequence that the repeat report found:
  - `status` (step 0): branch, `git status --short`, `git log origin/main..HEAD --oneline`.
  - `commit` (step 1): `git add` of the named paths, then `git commit -F <file>`. Refuses the default branch. Normal hooks run.
  - `merge` (steps 5-6): reads the pull request, lists the other open pull requests, refuses a text with no `Review:` or no `Hand steps:` line, merges with a merge commit, fetches main and checks `merge-base --is-ancestor`.
- The skill keeps every choice: the lane, the review, whose pull request may merge, and whether to merge at all.
- No new access: the same git and `gh api` REST calls an agent types today; no command that the deny rules in `.claude/settings.json` block.

## Measure (per occurrence of the replaced steps, not per delivery)

A delivery in a session is mixed with other work (in the "before" session, wave 2 also had an eval fix and 5 reviews), so whole-delivery totals do not compare. The unit is each run of a replaced step.

- Source: the session log, read with `token_log.log_rows()` (the same rows the token log pushes to the private log repo), joined to the Bash commands of each API call.
- Numbers: API calls, output tokens, and input tokens (input + cache read + cache write) of the calls that ran a step's commands.
- Compare per occurrence: calls and output tokens for each commit (step 1), each step 0 run and each merge with its check (steps 5-6), so 2 or 3 deliveries compare with 3. Input tokens mostly show the context size of the session, not the cost of the step: they are kept for scale only.
- One call can run more than one step; it then counts for each. A call that also did other work (an edit, a check) counts in full, so the "before" numbers are upper bounds. Confidence: medium.

## Before (session of 2026-12-03 20:24-20:52 America/Chicago: waves 4 and 2, PRs #331 and #330)

| Step | Occurrences | Calls | Calls per occurrence | Output tokens | Output tokens per call | Input tokens (all, scale only) |
|---|---|---|---|---|---|---|
| 0 find work (`git status`, `git log`) | 12 calls (each a run) | 12 | 1.0 | 11,339 | 945 | 1,915,586 |
| 1 commit | 11 commits | 9 | 0.82 | 9,872 | 1,097 | 1,587,593 |
| 2 push (not replaced; for scale) | 7 calls | 7 | 1.0 | 7,250 | 1,036 | 1,295,195 |
| 5 list open pull requests | 2 merges | 3 | 1.5 | 1,501 | 500 | 622,028 |
| 5-6 merge and verify | 2 merges | 3 | 1.5 | 1,562 | 521 | 610,813 |

Occurrences: commits made in this session on the two branches (11: 10 on wave 2, 1 on wave 4; some calls made 2, and one merge commit came from `git merge` with no commit call); merges: #331 and #330. "After" compares the per-occurrence and per-call columns.

The session had 121 API calls (99 main). Token rows: private log repo, branch `claude/token-usage`, session `7f6b3eb4`.

Deliveries counted as "before": wave 4 (#331) and wave 2 (#330), in the table. The third is the pull request of this script; its commits used `scripts/deliver.py commit` (and its merge is to use `scripts/deliver.py merge`), so it is the first "after" delivery, not a "before" one. "Before" therefore has 2 deliveries.

## After

The next 3 deliveries that use `scripts/deliver.py`: the same table, from their session logs, in `docs/reviews/` with this plan linked. Keep the script when the calls and output tokens per occurrence of steps 0, 1 and 5-6 drop and no step fails that passed by hand; else remove it (lane B).

## Steps

1. This plan and the "before" table (pushed first).
2. The script, its self-test, `scripts/check.sh` self-test line, `docs/FILES.md`, `docs/tools.md`, one paragraph above the deliver skill steps that points to it, change note, DECISIONS row.
3. Full lane, fresh review, pull request, merge by lane B.
4. "After" table: the sessions of the next 3 deliveries.
