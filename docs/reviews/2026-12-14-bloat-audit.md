# Kit bloat audit 2026-12-14 (archimedes_lever)

Part of the fleet audit (`docs/plans/2026-12-14-fleet-audit.md`). The fleet report is `docs/reviews/2026-12-14-fleet-audit.md`. Method: `.claude/skills/audit/full-audit.md` Steps 1-3 and 5.1. Run on main e2df2f1 (kit v2.1.0). Machine: 4 cores, shared with other audit agents that did light reads; heavy runs held one CPU lock. No baseline was recorded (the machine was not quiet). Rule freeze: this report changes no rule, guard or check text. Every change below is a proposal.

Last audit: `docs/reviews/2026-12-04-full-audit.md` (in git history at a2a6ddde, removed from the tree in e00180e8). Its numbers are the "Before" column.

## Report table

| Measure | Before (2026-12-04) | Now (2026-12-14) | Budget |
|---|---|---|---|
| Start read (~tokens, bytes/4) | 4,759 (bloat_check.py) | ~4,160 + check-in output (see note 1) | 5,500 |
| AGENTS.md kit text / whole file (~tokens) | not measured | 2,333 / 2,695 | 1,920 / 2,400 (soft WARN) |
| Rule bullets: AGENTS.md / Project rules | 36 / 2 (bloat_check.py) | 21 + 6 sub-bullets / 4 (note 2) | guide 28 |
| Check lanes: fast / full (s), slowest step | 2.8 / 57-78, cli_tests | 1.4 / 54.7, cli_tests self-test 44.5 s (note 3) | baseline 50.2 |
| Duplicate lines (80+ chars, 2+ files) | 16 (bloat_check.py) | 178 by a hand scan, not comparable (67 without `docs/account-skills/`) (note 4) | 20 |
| Tracked files / size | not in table | 434 / 7.73 MB | none |
| Big files (over 150,000 bytes) | none over 330 KB | 8 PNG files (max 232,860 bytes), 7 of them in `docs/reviews/assets/2026-12-09-fleet-ui-audit/` | none |
| Timing: hooks (s, median of 3) | not measured | PreToolUse 0.08, preview 0.03, Stop 0.06 + 0.07, first-use 0.13 | hook timeout 10 |
| Removals proposed / approved / made | 95 + 9 / 95 / 95 | 9 proposals / 0 / 0 | |
| Rules removed or merged | 0 | 0 (freeze) | |
| Key assumptions: high / medium / low / untraced | 4 / 4 / 3 / 1 | 4 / 2 / 4 / 0 | |

Notes:
1. Start read = AGENTS.md 2,695 + CLAUDE.md 3 + `docs/KIT_HANDOFF.md` 754 + 13 skill front matters 475 + 6 agent descriptions 192 + first-use output 42. `bloat_check.py` is gone (deleted in 6200e15f, W1.3a), so the method changed: compare the total, not each part. The check-in output was not measured, because `session_checkin.sh` writes git config that this checkout shares.
2. Counting method: top-level numbered items per section (Hard rules 9, Defaults 12, Project rules 4); 6 indented sub-bullets (5 in Hard rule 2, 1 in Default 8). The 2026-12-04 "36 / 2" came from `bloat_check.py`, which counted every bullet. These two counts do not compare one to one.
3. Full lane: `CHECK_ALL=1 bash scripts/check.sh` under the CPU lock, 2026-12-14 15:47 UTC: `TIME  full lane 54.7 s wall; slowest: cli_tests self-test 44.5 s, check.sh self-test 27.3 s, token_log self-test 22.2 s`, `CHECK PASS: 66 passed, 2 skipped, of 68`. pytest-xdist is missing, so cli_tests ran serial (the 2026-12-04 decision declined xdist in the cloud setup: no proposal). Fast lane: `TIME  fast lane 1.4 s wall; slowest: code standard 1.3 s, generated marks 0.4 s, content check 0.3 s`, `CHECK PASS: 16 passed, 3 skipped, of 19`. A plain `bash scripts/check.sh` on this docs-only branch skips the 48 self-tests: `TIME  full lane 4.6 s wall`, `CHECK PASS: 18 passed, 3 skipped, of 21`.
4. Hand scan: stripped lines of 80+ characters in tracked .md, .py, .sh, .json, .yml, .ps1 and .txt files, found in 2 or more files. 111 of the 178 lines are in `docs/account-skills/` (28 files), the source copies of the account skills (the largest pair: 48 lines, `.claude/skills/audit/full-audit.md` and `docs/account-skills/audit/SKILL.md`). `.check` has 0 `audit-duplicate-ignore:` lines.

