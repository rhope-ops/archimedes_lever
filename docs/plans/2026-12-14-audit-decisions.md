# Fleet audit decisions and work list (2026-12-14)

DEC (the Administrator, 2026-12-14 about 10:42 CT, in the Anax Phase 2 coordinator session; scope: the 16 questions of the fleet audit report, kit PR 566, "Questions"): "Accept all RECs (Recommended)": option A on each question; Q10 = A (skip). Lane B items still need the Administrator's yes on the exact head; a ruleset or settings change still needs their exact words for that change; rule text waits for the freeze end (2026-12-24) unless it is a guard fix or tightening.

| # | Item | Decision (A) | Lane / owner |
|---|---|---|---|
| 1 | Runner overlap | Queue self-hosted jobs (shared runner group or label) | Settings: the Administrator; coordinator gives exact steps |
| 2 | Required checks | Require `runner / local-checks` on archon, ion, kanon, schima | Ruleset: show the exact change, get the exact words |
| 3 | Bandit twice | check.sh skips its copy when the workflow sets a flag | Lane B (a new skip) |
| 4 | PowerShell telemetry | `POWERSHELL_TELEMETRY_OPTOUT=1` in kit workflows, check.sh, code_standard.py now | Lane A guard tightening (fresh review confirms) |
| 5 | ion regex abort | Warm the compiled regexes at module load | ion, Lane A |
| 6 | Guard self-protection | Deny kit guard paths in synced repos | Orchestrator, Lane A tightening, fresh review |
| 7 | AG SessionStart | Run the `ag_setup` skills copy and `first_use_check`; keep the check-in output discarded | Kit, Lane A |
| 8 | check.sh output | Print every FAIL line of a failed step | Kit, Lane A |
| 9 | Cache race left | `fetch_file` accepts a file whose SHA-256 matches | anax (engine tool), Lane A; needs an engine tag and relock |
| 10 | Release-merge gap | Skip (no repeat in v2.1.0) | none |
| 11 | kanon round e-mail | kanon Project rule exception after the freeze | kanon, after 2026-12-24 |
| 12 | nomos, poros, chrysos | Sync now (18 tags behind) | Fleet sync |
| 13 | anax lane margin 11 % | Speed up; limit unchanged | anax, Lane A (see item 4 of the speed list: 9 fixed 1 s waits) |
| 14 | kanon main baseline | Weekly scheduled ps51 run | kanon workflow, Lane A guard file |
| 15 | Stale branches | Delete superseded ones; turn the anax branch-cleanup workflow back on | Per repo, after listing them |
| 16 | Test-only PRs | Open kanon T21 and kanon D4 | kanon, Lane A |

Speed fixes ranked (s/week, from the audit): 1 runner queue ~7,100 (guessed); 2 bandit once ~5,200; 3 ion regex warm-up + parallel ~2,860; 4 anax fixed waits up to 1,350; 5 v2.1.0 syncs ~600-1,200 (done 2026-12-14 except ion #315).

Open from the audit: the project log row (the audit session could not reach rhope-ops/logs).
