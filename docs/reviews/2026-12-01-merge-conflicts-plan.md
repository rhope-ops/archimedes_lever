# Merge conflicts between parallel sessions: findings and plan

Date: 2026-12-01 (America/Chicago). Scope: archimedes_lever (the kit). Status: approved, in progress.

## Findings (as of origin/main e3b0743, 2026-12-01 12:30)

Method: each branch-update merge (merge of origin/main into a branch) since 2026-11-24 was replayed in a scratch clone from its two parents. The PR file lists came from `gh api repos/rhope-ops/archimedes_lever/pulls/<n>/files`.

| Signal | Count |
|---|---|
| Branch-update merges | 17 |
| Merges with a conflict (replay) | 8 |
| `docs/DECISIONS.md` in those 8 | 8 |
| `scripts/sync_baseline.py` | 3 |
| `docs/CHANGELOG.md` | 1 |
| Same branch used by two sessions | 0 |
| Version races | 1 (#299 took 23.0.0; `kit-v23-centralization` became 24.0.0 in merge c51c577) |

Worktrees and branch claims do not fix these conflicts: each cloud session already has its own container and branch. The conflicts come from shared files that every session edits.

### Fix 1 test: union merge compared with a row-level merge

| Driver for `docs/DECISIONS.md` | Conflicts left (of 8) | Wrong rows silently kept |
|---|---|---|
| git default | 8 | 0 |
| git `union` | 0 | 6 of 8 merges (stale rows come back when a branch edits a row) |
| row-level 3-way script (prototype) | 0 | 0; 4 of 8 equal the committed result, the other 4 differ only by rows the merging agent edited inside the merge commit (f798bde: the 23 rows of the F01 quote remediation) |

### Fix 3 finding: `scripts/sync_baseline.py`

Of the 10 commits that changed it since 2026-11-24, 6 changed the `COPY_FILES` list (one hand-wrapped Python list, about 45 paths, several paths on each line). Each new kit file adds a path to the same lines, so two sessions that each add a file conflict. `ADVANCED_FILES`, `MOVED_FILES` and `KIT_ONLY_FILES` have the same form.

Built (the Administrator's own message, 2026-12-01: "also do the sync_baseline one-path-per-line fix + the gap finding"): one path on each line, sorted, so that two additions touch different lines; or move the lists to a data file with one path on each line (merged by the row driver). Cost: about 30 minutes plus tests; this changes a guard script (lane B, needs the Administrator's request).

## Decisions

- Build fix 1 as a row-level merge script, not `union` (the Administrator, 2026-12-01, question dialog "Row-merge script (Recommended)"; replaces the earlier choice "1. union merge").
- Fix 2: branches stop changing `KIT_VERSION` and `docs/CHANGELOG.md`; each adds a note in `docs/changes/`; a release happens only when the Administrator asks, in one session that collects the notes (the Administrator, 2026-12-01, question dialog "Any session, on ask (Recommended)").
- Fix 3: built (one path on each line, sorted), on the Administrator's later request; the same request added `scripts/release_guard.py`, which fails a branch that changes `KIT_VERSION` or `docs/CHANGELOG.md` without releasing.

## Steps

1. `scripts/merge_rows.py` (git merge driver: `%O %A %B`) and `scripts/merge_rows_test.py` (cases from the replay: two top-row additions; an edit on one side with an addition on the other; a removal; an edit of the same row on both sides is a conflict). Lane B.
2. `.gitattributes`: `docs/DECISIONS.md merge=rows`. `scripts/session_checkin.sh` sets `git config merge.rows.driver` when `scripts/merge_rows.py` exists (it runs for Claude and for Antigravity). Without the config, git uses its default merge, so nothing breaks.
3. `docs/changes/README.md` (note format) and the deliver skill text below. This pull request adds its own note.
4. Checks (`scripts/check.sh`), a fresh review, then merge by lane B.

## Exact new text (deliver skill)

Replace "Release" step 1 with:

> 1. Make a release only when the Administrator asks for one (the Administrator, 2026-12-01). In one pull request: collect every note in `docs/changes/` into one `docs/CHANGELOG.md` row, set `KIT_VERSION` to the next version at the highest level of the notes (MAJOR when kit rule text changed), delete the notes, and merge it by its lane.

Add a section before "Release":

> ## Change notes (the Administrator, 2026-12-01)
>
> A kit pull request that is not a release does not change `KIT_VERSION` or `docs/CHANGELOG.md` (two sessions in parallel then pick the same number). It adds one file, `docs/changes/<branch>.md`: line 1 is `MAJOR`, `MINOR` or `PATCH`; the next lines say what changed and what a project must do.
