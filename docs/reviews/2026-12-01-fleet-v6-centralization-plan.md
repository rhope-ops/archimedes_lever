# Fleet Master Execution Plan v6 — Kit v23.0.0 True Centralization, Blockers, `icf-source` Shutdown & DoD365 WinForms/HTML Fleet Build-Out

**Compiled:** 2026-12-01 09:38 CST (America/Chicago)  
**Supersedes:** `FLEET-MASTER-PLAN-v5.md` (2026-11-29) and `FLEET-HANDOFF-gen4-claude.md` (2026-11-30)  
**Source Audit:** [2026-12-01-fleet-kit-harness2-sme-audit.md](2026-12-01-fleet-kit-harness2-sme-audit.md)  
**Execution Mode:** Dedicated `/teamwork` parallel orchestrator session (`Model: "inherit"`, `Workspace: "inherit"`, disjoint-repo waves, One Batch = One PR, fresh independent reviewer via `define_subagent` on every Lane B/C PR)

---

## 0. Recorded Administrator Decisions (`2026-12-01 09:36 CST`) & Strict Boundaries

| Decision | Scope | Approved Mandate | Owner |
| :--- | :--- | :--- | :--- |
| **`DEC 1a`** | `archimedes_lever` + all consumer repos | **Kit `v23.0.0` 6-layer centralization:** per-commit cached runner (`~/.cache/archimedes-kit/<sha>/`) + thin `scripts/kit` shim; GitHub `workflow_call` reusable workflows (`8`-line callers); `<!-- dod -->` conditional `AGENTS.md` stripping (`< 4,800` tokens across all repos); drop kit self-tests & kit-only utilities from consumers; declarative `.check` presets (`preset: dod` / `web` / `kit`) + kit-path leak guard; single `toolchain.json` manifest. | `/teamwork` Wave 1 (`archimedes_lever`) + Waves 2–3 |
| **`DEC 2a`** | `archimedes_plugins` + `archimedes_lever` | **Centralized skill & agent distribution:** package the 12 kit skills + 3 agents + hook definitions into `rhope-ops/archimedes_plugins` (Claude Code marketplace) and copy pinned skills from `~/.cache/archimedes-kit/<sha>/` in `ag_setup.sh` (Antigravity). Consumer repos retain only per-repo `PROJECT.md` overrides. | `/teamwork` Wave 1 (`archimedes_plugins`, `archimedes_lever`) |
| **`DEC 3`** | `Harness²` | **OUT OF SCOPE HERE.** Handled by a separate Claude session via copiable prompt (governed `.claude/skills/harness-refine/SKILL.md` + optional offline synthetic kit benchmark). **Do NOT add Harness² files in this `/teamwork` run.** | External Claude session |
| **`DEC 4`** | `sofos-source`, `sofos` | **OUT OF SCOPE HERE.** Active Sofos session owns all edits to `sofos-source` and `sofos`. **Zero commits, PRs, or branches on `sofos-source` or `sofos` in this `/teamwork` run.** | External Sofos session |
| **`DEC 5`** | `icf-source` + `icf` | **Shut down & prep `icf-source` for permanent GitHub archive** (scrub `config/owner.json`, test fixtures, `.check` real-name entries, legacy role words, stale branches, failing CI, add Archive notice pointing to standalone `rhope-ops/icf`). Harden public `rhope-ops/icf` (`F03`: security headers in `_headers`, SHA-pinned `build.yml`, job-scoped permissions, v3 dark tile). | `/teamwork` Wave 1 |
| **`DEC 6`** | `SPAR`, `36-3003.Z`, `65-601.Z` (and all future products) | **Zero Power Apps for any current or future product.** All DoD365 products are **WinForms (PowerShell 5.1 / .NET Framework via Anax)** and/or **self-contained HTML** backed by SharePoint Lists + Power Automate standard connectors. Build out all three DoD365 repos (`SPAR`, `36-3003.Z`, `65-601.Z`) cleanly on `Kit v23.0.0` + `Anax` scaffold so they are ready for feature work. | `/teamwork` Wave 3 |
| **`DEC 7a`** | Durable audit + `/teamwork` handoff | Save audit + v6 plan in `archimedes_lever/docs/reviews/` (merged via Lane A PR) and Google Drive (`Rhope/Fleet/` + `Rhope/FLEET-MASTER-PLAN-v6.md`), then run Waves 1–3 via `/teamwork`. | This plan |

