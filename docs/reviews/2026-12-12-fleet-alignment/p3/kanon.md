# Prompt audit: kanon (own layer)

Scope: snapshot at `/tmp/claude-0/s/867911002025/scratchpad/p3/kanon` (main, kit lock 1.15.0, mode cached). Target model: current Claude model. Method: the pattern scan of `claude-api/shared/prompt-audit.md` (Group 1 pressure language, Group 2 stale facts, contradictions, duplicates) plus a check of every named path with `ls`/`grep`. Nothing was edited and no test was run. Every file under `.claude/` and AGENTS.md is a guard/instruction file (hard rule 8): each proposed edit below needs the Administrator's request.

Not own layer, skipped: all kit files in `.check.lock` (agents, kit skills, `docs/rules/rounds.md`, `docs/code-standard.md`). Note: kit scripts (check_content.py, build_app_html.py, ...) are not tracked in this repo (cached mode, `scripts/kit`), so their absence from the snapshot is not a staleness finding.

## Word counts

| File | Words | Loaded |
|---|---|---|
| CLAUDE.md | 1 | always (imports AGENTS.md) |
| AGENTS.md (whole) | 1634 | always |
| AGENTS.md own part (Commands 49 + Project rules 164) | 213 | always |
| .claude/skills/round/PROJECT.md | 1400 | with the round skill (almost every Kanon session) |
| .claude/skills/deliver/PROJECT.md | 105 | with the deliver skill |
| .claude/skills/verify/PROJECT.md | 67 | with the verify skill |
| docs/rules/project-rules.md | 278 | on demand (pointed to by Project rules) |
| docs/dev-setup.md ("Commands (full text)") | 1050 | on demand (pointed to by Commands) |
| docs/code-standard-project.md | 332 | on demand |

Shouting scan: no MUST/ALWAYS/CRITICAL/IMPORTANT in own files. One capital "FAILED" (round/PROJECT.md:19) is a status word, not a booster. Nine lowercase "never" in round/PROJECT.md are plain rules (see K13 for those that only repeat a check). The always-loaded own part is lean; the weight sits in round/PROJECT.md and the facts in it are stale.

## Findings

