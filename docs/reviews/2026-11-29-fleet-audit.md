# Fleet & Kit Audit Report (2026-11-29, Kit v16.0.5)

Written 2026-11-29 (America/Chicago) for `FLEET-MASTER-PLAN-v5.md` Batch F5-AUDIT (`Kit v16.0.5`).
Procedure: `.claude/skills/audit/SKILL.md` ("The full audit", "Fleet audit", "Rules for the auditor").
Base commit: `origin/main` `a9bc7766c2ab3a8071a0a5ac59bc4f9eba962b7f` (Kit `16.0.4` -> `16.0.5`).
Machine: 2-core Antigravity cloud VM (`nproc = 2`, shared host during Wave 1/Wave 2 runs).

## Summary Report Table

| Measure | Before (`16.0.4`, `a9bc776`) | After (`16.0.5` branch) | Budget |
|---|---|---|---|
| Start read (~tokens) | ~5,181 (20,724 bytes) | ~5,162 (20,648 bytes) | cap 5,500 (warn 5,000) |
| Rule bullets: AGENTS.md / Project rules | 30 / 1 (75 lines) | 30 / 1 (75 lines) | 200 lines (guide 28 / 15) |
| Check lanes: full (s), slowest step | `4.2` s (`check_content self-test` `4.1` s) | retained unchanged in `.check.state.json` (quiet-machine baseline kept under shared multi-agent VM load per `.claude/skills/audit/SKILL.md`) | warn only (+25% & >0.5 s) |
| Duplicate lines (80+ chars, 2+ files) | 51 | 51 | 20 (warn only) |
| Tracked files / size | 188 files / 2,341,286 bytes | 189 files / ~2.35 MB | no hard cap |
| Big files (over 500 KB) | 0 | 0 | 0 |
| Script lines (`scripts/*.py`, `scripts/*.sh`) | 21,183 | ~21,250 | cap 30,000 (`cap: true`) |
| Rule lint (`bloat_check.py --lint`) | 0 flags in 31 rule lines | 0 flags in 31 rule lines | 0 |
| Timing: each named operation (s) | `bloat-brief` 0.1, `check` 4.2, `checkin` 0.6, `push-guard` 0.2 | retained unchanged (`bloat-brief` 0.1, `check` 4.2, `checkin` 0.6, `push-guard` 0.2; not re-recorded under shared multi-agent VM load per `.claude/skills/audit/SKILL.md`, "Record only on a quiet machine") | warn only |
| Removals proposed / approved / made | 0 / 0 / 0 | 0 / 0 / 0 | Administrator approval required |
| Rules removed or merged | 0 | 0 | no rule-text change in PATCH |
| Key assumptions: high / medium / low / untraced | 4 / 2 / 0 / 0 | 4 / 2 / 0 / 0 | 0 untraced |

## Start-Read Breakdown

- `AGENTS.md`: 16,448 bytes (~4,112 tokens), 75 lines
- Skill and agent descriptions (`.claude/skills/*/SKILL.md`, `.claude/agents/*.md`): 2,095 bytes (~524 tokens)
- `docs/KIT_HANDOFF.md`: 1,521 bytes (~380 tokens), 26 lines (budget 40)
- `docs/NEXT_PROMPT.md`: 573 bytes (~143 tokens), 24 lines (budget 40)
- `CLAUDE.md`: 11 bytes (~3 tokens)
- Total: ~5,162 tokens (< 5,200 target, < 5,500 hard cap).

## Findings & Fixes Made in Kit v16.0.5

1. **DoD `profile: dod` `milhost` false-positive blocker in `scripts/nipr_guard.py:12` (FIXED).**
   - Evidence: `scripts/nipr_guard.py:12` contained a literal `.dps.mil` hostname in its module docstring, causing `scripts/check_content.py` (`milhost`) to fail in every `profile: dod` downstream repo (`36-3003.Z`, `65-601.Z`, etc.) and block `pre-push`.
   - Fix: replaced the literal hostname in the docstring with `https://<tenant>.example/sites/<name>`.
   - Verification: DoD-profile scan across all 70 kit-synced files (`COPY_FILES`, `COPY_IF_MISSING`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `README.md`, `scripts/*.py`, `scripts/*.sh`, `scripts/git-hooks/*`) reports **0 findings**; `python3 scripts/nipr_guard.py --test` and `python3 scripts/nipr_guard.py` pass.
2. **Developer-jargon lint in `scripts/check_instructions.py` (`F5-AUDIT.1`, ADDED).**
   - Evidence: numbered human procedures in downstream repos occasionally leaked raw protocol/PowerShell tokens (`Expected ETag`, `ETag conflict`, `0x100`, `@{triggerOutputs`, `@triggerBody()`, `Disconnect-PnPOnline`, `ReadSecurity`, `WriteSecurity`, `ClientFormCustomFormatter`).
   - Fix: added deterministic `jargon` finding to `scripts/check_instructions.py` for numbered human steps outside explicit developer reference docs (`DEV_DOC_PATH` / `DEV_DOC_MARKER`), with positive and negative self-tests in `scripts/check_instructions_test.py`.
3. **Duplicate lines (51 lines across 2+ files; budget 20, warn only).**
   - Evidence: top duplicate groups are workflow `if:` guards across `.github/workflows/{check,codeql,security}.yml`, log table headers across `docs/LOG.md` / `docs/templates/LOG.md` / `scripts/log_check.py`, CLI `ArgumentParser` boilerplate, and quoted rule proposals in `docs/reviews/2026-11-26-faster-fixes-plan.md` matching `.claude/skills/{audit,delegate,deliver}/SKILL.md`.
   - Disposition: accepted as tech debt (TD-1); no unapproved removals made.