## Step 1: inventory

- Kit scripts: 81 entries in `scripts/` (34,889 lines in `scripts/*.py`, `scripts/*.sh`, `scripts/git-hooks/*`).
- No tracked file is 90+ days old (the oldest history on this clone is 2026-11-11).
- `docs/reviews/`: 55 files, 3.43 MB (most is PNG evidence of the 2026-12-09 UI audit). The archive step starts at 20 archivable files or 200 KB; the archivable count was not measured (a person test per file).
- `.check.state.json` "check" baseline: 50 steps; the lane now has 68. 4 baseline steps no longer exist (`bloat_check self-test`, `plan coverage 2026-11-23-tool-retirement-coverage.md`, `review_record self-test`, `rule caps and pointers`); 22 lane steps have no baseline.

## Step 2: findings by category

| # | Item | What | Where | Evidence | Cost | Proposed fix | Risk |
|---|---|---|---|---|---|---|---|
| F1 | 18 Defensive layering / guards | Neither the Claude guard nor the AG guard blocks a write to a guard file at write time (Part D1) | `scripts/check_content.py:365` (writes: only `blocked(rel, allow)` at :405, from `.check` `block:` lines; the kit has 0); `:369` (a Bash command that is not `outgoing()` returns 0); `:168` `receipt_write` protects only `.git/check-receipt`; `scripts/agy_pretool_guard.py:408` maps writes to the same `_hook` | Dry test of the guard functions (nothing written): 11 guard paths x Claude Write, Edit, Bash redirect, `sed -i`, and AG `write_to_file`, `replace_file_content`, `multi_replace_file_content`, `run_command` redirect: all allow. Controls deny: Claude Write and Bash redirect to the receipt (rc 2), AG write to the receipt, AG `git push --force`, AG `view_file .env` | Later layers only: in a synced repo `scripts/check_lock.py --verify` fails check.sh on a changed kit-owned file (after the write); `.claude/agents/reviewer.md:19` makes a weaker guard a MAJOR at review. In the kit repo (no lock) only the review is left | P1 below | A block in the kit repo also stops approved guard work |
| F2 | 4 Stale docs | `docs/tools.md` drift | `docs/tools.md:35,87,98,99,111` | 5 rows name deleted files (`bloat_check.py`, `bloat_check_test.py`, `check_review_record.py`, `log_check_plan.py`, `rule_ablation.py`); 12 scripts have no row (`agy_pretool_guard*.py`, `agy_stop_guard*.py`, `build_teams_card*.py`, `move_kit_pins.py`, `release_guard_test.py`, `svg_optimize.py`, `checkin_clones.sh`, `fleet_test.sh`, `sync_fleet.sh`); the numbers are of 2026-11-23 | Rule T1 is not met | P2 | none |
| F3 | 4 Dead references | 22 instructions WARN lines on every run | `docs/check-config-schema.md:50,96,97,99`, `docs/threat-model.md:7,32`, `docs/FILES.md:44`, `docs/KIT_HANDOFF.md:11`, `docs/fleet-delivery-sme-audit.md:38`, `docs/tools.md` (6) | The `instructions` step output (15 pointer WARNs, 1 retired term, 7 skill-size WARNs) | Noise hides a new WARN | P3 | none |
| F4 | 6 Baselines | The check baseline is stale | `.check.state.json` "timings.check" | 4 dead steps, 22 steps with no baseline (Step 1) | Every SLOWER compare of a new step is blind | P4 (quiet machine) | none |
| F5 | 12, 13 Instruction bloat | AGENTS.md over both caps | `scripts/check.sh:661-679` | kit ~2,333 tok (max 1,920), whole ~2,695 tok (max 2,400); a soft WARN each run | 2,695 tokens per session start | P5 (after the freeze) | rule text |
| F6 | 12 Rule census | 10 rules are enforced by a check (4 in part), 8 are procedures that a skill holds | AGENTS.md | Census table below | ~800 tokens could become pointers (estimate, guessed) | P5 | rule text |
| F7 | 1 Duplication | Account-skill copies | `docs/account-skills/` | 111 of 178 duplicate lines | Duplicate measure is noise | P6 | hides files from the scan |
| F8 | 9 CI | 93 failed kit runs in 30 days; 39 are pr-guard (PR text or size) | `.github/workflows/` | Failed jobs by failing step, 2026-11-14 to 12-14: pr-guard Acceptance criteria 34, PR size 4, both 1; checks Repo checks 41 (with shards), Verify 10, Content check 8; release 3; smoke (windows) 1; bandit 1. Counts only: no failed job log was read, so real catch vs paperwork is not measured | Re-runs | sample the logs at the next audit | none |
| F9 | 10 Process | Fleet metric "fix-of-a-fix" does not separate | full-audit.md "Fleet audit" | Brief method (non-merge commits on main since 2026-11-14, "fix" anywhere in the subject, any shared file with a commit of the 7 days before): 325 of 329 fix commits (98.8 %), 22.5 % of 1,446 commits. Variant (subject starts with "fix", code files only): 146 of 146 (100 %), 10.1 % of all | At ~48 commits a day the 7-day test is always true: the metric equals the fix rate | P7 | none |
| F10 | 21 Output | Code standard soft debt | `scripts/check.sh` and others | 24 soft findings (comment 12, length 3, duplicate 2, docs 7); ruff E501 at `scripts/check_content_test.py:889`, `scripts/drift.py:286` | WARN noise | P8 | none |
| F11 | 19 Skills | 7 skills over the 1,000-word warning | `.claude/skills/{app-ui,cleanroom,delegate,deliver,handoff,instructions,kit-update}/SKILL.md` | 1,289 to 2,312 words | Read cost when loaded | next audit (rule text, freeze) | rule text |
| F12 | 4 Dead references | The archive index is gone | `docs/tools.md:5,160`; full-audit.md "The archive step" step 3 | `docs/reviews/archive-index.md` is not in the tree (deleted in e00180e8, W1.3c); 2 live links point to it; the archive step writes rows to it | Archived files have no index row to find them | restore the index from git history, or a new index at the next archive | none |
| F13 | 4 Stale state | `last_audit.report` names a deleted file | `.check.state.json` "audit.last_audit" | `docs/reviews/2026-12-04-full-audit.md` deleted in e00180e8 | The next audit must dig in history | point it at this report when this audit closes (Step 5.2) | none |

