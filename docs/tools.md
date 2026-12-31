# Tools: kit script inventory

Kit-only inventory of the kit scripts (rule T1: every tool file this repo owns has a row here, with its candidates). A sync never copies this file to a fleet repo. Measured 2026-11-23 ~15:30 America/Chicago on kit main 641023e; the rows that showed 0 lines got their real line count on 2026-12-05, and `scripts/kit` got its row then. The other numbers are still those of 2026-11-23.
Research input, not a decision: each family's verdict (retire / shrink / keep) comes from the trials
(`docs/reviews/2026-11-23-tr-*.md`, now only in the git history) and the plan.

How measured (re-run to update):
- Lines: newline count of each file. Files: `scripts/*.py`, `scripts/*.sh`, `scripts/git-hooks/*`.
- Callers: the file stem appears in `scripts/check.sh`, `scripts/git-hooks/*`, `.github/workflows/*`, `.claude/settings.json`;
  "+N scripts" = other kit scripts that name it.
- Self-test: the file has a `--test` mode or is a `*_test.py` file. Mutant counts: **not measured** (the kit has no
  mutation tool; the trials use seeded defects instead; GAP for the plan).
- Changes: `git log origin/main --since=2026-10-24 --numstat` (kit history on this clone starts 2026-11-11): commits and
  lines added + deleted.
- Sync churn: commits in the last 30 days that touch the same path in each fleet repo (proxy for "sync PRs it caused";
  each kit change reaches each project as a sync commit). The 2026-11-23 numbers come from the fleet of that date
  (RADE, 90-161.Z, 33-332.Z and ICF-Source; RADE is now anax, 90-161.Z is now kanon, 33-332.Z is now ion, and
  ICF-Source left the fleet). A re-run uses the fleet of today: anax, archon, ion, kanon and schima.

## Families

| Family | Files | Lines | Commits 30 d | Lines changed 30 d | Sync churn | Standard candidates | Trial |
|---|---|---|---|---|---|---|---|
| Code standard | 10 | 2,415 | 48 | 4,479 | 77 | ruff, flake8, radon | W-A |
| Content check | 9 | 2,677 | 64 | 4,531 | 101 | gitleaks (custom rules), detect-secrets, trufflehog | W-B |
| Instructions check | 3 | 861 | 14 | 1,509 | 20 | Vale (custom style), proselint, textlint | W-B |
| Sync, drift, lock, settings | 17 | 3,757 | 212 | 7,316 | 94 | copier, cruft, pre-commit autoupdate / Renovate | W-C |
| Token log | 5 | 1,426 | 50 | 3,733 | 0 | Claude Code OpenTelemetry metrics, `/cost`, Anthropic usage API | W-C |
| Rule caps and audit | 6 | 1,691 | 82 | 4,247 | 121 | markdownlint (line caps), wc-based CI step, none known for rule census | none (keep candidate) |
| Guards and hooks | 7 | 1,872 | 144 | 2,823 | 154 | pre-commit framework, Claude Code permission rules, GitHub rulesets | W-C (distribution) |
| Site and brand | 4 | 1,398 | 21 | 1,814 | 43 | python-markdown / markdown-it-py, MkDocs, Style Dictionary | W-D (Markdown build) |
| Log, fleet, usage | 5 | 1,264 | 39 | 2,422 | 44 | markdownlint + a schema (e.g. frontmatter), none known for fleet harvest | none (keep candidate) |
| **Total** | **66** | **17,361** | **674** | **32,874** | **654** | | |

