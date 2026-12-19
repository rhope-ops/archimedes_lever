# Rule and guard audit (2026-12-19)

Read-only audit. No rule, guard or hook changes in this PR. Request: the Administrator, "Yes, after the tag (Recommended)", question dialog in the coordinator session, 2026-12-18 ~21:00 CT.

As of: kit `origin/main` e3bd7ca3 (2026-12-18), audit run 2026-12-18 21:30 CT onward. App clones (depth 1): anax 2e7ae62, archon 8e81dee, schima 4ba7380.

**Gap.** Ion and Kanon project rules are not in this audit: `add_repo` (read) for `rhope-ops/ion` and `rhope-ops/kanon` was refused in this session. Nomos, Poros and Chrysos are out of scope by the request.

## Part 1. Rules

Method: for each rule, search `docs/DECISIONS.md` (current file and `git log -G` on it) for the row that approves it; for rules with no row, `git log -S '<phrase>' origin/main -- AGENTS.md` names the commit that added the text. "none" = no DECISIONS row quotes the Administrator for that text. A row with an approval but no quote is "row, no quote".

`scripts/check.sh --fast` ("decisions approval quote", soft) also flags 2 rows with no quote: line 15 (2026-12-18, the 2 check fixes) and line 41 (2026-12-09, Power Automate URL; its source is a private file in `rhope-ops/logs`).

### Kit AGENTS.md

| Rule | Approval row (quote, date) or none | Bans by omission (allow-list): what it blocks | REC |
|---|---|---|---|
| HR1 Git history | 2026-12-05: "APPROVED T1-T7 by the Administrator, 2026-12-05 12:59 CT" | Merge "only PRs opened for this work unless named": a session cannot merge a green PR of another finished session | keep |
| HR2 No reconnaissance | 2026-12-07 (2 rows): "restore any doubt: ask ... a GAL query is acceptable and different from a probe scanner" (15:34-15:38 CT); "APPROVED item 1, plus a Teams prefix", "APPROVED item 6 as: ..." (16:40, 16:50 CT) | Yes: "Reach only fixed hosts named in code, user-selected ..."; gov code reaches no host outside DoD365. Blocks any new host (for example a new Microsoft endpoint) until a rule edit. Intended. | keep (largest rule: ~520 of ~2,565 kit tokens, 20%; see cut 5) |
| HR3 Secrets and personal data | 2026-12-07 ("restore" "tokens in URLs"); 2026-12-09 Power Automate URL exception: row, no quote (decision 12 in a private file) | No | keep |
| HR4 Data boundary | 2026-12-07 host rule set (quotes as HR2). Office symbols are public and self-sent e-mails may be read: none (commit 26b403eb, 2026-12-09, body: "approved the exact text on 2026-12-09 (question dialog)", no quote) | Yes: data stays "in DoD365 and GenAI.mil"; examples use one invented host, "no other invented host" (blocks `example.com` and similar in examples) | keep; add a quoted row for the 2026-12-09 text |
| HR5 NIPR code safety | 2026-12-05 (zero-AMSI `nipr_guard.py`, runspace one-door helper) | Yes: "Only the Anax engine runspace helper starts a runspace" | keep |
| HR6 Gov platform | 2026-12-19 Python: "Yes, add Python to rule 6 (Recommended)" (~19:10 CT, 2026-12-18); 2026-12-08 nupkg: "please ensure all apps now use this method. remove the online install function." (17:22 CT); 2026-12-07 update file: "maybe just direct them to copy the new version and paste it" | Yes: only PnP.PowerShell 1.12.0, project modules, .NET/WinRT, 4 named COM objects, Python per `docs/rules/python.md`. Blocks other modules (Graph SDK, ImportExcel), Excel/PowerPoint COM, PowerShell 7, any run-time download. Anax needed a dated project-rule exception for one test (anax "Update download test"). | keep |
| HR7 Untrusted input | 2026-12-05 (the "9 hard rules" of the fleet standard); text first added 2026-11-13 (6e24d0e9) | No | keep |
| HR8 Guards stay intact | 2026-12-07 "and the scripts they run" ("restore"); 2026-12-08 A7 `docs/rules/`: "ok. I approve" (18:42 CT). "A fix that lets a check pass more inputs ... is a weaker guard": none | Yes: guard files change only on request or to fix/tighten. Any false-block fix that narrows a pattern is lane B (see Part 2 cost) | reword (cut 3) |
| HR9 True reports and approval | 2026-12-05 | No | keep |
| Hard-rules preamble: repo exceptions | none (3360c39, 2026-12-14) | Yes: an exception exists only as text approved word for word | keep; add a row |
| D1 Act | none (284cbbb9, friction audit 2026-12-10) | No | keep; add a row |
| D2 Fleet-first reuse | 2026-12-07: "Approve all, merge same day" (13:53 CT) | No | keep |
| D3 Two lanes | 2026-12-07 (same-day merge, quote as D2); "(26-12-09)" yes per head commit: none in this file (private 2026-12-09 decisions file) | Yes: lane A is a closed list; all else is lane B | keep |
| D4 Text people read | 2026-12-05 (`instructions-tone: office`) | No | keep |
| D5 Versions | none (f736f8be, 2026-12-06) | No | keep; add a row |
| D6 Round cleanup | 2026-12-04: "get everything done per your recommendations" (14:41 CT) | No | keep |
| D7 Save in repo / plan first | 2026-12-16: "Approve; also kit" | No | keep |
| D8 Claim first / one writer | none for "Claim first" (7212a0ef, 2026-12-05) or "One writer per repo" (31858c0e, 2026-12-07). 2026-12-16 (1): "Pre-push same-file block warns" made the hook a warning; the rule text still says one writer | Yes: one writer per repo blocks 2 sessions on one repo (for example a 2-version comparison) | reword (cut 2) |
| D9 Role titles | 2026-12-06: "stop calling me the Administrator externally" | No | keep |
| D10 App UI & Teams cards | 2026-12-09: "1. rec" (02:54 CT); 2026-12-16 Phase 3: "proceed with option 3, then the rest of the work." "One primary button": anax row 2026-12-17 "I approve the v89 rows" (18:42 CT) | Yes: "A screen has one primary button" | keep |
| D11 Fresh review | 2026-12-16 (4): "Docs-only PR, no reviewer step"; 2026-12-10 reviewer.md (#511): "go with your recommendations on the other questions" (14:03 CST). The 2-step "`/code-review` then `reviewer`": none | No | reword (cut 4) |
| D12 Kit files | none (dd8ea2f3, 2026-12-09, "decision 15", private file) | No | keep; add a row |
| D13 Ordered builds | 2026-12-18: "Approve, test then add (Recommended)" | No | keep |
| PR Fleet choices | 2026-11-19: row, no quote | No | keep |
| PR Central log | 2026-11-30: row, no quote | No | keep |
| PR Rule freeze | 2026-12-10: "go with your recommendations on the other questions" (14:03 CST) | Yes: "only ... are allowed; nothing else". 11 DECISIONS rows are freeze exceptions in 9 days (`grep -ciE 'freeze exception\|exception to the (rule )?freeze\|during the freeze\|exception to the 26-12-10' docs/DECISIONS.md` = 11), plus 1 in `docs/reviews/2026-12-12-fleet-alignment-decisions.md` row 4 | cut (cut 1) |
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

PART2_PLACEHOLDER
