# archimedes_lever full audit (Claude), 2026-12-04

Requested by the Administrator on 2026-12-04 at 19:17 CT. Run on main 920b1d2, at 464 commits since the last audit (a9bc776, 2026-11-29). Method: `.claude/skills/audit/SKILL.md`, Steps 1 to 3, with Step 4 as PR 349. Work split: Opus covered rules, contradictions, dead code and the archive (Step 2 items 1-4, 12, 15, 16). One Sonnet agent covered measurements and the other items. A second Sonnet agent did the rule scan. Every finding cites a path:line, a count or a time.

## Summary

| Measure | Before | After (PR 349) | Budget |
|---|---|---|---|
| Start read (~tokens) | 4,759 | 4,759 | 5,500 |
| Rule bullets: AGENTS.md / Project rules | 36 / 2 | 36 / 2 | guide 28 |
| Full lane / fast lane (s) | 57-78 / 2.8 (see note) | not re-measured | baseline 4.2 (stale) |
| Duplicate lines | 16 | 16 | 20 |
| docs/reviews files / words | 213 / 113k | 118 / 61k | none |
| Real contradictions / tensions | 0 / 8 | 0 / 8 (rule text, needs approval) | |
| Meta-rules (override/precedence) | 30 in 7 clusters | same | |
| Dead scripts | 0 of 62 | 0 | |
| Dead references | 3 | 1 (AGENTS.md "Decide" label; rule text) | |
| Removals proposed / approved / made | 95 + 9 / 95 / 95 | | |
| Key assumptions high / medium / low / untraced | 4 / 4 / 3 / 1 | | |

Timing note: the two full-lane runs (78.3 s and 57.0 s) ran at the same time as a second full lane on the same 4 cores, and pytest-xdist was missing on this box. Treat them as an upper bound, not a regression. PR 334 measured 28-30 s with xdist.

## Top findings, ranked by value

1. **The history was never archived (fixed in PR 349).** 16 stale reviews and 79 conflict/debt records of merged changes were removed: 51.7k words, 322 KB, 95 files. Each one keeps a row in `docs/reviews/archive-index.md`. The records had been kept "until phase 3 decides", and that decision was never recorded. The gate (`scripts/bloat_check.py:734,1120`) only reads the hash of an open branch.
2. **Precedence is spread across 30 meta-rules.** Skills have no rank in the AGENTS.md "Order of authority". There are 7 clusters. The "skill holds under pressure" clauses mostly restate hard rules. REC: one ladder line that ranks skills, and point the pressure clauses at the hard rule they protect. This is rule text, so it needs the Administrator's exact-text approval.
3. **8 rule tensions where copies drifted.**
   - Merge authority: AGENTS.md:25 differs from `.agents/rules/git-and-prs.md:11`.
   - Reviewer tier: AGENTS.md:53 says "tier >= author". `deliver:16` uses haiku.
   - "Administrator may change anything" (AGENTS.md:48) sits next to "hard rules change only by text edit" (:23).
   - Log location: AGENTS.md:63 differs from :84.
   - Release steps: MAINTAINER_RUNBOOK differs from the deliver weekly release.
   - Removals: AGENTS.md:59 differs from `audit:93`.
   - Round email trash vs the approval rule.
   - Plan home.
   - Root cause: 21 rules are stated in 2 or more places. The worst: git history in 7 places, fresh review in 7, merge lanes in 6.
4. **The baselines are stale.** The check baseline is 4.2 s for 14 steps, but the lane now has 51 steps. Every run prints SLOWER warnings, and those warnings are noise. REC: re-record on a quiet box that has xdist.
5. **pytest-xdist is not installed in this cloud box.** cli_tests falls back to serial: 45 s alone, 78 s under contention, against 10 s with xdist. The Administrator declined adding it to the cloud setup on 2026-12-04, so the serial fallback is the expected path. No proposal.
6. **The start read is growing.** It is 4,759 tokens, 87% of the cap, and up 960 tokens since the 2026-11-13 trim. AGENTS.md has 36 bullets against a guide of 28. About 14 rules are enforced by a check and could become pointers. About 8 are procedures that could move to skills. These are proposals only (rule text).
7. **The debt register has no owners.** Of 35 `*-debt.md` files, 0 name an owner or a review date. 8 items are still open. Examples: `readme-scripts:` lines in 3 fleet repos, and the `claimed:*` labels.
8. **CI duplication.** bandit and gitleaks run in both check.sh and security.yml. This is on purpose, for local/CI parity. The ruff pin is hand-copied in 5 places. REC: a drift test of the pins against `toolchain.json`.
9. **Stale assumption: private repos and CI.** check.yml and security.yml skip private repos (`private == false`). That dates from before GitHub Pro (2026-12-04).

## What the roast got wrong

