# Plan: six kit skills become account skills (account is the source)

The Administrator's answers, 2026-12-10 about 16:00 CST (question dialog to the Phase 1 coordinator): "Narrow=1-2 children, wide=many"; skills to move "delegate + handoff, data-change, personal-data, verify, audit"; fleet rules in the kit `SKILL.md` (a "Fleet rules" section; changed 2026-12-10 about 16:17 CST, question dialog, "Fleet section in kit SKILL.md (Recommended)", because `scripts/sync_baseline.py` ships only `SKILL.md` to the app repos); "Yes, exception now" to the rule freeze. Goal: these skills work in any project; the account copy is the only source; repo copies are downstream.

## Facts checked (kit main 113be53)

- Repo-only skills now: app-ui, audit, data-change, delegate, deliver, handoff, kit-update, personal-data, project-log, round, verify. Fleet-only (stay repo-only): app-ui, deliver (the account has `ship`), kit-update, project-log, round.
- Staging for account skills already exists: `docs/account-skills/<name>/SKILL.md` (9 skills). The Administrator uploads each one at claude.ai (Settings, Capabilities, Skills).
- AGENTS.md "Order of authority" loads `.claude/skills/<name>/PROJECT.md` before `SKILL.md`.

## Brief K2 · Kit child (rhope-ops/archimedes_lever), model sonnet

Read AGENTS.md and the account skills `skill-creator` and `skill-quality` in full first. One PR per skill, in this order: delegate, handoff, data-change, personal-data, verify, audit. Each PR is Lane B (`.claude/` guard files): the coordinator asks the Administrator for a yes at the head commit.

For each skill:

1. `docs/account-skills/<name>/SKILL.md`: the general version. No fleet words (no "the Administrator": say "the user"; no Lane A/B, kit paths, gov-device, NIPR, DoD365 or repo names). Same rules otherwise. Word count no higher than the kit copy today.
2. `.claude/skills/<name>/SKILL.md`: the account text word for word, plus one `## Fleet rules` section at the end that holds the fleet-specific rules taken out in step 1, word for word where possible. No kit `PROJECT.md` for these skills; no sync change.
3. Proof of step 2: the account file equals the top of the kit file (the diff shows only the added Fleet rules section).
4. Proof: list each rule of the old kit `SKILL.md` and where it now lives (account `SKILL.md` or the kit Fleet rules section); none lost. A fresh `reviewer` checks the list.

Delegate only, extra:

- At the start, the skill asks the user one question (a question dialog where the host has one): "Few child sessions (narrow: 1 or 2, one after another) or many (wide: one per repo or plan row, in parallel, up to 5)?" Narrow keeps the hourly wake task and no 15-minute check; wide keeps both. The cap of 5 is a default that the user can change in the answer.
- With/without test, 3 runs each, for the start question (does the coordinator ask before it starts children). Put the scores in the PR.

Before the first PR: run a fresh subagent with one job: argue against this move and name 2 standard tools or settings that give most of the value with less text. Report its answer in one line.

Done: each PR has the rule-location list, the fresh review, `scripts/check.sh` PASS, and a one-step upload note for the Administrator. Stop and report if a skill cannot lose its fleet words without changing a rule.