---

## 1. Source Accounting (`v5` / `gen4` / `2026-12-01 Audit` -> `v6`, Rule T7)

| Source Finding | Status in `v6` | Assigned Wave / Worker | Notes |
| :--- | :---: | :--- | :--- |
| `F01` Dead T6/T7 gate (`check.sh:355`) + 23 `DECISIONS.md` quotes + 4 repos' bottom-appended rows | **IN** | Wave 1 (`W1-KIT`) + Waves 2–3 | Fixed first before tagging `Kit v23.0.0`. |
| `F02` `sofos-source` phantom PII scan, `.check:14`, `16` `gitleaks` hits | **OUT (Delegated)** | External Sofos session (`DEC 4`) | Prompt handed to Administrator; zero contention. |
| `F03` Public `icf` missing `_headers` security headers & unsafe `build.yml` | **IN** | Wave 1 (`W1-ICF`) | SHA-pin actions, job-level perms, port CSP/nosniff headers. |
| `F04` `ion` `0`-asset `release.yml` + `engine-v58` lock missing `v60` Ion fix | **IN** | Wave 2 (`W2-ION`) | Relock to latest `anax`, harden `release.yml`, cut `v2.0.1-prepilot`. |
| `F05` Kit `v23.0.0` 6-layer centralization (`1a` + `2a`) | **IN** | Wave 1 (`W1-KIT`, `W1-PLUG`) + Waves 2–3 | Collapses ~148K duplicated lines; fixes global `pip` collision. |
| `F06` `icf-source` real name in `owner.json`/`.check` + shutdown prep | **IN** | Wave 1 (`W1-ICF`) | Clean repo & branches; report 1-click archive step to Administrator. |
| `F07` `11/11` repos over 5,500 tok + `sync_merge.py` 3 missing hooks + 8-repo stale `git tag` denies | **IN** | Wave 1 (`W1-KIT`) + Waves 2–3 | `<!-- dod -->` strip + Default-prose trim -> `< 4,800` tok. |
| `F08` `rhope-ops/logs` 58 missing fallback CSVs + corrupt AG backfill + 15 stale branches | **IN** | Wave 1 (`W1-LOGS`) | Harvest, quarantine corrupt rows, prune branches, fix `LOG.md:42`. |
| `F09` Flagship release/lock/hygiene gaps (`anax`, `kanon`, `ion`, `schima`, `archon`) | **IN** | Wave 2 (`W2-ANAX`, `W2-KANON`, `W2-ION`, `W2-SCH-ARC`) | `anax` `v61`, `kanon` `v0.9.1-prepilot`, `ion` `v2.0.1-prepilot`, `schima` `v0.5.1-prepilot`, `archon` bloat/doc fix. |
| `F10` Secondary DoD365 repos (`SPAR` Power Apps/RADE retirement + full repo build-out) | **IN** | Wave 3 (`W3-SPAR`, `W3-363003`, `W3-65601`) | Zero Power Apps; WinForms/HTML + DoD365 Anax-ready skeletons + `SPAR v0.1.0`. |
| `F11` VM `env-setup.sh` vs `GEMINI.md` contradiction | **IN** | Wave 1 (`W1-LOGS`) | Update script & `rhope-env` skill (`anax`, Drive denylist, cache dir). |
| `F12` Google `Harness²` governed skill + offline eval bench | **OUT (Delegated)** | External Claude session (`DEC 3`) | Prompt handed to Administrator. |
| `F13` `sofos*` palette/CI + `icf` dark tile + stale handoffs | **SPLIT** | `sofos*` -> `DEC 4`; `icf` & 5 handoffs -> Waves 1–3 | All non-Sofos handoffs refreshed before closeout. |

---

## 2. Guardrails & Execution Protocol (Non-Negotiable)