| id | file:line | pattern | why it is a problem | proposed fix | conf | sev |
|---|---|---|---|---|---|---|
| K1 | .claude/skills/round/PROJECT.md:16 | stale fact | Says to search Gmail for subject "90161Z R<NN>"; the round e-mail is now "Kanon R57 PASSED" (docs/reviews/2026-12-09-r57-results.md source line). An agent searches for a subject that no longer exists and reports no results. | Search for `Kanon R<NN>`. | high | MAJOR |
| K2 | round/PROJECT.md:3,26 | stale fact | Task script and download names `90161Z-T<NN>-<slug>-r<N>.ps1`. Repo has 0 such files and 32 `Kanon-T..` files; tests/check_flow_defs.py:14 enforces `Kanon-T<NN>-<slug>-r<N>`. An agent names new files wrongly and a check fails. | Use `Kanon-T<NN>-<slug>-r<N>` in both lines. | high | MAJOR |
| K3 | round/PROJECT.md:42,43,46,70; :10 | stale fact | Names tools that do not exist: `scripts/build_paste_bundles.py`, `scripts/rade.lock.json`, `scripts/bump_lock.py`, `scripts/build_go_page.py` (and "index.html task cards"; there is no index.html), docs/dev-setup.md heading "RADE engine" (now "Anax engine"), bundle path `scripts/gov/paste/90161Z-R<NN>-round-r<N>.ps1` (now `paste/Kanon.ps1` + `paste/Kanon.txt`). The build steps cannot be run as written. | Replace with `python3 scripts/anax_stub.py build`, `scripts/anax.lock.json`, `python3 scripts/anax_stub.py lock engine-v<N>`, `python3 scripts/build_readme.py`, `paste/Kanon.txt`; "RADE" becomes "Anax". | high | MAJOR |
| K4 | round/PROJECT.md:64,77 | contradiction | Tells the agent to give the person `https://github.com/rhope-ops/90-161.Z`. AGENTS.md:76 and project-rules.md:12 (Next-step link) say `https://github.com/rhope-ops/kanon`; site.config.json repo is `kanon`; go.md uses kanon. The older repo name sends the person to the wrong page. | Use `github.com/rhope-ops/kanon` in both lines. | high | MAJOR |
| K5 | round/PROJECT.md:28 | stale fact | Task folder `...\RADE\90-161.Z\T<NN>`. go.md and paste_bundles.json now use the OneDrive folder `Anax\Kanon` (`folder: Kanon`, `oldFolder: Kanon`). The window and go.md would name a folder the app does not use. | Administrator to confirm the current layout; then rewrite the path. No diff (cannot verify the T<NN> subfolder from the repo). | medium | MAJOR |
| K6 | deliver/PROJECT.md:10 | contradiction | Gate 3 requires the hosted "checks" pull-request check (check.yml, ubuntu-latest). Kit deliver SKILL "Blocked steps" (26-12-10) says a hosted job that did not start is not a finding and not a blocker; local-checks.yml is the runner. Following the PROJECT.md literally blocks every merge when the hosted job does not start. | Administrator decides: name `local-checks` as the required check and cite the kit rule for a hosted job that did not start. Guard-file edit (lane B: it changes a merge gate). No diff. | medium | MAJOR |
| K7 | round/PROJECT.md:46 | stale/contradiction | Rule: "a bundle that main already has never changes", checked by scripts/bundle_revision.py "both lanes". Reality: scripts/check.local.sh:12 makes it a WARN only (owner, 2026-12-08), and the bundle name `paste/Kanon.ps1` has no `-r<N>`, so bundle_revision.py's `-r(\d+)\.ps1$` match is dormant. The agent either raises a revision that nothing tracks or skips a rule the file says is hard. | Administrator to say whether the rule is still wanted; then reword to the real behavior. No diff. | medium | MAJOR |
| K8 | tests/run_rounds.sh:83-96, tests/run_probes.sh swap() (line 212) | live call guard | The real round bundle runs under pwsh in the cloud with the NIPR gate defused by sed (Get-OwnFqdn stub). The only protection against its live reach checks (Test-WebReach on the Power Automate portal and the site address) is a sed rewrite of `Url = 'https://make...'` to file:// and an empty site. No assertion proves the rewrite matched. If the bundle form drifts, the check calls the real host from the container. See "Network calls" below. | Add an assertion that no `https://` literal remains in the swapped script, and run the bundle with a dead proxy (`HTTPS_PROXY=http://127.0.0.1:9`). Only tightens. hard-rule: Administrator only (touches the reconnaissance rule area and a guard script). | medium | MAJOR |
| K9 | round/PROJECT.md:5,73 | stale reference | Names AGENTS.md "Project rules (Gov device, What people see, Round results)" and "Delegation". No "What people see" rule exists; "Delegation" is now "Fresh review" (Default 11). Also "hosted check" (line 73) and "RADE release" (line 10). | Reword to the current names. | high | MINOR |
| K10 | round/PROJECT.md:18 | stale reference | "the form of the R25 file". docs/reviews has only the R56 and R57 results files. | "the form of the newest results file in docs/reviews/". | high | MINOR |
| K11 | deliver/PROJECT.md:3,10,11 | stale reference | "Lane C (AGENTS.md "Delivery")": kanon AGENTS.md has lanes A and B only and no section "Delivery" (the Project rule of that name is a one-liner). "ask the PFM" where AGENTS.md says the Administrator approves lane B. | "Lane B (AGENTS.md Default 3) still goes to the Administrator." | high | MINOR |
| K12 | round/PROJECT.md (3, 5, 9, 22 ...), deliver/PROJECT.md, .check:11-20 | naming | "the PFM" is used for the approver in own files; AGENTS.md calls the approver "the Administrator" and never defines PFM (README uses PFM as an end-user role). Agents cannot tell if both are one person. | Administrator to state it once ("the PFM is the Administrator") in project-rules.md, or rename. | low | MINOR |
| K13 | round/PROJECT.md:27,42,43,31 | duplicate | "Never edit between the markers", "Never hand-edit a bundle", "the pre-push hook lints changed files", "lock moves only on request" repeat kit round SKILL step 3 or a stale check (`build_task_scripts.py --check`, `anax_stub.py build --check` in tests/run_probes.sh:81,92) that fails on a hand edit. | Drop the sentences; keep the build command. | medium | MINOR |
| K14 | round/PROJECT.md section 5 (49-66) | duplicate of kit | Items 1-5 of the usability bar restate kit round SKILL "Write the steps for the person" (steps 2-6), the `instructions` skill and hard rule "Instructions people follow"; tests/check_guide_text.py enforces the 200-character and one-action limits. The Kanon-only parts are the screen-name method, raw URL rule and "go.md holds only the start steps". | Keep the three Kanon-only bullets; cut the rest (about 150 words). | medium | MINOR |
| K15 | round/PROJECT.md (about 14 places) | history narrative | Date and "(PFM, 2026-11-14)" stamps, "(was 600 KB)", "replaces 'one new session for each round'", "R30 on", "R47 and later". The rule is the behavior; provenance already lives in docs/DECISIONS.md (One home). | Drop stamps and replaced-rule notes; keep the rule. | medium | MINOR |
| K16 | round/PROJECT.md:21; project-rules.md:11; AGENTS.md:75; kit Default 6 + docs/rules/rounds.md | duplicate | Trashing the round e-mail is stated in four places. | Keep round/PROJECT.md step 6 (it adds the list of date, time and subject); in project-rules.md:11 keep only "per the round skill". | medium | MINOR |
| K17 | round/PROJECT.md (whole) vs kit round SKILL:11-21 | contract mismatch | Kit skill says each repo keeps "a 5-line PROJECT.md slot table"; this file is 1,400 words of procedure. AGENTS order of authority lets PROJECT.md win, so it is legal, but the first section a round needs (build, bundle path, README link) is spread over 77 lines. | Put the five slots first (build script, paste path, README link, test site, notes), then the Kanon extras. | low | MINOR |
| K18 | AGENTS.md:60-62 | missing command | Commands holds no Build line; it points to docs/dev-setup.md "Commands (full text)" (1,050 words) and round/PROJECT.md points back to "AGENTS.md Commands" for the build. Circular, and the agent reads 1,050 words for two commands. | Add `Build: python3 scripts/anax_stub.py build, then python3 scripts/build_readme.py (or python3 scripts/rebuild_all.py)`. | medium | MINOR |
| K19 | AGENTS.md:67 vs docs/rules/project-rules.md:3 | duplicate | Each project rule has a short form in AGENTS.md and a "word for word" long form. Not conflicting today; the long file says it is the rule, the short file says it is a short form. Drift risk only. | Add "the long text wins" to AGENTS.md:67 if the Administrator wants it. | low | MINOR |
| K20 | deliver/PROJECT.md:8 | duplicate of hook | Gate 2 spells out `python3 scripts/check_content.py --require-denylist --all --range ...`. The pre-push hook and `scripts/check.sh --content` already run the content check; check_content.py exists only after `--kit-install`. | "the content check passed (`scripts/check.sh --content --all --range origin/main..HEAD`)" or drop the gate (the hook enforces it). Do not loosen: keep the check, shorten the text. | medium | MINOR |
| K21 | deliver/PROJECT.md:3, verify/PROJECT.md:3 | history narrative | "names updated for kit 2026.11.20.1 on 2026-11-18", "text approved in the session that opened this file's pull request". | Drop. | high | MINOR |
| K22 | docs/dev-setup.md:5,29,30; code-standard-project.md | stale / history | "Kit cached mode (v25.1.0)" while `.check.lock` says 1.15.0 and scripts/kit says v25.0.0 (two version schemes). "(session-load cap; kit 2026.11.20.1 ...)" and the line on retired probe scripts are history. | Use the lock version; drop history lines. | low | MINOR |
| K23 | tests/run_probes.sh:3, tests/run_rounds.sh:1-3, scripts/check.local.sh:3-4 | stale header | Headers say "pinned RADE engine from GitHub" and "network access to raw.githubusercontent.com". anax_stub.py:5 uses api.github.com; schima_stub.py also fetches; scripts/kit installs from github.com; run_rounds.sh does a `git ls-remote`. A reader sizing the network allowlist gets it wrong. | List the real hosts: api.github.com, github.com (kit install, ls-remote), raw.githubusercontent.com. | high | MINOR |
| K24 | kit Default 10 (not own) | kit text names a missing file | AGENTS.md:54 names `docs/standards/app-layout-rules.md`; it is not in the repo or `.check.lock`. Kit-owned: report to the kit. | Kit fix. | high | MINOR |