4. **Largest tracked files (0 over 500 KB).**
   - Top 5: `docs/assets/social-preview.png` (115,069 B), `docs/DECISIONS.md` (106,452 B), `scripts/check_content_test.py` (76,619 B), `scripts/bloat_check.py` (76,206 B), `scripts/code_standard.py` (72,072 B).

## Remote Branch Audit (`rhope-ops/archimedes_lever`)

Verified after `git fetch --unshallow origin` and `git fetch origin '+refs/heads/*:refs/remotes/origin/*'` using `git merge-base --is-ancestor origin/<branch> origin/main`:

| Remote Branch | Head SHA | `is-ancestor` of `origin/main` | Action Taken | Notes |
|---|---|---|---|---|
| `origin/claude/magical-faraday-o9phhz` | `b0a7715` | UNMERGED | Untouched | Not an ancestor of `origin/main` |
| `origin/claude/token-usage` | `839e465` | UNMERGED | Untouched | Token-usage data branch |
| `origin/claude/tr-r2a-project-tools` | `406de50` | UNMERGED | Untouched | Tool-retirement research branch (not a git ancestor) |
| `origin/claude/tr-r2b-kit10-repos` | `9e26c25` | UNMERGED | Untouched | Tool-retirement research branch (not a git ancestor) |
| `origin/claude/tr-r4e-ion-benchmark` | `2d01d7b` | UNMERGED | Untouched | Tool-retirement research branch (not a git ancestor) |
| `origin/claude/tr-wa-linters` | `035f90b` | UNMERGED | Untouched | Tool-retirement worker branch (not a git ancestor) |
| `origin/claude/tr-wb-scanners` | `d071cb1` | UNMERGED | Untouched | Tool-retirement worker branch (not a git ancestor) |
| `origin/claude/tr-wc-sync-distribution` | `79c0eaa` | UNMERGED | Untouched | Tool-retirement worker branch (not a git ancestor) |
| `origin/claude/tr-wd-standard-replacements` | `8af375c` | UNMERGED | Untouched | Tool-retirement worker branch (not a git ancestor) |

Summary: **0** remote branches confirmed merged (`is-ancestor`); **0** deleted; **9** unmerged remote branches left untouched.

## Assumption Audit

| # | Assumption | Where Used | Source | Confidence |
|---|---|---|---|---|
| A1 | All kit-synced files must pass `check_content.py` under `profile: dod` with 0 findings. | `scripts/sync_baseline.py`, `scripts/check_content_scan.py` | Verified by DoD-profile scan across 70 kit files (2026-11-29) | High |
| A2 | `scripts/check_instructions.py` `jargon` lint should skip explicit developer reference docs by path or marker/H1 while flagging numbered human steps. | `scripts/check_instructions.py:is_dev_reference` | `FLEET-MASTER-PLAN-v5.md` Batch F5-AUDIT.1; covered by `case_jargon()` | High |
| A3 | Kit `AGENTS.md` session load stays under 5,500 cap (and < 5,200 target) without editing rule text in a PATCH release. | `AGENTS.md`, `docs/KIT_HANDOFF.md` | Measured `bloat_check.py --brief` (~5,162 tokens) | High |
| A4 | T2 script-line ceiling of 30,000 (`"cap": true`) covers current kit scripts with >8,700 lines headroom. | `.check.state.json`, `docs/DECISIONS.md` (2026-11-25) | Administrator decision 2026-11-25; measured ~21,250 lines | High |
| A5 | Remote `claude/tr-*` branches were squash-merged or superseded and await Administrator branch cleanup approval if deletion is desired. | `git branch -r` | `docs/reviews/2026-11-25-closeout-and-trim-proposals.md` (T12) | Medium |
| A6 | Existing quiet-machine timing baselines in `.check.state.json` were retained unchanged while running under shared multi-agent VM load; slow-run alerts remain warn-only. | `.check.state.json`, `.claude/skills/audit/SKILL.md` | Administrator decision 2026-11-16 ("warn only"); `.claude/skills/audit/SKILL.md` | Medium |

## Tech-Debt Register

| ID | Item | Evidence | Owner | Review Date |
|---|---|---|---|---|
| TD-1 | Duplicate lines above soft budget (51 vs 20), largely from closed plan quotes in `docs/reviews/2026-11-26-faster-fixes-plan.md` and shared workflow guards. | `python3 scripts/bloat_check.py` (2026-11-29) | the Administrator | 2026-12-13 |
| TD-2 | Session load (~5,162 tokens) is above the 5,000-token warning threshold (below 5,500 hard cap). | `python3 scripts/bloat_check.py --rules` (2026-11-29) | the Administrator | 2026-12-13 |
| TD-3 | 9 unmerged remote branches (`claude/tr-*`, `claude/magical-faraday-o9phhz`, `claude/token-usage`) remain on `origin`; delete any superseded `tr-*` branches only with Administrator confirmation. | `git branch -r` / `git merge-base --is-ancestor` (2026-11-29) | the Administrator | 2026-12-13 |
| TD-4 | Skill-use re-audit across fleet repos. | `docs/KIT_HANDOFF.md` | the Administrator | 2026-12-08 |
