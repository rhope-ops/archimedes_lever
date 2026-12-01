# Speed and batch rules: conflict check (2026-12-01)

Changed lines: hard rule "Guards and checks" (new sentence), default "Decisions" (replaced), new default "Batch delivery" (texts of [2026-12-01-speed-rules-plan.md](2026-12-01-speed-rules-plan.md)); also checked: deliver skill "Merge lanes" last bullet, delegate skill "When to delegate" third bullet, PREFERENCES.md lines 31 and 52.

Reviewer: `reviewer` subagent, strong tier (opus), fresh context; given only the changed lines, AGENTS.md, docs/DECISIONS.md and the brief of the rule-change skill.

## Findings

| # | Severity | Texts | Case | Fix proposed |
|---|---|---|---|---|
| 1 | MAJOR | "Guards and checks" new sentence and deliver "Merge lanes" last bullet (lane B) vs "Delivery" Lane C ("unrequested rule/guard change") and deliver lane C row ("guard files the Administrator did not ask for") | An agent adds a cache to a workflow file unasked: one text says merge, the other says ask | Name a speed-only check change in the lane B text and except it from lane C, in AGENTS.md "Delivery" and the deliver lane table |
| 2 | MAJOR | "Decisions" ("a complaint about slow or wasted work is a request to fix it") vs "Guards and checks" ("only on the Administrator's request") and PREFERENCES.md Scope ("a complaint ... is not a rule") | "Checks are too slow" becomes a request, and then a rule or guard edit goes by lane B | Limit it: a request to fix the work, not to change a rule, instruction or guard file (the speed-only check change excepted) |
| 3 | MAJOR | "Decisions" ("ask ... only on" 3 topics) vs "Assumptions" ("ask on low ones first") and its own clause ("ask before changing an approved design") | A low-confidence assumption that changes the result | Drop "only" |
| 4 | MINOR | "Batch delivery" (one release branch, one pull request) vs delegate skill (a branch per worker) and deliver step 3 (one pull request per branch); "release" also names the kit release procedure | Two workers on one release | Workers merge into the release branch; only it gets a pull request |
| 5 | MINOR | "Batch delivery" (fix the slowest step in the same task) vs audit skill "A slow run" (cause spread over many files: stop and propose) | A slow check whose cause spans many files | Recorded; the audit skill holds the procedure |
| 6 | MINOR | "Guards and checks", "Batch delivery" and deliver lane bullet say "no new cost, same checks" in three wordings | Wording drift | Recorded |
| 7 | MINOR | "Batch delivery", delegate skill and "Delegation" all say to run workers in parallel | Overlap | Recorded |
| 8 | MINOR | PREFERENCES.md line 51 (plan mode for heavy work) vs line 52 (heavy work needs no plan approval) | Heavy work outside a repo | Remove "heavy work" from the plan mode list |
| 9 | MINOR | docs/DECISIONS.md row of 2026-12-01: "Replaces" omits the lane B "asked for in their own message" condition | Record only | Add it to the row |

Also: the plan put text 3 "after the first sentence"; AGENTS.md has it after the second (the sentence order of the hard rule is unchanged).

Result: MAJOR 3, MINOR 6. The MAJOR findings went to the Administrator (question dialog, 2026-12-01). The Administrator approved fix 1 and 2 ("Approve (a) and (b)") and fix 3 ("Drop 'only'"); they are in AGENTS.md "Delivery" and "Decisions" and the deliver lane C row. MINOR 4-9 are recorded only.

rule-conflict-check: 16a453e46db0

## Second check, after the approved fixes (2026-12-01)

Reviewer: `reviewer` subagent, strong tier (opus), fresh context; the changed lines against origin/main, AGENTS.md, docs/DECISIONS.md and the deliver lane table. Result: MAJOR 0, MINOR 7 (recorded only):
1. The deliver lane B row does not name a speed-only check change (AGENTS.md "Delivery" and the lane C row do).
2. "The same checks" does not say "at each trigger": a split could move a push-time check to the merge-time lane.
3. A slow step in a kit-locked file is fixed in the kit ("Kit files"), not in the project.
4. "Ask every foreseeable question in the first round" sits under the "more than one pull request" clause.
5. Decision row of 2026-11-16 (audit: speed-ups wait for approval) is not in the "Replaces" column.
6. The complaint sentence has two homes (AGENTS.md "Decisions", PREFERENCES.md Scope).
7. First check MINOR 9 is still open.

rule-conflict-check: 05a3981f6d80
