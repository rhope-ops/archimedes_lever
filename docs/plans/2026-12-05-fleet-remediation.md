# Master Fleet Audit & Remediation Spec: `archimedes_lever` + 5 Private Synced Repos

**As of:** 2026-12-05 07:04 America/Chicago  
**Scope:**
- **Kit repo (public):** `rhope-ops/archimedes_lever` @ `ff1fe3c` (`KIT_VERSION: 25.1.2`, PR #361)
- **Private synced repos (5):** `rhope-ops/anax`, `rhope-ops/archon`, `rhope-ops/ion`, `rhope-ops/kanon`, `rhope-ops/schima` (all pinned in `.check.lock` to `a90973500a60512644508b4d1dbf0b2a87d1f3a0`, **95 commits behind** kit HEAD)
- **Private interface repo:** `rhope-ops/logs` (no `.check.lock`, interfaces via central log & `check_log.py`)

## Decisions and execution (the Administrator, 2026-12-05 07:14 CT)

Scope of these decisions: this plan only (kit and the 5 synced repos).

- DEC 1: execute all waves in this session, Lane C items as pull requests that wait for the Administrator's merge.
- DEC 2: prepare Lane C pull requests for: S1, S3, `.agents/hooks.json`, S9, S4/S7, S12, the private-repo "Results e-mail" rules and PFM/Maintainer role words, and the `PREFERENCES.md` / `.claude/settings.json` dedupe. Each pull request shows the exact text; the Administrator's merge approves it.
- DEC 3: private repos run PR CI (kit 25.0.2 + `RHOPE_READ_TOKEN`); the texts that say they skip it are fixed to match.
- DEC 4: the Administrator asks for one kit release after Waves 1-3 merge; then Wave 4 syncs all 5 private repos to it.
- DEC 5: keep ruleset 27586067 "require branches to be up to date" on (S17: no change).
- Already decided before this plan (not redone): the Order of authority "whoever asks" text and the standing approval in "Round email cleanup" (docs/DECISIONS.md 2026-12-04, rule precedence row). Section 3.1 item 4 below is therefore out of scope.

Execution: each wave is split into pull requests with disjoint files, one branch each (`antigravity/<topic>`), worked in parallel worktrees. Status of each pull request: the turn reports and docs/KIT_HANDOFF.md.

> [!IMPORTANT]
> **Guardrails for the acting model:** Follow `AGENTS.md` Hard Rules in every repo.
> - **Lane A** (non-rule docs): merge when green.
> - **Lane B** (code fixes, dead-code removal, speed-only check/CI changes that run the same checks at no new cost and weaken no guard): green + 0 MAJOR fresh review.
> - **Lane C** (any edit to `AGENTS.md` text, guard scripts, `.claude/settings.json`, `.agents/hooks.json`, `.check` allow/skip lines, fewer test cases, a scan removed from a path, or a GitHub ruleset setting): **stop and obtain the Administrator's explicit approval of exact text** before merging (all Lane C items are consolidated in §6).

> [!CAUTION]
> **Do Not Redo (Already Decided — do NOT re-propose without new evidence):**
> 1. **Do NOT shorten `AGENTS.md` Hard Rule bodies to pointers:** 297-run ablation (2026-12-04) proved every rule changes behavior.
> 2. **Do NOT remove the top-level `checks` gate job in `check.yml`:** GitHub ruleset `27586067` requires the exact status context `checks`; removing it blocks every merge.
> 3. **Do NOT unpin `PSScriptAnalyzer 1.23.0` in `toolchain.json`:** `archimedes_lever` has 0 `.ps1` files, but `toolchain.json` is the fleet pin used by all 5 private repos. Fix `session_checkin.sh:144` to actually check for it instead.
> 4. **Do NOT add `pytest-xdist` to the cloud setup script** (declined 2026-12-04) **or blindly enable `-n auto` in full-lane `check.sh`** (3×3 A/B test on 4 cores showed `-n auto` slowed full lane from `31.0 s` to `35.3 s`).
> 5. **Do NOT propose replacing kit scripts with `pre-commit`, `copier`, Renovate, or rulesets/CODEOWNERS** (rejected 2026-11-23 / 2026-12-03; `pre-commit` refuses when `core.hooksPath` is set).
> 6. **Do NOT propose `towncrier`** (pilot dropped 2026-12-03) **or a repo split** (declined 2026-12-04).

---

## Executive Summary

| Category | Quantified Footprint | Highest-ROI Fix |
|---|---|---|
| **Cross-repo kit duplication & drift** | 175 vendored kit copies (`1.12 MB`), 17 drifted locked files per repo, 168-commit-old workflow pins (`@bafe8f7b`), `ion` missing all 27 `permissions.allow` entries | Sync all 5 repos to next kit release + pin reusable workflows to new SHA + convert `anax/security.yml` to reusable caller |
| **Intra-kit & cross-repo code dupes** | 9 `git()` wrappers, 4 `.check` parsers, 4 duplicated CI workflow pairs, repeated tool pins (`toolchain.json` vs workflows vs `check.sh`), `code_standard.py` E501 copy (~110L), 4× `.txt`-only Anax bundle workarounds, 4× `ps51.yml`, 4× `release.yml`, 5× PSSA installers | Shared `scripts/_kit_lib.py`; call `reusable-*.yml` from kit workflows; native `--txt-only` in `anax`; reusable `ps51` & `release` workflows |
| **Slop & dead weight** | 31 unreleased `docs/changes/` notes, 128 KB `archive-index.md`, 135 KB cleanroom fixtures, orphaned NIPR-violating probe script, ~200L pre-2026-11-18 migration code, dead bash functions in `session_checkin.sh`, 4 dead `*.ps1` `.check` globs, 11.6 MB committed paste bundles | Prune dead code/files, roll release notes, delete orphaned probe & dead `.check` globs |
| **Rule contradictions & guard gaps** | 4 direct contradictions (private-repo PR CI, `Results e-mail` vs `Round email cleanup`, authority loops, role titles `PFM`/`Maintainer`/`the administrator`); 10 rule families duplicated in `PREFERENCES.md` (`29.2 KB`); **Antigravity runs 0 `.claude/settings.json` hooks** (missing `.agents/hooks.json`) | Resolve contradictions + add `.agents/hooks.json` (Lane C); deduplicate `PREFERENCES.md` and stale docs |
| **Measured speed bottlenecks** | Kit full lane: `108.8 CPU-s` (`31.0 s` on 4 cores; **`114.3 s`** on 2 cores due to 50 unbounded jobs); CI `checks` median `52 s`, CodeQL `54 s`; private `check.local.sh --fast` ignores `--fast` (`archon` `74.8 s`, `schima` `40.9 s`, `ion` `30.3–154+ s`); `kanon` spawns 98 interpreters; 0 CI caching | **S1** (skip redundant local full lane in public repos), **S2** (3-way CI shard), cap `check.sh` concurrency (`nproc`), **S4–S6** (self-test CPU cuts), **S8** (fast-lane changed-only `shellcheck`), honor `--fast` + batch `pwsh` in private repos, cache pip/gitleaks/PSSA in CI |

---

## 1. Duplications

### 1.1 Fleet-Wide Kit Duplication & Drift (Kit vs 5 Private Repos)

All 5 private repos share an identical `.check.lock` (`mode: cached`, `version: 25.1.2`, `commit: a90973500a60512644508b4d1dbf0b2a87d1f3a0`, 56 locked entries, 95 commits behind `ff1fe3c`):

- **175 vendored file copies (`1,174,225 B` / `1.12 MB`)** across the 5 repos (35 files × `234,845 B` each): `.claude/` (18 files, `132 KB`/repo), `scripts/` (3 files: `check.sh`, `git-hooks/pre-push`, `kit`, `60.5 KB`/repo), `docs/` (6 brand/standard files, `34.7 KB`/repo), `.agents/rules/` (4 files, `5.4 KB`/repo), `.github/workflows/` (3 files, `1.6 KB`/repo), `ruff.toml` (`382 B`/repo).
- **17 of the 35 vendored locked files are drifted** from kit HEAD in all 5 repos: `.agents/rules/*.md` (4), `.claude/rule-tests.md`, `.claude/skills/{audit,deliver,handoff,personal-data,round,rule-change}/SKILL.md` (6), `.github/workflows/{branch-cleanup,check,review-record}.yml` (3), `docs/brand/tiles.json`, `scripts/check.sh`, `scripts/git-hooks/pre-push`.
- **Reusable workflow pins are 168 commits behind kit HEAD:** All 5 repos pin `branch-cleanup.yml:L7`, `check.yml:L7`, `codeql.yml:L7`, `review-record.yml:L7` (and `security.yml:L7` in 4 repos) to `@bafe8f7b3fd89a84c63ebabd5d4e24c81c304912` (v25.1.0, 2026-12-02).
- **`anax/.github/workflows/security.yml` (`2,410 B`)** is an inline copy of `bandit` + `gitleaks` instead of a 314 B caller of `reusable-security.yml`.
- **`.claude/settings.json` drift:** `ion` has **0 `permissions.allow` entries** (vs kit's 27); `anax`, `archon`, `kanon`, `schima` have 14 `allow` entries (missing 15 kit entries); `kanon` and `schima` carry 3 extra tag `deny` rules absent from kit/`anax`/`archon`/`ion`.
- **`docs/FIRST_USE.md`:** 4 repos (`anax`, `ion`, `kanon`, `schima`) carry an identical `12,081 B` obsolete copy (`48.3 KB` total); kit trimmed it to `2,407 B` and `archon` deleted it.

### 1.2 Duplicate Rules & Instructions

| # | Duplicated Topic | Locations | Action |
|---|---|---|---|
| R1 | **10 rule families** (Decisions/REC, Assumptions, Fresh review/no nits, Personal data, True reports, Reuse/adversarial check, Rule proposals/A-B test, Delivery lanes) | `archimedes_lever/AGENTS.md` (`16.4 KB`) vs `archimedes_lever/PREFERENCES.md` (`29.2 KB`, 170L) | Keep `AGENTS.md` intact (ablation-proven); trim `PREFERENCES.md` to non-repo account behavior or pointers (Lane C). |
| R2 | **`PREFERENCES.md` internal duplication** | `PREFERENCES.md:85-110` (~2.7 KB) duplicates `docs/account-skills/{pages-and-tools,ship,where-to-save}/SKILL.md`; `:112-171` (59L, ~16 KB, >55% of file) duplicates `README.md:26-46` & `docs/DECISIONS.md` | Remove optional sections & link rationale to `README.md#why-the-rules-exist` (Lane C). |
| R3 | **Git delivery / merge lanes** | `docs/account-skills/ship/SKILL.md` (86L, 7.2 KB) vs `.claude/skills/deliver/SKILL.md` (109L, 16.3 KB) | Make `ship` delegate to repo `deliver` inside kit repos. |
| R4 | **End-of-turn summary / resume prompt / archive gate** | 5 places: `PREFERENCES.md:53-54,81-82`, `AGENTS.md:56`, `handoff/SKILL.md:24-29,43-52`, `deliver/SKILL.md:27`, `account-skills/turn-summary/SKILL.md:16-35` | Single source of truth in `turn-summary/SKILL.md`; link elsewhere. |
| R5 | **Fleet sync procedure (3× drifted)** | `README.md:48-92` (18 steps), `docs/MAINTAINER_RUNBOOK.md:42-54` (6 steps), `.claude/skills/kit-update/SKILL.md:29-39` (8 steps) | Canonical in `kit-update/SKILL.md`; link from `README.md` and `MAINTAINER_RUNBOOK.md`. |
| R6 | **NIPR / DoD365 guidance (4×)** | `docs/LESSONS_LEARNED.md:15-28`, `docs/nipr-hygiene.md:1-38`, `AGENTS.md:34-37`, `.claude/skills/round/SKILL.md:39` | Canonical in `docs/nipr-hygiene.md`; link elsewhere. |
| R7 | **`.agents/rules/*.md` restating skills** | `.agents/rules/ui-and-html.md:14` restates `verify/SKILL.md:49-60`; `.agents/rules/security-and-pii.md:9` restates `personal-data/SKILL.md:47` | Replace restated specs with 1-line pointers to the skill files. |
| R8 | **Guard-workaround MAJOR rule** | `.claude/agents/reviewer.md:19` and `.claude/skills/delegate/SKILL.md:79` | Keep in `reviewer.md`; link from `delegate/SKILL.md`. |
| R9 | **`Central log` project rule (5× verbatim)** | `anax/AGENTS.md:75`, `archon/AGENTS.md:77`, `ion/AGENTS.md:81`, `kanon/AGENTS.md:85`, `schima/AGENTS.md:79` | Parameterize via `.check` or one kit default (Lane C). |
| R10 | **`Results e-mail` / `Round results` (4×)** | `anax/AGENTS.md:85`, `ion/AGENTS.md:80`, `kanon/AGENTS.md:81` (+ `round/PROJECT.md:21`), `schima/AGENTS.md:80` | Delete all 4 once synced to kit `Round email cleanup` default (resolves timing conflict — §3.1). |
| R11 | **`Public repo` & `Code standard` project rules** | `anax/AGENTS.md:81-83`, `ion/AGENTS.md:75,79`, `kanon/AGENTS.md:74,84` | Remove parts already covered by kit `Data boundary`, `Secrets and personal data`, and `code_standard.py`. |

### 1.3 Duplicate Code & Overlapping Scripts in `archimedes_lever`

1. **9 separate `git()` subprocess wrappers** (`bloat_check.py:192`, `check_content_scan.py:799`, `code_standard.py:1241`, `kit_package.py:70`, `release_guard.py:38`, `stop_check.py:33`, `sync_baseline.py:250`, `token_log.py:511`, `worker_guard.py:395`) plus duplicate `is_kit()` (3×), `tracked_files()` (5×), `load_local()` (3×), `current_branch()` (2×), and verbatim 18-line duplicates `dod_security()`/`:207-225` vs `nipr_safe()`/`:227-245` in `check_settings.py`. **Fix:** Extract `scripts/_kit_lib.py`.
2. **Copy-pasted shell-slice parser:** `skill_slice_guard.py:39-99` duplicated in `token_log.py:214-268` with `# >>> sliced_skills: generated from ...` to bypass `bloat_check.py`. **Fix:** Import directly.
3. **Duplicate kit-cache / pip-install bootstrap:** `scripts/kit:10-32` vs `scripts/check.sh:108-149` (both + `reusable-check.yml:61` hardcode `https://github.com/rhope-ops/archimedes_lever`).
4. **Overlapping palette scripts:** `fulcrum_palette.py` (343L) vs `usaf_palette.py` (179L); `social_preview.py:36-46` hardcodes Fulcrum hex values instead of reading `docs/brand/fulcrum.json`.
5. **`scripts/log_check.py` (654L) vs `rhope-ops/logs/scripts/check_log.py` (116L):** `log_check.py:49-50` already defines central-log columns, yet `logs/scripts/check_log.py` reimplements a weaker parser missing `When` timestamp, `Type` enum, kebab-case `Arc`, non-empty `Evidence`, and unused-`Arcs` checks.
6. **Fragmented `.check` and `kit.config.json` parsing:** `.check` parsed in 4 places (`check_content_scan.py`, `check_settings.py`, `readme_script_check.py`, `grep` in `check.sh`); `kit.config.json` bypassed by inline `python3 -c` in `session_checkin.sh`, `check.sh`, and `kit`.
7. **`sync_baseline.py` (977L) vs `sync_merge.py` (288L) vs `drift.py` (319L):** `drift.py:63-84` duplicates `sync_baseline.py:734-785` header substitution; `## ` section splitting duplicated in 3 scripts.
8. **4 duplicated GitHub Actions workflow pairs (Opus S10):** `{check,security,codeql,review-record}.yml` duplicate `reusable-*.yml` (~150 dup lines, 9 of `bloat_check`'s long-line dupes, already drifted — e.g. `reusable-check.yml` has 25 min timeout & no `pytest`). **Fix:** Delegate via `uses: ./.github/workflows/reusable-*.yml` while keeping top-level `checks` gate job in `check.yml`.
9. **Linter & pin overlaps (Opus S12, S14):**
   - `code_standard.py:673-780` (~110L: `longest_line`, `width`, `ruff_ok`, `python_comments`) duplicates `ruff --select E501 --line-length <cap>` already run by `check.sh:357-358` (Lane C to remove).
   - Tool pins (`ruff 0.17.6`, `pytest`, `xdist`) are hardcoded across `toolchain.json`, `check.yml`, `release.yml`, `reusable-check.yml`, and `check.sh`. **Fix (S14):** Read from `toolchain.json` or enforce via self-test.
   - *(Clarification on security scanners: `bandit` and `gitleaks` run locally in `check.sh` and again in CI `security.yml` — CI `repo-checks` skips them; **S1** removes the redundant local run on public PRs. Keep both `gitleaks` and `check_content.py` — partial overlap only.)*

### 1.4 Duplicate Implementations Across the 5 Private Repos

1. **`scripts/anax_stub.py`:** 4× byte-identical `4,527 B` copies (`archon`, `ion`, `kanon`, `schima`).
2. **4× `.txt`-only paste-bundle workarounds** (`ion/scripts/build_paste_bundles.py` 202L, `kanon/scripts/build_paste_bundles.py` 125L, `schima/scripts/build_paste_bundles.py` 91L, `archon/scripts/check.local.sh:65-84`). **Fix:** Add native `--txt-only` to `anax/tools/anax_app.py`.
3. **4× hand-maintained `.github/workflows/ps51.yml`** (`archon`, `ion`, `kanon`, `schima`) and **4× standalone `release.yml`** (`anax`, `ion`, `kanon`, `schima`). **Fix:** Publish `reusable-ps51.yml` & `reusable-release.yml` in `archimedes_lever`.
4. **Identical 26-line `README summary lock` Python heredoc** in `ion/scripts/check.local.sh:21-46` and `kanon/scripts/check.local.sh:11-36`.
5. **5× duplicated PSScriptAnalyzer 1.23.0 install/lint logic** (`archon`, `ion`, `schima`, `anax`, `kanon`; only `ion` pins SHA-256 hashes).
6. **3× diverged Power Automate solution builders:** `ion/scripts/build_flow_solution{,_xml}.py` (617L), `kanon/scripts/build_flow_solution{,_xml}.py` (588L), `archon/scripts/build_flow_packages.py` (`6 KB`).
7. **`anax/scripts/no_recon.py` (86L):** Enforces fleet-wide Kit Hard Rule `No reconnaissance` only in `anax`. **Fix:** Move into `archimedes_lever/scripts/nipr_guard.py`.

---

## 2. Slop, Dead Code, Orphaned Files & Bloat

### 2.1 Dead / Unused / Untested Code in `archimedes_lever`

- **`scripts/session_checkin.sh` dead bash functions tested instead of live code:** `header_value()` (`:42-47`), `title_lines()` (`:50-62`), `kit_line()` (`:73-85`) are never called live (`:264-303` reimplements them in inline Python), yet `--test` (`:181-201`) tests the dead bash functions.
- **`scripts/session_checkin.sh:140-144` truthfulness bug:** `ag_vm_line()` checks `pwsh ruff shellcheck bandit gitleaks` (never `PSScriptAnalyzer`) yet prints `PSScriptAnalyzer ... ready`.
- **Unreferenced / untested scripts:** `scripts/build_fleet_preview.py` (299L, 0 refs, no `--test`, hardcoded sibling paths), `scripts/social_preview.py` (230L, 0 refs, `--test` not in `check.sh`), `scripts/rule_ablation.py` (319L) + `rule_ablation_cases.json` (491L, `self_test()` not in `check.sh`).
- **Phantom dependency in `scripts/check.sh:287`:** `selftest fleet_harvest` lists nonexistent `scripts/fleet_harvest_parse.py`.
- **~200+ lines of obsolete pre-2026-11-18 migration code** in `scripts/check_settings.py` (`OLD_CODE`, `OLD_AUDIT`, `OLD_CHECK`, `code_from_old:283`, `audit_from_old:381`, `old_json:500`, `old_settings:548`, `migrate_plan:572`).
- **Obsolete reference:** `scripts/sync_merge.py:99` still references deleted `scripts/pii_guard.py`.
- **17 `shellcheck` warnings** emitted on every `check.sh` run (`check.sh:216`, `check_sh_test.sh:14,40,126,261`, `git-hooks/pre-push:103,226,238-251,286`, `session_checkin.sh:154,155,214,239`).

### 2.2 Slop in `archimedes_lever` Docs, Configs & `.claude/`

- **Orphaned probe script violating NIPR hygiene:** `scripts/probes/RHOPE-shell-v2-1-probe.txt` (`15,227 B`) — unreferenced anywhere and violates `docs/nipr-hygiene.md:17` / `docs/LESSONS_LEARNED.md:22`. **Action:** Delete.
- **31 unreleased `docs/changes/*.md` notes (`132 KB`)** unrolled while `KIT_VERSION` stays at `25.1.2`.
- **4 misplaced project-specific plans in kit:** `docs/plans/2026-12-04-{archon,ion,kanon,schima}-screens-v2-1.md` (`22.4 KB`).
- **`docs/reviews/` bloat (`500 KB`):** `archive-index.md` (`128.3 KB`), `2026-12-01-cleanroom-trial-2/inputs.json` (`104.1 KB`) + `2026-12-01-cleanroom-trial/` (`30.5 KB`), plus 4 unarchived Nov 19–30 plans/audits.
- **`.claude/settings.json` (178L) redundant globs:** 4 `allow` entries for `session_checkin.sh`, 2 for `first_use_check.py`, 7 `git diff` variants; overlapping `deny` globs for force-push, `stash`, `restore`, `branch -D`, `checkout --/.`, `hookspath`.
- **`.check.state.json` loose baseline:** `script_lines.baseline: 30000` (2026-11-25) vs actual `27,020` lines (~3,000 lines of slack).
- **Stale repo names:** `kit.config.json:15-18` (`SPAR`, `65-601.Z`, `36-3003.Z`, `archimedes_plugins`), `docs/brand/usaf.{json,css}` (`SPAR`, `ICF`), `social-cards.json`/`marks.json`/`handoff/SKILL.md:48` (`90-161.Z`), `docs/tools.md`/`check-config-schema.md` (`RADE`, `90-161.Z`, `33-332.Z`, `ICF-Source`).
- **Stale docs & dead links:** `docs/KIT_HANDOFF.md` (stuck at `2026-12-03` / `25.1.0`), `docs/tools.md` (2026-11-23 snapshot, 5 rows with `0` lines, refs deleted `log_check_plan.py` & `GEMINI.md`), `docs/FILES.md` (`20` vs actual `43` rule-test scenarios, omits `round` & 12+ files), `PREFERENCES.md:114` broken anchor `README.md#the-lessons-behind-the-rules`, `ship/SKILL.md:86` dead `evals/`, `skill-quality/SKILL.md:28` dead `references/schemas.md`, `AGENTS.md:75` template leftover `scripts/check.local.sh`, `docs/account-skills/instructions/SKILL.md` (3L stub).

### 2.3 Slop in the 5 Private Synced Repos

- **Dead `.check` globs (0 matches)** in all 4 app repos: `archon/.check:19`, `ion/.check:17`, `kanon/.check:48`, `schima/.check:17` (`code-generated: *paste/*.ps1`).
- **Log archive inconsistency:** `schima/docs/LOG.md` duplicates `logs/log/archive/schima.md`; `archon/docs/LOG.md` is missing from `logs/log/archive/archon.md`.
- **Drifted `docs/brand/workspace-shell.md`** in `archon` (`1.8 KB`) and `schima` (`1.5 KB`) vs kit (`3.8 KB`).
- **Committed monolithic paste bundles (`11.6 MB` total):** `kanon` `3.10 MB`, `ion` `3.67 MB`, `archon` `1.55 MB`, `schima` `3.32 MB`.
- **Bloated `requirements.txt`:** `kanon` (`536L / 42.4 KB`), `schima` (`239L / 19.5 KB`) vs kit/`archon`/`ion` (`95L / 7.6 KB`).
- **Redundant double check:** `anax/scripts/check.local.sh:43-44` runs `code_standard.py --test` and `code_standard.py` after `check.sh` already ran them.

---

## 3. Poorly Constructed Rules, Guard Gaps & Implementations

### 3.1 Rule Contradictions & Guard Gaps (Lane C for Rule/Guard Changes)

1. **Antigravity runs 0 repo agent hooks (Opus GAP — security risk):** `.claude/settings.json` enforces `check_content.py --hook`, `skill_slice_guard.py`, `preview_guard.py`, and `stop_check.py`, but **no `.agents/hooks.json` exists** for Antigravity. In AG sessions, only git `pre-push` catches PII (at push time, not on write/send). **Fix:** Add `.agents/hooks.json` calling the same scripts (Lane C).
2. **Private-repo PR CI (direct contradiction):** `docs/nipr-hygiene.md:29`, `docs/LESSONS_LEARNED.md:10`, `docs/KIT_HANDOFF.md:7`, `reusable-check.yml`, and `docs/templates/workflows/check.yml` say private repos run PR CI automatically; `AGENTS.md:26,52`, `deliver/SKILL.md:26,28,65`, `personal-data/SKILL.md:13,16`, `docs/FILES.md:37,39,43`, and `archimedes_lever/.github/workflows/check.yml:4,19,36` say private repos skip PR CI.
3. **`Results e-mail` vs `Round email cleanup` (timing contradiction):** Kit HEAD `AGENTS.md:57` (2026-12-04) trashes round emails **immediately during intake**; 4 private repos (`anax`, `ion`, `kanon`, `schima`) trash **after all results are on `origin/main`**.
4. **Order of authority & Hard-rule delegation loops:** `AGENTS.md:16` (`"whoever asks"` exception) conflicts with `PREFERENCES.md:23` and `account-skills/{ship,turn-summary}/SKILL.md`; Hard Rule `AGENTS.md:29` delegates standing approval to Default `AGENTS.md:57` despite `AGENTS.md:23`; `pages-and-tools/SKILL.md:10` ("add none of your own") conflicts with `verify/SKILL.md:39-60` + brand tokens.
5. **Role-title violations (`AGENTS.md:39` mandates `"the Administrator"`):** `kanon/.claude/skills/{round,deliver,verify}/PROJECT.md` & `kanon/.check` use **`the PFM` / `PFM`**; `anax/.check:12-13` uses **`Maintainer`**; `MAINTAINER_RUNBOOK.md:48`, `PREFERENCES.md:5,19`, `README.md:46,98`, `FILES.md:11` use lowercase **`the administrator`**.
6. **`.check` DoD key drift:** `AGENTS.md:34-37` triggers on `dod-security: on`/`nipr-safe: on`/`preset: dod`, while `.check:6` and `personal-data/SKILL.md:13-14` only document `profile: dod`.
7. **Changelog edit contradiction:** `deliver/SKILL.md:85` forbids editing `docs/CHANGELOG.md` outside release PRs; `docs/MAINTAINER_RUNBOOK.md:98` instructs editing it on config changes.
8. **Missing rules in prompts & broken cached-mode path:** `turn-summary/SKILL.md:22-28` omits `CHALLENGE`; `.claude/agents/reviewer.md` omits the wording-nit ban; `kanon/.claude/skills/deliver/PROJECT.md:8` calls unvendored `python3 scripts/check_content.py` (use `scripts/check.sh --content`).
9. **5 untested rules** (`bloat_check.py --lint`): `No reconnaissance`, `Gov platform`, `Work claim`, `Round email cleanup`, `Central log`.
10. **Mega-skills & unmeasurable rules:** `deliver/SKILL.md` (`16.3 KB`) and `audit/SKILL.md` (`22.2 KB`) mix unrelated triggers; `PREFERENCES.md:46` ("stop at 50 API calls") has no counter; `deliver/SKILL.md:29,33` manual `Hand steps:`/`Friction:` PR diffing is unscripted.

### 3.2 Poorly Constructed Script Implementations

- **Oversized monoliths:** `bloat_check.py` (`1,644L`), `token_log.py` (`1,616L`), `code_standard.py` (`1,511L`), `check_content{,_scan}.py` (`1,545L`), `sync_{baseline,merge}.py` (`1,265L`), `nipr_guard.py` (`807L` incl. 300L inline tests), `build_site.py` (`743L`).
- **Fragile regex/character parsing:** `code_standard.py:370-442` (`brace_functions`/`count_braces`) breaks on JS regex literals, template strings, block comments, bash heredocs, and `case` patterns; `skill_slice_guard.py:31-99` & `token_log.py:215-268` split shell commands without quote awareness.
- **Uncached regex compilation in hot path:** `check_content_scan.py:765,770` (`scan_text()`) recompiles `name_re` and `allow_res` on **every file** and **every changed file per commit**.
- **Subprocess-per-item loops:** `check_content_scan.py:934,979-988` (up to 5 `git` subprocesses + full-tree `git ls-tree -r -l -z` per commit), `sync_baseline.py:293`, `token_log.py:1124-1126`, `worker_guard.py:429-431`, `reusable-branch-cleanup.yml:31-49` (4 serial `gh api` calls per branch even when `ahead == 0`).
- **Per-step timing baseline noise (Opus S15):** `bloat_check.py --compare` compares individual step wall times from a 50-way parallel run against baselines, firing false slow-run alarms (16 steps warned while total `31.0 s` beat baseline `50.2 s`).
- **Mutable global & swallowed errors:** `sync_merge.py:102,123` mutates global `REPLACED_HOOKS`; `session_checkin.sh:322,330` swallows `SystemExit` on `check_lock.main()`/`check_content.main()` and records timing baseline *before* `git fetch`/`git ls-remote` finish; `first_use_check.py:145` & `sync_merge.py:246` swallow bare `Exception`.

---

## 4. Measured Speed Gains

### 4.1 Combined Benchmark Measurements (`2026-12-05 06:45–06:55 America/Chicago`)

**A. `archimedes_lever` Deep Profile (4-core Linux box + GitHub Actions API last 100 runs, Opus):**
- Local full lane (`scripts/check.sh`): **`31.0 s` wall** (`30.1–32.5 s`, 3 runs) = **`108.8 CPU-s`** (`90.0 s` user + `18.8 s` sys; 4-core floor ~`27 s`).
- Serial per-step breakdown (`CHECK_SERIAL=1`, `121 s` total):
  - `check.sh self-test`: **`29.2 s`** (54 inner `check.sh` runs in temp repos; `15.6 s` solo floor)
  - `cli_tests self-test`: **`17.6 s`** (`sync_test.py` alone `14.5 s` — 33 full kit syncs + `shutil.copytree` of `7.1 MB` repo)
  - `check_content self-test`: **`14.4 s`** (~`8 s` planned wait for default timer, `:1093-1110`)
  - `token_log self-test`: **`12.0 s`** (`7.8 CPU-s` + sleeps `:282-311`)
  - `code_standard self-test`: **`11.5 s`** (`14.7 CPU-s`)
  - `merge_rows self-test`: **`9.2 s`** (`case_fuzz` spawns **300 subprocesses** = `9.87 s` of `10.8 s`, `:134-137`)
  - `drift` `4.2 s`, `release_guard` `3.1 s`, `bandit` `2.7 s`, `shellcheck` `2.2 s`, other 41 steps `15.9 s` combined.
- Fast lane (`scripts/check.sh --fast`): **`2.8 s`** on 4 cores (`shellcheck` `2.5 s`, `code standard` `1.7 s`); **`6.19 s`** on 2 cores.
- GitHub Actions CI: required `checks` median **`52 s`** (max `85 s`; `repo-checks` `33 s`, `check.sh` `29 s`); non-required `CodeQL` median **`54 s`** (max `80 s`, `analyze` `32 s`).
- PreToolUse hooks (median of 7): Bash `73 ms + 37 ms`, Edit `76 ms + 86 ms`; `session_checkin.sh` `583 ms` (4 cores) / `0.73 s` (2 cores) + 1 manual model turn.

**B. 2-vCPU Contention & 5 Private Synced Repos (2-vCPU VM, AG):**
- `archimedes_lever` full lane on 2 vCPU: **`114.32 s`** (baseline `50.2 s`, **+127%**) because `check.sh:223-233` launches all **50 background jobs simultaneously with no concurrency cap**, thrashing 2 cores (`check.sh self-test` `113.4 s`, `merge_rows` `92.8 s`, `check_content` `89.5 s`, `token_log` `86.5 s`, `code_standard` `85.3 s`, `cli_tests` `81.3 s`).
- Private repo `scripts/check.local.sh --fast` wall times:
  - `archon`: **`74.8 s`** (ignores `--fast`; separate sequential `pwsh` per `Test-*.ps1` + 9 sequential `schima_stub.py` calls)
  - `schima`: **`40.9 s`** (ignores `--fast`; runs full suite on every push)
  - `ion`: **`30.3 s`** (first run) / **`>154 s`** (isolated `pwsh tests/Run-Tests.ps1` at 99% CPU; ignores `--fast`, spawns 3 sequential `pwsh` processes)
  - `kanon`: **`1.3 s`** (`--fast`); full lane spawns **30 `pwsh` + 68 `python3`** sequential processes (`tests/run*.sh`)
  - `anax`: **`0.1 s`** (`--fast`); full lane double-runs `code_standard.py` + network canary.

### 4.2 Ranked Speed Optimizations (Merged)

| Priority | ID | Optimization | Target File(s) | Lane | Expected Gain |
|---|---|---|---|---|---|
| **P0** | **S1** | **Stop redundant local full lane before merge in public repos** (CI already runs `check.sh` on head; keep local full lane for private repos) | `AGENTS.md`, `.claude/skills/deliver/SKILL.md` | **Lane C** | **-31 s to -62 s** agent wait per public PR. |
| **P0** | **F1** | **Honor `--fast` in `archon`, `ion`, `schima` `check.local.sh`** (smoke/changed PS tests on push; full suite on full lane/CI) | `{archon,ion,schima}/scripts/check.local.sh` | **Lane B** | **-30 s to -150 s** per `git push`. |
| **P0** | **F2** | **Batch `pwsh` invocations into 1 session per repo** (`archon` per-file loop, `ion` 3 processes, `kanon` 30 `pwsh` + 68 `python3`) | `archon/scripts/check.local.sh`, `ion/scripts/check.local.sh`, `kanon/tests/run*.sh` | **Lane B** | **-20 s to -90 s** per full check. |
| **P0** | **F3** | **Cap `check.sh` concurrency** to `MAX_JOBS=$(nproc)` (`wait -n` semaphore in `run()`) | `archimedes_lever/scripts/check.sh:223-233` | **Lane B** | **~50–60% faster** full lane on 2-core VMs (`114 s` → `~45–55 s`); stops CPU thrash. |
| **P0** | **S2** | **Shard CI `repo-checks` into 3 parallel matrix jobs** (`CHECK_SHARD=i/3`, separating `check.sh`, `cli_tests`, `code_standard` self-tests); **keep exact top-level `checks` gate job name** | `archimedes_lever/.github/workflows/{check,reusable-check}.yml`, `scripts/check.sh` | **Lane B** | CI `checks` median `52 s` → **`~25–30 s`** (`check.sh` `29 s` → `12–16 s`). |
| **P1** | **S6** | **`check_sh_test.sh`: parallel case groups + `fakebin` PATH stubs** where ruff/shellcheck/bandit/gitleaks are not under test | `archimedes_lever/scripts/check_sh_test.sh` | **Lane B** | Drops solo floor from `15.6 s` → **`~5 s`**. |
| **P1** | **S5** | **`sync_test.py`: build synced project once in `setUpClass`** + ignore `docs` in `copytree` (`:299`) where unused | `archimedes_lever/scripts/sync_test.py` | **Lane B** | **-6 CPU-s** (`~1.5 s` wall on 4 cores). |
| **P1** | **S4** | **`merge_rows_test.py`: run 300 fuzz cases in-process** + keep 5 end-to-end CLI subprocess tests | `archimedes_lever/scripts/merge_rows_test.py` | **Lane B** (Lane C if CLI count drops) | **-9.5 CPU-s** (`~2.4 s` wall on 4 cores). |
| **P1** | **S3** | **Move CodeQL to weekly + `workflow_dispatch`** (keep `bandit` on PRs; keep `reusable-codeql.yml` unchanged) | `archimedes_lever/.github/workflows/codeql.yml` | **Lane C** | **-20 s** PR wait + ~1 runner-min/PR. |
| **P1** | **S8** | **Fast lane: run `shellcheck` only on changed shell files** (full lane & CI still check all) | `archimedes_lever/scripts/check.sh:368-379` | **Lane B** | **-1.1 s to -3 s** per push (`2.8 s` → `1.7 s` on 4 cores). |
| **P1** | **F4** | **Cache pip, `gitleaks`, `PSScriptAnalyzer`, and kit clones in CI**; stop installing full `requirements.txt` for `bandit`; stop double-installing `requirements.txt` in `schima/release.yml` | `.github/workflows/*.yml` across kit & 5 repos | **Lane B** | **-30 s to -90 s** per CI job. |
| **P1** | **F5** | **Hoist regex compile out of `scan_text()`** + replace per-commit `git ls-tree -r -l -z` with `git diff-tree` / `cat-file --batch` | `archimedes_lever/scripts/check_content_scan.py:765-770,934,979-988` | **Lane B** | **2×–5× faster** multi-commit `pre-push` content scan. |
| **P1** | **F6** | **Eliminate redundant forks in `check.sh`:** 1 `python3` + 1 `ruff` in `python_lint`/`shell_lint`; bash `case` in `touched()` (~90 `grep` forks); batch `check_blocks --placeholders`; avoid tar/untar in `gitleaks_tracked` | `archimedes_lever/scripts/check.sh` | **Lane B** | **-2 s to -8 s** per run. |
| **P2** | **S9** | **Run `session_checkin.sh` as a 3rd `SessionStart` hook** instead of manual turn 1 tool call | `.claude/settings.json`, `AGENTS.md` | **Lane C** | Saves **1 full model turn** per Claude session. |
| **P2** | **S15** | **Compare lane total only in parallel full-lane timing baselines** (or compare per-step only in `CHECK_SERIAL=1`) | `archimedes_lever/scripts/bloat_check.py` | **Lane B** | Eliminates false slow-run alarms. |
| **P2** | **S16** | **A/B test `pytest-xdist` in CI** (`-n 2` vs serial; local 4-core test showed `-n auto` was `4 s` slower) | `archimedes_lever/scripts/check.sh:306-310` | **Lane B** | **0 to -4 s**; avoids regression. |
| **P2** | **S7** | **Unit-test timer parser in `check_content_test.py` & trim sleeps in `token_log_test.py`** (do after S6) | `scripts/check_content_test.py`, `token_log_test.py` | **Lane C** | **-8 s** solo step time. |
| **P2** | **S11** | **Call `python3 .../check_content.py --hook` directly** in PreToolUse hook (drop bash wrapper) | `.claude/settings.json` | **Lane B** | **-5 to -10 ms** per tool call. |
| **P2** | **F7** | **Consolidate `anax/window.yml`** (4 `windows-latest` jobs → 1–2); remove redundant `code_standard.py` in `anax/check.local.sh:43-44`; parallelize `token_log_line` with `git fetch` in `session_checkin.sh` | `anax/window.yml`, `anax/check.local.sh`, `archimedes_lever/scripts/session_checkin.sh` | **Lane B** | Saves 2–3 Windows VM boots/PR + up to `30 s` check-in tail latency. |
| **P2** | **S17** | **Review ruleset `27586067` `strict_required_status_checks_policy`** (keep vs off vs merge queue) | GitHub branch ruleset | **Lane C** | ~1 min saved per concurrent open PR per merge. |

---

## 5. Sequenced Remediation Plan (Executable by Next Model)

### Wave 1 — Kit Local Speed & Dead-Code Cleanup (`archimedes_lever`, **Lane B**)
1. **`scripts/check.sh`:** Add `MAX_JOBS=$(nproc)` semaphore (`:223-233`), `CHECK_SHARD=i/N` support (**S2**), changed-only `shellcheck` in fast lane (**S8**), bash `case` in `touched()`, single `code_standard.py` + `ruff` invocation in `python_lint`/`shell_lint`, remove phantom `fleet_harvest_parse.py` (`:287`), fix all 17 `shellcheck` warnings.
2. **Self-test speedups:** **S5** (`sync_test.py` `setUpClass`), **S6** (`check_sh_test.sh` parallel groups + `fakebin`), **S15** (`bloat_check.py --compare` total-only in parallel mode), **S16** (A/B test `xdist` in CI).
3. **`scripts/check_content_scan.py`:** Precompile `name_re`/`allow_res` once outside `scan_text()`; replace per-commit `git ls-tree -r -l -z` with `git diff-tree` / `cat-file --batch`.
4. **`scripts/session_checkin.sh`:** Delete dead bash functions (`header_value`, `title_lines`, `kit_line`) & test live Python; fix `ag_vm_line()` to check `PSScriptAnalyzer`; stop swallowing `SystemExit`; parallelize `token_log_line` with `git fetch`; record timing after `wait`.
5. **Dead code & slop:** Delete `scripts/probes/RHOPE-shell-v2-1-probe.txt`; delete pre-2026-11-18 migration code in `check_settings.py` & merge `dod_security()`/`nipr_safe()`; remove `pii_guard.py` ref & mutable `REPLACED_HOOKS` in `sync_merge.py`; ratchet `.check.state.json` `script_lines.baseline`.
6. **Verify:** Run `bash scripts/check.sh` 3 times and record before/after wall time.

### Wave 2 — Kit Deduplication & CI Speed (`archimedes_lever`, **Lane B**)
1. Extract `scripts/_kit_lib.py` (shared `git()`, `tracked_files()`, `is_kit()`, `current_branch()`, `load_local()`, unified `.check` + `kit.config.json` reader).
2. Import `sliced_skills` in `token_log.py` from `skill_slice_guard.py`; merge `fulcrum_palette.py` + `usaf_palette.py`; read `fulcrum.json` in `social_preview.py`.
3. **CI sharding, dedupe & caching (S2, S10, S14, F4):** Shard `repo-checks` into 3 matrix jobs while preserving top-level `checks` gate job; have `{check,security,codeql,review-record}.yml` call `reusable-*.yml`; add `cache: 'pip'` + `actions/cache` for `gitleaks`, `PSScriptAnalyzer`, and kit clones; stop installing full `requirements.txt` for `bandit`; enforce `toolchain.json` single-source pins (**S14**).
4. Add `reusable-ps51.yml` and `reusable-release.yml`; move `anax/scripts/no_recon.py` check into `nipr_guard.py`.
5. **Verify:** `bash scripts/check.sh` + PR CI green (confirm status context `checks` reports cleanly).

### Wave 3 — Kit Docs & Approved Lane C Rule/Guard Changes (`archimedes_lever`)
1. **Lane A (no approval needed):** Clean stale repo names (`SPAR`, `65-601.Z`, `36-3003.Z`, `90-161.Z`, `33-332.Z`, `ICF-Source`, `RADE`, `GEMINI.md`); update `KIT_HANDOFF.md`, `FILES.md`, `tools.md`; fix broken links (`PREFERENCES.md:114`, `ship/SKILL.md:86`, `skill-quality/SKILL.md:28`); move 4 app-specific v2.1 plans to their repos; archive closed Nov reviews/cleanroom fixtures; roll 31 `docs/changes/*.md` into next release; add wording-nit ban to `.claude/agents/reviewer.md` and `CHALLENGE` to `turn-summary/SKILL.md`.
2. **Lane C (apply only items approved from §6):** Apply approved edits (`S1`, `S3`, `S4`, `S7`, `S9`, `S12`, `S17`, `.agents/hooks.json`, PR CI alignment, `PREFERENCES.md` dedupe, `.claude/settings.json` cleanup, 5 untested rules).

### Wave 4 — Fleet Sync Across All 5 Private Repos (`anax`, `archon`, `ion`, `kanon`, `schima`)
1. Tag new `archimedes_lever` release after Waves 1–3; run `kit-update` across all 5 private repos (updates `.check.lock`, 17 drifted vendored files, `AGENTS.md`, `.claude/settings.json` — restoring `ion`'s 27 `allow` rules — and workflow pins from `@bafe8f7b` to new SHA).
2. Convert `anax/security.yml` to `reusable-security.yml`; migrate `ps51.yml` and `release.yml` to reusables.
3. Trim/remove `12 KB` `docs/FIRST_USE.md` copies; delete dead `code-generated: *paste/*.ps1` `.check` lines; sync `workspace-shell.md` in `archon` & `schima`.
4. **Approved Lane C:** Remove the 4 superseded/contradictory `Results e-mail` / `Round results` project rules; fix `PFM` → `the Administrator` (`kanon`) and `Maintainer` → `the Administrator` (`anax/.check`); fix `kanon/.claude/skills/deliver/PROJECT.md:8` (`scripts/check.sh --content`).
5. Archive `archon/docs/LOG.md` into `rhope-ops/logs/log/archive/archon.md` and delete duplicate `schima/docs/LOG.md`.

### Wave 5 — Private-Repo Speed & Tooling Consolidation (`anax`, `archon`, `ion`, `kanon`, `schima`, `logs`, **Lane B**)
1. **`anax`:** Add native `--txt-only` to `tools/anax_app.py`; remove redundant `code_standard.py` double-run (`check.local.sh:43-44`); consolidate `window.yml` (4 Windows jobs → 1–2); delete `anax/scripts/no_recon.py`.
2. **`archon`, `ion`, `kanon`, `schima`:** Replace the 4 `.txt`-only bundle workarounds with `anax_stub.py --txt-only`; implement real `--fast` filtering in `archon`, `ion`, `schima` `check.local.sh`; batch `pwsh` into 1 process per repo (`archon`, `ion`, `kanon`) and batch `archon`'s 9 `schima_stub.py` calls; deduplicate `ion`/`kanon` `README summary lock` heredoc & `build_flow_solution*.py`; prune `kanon`/`schima` `requirements.txt`.
3. **`rhope-ops/logs`:** Wrap `archimedes_lever/scripts/log_check.py` from `logs/scripts/check_log.py` and add content-check CI to `logs/.github/workflows/check-log.yml`.

---

## 6. Consolidated Lane C Approval Checklist (Present Once to the Administrator)

Before applying any item below, show the Administrator exact diff/rule text and wait for explicit approval:

1. **S1 (Skip redundant local full lane in public repos):** Update `AGENTS.md` `Checks` + `deliver/SKILL.md` steps 3–4 (saves `31–62 s`/PR).
2. **S3 (CodeQL weekly instead of per-PR):** Remove `pull_request` trigger from `archimedes_lever/.github/workflows/codeql.yml` (saves ~`20 s` PR wait + 1 runner-min/PR).
3. **Antigravity hooks GAP:** Add `.agents/hooks.json` running the same PreToolUse/Stop guards as `.claude/settings.json`.
4. **Private-repo PR CI alignment:** Resolve contradiction across `AGENTS.md`, `deliver/SKILL.md`, `personal-data/SKILL.md`, and `check.yml`.
5. **Private-repo `Results e-mail` / role-title cleanup:** Remove the 4 superseded `Results e-mail` / `Round results` project rules (`anax`, `ion`, `kanon`, `schima`) in favor of kit's `Round email cleanup`; replace `PFM`/`Maintainer` with `the Administrator`.
6. **S9 (`SessionStart` hook for `session_checkin.sh`):** Add 3rd `SessionStart` hook in `.claude/settings.json` + update `AGENTS.md` `Start of session` (saves 1 model turn/session).
7. **S4 / S7 (Self-test subprocess & wait reductions):** Approve reducing `merge_rows_test.py` CLI subprocesses from 300 → 5 (295 in-process) and unit-testing `check_content_test.py` default timer waits.
8. **S12 (`code_standard.py` E501 removal):** Delete ~110L duplicate line-width check in `code_standard.py:673-780` (already enforced by `ruff --select E501`).
9. **Rule/config hygiene:** Deduplicate `PREFERENCES.md` vs `AGENTS.md`; simplify `.claude/settings.json` redundant globs; resolve `.check` `profile: dod` vs `preset: dod` & Order of Authority wording; add tests for 5 untested rules.
10. **S17 (GitHub ruleset `27586067`):** Decide whether to keep `strict_required_status_checks_policy: true`, turn it off, or enable merge queue.

## 8. Adversarial check results (fresh research agent, 2026-12-05 07:15 CT)

| Item | Verdict | Scope change |
|---|---|---|
| New `_kit_lib.py` | SMALLER | No new locked file. The 9 `git()` helpers behave differently; keep them. Dedupe only identical helpers into an existing shared module. |
| Reusable ps51 / release workflows | SKIP (release), SMALLER (ps51) | No reusables. Each repo may move its ps51 logic into one repo-owned entry script later. |
| anax `--txt-only` | SMALLER | One `--no-ps1-twin` option in anax; each repo removes its workaround when it re-locks. |
| Palette checker merge | SMALLER | `usaf_palette.py` imports `contrast()` from `fulcrum_palette.py`; no merge. |
| Kit workflows call reusable twins (S10) | SKIP | Keep the direct workflows (a same-repo `./` call runs the PR-head copy and changes the `checks` context). Fix only the drift between twins. |