Confidence note: K1-K4, K9-K11, K21, K23 were checked against files in the repo (ls, grep). K5-K8, K13-K17 rest on a reading of intent; confirm with the Administrator.

## Network calls in tests/run.sh and scripts/check.local.sh

No test step names the gov tenant host as a live target. `usaf.dps.mil` appears only as an invented origin string: tests/test_kanon_ui_defects.py:23 (answered inside the test by Playwright `page.route`, "no network") and tests/run_probes.sh:67 (a grep that forbids real site paths). The attempt from the container therefore came from one of the paths below. The cause cannot be fixed from reading alone.

| Step | Where | Live call | Skips off a gov device? |
|---|---|---|---|
| `anax_stub.py build --check`, `verify` | check.local.sh:13, run_probes.sh:91-92 | api.github.com (Contents API), once per lock, then `.anax-cache` | No. Fails when no network and no cache. |
| Schima packager | run.sh:200, check_flow_* | api.github.com once per locked commit | No. |
| `tests/test_rade_fetch.py` | run_probes.sh:89 | real fetch of the locked tool; the fault cases use a dead proxy at 127.0.0.1:9 | No. |
| Newest-engine check | run_rounds.sh:24 | `git ls-remote https://github.com/<repo>` 30 s limit | Soft: no answer prints NOTE NOT RUN and passes. |
| `scripts/check.sh --kit-install` / `scripts/kit` shim | check.sh, dev-setup.md:5 | `pip install git+https://github.com/...` | No. |
| Round bundle run under pwsh ("Enter starts the run", "round bundle text mode") | run_rounds.sh:79-96, run_probes.sh:212-300 | The bundle's own checks `net-flow` and `net-site` call `Test-WebReach` (paste/Kanon.txt:35044,35218,35230). Defused only by sed: Power Automate `Url = 'https://make.powerautomate.appsplatform.us'` to file:///dev/null, `Read-Host 'Type the site address'` to ''. | No. The NIPR gate is replaced by a stand-in name (`Get-OwnFqdn` sed), so the checks run in the cloud. Skipping off a gov device does not happen; the sed is the only guard (K8). |
| WebBridge route tests, UI tests | test_kanon_webbridge_routes.py, test_kanon_html_app.py | 127.0.0.1 only; Playwright routes `https://usaf.dps.mil/**` to a fake | n/a (local). |

