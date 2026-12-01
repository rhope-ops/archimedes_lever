# Merge-conflict fixes: fleet debt record

Rule S2 of the rule-change skill: before a new check, list what it would fail today in every fleet repo, with a fix plan. Plan and evidence: [2026-12-01-merge-conflicts-plan.md](2026-12-01-merge-conflicts-plan.md).

New check entry points (`scripts/check.sh`). The three new scripts are in `KIT_ONLY_FILES` of `scripts/sync_baseline.py`: bootstrap deletes them from a new project, and a sync never copies them.


| Check | Where it runs | Fails today in the fleet |
|---|---|---|
| `release guard` (`scripts/release_guard.py`, check 5f) | Only where `docs/changes/` exists. The kit only: bootstrap removes `docs/changes` from a new project, and a sync does not copy the script (not in `COPY_FILES`) | 0 repos: no project has `docs/changes/` |
| `release_guard` self-test | Only where the script exists (the kit) | 0 repos |
| `merge_rows` self-test (`scripts/merge_rows_test.py`) | Only where the test exists. Not in `COPY_FILES`, so the kit only for now | 0 repos |

Changed rule text: `.claude/skills/deliver/SKILL.md` (in `COPY_FILES`, so projects get it at their next sync). "Change notes" and "Release" step 1 name kit pull requests and kit releases only. A project has no `docs/changes/`, so nothing changes for it: 0 repos in debt.

Fix plan: none needed. When the Administrator wants the row-merge driver in projects, add `scripts/merge_rows.py` and its test to `COPY_FILES` in a later kit change (`.gitattributes` and `scripts/session_checkin.sh` already handle it).

debt-check: 6841aacb6746