Item 19, skill use: not measured. This session has no `mcp__claude-code-remote__list_sessions` or `list_events` tool, so `scripts/skill_use.py` had no input. Skipped.

Item 19, hook times: each hook in `.claude/settings.json` that writes nothing, 3 runs under the CPU lock, 2026-12-14 15:52 UTC, harmless input: `check.sh --hook` 0.07-0.09 s (Bash and Write), `preview_guard.py` 0.02-0.03 s, `stop_check.py` 0.06 s, `agy_stop_guard.py --claude` 0.06-0.07 s, `first_use_check.py` 0.12-0.14 s. Not timed: the 2 SessionStart hooks that run `--kit-install` and the check-in (they write git config and `.git/info/exclude`); the check-in baseline is 0.6 s. Per turn the hooks add about 0.15 s.

Item 2, drift: the AG SessionStart hook (`.agents/hooks.json`) still sends the check-in output to `/dev/null`; the Claude hook shows it. `.agents/rules/*` name 9 paths, all present. The `dod-gov-ps` name is gone in v2.1.0. The release smoke (AG paths, hooks, `ag_setup.sh` in a fresh cached-mode clone) passed for v2.1.0 on ubuntu (50 s) and windows (156 s), run 49316595733.

Item 6 and Part A (kit): the kit has no ps51 or local-checks runs of its own (only the reusable workflows). check.yml, last 30 successful runs (as of 15:57 UTC): repo-checks shards median 36 / 23 / 30 s, max 44 s, limit 10 min. Runs per week: 377 (`gh api "repos/rhope-ops/archimedes_lever/actions/workflows/check.yml/runs?per_page=1&created=>=2026-12-07" --jq .total_count`). The local slowest step is cli_tests serial (44.5 s, measured); xdist was declined (no proposal).

Part A item 5 (kit-owned limits): `reusable-ps51.yml:60` job limit 15 min; `reusable-local-checks.yml:40` job 45 min and `:127` step 20 min, with a dated comment at `:122-123` (CHECK_DEADLINE 18 min, 2026-12-10). `Invoke-Ps51.ps1` is not a kit file (0 `.ps1` files tracked in the kit): the `:97` comment is a repo item. No regex time guard found in kit scripts. Telemetry (plan lead): 0 hits for `POWERSHELL_TELEMETRY_OPTOUT` in `scripts/` and `.github/`; `scripts/code_standard.py:347` and the pwsh cases of `scripts/code_standard_test.py` start pwsh without it (measured). During this audit the proxy reported 15 rejected connections to the telemetry host while the hook timing ran (no pwsh in that command): source not attributed.