1. **Zero Hard-Rule Text Mutation Without Approval:** Never alter the wording of any line inside `AGENTS.md` `## Hard rules`. For `<!-- dod -->` conditional stripping, wrap the existing verbatim DoD hard-rule lines (`lines 33-36`) in `<!-- dod -->` / `<!-- /dod -->` markers so DoD repos keep **byte-identical** Hard Rules while non-DoD repos omit them. Any compression of `## Defaults` prose or secondary-fleet `## Project rules` must be shown in full in the PR (`AGENTS.md` "Rule text", Lane B).
2. **Name Denylist Active Before Any Push:** Verify `python3 scripts/check_content.py --status` reports `denylist: 14 entries` (if missing in a fresh VM, copy Drive file `pii-guard-denylist.txt` silently to `~/.config/pii-guard/denylist.txt` `chmod 600` without printing it). Never commit any personal name or email; commit strictly with a GitHub noreply identity.
3. **Strict Disjoint-Repo Parallelism:** Launch independent workers within a Wave concurrently (`Model: "inherit"`, `Workspace: "inherit"`). Never run two concurrent workers in the same repo.
4. **One Batch = One PR + Commit & Push Early:** Open one focused branch/PR per batch; commit and push as soon as code is written; run full `scripts/check.sh` + `nipr_guard.py` (where DoD/NIPR); run a **fresh independent reviewer** created via `define_subagent` (NOT `self`, which forces Lane C per `GEMINI.md`) given only `git diff origin/main...HEAD` and the batch checklist; include `Review: <reviewer>, <model>, 0 MAJOR` in the PR body; wait for all public CI jobs green; merge via `gh pr merge --merge --delete-branch`; verify ancestor on `origin/main`.
5. **Anti-Stub & Verification Gate:** Every build/release/check step must run and pass. Never ship a `0`-asset GitHub Release, a failing `check_lock.py`, or a broken `log_check.py --decisions`.

---

## 3. Parallel Wave Execution DAG

```mermaid
flowchart TD
  subgraph W1["WAVE 1: Foundation, Blockers & Archive Prep (4 Disjoint Workers — Run Concurrently)"]
    W1_KIT["W1-KIT (archimedes_lever): Fix F01/F07, build Kit v23.0.0 6-layer centralization + reusable workflows + toolchain.json, tag v23.0.0"]
    W1_PLUG["W1-PLUG (archimedes_plugins): Repo settings/desc + package 12 kit skills & 3 agents in .claude-plugin marketplace"]
    W1_ICF["W1-ICF (icf-source + icf): Clean & archive-prep icf-source (DEC 5); harden public icf headers, SHA-pinned CI & v3 tile (F03)"]
    W1_LOGS["W1-LOGS (logs + VM env-setup.sh): Harvest 58 fallback CSVs, quarantine corrupt AG rows, prune 14 branches, fix env-setup.sh"]
  end

  subgraph W2["WAVE 2: Flagship Releases, Anax v61 & Kit v23.0.0 Rollout (4 Disjoint Workers — After W1-KIT & W1-PLUG)"]
    W2_ANAX["W2-ANAX (anax): Register archon in apps.json, drop legacy rade-engine.* in engine-v61, adopt Kit v23.0.0, tag engine-v61"]
    W2_ION["W2-ION (ion): Harden release.yml (>=5 assets), relock Anax v61, adopt Kit v23.0.0, record audit, cut v2.0.1-prepilot"]
    W2_KANON["W2-KANON (kanon): Drop dead .gitleaks.toml allow, relock Anax v61, adopt Kit v23.0.0, record audit, cut v0.9.1-prepilot"]
    W2_SCH["W2-SCH-ARC (schima + archon): Strip leaked kit docs/.check, fix archon audit-ignore/delBr/README, relock v61, Kit v23.0.0, cut schima v0.5.1-prepilot"]
  end

  subgraph W3["WAVE 3: DoD365 WinForms/HTML Secondary Repo Build-Out (3 Disjoint Workers — After W1-KIT & W2-ANAX)"]
    W3_SPAR["W3-SPAR (SPAR): Retire Power Apps/RADE -> WinForms/HTML DoD365 scaffold + Kit v23.0.0 + Anax lock + logs migration + tag v0.1.0"]
    W3_36["W3-363003 (36-3003.Z): Build out Leave Mgmt DoD365 WinForms/HTML scaffold + Kit v23.0.0 + Anax lock + logs migration"]
    W3_65["W3-65601 (65-601.Z): Build out Central Resource Mgmt DoD365 WinForms/HTML scaffold + Kit v23.0.0 + Anax lock + logs migration"]
  end

  W1_KIT --> W2_ANAX
  W1_PLUG --> W2_ANAX & W2_ION & W2_KANON & W2_SCH
  W1_KIT --> W2_ION & W2_KANON & W2_SCH
  W2_ANAX --> W2_ION & W2_KANON & W2_SCH
  W2_ANAX --> W3_SPAR & W3_36 & W3_65
  W1_KIT --> W3_SPAR & W3_36 & W3_65
```

