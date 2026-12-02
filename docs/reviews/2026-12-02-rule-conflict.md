# Batch delivery clause: conflict check (2026-12-02)

Changed line: default "Batch delivery" of AGENTS.md (a default rule, so the record can be short: rule-change skill, "Conflict check" step 4).

Before:

- **Batch delivery.** When a task has more than one pull request for the same release, put them on one release branch with one pull request and one check run; start independent workers at the same time; ask every foreseeable question in the first round. Make work and checks as fast as they can be at no cost and with no weaker check (parallel jobs, a split, a cache): when a check, build or round runs over 5 minutes, fix its slowest step in the same task and report the times before and after.

After (final text, approved 2026-12-02: "Approve this text (Recommended)"):

- **Batch delivery.** When a task has more than one pull request for the same release, put them on one release branch with one pull request and one final check run on its head; start independent workers at the same time; ask every foreseeable question in the first round; start the fresh review and the checks of each finished, pushed part at once; do not wait for the other parts of the same release. Make work and checks as fast as they can be at no cost and with no weaker check (parallel jobs, a split, a cache): when a check, build or round runs over 5 minutes, fix its slowest step in the same task and report the times before and after.

Step 1 of "Steps" (author's search, not the review): the same topic is in "Delegation", "Fresh review", the delegate skill and the 2026-12-01 speed-rules rows of docs/DECISIONS.md; no line found that orders the review to wait for all parts.

## Findings

Reviewer: `reviewer` subagent, same model tier as the author, fresh context; given only the changed line as `--rules` lists it, AGENTS.md, docs/DECISIONS.md and the brief of the rule-change skill. It reviewed the first draft:

- **Batch delivery.** When a release has more than one pull request, use one release branch, one pull request and one check run; start independent workers at the same time; ask every foreseeable question in the first round; start the fresh review and CI of each finished, pushed part at once; do not wait for the other parts of the same release. Make work and checks as fast as possible at no cost and no weaker check (parallel jobs, a split, a cache): when a check, build or round runs over 5 minutes, fix its slowest step in the same task and report the times before/after.

| # | Severity | Finding | Result |
|---|---|---|---|
| 1 | MAJOR | "one check run" for the release vs the new clause (checks of each part at once) | Fixed: "one final check run on its head" (the Administrator approved the final text) |
| 2 | MINOR | The trigger "When a release has more than one pull request" was wider than the 2026-12-01 text | Fixed: kept "When a task has more than one pull request for the same release" |
| 3 | MINOR | No review of the joined diff of the parts | Not changed, accepted: "Fresh review" already orders a re-review of fixes and conflicted merges |
| 4 | MINOR | "CI" is not defined in AGENTS.md | Fixed: "the checks" |
| 5 | MINOR | The DECISIONS row named no replaced text | Fixed: "Replaces" holds the 2026-12-01 wording |

Result: MAJOR 1 (fixed), MINOR 4 (3 fixed, 1 accepted).

rule-conflict-check: d1ace63d655a
