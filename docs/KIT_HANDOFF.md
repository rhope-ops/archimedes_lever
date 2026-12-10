# Kit handoff: archimedes_lever

Updated: 2026-12-10 11:35 CST, by session "Kit · Unify shell in Anax · 2026-12-10 · #508". It handed coordination to a new coordinator session at its context limit.

## State

- `origin/main` at d8fbb84 (kit v1.15.0, released 2026-12-10). Next weekly kit release: one extra release is approved this week for the shell move (DECISIONS 2026-12-10).
- Open: PR https://github.com/rhope-ops/archimedes_lever/pull/508 (plan, Phase 0 briefs, this handoff, DECISIONS row), lane A.
- Engine: last tag engine-v84. Kanon locks Anax c8e96fd named "engine-v85", but that tag does not exist; it stays untagged (D5).
- Coordinator owns all work below. Nobody else changes kit, Anax or the active apps until the plan ends (the Administrator, 2026-12-10).

## Approved plan (2026-12-10): docs/plans/2026-12-10-unify-shell-in-anax.md

- [ ] 0. Clear: Ion #278; Kanon local-check failures on main, #414 code-standard debt, 3 #418 review defects; Anax window test driver.
- [ ] 1a-1e. reviewer.md; weekly release text (kit and Anax); automatic relock PRs; check pruning; release-only README engine line.
- [ ] 2a-2d. Shell into Anax; engine-v86; kit removal and extra release; one PR per app.
- [ ] 3. Words loaded for a normal update under 5,000; one home per rule; one session per repo.

## Open (in order)

1. Merge PR #508 when green (lane A, docs).
2. Start one child per repo from `docs/plans/2026-12-10-phase0-briefs.md`: B1 Ion #278, B2 Kanon follow-ups, B3 Anax window test driver. Merge each when green and reviewed.
3. Then Phase 1.

## Needs the Administrator

- Lane B texts of 1a, 1b, 1d, and 2a/2c if the review marks them Lane B.

## Do not

- Do not start an engine release outside the plan (a release run was started and cancelled on 2026-12-10, run 48590008874).