*(Note: `W2-ANAX` runs first inside Wave 2 to publish `engine-v61` (~10 min), then `W2-ION`, `W2-KANON`, `W2-SCH-ARC`, and all 3 Wave 3 workers fan out in parallel against `Kit v23.0.0` + `engine-v61`.)*

---

## 4. Granular Wave Checklists & Measurable Exit Gates

### Wave 1 — Foundation, Blockers & Archive Prep

#### `W1-KIT` (`rhope-ops/archimedes_lever` -> `Kit v23.0.0`)
1. **Restore dead T6/T7 gates (`F01`):** Change `scripts/check.sh:355` from `if [ -f scripts/log_check_plan.py ]` to `if [ -f scripts/log_check.py ]`; add regression test in `scripts/check_sh_test.sh` proving `--decisions` runs and fails on an unquoted row; remediate the 23 missing approval quotes in `docs/DECISIONS.md` (lines 13–29, 40–45) from their exact merged PRs/dialogs.
2. **Fix hook merge & session load (`F07`):** Add `check_instructions.py`, `skill_slice_guard.py`, and `preview_guard.py` to `KIT_HOOK_COMMANDS` in `scripts/sync_merge.py:99-100`. Wrap `AGENTS.md` DoD Hard Rules (`lines 33-36`) in `<!-- dod -->` / `<!-- /dod -->` markers (verbatim text preserved!) and add `<!-- dod -->` stripping in `scripts/sync_baseline.py` for non-DoD repos. Tighten hook-enforced Default lines (shown in full in the PR) so `bloat_check.py --brief` drops `< 4,800` tokens across all repos.
3. **Build 6-layer centralization (`DEC 1a`):**
   - **Per-commit cached runner:** Update `scripts/kit_package.py` + `scripts/check.sh` to install and run pinned `archimedes-kit` inside `~/.cache/archimedes-kit/<sha>/` (isolated per-SHA venv/cache—zero global `pip` collisions across multi-repo workspaces!) invoked via a thin ~25-line `scripts/kit` shim in consumer repos. Re-enable `--cached` stamps once verified against the immutable SHA cache.
   - **Fix `kit_url` & package-mode retention:** Write `"kit_url"` and `"mode": "cached"` into `.check.lock` in `scripts/check_lock.py:80-84`; teach `scripts/sync_baseline.py` to honor `"mode": "cached"` (never re-writing/re-tracking cached scripts!) and stop copying 9 kit self-test files (`*_test.py`, `check_sh_test.sh`, `worker_guard_scan_samples.json`) and kit-only utilities (`fleet_harvest.py`, `timeline.py`, `skill_use.py`, `build_site.py`, `fulcrum_palette.py`, `usaf_palette.py`) into consumer repos. Expose `token_log` inside `archimedes-kit` so `GEMINI.md:13` works in every repo.
   - **GitHub Reusable Workflows (`workflow_call`):** Author `.github/workflows/reusable-{check,security,review-record,branch-cleanup,codeql}.yml` + 8-line caller templates for consumer repos (`secrets: inherit`, pinned `@<sha>`).
   - **Single toolchain manifest & `.check` presets:** Add `toolchain.json` pinning `ruff`, `pylint`, `shellcheck-py`, `bandit`, `gitleaks`, `PSScriptAnalyzer`, and GitHub Action SHAs; support `preset: dod` / `preset: web` / `preset: kit` in `scripts/check_settings.py` (inheriting default `ruff.toml`/`.pylintrc` from package data) and fail on leaked kit-only paths (`docs/KIT_HANDOFF.md`, `docs/MAINTAINER_RUNBOOK.md`, `docs/check-config-schema.md`) in consumer `.check` files.
   - **Plugin/AG skill sync (`DEC 2a`):** Update `scripts/ag_setup.sh` to copy pinned kit skills from `~/.cache/archimedes-kit/<sha>/` into `.agents/skills/` while merging any repo-local `.claude/skills/*/PROJECT.md` overrides; remove copied kit skill files from consumer `COPY_FILES` when `"skills_mode": "plugin"` is enabled.
