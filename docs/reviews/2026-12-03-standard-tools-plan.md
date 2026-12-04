# Kit custom tools vs standard tools: measured plan

Date: 2026-12-03 21:18 America/Chicago. Kit: rhope-ops/archimedes_lever at a909735 (KIT_VERSION 25.1.2).
Scope: item 3 of the 5-item list ("all of them" read as: every swap in item 3, plus the list of scripts over 200 lines).
Status: approved 2026-12-03 21:19 America/Chicago (decision card: "PR 1 now, towncrier pilot next"). PR 1 is this pull request.

## 1. Main finding

Most swaps in item 3 were measured and decided 11 days ago, in the tool retirement program
(docs/reviews/2026-11-23-tool-retirement-plan.md, approved 2026-11-23 17:12; DECISIONS.md 2026-11-18).
I re-checked each one today. Only 2 swaps are new and have a measured payoff.

## 2. Runtime (measured, 4-core cloud container)

| Run | Full lane wall time |
|---|---|
| Claim in item 3 | ~173 s (other machine; not reproduced) |
| Baseline stored in .check.state.json | 4.2 s (cause of the gap: unverified) |
| Today, as is (2 runs) | 47.1 s, 48.0 s; long pole: `cli_tests` 46.9 s |
| Today, `cli_tests` on `pytest -n auto` (2 runs, local, not committed) | 32.1 s, 31.7 s (-33 %) |
| `cli_tests` alone: unittest serial / pytest serial / pytest -n auto | 38.7 s / 38.0 s / 10.2 s (58 passed, 1 skipped) |

CPU time of a full run: 78.5 s user + 23.7 s sys = ~102 s. On 4 cores the floor is ~26 s.
After PR 1, the next long poles (check.sh self-test, check_content, code_standard) are each ~28-32 s
under load. More scheduling gives little; only less work gives more.

## 3. Ranked plan

| # | Change | Payoff (measured) | Migration cost | Risk to the 9 downstream repos | Verdict |
|---|---|---|---|---|---|
| 1 | `cli_tests` (4 unittest modules) runs on `pytest -n auto` (pytest-xdist), unittest when xdist is missing | full lane 48 s to 32 s | ~5 lines in check.sh, a change note, `pytest-xdist` in the CI install | none: sync_test.py and *_cli_test.py are kit-only (not in COPY_FILES); the line runs only when sync_test.py exists | DO (speed-only, lane B) |
| 2 | Change notes: `towncrier` builds the CHANGELOG row from docs/changes/ and `towncrier check` replaces the "note missing" part of release_guard.py | removes the hand step of collecting notes at each release (~4 releases/day) | config + deliver skill "Release" text; release_guard.py keeps the KIT_VERSION part | none (docs/changes exists only in the kit) | PILOT, needs your OK (deliver skill text is a guard file) |
| 3 | sync_baseline.py (967) to copier | ~1,915 sync/drift lines could go (W-C research) | high: copier lacks the role-word rename, the settings.json merge and the lock gate; 9 repos re-onboard | high | KEEP: DEC 4 of 2026-11-23 chose A (keep sync, fix overwrite defect). Re-open only with new evidence |
| 4 | Renovate for kit version bumps | small | regex manager on .check.lock | a Renovate PR bumps the pin but cannot sync the 17 instruction files, so the lock check fails | SKIP |
| 5 | check.sh + bash self-tests to pre-commit | none | n/a | n/a | SKIP: tested today, `pre-commit install` refuses when core.hooksPath is set ("Cowardly refusing"); the kit uses core.hooksPath |
| 6 | check_blocks.py / release_guard.py / review-record.yml to Rulesets + CODEOWNERS | none | n/a | n/a | KEEP: ruleset "protect default branch" is already active. Push rules with path limits are for private/internal repos on paid plans; the kit is public. check_blocks checks Claude Code client deny rules; review_record reads the PR body; release_guard is a conditional diff rule. No ruleset can express these. CODEOWNERS: DEC 2026-11-18 (one account; would block every merge) |

## 4. Custom scripts over 200 lines (non-test), keep or replace

| Script | Lines | Verdict and one-line case |
|---|---|---|
| bloat_check.py | 1,643 | Keep: rule caps and baselines are kit-specific; no standard tool. Candidate to shrink, not swap |
| token_log.py | 1,515 | Keep: DEC 5 (2026-11-23); OpenTelemetry needs a collector and lacks web searches |
| code_standard.py | 1,511 | Keep: ruff covers 4 of 10 Python checks, 0 of 8 shell (W-A) |
| check_content_scan.py + check_content.py | 1,545 | Keep: DEC 9; gitleaks already runs as the second net |
| sync_baseline.py + sync_merge.py | 1,255 | Keep: DEC 4 (see row 3) |
| build_site.py | 743 | Keep: builds index.html from README sections; no fit |
| check_settings.py | 712 | Keep: the one .check reader |
| nipr_guard.py | 681 | Keep: PowerShell rules; semgrep has weak PowerShell support |
| log_check.py | 654 | Keep: project log format is kit-specific |
| check_instructions.py | 639 | Keep: DEC 10 (Vale shrink rejected: 0 false positives today) |
| worker_guard.py | 610 | Keep: subagent git block; Claude Code deny rules do not cover every git form it checks (not re-measured today) |
| marks.py | 519 | Keep: brand mark maker |
| check.sh | 501 | Keep as orchestrator; PR 1 makes its long pole parallel |
| fleet_harvest.py | 475 | Keep: fleet page format |
| timeline.py | 448 | Keep: report page |
| skill_use.py | 434 | Keep: report (audit wave 4) |
| session_checkin.sh | 389 | Keep: session start has no standard hook manager |
| readme_script_check.py | 359 | Keep: gov paste-link rule |
| stop_check.py | 347 | Keep: Claude Code Stop hook |
| fulcrum_palette.py | 343 | Keep: Style Dictionary fits, but payoff is low (one token file) |
| first_use_check.py | 330 | Keep: SessionStart setup check |
| drift.py | 319 | Keep with sync (DEC 4) |
| release_guard.py | 310 | Shrink after PR 2 (towncrier check takes the note part) |
| check_lock.py | 300 | Keep: W-C said it stays even with copier |
| kit_package.py | 286 | Keep: approved package mode (P3) |
| social_preview.py | 230 | Keep: image maker |
| check_blocks.py | 233 | Keep (row 6) |
| tile_check.py | 214 | Keep: app tiles |
| merge_rows.py | 208 | Keep: a standard git merge driver, custom table logic |

## 5. Assumptions

- The 4-core cloud run stands for your machine's ratio, not its absolute time. Confidence: medium.
- Rulesets path limits not available for this public repo: from GitHub docs, not tested. Confidence: medium.

Sources: https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets ,
https://copier.readthedocs.io/en/latest/updating/