## Proposed diff (MAJOR and high-confidence MINOR; not applied)

```diff
--- a/.claude/skills/round/PROJECT.md
+++ b/.claude/skills/round/PROJECT.md
@@ -1,5 +1,5 @@
-Read with `.claude/skills/round/SKILL.md` (the kit skill); this file wins over it (AGENTS.md "Kit files"). Kanon scope: rounds R<NN> and task scripts 90161Z-T<NN>. Also load this skill (with the kit skill) when you build or revise a task script (`scripts/gov/90161Z-T<NN>-<slug>-r<N>.ps1`, section 2), a trigger that the kit skill's description does not name.
+Read with `.claude/skills/round/SKILL.md` (the kit skill); this file wins over it (AGENTS.md "Kit files"). Kanon scope: rounds R<NN> and task scripts Kanon-T<NN>. Also load this skill (with the kit skill) when you build or revise a task script (`scripts/gov/Kanon-T<NN>-<slug>-r<N>.ps1`, section 2), a trigger that the kit skill's description does not name.
-AGENTS.md "Project rules" (Gov device, What people see, Round results) point here. The rules there win; this file holds the steps.
+AGENTS.md "Project rules" (Gov device, Round results) point here. The rules there win; this file holds the steps.
@@ section 0
-- Use the RADE release that exists. An engine change runs in its own Anax session (rhope-ops/anax, under its rules) at the same time; the round moves to it later (PFM, 2026-11-15).
+- Use the Anax release that exists. An engine change runs in its own Anax session (rhope-ops/anax, under its rules) at the same time; the round moves to it later.
@@ section 1
-1. When the PFM says the e-mail is sent or received, search Gmail for the subject "90161Z R<NN>". Never watch Gmail on a timer.
+1. When the PFM says the e-mail is sent or received, search Gmail for the subject "Kanon R<NN>". Never watch Gmail on a timer.
-3. Write docs/reviews/YYYY-MM-DD-r<NN>-results.md in the form of the R25 file: source line ...
+3. Write docs/reviews/YYYY-MM-DD-r<NN>-results.md in the form of the newest results file there: source line ...
@@ section 2
-- File: `scripts/gov/90161Z-T<NN>-<slug>-r<N>.ps1`: 2-digit task number, ... Every file the PFM downloads, and every flow display name, uses the same `90161Z-T<NN>-<slug>-r<N>` form (tests/check_flow_defs.py checks flow/defs).
+- File: `scripts/gov/Kanon-T<NN>-<slug>-r<N>.ps1`: 2-digit task number, ... Every file the PFM downloads, and every flow display name, uses the same `Kanon-T<NN>-<slug>-r<N>` form (tests/check_flow_defs.py checks flow/defs).
@@ section 4
-1. `python3 scripts/build_paste_bundles.py` regenerates `scripts/gov/paste/90161Z-R<NN>-round-r<N>.ps1`. Never hand-edit a bundle.
-2. The engine comes from `scripts/rade.lock.json` (SHA-256 checked). The lock moves only on the PFM's request: `python3 scripts/bump_lock.py engine-v<N>` (docs/dev-setup.md "RADE engine").
+1. `python3 scripts/anax_stub.py build`, then `python3 scripts/build_readme.py`, regenerate `paste/Kanon.ps1` and `paste/Kanon.txt`.
+2. The engine comes from `scripts/anax.lock.json` (SHA-256 checked). The lock moves only on the PFM's request: `python3 scripts/anax_stub.py lock engine-v<N>` (docs/dev-setup.md "Anax engine").
@@ section 5
-- The PFM types only the first address by hand (the bookmark github.com/rhope-ops/90-161.Z, the README); keep any address he must type short.
+- The PFM types only the first address by hand (the bookmark github.com/rhope-ops/kanon, the README); keep any address he must type short.
@@ section 6
-1. Build: task scripts, round definition, bundle, go.md task; then run `python3 scripts/build_go_page.py` (it writes the task cards into index.html).
+1. Build: task scripts, round definition, bundle, go.md task; then run `python3 scripts/build_readme.py` (it writes the task part of the README).
-4. Fresh review of the code diff (AGENTS.md "Delegation"); start it while the hosted check runs.
+4. Fresh review of the code diff (AGENTS.md Default 11 "Fresh review"); start it while the pull-request checks run.
-8. Tell the PFM the round is ready, with the link https://github.com/rhope-ops/90-161.Z (the README; never a github.io page or a .ps1 file).
+8. Tell the PFM the round is ready, with the link https://github.com/rhope-ops/kanon (the README; never a github.io page or a .ps1 file).
--- a/.claude/skills/deliver/PROJECT.md
+++ b/.claude/skills/deliver/PROJECT.md
-Read with ... From the "Delivery" Project rule (the PFM, 2026-11-13; 2026-11-15; names updated for kit 2026.11.20.1 on 2026-11-18).
+Read with ... From the "Delivery" Project rule.
-- Lane C (AGENTS.md "Delivery") still asks the PFM first.
+- Lane B (AGENTS.md Default 3) still goes to the Administrator first.
--- a/.claude/skills/verify/PROJECT.md
+++ b/.claude/skills/verify/PROJECT.md
-Read with ... From the PFM, 2026-11-20 (text approved in the session that opened this file's pull request).
+Read with ...
--- a/tests/run_probes.sh
+++ b/tests/run_probes.sh
-# Network: the bundle check reads the pinned RADE engine from GitHub (cached after one download); the fake sites are local.
+# Network: api.github.com (the pinned Anax engine and the Schima packager, cached after one download); the fake sites are local.
```

Not in the diff (need the Administrator): K5, K6, K7, K8, K12 to K20, K22.