Part C2 (kit): whole-tree walks. `scripts/nipr_guard.py:1079` `rglob("*")`, a fallback only when `git ls-files` fails; it does not filter dot-folders. `scripts/check_fleet_reuse.py:102,127,241` walk only `scripts`, `app`, `src`, `scripts/gov` (not the root). `scripts/worker_guard.py:503` filters `.git` and `.claude/worktrees`. `.github/workflows/reusable-ps51.yml:186` `Get-ChildItem -Recurse` on `ps_paths` (default `scripts/gov,app`), filtered for `paste` only. None reaches `.anax-cache/` with the default inputs.

## Rule census (AGENTS.md, item 14)

Classes: E = enforced by a hook or test (shorten to a pointer); P = a procedure (move to a skill); M = the model does it without the rule (retire); K = evidence that it changed an outcome since 2026-12-04 (keep); N = no evidence (retire, or a review date).

| Rule | Class | Evidence |
|---|---|---|
| H1 Git history | E | settings deny rules, `worker_guard.py`, `agy_pretool_guard.py`, pre-push |
| H2 No reconnaissance | E (part) + K | `nipr_guard.py` NIPR-RECON; the judgment part has no test |
| H3 Secrets and personal data | E | content check (hook, pre-push, CI) |
| H4 Data boundary | E (part) | content check site-path kind; the rest has no test |
| H5 NIPR code safety | E | `nipr_guard.py` |
| H6 Gov platform | E (part) | `fleet_guard.py` (PS 5.1 parse, ASCII), ps51 workflow |
| H7 Untrusted input | N | no test, no log row found |
| H8 Guards stay intact | K | kit PR 560 finding, F1 (not enforced) |
| H9 True reports and approval | N | no test found |
| D1 Act | P | `session_checkin.sh` (SessionStart hook) |
| D2 Fleet-first reuse | E | `check_fleet_reuse.py` |
| D3 Two lanes | P | deliver "Merge lanes" |
| D4 Text people read | E | `check_instructions.py` |
| D5 Versions | P | deliver release steps |
| D6 Round cleanup | P | already a pointer to `docs/rules/rounds.md` |
| D7 Save in repo | P | handoff skill |
| D8 Claim first | P | `writer_check.sh` (warns only) |
| D9 Role titles | E (part) | `scripts/build_teams_card_test.py:154` (Teams cards only; READMEs and app UI have no check) |
| D10 App UI | E | `anax_stub.py ui`, `build_teams_card.py --check` |
| D11 Fresh review | K | `docs/reviews/2026-12-12-agents-test.md` (`/code-review` found 8 of 11 known findings, `reviewer` 4 of 11) |
| D12 Kit files | P | kit-update skill |
| PR1 Fleet choices | N | no log row found |
| PR2 Central log | P | project-log skill |
| PR3 Rule freeze | N, review date 2026-12-24 | expires |
| PR4 Local checks | K | the 2026-12-10 decision; this audit's CI reading follows it |

Counts: E 10 (4 of them part), P 8, M 0, K 4, N 4 (H2 counts under E and K: 26 counts for 25 rules). Hard rules change only by the Administrator's exact text (no retire proposal for H7 or H9; a test or a log row is the REC).

## Step 3: assumptions

| Assumption | Where | Source | Confidence |
|---|---|---|---|
| The guards keep guard files intact | AGENTS.md hard rule 8 | none for writes; F1 dry test shows no block | low (measured false) |
| `docs/tools.md` lists every kit script | `docs/tools.md:3` (rule T1) | 2026-11-23 measurement | low (F2) |
| The check baseline covers the lane | `.check.state.json` | 2026-12-04 REC to re-record, not done | low (F4) |
| Fix-of-a-fix measures rework | full-audit.md "Fleet audit" | none | low (F9) |
| Tokens = bytes / 4 | `scripts/check.sh:665` | none named | medium |
| pytest-xdist is absent in the cloud, so cli_tests runs serial | `scripts/check.sh` cli_tests WARN | the 2026-12-04 decision | high |
| AGENTS.md kit cap 1,920 = 2,000 less the header | `scripts/check.sh:669-670` | the Administrator, 2026-12-07 | high |
| The hook finishes inside its 10 s timeout | `scripts/check_content.py:155` (budget 8 s) | measured 0.09 s max | high |
| Hosted CI jobs do not start in a private repo; the kit runs them | `.github/workflows/check.yml:4,19` | the Administrator, 2026-12-09 | medium |
| The rule freeze ends 2026-12-24 | AGENTS.md Project rules | the 2026-12-10 decision | high |

