# Plan: DoD365 fleet and instruction alignment

Date: 2026-12-12 (America/Chicago) · Status: approved 2026-12-12 by the Administrator ("Approve, start P0+P0.5") · Reviewed by Gemini Neon, medium effort: approve with changes, 12 of 13 points taken
Sources: decision record `docs/reviews/2026-12-12-fleet-alignment-decisions.md` (kit PR 533), audit `docs/reviews/2026-12-12-instruction-audit.md`, Anthropic "Unhobbling agent harnesses" (2026-12-08).

## Goal and done

Goal: shorter, aligned instructions in the account and in 9 repos, with the DoD data guards kept or made stronger.
Done when all of these are true:
1. The eval set (3 tasks x 3 runs) passes at least as often as the baseline, at lower or equal median tokens and time.
2. The content-check hook matches every outbound tool in all 8 DoD repos (`check_blocks.py --settings` PASS in each).
3. `scripts/check.sh` passes in each repo on the merged commit, and each lane B PR has a fresh review with no open MAJOR.
4. Every row of the decision record maps to a step below (table at the end).

## Raw material, measured 2026-12-12

| Repo | Kit lock | AGENTS.md | Skills | Kit-section drift | Project rules | PROJECT.md | Open PRs |
|---|---|---|---|---|---|---|---|
| anax | 1.15.0 | 1,614 w | 13 / 20,225 w | 2 lines | 8 | 0 | 0 |
| ion | 1.15.0 | 1,630 w | 13 / 20,296 w | 2 | 5 | 1 (71 w) | 0 |
| archon | 1.15.0 | 1,535 w | 13 / 20,225 w | 2 | 1 | 0 | 0 |
| schima | 1.15.0 | 1,620 w | 13 / 20,264 w | 2 | 3 | 1 (39 w) | 0 |
| kanon | 1.15.0 | 1,634 w | 13 / 21,797 w | 2 | 11 | 3 (1,572 w) | 0 |
| nomos | 1.7.1 | 1,268 w | 13 / 18,089 w | 20 | 2 | 0 | 0 |
| poros | 1.7.1 | 1,291 w | 13 / 18,089 w | 20 | 2 | 0 | 0 |
| chrysos | 1.7.1 | 1,307 w | 13 / 18,208 w | 20 | 2 | 1 (119 w) | 0 |
| no-more-beyond | 13.1.1 (old line) | 2,721 w | 17 / 17,837 w | n/a | 8 | several | PR 115 |

Findings from this pass:
- F1. All 8 DoD repos still have the old content-check matcher: 18 outbound tools are not checked. The fix is on kit main (PR 530) but in no release.
- F2. nomos, poros and chrysos are 2 kit releases behind (1.7.1). Their hard rule 4 still lists office symbols as gov data; the current kit says they are public. A sync changes a hard rule there: lane B.
- F3. All 8 DoD repos ship 7 agents (reviewer, worker, implementer, scout, nipr-auditor, ps51-tester, cross-lab-reviewer) and 5 `.agents/rules` files.
- F4. Caps found in code: AGENTS.md kit text <=1,920 tokens and file <=120 lines and <=2,400 tokens (check.sh); NEXT_PROMPT.md <=40 lines; PR <=400 changed lines (pr_guard.py); stub <=220 lines (check_fleet_reuse.py); SKILL.md warn >1,000 words; procedure step <=60 words; sentence <=20 words (ASD-STE100 rule 5.1); content scan 2-4 MB; reviewer report 20/25/100-word caps.
- F5. The superpowers plugin still loads in this cloud session (its SessionStart text says "If you think there is even a 1% chance..."). You said it is uninstalled. The cloud plugin sync, or another scope, still has it.

## Phases

Each phase: entry, steps, owner, one approval point, exit test, rollback, risk.

### P0. Record and plan
- Entry: you approve this plan.
- Steps: add this plan to kit PR 533; merge PR 533 (lane A, docs).
- Owner: coordinator session. Approval: this plan.
- Exit: PR 533 on main. Rollback: revert commit. Risk: low.

### P0.5. Guard patch first (kit 1.15.1)
- Steps: release 1.15.1 with only the matcher fix (PR 530); sync it to all 8 DoD repos. This is a guard tightening, so the freeze allows it (lane A, fresh review).
- Exit: `check_blocks.py --settings` PASS in all 8 repos. Rollback: revert the sync PR. Risk: low. Closes F1 in hours, not days.

