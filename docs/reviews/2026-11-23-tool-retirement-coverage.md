# Tool retirement program: plan coverage list (step 7, rule T7)

APPROVED by the Maintainer, 2026-11-23 ~14:44 America/Chicago, in this session's chat (own message: "1approve 2yes";
item 1 = approve the whole list, item 2 = the 4 features stay out). Written 2026-11-23 ~14:15 America/Chicago by session "Kit · Tool retirement · 2026-11-23"
(session_01PyXpdTtcLuv26JT5RFfzye). The plan starts from this list.

Sources: FLEET-MASTER-PLAN-v2.md (the Maintainer's Drive, folder Rhope, compiled 2026-11-22; read 2026-11-23) and the
approved prompt [2026-11-23-tool-retirement-prompt.md](archive-index.md#2026-11-23-tool-retirement-prompt-md). Rows name items by ID and a
neutral title; they do not quote the source text (it holds personal data and a token).

## Counting rule (what the T7 check counts)

- Master plan items: the 6 DEC lines, the 19 Part 1 checkboxes (1.1-4.3) and the 11 Part 2 checkboxes (P2-1..P2-11).
  Compound Part 2 items are split into sub-rows (a, b, ...); the item counts once, each sub-row gets its own mark.
- Prompt items: steps 1-7 with their named sub-items, the 7 rules, the 2 proof blocks, the plan format and the
  "no new AGENTS.md lines" constraint.
- Not items (evidence only): the master plan's delta table (section 1) and token tables (section 2).
- Marks: **in** (this program does it; the column names the prompt step), **out** (not this program; the reason), **later**
  (wanted, not now; the trigger), **ask** (the Maintainer marks it; REC given). An unmarked or "ask" row blocks the plan.

## A. Master plan decisions (6)

| ID | Item | Mark | Step / reason |
|---|---|---|---|
| DEC-1 | Handover scope: only ICF leaves; retained repos keep org values in one config file | in (constraint) | Steps 3, 6: no trial removes a config home |
| DEC-2 | Role titles Maintainer / Content Approver / Release Manager | in (constraint) | Rule T6 builds on it |
| DEC-3 | Brand: Option A for DoD tools, Fulcrum for the kit | out | UI tokens, not tools; fleet v2 owns it |
| DEC-4 | Remove ExecutionPolicy Bypass (CI only keeps it) | in (constraint) | Steps 3, 6: no generator or pac trial brings it back |
| DEC-5 | DoD security scope excludes ICF-Source | in (constraint) | Step 6: CodeQL, SBOM, hashes not in ICF |
| DEC-6 | Keep the ICF analytics beacon, parameterized | out | Fleet v2 / ICF handover |

## B. Master plan Part 1 (19): fleet v2 owns these

Status source: [2026-11-23-fleet-v2-coordinator-state.md](archive-index.md#2026-11-23-fleet-v2-coordinator-state-md) and the fleet v2 plan.
Not verified in this session. Fleet v2 is still open (ICF #248 split, ICF kit 11.0.1 sync).

| ID | Item (short) | Mark | Reason / link to this program |
|---|---|---|---|
| 1.1 | Kit: remove shell=True | out | Fleet v2 (kit 11.0.0) |
| 1.2 | Kit: hygiene files and SAST CI (bandit, gitleaks) | out | Fleet v2; its security.yml is an input to step 2 (gitleaks trial) |
| 1.3 | Kit: role words, kit.config.json | out | Fleet v2 (DEC 2, DEC 7 of fleet v2) |
| 1.4 | Kit: split scripts to 450, unittest discovery | out | Fleet v2; the split lib modules enter the step 1 inventory |
| 1.5 | Kit: Fulcrum v2, CSP in build_site.py | out | Fleet v2 |
| 2.1 | RADE: kit sync, requirements, offline check | out | Fleet v2 |
| 2.2 | RADE: Bypass, TLS, urlopen, XSS, CSP | out | Fleet v2 |
| 2.3 | RADE: apps.json, role words, splits, Option A, engine release | out | Fleet v2 (engine-v36); release tooling enters step 3 |
| 3A.1 | 90-161.Z: kit sync, lock bump, rebuild_all.py | out | Fleet v2; rebuild_all.py and bump_lock.py enter step 3 |
| 3A.2 | 90-161.Z: Bypass, OneDrive paths, SHA256SUMS, XSS | out | Fleet v2 |
| 3A.3 | 90-161.Z: 6 splits, site.config.json, Option A | out | Fleet v2 |
| 3B.1 | 33-332.Z: kit sync, hygiene, PSScriptAnalyzer cache | out | Fleet v2 |
| 3B.2 | 33-332.Z: paste dedup, splits, build_paste_test.py | out | Fleet v2; build_paste.py enters step 3 |
| 3B.3 | 33-332.Z: Option A, CSP, SVG size | out | Fleet v2 |
| 3C.1 | ICF: kit sync, CI split, owner file, beacon config | out | Fleet v2 |
| 3C.2 | ICF: module splits, preload, caching, content_pipeline.py | out | Fleet v2; content_pipeline.py enters step 3 |
| 4.1 | ICF: Option A tokens, CSS partials | out | Fleet v2 Stage 4 |
| 4.2 | ICF: ARIA, focus, release files | out | Fleet v2 Stage 4 |
| 4.3 | ICF: history scan, shadow handover drill | out | Fleet v2 plan B.20: a step for the incoming maintainer |

### B2. Part 1 sub-parts that fleet v2 dropped or left open (no owner now)

| ID | Sub-part | Mark | REC |
|---|---|---|---|
| B2-1 | 1.4 `.kit-manifest.json` (fleet v2 B.5: dropped, check_lock.py extended) | out | Closed by fleet v2 DEC; nothing to do |
| B2-2 | 1.3 move history to docs/archive/ (fleet v2 B.2: not done) | out | Closed by fleet v2 DEC 2 |
| B2-3 | 3C.1 owner file rotation (fleet v2: staged only, ICF #246) | out | ICF handover, not tools |
| B2-4 | 4.3 shadow handover drill (needs the incoming maintainer) | out | ICF handover, not tools |
| B2-5 | 6 kit repos still on kit 10.0.0 (fleet v2 B.21) | in | Step 1 inventory and step 4 distribution design (not the trials) |
| B2-6 | ICF preload tags A/B (coordinator state "Needs the Maintainer") | out | Fleet v2 open question |
| B2-7 | 4.3 ICF pre-transfer scans: author counts from `git log --all` (counts only, no names), `scripts/check_content.py --all`, branch rulesets and secret scanning of icf and ICF-Source | in | Read-only; runs after the Maintainer approves this list |

## C. Master plan Part 2 (11)

| ID | Item (short) | Mark | Step / reason |
|---|---|---|---|
| P2-1 | Installable kit CLI package (pipx) | in | Step 4: the pip/pipx package is a third candidate next to the pre-commit hook repo and the reusable workflow |
| P2-2 | Standard linters and secret scanners | in | Step 2, with 3 added pairs: bash checks vs shellcheck, PowerShell checks vs PSScriptAnalyzer, check_content* vs trufflehog next to gitleaks |
| P2-3a | Authenticode signing of paste bundles | out (proposed) | Needs the Maintainer's certificate; prompt "pending, not in scope yet" |
| P2-3b | Paste truncation sentinel (start/end checksum) | in | Step 6: RADE, 90-161.Z, 33-332.Z; no certificate needed |
| P2-4a | Build-time static HTML with a standard Markdown library (90-161.Z, RADE) | in | Step 6 |
| P2-4b | Remove the runtime fetch, offline with connect-src 'none' | in | Step 6, same trial as P2-4a |
| P2-5a | CodeQL | in | Step 6 (kit, RADE, 90-161.Z, 33-332.Z) |
| P2-5b | CycloneDX SBOM | in | Step 6 |
| P2-5c | Hash-pinned Python (pip-compile --generate-hashes) | in | Step 6 |
| P2-6a | TableLayoutPanel or XAML instead of manual pixel math (RADE) | in | Step 6 |
| P2-6b | 125/150/175 % DPI tests in window CI | in | Step 6 |
| P2-7a | pac solution instead of the flow ZIP/XML builders (90-161.Z) | in | Step 6 |
| P2-7b | One versioned module instead of -r1..-r14 file names | in | Step 6 |
| P2-8a | Build-time ==term== markup instead of character offsets (ICF) | in (trial only) | Step 6. Read-only trial until fleet v2 closes; the result is shown to the Maintainer, the incoming maintainer may own the change |
| P2-8b | Split questions and glossary JSON by Block (ICF) | in (trial only) | Step 6, same terms as P2-8a |
| ION-1 | Ion (33-332.Z) PII detector accuracy benchmark: synthetic files with invented PII; Ion vs Microsoft Presidio (Purview if the Maintainer's account can run it); recall and precision per type; what Ion misses | in (added) | Research R4e. The Maintainer's answer, 2026-11-23 ~15:15 America/Chicago: "add to the program". Comparison only: Ion stays paste-only on PS 5.1 (33-332.Z DECISIONS rows 41, 61, 76) |
| AUD-1 | Every check names the defect it prevents; a check with no testable goal is retired | in (added) | Plan; Relayed by the coordinator (the Maintainer's "1a" in its chat, 2026-11-23 ~15:35); approved here 2026-11-23 ~15:30 |
| AUD-2 | A change made to pass a check gets a goal-based fresh review ("is the code easier to change, or did only the number move?"; "number only" = MAJOR) | in (added) | Plan (review rule text); same source |
| AUD-3 | Outcome metrics over proxies: defects found per check, mutant kill rate, files per typical change, fix-of-a-fix rate; line and file counts become warnings only | in (added) | Plan; conflicts with R1 (80 % split) and T2 (line ratchet): the plan shows the conflict for the Maintainer's choice; same source |
| AUD-4 | Sample audit of today's check-driven splits (ICF #248, the kit's _parse/_rules/_steps/_test splits, 90-161.Z's 6) by a reviewer on a different model: cohesive or arbitrary; bad ones redesigned in the program | in (added) | Research R4f; same source |
| AUD-5 | The audit skill and scripts/bloat_check*.py get the same retire / shrink / keep record | in (added) | R1 inventory has bloat_check*.py ("Rule caps and audit"); the skill joins it; same source |
| AUD-6 | Guard workarounds: a check scans each worker's diff and scratch output for workarounds of a guard, and a review finding of one is MAJOR, scratch included | in (added) | P2: `scripts/worker_guard.py --scan` (AUD-6a) and skill text S8 (AUD-6b). Relayed by the coordinator (the Maintainer's "2a" in its chat, ~17:20 by its clock); approved here 2026-11-23 ~17:15 America/Chicago (question dialog: "Approve as shown") |
| P2-9 | FSRS spaced repetition (ICF) | out (proposed) | Prompt "pending, not in scope yet"; feature, not a tool |
| P2-10a | Installable PWA manifest (ICF) | out (proposed) | Same |
| P2-10b | IndexedDB and JSON backup (ICF) | out (proposed) | Same |
| P2-10c | Exam navigator drawer (ICF) | out (proposed) | Same |
| P2-10d | Shortcut cheat sheet (ICF) | out (proposed) | Same |
| P2-11a | OKLCH colour tokens (fleet) | out (proposed) | Same |
| P2-11b | Static preview.html for visual QA | out (proposed) | Same |

## D. Prompt items

| ID | Item | Mark | Note |
|---|---|---|---|
| S1 | Kit script inventory in docs/tools.md (65 scripts, 17,096 lines: re-measured 2026-11-23 with `find scripts -name '*.py' -o -name '*.sh'` and `wc -l`) | in | docs/tools.md does not exist yet |
| S2a | code_standard.py vs ruff + pylint + radon | in | |
| S2b | check_content* vs gitleaks rules and detect-secrets | in | Plus trufflehog (P2-2) |
| S2c | sync_baseline / sync_merge / drift / check_settings vs copier and cruft | in | |
| S2d | token_log vs Claude Code OpenTelemetry metrics | in | |
| S2e | check_instructions vs Vale | in | |
| S3a | RADE engine lock and release tooling | in | Per-repo decision by the Maintainer |
| S3b | ICF publish_pages.py vs actions/deploy-pages | in (read-only) | No ICF-Source change until fleet v2 closes |
| S3c | 90-161.Z task-script generator | in | |
| S3d | Other project-specific tools (rebuild_all.py, bump_lock.py, build_paste.py, content_pipeline.py, ...) | in | Found by the step 3 inventory |
| S4 | Distribution by version, one pilot, rollback | in | Plus P2-1 candidate |
| S5 | Kit rule bullets 31 -> 28, old/new text, conflict check | in | Re-measured: 31 kit bullets plus 1 project rule |
| S6 | Part 2 standard replacements | in | Rows P2-4..P2-8 |
| S7 | This list | in | Now |
| T1 | Search-first (3 candidates in docs/tools.md) | in | Supersedes step 3 draft R2 |
| T2 | Ratchet on custom script lines | in | |
| T5 | No stricter cap or new rule without a fleet debt list | in | |
| T6 | One role word; approval only in the acting session's chat; DECISIONS quote | in | Supersedes step 3 draft R4 |
| R1 | Split at 80 % of cap (360 of 450) | in | From the step 3 draft |
| R3 | Fresh cross-repo audit at each release or 14 days | in | From the step 3 draft |
| T7 | Plan coverage | in | This list is its first use |
| PR1 | Retirement proof (same defects, mutants, CI green, lines fall) | in | |
| PR2 | Distribution proof (files per kit change, token cost before/after) | in | |
| PF | Plan format (phases, lanes, models, agents, hours, order, rollback, GAPS) | in | |
| NL | No new AGENTS.md lines | in | |

## E. The Maintainer's answers (question dialog in this session, 2026-11-23 ~14:39 America/Chicago)

Scope: this program. Recorded here, not as a DECISIONS row By the Maintainer.

1. The 4 "ask" rows and the 2 drift items (P2-1, P2-2): "Accept all RECs". Marks above are updated.
2. Repo set: "Kit + 4, sec-source later": trials on archimedes_lever, RADE, 90-161.Z, 33-332.Z and ICF-Source; sec-source later.
3. Start time: "After fleet v2 closes". This session stops after this list until the coordinator says fleet v2 is closed.
   No inventory or trial runs before then.

## E2. The Maintainer's answers, second round (question dialog in this session, 2026-11-23 ~14:42 America/Chicago)

The coordinator reported other choices from its chat; the Maintainer settled each conflict here. Scope: this program.

1. Paste truncation sentinel (P2-3b): IN. Authenticode signing (P2-3a) stays out.
2. Repo set: "12 for inventory, 5 for trials" (11 unique repos, see below). Inventory (step 1, step 3) and the distribution design (step 4) cover the
   kit, RADE, 90-161.Z, 33-332.Z, ICF-Source, sec-source and the 6 repos on kit 10.0.0 (B2-5). Side-by-side trials
   (steps 2, 6) run on the kit + RADE, 90-161.Z, 33-332.Z, ICF-Source. "sec-source" and "SEC-Source" are one repo
   (GitHub names are not case-sensitive; the coordinator confirmed, 2026-11-23), so the inventory has 11 repos, not 12.
3. ICF pre-transfer scans from 4.3 (B2-7): IN. The 30-minute drill (B2-4) stays out.
4. T3 and T4 are not rule texts: T3 "retire plan" = step 2, T4 "reference, don't copy" = step 4. Rule texts for
   approval stay T1, T2, T5, T6, T7, R1, R3. The fleet v2 lessons file now exists (created 2026-11-23 ~14:39
   America/Chicago, after the first searches): branch claude/fleet-v2-lessons, docs/reviews/2026-11-23-fleet-v2-lessons.md
   (not on main yet), and Drive › Rhope, 2026-11-23-fleet-v2-lessons.md. Its section 5 lists T3 and T4 as measures with
   enforcement (T3: one PR per retirement; T4: files changed per kit change), the same mapping. Its 5 causes: (1) new tools instead of existing ones, (2) the kit is copied, not
   referenced, (3) rules and caps grow faster than enforcement, (4) unclear role words and approval paths,
   (5) throughput outran consolidation.
5. Start time: the Maintainer chose "after fleet v2 closes". The coordinator reported fleet v2 closed on 2026-11-23
   (ICF #248, #249, #250 merged). Work starts when the Maintainer approves this list.

## Approval

The Maintainer's own message in this session's chat, 2026-11-23: "1approve 2yes". Item 1: the whole list (79 rows) is
approved. Item 2: FSRS (P2-9), the installable PWA (P2-10), OKLCH (P2-11) and Authenticode signing (P2-3a) stay out.
Scope: this program. Nothing blocks the plan.

## F. Counts (the T7 check compares these)

| Group | Rows | in | out | later | ask |
|---|---|---|---|---|---|
| A. DEC (6 items) | 6 | 4 | 2 | 0 | 0 |
| B. Part 1 (19 items) | 19 | 0 | 19 | 0 | 0 |
| B2. Part 1 sub-parts (extra rows, not source items) | 7 | 2 | 5 | 0 | 0 |
| C. Part 2 (11 items, split into sub-rows) + ION-1 and AUD-1..6 (added) | 29 | 21 | 8 | 0 | 0 |
| D. Prompt (25 items) | 25 | 25 | 0 | 0 | 0 |
| **Total** | **86** | **52** | **34** | **0** | **0** |

Source items: 36 master plan items (6 + 19 + 11) + 25 prompt items = 61, plus 7 items the Maintainer added after the approval (ION-1, AUD-1..AUD-6). Unmarked: 0. Rows "ask": 0.
