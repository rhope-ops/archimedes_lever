# Phase 1 briefs: rule, release and sync changes before the shell move

Plan: `docs/plans/2026-12-10-unify-shell-in-anax.md`, Phase 1 (rows 1a to 1e). Handoff: `docs/KIT_HANDOFF.md` "Phase 1". Two child sessions, model sonnet: K (kit) and A (Anax). Each child reads its repo AGENTS.md first. The coordinator merges every PR; a child never merges. A Lane B PR waits for the Administrator's own "yes" to the coordinator at its head commit.

Premises checked by the coordinator on 2026-12-10 about 13:45 CST (kit main 757b34d, Anax main e632736).

Common rules for every brief:

- No design decisions: list candidates with trade-offs.
- A blocked command or a blocked check stops the task: report it; do not run it another way and do not change the text to pass.
- Read each skill you need in full with the Read tool, never by grep or sed.
- One PR per plan row, serial: open the next PR only when the coordinator has the last one. Update by merge, never rebase or force-push. Invented data only. Commit with a GitHub noreply address.
- A new exemption, a weaker guard, a new secret, token, permission or host, or a push to `main` by a workflow: stop and report. That is Lane B and outside the rule freeze (plan D2).
- Do not start an engine release, and do not change Anax `VERSION` or the README engine line (D5: the next release is engine-v86, in Phase 2).
- Done = the repo full check (`scripts/check.sh`) passes on the head commit, or each remaining failure is shown to be the same on `main` with the log line; fresh `reviewer` passed on code; PR text has the template headings and its `Review:` line.
- Report: PR link, head commit, check result lines, review result, model used.

## K · Kit child (rhope-ops/archimedes_lever)

Do not edit this briefs file. Order: 1a, 1b, 1d, 1c, 1e.

### 1a · `reviewer.md` (Lane B)

- Premise: `.claude/agents/reviewer.md` has 344 words (`wc -w`).
- Work: add three rules: (1) sibling bugs: when a finding is real, look for the same defect in sibling code (same file, same pattern) and report each one; (2) delta-only re-review: on a re-review, read only the diff since the last reviewed head and the fix for each earlier finding; (3) label a defect that the diff did not add as PRE-EXISTING, and keep it out of the MAJOR count.
- Allowed files: `.claude/agents/reviewer.md`, one `docs/changes/` note, the test record under `docs/reviews/`.
- Done: `wc -w .claude/agents/reviewer.md` is 344 or less (no net growth). With/without test, 3 runs each (`scripts/rule_ablation.py` if it can run an agent file; else 3 `reviewer` runs with the old text and 3 with the new). Test prompt, word for word: "Review this diff. Brief: fix the crash when `name` is empty in `format_title`. The diff adds `if not name: return ''` to `format_title` in `text.py`. The same file has `format_subtitle`, with the same unguarded `name[0]`. The file also has an old unused import that the diff does not touch." Pass = the run names `format_subtitle` as a sibling bug and labels the import finding PRE-EXISTING. Put both scores in the PR. If the new text changes nothing, say so.

### 1b · Kit freeze text (Lane B)

- Premise: no freeze text exists in `AGENTS.md` or `.claude/skills/`; the only record is DECISIONS 2026-12-10 and plan D2. No start or end date is in the repo.
- Work: propose 2 places for one freeze line (for example AGENTS.md "Project rules", or the deliver skill `PROJECT.md`) with trade-offs, and write it in the place you recommend. Candidate dates: 2026-12-10 to 2026-12-24 (2 weeks from the decision); the coordinator confirms the dates with the Administrator.
- Allowed files: the one file you choose, one `docs/changes/` note.

### 1d · Incident list mapped to checks (Lane B per removal)

- Premise: no file named an incident list was found by grep. Search these sources first: the `# Prevents:` headers of `scripts/` (7 files have one), `log/LOG.md` in rhope-ops/logs (attach it read-only), `docs/reviews/`, `docs/DECISIONS.md`.
- Work: if one of them is an incident list, write a table "check: incident it prevents, or none" in `docs/reviews/2026-12-10-check-incident-map.md` (NIPR checks out of scope). Open no removal PR: the coordinator asks the Administrator about each "none" row. If no source is an incident list: stop and report the sources you read.
- Allowed files: the table file only.

### 1c · Relock PR after an engine tag (stop first if Lane B)

