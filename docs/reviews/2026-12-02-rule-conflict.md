# Batch delivery clause: conflict check (2026-12-02)

Changed line: default "Batch delivery" of AGENTS.md (a default rule, so the record can be short: rule-change skill, "Conflict check" step 4).

Before:

- **Batch delivery.** When a task has more than one pull request for the same release, put them on one release branch with one pull request and one check run; start independent workers at the same time; ask every foreseeable question in the first round. Make work and checks as fast as they can be at no cost and with no weaker check (parallel jobs, a split, a cache): when a check, build or round runs over 5 minutes, fix its slowest step in the same task and report the times before and after.

After:

- **Batch delivery.** When a release has more than one pull request, use one release branch, one pull request and one check run; start independent workers at the same time; ask every foreseeable question in the first round; start the fresh review and CI of each finished, pushed part at once; do not wait for the other parts of the same release. Make work and checks as fast as possible at no cost and no weaker check (parallel jobs, a split, a cache): when a check, build or round runs over 5 minutes, fix its slowest step in the same task and report the times before/after.

Step 1 of "Steps" (author's search, not the review): the same topic is in "Delegation", "Fresh review", the delegate skill and the 2026-12-01 speed-rules rows of docs/DECISIONS.md; no line found that orders the review to wait for all parts.

## Findings

PENDING: the fresh conflict reviewer has not run yet. The orchestrator runs it, writes the reviewer, model tier and findings here, and then adds the line `rule-conflict-check: <hash>` (the hash that `python3 scripts/bloat_check.py --rules` prints; at this commit 21f99d56ed0e). Without the review this record is not a pass.