- Dead code: 0 dead scripts. All 62 are run by check.sh, a hook, a skill or bootstrap. No `_old`/`_v2` helpers were found.
- Contradictions: 0 where an agent cannot obey both rules.
- 66k words: agents load 4.8k tokens per session. The rest is read on demand or is history.
- Repo weight is fine: no file over 330 KB. docs/brand/marks (2.0 MB) is used by marks.py, tile_check and bootstrap.

## Open questions (with REC)

1. Precedence fix (finding 2) and the 8 tension fixes (finding 3) as one rule-text PR, with the exact text shown for your approval. **REC: yes.**
2. Re-record the check baseline so it covers all 51 steps, on a quiet box. **REC: yes.** (pytest-xdist in the cloud setup was declined on 2026-12-04; not re-proposed.)
3. Add owner and review date to the debt template. **REC: yes.**
4. Private-repo CI guards after GitHub Pro. **REC: decide when the first private repo wants Actions.**

## Not done
- The rule census by evidence (keep or retire for each rule) needs project-log rows: 14 rules are unclassified.
- Skill-use counts from session records (`list_events`) were skipped to save usage.
- Timings were not re-recorded (contended box).
- 2 kit-sync bundles (ion, sofos) in Project files were not checked.
- The stale remote branch `claude/token-usage` is left as is.

---

# Appendix A: contradictions, meta-rules, dead references (Opus + Sonnet scan)

## Doc words (git ls-files, `wc -w`, *.md only; 222.5k words total)