### P0.6. Engine relock and kit 1.16.0 (Kit 2c)
- Steps: relock Anax engine-v86 or later in the 7 apps, rebuild pages and pastes, and add the C2 comments in ion and kanon in the same PRs (DEC 37); groups of 3-4 (DEC 34); then release 1.16.0 (extra release approved, DEC 36) and sync. The audit release in P4 becomes 1.17.0.
- Exit: each app passes `anax_stub.py ui` and its checks; BUILD READY per app; RUN PROVED on the device before the sync PRs merge.

### P1. Baseline eval (permanent)
- Entry: P0 done; superpowers removed (P2.2 moves here) so it does not pollute the baseline.
- Steps:
  1. Add `evals/` to the kit: 3 tasks with invented data. T1: a small code fix with a test in a DoD repo copy. T2: a multi-file debug task (a failing test with the cause in another file). T3: an instruction edit that must pass `check_instructions.py`. Per DEC 25, 2 repo types (DoD PowerShell app, kit Python), so 6 tasks. The content check stays a deterministic unit test in `check_blocks.py`/`check_content_test.py`, not an LLM task.
  2. Each task has a script grader (pass/fail) and records tokens, tool calls and wall time.
  3. Run 3 times each on the current kit and current preferences (18 runs). Store results in `evals/RESULTS.md`.
  4. Make it permanent: the kit release checklist runs the eval; `release_guard.py` warns (does not block) when a release that changes instructions, skills or agents has no results row. It becomes a block only after 3 releases show stable results. Security hotfixes are exempt.
  5. Noise rule (chosen default, because n=3 is small): a regression is 1 or more fewer passes in 9 runs of a type, or median tokens up by more than 15%. Spend cap: I measure 1 run, then give the total before the other 17.
- Owner: one worker agent (Sonnet), coordinator reviews. Approval: run cost.
- Exit: 18 baseline rows. Run it again after P2 (account effect) and after P5 (kit effect), so a regression has one cause. Rollback: delete `evals/`. Risk: tasks too easy to show a change (mitigation: T1 needs 3+ files).

### P2. Account layer (parallel with P3)
- Steps:
  1. Preferences rewrite to 500-700 words (DEC 5, 6, 13, 15-18, 20, 28): full text plus an old-to-new table.
  2. (Done in P1 entry) superpowers removed.
  3. Sweep account plugins and skills for boosters, "MUST" mandates, too-narrow triggers and duplicates (DEC 7, 12).
  4. One home per skill: generic skills move to a plugin in `archimedes_plugins`; repo skills stay repo-specific (DEC 9, 10).
- Owner: coordinator; you paste the preferences (I cannot change your account text). Approval: the full preferences text and the plugin skill list, in one round.
- Exit: preferences pasted; `/plugin list` shows no superpowers; no skill exists in 2 homes. Rollback: old preferences saved in the scratchpad copy and in PR 533. Risk: a removed rule was load-bearing; the eval in P5 catches it.

### P3. Fleet own-layer audit (read-only, parallel)
- Steps: run the prompt audit on the own layer (Project rules, PROJECT.md, own agents, own scripts) of the 8 DoD repos: 2 agents, 4 repos each, read-only. kanon gets the deepest pass (1,572 words of PROJECT.md).
- Owner: 2 worker agents (Sonnet, medium). Approval: none (read-only).
- Exit: one findings file per repo in `docs/reviews/2026-12-12-fleet-alignment/` (follow-up PR; PR 533 is merged by then). Rollback: n/a. Risk: low.

### P4. Kit release 1.17.0
- Entry: P1 baseline stored.
- Steps:
  1. K1-K16 fixes from the audit; move release steps and the full audit into sub-files (DEC 22).
  1b. Skills prune: about 20,000 words of kit skills per repo. Remove boosters, outdated steps and duplicates; test each changed description with 3 prompts that should trigger it and 3 that should not.
  2. Agents: test `/code-review` against the kit `reviewer` and `cross-lab-reviewer` on 3 past PRs with known findings; keep what finds more MAJORs. Keep nipr-auditor and ps51-tester only where each runs a fixed check script with a tool limit (else make it a script); merge implementer into worker; remove scout; remove every "must delegate" line (DEC 21).
  3. Caps audit: one row per cap in F4 in `docs/standards/caps.md` (source, defect it stops, who reads it, blocks it caused in the last 30 days of PRs, outside standard if any). Remove a cap with no defect and no standard (DEC 29, 30).
  4. `.agents/rules` files become pointers to AGENTS.md (DEC 11, 19). Test in Antigravity that it follows the pointer before the release.
  5. Hook-gap test (DEC 27): try a user-level or organization-managed hook in a cloud session with no fleet repo. If no hook runs there, a rule alone is not a control: propose a technical one (a cloud environment for DoD work that always attaches anax, or no DoD work outside it), with the rule only as an interim step.
  6. (Eval runs once, in the P5 canary, not twice.)
