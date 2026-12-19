# Rule and guard audit (2026-12-19)

Read-only audit. No rule, guard or hook changes in this PR. Request: the Administrator, "Yes, after the tag (Recommended)", question dialog in the coordinator session, 2026-12-18 ~21:00 CT.

As of: kit `origin/main` e3bd7ca3 (2026-12-18), audit run 2026-12-18 21:30 CT onward. App clones (depth 1): anax 2e7ae62, archon 8e81dee, schima 4ba7380.

**Gap.** Ion and Kanon project rules are not in this audit: `add_repo` (read) for `rhope-ops/ion` and `rhope-ops/kanon` was refused in this session. Nomos, Poros and Chrysos are out of scope by the request.

## Part 1. Rules

Method: for each rule, search `docs/DECISIONS.md` (current file and `git log -G` on it) for the row that approves it; for rules with no row, `git log -S '<phrase>' origin/main -- AGENTS.md` names the commit that added the text. "none" = no DECISIONS row quotes the Administrator for that text. A row with an approval but no quote is "row, no quote".

`scripts/check.sh --fast` ("decisions approval quote", soft) also flags 2 rows with no quote: line 15 (2026-12-18, the 2 check fixes) and line 42 (2026-12-09, Power Automate URL; its source is a private file in `rhope-ops/logs`), measured on e3bd7ca3.

### Kit AGENTS.md

