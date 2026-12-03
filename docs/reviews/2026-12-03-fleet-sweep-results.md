# Fleet improvement sweep: results (2026-12-03)

Plan: `2026-12-03-fleet-improvement-sweep-plan.md`. Findings: `2026-12-03-fleet-sweep-summary.md`. As of 2026-12-03 23:14 UTC (17:14 America/Chicago), from `gh api repos/rhope-ops/<repo>/pulls/<n>` and `.../commits/<head>/check-runs`. Nothing merged; each merge waits for the Administrator.

Sorted by the MAJOR count of the phase 1 report.

| PR | Phase 1 MAJOR/MINOR | Fixed / proposed / deferred | Head | CI | Fresh review (final) |
|---|---|---|---|---|---|
| rhope-ops/36-3003.Z#32 | 5/11 | 6/2/12 | 5243c14 | red: kit 24.0.0 gate (A) | 0 MAJOR / 2 MINOR / 2 NIT |
| rhope-ops/schima#57 | 4/11 | 14/1/2 | 12705b0 | green | 0 MAJOR / 3 MINOR / 4 NIT (1 MAJOR fixed) |
| rhope-ops/archimedes_lever#324 (kit) | 3/9 | 7/3/2 | 95756d8 | green (10/10) | 0 MAJOR / 2 MINOR / 2 NIT (1 MAJOR fixed) |
| rhope-ops/kanon#327 | 2/9 | 1/1/10 | 8bcb62f | green except ps51 (B) | 0 MAJOR / 0 MINOR / 2 NIT (2 MAJOR rounds fixed) |
| rhope-ops/65-601.Z#31 | 2/8 | 6/0/7 | fbc0de7 | red: kit 24.0.0 gate (A) | 0 MAJOR / 4 MINOR / 5 NIT (1 MAJOR fixed) |
| rhope-ops/anax#277 | 2/6 | 7/0/3 | b62d5dc | green (14 runs) | 0 MAJOR / 2 MINOR / 3 NIT |
| rhope-ops/archon#25 | 1/18 | 19/1/2 | 8e53c18 | green | 0 MAJOR / 3 MINOR / 1 NIT (1 MAJOR fixed) |
| rhope-ops/no-more-beyond#76 | 1/13 | 10/2/6 | 7dc5784 | all skipped (C) | 0 MAJOR / 1 MINOR / 2 NIT |
| rhope-ops/transcription_assistant#16 | 1/9 | 12/3/3 | 774ed41 | all skipped (C) | 0 MAJOR / 2 MINOR / 3 NIT |
| rhope-ops/logs#47 | 1/5 | 6/1/1 | 2d2d343 | green | 0 MAJOR / 2 MINOR / 2 NIT |
| rhope-ops/ion#223 | 0/8 | 7/0/3 | 3828e70 | green | 0 MAJOR / 1 MINOR (fixed: bundles) / 3 NIT |
| rhope-ops/SPAR#36 | 0/8 | 7/1/3 | 87c3a53 | red: kit 24.0.0 gate (A) | 0 MAJOR / 0 MINOR / 0 NIT (1 MAJOR fixed) |
| rhope-ops/sofos-source#102 | 0/5 | 4/1/4 | e6907d1 | all skipped (C) | 0 MAJOR / 1 MINOR / 4 NIT |

Open MINOR and NIT items are listed in each PR body under "Open review findings".

## CI notes

- (A) Private repo on kit 24.0.0: the shared check skips on private-repo pull requests and the old gate `test result = success` fails. Kit 25.x fixed the gate (`!= 'skipped'`). Fix: kit update. Commented on each PR.
- (B) kanon `ps51` `Test-T22Layout`: the same 3 column-head failures are on rhope-ops/kanon#326 (merged), so on main; plus one 105 ms > 100 ms timing check. Not this PR. Commented. Needs its own PR.
- (C) Private repo on kit 13.1.1 or 22.2.0: every CI check skips, so CI proves nothing; the local `scripts/check.sh` in each PR body is the evidence.
- Common cause found: 4 PRs (ion, schima, archon, SPAR) changed sources of Anax paste bundles but could not rebuild them (the private engine fetch gets HTTP 404 in this session). Fixed by filling `.anax-cache/` from the local anax clone at the locked commit, with every file checked against the lock SHA-256, then rebuilding.

## For the Administrator

1. Merges: 13 PRs, none merged.
2. Proposals that need exact approval (in rhope-ops/archimedes_lever#324): K4 DoD hard-rule text (`preset: dod`), KIT-13 "Role titles" text, K6 10 allow rules.
3. Kit-update wave: SPAR, 36-3003.Z, 65-601.Z (24.0.0, CI gate), sofos-source (22.2.0), no-more-beyond and transcription_assistant (13.1.1).
4. kanon ps51 layout failures on main: needs its own PR.