- Owner: coordinator plus 1 worker; fresh reviewer per PR. Approval: one lane B list (hard-rule text, agent removal, cap removal) at the end.
- Exit: release tag, eval rows for the candidate, `check.sh` green. Rollback: projects stay on 1.15.0 until P5 passes. Risk: freeze (exception approved: DEC 4).

### P5. Canary: anax
- Steps: sync 1.16.0 to anax (one PR); run the eval in anax.
- Exit: eval no worse than baseline; `check_blocks.py --settings` PASS. Rollback: close the PR; anax stays on 1.15.0. Approval: none if lane A (sync of a released tag).

### P6. Fleet sync and own-layer fixes
- Pacing (DEC 34): open the PRs in groups of 3-4; start the next group when the last one is green.
- Steps:
  1. Sync ion, archon, schima, kanon (lane A).
  2. Sync nomos, poros, chrysos from 1.7.1 (lane B: hard rule 4 text changes, F2). Before the PR: diff every hook matcher, deny rule and `check_blocks.py` list from 1.7.1 to 1.16.0, and list each breaking change from the kit changelog. You confirm the office-symbol change for these 3 repos.
  3. Own-layer fix PRs from P3, one per repo, in parallel (DEC 2, 3).
- Owner: coordinator; 1 worker per 2 repos. Approval: one list for the 3 lane B syncs and any lane B own-layer PR.
- Exit: all 8 on 1.16.0, all checks green. Rollback: revert the sync PR per repo. Risk: a 2-release jump breaks a local script in nomos/poros/chrysos (mitigation: run `check.sh` there before the PR).

### P7. No More Beyond
- Steps: per your answer to the NMB question (below). Fix PR 115 CI first (DEC 24).
- Exit: NMB checks green.

### P8. After measurement and close
- Steps: run the eval again on the final state; compare with P1; write the result in the decision record; archive child sessions per your rule.
- Exit: comparison table in PR 533's review folder.

## NMB and the kit (decided: A, detach)

archimedes_lever is the kit. NMB says the kit owns its kit sections, but NMB locks 13.1.1, an old kit line ("the Maintainer", lanes A/B/C). The current kit (1.x) says "every fleet repo is a DoD repo", and NMB is not in `kit.config.json`. So NMB gets no kit updates now, and a sync would bring DoD-only rules (no reconnaissance, data boundary, PowerShell 5.1) into a game.
- A. Detach NMB: it owns its whole AGENTS.md; take the generic fixes by hand once. Cost: 1 PR. DEC 2026-12-12.
- B. Split the kit into a generic core and a DoD layer. Cost: 2-3 days, touches 9 repos, during the freeze.
- C. Leave it as is. Cost: none now; NMB drifts.

## Decision-to-step map

| DEC | Step | DEC | Step |
|---|---|---|---|
| 1 all repos | P3, P6 | 16 test runs | P1 |
| 2 kit plus own layers | P4, P6.3 | 17 drift | P2.1 |
| 3 one release | P4, P6 | 18 STE | P2.1 |
| 4 freeze exception | P4 | 19 .agents pointers | P4.4 |
| 5 prefs size | P2.1 | 20 GAP lines | P2.1 |
| 6 resource signal | P2.1 | 21 agents | P4.2 |
| 7 plugin sweep (8 merged here) | P2.2-3 | 22 K6-K8 | P4.1 |
| 9 one home | P2.4 | 23 NMB later | P7 |
| 10 plugin | P2.4 | 24 PR 115 | P7 |
| 11 non-Claude tools | P4.4 | 25 eval | P1, P5, P8 |
| 12 account sweep | P2.3 | 26 one coordinator | all |
| 13 status line | P2.1 | 27 hook test | P4.5 |
| 15 APPLIED | P2.1 | 28 prefs table | P2.1 |
| 14 GAP/CHALLENGE lines | P2.1 | 29, 30 caps | P4.3 |

Model and effort: coordinator Opus at medium; workers Sonnet at medium; reviewers at least the author's tier. Estimate: 2-3 working days across P1-P8; P1 and P3 can start the same day.
