# Kit handoff: archimedes_lever

Updated: 2026-12-10 13:25 CST, by session "Kit · Fleet coordinator, shell in Anax · 2026-12-10". It hands off at the delegate skill lifetime limit (context over 250k tokens).

## State

- Kit `origin/main` 023c180 (kit v1.15.0). Plan: docs/plans/2026-12-10-unify-shell-in-anax.md (approved 2026-12-10).
- Phase 0 is done. Gate met at 13:22 CST: 0 open PRs in kit, Anax, Archon, Ion, Kanon, Schima.
  - B1 Ion: #278 closed as superseded by #293.
  - B2 Kanon: #420 (T29 r6 debt, relock to engine-v84) and #421 (3 #418 defects) merged.
  - B3 Anax: #375 (installer end-to-end test, window.yml) merged at 54e77ce; INSTALL-E2E 11/11 on the ps51 runner.
- Engine: last tag engine-v84. Kanon is on engine-v84 until engine-v86 (DECISIONS 2026-12-10). Next release is engine-v86 in Phase 2 (D5).
- Anax `window` workflow is on again (the Administrator, "Yes, keep window on").
- Open fleet PRs (kit, Anax, Archon, Ion, Kanon, Schima), one search: https://github.com/pulls?q=is%3Apr+is%3Aopen+repo%3Arhope-ops%2Farchimedes_lever+repo%3Arhope-ops%2Fanax+repo%3Arhope-ops%2Farchon+repo%3Arhope-ops%2Fion+repo%3Arhope-ops%2Fkanon+repo%3Arhope-ops%2Fschima

## Open before or in Phase 1

1. Kanon runner: `runner / local-checks` fails 8 tests on the main line (jobs for #414, #420, #421: F-040/F-039, F-020, T06, WebBridge, Follow-Up card, RADE download cases, NIPR-only start, round bundle). D6 item 1 was closed on a cloud run only. Decide if these 8 are D6 item 1; if yes, it is open drift.
2. Post-merge review of Kanon #420 and #421 by the coordinator ran at hand-off; its result is in the turn report. The delegate skill "Review and merge" step 3 asks the coordinator's own review; Phase 0 used the child's for #420 and #421.
3. #375 screenshots were not checked by eye (artifact host blocked in cloud sessions); the test asserts no real name on each shot.
4. The private log repo rhope-ops/logs was not attached; no project log row was written for Phase 0.

## Phase 1 (start now): write briefs first, verify each premise in the repo

- One kit child (serial PRs: 1a, 1b kit text, 1c, 1d, 1e kit part) and one Anax child (1b Anax text, 1e workflow part).
- 1a reviewer.md (344 words now; no net growth): Lane B; brief carries the with/without test prompt, 3 runs each.
- 1c auto-merged relock PRs skip the fresh review: if that needs a new exemption it is Lane B and outside the D2 freeze; stop and report. Run the account-required argue-against subagent before a new script.
- 1d: no incident list was found by grep; name its source or stop.
- 1e: release workflow is a guard file; no mail secret or address in the repo; check if GitHub's failed-run notice is enough.

## Do not

- Start an engine release outside the plan (D5).