Without `scripts/git-hooks/pre-push`: 65 files, 17,096 lines (the prompt's baseline: 65 scripts, 17,096 lines). This total is the T2 ratchet baseline candidate. Removed after this measurement (their rows are gone; inventory 2026-12-17): scripts/rule_ablation.py, scripts/bloat_check.py, scripts/bloat_check_test.py and scripts/check_review_record.py.

## Code standard

| File | Job | Lines | Callers | Self-test | Commits 30 d | Lines changed | Sync churn | Candidates |
|---|---|---|---|---|---|---|---|---|
| `scripts/code_standard.py` | Code standard check: measures every source file of this repo against docs/code-standard.md and fails on new de | 439 | check.sh +17 scripts | yes | 15 | 1621 | 18 | ruff, flake8, radon |
| `scripts/code_standard_test.py` | Self-test of scripts/code_standard.py (run by `python3 scripts/code_standard.py --test`; kept in its own file  | 325 | check.sh +6 scripts | yes | 12 | 1039 | 19 | ruff, flake8, radon |

## Content check

| File | Job | Lines | Callers | Self-test | Commits 30 d | Lines changed | Sync churn | Candidates |
|---|---|---|---|---|---|---|---|---|
| `scripts/check_content.py` | The content check of scripts/check.sh: blocks personal data, secrets and the Administrator's own blocked content  | 282 | check.sh,hooks,CI,settings +15 scripts | yes | 11 | 338 | 16 | gitleaks (custom rules), detect-secrets, trufflehog |
| `scripts/check_content_scan.py` | The scanner of check_content.py: the patterns, the readers of the word lists (names, terms) and of the setting | 378 | check.sh +11 scripts | yes | 11 | 1170 | 20 | gitleaks (custom rules), detect-secrets, trufflehog |
| `scripts/check_content_test.py` | Self-test of scripts/check_content.py (run by `python3 scripts/check_content.py --test`; kept in its own file  | 266 | check.sh +7 scripts | yes | 6 | 1022 | 12 | gitleaks (custom rules), detect-secrets, trufflehog |
| `scripts/deliver_gate.py` | Called by the content check hook (Claude and Antigravity): blocks a commit, push or merge until the session loaded the deliver skill, a push in the background, a pull-request text with no acceptance criteria, and CI polling with sleep | 217 | check.sh,check_content | yes | 1 | 150 | 238 | Claude Code permission deny rules (cannot see the session record), a line in the deliver skill only (no enforcement: the skill was not loaded) |

## Instructions check

| File | Job | Lines | Callers | Self-test | Commits 30 d | Lines changed | Sync churn | Candidates |
|---|---|---|---|---|---|---|---|---|
| `scripts/check_instructions.py` | Check the steps that a person reads and acts on (AGENTS.md "Text people read"; the steps to write th | 310 | check.sh,settings +5 scripts | yes | 7 | 926 | 8 | Vale (custom style), proselint, textlint |
| `scripts/check_instructions_test.py` | Self-test cases of scripts/check_instructions.py (run: python3 scripts/check_instructions.py --test). | 271 | check.sh +3 scripts | yes | 6 | 303 | 8 | Vale (custom style), proselint, textlint |

## Sync, drift, lock, settings

| File | Job | Lines | Callers | Self-test | Commits 30 d | Lines changed | Sync churn | Candidates |
|---|---|---|---|---|---|---|---|---|
| `scripts/check_lock.py` | The kit lock of a project: `.check.lock` records which kit version the project was synced from and a SHA-256 o | 237 | check.sh +11 scripts | yes | 6 | 257 | 11 | copier, cruft, pre-commit autoupdate / Renovate |
| `scripts/check_lock_cli_test.py` | The command line of scripts/check_lock.py, tested as a process. | 108 |  +1 scripts | yes | 2 | 110 | 0 | copier, cruft, pre-commit autoupdate / Renovate |
| `scripts/sync_test.py` | The command line of scripts/sync_baseline.py and the merges of scripts/sync_merge.py, tested as a process (kit 16.0.0: merged from sync_baseline_cli_test.py and sync_merge_cli_test.py). | 530 | check.sh | yes | 0 | 0 | 0 | copier, cruft, pre-commit autoupdate / Renovate |
| `scripts/check_settings.py` | The one reader of the code standard and audit settings in `.check`, and the one reader and writer of | 343 | check.sh +21 scripts | yes | 21 | 1377 | 27 | copier, cruft, pre-commit autoupdate / Renovate |
| `scripts/check_settings_test.py` | The self-test of scripts/check_settings.py (`python3 scripts/check_settings.py --test`), kept apart so that fi | 416 | check.sh +3 scripts | yes | 14 | 504 | 24 | copier, cruft, pre-commit autoupdate / Renovate |
| `scripts/drift.py` | Report how a project repo differs from the archimedes_lever baseline. Report only: it never writes. | 317 | check.sh,settings +12 scripts | yes | 21 | 1217 | 11 | copier, cruft, pre-commit autoupdate / Renovate |
| `scripts/drift_cli_test.py` | The command line of scripts/drift.py, tested as a process. | 92 |  +1 scripts | yes | 2 | 98 | 0 | copier, cruft, pre-commit autoupdate / Renovate |
| `scripts/drift_test.py` | Self-test cases of scripts/drift.py (run by `python3 scripts/drift.py --test`; kept in its own file so drift.p | 319 | check.sh +3 scripts | yes | 3 | 335 | 0 | copier, cruft, pre-commit autoupdate / Renovate |
| `scripts/kit_config.py` | The reader of kit.config.json: the one home of the kit's own addresses (fleet v2 plan DEC 7, 2026-11-23). | 109 | check.sh +5 scripts | yes | 3 | 113 | 0 | copier, cruft, pre-commit autoupdate / Renovate |
| `scripts/kit_package.py` | The kit package (P3, design B): installs the untracked kit scripts of a project from the `archimedes-kit` package at the lock commit and verifies them. Added 2026-11-24. | 174 | check.sh | yes | 0 | 0 | 0 | pipx, pre-commit (hook repo at a tag), copier |
| `scripts/sync_baseline.py` | Sync a project repo to the current kit baseline (the repo that kit.config.json "kit_url" names). | 445 | check.sh +18 scripts | no | 64 | 1669 | 15 | copier, cruft, pre-commit autoupdate / Renovate |
| `scripts/sync_merge.py` | The merges of scripts/sync_baseline.py: a sync does not replace these project files, it adds the kit's part to | 260 | check.sh +6 scripts | yes | 7 | 266 | 0 | copier, cruft, pre-commit autoupdate / Renovate |
| `scripts/kit` | Cached runner shim (kit 25.0.0): installs the pinned archimedes-kit into `~/.cache/archimedes-kit/<sha>/` and runs its tools. Row added 2026-12-05. | 38 | reusable-review-record.yml; by hand (`scripts/kit --install`, `scripts/kit --verify`) | no | - | - | - | pipx run, uvx, pip install --target (each runs a pinned package; none reads the kit lock) |

## Token log

Lines and jobs of the token log rows re-measured 2026-11-25 (token log follow-ups); the other columns are from the first measurement.

| File | Job | Lines | Callers | Self-test | Commits 30 d | Lines changed | Sync churn | Candidates |
|---|---|---|---|---|---|---|---|---|
| `scripts/token_log.py` | Claude Code Stop hook: log the token use of each API call to the branch claude/token-usage of the private log  | 517 | check.sh +7 scripts | yes | 26 | 2181 | 0 | Claude Code OpenTelemetry metrics, `/cost`, Anthropic usage API |
| `scripts/token_log_test.py` | Self-test of scripts/token_log.py (run by `python3 scripts/token_log.py --test`; kept in its own file so each  | 455 | check.sh +4 scripts | yes | 15 | 876 | 0 | Claude Code OpenTelemetry metrics, `/cost`, Anthropic usage API |
| `scripts/skill_slice_guard.py` | Claude Code PreToolUse hook (Bash): block a shell slice (grep, sed, head, tail, cat, awk) of a skills/<name>/SKILL.md; off: no settings.json entry (the owner, 2026-12-08); `token_log.py` still counts slices with its rule | 133 | none (off) | yes | 1 | 133 | 0 | hookify plugin rule (per user, not shipped with the repo), Claude Code permission deny rules (match a command prefix, not a path inside it), scripts/worker_guard.py (subagents only) |
| `scripts/skill_slice_guard_test.py` | Self-test of scripts/skill_slice_guard.py | 96 | check.sh | yes | 1 | 96 | 0 | hookify plugin rule, Claude Code permission deny rules, scripts/worker_guard.py |
| `scripts/preview_guard.py` | Claude Code PreToolUse hook (SendUserFile): block a .txt, .md or .log file that is a UI preview (name has preview or mockup, or 3+ lines of box-drawing characters) | 90 | settings.json | yes | 1 | 90 | 0 | hookify plugin rule (per user, not shipped with the repo), a line in the delegate skill only (no enforcement: the defect happened with that text), scripts/worker_guard.py (subagents only) |
| `scripts/preview_guard_test.py` | Self-test of scripts/preview_guard.py | 82 | check.sh | yes | 1 | 82 | 0 | hookify plugin rule, a line in the delegate skill only, Claude Code permission deny rules (match a tool call, not a file) |
| `scripts/merge_rows.py` | Git merge driver for docs/DECISIONS.md: line-level 3-way merge of a newest-first table, so two top-row additions do not conflict | 208 | .gitattributes, session_checkin.sh | yes | 1 | 208 | 0 | git `union` merge (brings back edited rows), git `merge-file --union`, none known (search: git merge driver table rows) |
| `scripts/merge_rows_test.py` | Self-test of scripts/merge_rows.py (merge cases and one real git merge in a temporary repo) | 228 | check.sh | yes | 1 | 228 | 0 | git `union` merge, unittest of the driver only, none known (search: git merge driver test) |
| `scripts/synced_hooks_test.py` | Syncs the kit into a temporary project (offline) and runs every hook command of its settings.json with a harmless input; fails on exit 2 or a crash | 133 | check.sh | yes | 1 | 133 | 0 | extend scripts/sync_test.py (one more case, no new file), run it only in CI (not in the fast lane), none (a hook that needs a kit-only file would show only in a real project) |

## Rule caps and audit

| File | Job | Lines | Callers | Self-test | Commits 30 d | Lines changed | Sync churn | Candidates |
|---|---|---|---|---|---|---|---|---|

## Guards and hooks

| File | Job | Lines | Callers | Self-test | Commits 30 d | Lines changed | Sync churn | Candidates |
|---|---|---|---|---|---|---|---|---|
| `scripts/nipr_guard.py` | The NIPR code-safety guard (DEC-NIPR): the 7 invariants plus NIPR-RECON, NIPR-ELEV, NIPR-TAMPER and NIPR-HOST on PowerShell, Python, shell, workflow, paste-bundle, .cmd, .bat, .js, .html and .css files. | 807 | check.sh | yes | 2744 | 0 | 0 | PSScriptAnalyzer custom rules, semgrep, InjectionHunter |
| `scripts/workflow_check.py` | Workflow files: the pinned actionlint, each action at a full commit, no `continue-on-error` on a guard step; `--install DIR` downloads actionlint and checks its SHA-256. | 340 | check.sh (also `--kit-install` in CI) | yes | 452 | 0 | 0 | zizmor, ghalint |
| `scripts/guard_exit_test.py` | Kit only: the real command of each guard ends with a nonzero exit on a bad sample. A guard with one rule switched off fails its own test. | 230 | check.sh | is a test | 0 | 0 | 0 | mutmut, cosmic-ray |
| `scripts/fleet_guard.py` | The fleet guard (2026-12-07): header block (marking, duties, License), pure ASCII, NIPR patterns (imports nipr_guard), PS 5.1 parse, and a `Check:` field on each lesson. Self-test: `scripts/fleet_guard_test.py`. | 415 | check.sh, pre-commit hook | yes | 0 | 0 | 0 | PSScriptAnalyzer custom rules, pre-commit framework, editorconfig-checker (ASCII) |
| `scripts/pr_guard.py` | The pull-request guard (2026-12-07): PR-SIZE (400 changed lines outside generated paths unless labelled `large-change`) and PR-ACCEPT (a filled Acceptance criteria section). | 215 | reusable-pr-guard.yml, check.sh | yes | 0 | 0 | 0 | Danger JS, pr-size-labeler Actions |
| `scripts/writer_check.sh` | One writer per repo (2026-12-07): lists open PRs and branches by agent prefix (`claude/`, `antigravity/`, `gemini/`) per repo and warns when another agent's open PR touches the files this branch changes; `--fleet` reads `kit.config.json` `fleet_repos`. | 83 | by hand at session start, worker agent | no | 0 | 0 | 0 | GitHub CODEOWNERS, branch protection, gh pr list |
| `scripts/git-hooks/pre-commit` | Runs `scripts/fleet_guard.py --staged` before each commit; fails closed with no Python. | 42 | git | no | 0 | 0 | 0 | pre-commit framework |
| `scripts/toolchain_check.py` | Tool versions (K3, 2026-12-17): every tool version and action commit in the workflows, templates, check.sh, lint.sh and the lock files equals `toolchain.json` (synced). | 195 | check.sh | yes | 1 | 195 | 0 | Renovate, Dependabot |
| `scripts/check_ps51_types.py` | PS 5.1 types (K8, from Ion): a .NET type that Windows PowerShell 5.1 does not load by itself needs its `Add-Type` (synced). | 343 | check.sh | yes | 1 | 343 | 0 | PSScriptAnalyzer PSUseCompatibleTypes (does not see Add-Type) |
| `scripts/ps51_suites.py` | PowerShell suites (3.0.0): lists what the ps51 job runs on Windows PowerShell 5.1 and FAILs for a suite with no such run (synced; docs/rules/powershell-tests.md). | 511 | check.sh | yes | 1 | 511 | 397 | none found |
| `scripts/Find-PnPCallFault.ps1` | PnP calls (3.0.0): each PnP command, parameter and parameter set in gov-device scripts exists in 1.12.0 (`scripts/pnp-1.12.0.json`). Each delete uses the Recycle Bin or names its reason (synced). Test: `tests/ps/Test-PnpCalls.ps1`. | 286 | reusable-ps51.yml, check.sh | is tested by a file | 1 | 286 | 289 | PSScriptAnalyzer PSUseCompatibleCommands (no profile for PnP) |
| `scripts/plugin_skills.py` | Kit only (3.0.0): shows what changed in the kit copy and the plugin copy of the six shared skills since the last compare. A release stops when a kit copy was not compared. | 165 | release_guard.py, by hand at a release | yes | 0 | 0 | 0 | none (kit glue) |
| `scripts/check_docs.py` | Docs (3.0.0): a link inside the repo leads to a file, and a new plan has a Status line; old findings are a WARN (synced). | 219 | check.sh | yes | 1 | 219 | 0 | lychee, markdown-link-check (web links too; no list of old findings) |
| `scripts/plain_text.py` | Plain text (3.0.0): the text that people read is Simple English (sentence length, contractions, steps). A new finding fails, an old one is a WARN (synced). | 554 | check.sh | yes | 1 | 554 | 0 | Vale, textlint, proselint (none reads tutorials, code messages and flow e-mails) |
| `scripts/plain_text_test.py` | Self-test cases of scripts/plain_text.py (run: python3 scripts/plain_text.py --test). | 197 | check.sh | is a test | 0 | 0 | 0 | the same |
| `scripts/check_built_strings.py` | Built strings (2026-12-17): a value the content check blocks, built from clean parts in code, FAILs (synced). | 361 | check.sh | yes | 1 | 361 | 0 | Semgrep string-concat rules |
| `scripts/ps_lint.sh` | Kit lint runner (T1): a parser pass and PSScriptAnalyzer 1.23.0 with the synced settings; pass = `LINT findings=0` (synced). | 84 | check.sh (self-test) | yes | 1 | 84 | 0 | PSScriptAnalyzer `Invoke-ScriptAnalyzer` alone |
| `scripts/workflow_pins.py` | Kit only (2026-12-07): each caller template in `docs/templates/workflows/` pins kit.config.json `kit_tag` and passes only inputs and secrets that the reusable workflow defines, in the work tree and at the pinned ref. | 259 | check.sh | yes | 0 | 0 | 0 | actionlint (checks inputs of local reusable workflows only) |
| `scripts/ag_setup.sh` | Antigravity session setup: skill copy, missing check tools, name-list presence (2026-11-30). | 64 | by hand at session start (README.md); the Antigravity SessionStart hook runs `--skills-only` (.agents/hooks.json); named by the pre-push hook and the personal-data skill | yes | 0 | 0 | 0 | Antigravity workspace setup scripts (none known that link Claude skills), devcontainer postCreateCommand, mise |
| `scripts/fleet_base_sync.py` | The baseline sync of the kit fleet test (2026-12-17): runs the baseline kit's own sync, leaving out each file that the candidate kit lists as moved and the app owns (not in its kit lock). | 267 | fleet_test.sh, check.sh | yes | 0 | 0 | 0 | none (fleet-test glue) |
| `scripts/docs_only.sh` | The one docs-only detector of the pull-request workflows (2026-12-17): `true` when only docs markdown changed and no PowerShell file names it, or when only go.md changed (2026-12-30); the workflows run the PR base copy. Self-test: `scripts/docs_only_ci_test.py`. | 40 | reusable-ps51.yml, reusable-local-checks.yml, check.sh | yes | 0 | 0 | 0 | dorny/paths-filter, tj-actions/changed-files |
| `scripts/check_tutorial.py` | Stops a change of an app until its tutorial says the same as the app (2026-12-31). `--show NAME`: the code and the sentences of a feature. `--read NAME --note "TEXT"`: the answer. Rules: [tutorials.md](tutorials.md). |
| `scripts/play_tutorial.py` | Plays each tutorial of an app in a browser at two sizes (2026-12-31). A missing browser is NOT RUN. |
| `scripts/round_ready.py` | Says if every PowerShell test ran, green, on the exact files of main (2026-12-30): a green `main-checks` run of the commit, or the full run of the pull request when main has exactly its files. Run it before you call a round ready. |
| `scripts/check_sh_test.sh` | The self-test of scripts/check.sh: lanes, stamp, SKIP lines and package mode in temporary repos. | 262 | check.sh | yes | 740 | 0 | 0 | bats-core, shunit2, ShellSpec |
| `scripts/check.sh` | One check command for the repo (AGENTS.md "Commands": Test): the one front door of every check and guard. | 445 | hooks,CI,settings +62 scripts | yes | 60 | 733 | 1140 | pre-commit framework, Claude Code permission rules, GitHub rulesets |
| `scripts/check_blocks.py` | The block lists of scripts/check.sh that are not content patterns: the git commands and file reads that | 150 | check.sh +8 scripts | yes | 3 | 158 | 4 | pre-commit framework, Claude Code permission rules, GitHub rulesets |
| `scripts/first_use_check.py` | Session-start check: is this repo set up, and can the personal-data guard check names here? | 254 | check.sh,settings +9 scripts | yes | 16 | 366 | 10 | pre-commit framework, Claude Code permission rules, GitHub rulesets |
| `scripts/session_checkin.sh` | Session check-in: run at the start and the end of each session. | 153 | check.sh,hooks,settings +6 scripts | yes | 24 | 229 | 29 | pre-commit framework, Claude Code permission rules, GitHub rulesets |
| `scripts/stop_check.py` | Claude Code Stop hook: block the end of a turn while work is not on GitHub. | 317 | check.sh,settings +5 scripts | yes | 8 | 567 | 23 | pre-commit framework, Claude Code permission rules, GitHub rulesets |
| `scripts/worker_guard.py` | PreToolUse hook for the worker and reviewer subagents (.claude/agents/): blocks git commands they must never r | 288 | check.sh +3 scripts | yes | 10 | 366 | 18 | pre-commit framework, Claude Code permission rules, GitHub rulesets |
| `scripts/git-hooks/pre-push` | Git pre-push hook for Claude, any git client, and people. | 265 | check.sh,CI +13 scripts | yes | 23 | 404 | 30 | pre-commit framework, Claude Code permission rules, GitHub rulesets |
| `.claude/skills/verify/measure.mjs` | UI measurement for the verify skill: screenshots at 375 and 1440 px in light and dark, page scroll, WCAG AA text contrast, target size | 0 (outside scripts/) | verify skill | no | - | - | - | Lighthouse CI, axe-core (@axe-core/playwright), pa11y |

## Site and brand

| File | Job | Lines | Callers | Self-test | Commits 30 d | Lines changed | Sync churn | Candidates |
|---|---|---|---|---|---|---|---|---|
| `scripts/build_site.py` | Build the shared parts of the site page (index.html) from README.md, so the README is the one source of truth. | 441 | check.sh +7 scripts | yes | 6 | 785 | 17 | python-markdown / markdown-it-py, MkDocs, Style Dictionary |
| `scripts/usaf_palette.py` | Build and check the USAF Light and USAF Dark app tokens: docs/brand/usaf.json is the source, docs/brand/usaf.css is built from it; every contrast pair in both themes. | 179 | check.sh | yes | 1 | 176 | 0 | Style Dictionary, Theo, a11y-color-contrast checkers (pa11y, axe) |
| `scripts/fulcrum_palette.py` | Build and check the Fulcrum Minimal design tokens: docs/brand/fulcrum.json is the source, docs/brand/fulcrum.c | 312 | check.sh +2 scripts | yes | 1 | 312 | 4 | python-markdown / markdown-it-py, MkDocs, Style Dictionary |
| `scripts/social_preview.py` | Build the social preview cards of the kit and the fleet from docs/brand/social-cards.json (HTML, and PNG through Playwright). | 202 | none | yes | 3 | 202 | 0 | Satori (vercel/og), Puppeteer screenshot scripts, Figma templates |
| `scripts/readme_art.py` | Make the README banner, the button and the heading marker of one repo from its own banner data. `--status` writes the "In testing" line of its README. | 359 | check.sh | yes | 0 | 359 | 0 | none found |
| `scripts/marks.py` | Derive every version of each brand mark (USAF, one colour, small, app tiles; PNG sizes) from its Fulcrum master; `--optimize` saves the masters at the logo optimization standard. | 432 | none | yes | 0 | 362 | 0 | SVGO plugins, Inkscape CLI actions, Figma variants |
| `scripts/tile_check.py` | Check that a repo uses the kit's current app tiles (the same bytes, line endings aside), and names no retired tile; builds docs/brand/tiles.json in the kit. | 213 | check.sh | yes | 1 | 213 | 0 | `sha256sum -c` (hashes only: no roles, no retired names), the kit lock (scripts/check_lock.py: synced paths only, not a project's own asset paths), an image-diff action (pixelmatch); none checks which tile each place uses |
| `scripts/readme_script_check.py` | Check that README.md links the set number of raw `.txt` gov paste scripts (`.check` `readme-scripts: <N>`) and that go.md and the step files link no other `.txt` script. | 209 | check.sh | yes | 1 | 209 | 0 | markdown-link-check, lychee (link checkers: they test that links work, not which or how many scripts a README links); none known for this rule |
| `scripts/check_fleet_reuse.py` | Enforce Fleet-first Default 2 rules (`FR-1..FR-5`) preventing hand-rolled app HTML, JS CRC/ZIP duplicates, and PS runtime or bundler forks (`--test`). | 253 | check.sh | yes | 1 | 253 | 0 | Semgrep, custom eslint/PSScriptAnalyzer rules |
| `scripts/anax_stub.py` | Hardened SHA-256-locked Anax runner stub (`HttpsRedirects`, `GH_TOKEN` stripping, atomic PID write, `--test`). | 143 | check.sh,check.local.sh | yes | 1 | 143 | 0 | Direct pip package distribution |
| `scripts/anax_warm.py` | Fill .anax-cache once (the stub's checked tool, then the tool's own SHA-256-checked fetch_locked) before check.sh starts its parallel app steps, so no two steps download into it at once (Windows WinError 5) (`--test`). | 203 | check.sh | yes | 1 | 203 | 0 | A file lock in the stub (no room: 220-line thin-stub limit); fetch in the engine tool (anax repo) |
| `scripts/schima_stub.py` | Hardened SHA-256-locked Schima Flow packager stub (`--test`). | 178 | check.sh | yes | 1 | 178 | 0 | Direct pip package distribution |
| `scripts/new_app.py` | Kit-only Day-0 DoD365 application repository scaffolder passing the kit's static gates; the app pages and UI checks come from Anax (`--test`). | 417 | check.sh | yes | 1 | 417 | 0 | Copier, CookieCutter |
| `scripts/stage_teams_bundles.py` | Kit-only multi-repo bundle staging collector generating `bundles-manifest.json` with SHA-256 digests (`--test`). | 162 | check.sh | yes | 1 | 162 | 0 | Custom Azure Pipelines release staging |
| `scripts/release_guard.py` | Check that only a release changes `KIT_VERSION` or `docs/CHANGELOG.md`: such a change must delete the change notes in `docs/changes/` and leave none (kit only). | 197 | check.sh | yes | 1 | 197 | 0 | changesets, towncrier, release-please (they make the version and changelog from notes or commits; none blocks a branch that edits the version itself); none known for this check |
| `scripts/release_smoke.py` | Pre-release smoke run (kit only): sync the kit in cached mode into an invented project, clone it fresh, check the Antigravity hook, rule and ag_setup.sh paths, run the hooks and ag_setup.sh, and optionally `scripts/check.sh` N times (`--test`). | 552 | release.yml,check.sh | yes | 1 | 552 | 0 | a self-hosted runner with a real AG session (heavier); none known for this check |
| `docs/brand/marks/alpha/alpha_master.py` | Draw the Alpha (Archon) Fulcrum master by code (galaxy arms, stars, the phrase solved on the arc) and check it. | 304 | none | no (`--check` compares the file) | 1 | 304 | 0 | Inkscape (hand drawing), Figma, drawsvg (Python SVG drawing) |
| `scripts/timeline.py` | Render one or more project logs (docs/LOG.md) as one self-contained HTML timeline page. | 412 | check.sh +6 scripts | yes | 11 | 476 | 18 | python-markdown / markdown-it-py, MkDocs, Style Dictionary |

## Log, fleet, usage

| File | Job | Lines | Callers | Self-test | Commits 30 d | Lines changed | Sync churn | Candidates |
|---|---|---|---|---|---|---|---|---|
| `scripts/fleet_harvest.py` | Read a project's handoff and decisions files in the fleet format, for the fleet page and its format check. | 312 | check.sh +4 scripts | yes | 12 | 1192 | 10 | markdownlint + a schema (e.g. frontmatter), none known for fleet harvest |
| `scripts/fleet_harvest_test.py` | Self-test cases of scripts/fleet_harvest.py (run by `python3 scripts/fleet_harvest.py --test`; kept in its own | 231 | check.sh +3 scripts | yes | 11 | 269 | 10 | markdownlint + a schema (e.g. frontmatter), none known for fleet harvest |
| `scripts/log_check.py` | Check a project log (docs/LOG.md) against the project log rules (AGENTS.md "Central log" and the `project-log` skill) | 320 | check.sh,settings +4 scripts | yes | 9 | 448 | 16 | markdownlint + a schema (e.g. frontmatter), none known for fleet harvest |
| `scripts/deliver.py` | Run the fixed commands of deliver steps 0, 1 and 6 (pilot, audit wave 5). | 199 | check.sh +1 script | yes | 1 | 199 | 0 | gh pr merge (GraphQL, refused in cloud sessions), a git alias (no Review: check) |
| `scripts/deliver_test.py` | Self-test cases of scripts/deliver.py (fake command runner). | 130 | check.sh +1 script | yes | 1 | 130 | 0 | pytest with monkeypatch, unittest.mock, pytest-subprocess (each mocks the command calls; the kit keeps to the standard library) |
| `scripts/skill_use.py` | Count which skills, agent types and tools a set of Claude session records really used, and the command sequences that recur (`--repeats`). | 434 | check.sh +2 scripts | yes | 4 | 324 | 4 | markdownlint + a schema (e.g. frontmatter), none known for fleet harvest |

## Fleet audit verdicts (2026-11-24)

One line per check of `scripts/check.sh` and for the audit skill: **REC** (a recommendation of the fleet audit), not a
decision; the Administrator decides each retire or shrink. Evidence and method: the 2026-11-24 fleet audit report, now in
the fleet audit of 2026-11-24 (in the git history) (all 5 repos read). The repo names are those of 2026-11-24:
RADE is now anax, 90-161.Z is now kanon, 33-332.Z is now ion, and ICF-Source left the fleet. "Decided" names the dated choice that the line follows.

| Check (check.sh step) | REC | Evidence |
|---|---|---|
| code standard (`code_standard*.py`) | keep, shrink done | P2 (a) moved Python parse, line and size to ruff; C1 safety, C6, the ratchet have no standard rule (W-A); 0 dead functions, 0 same-body duplicates |
| content check (`check_content*.py`) | keep (decided 9A) | gitleaks with custom rules covers 10 of 11 checks, not `unscanned`, commit metadata, `.check` or the hook (W-B) |
| instructions (`check_instructions*.py`) | keep (decided 10); WARN when no file is listed | Vale 8 of 9 seeded, 54 false positives on 225 real steps (W-B); reads 0 files in RADE and 33-332.Z (no `audit-instructions:` line; audit-the-audit A15) |
| rule caps and pointers, skills well-formed (`bloat_check*.py`) | keep; change the T2 measure | 17 of 25 failed CI runs (2026-11-13 to 11-24): a changed rule line with no conflict-check record; in the kit the session load counts the template NEXT_PROMPT.md, not KIT_HANDOFF.md (~6,100 real tokens, about 600 over the 5,500 cap; A10); no standard tool for a rule census; T2 counts tests and only `scripts/` (audit-the-audit A1, A2) |
| deny rules (`check_blocks.py`) | keep | the one list of blocked git forms for the hook and settings |
| project log, decisions approval quote, plan coverage (`log_check*.py`) | keep | the T6 and T7 checks stop a DECISIONS row with no approval quote |
| fleet format (`fleet_harvest*.py`) | keep | the fleet page reads it; no standard reader |
| python lint (ruff) | keep | the standard tool that replaced custom Python checks (P2 (a)) |
| shellcheck (WARN) | keep | standard tool (P2 (g)) |
| bandit, gitleaks (full lane; a SKIP line when one is missing) | keep | standard tools; the local run of the scans of `.github/workflows/security.yml`, which skips pull requests in a private repo (2026-11-25) |
| self-tests (each `--test`, `*_cli_test.py`) | keep; shrink done | #158 (merged, 00a0102) merged 4 copies of the CLI test helpers (-105 lines) |
| kit lock (`check_lock.py`), drift (`drift.py`), sync (`sync_baseline*.py`, `sync_merge.py`) | keep until P3 | P3 (a package) can move 13,237 kit-owned lines out of each project; lock and sync change then |
| token log (`token_log*.py`) | keep (decided, plan decision 5) | kit only, 1,566 lines with tests; OpenTelemetry needs a collector (W-C) |
| site and brand (`build_site*.py`, `fulcrum_palette.py`, `timeline.py`) | keep (timeline.py decided; the others measured in P2) | real use; 33-332.Z `site_page.py` imports `fulcrum_palette.contrast` after its PR 77 |
| stop, worker guard, first use, check-in (`stop_check.py`, `worker_guard*.py`, `first_use_check.py`, `session_checkin.sh`) | keep | hooks; no standard tool covers the stop and worker rules |
| check.sh, pre-push (`scripts/check.sh`, `scripts/git-hooks/pre-push`) | keep | the one front door of the checks; the hook runs the guards on a branch push and the full lane on a push to the default branch |
| CI content step (`.github/workflows/`) | keep; fix for Dependabot | 6 of 6 Dependabot runs failed with no denylist secret (a setup error, not a defect) |
| settings reader (`check_settings*.py`), kit addresses (`kit_config.py`) | keep | the one reader of `.check` and of kit.config.json (one home) |
| skill use (`skill_use.py`) | keep until 2026-12-08 | the skill-use audit of P2 (j) reads it; decide at that audit |
| page measure (`.claude/skills/verify/measure.mjs`) | keep | the verify skill's UI numbers (contrast, targets, scroll) |
| the audit skill (`.claude/skills/audit/SKILL.md`) | shrink the metrics, keep the procedure | 4 of its metrics are not measured or can be gamed (A4, A8, A9 and T2 in A1); proposals in the report |