4. **Kit self-hygiene & release:** Update `kit.config.json` `token_log_sources` (replace pre-rename URLs with current repo names), refresh `docs/KIT_HANDOFF.md`, delete `docs/reviews/2026-11-30-theme-candidates.html` (1.49 MB big-file violation) or archive it, prune the 7 stale `claude/tr-*` remote branches, bump `KIT_VERSION` -> `23.0.0`, merge PR, tag `v23.0.0`.
- **Exit gate:** `bash scripts/check.sh && python3 scripts/log_check.py --decisions docs/DECISIONS.md` exit `0`; `bloat_check.py --brief` `< 4,800` tok; `v23.0.0` tagged on `origin/main`; fresh independent review `0 MAJOR`.

#### `W1-PLUG` (`rhope-ops/archimedes_plugins` — `DEC 2a`)
1. Patch GitHub repo settings: `description="Claude and agentic workflow plugins for rhope-ops."`, `delete_branch_on_merge=true`, `allow_auto_merge=true`.
2. Add a `rhope-kit/` plugin inside `.claude-plugin/marketplace.json` packaging the 12 kit skills (`audit`, `data-change`, `delegate`, `deliver`, `handoff`, `instructions`, `kit-update`, `personal-data`, `project-log`, `round`, `rule-change`, `verify`) and 3 agent definitions (`worker`, `scout`, `reviewer`) synced from `archimedes_lever` `v23.0.0`, with a manifest version test & README usage instructions.
- **Exit gate:** Marketplace JSON valid, all 12 skills & 3 agents packaged, fresh independent review `0 MAJOR`, PR merged to `main`.

#### `W1-ICF` (`rhope-ops/icf-source` + `rhope-ops/icf` — `DEC 5` + `F03`)
1. **`icf-source` pre-archive cleanup (private repo):**
   - Replace `<Admin first name>` in `config/owner.json:4` with `"the Administrator"`; replace hardcoded real-name array/comments in `site/tests/owner-name.test.mjs:1,15,23` with invented sample strings; remove bare real-name allow lines from `.check:17,25` (documenting git-history note cleanly without printing names); replace `"the owner"` -> `"the Administrator"` in `AGENTS.md`/`README.md`; remove private `claude.ai/artifact` URL from `AGENTS.md:78`.
   - Disable noisy failing workflows (`release-checks.yml` `workflow_dispatch` only); add an **`ARCHIVED — Replaced by standalone rhope-ops/icf (v2.15.0+)`** banner at the top of `README.md` and `docs/NEXT_PROMPT.md`; prune all `13` stale remote branches; merge cleanup PR.
   - Leave the final GitHub Archive action as a 1-click Administrator link (`https://github.com/rhope-ops/icf-source/settings` -> *Archive this repository*) unless explicitly authorized to call `gh repo archive`.
