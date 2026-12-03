# Plan: fleet improvement sweep (13 repos × 11 skills)


Approved: the Administrator, 2026-12-03 (plan dialog).
Date: 2026-12-03 (America/Chicago) · Project: Personal (fleet) · Session: Personal · Skill quality audit · 2026-12-02

## Context

The Administrator asked to run the improvement-type skills ("revise claude md", "claude md improver", "claude automation recommender", "fewer permission prompts", then "the entire full sweep gamut") on all private repos.

Decisions (DEC, this task, 2026-12-03):
- Repos: 12 private active + the kit `archimedes_lever` = 13 (ion, sofos-source, logs, kanon, anax, schima, archon, SPAR, 36-3003.Z, 65-601.Z, no-more-beyond, transcription_assistant, kit). All 12 are now attached and cloned in `/home/user/<repo>`.
- Output: a report per repo + a fleet summary, then one pull request per repo with the fixes; **I merge none** — the Administrator approves each merge.
- Kit-synced text (AGENTS.md outside "Commands"/"Project rules", CLAUDE.md, `.check.lock` files, kit skills, kit `.claude/settings.json` parts): fix in **one kit PR**; projects get only their own text (Commands, Project rules, PROJECT.md, project code/docs).
- Skills: full gamut (below).

Facts found (2026-12-03, `.check.lock` / `.kit-version`):
- Kit versions: 25.1.2 (ion, kanon, schima, archon), 25.1.0 (anax), 24.0.0 (SPAR, 36-3003.Z, 65-601.Z), 22.2.0 (sofos-source), 13.1.1 (no-more-beyond, transcription_assistant: still "the Maintainer", missing 5 hard rules). `logs` has no code and no kit.
- Code files (py/ps1/js/sh/html): 0–256 per repo; no-more-beyond is 865 MB (art/audio) with 256 code files.

## Skills per repo (11)

| # | Skill | Mode in this sweep |
|---|---|---|
| 1 | claude-md-management:claude-md-improver | audit AGENTS.md/CLAUDE.md quality; project-owned text only for fixes |
| 2 | claude-md-management:revise-claude-md | kit only (uses this session's learnings) |
| 3 | claude-code-setup:claude-automation-recommender | recommendations (hooks, agents, skills, MCP) |
| 4 | fewer-permission-prompts | **thin here**: reads transcripts on this machine (this session only). Run once on the kit; the repo-level run is marked "needs a local run" |
| 5 | engineering:tech-debt | ranked debt list |
| 6 | security-review | whole-repo pass (not a diff) |
| 7 | engineering:documentation | README/docs gaps |
| 8 | code-review (correctness) | whole-repo pass on the top 10 code files by size/churn |
| 9 | simplify | same files; quality only |
| 10 | pr-review-toolkit:pr-test-analyzer | test-coverage gaps |
| 11 | pr-review-toolkit:silent-failure-hunter | error-handling gaps |

Skills 8–11 are built for a diff; here each runs on a repo snapshot, scoped to the top 10 code files, so the cost stays bounded. Confidence the scoped pass finds the main issues: medium.

## Steps

1. **Save this plan** to the kit `docs/reviews/2026-12-03-fleet-improvement-sweep-plan.md` and push it before step 2 (kit "Handoff" default).
2. **Phase 1 – Reports (read-only), Workflow, 13 agents (1 per repo, Opus).** Each agent loads its repo's AGENTS.md rules, runs skills 1, 3, 5–11 (skill 2 and 4 only in the kit agent) and writes `docs/reviews/2026-12-03-improvement-sweep.md` in its clone (not committed yet). Each finding: id, skill, severity (MAJOR/MINOR/NIT), file:line, fix, owner = `project` or `kit`. Gate: 13 report files exist; each names every skill as run / not run + reason.
   - Data boundary: in DoD/NIPR repos the report holds code findings only, no government data, no real site paths; each report passes `scripts/check_content.py`.
3. **Fleet summary.** I merge the 13 reports into `docs/reviews/2026-12-03-fleet-sweep-summary.md` (kit) with counts per repo × severity, and the kit-owned findings de-duplicated (the same finding in 10 repos = 1 kit item). Gate: counts in the summary equal the sum of the report counts (script check).
4. **Phase 2 – Fixes, Workflow, up to 13 agents (1 per repo).** Each agent fixes its repo's MAJOR + MINOR `project` findings on branch `claude/improvement-sweep-2026-12-03`, runs `scripts/check.sh` (pass = `CHECK PASS`) and the repo's own Commands checks, commits with the noreply address, pushes, and opens a PR (REST API) with the report, a `Review:` line and the check result. NITs are listed, not fixed. Out of scope in a project PR: kit-owned files (the `.check.lock` list), hard rules, any guard weakening, any deny-rule removal.
   - fewer-permission-prompts / automation-recommender changes to `.claude/settings.json` that add an allow rule: listed in the PR as a proposal, **not applied** (an allow entry is a guard change; the kit hard rule needs the Administrator's exact approval).
5. **Kit PR.** One agent applies the de-duplicated `kit` findings in `archimedes_lever` (same branch name), with the change note `docs/changes/<branch>.md` and full lane. The fleet gets it at the next kit-update wave (DEC 2026-12-03, unchanged).
6. **Fresh review.** For each of the 14 PRs, a fresh reviewer (Opus, diff + brief only) records MAJOR/MINOR counts; MAJOR → one fix round → re-review. Gate: each PR body has a `Review:` line with 0 open MAJOR or the MAJOR listed.
7. **Report to the Administrator.** One table: repo, PR link, findings fixed / proposed / deferred, check result, review result. I merge nothing; each merge waits for the Administrator's yes.

## Out of scope (listed, not done)

- Kit-update of no-more-beyond and transcription_assistant (13.1.1 → 25.x) and the other behind repos: reported as the top kit finding; it is the next kit-update wave.
- Archived repos and the 3 other public repos.
- No data writes, no deploys, no artifact republish, no Gmail actions, no gov-device rounds.

## Cost and time (guess, confidence low)

- Phase 1: 13 agents × about $6–12 → about $80–160; Phase 2 + reviews: about $100–200. Total guess about $180–360, 3–6 hours wall-clock.
- This is above the session's medium workflow size (under 10 agents); approving this plan approves 2 workflows of 13 agents each, plus up to 14 review agents.
- Stop rule: if Phase 1 actual cost is over $200, I stop and report before Phase 2.

## Verification

- Each report: exists, lists 11 skills with run status, passes the content check.
- Each PR: `scripts/check.sh` last line `CHECK PASS` on head (quoted in the PR), CI green where it runs, `Review:` line passes `scripts/check_review_record.py`.
- Summary counts = report counts (script).
- Nothing merged by me; `git merge-base` not run on main for these branches.

## Risks

- Kit drift: project PRs on 13.1.1 repos can conflict with the next kit-update. REC: keep project PRs to project-owned files only (step 4).
- Many PRs at once (14): review load for the Administrator. REC: the summary table orders PRs by MAJOR count, so the Administrator merges the high-value ones first.
- no-more-beyond size (865 MB): the agent reads code only (`git ls-files` code extensions), never art/audio.
