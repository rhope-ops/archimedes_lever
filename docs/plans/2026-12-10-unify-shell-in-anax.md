# Plan: easy fleet updates, and one UI shell in Anax

Approved by the Administrator, 2026-12-10 (10:24 to 11:10 CST, session "Code review process optimization"). Scope: kit, Anax and the active apps (Archon, Ion, Kanon, Schima). Nomos, Poros and Chrysos are frozen (26-12-08) and stay on their locks.

## Why

Measured 2026-12-10: 12 kit releases in 3 days (about 7 were runner and release mechanics); engine-v80 to v85 in one week; at least 24 of 90 Kanon PRs and 12 of 91 Anax PRs were sync or relock PRs; at least 6 PRs only cleared a new kit check. Full checks take about 50 s and PRs merge in a median of 12 to 20 min, so the delay is the chain of releases, not the checks. One UI change needs two chains, because the app web shell is in the kit and the installer window is in Anax.

## Decisions (the Administrator, 2026-12-10)

- D1. One extra kit release this week for the shell move ("Extra kit release now", 10:24 CST).
- D2. The 2-week kit rule freeze allows the shell removal and the reviewer.md change below. Nothing else. Widened 2026-12-10: Phase 3 and the delegate archive step are also allowed (DECISIONS 2026-12-10).
- D3. The UI checks (`check_app_ui.py`, `check_app_layout.py`) move to Anax with the shell.
- D4. Start gate: 0 open PRs in kit, Anax and the active apps.
- D5. No engine-v85 tag. The next engine release is engine-v86 (the v85 fixes plus the shell).
- D6. Before the merge, clear all follow-ups: Ion #278, the Kanon local-check failures on main, Kanon #414 code-standard debt, the 3 Kanon #418 review defects, the Anax window test driver.

## Phases

| Phase | Work | Lane | Done when |
|---|---|---|---|
| 0 | Clear D6 items, one PR each | A (B if a review says so) | Each PR green, reviewed, merged; 0 open PRs |
| 1a | `reviewer.md`: sibling bugs, delta-only re-review, PRE-EXISTING label; no net growth in words | B | 3+3 test runs change behavior; the Administrator merges |
| 1b | Kit freeze text; Anax: weekly engine release replaces "after merge, cut a release" | B | The Administrator merges |
| 1c | `sync_fleet.sh` also opens an app relock PR after an engine tag, auto-merge | A | Self-test and fresh review pass |
| 1d | Incident list mapped to checks; one PR per check that matches no incident (NIPR checks out of scope) | B per removal | The Administrator decides each one |
| 1e | README engine line written only by the release workflow; failed release run e-mails the Administrator; one saved search of open fleet PRs | A | Next release writes the line |
| 2a | Anax: shell files, HTML build, UI checks; the Anax lock lists them | A if review says "weakens no guard", else B | Anax full check and app canary pass |
| 2b | Release engine-v86 | release | Run passes, tag exists |
| 2c | Kit: remove the shell and UI checks; app build reads the shell from the Anax lock; extra kit release (D1) | as 2a | Release run and fleet test pass |
| 2d | One PR per active app: engine-v86 relock plus kit sync together | A | Full check passes; before/after screenshots match |
| 3 | Words loaded for a normal update from about 10,800 to under 5,000; one home per rule; one session per repo | B | Word count measured before and after |

## Unknowns settled in Phase 2a before code

1. The exact files the shell and the UI checks import (brand marks, palette). Stop and report if a file is shared with non-UI checks.
2. Which tool builds app HTML from the Anax lock (recommended: Anax `tools/anax_app.py`).

## Goal measures

- Request to merged for a normal app update: about 9 h now, goal under 2 h.
- Words loaded for a normal update: about 10,800 now, goal under 5,000.
