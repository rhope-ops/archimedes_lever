# Fleet friction audit, 2026-12-06 to 2026-12-10

Scope: the kit coordinator session ("Kit · Coordinator setup lessons", #474), the kit fleet UI session ("Kit · Fleet UI audit", #486), and pull requests in 11 fleet repos created on or after 2026-12-06 00:00 America/Chicago. As of 2026-12-10 06:42 America/Chicago.

## Answer

The work is slow because the kit changes faster than the apps can use it, and most kit changes need the Administrator's merge. In 4 days the kit shipped 18 releases. Each release starts sync, pin and relock PRs in every app. Half of the kit PRs touched a guard file, so they waited for a "yes". Rules about the release flow changed 3 times in the same 4 days, and each change broke work that was already open.

## Numbers

| Measure | Value | Source |
|---|---|---|
| PRs opened, 11 repos | 515 (468 merged, 36 closed unmerged) | `gh api repos/rhope-ops/<repo>/pulls?state=all` |
| Kit PRs | 111 | same |
| Kit PRs marked Lane B (Administrator merge) | 58 (52%) | PR body contains "Lane B" |
| Fleet PRs marked Lane B | 145 | same |
| Kit releases | 18 (v1.2.0 to v1.13.0), about 1 each 5 h; v1.13.1 and v1.14.0 in progress | `gh api repos/rhope-ops/archimedes_lever/releases` |
| App PRs with a kit sync, pin or relock | 133 (22 have no product change) | PR files: `.check.lock`, workflow pins |
| PRs that touch a guard file | 205 | PR files against the AGENTS.md rule 8 list |
| Superseded or redone PRs | 41 | closed unmerged, or "supersedes"/"redo" in the text |
| Kit commits that change a guard file | 72 of 211 | `git log --since=2026-12-06 -- <guard paths>` |
| New Administrator decisions (kit DECISIONS.md) | 14 | rows dated 2026-12-06 to 12-10 |
| Cost of the 2 sessions | about $300 and $320; each turn re-reads about 500k tokens | session result events |
| Median PR open to merge | 0.16 h | PR timestamps |

The median merge time is short. The delay is not in one PR. It is in the number of PRs, and in the waits between them for a release, a sync or a "yes".

## Causes

1. **Release treadmill.** The deliver skill says "at most one kit release a day", and 18 releases shipped in 4 days (8 on 2026-12-08, America/Chicago). Each release pins every app to a new tag. Apps that had open PRs then had to re-pin, merge `main` and relock (anax `1cab2f1` "Relock the 2 workflow overrides to the @v1.13.0 pin"). App work waited on kit work: anax PR #367 stayed red "until the coordinator's kit step lands in anax".
2. **Lane B is too wide.** Lane B covers any workflow file, any script that `check.sh` or a hook runs, and any `.claude/` file, plus "In doubt between two lanes, take lane B". The kit is mostly these files, so 52% of kit PRs waited for the Administrator. Most of them tightened or fixed a check; they did not weaken one.
3. **Rule churn breaks open work.** The 20-hour release cadence was added (#426, #427), made to fail again (#479), and removed (#498) in 4 days. The pin rule changed on 2026-12-10 (#498), and every app failed the pin check until #502. Hard-rule text was cut (#387, #391) and then restored (2026-12-07). Each change was one more approval, and it broke PRs that were already open.
4. **Too many writers at once.** One coordinator ran for 25 h with 6 children and 34 subagents. Kanon's prepared change set "no longer applies cleanly" after kanon #412 merged, and a session reported that its kanon branch was overwritten.
5. **Asks for reversible work.** The fleet session asked twice "Should I start the kanon rework now on a draft branch", although it had its own REC and the work was reversible. AGENTS.md Defaults 1 already says "ask only on hard rules". Agents read Lane B and "your yes" as a reason to ask about everything.

## Fixes in this PR (Lane B: hard rule 8 and AGENTS.md text)

1. Lane B narrows to: hard-rule text; a change that weakens a guard or widens access; a live or irreversible data write; unapproved UI; self-review or an unfixed MAJOR. An edit to a guard file that weakens nothing is Lane A: the agent merges it after the fresh review, and the `Review:` line must say "weakens no guard". "In doubt, take lane B" is removed: in doubt, the reviewer decides.
2. Release train: at most one kit release a week. A second release in the week only when the Administrator asks for it in their own message. Apps sync only at a release; no app session syncs to an unreleased kit.
3. No asks for reversible work: an agent with a REC on reversible work does it and reports it in one line. Lane B asks go in one list at the end of a turn.

## Not in this PR (Administrator steps or later)

- GitHub enforcement: a ruleset with CODEOWNERS on `AGENTS.md`, `.fleet-guard.json` and `.check` only, plus auto-merge for everything else, would put fix 1 into GitHub instead of agent judgment. Private repos need a paid plan for rulesets; this audit did not check the plan.
- One coordinator, short lived: end a coordinator after its batch merges; a 25 h session with 500k tokens of context costs about $1 to $1.7 a turn.