## Proposals (none made)

| # | What | Lane | Weaker check |
|---|---|---|---|
| P1 | Guard self-protection: extend `receipt_write` (`scripts/check_content.py:168`) to a guard-path list (the hard rule 8 list), for Write, Edit, NotebookEdit, MultiEdit and Bash write forms; AG reaches it through `agy_pretool_guard.py:408`. Candidates: (a) deny everywhere (stops approved guard work in the kit too); (b) deny only kit-owned paths in a synced repo, from `.check.lock` (the kit repo stays open); (c) deny with a named override that the Administrator sets. A Bash pattern is bypassable (an interpreter can write a file), so it is a speed bump, not a wall. Test: the 11 paths of F1 deny; a docs path allows | A (guard tightening; freeze allows a guard fix) | no |
| P2 | Re-measure `docs/tools.md`: drop the 5 dead rows, add the 12 missing rows, write the retire / shrink / keep lines | A (docs) | no |
| P3 | Fix the 15 dead pointers and the retired term of F3 | A (docs) | no |
| P4 | Re-record the check baseline on a quiet machine (3 full runs) | A | no |
| P5 | After the freeze: shorten the 6 fully enforced E rules to pointers and move the 8 P rules into their skills, to meet the 1,920 cap | B (rule text) | no |
| P6 | `audit-duplicate-ignore: docs/account-skills/**` in `.check` | B (hides files from a scan) | yes (scan) |
| P7 | Fix-of-a-fix: count only commits that name the fixed commit, or change the same lines (`git blame`), not the same file | A (skill text after the freeze) | no |
| P8 | Clear the 24 code-standard soft findings and the 2 ruff E501 lines | A | no |
| P9 | Run the archive step dry run for `docs/reviews/` (55 files, 3.43 MB) | A (dry run), then the Administrator | no |

## Draft `docs/tools.md` verdict lines (fleet audit item; REC, not a decision; `docs/tools.md` not edited)

| Check (check.sh step) | REC | Evidence |
|---|---|---|
| self-tests (48 `--test` steps, cli_tests) | keep; speed: cli_tests is 44.5 of 54.7 s (serial) | CHECK_ALL run 2026-12-14; 41 failed CI "Repo checks" jobs in 30 d (logs not read) |
| code standard | keep; clear the debt (P8) | 24 soft findings, a WARN on every run |
| python lint (ruff) | keep | 2 E501 lines open |
| shellcheck (WARN) | keep | 38 notes, most `scripts/fleet_test.sh` SC2317 |
| bandit, gitleaks | keep | standard tools; 1 bandit CI failure in 30 d |
| skills well-formed | keep | passes |
| deny rules (`check_blocks.py`) | keep | one list for settings and hooks |
| usaf palette, fleet reuse, app tiles, generated marks | keep | brand and Default 2 checks; pass |
| release guard | keep | refused the tag 2 times in the v2.0.0 release (plan Part C4) |
| AGENTS.md cap | keep; the text must shrink (P5) | over both caps, a soft WARN on every run |
| decisions approval quote (`log_check.py`) | keep | WARN at `docs/DECISIONS.md:28` |
| lessons checks | keep | passes; no catch measured |
| content check (hook, pre-push, CI) | keep; tighten (P1) | 8 failed CI content jobs in 30 d; F1 gap |
| workflow pins | keep | pins every caller to `kit_tag` |
| instructions | keep; clear the 22 WARNs (P3) | 15 dead pointers |
| project log, project checks | keep (skipped in the kit) | n/a |
| pr-guard (CI) | keep | 39 of 93 failed runs in 30 d |
| the audit skill | shrink: replace the fix-of-a-fix metric (P7); name a tool for the census and duplicate counts (`bloat_check.py` is gone, so Step 1 is hand-counted) | this audit |

## Tech-debt register

| Item | Owner | Review date |
|---|---|---|
| F1 guard self-protection | kit coordinator | 2026-12-24 |
| F4 stale baseline | kit coordinator | next quiet-machine session |
| F5 AGENTS.md over caps | the Administrator (rule text) | 2026-12-24 (freeze end) |
| F11 7 skills over 1,000 words | kit coordinator | next audit |