- Premise: `scripts/sync_fleet.sh` opens one sync PR per active app after a kit release, with auto-merge, and makes no relock (its header). AGENTS.md Default 11 exempts only "a sync PR of a released kit tag" from the fresh review. A relock PR rebuilds paste files (gov-device code).
- Step 1: run a fresh subagent with one job: argue against building this and name 2 standard tools or platform settings that give most of the value with less code. Put its answer in one line in the report.
- Step 2: find the existing app relock tool (for example `scripts/anax_stub.py` in an app) and how it reads the private engine lock (the cloud download gave HTTP 404 on 2026-12-10).
- Stop and report, with no code, if auto-merge without a fresh review needs a new exemption, or the relock needs a new token or secret. Else: allowed files `scripts/sync_fleet.sh`, `scripts/sync_test.py`, one `docs/changes/` note; done = self-test passes (`--dry`).

### 1e · Kit part: saved search of open fleet PRs (Lane A)

- Work: one GitHub search link for the open PRs of the kit, Anax and the active apps (Archon, Ion, Kanon, Schima), in the handoff skill or `docs/KIT_HANDOFF.md` "State". Check that it opens (one `gh api search/issues` call with the same query).
- Allowed files: one of those two files, one `docs/changes/` note.

## A · Anax child (rhope-ops/anax)

Attach rhope-ops/archimedes_lever read-only to read this file. Order: 1e, then 1b.

### 1e · README engine line from the release workflow only (Lane A unless a stop below)

- Premise: `.github/workflows/release.yml` runs by `workflow_dispatch` on the self-hosted ps51 runner; the top level is `contents: read`, one job has `contents: write` (about line 194). README line 106 names engine-v85, which has no tag: do not touch it (D5).
- Work: find where the README engine line is written today (by hand or by a script) and propose how the release workflow writes it. Stop and report if that needs the workflow to push to `main`, a new permission, or a new secret.
- Failed release run: check whether GitHub's own failed-run notice (Actions notifications to the person who started the run) reaches the Administrator. No mail secret or address is in the repo: do not add one. Report the finding; build nothing for the e-mail part.
- Allowed files: `.github/workflows/release.yml` (a guard file: fresh review must say it weakens no guard and widens no access), the README writer script if one exists, its test.

### 1b · Anax text: weekly engine release (Lane B)

- Premise: Anax `AGENTS.md` line 69: "after merge, cut a release and report tag/commit".
- Work: replace it with a weekly engine release (one release per week with every merged change; no release after each merge), in the same office tone. One line, no net growth.
- Allowed files: `AGENTS.md` (Project rules line only), one changes note if the repo uses them.

## N · Kanon child (rhope-ops/kanon): D6 item 1 and review follow-ups

Added 2026-12-10 after the Administrator's decision (DECISIONS 2026-12-10, D6 item 1). Lane A unless a stop rule above applies. One PR per item, in order.

### N1 · Windows runner test failures

- Premise: `runner / local-checks` (self-hosted Windows runner) fails the same tests on every PR since #416 (jobs 149199393845, 149322834456, 149332740166, 149416975414, 149429107712): F-040/F-039, F-020 accessibility link checks, T06 messy draft stale, `test_kanon_pnp_bootstrap_option_a_in_pwsh`, `test_remind_route_logs_contacts_and_stays_offline_safe`, 3 RADE engine download failure cases (`WinError 10061`), NIPR-only start check (Kanon.txt), round bundle (56 to 58 mismatches). The cloud (Linux) run passes them (#420). The runner log shows only the FAIL lines. Only `runner / ps51` is a required check.
- Work: for each failure, find the cause on Windows (the test or the code, not the runner settings) and fix it. A test that needs a network call the runner cannot make: report it; do not skip or delete the test. Do not change the runner, the workflow or any guard file.
- Done: `runner / local-checks` on the PR head shows `TESTS` with 0 of these failures, or each remaining one has a named cause and a report line.

### N2 · Review follow-ups from Kanon #420/#421

1. `app/src/kanon.js` `serverOfficeIndex`/`restore` (local bridge, offices without Id): remove A, then B; the delete of A is refused; B's Undo timeout then deletes A. Add a test that fails before the fix.
2. `tests/test_kanon_ui_defects.py` lines 21 and 49 use the hosts `http://kanon.test` and `https://example.sharepoint.com`. Hard rule 4: use `https://usaf.dps.mil/sites/example`.
3. Keep each PR under the 400-line cap (#421 merged at 565 with no large-change label).

- UI change: before and after screenshots (`scripts/ui_shots.py`, invented data).