| Group | Words | Who reads it |
|---|---|---|
| AGENTS.md + NEXT_PROMPT/KIT_HANDOFF | 2.5k | Every agent, every session (bloat_check: ~4,759 tokens incl. skill names) |
| Kit skills (13) + agents + .agents/rules + rule-tests | 22.5k | On demand, one skill at a time |
| README, PREFERENCES, SECURITY, docs/*.md (FILES, tools, FIRST_USE, runbook ...) | 27k | People; agents only when linked |
| docs/account-skills (copies of account skills) | 10.3k | Source copies; the account loads its own |
| templates, github, plans, brand | 2k | Bootstrap and pages |
| History: docs/reviews 113k, DECISIONS 25k, CHANGELOG 8.6k, LOG 7.9k, changes 2.8k | 158k | Read on demand; never at start |

So "66k" = the 64k of live docs. 96% of all words are never loaded at session start.

## (a) Contradictions: 0 real, 8 tensions worth a fix

Checked and not real: (1) "current message wins" vs skills that "hold under pressure". spec:3 is a trigger line, not a refusal; ship:18 and turn-summary:14 restate hard rules (git history, true reports); where-to-save:68-74 answers agent-invented hurry, and where-to-save:39 obeys an explicit "keep it here". Redundant, not contradictory. (2) Plan home and session-only deliverables: the order of authority resolves them.

Tensions (obeyable but confusing):
2. Merge authority: AGENTS.md:25 allows PRs of "an earlier session of the same approved plan"; .agents/rules/git-and-prs.md:11 allows only "this session or its subagents".
3. Reviewer tier: AGENTS.md:53 "tier >= author"; deliver:16 starts review on `haiku`; ship:44 and PREFERENCES:158 "never lower".
4. Hard rules change "only by text edit" (AGENTS.md:23) vs "The Administrator may change anything" (AGENTS.md:48).
5. Plan home: AGENTS.md:58 docs/plans or docs/reviews; handoff:16 NEXT_PROMPT is "the plan's canonical place"; where-to-save puts plans in Claude Docs.
6. Project log: AGENTS.md:63 "docs/LOG.md" vs AGENTS.md:84 "docs/LOG.md is a read-only archive"; README.md:32 "the public docs/LOG.md".
7. Release: MAINTAINER_RUNBOOK says the Administrator tags by hand and edits CHANGELOG; deliver:85-93 has a weekly agent release from docs/changes notes.
8. Removals: AGENTS.md:59 "Delete obsolete items in-commit" vs audit:93 "Do not remove ... until the Administrator approves".
9. Round email cleanup (AGENTS.md:57, trash without asking; approved 2026-12-04) vs the approval rule for data writes (AGENTS.md:29). Approved, but the line does not say it is a standing approval.
Others: private-repo PR checks (README:169 vs KIT_HANDOFF), question count (PREFERENCES "all in one round" vs FIRST_USE/spec "4 at most"), end-of-turn labels ("Decide" in AGENTS.md:56, not in turn-summary), UI preview, handoff timing, role word in runbook, deeper-version offer.

## (b) Meta-rules: 30 in 7 clusters

| Cluster | Count | Says |
|---|---|---|
| A Order of authority | 7 | repo > account; ladder in AGENTS.md:12-19 |
| B Current message wins | 6 | the message overrides defaults |
| C Hard rules never relax | 8 | no request, plan or project rule relaxes them |
| D Administrator may override/deviate | 4 | "deviate if it serves", "may change anything" |
| E Rule-change gate | 6 | how a rule may change |
| F Skill rules hold under pressure | 8 | skill rules do not yield to a request |
| G Local layer beats kit | 5 | PROJECT.md, project rule, lock |

Disagreements: B vs F (the real contradiction), D vs C, G vs C (kit-update:32 "the project rule wins"), and skills have no rank in the AGENTS.md ladder at all. One ladder line that ranks skills fixes most of it.

## (c) Dead references and stale files: 3 confirmed

1. rule-change/SKILL.md:75 names `scripts/bloat_check_skills.py` (deleted 2026-11-27; `SINGLE_HOME` is now in scripts/bloat_check.py:169).
2. AGENTS.md:56 "Decide/Copy/Suggest per rule-change"; rule-change/SKILL.md has no "Decide" (0 matches).
3. docs/FILES.md:52 states the 450-line cap that code-standard.md:26 retired (DEC-LINES).
Checked and live (agent was wrong): `ui-design` (an account skill), GEMINI.md fill-ins (fleet repos have GEMINI.md), `user-standing-instructions` (Antigravity term), "kit 11.0.0" lines (version gates, still true).
Stale inventory: docs/FILES.md misses 16 of 62 scripts (check_blocks, check_lock, kit_package, release_guard, preview_guard ...). docs/tools.md is current (check T1 enforces it), so FILES.md duplicates it and drifts.

## (d) Archivable history (existing archive step, audit skill)

| Set | Files | Words | Test |
|---|---|---|---|
| Reviews dated <= 2026-11-26, linked by no live file, not read by a check, minus 2 plans with open boxes | up to 19 | ~24k | `grep` of every tracked file outside reviews/DECISIONS/LOG/CHANGELOG. Upper bound: 6 plans have no boxes and need the person test of the schedule; the kit's `archivable` lists 1 (it counts a no-box plan as open and a shallow clone as age unknown) |
| Conflict and debt records (`rule-conflict-check:` / `debt-check:`) | 80 | 33.5k | bloat_check.py:734 and :1120 look up only the hash of the current branch diff vs main; a merged hash is never looked up again |

The audit skill keeps set 2 "until phase 3 of the archival plan decides whether the gate needs records for merged hashes". The plan marks phase 3 done (PRs 214, 217) but records no such decision, so the row waits on nothing. The code answer is "no": only unmerged hashes are looked up. Archiving them changes an Administrator-approved schedule, so it is a separate choice. Count is all 80 files with the label, without a date filter; some are from this week.

## Duplicates: 21 rules stated in 2+ places
Worst: git history (7 places), fresh review (7), merge lanes (6), personal data (6), STE instructions (5). The drift between copies causes tensions 2, 3 and 7.

## Other leftovers
- Project files: 4 of 6 git bundles are merged (audit-wave2 PR 330, audit-wave4 PR 331, proposal-fixes PR 329, fewer-stops PR 335): delete. The 2 kit-sync bundles (ion, sofos) were not checked.
- Remote branch claude/token-usage with no open PR.
- The check-in printed AUDIT DUE (464 commits since the last audit, a9bc776). The full audit is about 1 hour of agent time; not started.

---

# Appendix B: measurements (Sonnet agent, read-only worktree)


Repo: rhope-ops/archimedes_lever at 920b1d2 (read-only worktree /tmp/claude-0/audit-wt, clean after all runs). Machine: 4 cores (`nproc` = 4), Python 3.13.18. Repo age: first commit 2026-11-11, last 2026-12-04 (24 days; the "no change in 90+ days" test finds nothing). Last audit: a9bc776, 2026-11-29; `bloat_check --time` says 464 commits since, AUDIT DUE.

Caveat on all times: this box has no `pytest-xdist` (`python3 -c 'import xdist.plugin'` fails), so the kit CLI tests run in the serial fallback. Numbers are from one run each, plus the run inside `--time`; the 3-run median was not taken (budget).

## 1. Report table (Before)

| Measure | Before | After | Budget |
|---|---|---|---|
| Start read (~tokens) | 4,759 (19,039 bytes) | n/a | cap 5,500, warn 5,000 |
| Rule bullets: AGENTS.md / Project rules | 36 / 2 (AGENTS.md 84 lines) | n/a | guide 28 (WARN), cap 50; lines cap 200 |
| Check lanes: fast / full (s), slowest step | fast 2.8 s wall (3.0 s `real`), slowest shellcheck 2.5 s; full 78.3 s wall (57.0 s inside `--time`), slowest cli_tests 78.1 s | n/a | baseline full 4.2 s (stale, see 2.6) |
| Duplicate lines (80+ chars, 2+ files) | 16 | n/a | 20 |
| Tracked files / size | 503 files / 6,555,141 bytes (6.5 MB); docs/ 4.82 MB; docs/reviews 213 files, 2.11 MB | n/a | none |
| Big files | 0 over 500 KB (largest 330,070 B docs/reviews/assets/2026-11-30-logo-preview.png) | n/a | 500 KB |
| Timing: each named operation (s) | bloat-brief 0.7 (baseline 0.1) SLOWER; check 57.0 in `--time`, 78.3 standalone (baseline 4.2) SLOWER; checkin 0.7 (baseline 0.6) ok | n/a | +25% and +0.5 s |
| Removals proposed / approved / made | 9 proposed / 0 / 0 (this part) | | |
| Rules removed or merged | 0 | | |
| Key assumptions: high / medium / low / untraced | 4 / 4 / 3 / 1 (section 4) | | |

Scripts: 27,193 lines in scripts/*.py and *.sh (baseline 30,000), 62 files, test files 7,772 lines (29%). Lint: 5 flags in 38 rule lines (all "untested").

## 2. Step 1 numbers

TIME lines (verbatim):
- `TIME  full lane 78.3 s wall; slowest: cli_tests self-test 78.1 s, check.sh self-test 47.3 s, code_standard self-test 33.5 s` (CHECK PASS: 50 passed, 1 skipped, of 51; `real 1m18.664s`, `user 1m33s`, `sys 0m34s`)
- `TIME  fast lane 2.8 s wall; slowest: shellcheck 2.5 s, code standard 1.3 s, content check 0.5 s` (14 passed, 2 skipped; 34 self-tests skipped as unchanged)

Baselines in `.check.state.json` "timings": check 4.2 s with 14 steps; push-guard 0.2 s; checkin 0.6 s; bloat-brief 0.1 s. The full lane now has 51 steps, so the 4.2 s baseline predates 37 of them: every step shows as +400% to +3,800% (e.g. drift self-test 14.9 s vs 0.4 s). The WARN line is therefore noise from a stale baseline, not a regression of those steps. The baseline was never re-recorded when steps were added (skill: "When a lane gains or loses a step, record its baseline again"). No `--record` was run.

Spread: wall 57.0 s (inside `--time`) vs 78.3 s (standalone): 37%, same commit, same machine. user+sys 128 s over 78 s wall means the 4 cores are saturated; wall time is CPU-bound, not step-count-bound.

Tracked files by size (top 15, bytes): logo-preview.png 330,070 (docs/reviews/assets); docs/DECISIONS.md 160,761; docs/assets/social-preview.png 119,516; docs/reviews/2026-12-01-cleanroom-trial-2/inputs.json 104,096; gamma-usaf-light.svg 84,169; gamma-black.svg 84,167; gamma-fulcrum.svg 84,162; gamma-usaf.svg 84,155; scripts/check_content_test.py 81,261; scripts/bloat_check.py 80,771; scripts/token_log.py 80,552; gamma-app-element-white.svg 77,803; docs/reviews/2026-11-30-theme-logos/gamma-tile_el_light.svg 77,726; gamma-tile_dot_light.svg 77,726; gamma-white.svg 77,614.

Session start read (`bloat_check --time`; bytes/4): AGENTS.md 15,938 B (~3,985 tokens); skill and agent descriptions 1,796 B (~449); docs/KIT_HANDOFF.md 721 B (~180); docs/NEXT_PROMPT.md 573 B (~143); CLAUDE.md 11 B. Total 19,039 B, ~4,759 tokens, 87% of the 5,500 cap. The last audit measured 3,256 to 3,799; AGENTS.md is now 24% above its post-trim figure (+960 tokens since 2026-11-13).

## 3. Findings by category

### Item 5: layered wrappers (call chains with times)
```
Hook, every Bash/Write/Edit/etc. call (PreToolUse, 4 entries, timeout 10 s each):
  bash check.sh --hook (0.060 s) -> python3 check_content.py --hook
  [Write|Edit] python3 check_instructions.py --hook (0.057 s)
  [Bash]       sh -c [ -f ] ; python3 skill_slice_guard.py (0.023-0.033 s)
Fast lane (pre-push, non-main branch; 2.8 s):
  pre-push (361 lines; checks fast-forward, identity, own tree) -> check.sh --fast [--no-content]
    -> 16 steps in parallel background subshells; each step = subshell -> python3|bash|ruff|shellcheck
    -> bloat_check.py --compare (one more python start) -> content check (pre-push, separate run)
Full lane (main push, merge-green, CI; 78.3 s):
  check.sh -> 51 steps (34 self-tests + code standard, ruff, shellcheck, bandit, gitleaks, caps, skills,
  deny rules, tiles, marks, release guard, log, decisions quote, plan coverage, content, instructions)
    -> check.sh self-test (47.3 s) -> check_sh_test.sh -> check.sh again in temp repos (CHECK_IN_TEST guards recursion)
    -> cli_tests (78.1 s serial) -> sync/bootstrap/lock/drift CLI tests, each copying the kit tree
```
Finding A (wrapper depth): the check.sh self-test runs check.sh inside temp repos (check.sh:314-315), and 3 of the CLI tests copy the whole kit tree (check.sh:169 comment). Evidence: check.sh self-test 47.3 s and cli_tests 78.1 s in the same run. Cost: these two steps set the full-lane wall. Fix: install pytest-xdist where the lane runs (see item 6); no check removed. Risk: none.

Finding B (same check, 3 places per change): `check.sh` 1d runs bandit and gitleaks (check.sh:384-397); `.github/workflows/security.yml` (lines 17-57) runs the same two; `check.yml` runs the full `check.sh` (line 32); the deliver skill step 4 (SKILL.md:28) runs the full lane by hand once. So one public-repo change runs bandit and gitleaks twice and the full lane twice (local head + Action), plus `release.yml:41` a third time at release. Why it exists: check.sh:19 says "the scans of .github/workflows/security.yml" (kept equal so a local pass predicts the Action); the fleet uses `reusable-security.yml`. Cost: CI minutes only (~2 jobs of a few minutes; not measured here). Proposal: keep (parity is the stated reason); the audit asks only that the Administrator confirm it. Risk: removal would break local/CI parity.

### Item 6: performance
- Slowest step: `cli_tests` (check.sh:307-313). Cause: on this box xdist is missing, so the serial fallback runs (check.sh:309 prints a WARN). The comment at check.sh:306 says "38 s to 10 s on 4 cores, 2026-12-03" with xdist. Profile: pytest serial of the same 4 files alone took 45.2 s (60 tests; `real 0m45.5s`, user 19.8 s, sys 17.3 s: 38% of CPU is kernel time from file copies). Top 3 costs (pytest --durations): bootstrap_cli_test::test_check_needs_no_deleted_kit_script 4.45 s; test_role_word_reaches_every_synced_file 2.03 s; test_dod_on_keeps_the_dod_group 1.87 s. Inside the full lane (4 cores shared with 33 other steps) the same step takes 78.1 s: contention adds 33 s.
- Top 3 costs of the full lane (all in parallel): cli_tests 78.1 s, check.sh self-test 47.3 s, code_standard self-test 33.5 s. check_content self-test 31.1 s, drift self-test 14.9 s, stop_check 10.0 s are next.
- Parallelism: steps already run as background subshells (check.sh:221-231), so the wall is the longest step under CPU contention. No step is left serial. The lever is CPU: `sys` time 34 s suggests temp-tree copies (3 sync/bootstrap tests copy the kit tree). Proposal: put `pytest-xdist` into the box bootstrap (`scripts/ag_setup.sh:47` reads toolchain.json; check why it did not install here) and order cli_tests first so it starts at t=0 (it already does).
- Process starts: `grep -c` of check.sh shows 106 lines naming python3/bash/ruff/shellcheck/bandit/gitleaks; 51 background subshells, each at least one interpreter start (python start = 0.016 s), so ~0.8 s of 128 s CPU: not a cost.
- Same step more than once per change: full lane runs by hand (1), in the Action on public repos (1), at release (1). The fast lane runs on every push (2.8 s).

### Item 7: dependencies
- requirements.txt (hash-pinned): bandit 1.9.4 and its transitive set (markdown-it-py, mdurl, pygments, pyyaml, rich, stevedore). `pip check` is run in security.yml:30. Nothing in scripts/*.py imports a third-party module (import census of 62 files: only stdlib and sibling scripts). So the file is for CI tooling only: used.
- pyproject.toml: name `archimedes-kit`, requires-python >=3.9, 2 console entry points; scripts use only stdlib (`zoneinfo` needs 3.9). Consistent.
- toolchain.json: ruff 0.17.6, shellcheck-py 0.9.0.6, bandit 1.9.4, pytest 9.1.1, pytest-xdist 3.8.0, gitleaks 8.30.1. Duplication of pins: ruff==0.17.6 appears in check.yml:28, release.yml:28, reusable-check.yml:32, check.sh:365 (message) and toolchain.json:5 (5 places); pytest/xdist pinned in check.yml:28 and check.sh:309. Why: toolchain.json is the source and `ag_setup.sh` reads it; the workflows hard-code (reason for hard-coding not found). Proposal: have a test compare the workflow pins to toolchain.json (drift check) instead of 5 hand copies. Risk: low.
- Gap: pytest and pytest-xdist are not in requirements.txt (not hash-pinned) while ruff is also not; only bandit is. Consistent with CI scope; not a bug.

### Item 8: repository weight
- No binary over 330 KB; tracked PNG/SVG/JSON dominate. docs/brand/marks: 93 files, 2,025,980 bytes (2.03 MB, not 2.2 MB), split by mark: alpha 14 / 250,799 B; core 13 / 405,758; delta 13 / 320,153; epsilon 13 / 112,138; gamma 13 / 578,962; rho 13 / 51,972; sigma 13 / 303,152; plus marks.json.
- Used? Each mark folder holds a master `<mark>-fulcrum.svg` and derived files; `scripts/marks.py` rebuilds the derived ones (marks.py:5 `--write`, :35 MARKS path) and `check.sh:424` runs `marks.py --check` in both lanes. `scripts/tile_check.py:6-11` reads `<mark>-app-*.svg`. `scripts/bootstrap.sh:160` copies `docs/brand/marks` to new projects. So all 93 are referenced by a check or the sync. Derived files are rebuildable from the master (about 6 of 13 per mark), so repo weight could drop, but they are synced to the fleet and the check compares them: removing them needs a design decision. Why they exist: DEC-brand/Generated marks (docs/reviews/2026-12-02-generated-marks-debt.md). Proposal: none; list as accepted weight.
- docs/reviews: 213 files, 2.11 MB (44% of docs/). One-off folders: 2026-11-30-theme-logos 58 files / 843,163 B and 2026-12-01-cleanroom-trial-2 108,891 B (only the cleanroom SKILL.md:8 mentions the second). Item 16 covers these (other auditor).
- docs/DECISIONS.md 160,761 B, docs/CHANGELOG.md 59,709, docs/LOG.md 46,856: not start-read (AGENTS.md:19 says read DECISIONS on demand), so no token cost.

### Item 9: CI
Workflows (11 files, 596 lines): check.yml (pull_request, dispatch; repo-checks and content-check jobs + a `checks` gate), codeql.yml (pull_request, dispatch), security.yml (pull_request, dispatch; bandit + gitleaks), review-record.yml (pull_request), release.yml (dispatch only; reruns check.sh at :41), branch-cleanup.yml (cron `17 9 * * *`, daily, plus dispatch), and 5 `reusable-*.yml` for the fleet. No `push` triggers: runs only on pull requests, as the item 9 test wants. Private repos skip check, security and codeql (`if: ... private == false`, check.yml:18 and security.yml). Overlap: bandit and gitleaks run in both check.sh and security.yml (finding B); the content check runs in the `content-check` job and (locally) in pre-push. 16 duplicate lines (budget 20) sit mostly in the reusable-versus-direct pairs (security.yml vs reusable-security.yml gitleaks download lines, codeql vs reusable-codeql action pins): the direct copy exists so the kit's own repo runs the same job as the fleet; reason for not calling the reusable one directly: not found. Minutes used vs budget: not measurable from here (no Actions API call made). Schedule: 1 daily job, branch cleanup; the reason is DEC of 2026-11-30 (branch-cleanup.yml:2).

### Item 10: process bloat
- Full-lane hand run before merge (deliver SKILL.md:28) duplicates the Action on public repos; the AGENTS.md:52 rule "pre-push runs the fast lane (do not pre-run)" avoids the worse case. Evidence of a hand step: 35 per-change fleet-debt records in docs/reviews (`*-debt.md`, 35 files; most state "fails nothing today") written by hand per kit change; a `debt-check:` line is script-read, but the prose is not. Proposal: a one-line generated debt record when a change leaves no failing repo. Risk: the gate reads the line.
- AGENTS.md "Work claim" (line 49) and "Round email cleanup" (line 57) each name a manual step with no script; the lint flags both as untested (below).

### Item 11: tech-debt register
35 `docs/reviews/*-debt.md` records; none carries an owner or a review date (grep for owner/review date finds 0 hits). Open items I can show are still open:
| Item | Where | Owner | Review date | State |
|---|---|---|---|---|
| ion/schima/kanon `.check` `readme-scripts:` lines not added | docs/reviews/2026-12-01-readme-script-debt.md:5-16 | not named (the Administrator adds `.check` lines) | none | open: check skips until added |
| TOKEN LOG DRIFT prints until a kit tag names rhope-ops/logs | docs/reviews/2026-11-30-skill-slice-debt.md:19 | the Administrator (publishes the tag) | none | open |
| Fleet repos keep old tiles until each session takes new marks | docs/reviews/2026-11-30-usaf-palette-debt.md:12 | per-app session | none | open |
| `claimed:*` labels do not exist in any repo | docs/reviews/2026-12-04-work-claim-debt.md:5 | none | none | created on first use |
| Brand checklist: "?" cells (private repos unread; 1024 PNG) | docs/reviews/2026-11-30-brand-kit-debt.md table | none | none | open (measured 2026-11-30) |
| shellcheck warnings, 17 WARN lines in the full run | e.g. scripts/session_checkin.sh:155,214,239 | none | none | open, warn-only |
| 36 rule bullets over the guide of 28 | `--rules` WARN | none | none | open |
| `.check.state.json` `code_standard.debt` is `{}` | file | none | none | zero debt |
The others (28) record "no repo fails a check" and have no open item that I could find in them. Proposal: add `owner` and `review` to the debt template.

### Item 13: context cost
Start read 4,759 tokens (section 2). The decision log is not imported: AGENTS.md:19 says "read docs/DECISIONS.md on demand, not at start", CLAUDE.md is 11 bytes (`@AGENTS.md`). Session hooks add output: SessionStart runs first_use_check (0.056 s) and the kit verify (`kit_package --verify`, rc=1 in this worktree because `archimedes_kit` is not installed, so a session here would run `check.sh --kit-install`; not run). The `skill and agent descriptions` cost 1,796 B (~449 tokens) every session; the skill bodies are loaded on demand (audit skill alone is 22,068 B ~5,500 tokens when invoked; deliver 16,282 B; instructions 11,902 B). Largest saving candidate: AGENTS.md 15,938 B at 36 rules, 960 tokens above the 2026-11-13 post-trim 3,256.

### Item 14: rule census
`--rules`: 84 lines, 36 bullets + 2 project rules (WARN: guide 28); the last audit (docs/reviews/2026-11-13-bloat-audit.md) reports the start read (3,740 to 3,256 tokens) and a count of rule paragraphs by section, not bullets, so a like-for-like bullet comparison is not available (not found). `--lint`: 5 flags, all "untested": No reconnaissance (AGENTS.md:36), Gov platform (:37), Work claim (:49), Round email cleanup (:57), Central log (:84); no near-duplicate or vague flag. Class counts (by name and the text of each bullet, my reading, not per-rule outcome evidence): enforced by a hook, check or script so shortenable to a pointer: about 14 (Git history :25, Secrets :26, Guards and checks :27, Instructions people follow :31, NIPR :34, Data boundary :35, Role titles :39, Checks :52, Caps and audit :62, Project log :63, Central log :84, Fleet choices :83, Rule text :32, Kit files :69); a procedure that could move to a skill: about 8 (Delivery :50, Batch delivery :51, Fresh review :53, Verification :54, Skills :55, Handoff :58, Work claim :49, Round email cleanup :57); keep-with-evidence or no-evidence: not determinable here, since evidence needs log rows per rule; 14 remain unclassified. The Administrator should run that part with the log.

### Item 17: agent-made helpers
Name test (`_old`, `_v2`, `_new`, `.bak`, `_copy`, scratch, debug) over 503 tracked files: 0 hits. `docs/reviews/2026-11-30-theme-logos/` (58 files, 843,163 B) and `docs/reviews/assets/2026-11-30-logo-preview.png` (330,070 B) look like one-off preview output; referenced only inside docs/reviews. Item 16 is the other auditor's, so no further action here.

### Item 18: defensive layering
Counts over scripts: 26 `except Exception`/bare/BaseException clauses (token_log.py 6, first_use_check.py 5, check_instructions.py 3, build_site.py 3, 1 each in sync_merge, sync_baseline, skill_slice_guard, preview_guard); 7 `except` followed by `pass`; 8 `|| true`; 55 `2>/dev/null`; 2 `contextlib.suppress`. Two are deliberate and documented: `skill_slice_guard` and `preview_guard` allow the call on any error (settings.json hook text and docs/reviews/2026-11-30-skill-slice-debt.md:"the guard allows the command on any error", so a broken guard cannot lock the session). The settings hook line also guards `[ -f "$f" ]` before each python call (4 hooks), duplicating the guard's own error path: the reason is cached-mode installs (the hook prints "cached mode: run scripts/check.sh --kit-install"). The 7 `except ...: pass` sites are not individually examined (budget); proposal: list them with line numbers in the next audit.

### Item 19: hooks and tools
Times (3 runs each, empty stdin): `check.sh --hook` 0.060 s (rc 0); `check_instructions.py --hook` 0.057 s; `skill_slice_guard.py` 0.022-0.033 s; `preview_guard.py` 0.023 s; `stop_check.py` 0.047 s (1 run; may have exited early on a minimal payload, so it understates a real Stop); `first_use_check.py` 0.056 s; `python3 -c pass` 0.016 s floor. Per Bash call: 0.060 + 0.023-0.033 = ~0.09 s; per Write/Edit: 0.060 + 0.057 = ~0.12 s. The PreToolUse matcher is one 1,000+ character regex naming 20+ tool patterns (settings.json:87); no evidence of unused entries. Permissions: allow 27, ask 2, deny 45 (settings.json 6,698 B). Of the 45 deny entries, about 20 are the same git command written twice (`git X*` and `git * X*`), because the matcher is prefix-based; the reason is the git-global-option bypass, so it is not removable. Skill use: no session records read (instruction says skip `list_events`).

### Item 20: delegation overhead
`.claude/agents/*` total 3,863 B (reviewer 1,749; scout 656; worker 1,458). Delegate skill 6,508 B; its Brief section points to AGENTS.md instead of restating it (SKILL.md:57,71). No restatement found; no per-session counts available. No finding.

### Item 21: output verbosity
Last 50 commits: 9,604 B total, subject median 68 chars (max 109), body median 150 B (max 723). Not verbose. Debt records total 54,203 B (35 files, ~1,550 B each), the verbose class (see item 10). NEXT_PROMPT.md is 24 lines of a 40-line budget and still holds template placeholders ({{PROJECT_NAME}}, {{DATE}}): in the kit that is the template, so by design.

## 4. Step 3: key assumptions

| # | Assumption | Where (path:line) | Source | Confidence |
|---|---|---|---|---|
| 1 | pytest-xdist is installed where the full lane runs, so cli_tests finishes in about 10 s | scripts/check.sh:306-309 | Comment "38 s to 10 s on 4 cores, 2026-12-03"; commit db135b8 (2026-12-04) | low: here xdist is missing, the lane took 78.1 s serial. Stale for this box |
| 2 | The check baseline (4.2 s, 14 steps) represents the full lane | .check.state.json timings.check | `--record` on 2026-11-2x; no re-record | low: stale; lane has 51 steps, 78.3 s now |
| 3 | The start-read cap of 5,500 tokens is the right limit | scripts/bloat_check.py:36-37; AGENTS.md | Kit caps (KIT_CAPS), no measurement of cost per token found | medium |
| 4 | bytes/4 approximates tokens | scripts/bloat_check.py (session load) | none found | medium |
| 5 | Private repos cannot run CI Actions in the free tier, so the Action skips them | .github/workflows/check.yml:18; security.yml | Administrator moved to GitHub Pro 2026-12-04 (docs/reviews/2026-12-04-work-claim-debt.md:5) | low: stale; Pro may allow private runs and rulesets |
| 6 | A hook that fails or is missing must not block the session (allow on error) | .claude/settings.json (4 hook commands) | docs/reviews/2026-11-30-skill-slice-debt.md | high |
| 7 | The 14-day / 300-commit audit cadence | .claude/skills/audit/SKILL.md "Due" | skill text; no `.check` override | high (464 commits since: past due by 164) |
| 8 | Python >=3.9 is enough for all scripts | pyproject.toml requires-python | stdlib-only import census; not tested on 3.9 | medium |
| 9 | One mark folder (13 files) must exist per mark and match the master | scripts/check.sh:424; scripts/marks.py:5-10 | generated-marks check passes (PASS in the run) | high |
| 10 | Four hooks at 0.02-0.06 s each are cheap enough per tool call | .claude/settings.json | measured here, 0.09-0.12 s per call | high |
| 11 | The `claimed:*` GitHub labels are created on first use | AGENTS.md:49; docs/reviews/2026-12-04-work-claim-debt.md:5 | text claims API behavior, not tested | medium |
| 12 | The sandbox lets session_checkin.sh write the hooks path | .claude/settings.json (excludedCommands) | 2026-11-13 audit: "Not tested: no bubblewrap" | untraced since then |

Counts: high 4 (6, 7, 9, 10), medium 4 (3, 4, 8, 11), low 3 (1, 2, 5), untraced 1 (12). Stale: 1, 2, 5.

Questions for the Administrator: (a) Re-record the check baseline after this audit (needs `--record`; 3 runs on a quiet box; 78 s vs 4.2 s)? Rec: yes, on a machine with xdist. (b) Install pytest-xdist in the cloud box setup so the 10 s path is the normal one? Rec: yes. (c) With GitHub Pro on private repos, should the `private == false` guard in check.yml and security.yml change? Rec: decide with the first private repo that wants Actions.

## 5. Proposals (none made; all need approval)
1. Re-record the stale check baseline and add steps added since (item 6; routine after fix, per the skill).
2. Install pytest-xdist where lanes run; cli_tests 78 s to about 10 s (item 6; same checks, guard file lane B).
3. Drift check of workflow pins against toolchain.json (item 7).
4. Debt template with owner and review date; one-line record when nothing fails (items 10, 11).
5. Move 8 procedure rules to skills and shorten 14 enforced rules to pointers (item 14; not done, proposal only; AGENTS.md "Rule text").
6. List the 7 `except: pass` sites with lines at the next audit (item 18).
7. Decide whether bandit/gitleaks stay in both check.sh and security.yml (item 5B).
8. Update the `private == false` guards after GitHub Pro (assumption 5).
9. Add rule tests for the 5 untested rules the lint names (item 14).
Chesterton's fence for each: the reason is given where found; "not found" for the reusable-versus-direct workflow pairs and the hard-coded workflow pins.