2. **`icf` public security hardening (`F03`):**
   - Pin `actions/checkout` and `actions/setup-node` in `icf/.github/workflows/build.yml:17,20` to full 40-char commit SHAs; drop top-level `permissions: contents: write` to job-scoped minimal permissions (`contents: read` on lint/test, `contents: write` only on publish step); add `persist-credentials: false`, `timeout-minutes: 10`, and `concurrency:`.
   - Add security headers (`Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `Permissions-Policy`, `frame-ancestors 'none'`) to `icf/_headers` preserving existing `Cache-Control` rules.
   - Update dark-mode tile in `icf/styles/30-components.css:22-23` from retired `#15171D` ink to current v3 blue/white tiles; delete stale `claude/optimistic-maxwell-30fw95` branch; run `npm test` / `scripts/lint.mjs`; merge PR.
- **Exit gate:** `icf` CI green with SHA-pinned actions + security headers verified; `icf-source` has `0` real names in active config/test/allowlist files and `0` stale branches.

#### `W1-LOGS` (`rhope-ops/logs` + `/home/antigravity/env-setup.sh` — `F08` + `F11`)
1. Harvest all `58` missing session CSVs from the 10 fallback `claude/token-usage` branches into `rhope-ops/logs` (`claude/token-usage`), deduping by session ID.
2. Quarantine the `231` corrupt `antigravity-backfill` rows (`59.7M` phantom output tokens) into `archive/corrupt-ag-backfill-2026-12-01.csv` so live token summaries reflect true usage.
3. Fix `logs/log/LOG.md:42` arc link (`#5` -> `#7`/`#8`), enable `delete_branch_on_merge=true` on `rhope-ops/logs`, prune all `14` stale remote branches (keeping `main` and `claude/token-usage`).
4. Update `/home/antigravity/env-setup.sh` (and generated `~/.agents/skills/rhope-env/SKILL.md`) to read `toolchain.json` pins, replace `rade` with `anax`, align with `GEMINI.md` Drive denylist rules (`DECISIONS.md:35`), and pre-create `~/.cache/archimedes-kit`.
- **Exit gate:** `0` missing fallback CSVs; `logs` has only `main` + `claude/token-usage`; `env-setup.sh` passes `shellcheck` and aligns with `GEMINI.md`.

---

### Wave 2 — Flagship Releases, Anax `engine-v61` & Kit `v23.0.0` Rollout

*(Runs after `W1-KIT` tags `v23.0.0` and `W1-PLUG` merges; `W2-ANAX` completes `engine-v61` first, then `W2-ION`, `W2-KANON`, `W2-SCH-ARC` run concurrently.)*

#### `W2-ANAX` (`rhope-ops/anax` -> `engine-v61` + `Kit v23.0.0`)
- Register `rhope-ops/archon` in `apps.json`; drop legacy `rade-engine.*` release assets & `--lock-v1` in `.github/workflows/release.yml` (per `NEXT_PROMPT.md:10`); scrub legacy tagline in `engine/anax_ui.ps1:68`; migrate to `Kit v23.0.0` (cached runner, 8-line reusable workflow callers, `preset: dod`, clean `.claude/settings.json` removing 3 stale `git tag` denies & leaked `drift.py`); refresh `docs/NEXT_PROMPT.md`; prune stale branches; cut signed **`engine-v61`** (`>= 2` `anax-engine.*` assets).
- **Exit gate:** `bash scripts/check.sh && python3 scripts/nipr_guard.py && bash scripts/lint.sh && bash tests/engine_test.sh` pass; `bloat_check.py --brief` `< 5,500` tok; `engine-v61` release verified.

#### `W2-ION` (`rhope-ops/ion` -> `v2.0.1-prepilot` + `Kit v23.0.0` + `engine-v61`)
- Harden `.github/workflows/release.yml` (`F04`) to run `check.sh`, `nipr_guard.py`, `build_flow_solution.py`, and `build_training_deck.js`, and attach **`paste/Ion-script.txt`, `paste/Ion-App-RADE.txt` (or `Ion-App.txt`), `flow/solution/Ion33332Z.zip`, `Ion-Privacy-Training.pptx`, and `SHA256SUMS.txt`**.
- Relock `scripts/anax.lock.json` to `engine-v61` (picking up `v60`'s Ion `Invoke-ChildScript` fix!), migrate to `Kit v23.0.0` (reusable workflows, cached runner, `preset: dod`, clean `settings.json`), resolve/close open PR `#185` cleanly, record audit baseline in `.check.state.json` (clearing `AUDIT DUE`), prune stale branches (`rhope-ops-patch-1`, `feat/batch-i2-*`), refresh `docs/NEXT_PROMPT.md`, cut signed **`v2.0.1-prepilot`** and assert `>= 5` release assets.

#### `W2-KANON` (`rhope-ops/kanon` -> `v0.9.1-prepilot` + `Kit v23.0.0` + `engine-v61`)
- Delete dead `rade.lock.json` allow entry in `.gitleaks.toml:11-15`; relock `scripts/anax.lock.json` to `engine-v61`; migrate to `Kit v23.0.0` (reusable workflows, cached runner, `preset: dod`, clean `settings.json`); record audit baseline in `.check.state.json` (clearing 16-day `AUDIT DUE`); refresh stale `docs/NEXT_PROMPT.md`; prune stale branches; cut signed **`v0.9.1-prepilot`** and assert `>= 3` release assets.

#### `W2-SCH-ARC` (`rhope-ops/schima` + `rhope-ops/archon` -> `Kit v23.0.0` + `engine-v61`)
- **`schima`:** Delete all 6 leaked kit-only docs (`MAINTAINER_RUNBOOK.md`, `check-config-schema.md`, `FIRST_USE.md`, `host-prompts.md`, `WORKING_WITH_AGENTS.md`, `docs/github/*`), strip leaked `.check:13-20` lines, adopt `preset: dod` (enabling `code-c1-safety` + `code-strict-gate`), fix `scripts/gov/SCHIMA-T02-provision-hub-r1.ps1:224` (`$env:ANAX_SITE` + `$env:RADE_SITE`), relock to `engine-v61`, migrate to `Kit v23.0.0`, refresh `docs/NEXT_PROMPT.md`, cut signed **`v0.5.1-prepilot`** (`>= 4` fresh assets superseding `v55` `-r1` assets on `v0.5.0-prepilot`).
- **`archon`:** Delete leaked `scripts/check_sh_test.sh` + 8 leaked kit-only docs + leaked `.check:13-20` lines; add `audit-ignore: scripts/gov/paste/**` (clearing `4,408` dup bloat & `2` big-file warnings); enable `delete_branch_on_merge=true` & `allow_auto_merge=true`; prune 12 stale branches; update `README.md:11` to reflect merged R01 probe; relock to `engine-v61`; migrate to `Kit v23.0.0`.

---

### Wave 3 — Secondary DoD365 WinForms/HTML Repo Build-Out (`DEC 6`)

*(3 disjoint workers run concurrently after `W1-KIT` + `W2-ANAX`. Zero Power Apps anywhere; every repo is built out cleanly for DoD365 WinForms/HTML + Anax and left ready for feature kickoff.)*

#### Shared Requirements for `SPAR`, `36-3003.Z`, and `65-601.Z`
1. **Migrate to `Kit v23.0.0`:** Cached runner shim (`scripts/kit`), 8-line reusable workflow callers (`check.yml`, `security.yml`, `review-record.yml`, `branch-cleanup.yml`, `codeql.yml`), `preset: dod` in `.check` (`dod-security: on`, `nipr-safe: on`, `code-c1-safety: on`, `code-strict-gate: on`, `code-c2: full`, `code-max-line-chars: 200`), clean `.claude/settings.json` (standard read-only allowlist, `0` stale `git tag` denies), `.check.state.json` baseline recorded (zero `AUDIT DUE`), session load `< 4,800` tokens.
2. **Governance & Log Cleanup:** Migrate `AGENTS.md` `Project log` from legacy `claude.ai/artifact/...` URLs to private `rhope-ops/logs` (`log/LOG.md`, Project column `SPAR` / `36-3003.Z` / `65-601.Z`); fix bottom-appended `docs/DECISIONS.md` rows (moving newest rows to top above exempt marker with proper approval quotes; add missing `16.0.5` row in `SPAR`); remove leftover setup docs (`docs/FIRST_USE.md`, `docs/host-prompts.md`, `docs/WORKING_WITH_AGENTS.md`).
3. **DoD365 WinForms/HTML + Anax Project Scaffold (Waiting Ready for Feature Work):**
   - `scripts/anax.lock.json` pinned to `engine-v61` + thin `scripts/anax_stub.py` + starter `scripts/paste_bundles.json` (validating against Anax manifest schema) + `anax-release.json`.
   - Clean project layout: `schemas/lists/` (README + schema stub), `scripts/gov/` (placeholder-free starter module/probe template passing `PSScriptAnalyzer 1.23.0` & `nipr_guard.py`), `app/` (for self-contained offline HTML/USAF Light-Dark UI if used alongside WinForms), `tests/` + `scripts/check.local.sh` (running manifest/PS5.1/schema smoke check so `check.sh` has 0 skipped project checks).
   - Unified Kit `22.1.0+` `README.md` layout (`### 🔺 Summary`, `How it works`, `Limitations`, `Safety`, `Files`) passing `check_instructions.py`, plus crisp `<= 25`-line `docs/NEXT_PROMPT.md` ready for Day-1 design/coding.

#### Pre-Approved Repo-Specific Platform & Purpose Texts (`DEC 6` — Exact Texts for `AGENTS.md`)
- **`SPAR`** (`W3-SPAR`): Retire ALL Power Apps and `RADE` references in `AGENTS.md:76`, `README.md:7`, `docs/NEXT_PROMPT.md`, and `docs/specs/spar.md`. Replace `AGENTS.md:76` `Platform` rule with:
  ```markdown
  - **Platform (the Administrator, 2026-12-01):** DoD365 SharePoint Lists and Power Automate (standard connectors only) with a Windows PowerShell 5.1 WinForms desktop shell and/or self-contained HTML UI delivered through Anax; zero Power Apps. Spec: docs/specs/spar.md.
  - **Central log (the Administrator, 2026-12-01):** Private central log `log/LOG.md` in rhope-ops/logs, Project column `SPAR`.
  ```
  Cut baseline **`SPAR v0.1.0`** GitHub Release once green.
- **`36-3003.Z`** (`W3-363003`): Confirm Leave Management (`DAFI 36-3003`) scaffold (`docs/SPEC.md` starter + WinForms/HTML DoD365 architecture):
  ```markdown
  - Purpose: Leave Management: track and route leave under DAFI 36-3003 using DoD365 SharePoint Lists, Power Automate (standard connectors only), and a WinForms or self-contained HTML UI delivered through Anax.
  - **Platform (the Administrator, 2026-12-01):** DoD365 SharePoint Lists and Power Automate (standard connectors only) with a Windows PowerShell 5.1 WinForms desktop shell and/or self-contained HTML UI delivered through Anax; zero Power Apps.
  - **Central log (the Administrator, 2026-12-01):** Private central log `log/LOG.md` in rhope-ops/logs, Project column `36-3003.Z`.
  ```
- **`65-601.Z`** (`W3-65601`): Confirm Central Resource Management (`DAFMAN 65-601`) scaffold (`docs/SPEC.md` starter + WinForms/HTML DoD365 architecture):
  ```markdown
  - Purpose: Central Resource Management: track wing funds and resources under DAFMAN 65-601 using DoD365 SharePoint Lists, Power Automate (standard connectors only), and a WinForms or self-contained HTML UI delivered through Anax.
  - **Platform (the Administrator, 2026-12-01):** DoD365 SharePoint Lists and Power Automate (standard connectors only) with a Windows PowerShell 5.1 WinForms desktop shell and/or self-contained HTML UI delivered through Anax; zero Power Apps.
  - **Central log (the Administrator, 2026-12-01):** Private central log `log/LOG.md` in rhope-ops/logs, Project column `65-601.Z`.
  ```
- **Wave 3 Exit Gate (each of the 3 repos):** `0` occurrences of `Power App` or `RADE` in active files (`AGENTS.md`, `README.md`, `docs/SPEC.md`/`spar.md`, `docs/NEXT_PROMPT.md`); `bash scripts/check.sh`, `python3 scripts/nipr_guard.py`, `python3 scripts/check_instructions.py`, `python3 scripts/log_check.py --decisions docs/DECISIONS.md` all exit `0`; `bloat_check.py --brief` `< 4,800` tok; fresh independent review `0 MAJOR`; PR merged to `main`.