| Rule | Approval row (quote, date) or none | Bans by omission (allow-list): what it blocks | REC |
|---|---|---|---|
| HR1 Git history | 2026-12-05: "APPROVED T1-T7 by the Administrator, 2026-12-05 12:59 CT" | Merge "only PRs opened for this work unless named": a session cannot merge a green PR of another finished session | keep |
| HR2 No reconnaissance | 2026-12-07 (2 rows): "restore any doubt: ask ... a GAL query is acceptable and different from a probe scanner" (15:34-15:38 CT); "APPROVED item 1, plus a Teams prefix", "APPROVED item 6 as: ..." (16:40, 16:50 CT) | Yes: "Reach only fixed hosts named in code, user-selected ..."; gov code reaches no host outside DoD365. Blocks any new host (for example a new Microsoft endpoint) until a rule edit. Intended. | keep; if the cap stays, move its sub-lists to `docs/rules/` (~520 of ~2,565 kit tokens, 20%) |
| HR3 Secrets and personal data | 2026-12-07 ("restore" "tokens in URLs"); 2026-12-09 Power Automate URL exception: row, no quote (decision 12 in a private file) | No | keep |
| HR4 Data boundary | 2026-12-07 host rule set (quotes as HR2). Office symbols are public and self-sent e-mails may be read: none (commit 26b403eb, 2026-12-09, body: "approved the exact text on 2026-12-09 (question dialog)", no quote) | Yes: data stays "in DoD365 and GenAI.mil"; examples use one invented host, "no other invented host" (blocks `example.com` and similar in examples) | keep; add a quoted row for the 2026-12-09 text |
| HR5 NIPR code safety | 2026-12-05 (zero-AMSI `nipr_guard.py`, runspace one-door helper) | Yes: "Only the Anax engine runspace helper starts a runspace" | keep |
| HR6 Gov platform | 2026-12-19 Python: "Yes, add Python to rule 6 (Recommended)" (~19:10 CT, 2026-12-18); 2026-12-08 nupkg: "please ensure all apps now use this method. remove the online install function." (17:22 CT); 2026-12-07 update file: "maybe just direct them to copy the new version and paste it" | Yes: only PnP.PowerShell 1.12.0, project modules, .NET/WinRT, 4 named COM objects, Python per `docs/rules/python.md`. Blocks other modules (Graph SDK, ImportExcel), Excel/PowerPoint COM, PowerShell 7, any run-time download. Anax needed a dated project-rule exception for one test (anax "Update download test"). | keep |
| HR7 Untrusted input | 2026-12-05 (the "9 hard rules" of the fleet standard); text first added 2026-11-13 (6e24d0e9) | No | keep |
| HR8 Guards stay intact | 2026-12-07 "and the scripts they run" ("restore"); 2026-12-08 A7 `docs/rules/`: "ok. I approve" (18:42 CT). "A fix that lets a check pass more inputs ... is a weaker guard": none | Yes: guard files change only on request or to fix/tighten. Any false-block fix that narrows a pattern is lane B (see Part 2 cost) | reword (cut 2) |
| HR9 True reports and approval | 2026-12-05 | No | keep |
| Hard-rules preamble: repo exceptions | none (3360c39, 2026-12-14) | Yes: an exception exists only as text approved word for word | keep; add a row |
| D1 Act | 2026-12-05 (2026-12-05 standard text `docs/plans/2026-12-05-fleet-standard-text.md` line 28: "Make reversible choices yourself and report each in one line"); the 2026-12-10 addition "Never ask before reversible work you hold a REC for": none (284cbbb9, friction audit) | No | keep |
| D2 Fleet-first reuse | 2026-12-07: "Approve all, merge same day" (13:53 CT) | No | keep |
| D3 Two lanes | 2026-12-07 (same-day merge, quote as D2); "(26-12-09)" yes per head commit: none in this file (private 2026-12-09 decisions file) | Yes: lane A is a closed list; all else is lane B | keep |
| D4 Text people read | 2026-12-05 (`instructions-tone: office`) | No | keep |
| D5 Versions | 2026-12-05 (2026-12-05 standard text `docs/plans/2026-12-05-fleet-standard-text.md` line 32) | No | keep |
| D6 Round cleanup | 2026-12-04: "get everything done per your recommendations" (14:41 CT) | No | keep |
| D7 Save in repo / plan first | 2026-12-16: "Approve; also kit" | No | keep |
| D8 Claim first / one writer | "Claim first": 2026-12-05 (2026-12-05 standard text `docs/plans/2026-12-05-fleet-standard-text.md` line 35). "One writer per repo": none (31858c0e, 2026-12-07). 2026-12-16 (1): "Pre-push same-file block warns" made the hook a warning; the rule text still says one writer | Yes: one writer per repo can make a session refuse a second session on one repo | reword (cut 4) |
| D9 Role titles | 2026-12-06: "stop calling me the Administrator externally" | No | keep |
| D10 App UI & Teams cards | 2026-12-09: "1. rec" (02:54 CT); 2026-12-16 Phase 3: "proceed with option 3, then the rest of the work." "One primary button": anax row 2026-12-17 "I approve the v89 rows" (18:42 CT) | Yes: "A screen has one primary button" | keep |
| D11 Fresh review | 2026-12-16 (4): "Docs-only PR, no reviewer step"; 2026-12-10 reviewer.md (#511): "go with your recommendations on the other questions" (14:03 CST). The 2-step "`/code-review` then `reviewer`": no quoted row; it comes from the test the 2026-12-12 grill-me (row 21) asked for, `docs/reviews/2026-12-12-agents-test.md:36-38` (`/code-review` found 10 MAJOR against 1, and 8 of 11 known findings against 4; n=1), commit 5a2a4aba | No | keep (the test supports it) |
| D12 Kit files | none: the 2026-12-05 standard moved "Kit files" out of the Defaults (`docs/plans/2026-12-05-fleet-standard-text.md` line 100); the current text came back on 2026-12-09 (dd8ea2f3, "decision 15", private file) | No | keep |
| D13 Ordered builds | 2026-12-18: "Approve, test then add (Recommended)" | No | keep |
| PR Fleet choices | 2026-11-19: row, no quote | No | keep |
| PR Central log | 2026-11-30: row, no quote | No | keep |
| PR Rule freeze | 2026-12-10: "go with your recommendations on the other questions" (14:03 CST) | Yes: "only ... are allowed; nothing else". `grep -niE 'freeze exception\|exception to the (rule )?freeze\|during the freeze\|exception to the 26-12-10' docs/DECISIONS.md` gives 11 rows; by hand, 3 of them (lines 26, 28, 29) approve items the rule now lists as allowed, so 8 are exceptions (lines 15, 18, 20-25), plus 1 in `docs/reviews/2026-12-12-fleet-alignment-decisions.md` row 4: 9 exceptions in 9 days (2026-12-10 to 2026-12-18) | cut (cut 3) |
| PR Local checks | none (0959630f, 2026-12-10, body: "approved this text on 2026-12-10", no quote) | No | keep; add a row |

### App project rules

| Repo · rule | Approval row (quote, date) or none | Bans by omission | REC |
|---|---|---|---|
| anax · Central log (26-11-30) | none in the current file (oldest row 2026-12-01; depth-1 clone, older history not read) | No | keep |
| anax · Engine source (26-11-14; 26-11-17) | none in the current file | Yes: the engine comes only from the files in `docs/engine.md` | keep |
| anax · App repos (26-11-15): one engine release a week | none in the current file; conflicts with anax 2026-12-17 row: "v89 releases when all known fixes are merged, not on a weekly date" ("I approve the v89 rows", 18:42 CT) | No | reword: match the 2026-12-17 row |
| anax · Data files, PS proof, personal-data guard | none in the current file | No | keep |
| anax · Code standard (26-11-17) | none in the current file | No | keep |
| anax · Window (26-11-14) | none in the current file | No | keep |
| anax · Update download test (26-12-17) | 2026-12-17: "Approve text (Recommended)" (~12:02 CT); 2026-12-18 end date: "Yes, drop the v89 end (Recommended)" | Yes, by design: only round A2, one person, one site | keep (ends 2027-01-15 or at A2 results) |
| archon · Privacy gate | 2026-12-12: "fix Archon privacy gate." | Yes, by design: no real personal data until every gate item is signed | keep |
| archon · Central log | 2026-11-30 "Setup" row (question dialogs), no quote | No | keep |
| schima · Fleet choices (26-11-19) | none in schima (kit row 2026-11-19, no quote) | No | keep |
| schima · Central log | 2026-11-30: "overhaul plan step 5" | No | keep |
| ion, kanon | not reached (no repo access) | - | - |

## Part 2. Guards

Window: 2026-12-05 to 2026-12-19 (America/Chicago). Repos: kit, anax, archon, schima (ion and kanon not reached).

Method (full evidence file kept local, not committed, because the raw logs hold PR text):
- `gh api repos/rhope-ops/<repo>/actions/runs?created=<day>` for each UTC day: 5,357 runs (kit 2,058, anax 1,721, archon 1,024, schima 554); 1,514 failed, and only 271 of those had a failed step. The rest did not start (0 steps, no runner) and are left out (AGENTS.md Project rule "Local checks").
- Failed steps from `runs/<id>/jobs`; check names from `actions/jobs/<id>/logs`, counting only column-0 `FAIL  <check>` lines. An indented `FAIL` under a soft `WARN` line (since 72d131fd, 2026-12-08) is not a block.
- Reruns: `run_attempt > 1` on 45 runs. PR text and comments: `pulls?state=all` (659 PRs) and `issues/<n>/comments`.
- Kit commits: `git log origin/main --since=2026-12-05 -- <guard file>`; app commits: `gh api repos/rhope-ops/<app>/commits?since=...`.
- A local hook block (pre-push, content hook on a tool call) leaves no trace in GitHub. Local counts are "no evidence", not 0.
- Minutes are the wall time of the failed job: an upper bound of guard cost.
- Confidence: high = a run or commit link shows it; medium = one text source; low = inferred.

| Guard | Real catches | False blocks | Cost (fix commits, reruns, PRs) | REC |
|---|---|---|---|---|
| Git hooks (pre-commit, pre-push) | no evidence (local) | 1 (high): the whole fast lane on each branch push was slow (ion pre-push self-test 151.9 s, `docs/plans/2026-12-14-fleet-audit.md:33`); fixed by 379b4fa (guards only, DECISIONS 2026-12-16 item 2) | 9 pre-push commits (6 own rework); hook self-test FAIL on Windows path forms: anax 2, schima 2 jobs (2026-12-08), fix 52342b7 | keep |
| writer_check.sh | no evidence: no PR text names a caught overlap (11 PRs name the check); a local block leaves no record | 2 (high): archon #130 (circular pre-push lock stopped a 7-line test move), anax #412 (had to stack on #407). Ion #400 (medium, coordinator session evidence): on 2026-12-18 the ion pre-push hook refused `claude/ion-python-worker` 2 times because open PR #400 changed the same files; the coordinator closed #400, reopened it, and closed it again (~23:05Z to ~01:16Z UTC). Ion had not synced the 2026-12-17 warn change yet | 4 fix commits (014dceb, 0fa8280, e1f3cc1, c1bc8c5); 0 CI reruns; blocking 558e63f (12-10) to 38a0612 (12-17, #589), warn since | keep as warn; reword the rule text (cut 4) |
| Content check | 1 (high): kit #426, a person's name in a workflow comment, run [47954319468](https://github.com/rhope-ops/archimedes_lever/actions/runs/47954319468); redone as #427. 1 miss, fixed: anax #314 passed with no denylist; kit df69def now fails with no denylist | 3 (high): schima #123 closed over PNG files (run 48417055907); anax #482, 5 red runs because CI reads `.check` from main before the approved `docs/pr-shots/*.png` skip (run 50205173923), merged red as lane B; archon #143, invented phone values in tests (runs 50288837475, 50315657617). plus 2 (medium, coordinator session evidence): the tool-call hook blocked 2 `send_message` calls on 2026-12-19 (~02:03Z, ~02:43Z) on ordinary English words that match a denylist name; reworded, ~2 min each | 15 failed jobs in 11 runs; 2 reruns (schima); app fix commits 4; anax 9a95c12, 85ea17d, 8d3326c (hook blocks on outgoing tools) | keep; let an exact invented-value allow line or an image-path skip be lane A (cut 2) |
| nipr_guard.py | 2 (medium): anax 69952e6 (run-time GitHub reads removed from gov code), anax eb10965 (AdminBridge compliance) | 1 (medium): 450030f, blanket `FromBase64String` ban dropped after a false hit | 0 CI fails (no `NIPR-` line in 259 failed-job logs); 16 kit commits (about 10 build-out, 6 tightening) | keep |
| fleet_guard.py | 2 (high): FG-PARSE, an anax test file did not parse on PS 5.1 (runs 50199281843, 50208814944, 50211273343; fix anax c7415da); FG-ASCII, kit da102b0 (CSV byte order mark) | 0 (kit #444, FG-LESSON to warn, closed unmerged) | 3 failed jobs, 0 reruns; 18 kit commits, all 12-07 build-out | keep |
| deliver_gate.py | no evidence (local) | 0 live. 1 miss (high): a Windows path in `-F body=@...` lost its backslashes, so the gate passed a PR with no acceptance criteria; the Windows release smoke caught it, run [50431408970](https://github.com/rhope-ops/archimedes_lever/actions/runs/50431408970), `docs/changes/claude-kit-220-windows-smoke.md` | 2 fix commits (1e5ac0b, ac9c173); 2 failed smoke runs (50431408970, 50432339073); 1 extra PR (#628); 1 release record redo (#629) | keep, and keep the Windows smoke |
| release_guard.py | 2 (medium): refused the v2.0.0 tag 2 times when kit PRs merged while the release PR was open (`docs/reviews/2026-12-14-bloat-audit.md:141`) | 0. v2.2.0 record: 1 draft for be2d574 (not committed), then 3e5e047 for d854b60, then a665093 for 8ae76a1 after #628 = 1 committed redo plus 1 redraft (git and coordinator session evidence); the redo was correct (files changed) | 15 commits; 5 rule changes in 10 days (8da4dac, 0ba47d2, 74b626f, 558e63f, 00a4404; dfde9a0 revert); 1 extra fleet test run (~17 min, #621 body) | keep; freeze its rules |
| Timing caps (check_built_strings 3 s, TIME baselines) | 1 by design (medium): the cap tells the new code from the old O(N^2) code (18.3 s), d854b60 | 1 (medium): the 3 s self-test took 3.4 s under parallel load (d854b60 text only; 0 failed CI runs: `grep speed` over 259 failed-job logs) | 1 commit (cap 3 s to 10 s); TIME baseline lines are report only | loosen: wall-time asserts at 10x margin, or count work units |
| pr-guard (400-line cap, acceptance, `Review:`) | 0 defects stopped (paperwork checks) | 2 (high): kit #425 (~970 lines, closed); a rerun after the `large-change` label still failed (first event payload), fixed 679ede5 (#602) | 56 failed kit runs (52 acceptance, 4 size), 5.9 min; 2 reruns; 4 commits to fit the cap (kit 9e5ef0a, ac722c7; anax 2a5d829; schima aa91f3c) | keep |
| AGENTS.md cap | 0 (soft since 72d131f; 80 failed-job logs show only the WARN) | 0 hard; the soft WARN shows on every run. Now over: kit ~2,565 of 2,000, file ~2,926 of 2,400 tokens (`scripts/check.sh --fast` on e3bd7ca3 merged, 2026-12-18 ~22:10 CT) | 9+ commits (kit f736f8b, d43dd1e, a0834cb, 45264f5, 8b7b0db, d0bc98b; anax 75683f2, b5f8ccf, ef14c40); 3 cap raises; hard-rule text cut 12-06 and restored 12-07 | cut the check (cut 1) |
| Code standard (C1-C5, soft) | 0 defects found (style) | 3 hard fails before soft (schima run 47464174746, kit 47967229246, anax 48684529527); 93 WARN-only jobs | ~80 fix commits by subject in 4 repos (low: includes build-out) | keep soft; list only changed files in the fast lane (cut 5) |
| release_smoke.py | 0 | 2 (high): static false positives blocked the v2.2.0 smoke (12-16) | 7 commits (1b45d95, 382208d, b80fd6a, 9181a02, 25549d2, 1871325, #601) | keep; review |
| Kit lock and workflow pins | 0 | sync churn: anax 17, schima 11 failed jobs (12-08 to 12-10); the pin rule changed 12-10 (#498), every app failed until #502 (`docs/reviews/2026-12-10-friction-audit.md`) | relock and pin PRs | keep; no rule change without a same-day app relock |

Not a kit guard, but the largest cost: app project checks ("Repo checks" step) failed 98 jobs (anax 76, schima 19, archon 1; 2 not split by repo in the evidence), up to ~865 runner minutes (anax 587, archon 216, schima 63), and 10 runs went green only on rerun (flaky app tests).

## Top 5 cuts by time saved

Rank: measured cost in the window, highest first; confidence lowers the rank. Each cut is lane B (hard-rule text, a weaker guard, or the lane and review rules) and needs the Administrator's yes on its exact text. All 5 also fall under the rule freeze until 2026-12-24 (none is a fix or tightening of a guard), unless cut 3 goes first.

Other sinks, no cut proposed: app project checks and flaky app tests (largest, ~865 runner minutes, app-owned: fix in each app); kit lock and pin churn (28 failed app jobs, caused by rule changes, not by the check); release_guard rule churn (5 rule changes: stop changing it, no text to cut); pr-guard paperwork (56 runs, 5.9 min: fill the PR text before the first push).

1. **Remove the AGENTS.md cap check.** Saves: 9+ fix commits and 3 cap raises in 14 days, hard-rule text cut (2026-12-06) and restored (2026-12-07), a WARN on every run; 0 enforced blocks. Confidence high. It replaces the cap parts of the DECISIONS rows of 2026-12-07 (cap 1,650/2,200, and card "Raise caps to 2,000 / 2,400", 16:55 CT) and the 2026-12-14 raise ("raise it to 2000", quoted in `scripts/check.sh`). Proposed: delete the `run "AGENTS.md cap"` step from `scripts/check.sh` (lines 808-827 at e3bd7ca3), and in `docs/standards/caps.md` row 2 set the Mode cell to:
   > review target, no check: a reviewer names a new AGENTS.md line that adds more than 50 tokens

2. **Reword hard rule 8 for false-block fixes.** Saves: the lane B round for each false block of a guard: 3 content-check incidents (schima #123 closed and redone as #124; anax #482 merged red after 5 red runs; archon #143), 1 self-test time limit (d854b60), 1 NIPR pattern (450030f). Confidence medium. Current sentence:
   > A fix that lets a check pass more inputs (narrower pattern, new allow or skip, higher limit) or adds a host, permission, secret or token scope is a weaker guard or wider access.

   Proposed:
   > A fix that lets a check pass more inputs (narrower pattern, new allow or skip, higher limit) or adds a host, permission, secret or token scope is a weaker guard or wider access. Exception (Lane A): an exact `.check` allow line for one invented test value, a skip for an image path under `docs/pr-shots/`, or a self-test time limit raised to at most 10 times its measured time, each with a test that shows the blocked input was correct, and the fresh review confirms it.

3. **End the rule freeze now (project rule).** Saves: about 1 freeze-exception ask a day (9 in 9 days, Part 1 row "PR Rule freeze"). The freeze ends 2026-12-24, so the saving is at most 5 days (about 5 asks). Confidence high on the count. Proposed: delete this line of AGENTS.md "Project rules":
   > - **Rule freeze (26-12-10 to 26-12-24).** 2-week kit rule freeze: only the shell removal, the `reviewer.md` change and Phase 3 of `docs/plans/2026-12-10-unify-shell-in-anax.md`, and the delegate archive step, are allowed; nothing else, except a fix or tightening of a guard (hard rule 8, Lane A) (26-12-10).

   New text: none (line removed). Lane B and the release train still hold each rule change.

4. **Reword Default 8 (one writer).** Saves: session behavior only. The hook already warns (38a0612, 2026-12-17), so the 2 confirmed false blocks (archon #130, anax #412, both 2026-12-16, both in PR text: "writer_check.sh blocks pushing an unstacked ...") will not repeat from the hook. But an app keeps the old blocking hook until it syncs the kit: ion #400 on 2026-12-18 (coordinator session evidence) cost 2 refused pushes and 3 close or reopen actions on #400, and the planned 2-version comparison. The rule text "One writer per repo" also tells a session to refuse a second session. Confidence medium. Current:
   > 8. **Claim first.** Check open PRs and `claude/*` / `antigravity/*` branches first; skip covered topics.
   >    - **One writer per repo.** Run `scripts/writer_check.sh` first. Claim with a draft PR before writing, push within 15 min, never hold work only in a VM.

   Proposed:
   > 8. **Claim first.** Check open PRs and `claude/*` / `antigravity/*` branches first; skip covered topics. Claim with a draft PR before writing, push within 15 min, never hold work only in a VM. Two sessions may work in one repo: `scripts/writer_check.sh` warns on a shared file, and the older PR merges first.

5. **Code standard: list only changed files in the fast lane.** Saves: noise and fix commits. On this docs-only PR the fast lane printed 187 soft code-standard findings on files the PR did not change (78 in `evals/` fixtures) (`grep -cE '^\s+FAIL  C[0-9]'` on the `scripts/check.sh --fast` output, 2026-12-18 ~21:35 CT). About 80 fix commits name the code standard in 4 repos (subject grep; includes build-out). Confidence low. Proposed text for the `scripts/check.sh` header, item 1b:
   > code standard: the fast lane lists findings only for files changed against origin/main; the full lane lists all findings.

Not proposed: one reviewer in place of two (Default 11). The 2026-12-12 test (`docs/reviews/2026-12-12-agents-test.md:36-38`) found that `/code-review` caught 10 MAJOR against 1 and 8 of 11 known findings against 4 (n=1). It supports the 2-step rule.

## Named in the request: status

- Ion #400 and writer_check: medium; coordinator session evidence only (ion not reached). See the writer_check row.
- Content check blocked 2 messages on ordinary words: medium; coordinator session evidence (no trace in any repo, as a tool-call hook block is local).
- Release record "redone twice": 1 committed redo plus 1 uncommitted redraft (git: 3e5e047, a665093; coordinator session evidence).
- check_built_strings 3 s cap "failed under load": medium; commit d854b60 text only; no failed CI run.
- deliver_gate Windows miss: verified (high).

## Gaps

- A local guard block leaves no record, so no audit can count local catches or false blocks. Smallest fix: each guard appends one line (date, guard, PASS/FAIL, no content) to a local file that the turn summary counts. Lane B (new guard behavior).
- Some rule text has no quoted DECISIONS row (Part 1 "none"). The commit bodies hold no quotes, so they are no source. Smallest fix: the Administrator confirms each text, or a session copies the quote from the private 2026-12-09 decisions file. A DECISIONS change keeps its fresh review (deliver "Small change" exclusions).
