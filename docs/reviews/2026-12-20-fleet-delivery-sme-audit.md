# Fleet delivery process: SME audit

As of 2026-12-10 07:15 America/Chicago, kit `main` at 9e19996 (after PR #503).

## 1. Mode, inputs, evidence

Mode: full. The target has several parts that interact: kit rules, skills, scripts, GitHub settings and parallel sessions.

- Lens: systems, product/UX (the owner is the user), domain (DoD fleet delivery), security/handover. These are the skill defaults; the request gave no lens.
- Scope: the delivery process across the kit and the app repos. App product code is out of scope.
- Posture: dual-mode.
- Deliverable: this audit and a Decision Sheet.

Evidence read: `AGENTS.md`, `.claude/skills/deliver/SKILL.md`, `.claude/skills/delegate/SKILL.md`, `.claude/skills/handoff/SKILL.md`, `.claude/skills/kit-update/SKILL.md`, `.claude/agents/reviewer.md`, `scripts/release_guard.py`, `scripts/writer_check.sh`, `.github/workflows/`, `docs/DECISIONS.md`, `docs/reviews/2026-12-10-friction-audit.md`, the two kit session transcripts (last ~40% of each), and PR data for 11 repos.

Commands run:

| Command | Result |
|---|---|
| `scripts/check.sh` on 89172b2 | CHECK PASS, 66 of 68; WARN for skill size over 1000 words (8 skills) |
| `git ls-remote --tags origin 'v1.1[3-5]*'` | v1.13.0, v1.14, v1.14.0 |
| `gh api repos/rhope-ops/archimedes_lever/releases` | v1.14.0 created 2026-12-10 13:02:48Z |
| `gh api repos/rhope-ops/<repo>/rulesets/<id>` (kit, anax) | "protect main": no delete, no force push, merge commits only, required checks; bypass: repository role |
| `gh api repos/rhope-ops/<repo>` (6 repos) | auto-merge allowed, branches deleted on merge |
| PR #503 pr-guard log | `PR-ACCEPT FAIL` and `PR-REVIEW FAIL ... "pending" is not` on text format |

## 2. Severity rules

- **BLOCKER:** causes data loss, a security or privacy breach, or wrong results in normal use; or makes handover impossible. Fix before release.
- **MAJOR:** fails under a realistic but less common case, or costs the owner real work each time. Fix soon.
- **MINOR:** small risk or friction. Fix when nearby.
- **OPPORTUNITY:** not a defect; a cheaper or better way.

## 3. Findings (Confirmed)

| # | Severity | Subsystem | Evidence | Fix |
|---|---|---|---|---|
| 1 | MAJOR | release / rollout | v1.14.0 was created at 13:02:48Z, and #503 merged at 13:05Z. `docs/changes/claude-exciting-hamilton-5cym47.md` is still unreleased. Under the new weekly train, apps keep the old lanes for up to 7 days. | The Administrator calls one release now (v1.15.0, MINOR), or accepts a week's wait. See D1. |
| 2 | MAJOR | release pace | `scripts/release_guard.py:16-17`: "Release pace is a process rule". The old rule ("one a day") was broken 18 times in 4 days. Text alone did not hold. | `release_guard.py` tag mode refuses a tag within 7 days of the last patch tag unless the release PR text has a line `Extra release: the Administrator, <quote>, <time>`. |
| 3 | MAJOR | parallel writers | `scripts/writer_check.sh:83` ends `exit 0`; header: "it informs; it does not block". A session reported that its kanon branch was overwritten, and the kanon change set "no longer applies cleanly" after kanon #412. | Make `writer_check.sh` exit 1 on an overlap WARN, and run it in `session_checkin.sh` and the pre-push hook (fast lane). |
| 4 | MAJOR | coordinator cost | `.claude/skills/handoff/SKILL.md:52-53` and `delegate/SKILL.md:95-98` say how to archive a child. No text ends a coordinator. The coordinator ran 25 h 23 m, about $300; the UI child about $320, about $1–1.7 a turn. | delegate: a coordinator ends (handoff, then a new session) when its batch merges, or at 8 h or 250k context tokens, whichever is first. |
| 5 | MAJOR | kit sync | No workflow or script opens the app sync PRs (`.github/workflows/` has none; kit-update is a manual skill). 133 app PRs were sync, pin or relock work, each made by a session by hand. | One script, `scripts/sync_fleet.sh <tag>`, that opens one sync PR per active app after `release.yml` and turns on auto-merge. A scheduled task or the release session runs it. |
| 6 | MINOR | rule conflict | `AGENTS.md:48` "Releases are MINOR/PATCH; ask before MAJOR." vs `deliver/SKILL.md:91` "MAJOR when kit rule text changed". Every rule edit forces an ask, or it breaks one of the two rules (v1.10.1 and v1.12.0 shipped rule text as MINOR). | deliver step 2: "MINOR when kit rule text changed; MAJOR only when the Administrator asks for it". |
| 7 | MINOR | CI paperwork | PR #503 pr-guard failed 3 times on text format only (`PR-ACCEPT FAIL`, `PR-REVIEW FAIL`). The diff was correct. | pr-guard keeps the checks and prints the exact missing line in the summary. The PR template has an `## Acceptance criteria` stub and a `Review:` line stub, so a new PR passes the format check on first push. |
| 8 | MINOR | stale sessions | The open "Kit · Fleet UI audit" session started before #503 and still has the old lanes in context. | Send it one message: "re-read AGENTS.md; #503 changed the lanes". |
| 9 | OPPORTUNITY | context cost | `check.sh` WARN: deliver 2,915 words, audit 3,561, instructions 2,269, app-ui 2,047. Agents load them each delivery. | Split each skill into a short core (≤1,000 words) and a reference file read on demand. |
| 10 | OPPORTUNITY | review cost | `AGENTS.md:55` "tier at least the author's": an Opus author gets an Opus review on every PR, 515 PRs in 4 days. | Text-only and test-only diffs use the fast tier; code and Lane B keep the author's tier. |

## 4. Not reproduced and [Unverified]

- [Unverified] "I accidentally merged 2 things" (the owner's quote). The transcript pages that were read show no accidental merge. Evidence that would settle it: the first 20 turns of the UI session, or `git log --merges` of the merge commits whose PR was not opened by the merging session.
- [Unverified] A Lane B label or approval gate in pr-guard would stop agents. The agents act with the owner's own GitHub identity, so a label the agent adds looks like the owner's. Evidence that would settle it: who the `sender` of a label event is when a cloud session adds it.
- [Unverified] The self-hosted runner as a single point of stall. App rulesets need `runner / ps51` and `runner / local-checks`. If the runner is offline, no app PR can merge. Evidence that would settle it: runner uptime over the window.
- Not reproduced: "CODEOWNERS needs a paid plan". The rulesets are active on private repos, so the plan supports rulesets. CODEOWNERS review still cannot work for a solo owner: GitHub does not let an author approve their own PR, and the agents author as the owner.

## 5. Unconstrained challenge

- **Assumption: every app must carry a copy of the rules.** `AGENTS.md:58` (Defaults 12, "The kit owns this file") and 133 sync PRs. Alternative: apps keep only Commands and Project rules. They load the kit rules from one pinned place, such as a `kit/` git submodule at the minor tag, updated by one grouped Dependabot PR a week with auto-merge on green. Then a kit rule edit costs 0 app PRs.
- **Assumption: the owner must read rule text to keep the fleet safe.** 14 decisions in 4 days (`docs/DECISIONS.md`) show the opposite effect: rule text changed so often that the approvals were not real reviews. Alternative: freeze the hard rules for 30 days. Only a safety incident opens them.
- **Over-investment:** the process layer (9 hard rules, 12 defaults, 21,455 words of skills, guard scripts) is larger than many of the apps it delivers. Under-investment: automation of the repeated steps (finding 5) and hard gates (findings 2, 3).

## 6. Quality of life

- Owner: one approval list a day, with a one-click link per PR. Today asks arrive one by one across sessions.
- Maintainer (agents): a PR template that passes pr-guard as written (finding 7). A sync script in place of a hand-made sync per app (finding 5).

## 7. Remediation plan

- **Wave 1 (today, Lane B, one PR):** findings 2, 3, 6 and 7. Exit check: `scripts/check.sh` passes. A test tag 2 days after the last one fails in `release_guard.py`. `writer_check.sh` exits 1 on a planted overlap.
- **Wave 2 (with the next release):** finding 1 (the release itself) and finding 5 (`sync_fleet.sh`). Exit check: one command opens 8 sync PRs, and they merge on green with no session.
- **Wave 3 (process):** findings 4, 8, 9 and 10. Exit check: no coordinator lives past 8 h. The deliver core is ≤1,000 words.

## 8. Decision Sheet

| # | Decision | Options (REC first) |
|---|---|---|
| D1 | When the apps get the #503 rules | **A. Release v1.15.0 now as the one extra release this week** · B. Wait for next week's train |
| D2 | Hard gate for release pace | **A. `release_guard.py` refuses a tag within 7 days without an "Extra release" line** · B. Keep it as text |
| D3 | Writer check | **A. Block (exit 1) on overlap in check-in and pre-push** · B. Keep warn-only |
| D4 | Coordinator lifetime | **A. End at batch merge, 8 h or 250k tokens** · B. No limit |
| D5 | App sync | **A. `sync_fleet.sh` with auto-merge** · B. Submodule plus Dependabot (bigger change, removes the sync entirely) · C. Keep manual |
| D6 | Version level for rule text | **A. MINOR; MAJOR only on request** · B. Keep MAJOR plus ask |

## 9. Verdict

**Hold.** No BLOCKER. Findings 1 to 5 each cost the owner real work at every release, and #503 does not reach the apps until finding 1 is decided.
